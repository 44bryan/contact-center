"""Schedules, leave, holidays, the live board and cover. Everyone can see and request their own; supervisors plan for others."""
from datetime import date, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import current_user, get_or_404, require
from app.core.security import utcnow
from app.db.models import Conversation, FollowUpTask, Holiday, Leave, Shift, User
from app.db.session import get_db
from app.services import workforce as svc
from app.services.common import audit, local_now, notify, set_setting, staff_with
from app.services.routing import CLOSED

router = APIRouter()


def shift_out(s: Shift, names: dict[str, str]) -> dict:
    return {"id": s.id, "user_id": s.user_id, "user": names.get(s.user_id, ""), "start_at": s.start_at.isoformat(), "end_at": s.end_at.isoformat(),
            "department_id": s.department_id, "breaks": s.breaks or [], "note": s.note}


def leave_out(x: Leave, names: dict[str, str]) -> dict:
    return {"id": x.id, "user_id": x.user_id, "user": names.get(x.user_id, ""), "start_date": x.start_date.isoformat(), "end_date": x.end_date.isoformat(),
            "kind": x.kind, "status": x.status, "note": x.note, "decided_by": names.get(x.decided_by or "", ""), "days": (x.end_date - x.start_date).days + 1}


def names(db: Session) -> dict[str, str]:
    return {u.id: u.full_name for u in db.scalars(select(User)).all()}


def can_manage(user: User) -> bool:
    perms = user.role.permissions or []
    return "*" in perms or "workforce.manage" in perms


class Break(BaseModel):
    start_at: datetime
    end_at: datetime


class ShiftIn(BaseModel):
    user_id: str
    start_at: datetime
    end_at: datetime
    department_id: str | None = None
    breaks: list[Break] = Field(default_factory=list, max_length=6)
    note: str = Field(default="", max_length=200)
    accept_warnings: bool = False


def _check(db: Session, body: ShiftIn, exclude: str | None = None) -> list[str]:
    target = get_or_404(db, User, body.user_id)
    if not target.is_active:
        raise HTTPException(409, "This account is not active")
    res = svc.conflicts(db, body.user_id, body.start_at.replace(tzinfo=None), body.end_at.replace(tzinfo=None),
                        [{"start_at": b.start_at.isoformat(), "end_at": b.end_at.isoformat()} for b in body.breaks], exclude)
    if res["errors"]:
        raise HTTPException(409, " ".join(res["errors"]))
    if res["warnings"] and not body.accept_warnings:
        raise HTTPException(409, "Check this first: " + " ".join(res["warnings"]) + " Save again to accept.")
    return res["warnings"]


@router.get("/workforce/board")
def board(user: User = Depends(require("workforce.view")), db: Session = Depends(get_db)):
    """Now: who is meant to be working, who is actually online, and how busy each person is."""
    load = dict(db.execute(select(Conversation.assigned_user_id, func.count()).where(
        Conversation.assigned_user_id.is_not(None), Conversation.status.notin_(CLOSED), Conversation.is_test.is_(False)).group_by(Conversation.assigned_user_id)).all())
    tasks = dict(db.execute(select(FollowUpTask.assigned_user_id, func.count()).where(
        FollowUpTask.assigned_user_id.is_not(None), FollowUpTask.status == "open").group_by(FollowUpTask.assigned_user_id)).all())
    week = svc.hours_this_week(db)
    items = []
    for u in db.scalars(select(User).where(User.is_active.is_(True)).order_by(User.full_name)).all():
        if not any(p in (u.role.permissions or []) for p in ("conversations.reply", "*")):
            continue
        st = svc.status_now(db, u.id)
        online = u.availability in ("available", "busy", "in_call")
        items.append({"id": u.id, "full_name": u.full_name, "role": u.role.name, "department_id": u.department_id, "availability": u.availability,
                      **st, "open_conversations": load.get(u.id, 0), "open_tasks": tasks.get(u.id, 0), "hours_this_week": week.get(u.id, 0),
                      "late": st["on_shift"] and not online, "unscheduled": online and not st["on_shift"] and not st["on_leave"]})
    cfg = svc.settings(db)
    return {"items": items, "settings": cfg, "now": local_now().isoformat(), "closed_today": (h.name if (h := svc.is_closed_day(db, local_now().date())) else None)}


