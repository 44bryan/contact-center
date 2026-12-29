"""Meta WhatsApp Cloud API adapter (official API only — no WhatsApp Web automation).

Live sending stays disabled until WHATSAPP_LIVE_ENABLED=true AND credentials are configured.
In demo/sandbox mode `MockWhatsAppSender` records messages and marks them 'simulated'.

Covered: webhook verification, X-Hub-Signature-256 validation, inbound text/interactive/media parsing,
status updates, text + template sending, 24-hour customer-service window check.
Not yet covered: media download/storage, interactive list/button sending, template management UI.
"""
from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from datetime import datetime, timedelta

SERVICE_WINDOW = timedelta(hours=24)


def verify_signature(app_secret: str, body: bytes, header: str | None) -> bool:
    """Validate the X-Hub-Signature-256 header Meta sends with every webhook POST."""
    if not app_secret or not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header[7:])


def verify_subscription(mode: str | None, token: str | None, expected_token: str) -> bool:
    return bool(expected_token) and mode == "subscribe" and hmac.compare_digest(token or "", expected_token)


@dataclass
class InboundMessage:
    external_id: str
    sender: str
    sender_name: str
    type: str
    text: str
    media_id: str | None = None


@dataclass
class StatusUpdate:
    external_id: str
    status: str  # sent | delivered | read | failed


def parse_webhook(payload: dict) -> tuple[list[InboundMessage], list[StatusUpdate]]:
    """Flatten a Cloud API webhook payload. Unknown shapes are ignored rather than trusted."""
    messages: list[InboundMessage] = []
    statuses: list[StatusUpdate] = []
    if not isinstance(payload, dict) or payload.get("object") != "whatsapp_business_account":
        return messages, statuses
    for entry in payload.get("entry") or []:
        for change in entry.get("changes") or []:
            value = change.get("value") or {}
            names = {c.get("wa_id"): (c.get("profile") or {}).get("name", "") for c in value.get("contacts") or []}
            for m in value.get("messages") or []:
                mtype = m.get("type", "unknown")
                text, media_id = "", None
                if mtype == "text":
                    text = (m.get("text") or {}).get("body", "")
                elif mtype == "interactive":
                    inter = m.get("interactive") or {}
                    reply = inter.get("button_reply") or inter.get("list_reply") or {}
                    text = reply.get("title") or reply.get("id") or ""
                elif mtype == "button":
                    text = (m.get("button") or {}).get("text", "")
                elif mtype in ("image", "document", "audio", "video", "sticker"):
                    media = m.get(mtype) or {}
                    media_id = media.get("id")
                    text = media.get("caption", "")
                if m.get("id") and m.get("from"):
                    messages.append(InboundMessage(m["id"], m["from"], names.get(m["from"], ""), mtype, text[:4096], media_id))
            for s in value.get("statuses") or []:
                if s.get("id") and s.get("status"):
                    statuses.append(StatusUpdate(s["id"], s["status"]))
    return messages, statuses


def within_service_window(last_inbound_at: datetime | None, now: datetime) -> bool:
    """Free-form replies are only allowed within 24h of the patient's last message; otherwise use a template."""
    return last_inbound_at is not None and now - last_inbound_at <= SERVICE_WINDOW


class MockWhatsAppSender:
    mode = "simulated"

    def __init__(self):
        self.sent: list[dict] = []

    def send_text(self, to: str, body: str) -> dict:
        self.sent.append({"to": to, "body": body})
        return {"ok": True, "external_id": None, "status": "simulated"}

    def send_native(self, to: str, share: dict, fallback: str) -> dict:
        self.sent.append({"to": to, "native": share.get("kind"), "body": fallback})
        return {"ok": True, "external_id": None, "status": "simulated"}

    def send_template(self, to: str, name: str, language_code: str, components: list | None = None) -> dict:
        self.sent.append({"to": to, "template": name, "language": language_code, "components": components or []})
        return {"ok": True, "external_id": None, "status": "simulated"}


