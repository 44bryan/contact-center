"""WhatsApp message templates: local drafts, validation, submission to Meta, status sync, the 24-hour window and
template sending from the Inbox.

Rules written from Meta's WhatsApp Business Cloud API as the project team knows it. Everything that is a limit
or a rule lives in the constants below, so that it can be corrected in one place if Meta's current documentation
differs. Items marked UNVERIFIED are stricter-than-needed or remembered rules that nobody has checked against a
live Meta account: they are not claims about Meta.

Nothing in this module reaches Meta unless WHATSAPP_ACCESS_TOKEN, WHATSAPP_WABA_ID and WHATSAPP_GRAPH_VERSION are
set. Approval is never assumed: a template is APPROVED only because Meta said so during a sync.
"""
from __future__ import annotations

import logging
import re
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.channels.whatsapp import SERVICE_WINDOW, WhatsAppCloudSender
from app.core.config import get_settings
from app.core.security import utcnow
from app.db.models import (Appointment, AppointmentSlot, Contact, Conversation, Message, Notification, Role, User,
                           WhatsAppBroadcast, WhatsAppTemplate, WhatsAppTemplateVersion)
from app.services.common import audit, notify
from app.services.send_claims import reserve

log = logging.getLogger("micei.whatsapp_templates")

# ---------------------------------------------------------------- limits and rules (configurable constants)
NAME_RE = re.compile(r"^[a-z0-9_]+$")            # lowercase letters, digits, underscores
NAME_MAX = 512                                   # UNVERIFIED: remembered as 512 characters
LANGUAGES = ("en", "fr", "en_US", "fr_FR")       # the codes this application will create; Meta accepts more
CATEGORIES = ("UTILITY", "MARKETING")            # AUTHENTICATION needs one-time-code components: not built (documented gap)
BODY_MAX, HEADER_MAX, FOOTER_MAX, BUTTON_TEXT_MAX = 1024, 60, 60, 25
MAX_BUTTONS = 10                                 # UNVERIFIED: the per-type limits (quick reply, URL, phone) are not enforced here
BUTTON_TYPES = ("QUICK_REPLY", "URL", "PHONE_NUMBER")
HEADER_VARIABLES_SUPPORTED = False               # a text header with a variable is allowed by Meta but not built here
VARIABLE_AT_EDGE_IS_WARNING = True               # UNVERIFIED rule: a body that starts or ends with a variable may be refused
PARAM_MAX_LEN = 200                              # our own conservative limit on one filled-in value; not a Meta number
CLOSING_SOON = timedelta(hours=2)                # the window indicator turns amber this long before it closes
MAX_PAGES = 20                                   # pages of 100 templates read per sync
ORIGINS = ("LOCAL_DRAFT", "SUBMITTED", "APPROVED", "REJECTED", "PAUSED", "DISABLED")
LEGACY_STATUS = {"LOCAL_DRAFT": "LOCAL_DRAFT", "SUBMITTED": "PENDING", "APPROVED": "APPROVED", "REJECTED": "REJECTED",
                 "PAUSED": "PAUSED", "DISABLED": "DISABLED"}
# Meta's status word -> ours. Anything not listed is treated as unavailable (DISABLED) so that it can never be sent by accident.
META_TO_ORIGIN = {"APPROVED": "APPROVED", "PENDING": "SUBMITTED", "IN_APPEAL": "SUBMITTED", "REJECTED": "REJECTED",
                  "PAUSED": "PAUSED", "DISABLED": "DISABLED"}
VAR_RE = re.compile(r"\{\{\s*(\d+)\s*\}\}")
ANY_VAR_RE = re.compile(r"\{\{[^{}]*\}\}")
NAME_OK = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
PHONE_OK = re.compile(r"^\+?[1-9]\d{7,14}$")
EDITABLE = ("LOCAL_DRAFT", "REJECTED")
BLOCKED_FLAGS = ("paused", "disabled", "missing")


def err(field: str, code: str, message: str) -> dict:
    return {"field": field, "code": code, "message": message}


# ---------------------------------------------------------------- content, validation, rendering
def clean_content(raw: dict) -> dict:
    return {
        "name": str(raw.get("name") or "").strip(), "language": str(raw.get("language") or "").strip(),
        "category": str(raw.get("category") or "").strip().upper(), "header": str(raw.get("header") or "").strip(),
        "body": str(raw.get("body") or "").strip(), "footer": str(raw.get("footer") or "").strip(),
        "buttons": [dict(b) for b in raw.get("buttons") or []],
        "variables": [{"index": int(v.get("index") or 0), "name": str(v.get("name") or "").strip(), "example": str(v.get("example") or "").strip()}
                      for v in raw.get("variables") or []],
    }


def indices(text: str) -> list[int]:
    return [int(n) for n in VAR_RE.findall(text or "")]


