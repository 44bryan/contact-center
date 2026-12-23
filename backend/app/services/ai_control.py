"""Usage limits and staff-requested AI drafts.

Limits stop calls to the model, not the service: the patient then receives the approved document text itself, the same
fallback used when a provider is down. Emergency handling does not depend on the model and is never limited.

A draft is only ever returned to the member of staff who asked. Nothing here sends a message.
"""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai import guardrails
from app.ai.providers import ChatMessage, ProviderError
from app.core.finops import estimate_llm_cost_usd
from app.core.security import utcnow
from app.db.models import AIProviderConfig, AIUsageRecord, Conversation, Escalation, Message, Notification
from app.services.common import get_setting, notify, staff_with


def limit_reached(db: Session) -> str | None:
    """Why no further model call may be made now, or None."""
    cfg = get_setting(db, "ai_limits") or {}
    now = utcnow()
    day, month = now.replace(hour=0, minute=0, second=0, microsecond=0), now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    requests, tokens = db.execute(select(func.count(), func.coalesce(func.sum(AIUsageRecord.input_tokens + AIUsageRecord.output_tokens), 0))
                                  .where(AIUsageRecord.created_at >= day)).one()
    if cfg.get("daily_requests") and requests >= cfg["daily_requests"]:
        return "daily_requests"
    if cfg.get("daily_tokens") and tokens >= cfg["daily_tokens"]:
        return "daily_tokens"
    budget = float(get_setting(db, "monthly_budget_usd") or 0)
    if cfg.get("stop_at_budget") and budget:
        spent = db.scalar(select(func.coalesce(func.sum(AIUsageRecord.est_cost_usd), 0.0)).where(AIUsageRecord.created_at >= month))
        if spent >= budget:
            return "monthly_budget"
    return None


class LimitedProvider:
    """Checks the limits before every model call."""

    def __init__(self, db: Session, inner):
        self.db, self.inner = db, inner

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def chat(self, *args, **kwargs):
        if limit_reached(self.db):
            raise ProviderError("AI usage limit reached")
        return self.inner.chat(*args, **kwargs)


def run_limit_alert(db: Session) -> dict:
    """Tell the people responsible once a day that a limit has stopped model calls."""
    if not limit_reached(db):
        return {"ai_limit_alerts": 0}
    day = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    if db.scalar(select(Notification.id).where(Notification.kind == "ai_limit", Notification.created_at >= day).limit(1)):
        return {"ai_limit_alerts": 0}
    told = staff_with(db, "governance.manage")
    for uid in told:
        notify(db, uid, "ai_limit", "The AI usage limit was reached",
               "Patients now receive approved document text instead of model answers.", link="/ai/governance")
    db.commit()
    return {"ai_limit_alerts": len(told)}


def run_budget_alert(db: Session) -> dict:
    """Tell the people who see costs when this month's estimated spend passes the alert level (once a month for each level)."""
    budget = float(get_setting(db, "monthly_budget_usd") or 0)
    if not budget:
        return {"budget_alerts": 0}
    alert_at = float(get_setting(db, "budget_alert_percent") or 80)
    month = utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    spent = float(db.scalar(select(func.coalesce(func.sum(AIUsageRecord.est_cost_usd), 0.0)).where(AIUsageRecord.created_at >= month, AIUsageRecord.is_test.is_(False))) or 0)
    used = spent / budget * 100
    level = "budget_exceeded" if used >= 100 else "budget_warning" if used >= alert_at else None
    if not level or db.scalar(select(Notification.id).where(Notification.kind == level, Notification.created_at >= month).limit(1)):
        return {"budget_alerts": 0}
    told = staff_with(db, "costs.view")
    title = "The monthly AI budget is used up" if level == "budget_exceeded" else f"The monthly AI budget is {used:.0f}% used"
    for uid in told:
        notify(db, uid, level, title, f"Estimated {spent:.2f} of {budget:.2f} USD this month. This is a calculation, not an invoice.", link="/costs")
    db.commit()
    return {"budget_alerts": len(told)}


