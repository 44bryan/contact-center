"""Reply and resolution targets: deadlines, alerts and performance.

What is measured
  * First reply. If the assistant keeps the conversation, the time from the patient's first message to its answer.
    If the conversation is passed to staff, the clock starts at that moment and only a staff reply stops it, so an
    automatic "someone will answer you" message never counts as the reply.
    A conversation in which the patient is waiting for nothing (a reminder that we sent, an opt-out that was
    confirmed, a chat that staff only opened) has no clock.
  * Resolution. Runs only while staff hold the conversation. Nobody closes chats that the assistant answered alone,
    so a resolution deadline there would report a late case that does not exist.
A conversation that was resolved and then reopened by the patient starts a new clock.

Targets use the active policy with the conversation's priority. A policy for its department wins over a general one.
Working hours use the hospital's time zone. Public holidays are not known to the system.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, time, timedelta, timezone

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.finops import rate
from app.core.security import utcnow
from app.db.models import AutomationRun, Conversation, Escalation, Message, SLAPolicy, SurveyResponse
from app.services.common import audit, get_setting, hub, notify, set_setting, staff_with
from app.services.conversation import NOTIFY_ONLY_REASONS, OPEN_STATUSES

WARN_AT = 0.8
HANDOFF_GRACE = timedelta(seconds=5)  # the assistant's own "I am passing you to staff" message


# ---------------------------------------------------------------- working time
def _zone():
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(get_settings().timezone)
    except Exception:  # noqa: BLE001 - tz database missing: Africa/Douala is UTC+1 all year
        return timezone(timedelta(hours=1))


def _local(at: datetime) -> datetime:
    return at.replace(tzinfo=timezone.utc).astimezone(_zone()).replace(tzinfo=None)


def _utc(at: datetime) -> datetime:
    return at.replace(tzinfo=_zone()).astimezone(timezone.utc).replace(tzinfo=None)


def _hours(p: SLAPolicy) -> tuple[time, time, set[int]] | None:
    """Working hours of a policy, or None when the clock runs day and night."""
    if not p.business_hours_only:
        return None
    try:
        start, end = time.fromisoformat(p.business_start), time.fromisoformat(p.business_end)
    except (TypeError, ValueError):
        return None
    days = {int(d) for d in p.business_days or [] if 1 <= int(d) <= 7}
    return (start, end, days) if start < end and days else None


def minutes_between(start: datetime, stop: datetime, p: SLAPolicy) -> float:
    """Minutes from start to stop (UTC) that count for this policy."""
    if stop <= start:
        return 0.0
    hours = _hours(p)
    if hours is None:
        return (stop - start).total_seconds() / 60
    opens, closes, days = hours
    a, b, total = _local(start), _local(stop), 0.0
    day = a.date()
    while day <= b.date():
        if day.isoweekday() in days:
            lo, hi = max(a, datetime.combine(day, opens)), min(b, datetime.combine(day, closes))
            total += max(0.0, (hi - lo).total_seconds())
        day += timedelta(days=1)
    return total / 60


def deadline(start: datetime, minutes: int, p: SLAPolicy) -> datetime:
    """The moment (UTC) at which `minutes` of counted time have passed."""
    hours = _hours(p)
    if hours is None:
        return start + timedelta(minutes=minutes)
    opens, closes, days = hours
    at, left = _local(start), timedelta(minutes=minutes)
    while True:
        if at.isoweekday() in days:
            lo, hi = max(at, datetime.combine(at.date(), opens)), datetime.combine(at.date(), closes)
            if hi > lo:
                if hi - lo >= left:
                    return _utc(lo + left)
                left -= hi - lo
        at = datetime.combine(at.date() + timedelta(days=1), time.min)


# ---------------------------------------------------------------- evaluation
def active_policies(db: Session) -> list[SLAPolicy]:
    return list(db.scalars(select(SLAPolicy).where(SLAPolicy.is_active.is_(True)).order_by(SLAPolicy.created_at, SLAPolicy.id)).all())


def policy_for(conv: Conversation, policies: list[SLAPolicy]) -> SLAPolicy | None:
    same = [p for p in policies if p.priority == conv.priority]
    own = [p for p in same if p.department_id and p.department_id == conv.department_id]
    return next(iter(own or [p for p in same if p.department_id is None]), None)


def _history(db: Session, ids: list[str]) -> dict[str, dict[str, list[datetime]]]:
    out: dict = defaultdict(lambda: defaultdict(list))
    for i in range(0, len(ids), 500):
        part = ids[i:i + 500]
        for cid, direction, sender, at in db.execute(
                select(Message.conversation_id, Message.direction, Message.sender_type, Message.created_at)
                .where(Message.conversation_id.in_(part), Message.direction.in_(("in", "out")))).all():
            out[cid]["in" if direction == "in" else sender].append(at)
        for cid, body, at in db.execute(select(Message.conversation_id, Message.body, Message.created_at).where(
                Message.conversation_id.in_(part), Message.direction == "note", Message.sender_type == "system",
                or_(Message.body.like("Resolved by %"), Message.body.like("% took over the conversation")))).all():
            out[cid]["closed" if body.startswith("Resolved by ") else "taken"].append(at)
        for cid, at in db.execute(select(SurveyResponse.conversation_id, SurveyResponse.created_at)
                                  .where(SurveyResponse.conversation_id.in_(part))).all():
            out[cid]["closed"].append(at)  # a rating belongs to the case that has just been resolved
        for cid, reason, at in db.execute(select(Escalation.conversation_id, Escalation.reason, Escalation.created_at)
                                          .where(Escalation.conversation_id.in_(part))).all():
            if reason not in NOTIFY_ONLY_REASONS:
                out[cid]["passed"].append(at)
    return out


def _clock(start: datetime, done_at: datetime | None, target: int, p: SLAPolicy, now: datetime) -> dict:
    used = minutes_between(start, done_at or now, p)
    state = "breached" if used > target else "warning" if done_at is None and used >= target * WARN_AT else "ok"
    return {"state": state, "done": done_at is not None, "target_min": target, "elapsed_min": round(used, 1),
            "started_at": start, "due_at": deadline(start, target, p), "done_at": done_at}


def _evaluate(conv: Conversation, h: dict, p: SLAPolicy, now: datetime) -> dict:
    ended = conv.resolved_at if conv.status == "resolved" else conv.updated_at if conv.status == "closed" else None
    earlier = [at for at in h["closed"] if ended is None or at < ended]
    since = max(earlier) if earlier else None
    start = min((at for at in h["in"] if since is None or at > since), default=since or conv.created_at)
    passed = [at for at in h["passed"] if at >= start]
    taken = [at for at in h["taken"] if at >= start]
    handover = max(passed) if passed else max(taken) if taken else None
    begin, by_staff = min((at for at in h["in"] if at >= start), default=None), False
    if passed:
        begin, by_staff = handover, True
    elif taken:  # staff opened the chat themselves: a clock runs only if a message had no answer yet
        answered = max((at for at in h["ai"] + h["system"] if start <= at <= handover), default=None)
        waiting = min((at for at in h["in"] if at >= start and (answered is None or at > answered)), default=None)
        if waiting:
            begin, by_staff = max(waiting, handover), True
    if by_staff:
        replies = [at for at in h["agent"] if at >= begin] + [at for at in h["ai"] if at > begin + HANDOFF_GRACE]
    else:  # "system" is the confirmation of STOP and START
        replies = [at for at in h["agent"] + h["ai"] + h["system"] if begin and at >= begin]
    first = min((at for at in replies if ended is None or at <= ended), default=None)
    resolution = None
    if handover and (ended or conv.control == "human"):
        resolution = _clock(min(passed + taken), ended, p.resolution_minutes, p, now)
    return {"policy": p, "by_staff": by_staff, "resolution": resolution,
            "first_response": _clock(begin, first or ended, p.first_response_minutes, p, now) if begin else None}


def evaluate_many(db: Session, convs: list[Conversation], now: datetime | None = None,
                  policies: list[SLAPolicy] | None = None) -> dict[str, dict]:
    """Conversation id -> targets. Conversations without a matching policy are left out."""
    policies = active_policies(db) if policies is None else policies
    pairs = [(c, p) for c in convs if (p := policy_for(c, policies))]
    if not pairs:
        return {}
    history, now = _history(db, [c.id for c, _ in pairs]), now or utcnow()
    return {c.id: _evaluate(c, history[c.id], p, now) for c, p in pairs}


def sla_out(e: dict | None) -> dict | None:
    if e is None:
        return None

    def clock(c):
        return c and {k: v.isoformat() if isinstance(v, datetime) else v for k, v in c.items()}
    return {"policy_id": e["policy"].id, "policy_name": e["policy"].name, "by_staff": e["by_staff"],
            "first_response": clock(e["first_response"]), "resolution": clock(e["resolution"])}


# ---------------------------------------------------------------- alerts
ALERTS_FROM = "sla_alerts_from"
PARTS = ("first_response", "resolution")
ALERTS = {("first_response", "warning"): "A reply is due soon", ("first_response", "breached"): "A reply is late",
          ("resolution", "warning"): "A conversation must be resolved soon",
          ("resolution", "breached"): "A conversation is past its resolution target"}


def alerts_from(db: Session, policy_id: str | None = None, now: datetime | None = None) -> dict[str, datetime]:
    """When alerts started, for all policies and for each one that was changed since. Older deadlines are not reported,
    so that an upgrade or a stricter target does not send a message about every old case at once."""
    since = dict(get_setting(db, ALERTS_FROM) or {})
    if policy_id or "all" not in since:
        since[policy_id or "all"] = (now or utcnow()).isoformat()
        set_setting(db, ALERTS_FROM, since)
    return {k: datetime.fromisoformat(v) for k, v in since.items()}


def run_sla(db: Session, now: datetime | None = None) -> dict:
    """Warn the person in charge before a deadline, and tell supervisors when it has passed.

    Each alert is sent once for each clock: the unique key of `automation_runs` is claimed in the same transaction as
    the alert, so a second worker cannot send it again.
    """
    summary = {"warnings": 0, "breaches": 0}
    policies = active_policies(db)
    if not policies:
        return summary
    try:
        since = alerts_from(db)
        db.commit()
    except IntegrityError:  # another worker has just started them
        db.rollback()
        since = alerts_from(db)
    convs = {c.id: c for c in db.scalars(select(Conversation).where(
        Conversation.status.in_(OPEN_STATUSES), Conversation.is_test.is_(False))).all()}
    due = []
    for cid, e in evaluate_many(db, list(convs.values()), now, policies).items():
        begins = max(e["policy"].created_at, since["all"], since.get(e["policy"].id, since["all"]))
        for part in PARTS:
            c = e[part]
            if c and not c["done"] and c["state"] != "ok" and c["due_at"] >= begins:
                due.append((convs[cid], part, c, f"sla_{part}_{c['state']}", f"{cid}:{int(c['started_at'].timestamp())}"))
    if not due:
        return summary
    known = {(k, r) for k, r in db.execute(select(AutomationRun.kind, AutomationRun.target_ref)
                                           .where(AutomationRun.kind.like("sla_%"))).all()}
    for conv, part, c, kind, ref in due:
        if (kind, ref) in known:
            continue
        late = c["state"] == "breached"
        people = {conv.assigned_user_id} if conv.assigned_user_id else set(staff_with(db, "conversations.reply", conv.department_id))
        if late:
            people |= set(staff_with(db, "sla.supervise", conv.department_id))
        db.add(AutomationRun(kind=kind, target_ref=ref, contact_id=conv.contact_id, status="sent" if people else "skipped"))
        for uid in people:
            notify(db, uid, "sla_breach" if late else "sla_warning", ALERTS[part, c["state"]],
                   conv.contact.display_name or conv.contact.phone or "",
                   link=f"/inbox?id={conv.id}", entity_type="conversation", entity_id=conv.id)
        if late:
            audit(db, None, "sla.breach", "conversation", conv.id, {"target": part, "minutes": c["target_min"], "alerted": len(people)})
            from app.services import workflows
            workflows.emit(db, "sla.breach", workflows.ctx_of(conv, reason=part), ref)
        try:
            db.commit()
        except IntegrityError:  # another worker sent it first
            db.rollback()
            continue
        summary["breaches" if late else "warnings"] += 1
    if summary["warnings"] or summary["breaches"]:
        hub.publish({"type": "notification.created"})
    return summary


# ---------------------------------------------------------------- performance
def performance(db: Session, days: int, channel: str | None = None) -> dict:
    """Targets met and missed by conversations that started in the period, measured against today's policies."""
    now = utcnow()
    stmt = select(Conversation).where(Conversation.is_test.is_(False), Conversation.created_at >= now - timedelta(days=days))
    if channel:
        stmt = stmt.where(Conversation.channel == channel)
    convs = list(db.scalars(stmt).all())
    found = evaluate_many(db, convs, now)
    measured = [c for c in convs if c.id in found]

    def tally(items: list[Conversation], part: str) -> dict:
        clocks = [k for c in items if (k := found[c.id][part])]
        missed = sum(k["state"] == "breached" for k in clocks)
        met = sum(k["done"] and k["state"] != "breached" for k in clocks)
        spent = [k["elapsed_min"] for k in clocks if k["done"]]
        return {"met": met, "missed": missed, "running": len(clocks) - met - missed,
                "met_percent": rate(met, met + missed) if met + missed else None,
                "average_min": round(sum(spent) / len(spent), 1) if spent else None}

    def split(key) -> list[dict]:
        groups: dict = defaultdict(list)
        for c in measured:
            groups[key(c)].append(c)
        return [{"key": k, "conversations": len(items), **{p: tally(items, p) for p in PARTS}} for k, items in sorted(groups.items())]

    def is_late(c: Conversation) -> bool:
        return c.status in OPEN_STATUSES and any(
            (k := found[c.id][p]) and not k["done"] and k["state"] == "breached" for p in PARTS)
    late = sorted((c for c in measured if is_late(c)), key=lambda c: c.created_at)
    return {"period_days": days, "conversations": len(convs), "with_target": len(measured),
            **{p: tally(measured, p) for p in PARTS},
            "by_priority": split(lambda c: c.priority), "by_channel": split(lambda c: c.channel),
            "by_day": split(lambda c: c.created_at.date().isoformat()), "late_now": len(late),
            "late": [{"id": c.id, "name": c.contact.display_name or c.contact.phone, "priority": c.priority, "channel": c.channel,
                      "assigned_user_id": c.assigned_user_id, "sla": sla_out(found[c.id])} for c in late[:50]]}