def validate(raw: dict) -> dict:
    """Check a template against the rules above. `errors` block submission; `warnings` do not."""
    c = clean_content(raw)
    errors: list[dict] = []
    warnings: list[dict] = []
    if not c["name"] or not NAME_RE.match(c["name"]):
        errors.append(err("name", "name_format", "Use lowercase letters, digits and underscores only (for example appointment_reminder)."))
    elif len(c["name"]) > NAME_MAX:
        errors.append(err("name", "name_length", f"The name is longer than {NAME_MAX} characters."))
    if c["language"] not in LANGUAGES:
        errors.append(err("language", "language", f"Language must be one of: {', '.join(LANGUAGES)}."))
    if c["category"] == "AUTHENTICATION":
        errors.append(err("category", "category_unsupported", "Authentication templates (one-time codes) are not built in this application."))
    elif c["category"] not in CATEGORIES:
        errors.append(err("category", "category", f"Category must be one of: {', '.join(CATEGORIES)}."))
    # body
    if not c["body"]:
        errors.append(err("body", "body_required", "The message text is required."))
    elif len(c["body"]) > BODY_MAX:
        errors.append(err("body", "body_length", f"The message text is {len(c['body'])} characters; the limit is {BODY_MAX}."))
    stray = [m for m in ANY_VAR_RE.findall(c["body"]) if not VAR_RE.fullmatch(m)]
    if stray:
        errors.append(err("body", "variable_syntax", "Variables are numbered like {{1}}, {{2}}. Named variables such as {{name}} are not accepted."))
    idx = indices(c["body"])
    if idx:
        if sorted(set(idx)) != list(range(1, max(idx) + 1)):
            errors.append(err("body", "variable_numbering", "Variables must be numbered 1, 2, 3 with no gap."))
        if len(idx) != len(set(idx)):
            warnings.append(err("body", "variable_repeated", "A variable is used twice. Check that Meta accepts this before submitting."))
        if VARIABLE_AT_EDGE_IS_WARNING and (VAR_RE.match(c["body"]) or VAR_RE.search(c["body"][-6:]) and c["body"].rstrip().endswith("}}")):
            warnings.append(err("body", "variable_at_edge", "The text starts or ends with a variable. Meta may refuse this (unverified rule); add a few words around it."))
    # header
    if c["header"]:
        if len(c["header"]) > HEADER_MAX:
            errors.append(err("header", "header_length", f"The header is longer than {HEADER_MAX} characters."))
        if ANY_VAR_RE.search(c["header"]) and not HEADER_VARIABLES_SUPPORTED:
            errors.append(err("header", "header_variables", "Variables in the header are not supported by this application yet."))
    # footer
    if c["footer"]:
        if len(c["footer"]) > FOOTER_MAX:
            errors.append(err("footer", "footer_length", f"The footer is longer than {FOOTER_MAX} characters."))
        if ANY_VAR_RE.search(c["footer"]):
            errors.append(err("footer", "footer_variables", "The footer cannot contain variables."))
    # variable table
    spec = c["variables"]
    wanted = sorted(set(idx))
    have = [v["index"] for v in spec]
    if wanted and not stray:
        for i in wanted:
            row = next((v for v in spec if v["index"] == i), None)
            if row is None:
                errors.append(err(f"variables.{i}", "variable_missing", f"Describe variable {{{{{i}}}}} (its meaning and an example)."))
                continue
            if not row["example"]:
                errors.append(err(f"variables.{i}", "example_required", f"Variable {{{{{i}}}}} needs an example value. Meta requires one."))
            elif "\n" in row["example"] or "\t" in row["example"]:
                errors.append(err(f"variables.{i}", "example_format", "An example must be one line."))
            if not NAME_OK.match(row["name"]):
                errors.append(err(f"variables.{i}", "variable_name", "Give the variable a meaning in lowercase letters, digits and underscores (for example patient_first_name)."))
    extra = [i for i in have if i not in wanted]
    if extra:
        errors.append(err("variables", "variable_unused", f"Variable(s) {', '.join(map(str, extra))} are described but not used in the text."))
    if len(have) != len(set(have)):
        errors.append(err("variables", "variable_duplicate", "A variable is described twice."))
    names = [v["name"] for v in spec if v["name"]]
    if len(names) != len(set(names)):
        errors.append(err("variables", "variable_name_duplicate", "Two variables have the same meaning name."))
    # buttons
    if len(c["buttons"]) > MAX_BUTTONS:
        errors.append(err("buttons", "buttons_count", f"At most {MAX_BUTTONS} buttons."))
    for n, b in enumerate(c["buttons"]):
        kind, text = str(b.get("type") or "").upper(), str(b.get("text") or "").strip()
        f = f"buttons.{n}"
        if kind not in BUTTON_TYPES:
            errors.append(err(f, "button_type", f"Button type must be one of: {', '.join(BUTTON_TYPES)}."))
        if not text or len(text) > BUTTON_TEXT_MAX:
            errors.append(err(f, "button_text", f"Button text is required and at most {BUTTON_TEXT_MAX} characters."))
        if kind == "URL":
            url = str(b.get("url") or "")
            if not url.startswith("https://") or "{{" in url:
                errors.append(err(f, "button_url", "A URL button needs a full https:// address without variables (variables in URLs are not built)."))
        if kind == "PHONE_NUMBER" and not re.fullmatch(r"\+[1-9]\d{7,14}", str(b.get("phone_number") or "")):
            errors.append(err(f, "button_phone", "A phone button needs an international number such as +237600000000."))
    return {"ok": not errors, "errors": errors, "warnings": warnings}


def components_from(raw: dict) -> list[dict]:
    """The `components` array in the shape Meta's message_templates endpoint takes."""
    c = clean_content(raw)
    out: list[dict] = []
    if c["header"]:
        out.append({"type": "HEADER", "format": "TEXT", "text": c["header"]})
    body: dict = {"type": "BODY", "text": c["body"]}
    ex = [next((v["example"] for v in c["variables"] if v["index"] == i), "") for i in sorted(set(indices(c["body"])))]
    if ex:
        body["example"] = {"body_text": [ex]}
    out.append(body)
    if c["footer"]:
        out.append({"type": "FOOTER", "text": c["footer"]})
    btns = []
    for b in c["buttons"]:
        kind = str(b.get("type")).upper()
        row = {"type": kind, "text": str(b.get("text")).strip()}
        if kind == "URL":
            row["url"] = b.get("url")
        if kind == "PHONE_NUMBER":
            row["phone_number"] = b.get("phone_number")
        btns.append(row)
    if btns:
        out.append({"type": "BUTTONS", "buttons": btns})
    return out


def content_of(t: WhatsAppTemplate) -> dict:
    return {"name": t.name, "language": t.language, "category": t.category, "header": t.header, "body": t.body_text,
            "footer": t.footer, "buttons": list(t.buttons or []), "variables": list(t.variable_spec or [])}


def render_text(text: str, values: dict[int, str]) -> str:
    return VAR_RE.sub(lambda m: str(values.get(int(m.group(1)), m.group(0))), text or "")


def sample_values(t: WhatsAppTemplate) -> dict[int, str]:
    return {int(v["index"]): v.get("example", "") for v in t.variable_spec or []}


def preview(t: WhatsAppTemplate, values: dict[int, str] | None = None) -> dict:
    vals = values or sample_values(t)
    return {"header": render_text(t.header, vals), "body": render_text(t.body_text, vals), "footer": t.footer,
            "buttons": [{"type": b.get("type"), "text": b.get("text")} for b in t.buttons or []], "language": t.language,
            "sample": values is None}


# ---------------------------------------------------------------- storage helpers
def set_origin(t: WhatsAppTemplate, origin: str) -> None:
    t.origin_status = origin
    t.status = LEGACY_STATUS[origin]