class WhatsAppCloudSender:
    """POST https://graph.facebook.com/{version}/{phone-number-id}/messages (documented Cloud API endpoint)."""
    mode = "live"

    def __init__(self, access_token: str, phone_number_id: str, graph_version: str, timeout: float = 15.0):
        if not (access_token and phone_number_id and graph_version):
            raise ValueError("WhatsApp access token, phone number ID and Graph API version are all required")
        self.url = f"https://graph.facebook.com/{graph_version}/{phone_number_id}/messages"
        self.headers = {"Authorization": f"Bearer {access_token}"}
        self.timeout = timeout

    def _post(self, payload: dict) -> dict:
        import httpx

        from app.core import pilot
        if (stop := pilot.blocked("phone", str(payload.get("to", "")))):
            return stop
        try:
            resp = httpx.post(self.url, json=payload, headers=self.headers, timeout=self.timeout)
        except httpx.HTTPError as exc:
            return {"ok": False, "external_id": None, "status": "unknown", "error": "Network outcome unknown", "retryable": False}
        if resp.status_code >= 500 or resp.status_code == 408:
            return {"ok": False, "status": "unknown", "error": "Provider outcome unknown", "retryable": False}
        if resp.status_code >= 400:
            return {"ok": False, "external_id": None, "status": "failed", "error": resp.text[:300],
                    "retryable": resp.status_code >= 500 or resp.status_code == 429}
        try:
            ids = resp.json().get("messages") or [{}]
            if not ids[0].get("id"):
                raise ValueError
        except (ValueError, AttributeError, TypeError, KeyError):
            return {"ok": False, "status": "unknown", "error": "Missing provider receipt", "retryable": False}
        return {"ok": True, "external_id": ids[0].get("id"), "status": "sent"}

    def send_text(self, to: str, body: str) -> dict:
        return self._post({"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": body[:4096]}})

    def send_native(self, to: str, share: dict, fallback: str) -> dict:
        """A real WhatsApp map pin or contact card. Anything else goes as text."""
        if share.get("kind") == "location":
            loc = {"latitude": share["lat"], "longitude": share["lng"]}
            if share.get("name"):
                loc["name"] = share["name"][:100]
            if share.get("address"):
                loc["address"] = share["address"][:200]
            return self._post({"messaging_product": "whatsapp", "to": to, "type": "location", "location": loc})
        if share.get("kind") == "contact":
            n = share["name"][:100]
            return self._post({"messaging_product": "whatsapp", "to": to, "type": "contacts",
                               "contacts": [{"name": {"formatted_name": n, "first_name": n}, "phones": [{"phone": share["phone"], "type": "CELL"}]}]})
        return self.send_text(to, fallback)

    def send_template(self, to: str, name: str, language_code: str, components: list | None = None) -> dict:
        template = {"name": name, "language": {"code": language_code}}
        if components:
            template["components"] = components
        return self._post({"messaging_product": "whatsapp", "to": to, "type": "template", "template": template})


def download_media(media_id: str, access_token: str, graph_version: str, max_bytes: int, client=None) -> bytes:
    """Fetch a patient's file from the Cloud API: first the temporary URL for the id, then the bytes (documented flow).

    Written to the published API and tested against a stand-in; it has not run against Meta's service because no
    credentials are available. Raises ValueError for anything unexpected, so the caller can hand over to a person.
    """
    import httpx
    headers = {"Authorization": f"Bearer {access_token}"}
    own = client is None
    client = client or httpx.Client(timeout=30)
    try:
        meta = client.get(f"https://graph.facebook.com/{graph_version}/{media_id}", headers=headers)
        meta.raise_for_status()
        url = meta.json().get("url", "")
        if not url.startswith("https://"):
            raise ValueError("no download address")
        r = client.get(url, headers=headers)
        r.raise_for_status()
        if len(r.content) > max_bytes:
            raise ValueError("file too large")
        return r.content
    except httpx.HTTPError as exc:
        raise ValueError(f"download failed: {exc}") from exc
    finally:
        if own:
            client.close()
