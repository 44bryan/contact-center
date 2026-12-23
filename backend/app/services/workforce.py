"""Who is meant to be working, and when. Shifts, breaks, leave and holidays, checked for conflicts and counted for cover.

All times are hospital local time. Routing only looks at the schedule when an administrator switches `enforce` on, so a
hospital that has not entered its rota yet is never left without anyone to take a conversation.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Holiday, Leave, Shift, User
from app.services.common import get_setting, local_now

MAX_HOURS = 12
DEFAULTS = {"enforce": False, "min_coverage": 1}


def settings(db: Session) -> dict:
    return {**DEFAULTS, **(get_setting(db, "workforce") or {})}


def parse(v) -> datetime:
    return v if isinstance(v, datetime) else datetime.fromisoformat(str(v))


def break_spans(shift: Shift) -> list[tuple[datetime, datetime]]:
    return [(parse(b["start_at"]), parse(b["end_at"])) for b in (shift.breaks or [])]


def is_closed_day(db: Session, day: date) -> Holiday | None:
    return db.scalar(select(Holiday).where(Holiday.day == day, Holiday.closed.is_(True)))


def on_leave(db: Session, user_id: str, day: date) -> bool:
    return db.scalar(select(Leave.id).where(Leave.user_id == user_id, Leave.status == "approved",
                                            Leave.start_date <= day, Leave.end_date >= day).limit(1)) is not None


def leave_days(db: Session, user_ids: list[str], first: date, last: date) -> set[tuple[str, date]]:
    out: set[tuple[str, date]] = set()
    for lv in db.scalars(select(Leave).where(Leave.user_id.in_(user_ids or [""]), Leave.status == "approved",
                                             Leave.start_date <= last, Leave.end_date >= first)).all():
        d = max(lv.start_date, first)
        while d <= min(lv.end_date, last):
            out.add((lv.user_id, d))
            d += timedelta(days=1)
    return out


def working_at(shift: Shift, at: datetime) -> bool:
    return shift.start_at <= at < shift.end_at and not any(a <= at < b for a, b in break_spans(shift))


def on_shift_ids(db: Session, at: datetime | None = None, department_id: str | None = None) -> set[str]:
    """People who are meant to be answering at this moment: on a shift, not on a break, not on leave."""
    at = at or local_now()
    ids = set()
    for s in db.scalars(select(Shift).where(Shift.start_at <= at, Shift.end_at > at)).all():
        if not working_at(s, at) or on_leave(db, s.user_id, at.date()):
            continue
        if department_id and s.department_id and s.department_id != department_id:
            continue
        ids.add(s.user_id)
    return ids


def status_now(db: Session, user_id: str, at: datetime | None = None) -> dict:
    at = at or local_now()
    leave = on_leave(db, user_id, at.date())
    shift = db.scalar(select(Shift).where(Shift.user_id == user_id, Shift.start_at <= at, Shift.end_at > at))
    brk = bool(shift and any(a <= at < b for a, b in break_spans(shift)))
    return {"on_leave": leave, "on_shift": bool(shift) and not leave and not brk, "on_break": brk and not leave,
            "shift_end": shift.end_at.isoformat() if shift and not leave else None, "department_id": shift.department_id if shift else None}


def conflicts(db: Session, user_id: str, start: datetime, end: datetime, breaks: list, exclude: str | None = None) -> dict:
    """`errors` stop the shift being saved; `warnings` can be accepted by the supervisor."""
    errors: list[str] = []
    warnings: list[str] = []
    if end <= start:
        errors.append("The shift must end after it starts.")
        return {"errors": errors, "warnings": warnings}
    if end - start > timedelta(hours=MAX_HOURS):
        warnings.append(f"This shift is longer than {MAX_HOURS} hours.")
    for s in db.scalars(select(Shift).where(Shift.user_id == user_id, Shift.start_at < end, Shift.end_at > start)).all():
        if s.id != exclude:
            errors.append(f"This person already has a shift from {s.start_at:%H:%M} to {s.end_at:%H:%M} on {s.start_at:%d %b}.")
    d = start.date()
    while d <= end.date():
        if on_leave(db, user_id, d):
            errors.append(f"This person is on approved leave on {d:%d %b}.")
        if (h := is_closed_day(db, d)):
            warnings.append(f"{d:%d %b} is a closed holiday ({h.name}).")
        d += timedelta(days=1)
    for b in breaks:
        try:
            a, z = parse(b["start_at"]), parse(b["end_at"])
        except (KeyError, ValueError, TypeError):
            errors.append("A break has no valid start and end.")
            continue
        if not (start <= a < z <= end):
            errors.append("A break must be inside the shift.")
    spans = sorted((parse(b["start_at"]), parse(b["end_at"])) for b in breaks if "start_at" in b and "end_at" in b)
    if any(spans[i][1] > spans[i + 1][0] for i in range(len(spans) - 1)):
        errors.append("Breaks overlap each other.")
    return {"errors": errors, "warnings": warnings}


def coverage(db: Session, first: date, days: int, department_id: str | None = None) -> dict:
    """Staff on duty per hour, and the hours where fewer than the required number are working while the hospital is open."""
    from app.services.routing import is_open
    cfg = settings(db)
    need = max(int(cfg["min_coverage"]), 0)
    last = first + timedelta(days=days)
    users = {u.id: u for u in db.scalars(select(User).where(User.is_active.is_(True))).all()}
    away = leave_days(db, list(users), first, last)
    shifts = db.scalars(select(Shift).where(Shift.start_at < datetime.combine(last, datetime.min.time()),
                                            Shift.end_at > datetime.combine(first, datetime.min.time()))).all()
    grid, gaps = [], []
    for i in range(days):
        day = first + timedelta(days=i)
        hours = []
        for h in range(24):
            at = datetime.combine(day, datetime.min.time()) + timedelta(hours=h)
            staff = {s.user_id for s in shifts if s.user_id in users and working_at(s, at) and (s.user_id, day) not in away
                     and (not department_id or not s.department_id or s.department_id == department_id)}
            holiday = is_closed_day(db, day) is not None
            open_ = is_open(db, at) and not holiday
            hours.append({"hour": h, "staff": len(staff), "open": open_})
            if open_ and need and len(staff) < need:
                gaps.append({"day": day.isoformat(), "hour": h, "staff": len(staff), "needed": need})
        grid.append({"day": day.isoformat(), "closed_holiday": is_closed_day(db, day) is not None, "hours": hours})
    return {"required": need, "days": grid, "gaps": gaps, "gap_hours": len(gaps)}


def hours_this_week(db: Session, at: datetime | None = None) -> dict[str, float]:
    at = at or local_now()
    monday = datetime.combine(at.date() - timedelta(days=at.weekday()), datetime.min.time())
    total: dict[str, float] = {}
    for s in db.scalars(select(Shift).where(Shift.start_at >= monday, Shift.start_at < monday + timedelta(days=7))).all():
        gone = sum((b - a).total_seconds() for a, b in break_spans(s))
        total[s.user_id] = total.get(s.user_id, 0) + ((s.end_at - s.start_at).total_seconds() - gone) / 3600
    return {k: round(v, 1) for k, v in total.items()}