def apply_content(t: WhatsAppTemplate, raw: dict) -> None:
    c = clean_content(raw)
    t.name, t.language, t.category = c["name"], c["language"], c["category"]
    t.components = components_from(c)
    t.buttons = c["buttons"]
    t.variable_spec = sorted(c["variables"], key=lambda v: v["index"])


def snapshot(t: WhatsAppTemplate, user: User | None, note: str = "") -> WhatsAppTemplateVersion:
    row = WhatsAppTemplateVersion(template_id=t.id, version=t.version, snapshot={**content_of(t), "rejected_reason": t.rejected_reason},
                                  state=t.origin_status, note=note[:300], created_by=user.id if user else None)
    return row


def duplicate_exists(db: Session, name: str, language: str, except_id: str | None = None) -> bool:
    q = select(func.count()).select_from(WhatsAppTemplate).where(WhatsAppTemplate.name == name, WhatsAppTemplate.language == language)
    if except_id:
        q = q.where(WhatsAppTemplate.id != except_id)
    return bool(db.scalar(q))


def create_draft(db: Session, user: User | None, raw: dict, *, seed_key: str | None = None, note: str = "Created") -> WhatsAppTemplate:
    c = clean_content(raw)
    t = WhatsAppTemplate(version=1, seed_key=seed_key, created_by=user.id if user else None, wording_approved=False)
    apply_content(t, c)
    set_origin(t, "LOCAL_DRAFT")
    db.add(t)
    db.flush()
    db.add(snapshot(t, user, note))
    return t


def edit_draft(db: Session, user: User, t: WhatsAppTemplate, raw: dict, note: str = "") -> WhatsAppTemplate:
    """A saved edit is a new version. Only a local draft or a rejected template can be edited; a rejected one goes back to draft."""
    if t.origin_status not in EDITABLE:
        raise HTTPException(409, detail={"code": "not_editable", "message": f"A template that is {t.origin_status.replace('_', ' ').lower()} is never edited in place. Create a new version instead."})
    was = t.origin_status
    apply_content(t, raw)
    t.version += 1
    t.rejected_reason = "" if was == "REJECTED" else t.rejected_reason
    t.wording_approved, t.wording_approved_by, t.wording_approved_at = False, None, None
    set_origin(t, "LOCAL_DRAFT")
    t.meta_status = None
    db.add(snapshot(t, user, note or ("Edited after rejection" if was == "REJECTED" else "Edited")))
    return t


def new_version_of(db: Session, user: User, src: WhatsAppTemplate) -> WhatsAppTemplate:
    """A copy of any template as a new local draft under a new name (name_v2, name_v3, ...)."""
    base = re.sub(r"_v\d+$", "", src.name)
    n = 2
    while duplicate_exists(db, f"{base}_v{n}", src.language):
        n += 1
    raw = {**content_of(src), "name": f"{base}_v{n}"}
    t = create_draft(db, user, raw, note=f"New version copied from {src.name} (v{src.version})")
    t.supersedes_id = src.id
    return t


def in_use(db: Session, t: WhatsAppTemplate) -> bool:
    return bool(db.scalar(select(func.count()).select_from(WhatsAppBroadcast).where(WhatsAppBroadcast.template_id == t.id)))


def history(db: Session, t: WhatsAppTemplate) -> list[dict]:
    rows = db.scalars(select(WhatsAppTemplateVersion).where(WhatsAppTemplateVersion.template_id == t.id).order_by(WhatsAppTemplateVersion.version.desc(), WhatsAppTemplateVersion.created_at.desc())).all()
    return [{"version": r.version, "state": r.state, "note": r.note, "created_by": r.created_by, "created_at": r.created_at.isoformat(), "snapshot": r.snapshot} for r in rows]


def out(t: WhatsAppTemplate, db: Session | None = None) -> dict:
    return {"id": t.id, "name": t.name, "language": t.language, "category": t.category, "origin_status": t.origin_status,
            "meta_status": t.meta_status, "rejected_reason": t.rejected_reason or "", "header": t.header, "body": t.body_text,
            "footer": t.footer, "buttons": t.buttons or [], "variables": t.variable_spec or [], "version": t.version,
            "meta_template_id": t.external_id, "last_synced_at": t.last_synced_at.isoformat() if t.last_synced_at else None,
            "wording_approved": t.wording_approved, "seed_key": t.seed_key, "created_by": t.created_by, "submitted_by": t.submitted_by,
            "submitted_at": t.submitted_at.isoformat() if t.submitted_at else None, "missing_at_meta": t.missing_at_meta,
            "availability_flag": t.availability_flag or "", "usable": usable(t), "supersedes_id": t.supersedes_id,
            "created_at": t.created_at.isoformat(), "updated_at": t.updated_at.isoformat() if t.updated_at else None}


def usable(t: WhatsAppTemplate) -> bool:
    """Only a template Meta approved, that nothing has since flagged, may be sent."""
    return t.origin_status == "APPROVED" and (t.availability_flag or "") not in BLOCKED_FLAGS and not t.missing_at_meta


# ---------------------------------------------------------------- Meta connection
class MetaTemplateClient:
    """Graph API calls for message templates: POST and GET /{WABA_ID}/message_templates. `transport` lets tests supply a stand-in."""

    def __init__(self, token: str, waba_id: str, graph_version: str, transport=None, timeout: float = 20.0):
        if not (token and waba_id and graph_version):
            raise ValueError("WhatsApp access token, WABA ID and Graph API version are all required")
        self.base = f"https://graph.facebook.com/{graph_version}"
        self.url = f"{self.base}/{waba_id}/message_templates"
        self.headers = {"Authorization": f"Bearer {token}"}
        self.transport, self.timeout = transport, timeout

    def _client(self):
        import httpx
        return httpx.Client(transport=self.transport, timeout=self.timeout)

    def create(self, payload: dict) -> tuple[int, dict]:
        import httpx
        try:
            with self._client() as c:
                r = c.post(self.url, json=payload, headers=self.headers)
        except httpx.HTTPError as exc:
            return 0, {"error": {"message": f"network: {type(exc).__name__}"}}
        return r.status_code, _json(r)

    def list_all(self) -> tuple[int, list[dict], str]:
        """(status, templates, error). Follows `paging.next` only while it stays on graph.facebook.com."""
        import httpx
        items: list[dict] = []
        url, params = self.url, {"fields": "id,name,language,status,category,rejected_reason,components", "limit": 100}
        try:
            with self._client() as c:
                for _ in range(MAX_PAGES):
                    r = c.get(url, params=params, headers=self.headers)
                    body = _json(r)
                    if r.status_code >= 400:
                        return r.status_code, items, (body.get("error") or {}).get("message", "") or f"Meta answered {r.status_code}"
                    items.extend(body.get("data") or [])
                    nxt = (body.get("paging") or {}).get("next")
                    if not nxt or not str(nxt).startswith("https://graph.facebook.com/"):
                        break
                    url, params = nxt, None
        except httpx.HTTPError as exc:
            return 0, items, f"network: {type(exc).__name__}"
        return 200, items, ""


