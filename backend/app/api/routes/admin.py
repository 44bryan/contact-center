import os
import time as _time
from typing import Any
from collections import Counter, defaultdict
from datetime import date as _date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ValidationError, Field
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.api.deps import Page, require
from app.core.config import get_settings
from app.core.finops import KPI_DEFINITIONS, SIMULATOR_VOLUMES, CostAssumptions, rate, simulate_costs
from app.core.security import has_permission, utcnow
from app.db.models import (AIUsageRecord, Appointment, AuditLog, Conversation, Department, Document, Escalation, Message, SentimentResult, Ticket, User)
from app.db.session import get_db
from app.services import conversation as svc
from app.services import diagnostics
from app.services.connectors import connector_status
from app.services.common import SETTING_DEFAULTS, THEME_IDS, audit, get_setting, hub, set_setting

from app.services.accounts import delegation_problem

router = APIRouter()
STARTED_AT = _time.time()
METRIC_DEFINITIONS = {
    "conversations": "conversations that started in the period (playground and test conversations are never counted)",
    "avg_first_response_ai_seconds": "mean(time of the first AI message after the patient's first message - that first patient message), over conversations the AI answered first",
    "avg_first_response_staff_seconds": "mean(time of the first staff message after the patient's first message - that first message), over conversations a person answered first",
    "conversations_answered_by_ai_only": "conversations with an AI reply and no staff reply",
    "conversations_answered_by_staff": "conversations with at least one staff reply (the AI may also have replied)",
    "conversations_not_answered_yet": "conversations with no outbound message from anyone",
    "appointments_booked": "appointments created in the period that are booked, on every channel and department",
    "estimated_ai_cost_usd": "token use x the unit prices entered for each provider. An estimate, not an invoice",
}


# ---------------------------------------------------------------- analytics
@router.get("/analytics/dashboard")
def dashboard(days: int = Query(30, ge=1, le=366), channel: str | None = None, department_id: str | None = None,
              date_from: _date | None = None, date_to: _date | None = None,
              _: User = Depends(require("dashboard.view")), db: Session = Depends(get_db)):
    """Every figure is computed from stored records. Playground (test) traffic is always excluded.

    `date_from` and `date_to` (inclusive, UTC days) replace `days` when given. `department_id` limits conversations to one department.
    """
    until = utcnow()
    if date_from or date_to:
        end = date_to or until.date()
        start = date_from or (end - timedelta(days=days))
        if end < start or (end - start).days > 366:
            raise HTTPException(422, "The range must end after it starts and span at most 366 days")
        since, until, days = datetime.combine(start, datetime.min.time()), datetime.combine(end + timedelta(days=1), datetime.min.time()), (end - start).days
    else:
        since = until - timedelta(days=days)
    stmt = select(Conversation).where(Conversation.is_test.is_(False), Conversation.created_at >= since, Conversation.created_at < until)
    if channel:
        stmt = stmt.where(Conversation.channel == channel)
    if department_id:
        stmt = stmt.where(Conversation.department_id == department_id)
    convs = db.scalars(stmt).all()
    ids = [c.id for c in convs]
    first_in: dict[str, object] = {}
    first_out: dict[str, object] = {}
    first_ai: dict[str, object] = {}
    first_staff: dict[str, object] = {}
    counts = Counter()
    ai_convs, agent_convs = set(), set()
    if ids:
        rows = db.execute(select(Message.conversation_id, Message.direction, Message.sender_type, Message.created_at)
                          .where(Message.conversation_id.in_(ids), Message.direction != "note").order_by(Message.created_at)).all()
        for cid, direction, sender, at in rows:
            counts[direction] += 1
            if direction == "in":
                first_in.setdefault(cid, at)
            else:
                if cid in first_in:
                    first_out.setdefault(cid, at)
                    if sender == "ai":
                        first_ai.setdefault(cid, at)
                    elif sender == "agent":
                        first_staff.setdefault(cid, at)
                if sender == "ai":
                    counts["ai_replies"] += 1
                    ai_convs.add(cid)
                elif sender == "agent":
                    agent_convs.add(cid)
    esc_rows = db.execute(select(Escalation.conversation_id, Escalation.reason).where(Escalation.conversation_id.in_(ids))).all() if ids else []
    escalated = {cid for cid, _ in esc_rows}
    response_times = [(first_out[c] - first_in[c]).total_seconds() for c in first_out]
    ai_times = [(first_ai[c] - first_in[c]).total_seconds() for c in first_ai]
    staff_times = [(first_staff[c] - first_in[c]).total_seconds() for c in first_staff]
    mean = lambda xs: round(sum(xs) / len(xs), 1) if xs else None  # noqa: E731
    contained = ai_convs - escalated - agent_convs
    # Rolling windows span two partial UTC days. Preserve quiet days on the time axis.
    daily = defaultdict(int, { (since.date() + timedelta(days=i)).isoformat(): 0 for i in range(days + 1) })
    for c in convs:
        daily[c.created_at.date().isoformat()] += 1
    appts = db.execute(select(Appointment.status, Appointment.source, func.count()).where(Appointment.created_at >= since, Appointment.created_at < until)
                       .group_by(Appointment.status, Appointment.source)).all()
    tickets = dict(db.execute(select(Ticket.status, func.count()).where(Ticket.created_at >= since, Ticket.created_at < until).group_by(Ticket.status)).all())
    cost = db.scalar(select(func.sum(AIUsageRecord.est_cost_usd)).where(AIUsageRecord.is_test.is_(False), AIUsageRecord.created_at >= since, AIUsageRecord.created_at < until)) or 0
    resolved_human = sum(1 for c in convs if c.resolved_by == "human")
    return {
        "period_days": days, "app_mode": get_settings().app_mode,
        "contains_synthetic_data": any(c.is_synthetic for c in convs),
        "ai_enabled": bool(get_setting(db, "ai_enabled")),
        "totals": {
            "conversations": len(convs),
            "active_conversations": sum(1 for c in convs if c.status in svc.OPEN_STATUSES),
            "needs_human": sum(1 for c in convs if c.status in ("awaiting_human", "escalated")),
            "messages_in": counts["in"], "messages_out": counts["out"], "ai_replies": counts["ai_replies"],
            "ai_handled_conversations": len(ai_convs), "human_handled_conversations": len(agent_convs),
            "ai_containment_rate": rate(len(contained), len(ai_convs)),
            "escalated_conversations": len(escalated), "escalation_rate": rate(len(escalated), len(convs)),
            "avg_first_response_seconds": mean(response_times),
            "avg_first_response_ai_seconds": mean(ai_times), "avg_first_response_staff_seconds": mean(staff_times),
            "conversations_answered_by_ai_only": len(ai_convs - agent_convs), "conversations_answered_by_staff": len(agent_convs),
            "conversations_not_answered_yet": sum(1 for c in convs if c.id not in first_out),
            "resolved_by_human": resolved_human,
            "appointments_booked": sum(n for s, _, n in appts if s == "booked"),
            "appointments_booked_by_ai": sum(n for s, src, n in appts if s == "booked" and src == "ai"),
            "appointments_cancelled": sum(n for s, _, n in appts if s == "cancelled"),
            "tickets_open": tickets.get("open", 0) + tickets.get("in_progress", 0),
            "tickets_resolved": tickets.get("resolved", 0) + tickets.get("closed", 0),
            "estimated_ai_cost_usd": round(float(cost), 4),
        },
        "by_channel": dict(Counter(c.channel for c in convs)),
        "by_status": dict(Counter(c.status for c in convs)),
        "by_language": dict(Counter(c.language or "unknown" for c in convs)),
        "by_intent": dict(Counter(c.last_intent or "unknown" for c in convs)),
        "escalation_reasons": dict(Counter(reason for _, reason in esc_rows)),
        "daily_conversations": [{"date": d, "conversations": n} for d, n in sorted(daily.items())],
        "range": {"from": since.date().isoformat(), "to": (until - timedelta(days=1)).date().isoformat() if (date_from or date_to) else until.date().isoformat(), "department_id": department_id, "channel": channel},
        "kpi_definitions": {**KPI_DEFINITIONS, **METRIC_DEFINITIONS,
                            "ai_containment_rate": "conversations answered by AI with no escalation and no agent reply / conversations answered by AI"},
        "not_measured_yet": ["patient satisfaction score", "voice call metrics", "average handling time", "system availability"],
    }