@router.put("/workforce/settings")
def put_settings(body: dict, user: User = Depends(require("workforce.manage")), db: Session = Depends(get_db)):
    cfg = {"enforce": body.get("enforce"), "min_coverage": body.get("min_coverage")}
    if not isinstance(cfg["enforce"], bool) or isinstance(cfg["min_coverage"], bool) or not isinstance(cfg["min_coverage"], int) or not 0 <= cfg["min_coverage"] <= 50:
        raise HTTPException(422, "enforce must be true or false and min_coverage a number from 0 to 50")
    set_setting(db, "workforce", cfg)
    audit(db, user, "workforce.settings", "setting", "workforce", cfg)
    db.commit()
    return cfg


@router.get("/workforce/shifts")
def shifts(start: date | None = None, days: int = Query(7, ge=1, le=62), user_id: str | None = None, department_id: str | None = None,
           user: User = Depends(require("workforce.view")), db: Session = Depends(get_db)):
    first = datetime.combine(start or local_now().date(), datetime.min.time())
    stmt = select(Shift).where(Shift.start_at < first + timedelta(days=days), Shift.end_at > first).order_by(Shift.start_at)
    if user_id:
        stmt = stmt.where(Shift.user_id == user_id)
    if department_id:
        stmt = stmt.where(Shift.department_id == department_id)
    nm = names(db)
    return {"items": [shift_out(s, nm) for s in db.scalars(stmt).all()]}


@router.post("/workforce/shifts", status_code=201)
def create_shift(body: ShiftIn, user: User = Depends(require("workforce.manage")), db: Session = Depends(get_db)):
    warnings = _check(db, body)
    s = Shift(user_id=body.user_id, start_at=body.start_at.replace(tzinfo=None), end_at=body.end_at.replace(tzinfo=None), department_id=body.department_id,
              breaks=[{"start_at": b.start_at.isoformat(), "end_at": b.end_at.isoformat()} for b in body.breaks], note=body.note, created_by=user.id)
    db.add(s)
    db.flush()
    audit(db, user, "shift.create", "shift", s.id, {"user_id": s.user_id, "start": s.start_at.isoformat(), "end": s.end_at.isoformat(), "warnings": len(warnings)})
    if s.user_id != user.id:
        notify(db, s.user_id, "shift", "A shift was planned for you", f"{s.start_at:%a %d %b, %H:%M} to {s.end_at:%H:%M}", link="/my-schedule")
    db.commit()
    return shift_out(s, names(db))


@router.put("/workforce/shifts/{sid}")
def update_shift(sid: str, body: ShiftIn, user: User = Depends(require("workforce.manage")), db: Session = Depends(get_db)):
    s = get_or_404(db, Shift, sid)
    _check(db, body, exclude=sid)
    s.user_id, s.start_at, s.end_at, s.department_id, s.note = body.user_id, body.start_at.replace(tzinfo=None), body.end_at.replace(tzinfo=None), body.department_id, body.note
    s.breaks = [{"start_at": b.start_at.isoformat(), "end_at": b.end_at.isoformat()} for b in body.breaks]
    audit(db, user, "shift.update", "shift", s.id, {"user_id": s.user_id})
    if s.user_id != user.id:
        notify(db, s.user_id, "shift", "Your shift was changed", f"{s.start_at:%a %d %b, %H:%M} to {s.end_at:%H:%M}", link="/my-schedule")
    db.commit()
    return shift_out(s, names(db))


@router.delete("/workforce/shifts/{sid}")
def delete_shift(sid: str, user: User = Depends(require("workforce.manage")), db: Session = Depends(get_db)):
    s = get_or_404(db, Shift, sid)
    audit(db, user, "shift.delete", "shift", s.id, {"user_id": s.user_id, "start": s.start_at.isoformat()})
    if s.user_id != user.id:
        notify(db, s.user_id, "shift", "A shift was removed", f"{s.start_at:%a %d %b, %H:%M}", link="/my-schedule")
    db.delete(s)
    db.commit()
    return {"ok": True}