def _json(r) -> dict:
    try:
        d = r.json()
        return d if isinstance(d, dict) else {}
    except ValueError:
        return {}


def build_client() -> MetaTemplateClient | None:
    """None unless the account is configured. Tests replace this function with one that returns a client on a mock transport."""
    s = get_settings()
    if not (s.whatsapp_access_token and s.whatsapp_waba_id and s.whatsapp_graph_version):
        return None
    return MetaTemplateClient(s.whatsapp_access_token, s.whatsapp_waba_id, s.whatsapp_graph_version)


def connection() -> dict:
    s = get_settings()
    client = build_client()
    return {"connected": client is not None, "live_sending": bool(s.whatsapp_live_enabled),
            "missing": [n for n, v in (("WHATSAPP_ACCESS_TOKEN", s.whatsapp_access_token), ("WHATSAPP_WABA_ID", s.whatsapp_waba_id),
                                       ("WHATSAPP_GRAPH_VERSION", s.whatsapp_graph_version)) if not v] if client is None else []}


def _safe(text: str) -> str:
    return re.sub(r"(?i)bearer\s+\S+|access_token=\S+", "[hidden]", text or "")[:300]


def independent_wording(db, t, actor):
    return bool(actor and actor != t.created_by and not db.scalar(select(WhatsAppTemplateVersion.id).where(
        WhatsAppTemplateVersion.template_id == t.id, WhatsAppTemplateVersion.created_by == actor).limit(1)))


def submit(db: Session, user: User, t: WhatsAppTemplate) -> dict:
    """Send a local draft to Meta for review. Without a connection nothing happens and the template stays a local draft."""
    if t.origin_status != "LOCAL_DRAFT":
        raise HTTPException(409, detail={"code": "not_a_draft", "message": "Only a local draft can be submitted."})
    check = validate(content_of(t))
    if not check["ok"]:
        raise HTTPException(422, detail={"code": "invalid", "message": "Fix the template before submitting it.", "errors": check["errors"]})
    version = db.scalar(select(WhatsAppTemplateVersion).where(
        WhatsAppTemplateVersion.template_id == t.id, WhatsAppTemplateVersion.version == t.version))
    from app.services import approvals
    if (not approvals.attested(db, "wording", t, "approve", t.wording_approved_by, approvals.fingerprint("wording", t))
            or not t.wording_approved or not independent_wording(db, t, t.wording_approved_by)
            or not version or any(version.snapshot.get(k) != v for k, v in content_of(t).items())):
        raise HTTPException(409, detail={"code": "wording_not_approved", "message": "The hospital must approve the wording before it is sent to Meta."})
    client = build_client()
    if client is None:
        audit(db, user, "whatsapp_template.submit_blocked", "whatsapp_template", t.id, {"name": t.name, "reason": "not_connected"})
        return {"ok": False, "connected": False, "code": "not_connected", "template": out(t),
                "message": "WhatsApp is not connected for templates (WHATSAPP_ACCESS_TOKEN, WHATSAPP_WABA_ID and WHATSAPP_GRAPH_VERSION are needed). The template stays a local draft."}
    payload = {"name": t.name, "language": t.language, "category": t.category, "components": t.components}
    status, body = client.create(payload)
    if status >= 400 or status == 0:
        msg = _safe((body.get("error") or {}).get("error_user_msg") or (body.get("error") or {}).get("message") or f"Meta answered {status}")
        audit(db, user, "whatsapp_template.submit_failed", "whatsapp_template", t.id, {"name": t.name, "status": status, "error": msg})
        return {"ok": False, "connected": True, "code": "meta_refused", "message": msg, "template": out(t)}
    t.external_id = str(body.get("id") or "") or None
    t.meta_status = str(body.get("status") or "PENDING")
    set_origin(t, META_TO_ORIGIN.get(t.meta_status.upper(), "SUBMITTED"))
    t.submitted_by, t.submitted_at = user.id, utcnow()
    audit(db, user, "whatsapp_template.submit", "whatsapp_template", t.id, {"name": t.name, "language": t.language, "meta_template_id": t.external_id, "version": t.version})
    return {"ok": True, "connected": True, "template": out(t), "message": "Sent to Meta. Meta decides; use Sync to see the answer."}


def remote_content(r: dict) -> dict:
    comps = r.get("components") or []
    part = {str(c.get("type", "")).upper(): c for c in comps}
    body = part.get("BODY", {}).get("text", "")
    ex = ((part.get("BODY", {}).get("example") or {}).get("body_text") or [[]])[0]
    spec = [{"index": i, "name": f"variable_{i}", "example": str(ex[i - 1]) if i - 1 < len(ex) else ""} for i in sorted(set(indices(body)))]
    buttons = [{k: v for k, v in b.items() if k in ("type", "text", "url", "phone_number")} for b in (part.get("BUTTONS") or {}).get("buttons", [])]
    return {"name": r.get("name", ""), "language": r.get("language", ""), "category": str(r.get("category", "")).upper(),
            "header": part.get("HEADER", {}).get("text", "") if str(part.get("HEADER", {}).get("format", "TEXT")).upper() == "TEXT" else "",
            "body": body, "footer": part.get("FOOTER", {}).get("text", ""), "buttons": buttons, "variables": spec}


def managers(db: Session) -> list[User]:
    out_: list[User] = []
    for u in db.scalars(select(User).where(User.is_active.is_(True))):
        perms = (u.role.permissions if u.role else None) or []
        if "*" in perms or "whatsapp_templates.manage" in perms:
            out_.append(u)
    return out_


