"""One place that decides which AI provider does which job, how long it may take, what happens when it fails, and whether it runs at all.

Every task is independent: the patient chatbot can use one model, summaries another, speech-to-text a third.
Rules that protect patients:
  * A task with no choice made uses the default provider, as before.
  * A fallback is only ever a provider the administrator listed for that task. Nothing falls back silently.
  * A fallback that sends text outside this server is used only if the primary already does, or the administrator allowed it for the task.
  * If every provider fails or the task is switched off, the caller gets a ProviderError and the conversation carries on with staff.
"""
from __future__ import annotations

import concurrent.futures
import time
from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.providers import ChatMessage, LLMResult, ProviderError
from app.core.security import utcnow
from app.db.models import AIProviderConfig
from app.services.common import get_setting, set_setting

# key -> (label, what it needs, does a feature call a model for it today)
TASKS: dict[str, tuple[str, str, bool]] = {
    "chatbot": ("Patient chatbot", "chat", True),
    "rag": ("Answers from approved documents", "chat", True),
    "embeddings": ("Embeddings", "embedding", False),
    "summarization": ("Conversation summaries", "chat", True),
    "sentiment": ("Sentiment analysis", "chat", False),
    "intent": ("Intent detection", "chat", False),
    "speech_to_text": ("Speech to text", "audio", False),
    "text_to_speech": ("Text to speech", "audio", False),
    "translation": ("Translation", "chat", False),
    "agent_assist": ("Agent assistance", "chat", True),
    "newsletter": ("Newsletter drafts", "chat", True),
}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "ollama"}
DEFAULTS = {"enabled": True, "provider_id": None, "model": "", "timeout_s": 20, "retries": 1, "fallback_ids": [], "allow_external_fallback": False, "min_confidence": None}


def is_local(row: AIProviderConfig | None) -> bool:
    """True when text stays on this server or the hospital network: the mock, or an address on this machine."""
    if row is None or row.kind == "mock":
        return True
    host = (urlsplit(row.base_url or "").hostname or "").lower()
    return host in LOCAL_HOSTS


def config(db: Session, task: str) -> dict:
    if task not in TASKS:
        raise KeyError(task)
    saved = (get_setting(db, "ai_tasks") or {}).get(task) or {}
    return {**DEFAULTS, **saved}


def validate(db: Session, task: str, body: dict) -> dict:
    """The cleaned settings, or ValueError with a plain message."""
    out = {**config(db, task)}
    if "enabled" in body:
        out["enabled"] = bool(body["enabled"])
    if "allow_external_fallback" in body:
        out["allow_external_fallback"] = bool(body["allow_external_fallback"])
    if "model" in body:
        out["model"] = str(body["model"])[:160]
    if "timeout_s" in body:
        if not isinstance(body["timeout_s"], int) or not 1 <= body["timeout_s"] <= 120:
            raise ValueError("The time limit must be between 1 and 120 seconds")
        out["timeout_s"] = body["timeout_s"]
    if "retries" in body:
        if not isinstance(body["retries"], int) or not 0 <= body["retries"] <= 3:
            raise ValueError("Retries must be between 0 and 3")
        out["retries"] = body["retries"]
    if "min_confidence" in body:
        v = body["min_confidence"]
        if v is not None and (not isinstance(v, (int, float)) or not 0 <= v <= 1):
            raise ValueError("The confidence threshold must be between 0 and 1")
        out["min_confidence"] = v
    ids = set(db.scalars(select(AIProviderConfig.id)).all())
    if "provider_id" in body:
        if body["provider_id"] is not None and body["provider_id"] not in ids:
            raise ValueError("That provider does not exist")
        out["provider_id"] = body["provider_id"]
    if "fallback_ids" in body:
        fb = body["fallback_ids"]
        if not isinstance(fb, list) or len(fb) > 3 or any(x not in ids for x in fb) or len(set(fb)) != len(fb):
            raise ValueError("Choose up to three different providers that exist")
        if out["provider_id"] in fb:
            raise ValueError("A provider cannot be its own fallback")
        out["fallback_ids"] = fb
    return out


def save(db: Session, task: str, cfg: dict) -> None:
    allsets = dict(get_setting(db, "ai_tasks") or {})
    allsets[task] = {k: cfg[k] for k in DEFAULTS}
    set_setting(db, "ai_tasks", allsets)