class RepeatIn(BaseModel):
    week_start: date  # any date in the week to copy; the week is Monday to Sunday
    weeks: int = Field(ge=1, le=12)


@router.post("/workforce/shifts/repeat")
def repeat(body: RepeatIn, user: User = Depends(require("workforce.manage")), db: Session = Depends(get_db)):
    """Copy one week's shifts onto the next weeks. A copy that would clash with leave or another shift is skipped and listed."""
    monday = datetime.combine(body.week_start - timedelta(days=body.week_start.weekday()), datetime.min.time())
    source = db.scalars(select(Shift).where(Shift.start_at >= monday, Shift.start_at < monday + timedelta(days=7))).all()
    made, skipped = 0, []
    for w in range(1, body.weeks + 1):
        gap = timedelta(days=7 * w)
        for s in source:
            start, end = s.start_at + gap, s.end_at + gap
            brks = [{"start_at": (svc.parse(b["start_at"]) + gap).isoformat(), "end_at": (svc.parse(b["end_at"]) + gap).isoformat()} for b in (s.breaks or [])]
            res = svc.conflicts(db, s.user_id, start, end, brks)
            if res["errors"]:
                skipped.append({"user_id": s.user_id, "start_at": start.isoformat(), "why": res["errors"][0]})
                continue
            db.add(Shift(user_id=s.user_id, start_at=start, end_at=end, department_id=s.department_id, breaks=brks, note=s.note, created_by=user.id))
            db.flush()
            made += 1
    audit(db, user, "shift.repeat", "shift", None, {"created": made, "skipped": len(skipped), "weeks": body.weeks})
    db.commit()
    return {"created": made, "skipped": skipped}


@router.get("/workforce/coverage")
def cover(start: date | None = None, days: int = Query(7, ge=1, le=31), department_id: str | None = None,
          _: User = Depends(require("workforce.view")), db: Session = Depends(get_db)):
    return svc.coverage(db, start or local_now().date(), days, department_id)


@router.get("/workforce/me")
def mine(user: User = Depends(current_user), db: Session = Depends(get_db)):
    now = local_now()
    nm = names(db)
    rows = db.scalars(select(Shift).where(Shift.user_id == user.id, Shift.end_at > now, Shift.start_at < now + timedelta(days=31)).order_by(Shift.start_at)).all()
    leaves = db.scalars(select(Leave).where(Leave.user_id == user.id, Leave.end_date >= now.date(), Leave.status != "cancelled").order_by(Leave.start_date)).all()
    return {"shifts": [shift_out(s, nm) for s in rows], "leave": [leave_out(x, nm) for x in leaves], "status": svc.status_now(db, user.id),
            "holidays": [{"day": h.day.isoformat(), "name": h.name, "closed": h.closed} for h in db.scalars(select(Holiday).where(Holiday.day >= now.date()).order_by(Holiday.day).limit(10)).all()]}


# ---------------------------------------------------------------- leave
class LeaveIn(BaseModel):
    start_date: date
    end_date: date
    kind: Literal["annual", "sick", "training", "other"] = "annual"
    note: str = Field(default="", max_length=300)
    user_id: str | None = None