def _flag(db: Session, t: WhatsAppTemplate, flag: str, reason: str) -> None:
    """Record that a template stopped being usable: audit once and tell the people who manage templates."""
    t.availability_flag = flag
    audit(db, None, "whatsapp_template.unavailable", "whatsapp_template", t.id, {"name": t.name, "language": t.language, "flag": flag, "reason": reason})
    for u in managers(db):
        notify(db, u.id, "whatsapp_template", f"WhatsApp template {t.name} ({t.language}) is {flag}",
               f"{reason} Messages using this template are blocked until it is approved again.", link="/whatsapp-templates",
               entity_type="whatsapp_template", entity_id=t.id)


def sync(db: Session, user: User | None) -> dict:
    """Copy statuses (and templates that exist only at Meta) from Meta. Running it twice changes nothing the second time."""
    client = build_client()
    if client is None:
        return {"ok": False, "connected": False, "code": "not_connected", "message": "WhatsApp is not connected for templates. Nothing was changed."}
    status, remote, error = client.list_all()
    if status != 200:
        audit(db, user, "whatsapp_template.sync_failed", "whatsapp_template", "", {"status": status, "error": _safe(error)})
        return {"ok": False, "connected": True, "code": "meta_refused", "message": _safe(error) or f"Meta answered {status}"}
    now = utcnow()
    local = {(t.name, t.language): t for t in db.scalars(select(WhatsAppTemplate))}
    seen: set[tuple[str, str]] = set()
    counts = {"imported": 0, "updated": 0, "unchanged": 0, "missing": 0}
    for r in remote:
        key = (r.get("name", ""), r.get("language", ""))
        if not key[0] or not key[1]:
            continue
        seen.add(key)
        meta_word = str(r.get("status") or "").upper()
        origin = META_TO_ORIGIN.get(meta_word, "DISABLED")
        reason = str(r.get("rejected_reason") or "")
        reason = "" if reason.upper() == "NONE" else reason
        t = local.get(key)
        if t is None:
            t = WhatsAppTemplate(version=1, wording_approved=True, created_by=None)
            apply_content(t, remote_content(r))
            t.name, t.language = key
            db.add(t)
            db.flush()
            db.add(snapshot(t, user, "Imported from Meta"))
            counts["imported"] += 1
            previous, fresh = None, True
        else:
            if t.origin_status == "LOCAL_DRAFT":
                counts["unchanged"] += 1  # a local draft that shares a name with a Meta template: local work is never overwritten
                continue
            previous, fresh = t.origin_status, False
        before = (t.origin_status, t.meta_status, t.rejected_reason or "", t.external_id, t.missing_at_meta, t.category)
        t.external_id = str(r.get("id") or t.external_id or "") or None
        t.meta_status = meta_word or None
        t.rejected_reason = reason if origin == "REJECTED" else ""
        t.category = str(r.get("category") or t.category).upper() or t.category
        t.last_synced_at, t.missing_at_meta = now, False
        set_origin(t, origin)
        if origin in ("PAUSED", "DISABLED"):
            if t.availability_flag != origin.lower():
                _flag(db, t, origin.lower(), f"Meta reports the status {meta_word}.")
        else:
            t.availability_flag = ""
        if not fresh:
            after = (t.origin_status, t.meta_status, t.rejected_reason or "", t.external_id, t.missing_at_meta, t.category)
            if before != after:
                counts["updated"] += 1
                audit(db, user, "whatsapp_template.status_change", "whatsapp_template", t.id,
                      {"name": t.name, "language": t.language, "from": previous, "to": origin, "meta_status": meta_word, "rejected_reason": t.rejected_reason})
            else:
                counts["unchanged"] += 1
    for key, t in local.items():
        if key in seen or t.origin_status == "LOCAL_DRAFT" or not (t.external_id or t.submitted_at):
            continue
        if not t.missing_at_meta:
            t.missing_at_meta = True
            counts["missing"] += 1
            _flag(db, t, "missing", "Meta no longer lists this template.")
    audit(db, user, "whatsapp_template.sync", "whatsapp_template", "", {**counts, "seen": len(remote)})
    return {"ok": True, "connected": True, **counts, "message": f"{len(remote)} template(s) read from Meta."}


def availability(db: Session) -> dict:
    """What the setup centre and the Templates page warn about."""
    flagged = db.scalars(select(WhatsAppTemplate).where(WhatsAppTemplate.availability_flag != "")).all()
    return {"flagged": [{"id": t.id, "name": t.name, "language": t.language, "flag": t.availability_flag} for t in flagged],
            "approved": db.scalar(select(func.count()).select_from(WhatsAppTemplate).where(WhatsAppTemplate.origin_status == "APPROVED", WhatsAppTemplate.availability_flag == "")) or 0}


def blocked_reason(db: Session, name: str, language: str | None = None) -> str | None:
    """Used by reminders and workflows that name a template: why it must not be sent, or None. An unknown name is not blocked
    (it may exist only at Meta); a known one must be usable in at least one language."""
    rows = db.scalars(select(WhatsAppTemplate).where(WhatsAppTemplate.name == name)).all()
    if language:
        scoped = [t for t in rows if t.language.split("_")[0].lower() == language.split("_")[0].lower()]
        rows = scoped or rows
    if not rows or any(usable(t) for t in rows):
        return None
    t = rows[0]
    return f"The template {name} is {t.availability_flag or t.origin_status.replace('_', ' ').lower()}."


# ---------------------------------------------------------------- the 24-hour window
def window_info(conv: Conversation, now=None) -> dict:
    s = get_settings()
    now = now or utcnow()
    if conv.channel != "whatsapp":
        return {"applies": False, "state": "not_applicable", "seconds_left": None, "expires_at": None, "enforced": False, "live": False, "simulated": False}
    simulated = (not s.whatsapp_live_enabled) or conv.is_synthetic or conv.is_test or bool(conv.contact and conv.contact.is_synthetic)
    last = conv.last_inbound_at
    left = (SERVICE_WINDOW - (now - last)) if last else timedelta(0)
    state = "closed" if left <= timedelta(0) else "closing_soon" if left <= CLOSING_SOON else "open"
    # A real contact in a non-live setup is held to the same rule so that training matches the real thing; demo data is not.
    enforced = bool(s.whatsapp_live_enabled or not (conv.is_synthetic or conv.is_test))
    return {"applies": True, "state": state, "seconds_left": max(int(left.total_seconds()), 0), "enforced": enforced,
            "expires_at": (last + SERVICE_WINDOW).isoformat() if last else None, "live": bool(s.whatsapp_live_enabled), "simulated": simulated}