@router.get("/analytics/compare")
def dashboard_compare(days: int = Query(30, ge=1, le=183), channel: str | None = None,
                      _: User = Depends(require("dashboard.view")), db: Session = Depends(get_db)):
    """Return totals for the current period and the immediately preceding equal period for trend calculation."""
    now = utcnow()

    def _period_totals(since, until):
        stmt = select(Conversation).where(
            Conversation.is_test.is_(False),
            Conversation.created_at >= since,
            Conversation.created_at < until,
        )
        if channel:
            stmt = stmt.where(Conversation.channel == channel)
        convs = db.scalars(stmt).all()
        ids = [c.id for c in convs]
        counts = Counter()
        ai_convs, agent_convs = set(), set()
        if ids:
            rows = db.execute(
                select(Message.conversation_id, Message.direction, Message.sender_type)
                .where(Message.conversation_id.in_(ids), Message.direction != "note")
            ).all()
            for cid, direction, sender in rows:
                counts[direction] += 1
                if direction == "out":
                    if sender == "ai":
                        counts["ai_replies"] += 1
                        ai_convs.add(cid)
                    elif sender == "agent":
                        agent_convs.add(cid)
        esc_rows = db.execute(
            select(Escalation.conversation_id).where(Escalation.conversation_id.in_(ids))
        ).all() if ids else []
        escalated = {cid for (cid,) in esc_rows}
        contained = ai_convs - escalated - agent_convs
        appts = db.execute(
            select(Appointment.status, func.count())
            .where(Appointment.created_at >= since, Appointment.created_at < until)
            .group_by(Appointment.status)
        ).all()
        tickets = dict(db.execute(
            select(Ticket.status, func.count())
            .where(Ticket.created_at >= since, Ticket.created_at < until)
            .group_by(Ticket.status)
        ).all())
        return {
            "conversations": len(convs),
            "needs_human": sum(1 for c in convs if c.status in ("awaiting_human", "escalated")),
            "ai_handled": len(ai_convs),
            "escalated": len(escalated),
            "escalation_rate": rate(len(escalated), len(convs)),
            "ai_containment_rate": rate(len(contained), len(ai_convs)),
            "appointments_booked": sum(n for s, n in appts if s == "booked"),
            "tickets_open": tickets.get("open", 0) + tickets.get("in_progress", 0),
        }

    current_since = now - timedelta(days=days)
    prev_since    = current_since - timedelta(days=days)
    return {
        "period_days": days,
        "current":  _period_totals(current_since, now),
        "previous": _period_totals(prev_since, current_since),
    }