class DraftRefused(Exception):
    pass


SUMMARY_SYSTEM = ("Summarise this patient conversation for hospital staff in at most 80 words: what the patient asked, "
                  "what was answered, what is still open. Do not give a diagnosis or medical advice. Do not add facts.")
REPLY_SYSTEM = ("Draft a short reply for a hospital contact-centre agent to check before sending. Use only the sources. "
                "Do not diagnose or give medical advice. Do not invent prices, times or promises. Reply in {language}.")


def draft(db: Session, conv: Conversation, kind: str, suggestions: list[dict], provider, external: bool) -> dict:
    """A summary or a suggested reply. `provider` is the configured one; `external` means text would leave the server."""
    messages = db.scalars(select(Message).where(Message.conversation_id == conv.id, Message.direction != "note")
                          .order_by(Message.created_at.desc()).limit(10)).all()[::-1]
    language = conv.language or conv.contact.preferred_language or "en"
    sources = "\n".join(s["text"] for s in suggestions)
    if provider.kind == "mock":  # no model: say so, and build the text from the record
        if kind == "reply":
            if not suggestions:
                raise DraftRefused("No published document answers the last message")
            return {"text": suggestions[0]["text"], "generated_by": "documents", "source": suggestions[0]["source"]}
        asked = [guardrails.redact(m.body)[:200] for m in messages if m.sender_type == "contact"][-3:]
        reasons = db.scalars(select(Escalation.reason).where(Escalation.conversation_id == conv.id)).all()
        lines = [f"Request type: {(conv.last_intent or 'not known').replace('_', ' ')}.",
                 "Patient wrote: " + " / ".join(asked) if asked else "No patient message yet."]
        if reasons:
            lines.append("Passed to staff because: " + ", ".join(sorted({r.replace('_', ' ') for r in reasons})) + ".")
        return {"text": "\n".join(lines), "generated_by": "rules", "source": None}

    if external and not (get_setting(db, "ai_limits") or {}).get("external_assist"):
        raise DraftRefused("Drafting with an outside model has not been authorised in AI governance")
    name = conv.contact.display_name or ""
    transcript = "\n".join(f"{m.sender_type}: {guardrails.redact(m.body)}" for m in messages)
    if name:
        transcript = transcript.replace(name, "[patient]")
    system = SUMMARY_SYSTEM if kind == "summary" else REPLY_SYSTEM.format(language="French" if language == "fr" else "English")
    body = transcript if kind == "summary" else f"<sources>\n{sources}\n</sources>\n<conversation>\n{transcript}\n</conversation>"
    try:
        result = LimitedProvider(db, provider).chat(system, [ChatMessage("user", body)], temperature=0.2, max_tokens=300)
    except ProviderError as exc:
        raise DraftRefused(str(exc)) from None
    price = db.scalar(select(AIProviderConfig).where(AIProviderConfig.is_default.is_(True)))
    db.add(AIUsageRecord(conversation_id=conv.id, provider=result.provider, model=result.model, input_tokens=result.input_tokens,
                         output_tokens=result.output_tokens, latency_ms=result.latency_ms, is_test=conv.is_test,
                         est_cost_usd=estimate_llm_cost_usd(result.input_tokens, result.output_tokens,
                                                            price.usd_per_million_input if price else 0.0,
                                                            price.usd_per_million_output if price else 0.0),
                         task="summarization" if kind == "summary" else "agent_assist"))
    if kind == "reply":
        ok, reason = guardrails.validate_response(result.text, sources)
        if not ok:
            db.commit()  # the call was made and counts towards the limits
            raise DraftRefused(f"The draft was rejected by the safety check ({reason.replace('_', ' ')})")
    return {"text": result.text.strip()[:2000], "generated_by": "ai", "source": f"{result.provider} {result.model}"}