def free_text_refusal(conv: Conversation) -> dict | None:
    w = window_info(conv)
    if w["applies"] and w["enforced"] and w["state"] == "closed":
        return {"code": "whatsapp_window_closed", "message": "Outside WhatsApp's 24-hour customer service window: an approved template message is required. Use \"Send an approved template\"."}
    return None


# ---------------------------------------------------------------- sending a template from the Inbox
def contact_lang(conv: Conversation) -> str:
    return (conv.contact.preferred_language or conv.language or "en").split("_")[0].lower()


def autofill(db: Session, conv: Conversation, t: WhatsAppTemplate) -> dict[str, str]:
    """Suggested values by variable index, from what the application already knows. Staff can edit every one."""
    contact = conv.contact
    name = (contact.display_name or "").strip()
    appt = db.scalars(select(Appointment).join(AppointmentSlot, Appointment.slot_id == AppointmentSlot.id)
                      .where(Appointment.contact_id == contact.id, Appointment.status == "booked", AppointmentSlot.start_at >= utcnow())
                      .order_by(AppointmentSlot.start_at)).first()
    known = {"patient_first_name": name.split()[0] if name else "", "patient_name": name, "hospital_name": get_settings().hospital_name}
    if appt:
        st = appt.slot.start_at
        known.update({"appointment_date": st.strftime("%d/%m/%Y"), "appointment_time": st.strftime("%H:%M"),
                      "department": (appt.slot.department.name_fr if contact_lang(conv) == "fr" else appt.slot.department.name_en)})
    return {str(v["index"]): known.get(v.get("name", ""), "") for v in t.variable_spec or []}


def clean_param(value: str) -> str:
    """UNVERIFIED rule, applied defensively: no new lines or tabs and no run of more than three spaces in a filled-in value."""
    return re.sub(r" {4,}", "   ", re.sub(r"[\r\n\t]+", " ", str(value or ""))).strip()


def send_problems(db: Session, conv: Conversation, user: User, t: WhatsAppTemplate | None, values: dict[str, str]) -> list[dict]:
    """Every reason this message must not go out. Used by the check endpoint and, again, by the send itself."""
    p: list[dict] = []
    contact = conv.contact
    if conv.channel != "whatsapp":
        p.append(err("conversation", "not_whatsapp", "This conversation is not on WhatsApp."))
    if conv.status in ("resolved", "closed"):
        p.append(err("conversation", "conversation_resolved", "The conversation is resolved."))
    if conv.control != "human" or conv.assigned_user_id != user.id:
        p.append(err("conversation", "not_in_control", "Take over the conversation before sending."))
    phone = contact.phone or ""
    if phone.startswith(("web:", "pg:")) or not PHONE_OK.match(phone):
        p.append(err("contact", "phone_invalid", "The contact has no valid WhatsApp number."))
    if contact.consent_status == "opted_out":
        p.append(err("contact", "opted_out", "The patient has opted out. Nothing may be sent."))
    from app.services import chat_state
    if chat_state.is_blocked(db, contact.id):
        p.append(err("contact", "blocked", "This contact is blocked. Unblock them before writing."))
    elif contact.consent_status != "opted_in":
        p.append(err("contact", "no_consent", "No WhatsApp consent is recorded for this patient."))
    if t is None:
        p.append(err("template", "template_not_found", "Template not found."))
        return p
    if t.origin_status != "APPROVED":
        p.append(err("template", "template_not_approved", f"This template is {t.origin_status.replace('_', ' ').lower()}, not approved by Meta."))
    elif not usable(t):
        p.append(err("template", "template_unavailable", f"This template is {t.availability_flag or 'unavailable'} at Meta and cannot be sent."))
    if t.language.split("_")[0].lower() != contact_lang(conv):
        p.append(err("template", "language_mismatch", f"The template is in {t.language} but the patient's language is {contact_lang(conv)}."))
    for v in t.variable_spec or []:
        val = clean_param(values.get(str(v["index"]), ""))
        if not val:
            p.append(err(f"values.{v['index']}", "variable_missing", f"Fill in {v.get('name', v['index'])}."))
        elif len(val) > PARAM_MAX_LEN:
            p.append(err(f"values.{v['index']}", "variable_too_long", f"{v.get('name', v['index'])} is longer than {PARAM_MAX_LEN} characters."))
    return p


def live_sender():
    """The real sender. Tests replace this function so that nothing leaves the machine."""
    s = get_settings()
    return WhatsAppCloudSender(s.whatsapp_access_token, s.whatsapp_phone_number_id, s.whatsapp_graph_version)


def refuse(problems: list[dict]) -> HTTPException:
    status = 422 if all(x["code"].startswith("variable_") for x in problems) else 409
    return HTTPException(status, detail={"code": problems[0]["code"], "message": problems[0]["message"], "problems": problems})