# ---------------------------------------------------------------- costs
@router.get("/costs/assumptions")
def cost_assumptions(_: User = Depends(require("costs.view")), db: Session = Depends(get_db)):
    stored = get_setting(db, "cost_assumptions") or {}
    return {"assumptions": CostAssumptions(**stored).model_dump(), "volumes": SIMULATOR_VOLUMES,
            "warning": "Unit prices are placeholders until 'verified' is ticked. They are not official provider tariffs."}


class SimulateIn(BaseModel):
    assumptions: dict = {}
    save: bool = False


@router.post("/costs/simulate")
def simulate(body: SimulateIn, user: User = Depends(require("costs.view")), db: Session = Depends(get_db)):
    try:
        a = CostAssumptions(**body.assumptions)
    except ValidationError as exc:
        raise HTTPException(422, exc.errors()[0]["msg"]) from None
    if body.save:
        if not any(has_permission(user.role.permissions or [], p) for p in ("settings.manage", "pricing.approve")):
            raise HTTPException(403, "Saving assumptions requires settings or pricing approval permission")
        set_setting(db, "cost_assumptions", a.model_dump(), user.id)
        audit(db, user, "costs.assumptions.save", "setting", "cost_assumptions")
        db.commit()
    return {"assumptions": a.model_dump(), "rows": simulate_costs(a), "is_estimate": True, "verified": a.verified}


@router.get("/costs/summary")
def cost_summary(days: int = Query(30, ge=1, le=366), _: User = Depends(require("costs.view")), db: Session = Depends(get_db)):
    since = utcnow() - timedelta(days=days)
    rows = db.execute(select(AIUsageRecord.created_at, AIUsageRecord.provider, AIUsageRecord.input_tokens,
                             AIUsageRecord.output_tokens, AIUsageRecord.est_cost_usd, AIUsageRecord.conversation_id)
                      .where(AIUsageRecord.is_test.is_(False), AIUsageRecord.created_at >= since)).all()
    daily, by_provider, convs = defaultdict(float), defaultdict(float), set()
    for at, provider, _i, _o, cost, cid in rows:
        daily[at.date().isoformat()] += cost
        by_provider[provider] += cost
        convs.add(cid)
    total = sum(r[4] for r in rows)
    fx = CostAssumptions(**(get_setting(db, "cost_assumptions") or {})).usd_to_xaf
    month_start = utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_cost = float(db.scalar(select(func.sum(AIUsageRecord.est_cost_usd)).where(
        AIUsageRecord.is_test.is_(False), AIUsageRecord.created_at >= month_start)) or 0)
    budget = float(get_setting(db, "monthly_budget_usd") or 0)
    alert_at = float(get_setting(db, "budget_alert_percent"))
    used = rate(month_cost, budget) if budget else None
    days_gone = max(1, (utcnow() - month_start).days + 1)
    budget_info = {"monthly_budget_usd": budget, "month_to_date_usd": round(month_cost, 4), "used_percent": used,
                   "alert_percent": alert_at, "forecast_month_usd": round(month_cost / days_gone * 30, 4),
                   "status": "none" if not budget else "exceeded" if (used or 0) >= 100 else "warning" if (used or 0) >= alert_at else "ok"}
    return {"is_estimate": True, "note": "Estimated from token counts × configured unit prices. Compare with provider invoices.",
            "budget": budget_info,
            "total_usd": round(total, 4), "total_xaf": round(total * fx), "requests": len(rows),
            "input_tokens": sum(r[2] for r in rows), "output_tokens": sum(r[3] for r in rows),
            "cost_per_conversation_usd": round(total / len(convs), 5) if convs else None,
            "by_provider": {k: round(v, 4) for k, v in by_provider.items()},
            "daily": [{"date": d, "usd": round(v, 4)} for d, v in sorted(daily.items())]}


# ---------------------------------------------------------------- settings / audit
EDITABLE_SETTINGS = {"campaign_approval", "ai_limits", "routing", "opening_hours", "out_of_hours_message", "confidence_threshold", "default_language", "emergency_message", "emergency_patterns",
                     "complaint_sla_hours", "hospital_contact", "webchat_enabled", "monthly_budget_usd", "budget_alert_percent", "default_theme", "delegated_roles", "session_policy"}


class BudgetIn(BaseModel):
    monthly_budget_usd: float = Field(strict=True, ge=0, allow_inf_nan=False)
    budget_alert_percent: float = Field(strict=True, ge=0, le=100, allow_inf_nan=False)


