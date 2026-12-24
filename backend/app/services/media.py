"""Images, documents and voice notes in conversations.

Files are kept under UPLOAD_DIR/media, named by id, and only reachable through an authorised request. The type is decided
from the first bytes of the file, never from its name or the type the sender declares.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import uuid
from pathlib import Path

import httpx
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import MessageMedia

log = logging.getLogger("micei.media")
MAX_BYTES = {"image": 8_000_000, "document": 10_000_000, "audio": 12_000_000}
MAX_VOICE_MS = 5 * 60 * 1000


def media_dir() -> Path:
    p = Path(get_settings().upload_dir) / "media"
    p.mkdir(parents=True, exist_ok=True)
    return p


def sniff(data: bytes) -> tuple[str, str, str] | None:
    """(kind, content type, extension) from the first bytes, or None when the type is not accepted."""
    h = data[:16]
    if h.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image", "image/png", ".png"
    if h.startswith(b"\xff\xd8\xff"):
        return "image", "image/jpeg", ".jpg"
    if h[:4] == b"RIFF" and h[8:12] == b"WEBP":
        return "image", "image/webp", ".webp"
    if h.startswith(b"%PDF-"):
        return "document", "application/pdf", ".pdf"
    if h.startswith(b"PK\x03\x04") and b"word/" in data[:4096]:
        return "document", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", ".docx"
    if h.startswith(b"\x1aE\xdf\xa3"):
        return "audio", "audio/webm", ".webm"
    if h.startswith(b"OggS"):
        return "audio", "audio/ogg", ".ogg"
    if h[:3] == b"ID3" or h[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return "audio", "audio/mpeg", ".mp3"
    if h[:4] == b"RIFF" and h[8:12] == b"WAVE":
        return "audio", "audio/wav", ".wav"
    if h[4:8] == b"ftyp":
        return "audio", "audio/mp4", ".m4a"
    if data[:1000] and b"\x00" not in data[:1000] and _texty(data):
        return "document", "text/plain", ".txt"
    return None


def _texty(data: bytes) -> bool:
    try:
        data.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def clean_name(name: str, ext: str) -> str:
    base = re.sub(r"[^\w .()\-]", "_", os.path.basename((name or "").replace("\\", "/"))).strip(". ")[:120]
    stem = os.path.splitext(base)[0] or "file"
    return stem + ext


def clean_waveform(raw) -> list[int]:
    try:
        values = json.loads(raw) if isinstance(raw, str) else list(raw or [])
        return [max(0, min(100, int(v))) for v in values][:64]
    except (TypeError, ValueError):
        return []


def store(db: Session, message_id: str, filename: str, data: bytes, *, duration_ms: int = 0, waveform=None,
          external_media_id: str | None = None, allow: tuple[str, ...] = ("image", "document", "audio")) -> MessageMedia:
    found = sniff(data) if data else None
    if found is None:
        raise HTTPException(415, "Only images (PNG, JPG, WebP), documents (PDF, DOCX, TXT) and voice notes can be attached")
    kind, content_type, ext = found
    if kind not in allow:
        raise HTTPException(415, "This kind of file cannot be sent here")
    if len(data) > MAX_BYTES[kind]:
        raise HTTPException(413, f"A {kind} file can be at most {MAX_BYTES[kind] // 1_000_000} MB")
    if kind == "audio" and duration_ms > MAX_VOICE_MS:
        raise HTTPException(413, "A voice note can last at most 5 minutes")
    row = MessageMedia(id=uuid.uuid4().hex, message_id=message_id, kind=kind, filename=clean_name(filename, ext),
                       content_type=content_type, size=len(data), sha256=hashlib.sha256(data).hexdigest(),
                       duration_ms=max(0, min(int(duration_ms or 0), MAX_VOICE_MS)), waveform=clean_waveform(waveform) if kind == "audio" else [],
                       external_media_id=external_media_id, transcript_status="none" if kind != "audio" else "pending")
    (media_dir() / row.id).write_bytes(data)
    db.add(row)
    return row


def read(row: MessageMedia) -> bytes:
    return (media_dir() / row.id).read_bytes()


def media_out(row: MessageMedia) -> dict:
    return {"id": row.id, "kind": row.kind, "filename": row.filename, "content_type": row.content_type, "size": row.size,
            "duration_ms": row.duration_ms, "waveform": row.waveform or [], "transcript": row.transcript or "",
            "transcript_status": row.transcript_status}


def for_messages(db: Session, ids: list[str]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    if ids:
        for r in db.scalars(select(MessageMedia).where(MessageMedia.message_id.in_(ids)).order_by(MessageMedia.created_at)):
            out.setdefault(r.message_id, []).append(media_out(r))
    return out


# ------------------------------------------------------------ speech to text
def transcription_configured() -> bool:
    s = get_settings()
    return bool(s.stt_api_url and s.stt_api_key)


def transcribe(row: MessageMedia, client: httpx.Client | None = None) -> str:
    """Send the voice note to the configured speech-to-text service (OpenAI-compatible) and keep the text.

    Nothing leaves the server unless STT_API_URL and STT_API_KEY are both set, which is an explicit hospital decision:
    a voice note is patient data. Without them the note stays unread by the AI and goes to a person.
    """
    s = get_settings()
    from app.core import pilot
    if pilot.ai_mode() != "demo" or not transcription_configured():
        row.transcript_status = "unavailable"
        return ""
    try:
        with (client or httpx.Client(timeout=60)) as c:
            r = c.post(s.stt_api_url, headers={"Authorization": f"Bearer {s.stt_api_key}"},
                       data={"model": s.stt_model}, files={"file": (row.filename, read(row), row.content_type)})
            r.raise_for_status()
            text = str(r.json().get("text", "")).strip()[:4000]
    except Exception:  # noqa: BLE001 - a failed transcription must never lose the voice note
        log.warning("transcription failed for %s", row.id)
        row.transcript_status = "failed"
        return ""
    row.transcript, row.transcript_status = text, "done" if text else "failed"
    return text


# ------------------------------------------------------------ inbound
LABEL = {"image": "Photo", "document": "Document", "audio": "Voice note"}


def attach_inbound(db: Session, message, files: list[dict]) -> None:
    """Keep what the patient sent. The text of a voice note is read by the AI only when a transcript exists."""
    rows = [store(db, message.id, f.get("filename", ""), f["data"], duration_ms=f.get("duration_ms", 0), waveform=f.get("waveform"),
                  external_media_id=f.get("external_media_id")) for f in files[:5]]
    text = (message.body or "").strip()
    for r in rows:
        if r.kind == "audio":
            spoken = transcribe(r)
            text = text or spoken
    label = ", ".join(LABEL[r.kind] for r in rows)
    message.meta = {**(message.meta or {}), "media_label": label, "readable": bool(text)}
    message.body = text or label


def readable(message) -> bool:
    return bool((message.meta or {}).get("readable"))