def send_template(db: Session, conv: Conversation, user: User, t: WhatsAppTemplate | None, values: dict[str, str],
                  idempotency_key: str = "", retry_of: str | None = None) -> tuple[Message, bool]:
    """Returns (message, created). A repeated idempotency key returns the first message and sends nothing."""
    problems = send_problems(db, conv, user, t, values)
    if problems:
        audit(db, user, "whatsapp_template.send_refused", "conversation", conv.id, {"template": t.name if t else None, "codes": [x["code"] for x in problems]})
        db.commit()
        raise refuse(problems)
    assert t is not None
    vals = {int(k): clean_param(v) for k, v in values.items() if str(k).isdigit()}
    ordered = [vals[i] for i in sorted(set(indices(t.body_text)))]
    components = [{"type": "body", "parameters": [{"type": "text", "text": v} for v in ordered]}] if ordered else None
    s = get_settings()
    contact = conv.contact
    claim = None
    if retry_of:
        idempotency_key = "retry:" + retry_of
    if not idempotency_key.strip() and s.whatsapp_live_enabled and not (conv.is_synthetic or conv.is_test or contact.is_synthetic):
        raise HTTPException(422, "Live template sends require an idempotency key")
    if idempotency_key:
        claim, existing = reserve(db, conv.id, "template", idempotency_key, [user.id, t.id, t.version, vals, retry_of])
        if existing:
            return existing, False
        # Committing the claim released transaction locks. Recheck all delivery conditions.
        from app.services import approvals
        previous = (t.version, t.name, t.language, contact.id, contact.phone)
        conv = approvals.locked(db, Conversation, conv.id)
        t = approvals.locked(db, WhatsAppTemplate, t.id)
        contact = conv.contact
        db.refresh(contact)
        if previous != (t.version, t.name, t.language, contact.id, contact.phone):
            raise HTTPException(409, "Destination or template changed during delivery")
        problems = send_problems(db, conv, user, t, values)
        if problems:
            raise refuse(problems)
    if conv.is_synthetic or conv.is_test or contact.is_synthetic or not s.whatsapp_live_enabled:
        result = {"ok": True, "external_id": None, "status": "simulated"}
    else:
        try:
            result = live_sender().send_template(contact.phone, t.name, t.language, components)
        except Exception as exc:  # noqa: BLE001 - recorded on the message, never raised to the caller
            log.exception("template send failed")
            result = {"ok": False, "external_id": None, "status": "unknown", "error": "Delivery outcome unknown", "retryable": False}
    if "timeout" in str(result.get("error", "")).lower() or result.get("status") == "unknown":
        result.update(status="unknown", retryable=False)
    meta = {"kind": "template", "template_id": t.id, "template_name": t.name, "template_language": t.language, "template_version": t.version,
            "values": {str(k): v for k, v in vals.items()}, "idempotency_key": idempotency_key or None,
            "simulated": result["status"] == "simulated"}
    if result.get("error"):
        meta["delivery_error"] = _safe(result["error"])
        meta["retryable"] = bool(result.get("retryable"))
    if retry_of:
        meta["retry_of"] = retry_of
    m = Message(conversation_id=conv.id, direction="out", sender_type="agent", sender_user_id=user.id, body=render_text(t.body_text, vals),
                external_id=result.get("external_id"), delivery_status=result["status"], meta=meta)
    db.add(m)
    conv.status, conv.unread, conv.updated_at = "in_progress", 0, utcnow()
    db.flush()
    if claim is not None:
        claim.message_id = m.id
    audit(db, user, "whatsapp_template.send", "conversation", conv.id,
          {"template": t.name, "language": t.language, "version": t.version, "message_id": m.id, "result": result["status"], "contact_id": contact.id})
    return m, True


def retry_message(db: Session, conv: Conversation, user: User, message_id: str) -> Message:
    """Send a failed template message again, only when the failure was temporary and only on an explicit request."""
    old = db.get(Message, message_id)
    if old is None or old.conversation_id != conv.id or (old.meta or {}).get("kind") != "template":
        raise HTTPException(404, "Template message not found")
    meta = dict(old.meta or {})
    if old.delivery_status != "failed":
        raise HTTPException(409, detail={"code": "not_failed", "message": "Only a failed message can be sent again."})
    if not meta.get("retryable") or meta.get("retried_by"):
        raise HTTPException(409, detail={"code": "not_retryable", "message": "This failure will not be fixed by sending it again. Check the reason shown, or send a new message."})
    t = db.get(WhatsAppTemplate, meta.get("template_id", ""))
    if not t or t.version != meta.get("template_version"):
        raise HTTPException(409, "The original template version is no longer available")
    m, _ = send_template(db, conv, user, t, meta.get("values") or {}, retry_of=old.id)
    meta["retried_by"] = m.id
    old.meta = meta
    audit(db, user, "whatsapp_template.retry", "conversation", conv.id, {"message_id": old.id, "new_message_id": m.id})
    return m


# ---------------------------------------------------------------- hospital starter templates (local drafts only)
def _v(*rows) -> list[dict]:
    return [{"index": i + 1, "name": n, "example": e} for i, (n, e) in enumerate(rows)]