@router.put("/costs/budget")
def update_budget(body: BudgetIn, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    for key, value in body.model_dump().items():
        set_setting(db, key, value, user.id)
        audit(db, user, "settings.update", "setting", key, {"value": value})
    db.commit()
    hub.publish({"type": "settings.updated", "key": "budget"})
    return body


@router.get("/settings")
def settings(_: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    s = get_settings()
    return {"values": {k: get_setting(db, k) for k in sorted(EDITABLE_SETTINGS)},
            "environment": {"app_mode": s.app_mode, "hospital_name": s.hospital_name, "timezone": s.timezone, "currency": s.currency,
                            "whatsapp_live_enabled": s.whatsapp_live_enabled,
                            "access_token_minutes": s.jwt_ttl_minutes, "session_absolute_hours": s.session_absolute_hours,
                            "session_idle_minutes": s.session_idle_minutes,
                            "whatsapp_configured": bool(s.whatsapp_app_secret and s.whatsapp_access_token and s.whatsapp_phone_number_id)}}


class SettingIn(BaseModel):
    value: Any


@router.put("/settings/{key}")
def update_setting(key: str, body: SettingIn, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    if key not in EDITABLE_SETTINGS:
        raise HTTPException(404, "Unknown or read-only setting")
    v = body.value
    default = SETTING_DEFAULTS[key]
    if key == "confidence_threshold":
        if not isinstance(v, (int, float)) or not 0.2 <= v <= 0.95:
            raise HTTPException(422, "confidence_threshold must be between 0.2 and 0.95")
    elif key == "default_language":
        if v not in ("en", "fr"):
            raise HTTPException(422, "default_language must be 'en' or 'fr'")
    elif key == "delegated_roles":
        if "*" not in (user.role.permissions or []):
            raise HTTPException(403, "Only a Super Administrator can change which roles an IT Administrator may manage")
        problem = delegation_problem(db, v)
        if problem:
            raise HTTPException(422, problem)
    elif key == "campaign_approval":
        if "*" not in (user.role.permissions or []):
            raise HTTPException(403, "Only a Super Administrator can change who approves bulk messages")
        from app.services import approvals as _ap
        problem = _ap.validate_policy(v)
        if problem:
            raise HTTPException(422, problem)
        v = {**_ap.DEFAULT_POLICY, **v}
    elif key == "session_policy":
        def whole(x, low, high):
            return isinstance(x, int) and not isinstance(x, bool) and low <= x <= high

        if not isinstance(v, dict) or set(v) != {"absolute_hours", "idle_minutes"} or not whole(v["absolute_hours"], 1, 24) \
                or not whole(v["idle_minutes"], 5, 480) or v["idle_minutes"] > v["absolute_hours"] * 60:
            raise HTTPException(422, "session_policy needs absolute_hours (1 to 24) and idle_minutes (5 to 480, not longer than the absolute time)")
    elif key == "default_theme":
        if v not in ("", *THEME_IDS):
            raise HTTPException(422, "Unknown theme")
    elif key == "complaint_sla_hours":
        if not isinstance(v, int) or not 1 <= v <= 720:
            raise HTTPException(422, "complaint_sla_hours must be between 1 and 720")
    elif key in ("monthly_budget_usd", "budget_alert_percent"):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0 or (key == "budget_alert_percent" and v > 100):
            raise HTTPException(422, f"{key} must be a non-negative number")
    elif key == "routing":
        def whole(x, low, high):
            return isinstance(x, int) and not isinstance(x, bool) and low <= x <= high

        if not isinstance(v, dict) or set(v) - {"reassign_minutes"} != {"auto_assign", "max_open_per_agent"} \
                or not isinstance(v["auto_assign"], bool) or not whole(v["max_open_per_agent"], 1, 100) \
                or not whole(v.get("reassign_minutes", 0), 0, 1440):
            raise HTTPException(422, "routing needs auto_assign (true or false), max_open_per_agent (1 to 100) "
                                     "and reassign_minutes (0 to 1440)")
    elif key == "ai_limits":
        numbers = ("daily_requests", "daily_tokens", "max_replies_per_conversation")
        flags = ("stop_at_budget", "external_assist")
        if not isinstance(v, dict) or set(v) != set(numbers + flags) or not all(isinstance(v[k], bool) for k in flags) \
                or not all(type(v[k]) is int and 0 <= v[k] <= 1_000_000_000 for k in numbers):
            raise HTTPException(422, "Limits must be whole numbers of zero or more")
    elif key == "opening_hours":
        import re
        clock = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
        if not isinstance(v, dict) or set(v) != {"enabled", "days", "start", "end"} or not isinstance(v["enabled"], bool) \
                or not isinstance(v["days"], list) or not all(type(d) is int and 0 <= d <= 6 for d in v["days"]) \
                or not all(isinstance(v[k], str) and clock.match(v[k]) for k in ("start", "end")) or v["start"] >= v["end"] \
                or (v["enabled"] and not v["days"]):
            raise HTTPException(422, "Choose at least one day, and a closing time after the opening time")
    elif key == "out_of_hours_message":
        if not isinstance(v, dict) or set(v) != {"en", "fr"} or not all(isinstance(x, str) and 10 <= len(x.strip()) <= 1000 for x in v.values()):
            raise HTTPException(422, "Write the message in English and in French")
    elif key == "emergency_patterns":
        import re
        if not isinstance(v, list) or len(v) > 100 or not all(isinstance(x, str) and len(x) <= 200 for x in v):
            raise HTTPException(422, "emergency_patterns must be a list of short regular expressions")
        for x in v:
            try:
                re.compile(x)
            except re.error:
                raise HTTPException(422, f"Invalid regular expression: {x}") from None
    elif not isinstance(v, type(default)):
        raise HTTPException(422, "Invalid value type")
    set_setting(db, key, v, user.id)
    audit(db, user, "settings.update", "setting", key, {"value": v if key != "emergency_patterns" else f"{len(v)} patterns"})
    db.commit()
    hub.publish({"type": "settings.updated", "key": key})
    return {"key": key, "value": v}


@router.get("/audit")
def audit_log(action: str | None = None, page: Page = Depends(), _: User = Depends(require("audit.view")), db: Session = Depends(get_db)):
    stmt = select(AuditLog)
    if action:
        stmt = stmt.where(AuditLog.action.like(f"{action}%"))
    rows = db.scalars(stmt.order_by(AuditLog.created_at.desc()).limit(page.limit).offset(page.offset)).all()
    return {"items": [{"id": a.id, "actor": a.actor, "action": a.action, "entity": a.entity, "entity_id": a.entity_id,
                       "detail": a.detail, "ip": a.ip, "created_at": a.created_at.isoformat()} for a in rows]}


# ---------------------------------------------------------------- health
@router.get("/health/live", include_in_schema=False)
def live():
    return {"status": "alive"}


@router.get("/health/ready", include_in_schema=False)
def ready(response: Response, db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready"}
    except Exception:  # noqa: BLE001
        response.status_code = 503
        return {"status": "database unavailable"}


@router.get("/health/status")
def health_status(_: User = Depends(require("health.view")), db: Session = Depends(get_db)):
    s = get_settings()
    checks = []
    try:
        t0 = _time.monotonic()
        db.execute(text("SELECT 1"))
        checks.append({"name": "Database", "status": "ok", "detail": f"{(_time.monotonic() - t0) * 1000:.1f} ms"})
    except Exception as exc:  # noqa: BLE001
        checks.append({"name": "Database", "status": "down", "detail": str(exc)[:120]})
    provider = svc.default_provider_row(db)
    health = (provider.last_health or {}) if provider else {}
    checks.append({"name": f"AI provider ({provider.name if provider else 'mock'})",
                   "status": "simulated" if not provider or provider.kind == "mock" else ("ok" if health.get("ok") else "unknown"),
                   "detail": "Deterministic mock — no real model" if not provider or provider.kind == "mock"
                   else (f"last test {health.get('checked_at', 'never')}" + (f": {health.get('error')}" if health.get("error") else ""))})
    wa_ready = bool(s.whatsapp_app_secret and s.whatsapp_access_token and s.whatsapp_phone_number_id and s.whatsapp_graph_version)
    checks.append({"name": "WhatsApp Cloud API",
                   "status": "live" if s.whatsapp_live_enabled and wa_ready else "simulated",
                   "detail": "Live sending enabled" if s.whatsapp_live_enabled and wa_ready
                   else ("Credentials present, live sending disabled" if wa_ready else "Not configured — messages are simulated")})
    checks.append({"name": "AI responses", "status": "ok" if get_setting(db, "ai_enabled") else "disabled",
                   "detail": get_setting(db, "ai_disabled_reason") or ""})
    checks.append({"name": "Automation scheduler", "status": "ok" if s.run_scheduler else "unknown",
                   "detail": "Running inside the API process" if s.run_scheduler else "Expected to run as a separate worker (python -m app.worker)"})
    checks.append({"name": "Website chat", "status": "ok" if get_setting(db, "webchat_enabled") else "disabled", "detail": "Public widget API"})
    checks.append({"name": "Voice / Issabel PBX", "status": "simulated", "detail": "Call simulator only — live SIP bridge not implemented"})
    checks.append({"name": "SMS gateway", "status": "ok" if s.sms_api_url else "simulated",
                   "detail": "Configured (not health-checked)" if s.sms_api_url else "Not configured — demo outbox only"})
    checks.append({"name": "Backups", "status": "ok" if s.backup_key else "unknown",
                   "detail": "Encryption key configured" if s.backup_key else "BACKUP_KEY not set — backups cannot be created"})
    for name in ("EHR integration", "Email (SMTP reports)", "Redis", "Object storage"):
        checks.append({"name": name, "status": "not_implemented", "detail": "See IMPLEMENTATION_STATUS.md"})
    failed = db.scalar(select(func.count()).select_from(Message).where(Message.delivery_status == "failed")) or 0
    return {"app_mode": s.app_mode, "uptime_seconds": int(_time.time() - STARTED_AT), "checks": checks,
            "failed_messages": failed,
            "open_escalations": db.scalar(select(func.count()).select_from(Escalation).where(Escalation.status == "open")) or 0,
            "published_documents": db.scalar(select(func.count()).select_from(Document).where(Document.status == "published")) or 0,
            "websocket_clients": len(hub.clients)}


SETUP_STEPS = {
    "ai": ["Add a provider in AI Providers (a local Ollama or vLLM address needs no key).", "Put its key in the server environment, never in this screen.", "Choose which AI job uses it under AI tasks.", "Press Test."],
    "whatsapp": ["Create a Meta app with the WhatsApp product and a TEST phone number.", "Set the five WHATSAPP_ values on the server.", "Register https://<your address>/webhooks/whatsapp as the callback with the verify token.", "Add only authorised test recipients. Keep WHATSAPP_LIVE_ENABLED off until the hospital approves."],
    "email": ["Create a dedicated mailbox for the contact centre.", "Set SMTP_HOST, SMTP_PORT, SMTP_SECURITY, SMTP_USER, SMTP_PASSWORD and SMTP_FROM, or, where the host blocks mail ports, EMAIL_API_PROVIDER (brevo or resend), EMAIL_API_KEY and SMTP_FROM; add IMAP_* for incoming mail.", "Press Test: it connects and signs in but sends nothing.", "Send a test newsletter to an isolated mailbox first."],
    "sms": ["Get the gateway's HTTP address and token from the provider.", "Set SMS_API_URL and SMS_API_TOKEN, and the field names the gateway expects.", "Test with one authorised number in the provider's console."],
    "voice": ["Get a real phone number from a provider such as Twilio. A text-only sender name cannot receive calls.", "Set VOICE_PROVIDER, VOICE_SECRET and PUBLIC_BASE_URL on the server (see docs/VOICE_PROVIDER_SETUP.md).", "Point the number at the webhook address shown by Test, then call it."],
    "ehr": ["Ask the EHR supplier for the API documents listed in docs/EHR_INTEGRATION_REQUIREMENTS.md.", "A read-only service account and a test environment are needed first."],
    "backup": ["Press Make a key on the Backups page and add it as BACKUP_KEY on the server. Keep a copy outside the server.", "Create a backup, then use Test restore."],
    "webchat": ["Add the website address to CORS_ORIGINS.", "Paste the snippet from Website chat into the page."],
    "worker": ["Run python -m app.worker as its own service, with RUN_SCHEDULER=false on the API.", "Check this row shows a recent cycle."],
    "database": ["SQLite is fine for a pilot. For production use PostgreSQL (docs/POSTGRESQL_MIGRATION.md)."],
    "webhooks": ["Set WHATSAPP_VERIFY_TOKEN and WHATSAPP_APP_SECRET.", "The address must be public HTTPS."],
    "speech": ["Set STT_PROVIDER=groq on the server (it uses GROQ_API_KEY), or STT_API_URL and STT_API_KEY for another service.", "Voice notes go to that service, so the hospital must agree first.", "Press Test."],
}


def _extra_items(db: Session) -> list[dict]:
    s = get_settings()
    hb = get_setting(db, "worker_heartbeat") or {}
    from datetime import datetime
    fresh = bool(hb.get("at")) and (utcnow() - datetime.fromisoformat(hb["at"])).total_seconds() < 300
    bind = db.get_bind().dialect.name
    base = {"needs": [], "optional": [], "remaining": []}
    from app.core import pilot
    from app.services import media
    stt_ready = media.transcription_configured() and pilot.ai_mode() == "demo"
    return [
        {**base, "key": "worker", "name": "Background worker", "status": "live" if fresh else "not_configured", "missing": [] if fresh else ["A running worker or scheduler"],
         "remaining": ["Runs reminders, campaigns, email, workflows, reply targets and clean-up notices."]},
        {**base, "key": "database", "name": "Database", "status": "live", "missing": [], "remaining": [f"Engine: {bind}." + (" Suitable for a pilot; PostgreSQL is recommended for production." if bind == "sqlite" else "")]},
        {**base, "key": "webhooks", "name": "Incoming webhooks", "status": "live" if (s.whatsapp_verify_token and s.whatsapp_app_secret) else "not_configured",
         "needs": [{"name": n, "set": bool(os.getenv(n))} for n in ("WHATSAPP_VERIFY_TOKEN", "WHATSAPP_APP_SECRET")],
         "missing": [n for n in ("WHATSAPP_VERIFY_TOKEN", "WHATSAPP_APP_SECRET") if not os.getenv(n)], "remaining": ["Needs a public HTTPS address."]},
        {**base, "key": "speech", "name": "Speech to text and text to speech", "status": "live" if stt_ready else "not_configured",
         "needs": [{"name": "STT_PROVIDER", "set": bool(os.getenv("STT_PROVIDER") or os.getenv("STT_API_URL"))}],
         "missing": [] if stt_ready else ["STT_PROVIDER=groq (or STT_API_URL and STT_API_KEY)"] + ([] if pilot.ai_mode() == "demo" else ["Remove PILOT_AI_MODE"]),
         "remaining": ["Voice notes are transcribed so the AI can answer them." if stt_ready else "Voice notes are stored and played. No transcript is made until a speech service is set.", "Phone calls are spoken by the telephone provider. WhatsApp voice-note replies are not built."]},
    ]


@router.get("/integrations/status")
def integrations(_: User = Depends(require("settings.manage", "health.view")), db: Session = Depends(get_db)):
    """What each outside service still needs, the last test, and the last problem. Never returns the value of a setting."""
    tests = get_setting(db, "integration_tests") or {}
    items = connector_status(db) + _extra_items(db)
    for it in items:
        t = tests.get(it["key"]) or {}
        it["setup_steps"] = SETUP_STEPS.get(it["key"], [])
        it["last_test"] = {"ok": t.get("ok"), "at": t.get("tested_at"), "steps": t.get("steps", [])} if t else None
        it["last_ok_at"] = t.get("last_ok_at")
        it["last_error"] = t.get("last_error")
        it["can_test"] = it["key"] in diagnostics.TESTS
        it["health"] = ("healthy" if t.get("ok") else "failing" if t.get("ok") is False else "untested") if t else "untested"
    return {"app_mode": get_settings().app_mode, "items": items}


@router.post("/integrations/{key}/test")
def test_integration(key: str, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    """A safe connection check. It never sends a message to a patient or any other person."""
    if key not in diagnostics.TESTS:
        raise HTTPException(404, "There is no automatic test for this one")
    result = diagnostics.run(db, key)
    audit(db, user, "integration.test", "integration", key, {"ok": result["ok"]})
    db.commit()
    return result


# ---------------------------------------------------------------- sentiment analysis
SENTIMENT_VALUES = ("positive", "negative", "neutral", "mixed", "uncertain")
MIN_SENTIMENT_SAMPLE = 10


@router.get("/analytics/sentiment")
def sentiment_dashboard(days: int = Query(30, ge=1, le=366), department: str | None = None,
                        channel: str | None = None, language: str | None = None,
                        _: User = Depends(require("dashboard.view")), db: Session = Depends(get_db)):
    """Aggregated sentiment intelligence with optional filters."""
    since = utcnow() - timedelta(days=days)
    stmt = (select(SentimentResult)
            .join(Conversation, SentimentResult.conversation_id == Conversation.id)
            .where(SentimentResult.scope == "conversation",
                   SentimentResult.created_at >= since,
                   Conversation.is_test.is_(False)))
    if department:
        stmt = stmt.join(Department, Conversation.department_id == Department.id).where(Department.code == department)
    if channel:
        stmt = stmt.where(Conversation.channel == channel)
    if language:
        stmt = stmt.where(Conversation.language == language)
    results = db.scalars(stmt).all()

    # Total conversations in the period (for coverage)
    conv_stmt = select(func.count()).select_from(Conversation).where(Conversation.is_test.is_(False), Conversation.created_at >= since)
    if channel:
        conv_stmt = conv_stmt.where(Conversation.channel == channel)
    total_convs = db.scalar(conv_stmt) or 0

    if not results:
        return {
            "has_data": False, "period_days": days,
            "total_analyzed": 0, "coverage_percent": 0,
            "distribution": {s: 0 for s in SENTIMENT_VALUES},
            "avg_confidence": 0,
            "daily_trend": [], "by_channel": {}, "by_department": {},
            "top_negative_topics": [], "recent_negative": [], "enough_data": False, "min_sample": MIN_SENTIMENT_SAMPLE,
            "confidence_levels": {"high": 0, "medium": 0, "low": 0}, "reviewed": 0, "corrected": 0, "models": {}, "voice_transcripts": 0,
            "complaint_related": {"total": 0, "negative": 0, "daily": []}, "by_department_names": {},
            "disclaimer": "These are signals in the wording patients used. They are not a judgement of how a person feels or of their health.",
        }

    # Use human correction when available
    def effective(r: SentimentResult) -> str:
        return r.human_correction or r.sentiment

    distribution = Counter(effective(r) for r in results)
    confidences = [r.confidence for r in results if r.confidence]

    # Daily trend
    daily_trend: dict[str, Counter] = defaultdict(Counter)
    for r in results:
        daily_trend[r.created_at.date().isoformat()][effective(r)] += 1

    # By channel — need conversation data
    conv_ids = [r.conversation_id for r in results]
    conv_map: dict[str, Conversation] = {}
    if conv_ids:
        convs = db.scalars(select(Conversation).where(Conversation.id.in_(conv_ids))).all()
        conv_map = {c.id: c for c in convs}

    by_channel: dict[str, Counter] = defaultdict(Counter)
    by_department: dict[str, Counter] = defaultdict(Counter)
    for r in results:
        conv = conv_map.get(r.conversation_id)
        if conv:
            by_channel[conv.channel][effective(r)] += 1
            dept_label = conv.department_id or "unassigned"
            by_department[dept_label][effective(r)] += 1

    # Top negative topics
    neg_topics: Counter = Counter()
    for r in results:
        if effective(r) == "negative":
            for topic in (r.topics or []):
                neg_topics[topic] += 1

    # Recent negatives
    neg_results = sorted([r for r in results if effective(r) == "negative"], key=lambda r: r.created_at, reverse=True)[:10]

    return {
        "has_data": True, "period_days": days,
        "total_analyzed": len(results),
        "coverage_percent": round(len(results) / total_convs * 100, 1) if total_convs else 0,
        "distribution": {s: distribution.get(s, 0) for s in SENTIMENT_VALUES},
        "avg_confidence": round(sum(confidences) / len(confidences), 3) if confidences else 0,
        "daily_trend": [{"date": d, **{s: counts.get(s, 0) for s in SENTIMENT_VALUES}}
                        for d, counts in sorted(daily_trend.items())],
        "by_channel": {ch: dict(counts) for ch, counts in by_channel.items()},
        "by_department": {dept: dict(counts) for dept, counts in by_department.items()},
        "top_negative_topics": [{"topic": t, "count": n} for t, n in neg_topics.most_common(20)],
        "recent_negative": [{"id": r.id, "conversation_id": r.conversation_id, "sentiment": effective(r),
                             "confidence": r.confidence, "created_at": r.created_at.isoformat()} for r in neg_results],
        "enough_data": len(results) >= MIN_SENTIMENT_SAMPLE, "min_sample": MIN_SENTIMENT_SAMPLE,
        "confidence_levels": {"high": sum(1 for r in results if (r.confidence or 0) >= 0.75), "medium": sum(1 for r in results if 0.5 <= (r.confidence or 0) < 0.75),
                              "low": sum(1 for r in results if (r.confidence or 0) < 0.5)},
        "reviewed": sum(1 for r in results if r.human_correction), "corrected": sum(1 for r in results if r.human_correction and r.human_correction != r.sentiment),
        "models": dict(Counter(r.model_id for r in results)),
        "complaint_related": {"total": sum(1 for r in results if "complaint" in (r.topics or [])),
                              "negative": sum(1 for r in results if "complaint" in (r.topics or []) and effective(r) == "negative"),
                              "daily": [{"date": d, "n": n} for d, n in sorted(Counter(r.created_at.date().isoformat() for r in results if "complaint" in (r.topics or [])).items())]},
        "voice_transcripts": sum(1 for r in results if "voice_transcript" in (r.topics or [])),
        "by_department_names": {d.id: d.name_en for d in db.scalars(select(Department)).all()},
        "disclaimer": "These are signals in the wording patients used. They are not a judgement of how a person feels or of their health. Read the conversation before acting.",
    }


@router.post("/analytics/sentiment/analyze")
def trigger_sentiment_analysis(redo: bool = False, user: User = Depends(require("settings.manage", "qa.manage")), db: Session = Depends(get_db)):
    """Read the patients' own words in recent conversations and record a sentiment signal for each.

    It reads what patients wrote, not how the conversation ended. Conversations with too little text get no result. A person's correction is never replaced.
    """
    from app.services import sentiment as sent
    done = set(db.scalars(select(SentimentResult.conversation_id).where(SentimentResult.scope == "conversation")).all())
    convs = db.scalars(select(Conversation).where(Conversation.is_test.is_(False)).order_by(Conversation.created_at.desc()).limit(500)).all()
    todo = [c for c in convs if redo or c.id not in done][:100]
    made = skipped = 0
    models = set()
    state: dict = {"ok": True}  # the first model failure switches the rest of the batch to the rules
    for c in todo:
        sig = sent.conversation_signal(db, c, state=state)
        if sig is None:
            skipped += 1
            continue
        sent.store(db, c, sig)
        models.add(sig.model_id)
        made += 1
    audit(db, user, "sentiment.analyze", "sentiment", "", {"count": made, "too_little_text": skipped, "models": sorted(models)})
    db.commit()
    return {"analyzed": made, "too_little_text": skipped, "models": sorted(models),
            "message": f"{made} analysed, {skipped} had too little text" if todo else "No new conversations to analyse"}


@router.get("/analytics/sentiment/review")
def sentiment_review(limit: int = Query(25, ge=1, le=100), _: User = Depends(require("qa.manage", "qa.edit", "settings.manage", "ai.manage")), db: Session = Depends(get_db)):
    """What a supervisor should look at: low-confidence, negative or mixed signals nobody has checked. No patient text is returned; open the conversation to read it."""
    rows = db.scalars(select(SentimentResult).join(Conversation, Conversation.id == SentimentResult.conversation_id)
                      .where(SentimentResult.scope == "conversation", SentimentResult.human_correction.is_(None), Conversation.is_test.is_(False),
                             (SentimentResult.sentiment.in_(("negative", "mixed"))) | (SentimentResult.confidence < 0.5))
                      .order_by(SentimentResult.created_at.desc()).limit(limit)).all()
    return {"items": [{"id": r.id, "conversation_id": r.conversation_id, "sentiment": r.sentiment, "confidence": r.confidence, "topics": r.topics or [],
                       "model_id": r.model_id, "created_at": r.created_at.isoformat()} for r in rows]}


@router.get("/conversations/{conv_id}/sentiment")
def conversation_sentiment(conv_id: str, _: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    """The sentiment signal for one conversation, if there is one."""
    r = db.scalar(select(SentimentResult).where(SentimentResult.conversation_id == conv_id, SentimentResult.scope == "conversation"))
    if not r:
        return {"result": None}
    return {"result": {"id": r.id, "sentiment": r.human_correction or r.sentiment, "model_sentiment": r.sentiment, "confidence": r.confidence, "topics": r.topics or [],
                       "reviewed": bool(r.human_correction), "model_id": r.model_id}}


class SentimentCorrectionIn(BaseModel):
    sentiment: str = Field(pattern="^(positive|negative|neutral|mixed|uncertain)$")


@router.post("/analytics/sentiment/{result_id}/correct")
def correct_sentiment(result_id: str, body: SentimentCorrectionIn,
                      user: User = Depends(require("ai.manage", "qa.edit", "qa.manage", "settings.manage")), db: Session = Depends(get_db)):
    """Human correction of a sentiment classification."""
    sr = db.get(SentimentResult, result_id)
    if not sr:
        raise HTTPException(404, "Sentiment result not found")
    sr.human_correction = body.sentiment
    sr.corrected_by = user.id
    sr.corrected_at = utcnow()
    audit(db, user, "sentiment.correct", "sentiment_result", result_id,
          {"original": sr.sentiment, "corrected_to": body.sentiment})
    db.commit()
    return {"id": sr.id, "sentiment": sr.sentiment, "human_correction": sr.human_correction,
            "corrected_by": sr.corrected_by, "corrected_at": sr.corrected_at.isoformat()}