def chain(db: Session, task: str) -> list[AIProviderConfig]:
    """The primary provider then the allowed fallbacks, in order."""
    cfg = config(db, task)
    primary = db.get(AIProviderConfig, cfg["provider_id"]) if cfg["provider_id"] else db.scalar(select(AIProviderConfig).where(AIProviderConfig.is_default.is_(True)))
    rows = [primary] if primary else []
    for fid in cfg["fallback_ids"]:
        fb = db.get(AIProviderConfig, fid)
        if fb and fb.id not in {r.id for r in rows}:
            if is_local(fb) or cfg["allow_external_fallback"] or (rows and not is_local(rows[0])):
                rows.append(fb)
    return rows


def record_health(row: AIProviderConfig, ok: bool, latency_ms: int, error: str = "") -> None:
    h = dict(row.last_health or {})
    now = utcnow().isoformat()
    h["ok"] = ok
    h["latency_ms"] = latency_ms
    h["checked_at"] = now
    h["recent_ok"] = int(h.get("recent_ok", 0)) + (1 if ok else 0)
    h["recent_fail"] = int(h.get("recent_fail", 0)) + (0 if ok else 1)
    if ok:
        h["last_ok_at"] = now
        h.pop("error", None)
    else:
        h["error"] = error[:300]
        h["last_error_at"] = now
    row.last_health = h


class TaskProvider:
    """Looks like one provider to the rest of the code. Tries the chain with a time limit and retries; raises ProviderError if nothing answers."""

    def __init__(self, db: Session, task: str, build, allow_external: bool = False):
        self.db, self.task, self._build = db, task, build
        self.cfg = config(db, task)
        from app.core import pilot
        self.rows = chain(db, task)
        if pilot.ai_mode() == "1":
            self.rows = []
            self.cfg = {**self.cfg, "enabled": False}
        elif pilot.ai_mode() != "demo" and not allow_external:  # allow_external is for jobs that send no patient text, such as newsletter drafts
            self.rows = [row for row in self.rows if is_local(row)]
        first = self._build(self.rows[0]) if self.rows else self._build(None)
        self.kind = first.kind
        self.capabilities = first.capabilities
        self.used: AIProviderConfig | None = self.rows[0] if self.rows else None

    def __getattr__(self, name):
        return getattr(self._build(self.rows[0] if self.rows else None), name)

    def health(self) -> dict:
        return self._build(self.rows[0] if self.rows else None).health()

    def chat(self, system: str, messages: list[ChatMessage], **kw) -> LLMResult:
        if not self.cfg["enabled"]:
            raise ProviderError("This AI task is switched off")
        if not self.rows:  # nothing configured: the built-in mock stands in, as it always has
            return self._build(None).chat(system, messages, **kw)
        last: Exception | None = None
        for row in self.rows:
            provider = self._build(row)
            if self.cfg["model"] and row.id == self.rows[0].id and "model" not in kw:
                kw = {**kw, "model": self.cfg["model"]}
            for _ in range(self.cfg["retries"] + 1):
                t0 = time.monotonic()
                pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
                try:
                    result = pool.submit(provider.chat, system, messages, **kw).result(timeout=self.cfg["timeout_s"])
                    record_health(row, True, int((time.monotonic() - t0) * 1000))
                    self.used = row
                    return result
                except concurrent.futures.TimeoutError:
                    last = ProviderError(f"No answer within {self.cfg['timeout_s']} seconds")
                except Exception as exc:  # noqa: BLE001
                    last = exc
                finally:
                    pool.shutdown(wait=False, cancel_futures=True)
                record_health(row, False, int((time.monotonic() - t0) * 1000), str(last))
        raise ProviderError(str(last) if last else "No AI provider is available") from None


def provider_for(db: Session, task: str, allow_external: bool = False) -> TaskProvider:
    from app.services.conversation import provider_from_row  # late: conversation imports this module's users
    return TaskProvider(db, task, provider_from_row, allow_external)


def describe(db: Session, task: str) -> dict:
    label, needs, wired = TASKS[task]
    cfg = config(db, task)
    rows = chain(db, task)
    return {"task": task, "label": label, "needs": needs, "feature_uses_model": wired, **cfg,
            "chain": [{"id": r.id, "name": r.name, "kind": r.kind, "model": (cfg["model"] if i == 0 and cfg["model"] else r.model), "local": is_local(r),
                       "last_health": r.last_health or {}} for i, r in enumerate(rows)]}