OPT_OUT = {"en": "Reply STOP to unsubscribe", "fr": "Répondez STOP pour vous désabonner"}
HOSPITAL = "Magrabi ICO Cameroon Eye Institute"
SEEDS: list[dict] = [
    {"key": "appointment_confirmation", "category": "UTILITY", "en": {
        "body": "Hello {{1}}, your appointment at the " + HOSPITAL + " is confirmed for {{2}} at {{3}}, {{4}}. If you cannot come, please contact us to choose another time. Thank you.",
        "vars": _v(("patient_first_name", "Amina"), ("appointment_date", "Monday 12 January"), ("appointment_time", "09:30"), ("department", "Reception"))},
     "fr": {"body": "Bonjour {{1}}, votre rendez-vous à l'" + HOSPITAL + " est confirmé le {{2}} à {{3}}, {{4}}. Si vous ne pouvez pas venir, merci de nous contacter pour choisir un autre horaire. Merci.",
            "vars": _v(("patient_first_name", "Amina"), ("appointment_date", "lundi 12 janvier"), ("appointment_time", "09:30"), ("department", "Accueil"))}},
    {"key": "appointment_reminder", "category": "UTILITY", "en": {
        "body": "Hello {{1}}, this is a reminder of your appointment at the " + HOSPITAL + " on {{2}} at {{3}}, {{4}}. Please contact us if you need to change it.",
        "vars": _v(("patient_first_name", "Amina"), ("appointment_date", "Monday 12 January"), ("appointment_time", "09:30"), ("department", "Reception"))},
     "fr": {"body": "Bonjour {{1}}, nous vous rappelons votre rendez-vous à l'" + HOSPITAL + " le {{2}} à {{3}}, {{4}}. Merci de nous contacter si vous devez le modifier.",
            "vars": _v(("patient_first_name", "Amina"), ("appointment_date", "lundi 12 janvier"), ("appointment_time", "09:30"), ("department", "Accueil"))}},
    {"key": "appointment_rescheduling", "category": "UTILITY", "en": {
        "body": "Hello {{1}}, your appointment at the " + HOSPITAL + " has been moved to {{2}} at {{3}}. Please reply or call us if this time does not suit you.",
        "vars": _v(("patient_first_name", "Amina"), ("appointment_date", "Tuesday 13 January"), ("appointment_time", "10:00"))},
     "fr": {"body": "Bonjour {{1}}, votre rendez-vous à l'" + HOSPITAL + " a été déplacé au {{2}} à {{3}}. Merci de répondre ou de nous appeler si cet horaire ne vous convient pas.",
            "vars": _v(("patient_first_name", "Amina"), ("appointment_date", "mardi 13 janvier"), ("appointment_time", "10:00"))}},
    {"key": "missed_appointment_followup", "category": "UTILITY", "en": {
        "body": "Hello {{1}}, we noticed that you could not attend your appointment on {{2}}. Please contact the " + HOSPITAL + " to choose a new time. We are happy to help.",
        "vars": _v(("patient_first_name", "Amina"), ("appointment_date", "Monday 12 January"))},
     "fr": {"body": "Bonjour {{1}}, nous avons constaté que vous n'avez pas pu vous présenter à votre rendez-vous du {{2}}. Merci de contacter l'" + HOSPITAL + " pour choisir un nouvel horaire. Nous restons à votre disposition.",
            "vars": _v(("patient_first_name", "Amina"), ("appointment_date", "lundi 12 janvier"))}},
    {"key": "optical_order_collection", "category": "UTILITY", "en": {
        "body": "Hello {{1}}, your optical order {{2}} is ready for collection at {{3}}. Please bring your order receipt.",
        "vars": _v(("patient_first_name", "Amina"), ("order_reference", "OPT-1042"), ("location", "the optical shop"))},
     "fr": {"body": "Bonjour {{1}}, votre commande d'optique {{2}} est prête à être retirée à {{3}}. Merci de vous munir de votre reçu de commande.",
            "vars": _v(("patient_first_name", "Amina"), ("order_reference", "OPT-1042"), ("location", "la boutique d'optique"))}},
    {"key": "surgery_update_notice", "category": "UTILITY", "en": {
        "body": "Hello, there is an update on your surgery file at the " + HOSPITAL + ". Reply STATUS to see it securely.", "vars": []},
     "fr": {"body": "Bonjour, il y a du nouveau sur votre dossier d'intervention à l'" + HOSPITAL + ". Répondez STATUT pour le voir en toute sécurité.", "vars": []}},
    {"key": "optical_ready_notice", "category": "UTILITY", "en": {
        "body": "Hello, your glasses are ready for collection at the optical shop of the " + HOSPITAL + ". Please bring your order receipt.", "vars": []},
     "fr": {"body": "Bonjour, vos lunettes sont prêtes à être retirées à la boutique d'optique de l'" + HOSPITAL + ". Merci de vous munir de votre reçu de commande.", "vars": []}},
    {"key": "administrative_followup", "category": "UTILITY", "en": {
        "body": "Hello {{1}}, the administration of the " + HOSPITAL + " would like to speak with you about a pending administrative matter. Please call us or reply to this message at a convenient time.",
        "vars": _v(("patient_first_name", "Amina"))},
     "fr": {"body": "Bonjour {{1}}, l'administration de l'" + HOSPITAL + " souhaite vous parler d'une démarche administrative en attente. Merci de nous appeler ou de répondre à ce message à un moment qui vous convient.",
            "vars": _v(("patient_first_name", "Amina"))}},
    {"key": "hospital_announcement", "category": "MARKETING", "footer": True, "en": {
        "body": "Hello {{1}}, an announcement from the " + HOSPITAL + ": {{2}}. Thank you for your trust.",
        "vars": _v(("patient_first_name", "Amina"), ("announcement_text", "the hospital will be closed on Friday for a public holiday"))},
     "fr": {"body": "Bonjour {{1}}, une annonce de l'" + HOSPITAL + " : {{2}}. Merci de votre confiance.",
            "vars": _v(("patient_first_name", "Amina"), ("announcement_text", "l'hôpital sera fermé vendredi pour un jour férié"))}},
    {"key": "callback_notification", "category": "UTILITY", "en": {
        "body": "Hello {{1}}, we tried to reach you by telephone. A member of our team will call you back {{2}}. You may also reply to this message.",
        "vars": _v(("patient_first_name", "Amina"), ("callback_time", "today between 2 pm and 4 pm"))},
     "fr": {"body": "Bonjour {{1}}, nous avons essayé de vous joindre par téléphone. Un membre de notre équipe vous rappellera {{2}}. Vous pouvez aussi répondre à ce message.",
            "vars": _v(("patient_first_name", "Amina"), ("callback_time", "aujourd'hui entre 14 h et 16 h"))}},
    {"key": "patient_satisfaction_survey", "category": "MARKETING", "footer": True, "en": {
        "body": "Hello {{1}}, thank you for visiting the " + HOSPITAL + ". We would value your opinion: please reply with a number from 1 (poor) to 5 (excellent) about your visit.",
        "vars": _v(("patient_first_name", "Amina"))},
     "fr": {"body": "Bonjour {{1}}, merci de votre visite à l'" + HOSPITAL + ". Votre avis nous importe : répondez par un chiffre de 1 (mauvais) à 5 (excellent) pour évaluer votre visite.",
            "vars": _v(("patient_first_name", "Amina"))}},
]


def seed_templates(db: Session, user: User | None = None) -> dict:
    """Create the starter templates as LOCAL_DRAFT, never as approved. Safe to run again: existing ones are left alone.
    Not called at start-up: an administrator runs it (button or test). The wording is a proposal that the hospital must approve."""
    created, existing = [], 0
    for item in SEEDS:
        for lang in ("en", "fr"):
            key = f"{item['key']}:{lang}"
            if db.scalar(select(WhatsAppTemplate.id).where(WhatsAppTemplate.seed_key == key)) or duplicate_exists(db, item["key"], lang):
                existing += 1
                continue
            raw = {"name": item["key"], "language": lang, "category": item["category"], "body": item[lang]["body"], "variables": item[lang]["vars"],
                   "footer": OPT_OUT[lang] if item.get("footer") else ""}
            if not validate(raw)["ok"]:  # a bad starter template is a code defect: fail loudly rather than store it
                raise ValueError(f"starter template {key} is invalid: {validate(raw)['errors']}")
            t = create_draft(db, user, raw, seed_key=key, note="Starter wording, needs hospital approval")
            created.append(t.id)
    audit(db, user, "whatsapp_template.seed", "whatsapp_template", "", {"created": len(created), "existing": existing})
    return {"created": len(created), "existing": existing, "ids": created}