@router.get("/workforce/leave")
def leaves(status: str | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    stmt = select(Leave).order_by(Leave.start_date.desc()).limit(200)
    if not (can_manage(user) or "workforce.view" in (user.role.permissions or [])):
        stmt = stmt.where(Leave.user_id == user.id)
    if status:
        stmt = stmt.where(Leave.status == status)
    nm = names(db)
    return {"items": [leave_out(x, nm) for x in db.scalars(stmt).all()]}


@router.post("/workforce/leave", status_code=201)
def request_leave(body: LeaveIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    who = body.user_id or user.id
    if who != user.id and not can_manage(user):
        raise HTTPException(403, "You can only ask for your own leave")
    if body.end_date < body.start_date or (body.end_date - body.start_date).days > 120:
        raise HTTPException(422, "The leave must end on or after the day it starts, and last at most 120 days")
    if db.scalar(select(Leave.id).where(Leave.user_id == who, Leave.status.in_(("requested", "approved")), Leave.start_date <= body.end_date, Leave.end_date >= body.start_date)):
        raise HTTPException(409, "There is already leave for some of these days")
    x = Leave(user_id=who, start_date=body.start_date, end_date=body.end_date, kind=body.kind, note=body.note,
              status="approved" if (who != user.id and can_manage(user)) else "requested", decided_by=user.id if (who != user.id and can_manage(user)) else None,
              decided_at=utcnow() if (who != user.id and can_manage(user)) else None)
    db.add(x)
    db.flush()
    audit(db, user, "leave.create", "leave", x.id, {"user_id": who, "status": x.status})
    if x.status == "requested":
        for uid in staff_with(db, "workforce.manage"):
            if uid != user.id:
                notify(db, uid, "leave", "Leave requested", f"{user.full_name}: {x.start_date:%d %b} to {x.end_date:%d %b}", link="/workforce")
    db.commit()
    return leave_out(x, names(db))


class Decision(BaseModel):
    approve: bool


@router.post("/workforce/leave/{lid}/decide")
def decide_leave(lid: str, body: Decision, user: User = Depends(require("workforce.manage")), db: Session = Depends(get_db)):
    x = get_or_404(db, Leave, lid)
    if x.user_id == user.id:
        raise HTTPException(403, "Someone else must decide on your own leave")
    if x.status != "requested":
        raise HTTPException(409, "This request has already been decided")
    x.status, x.decided_by, x.decided_at = ("approved" if body.approve else "rejected"), user.id, utcnow()
    clash = db.scalars(select(Shift).where(Shift.user_id == x.user_id, Shift.start_at < datetime.combine(x.end_date + timedelta(days=1), datetime.min.time()),
                                           Shift.end_at > datetime.combine(x.start_date, datetime.min.time()))).all() if body.approve else []
    audit(db, user, f"leave.{x.status}", "leave", x.id, {"user_id": x.user_id, "shifts_affected": len(clash)})
    notify(db, x.user_id, "leave", f"Your leave was {x.status}", f"{x.start_date:%d %b} to {x.end_date:%d %b}", link="/my-schedule")
    db.commit()
    return {**leave_out(x, names(db)), "shifts_affected": [shift_out(s, names(db)) for s in clash]}


@router.post("/workforce/leave/{lid}/cancel")
def cancel_leave(lid: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    x = get_or_404(db, Leave, lid)
    if x.user_id != user.id and not can_manage(user):
        raise HTTPException(403, "You can only cancel your own leave")
    if x.status in ("cancelled", "rejected"):
        raise HTTPException(409, "This request is already closed")
    x.status = "cancelled"
    audit(db, user, "leave.cancel", "leave", x.id, {"user_id": x.user_id})
    db.commit()
    return leave_out(x, names(db))


# ---------------------------------------------------------------- holidays
class HolidayIn(BaseModel):
    day: date
    name: str = Field(min_length=2, max_length=120)
    closed: bool = True


@router.get("/workforce/holidays")
def holidays(_: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Holiday).where(Holiday.day >= local_now().date() - timedelta(days=30)).order_by(Holiday.day)).all()
    return {"items": [{"id": h.id, "day": h.day.isoformat(), "name": h.name, "closed": h.closed} for h in rows]}


@router.post("/workforce/holidays", status_code=201)
def add_holiday(body: HolidayIn, user: User = Depends(require("workforce.manage")), db: Session = Depends(get_db)):
    if db.scalar(select(Holiday.id).where(Holiday.day == body.day)):
        raise HTTPException(409, "This day is already listed")
    h = Holiday(day=body.day, name=body.name.strip(), closed=body.closed)
    db.add(h)
    db.flush()
    audit(db, user, "holiday.create", "holiday", h.id, {"day": body.day.isoformat(), "closed": body.closed})
    db.commit()
    return {"id": h.id, "day": h.day.isoformat(), "name": h.name, "closed": h.closed}


@router.delete("/workforce/holidays/{hid}")
def delete_holiday(hid: str, user: User = Depends(require("workforce.manage")), db: Session = Depends(get_db)):
    h = get_or_404(db, Holiday, hid)
    audit(db, user, "holiday.delete", "holiday", h.id, {"day": h.day.isoformat()})
    db.delete(h)
    db.commit()
    return {"ok": True}
