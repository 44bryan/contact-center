"""AI usage and cost reporting. Calculated estimates and typed-in supplier invoices are always shown apart."""
from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_or_404, require
from app.core.finops import CostAssumptions
from app.core.security import has_permission, utcnow
from app.db.models import AIUsageRecord, Conversation, CostEntry, Message, User
from app.db.session import get_db
from app.services.common import audit, get_setting

router = APIRouter()
CATEGORIES = ("ai", "whatsapp", "email", "sms", "telephony", "infrastructure", "other")


def _pct(xs: list[int], p: float) -> int:
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(len(xs) * p))] if xs else 0


@router.get("/costs/usage")
def usage(days: int = Query(30, ge=1, le=366), _: User = Depends(require("costs.view")), db: Session = Depends(get_db)):
    """What the AI was asked and what it cost, from the recorded calls. Cost is an estimate from the unit prices set for each provider."""
    since = utcnow() - timedelta(days=days)
    rows = db.execute(select(AIUsageRecord.created_at, AIUsageRecord.provider, AIUsageRecord.model, AIUsageRecord.task, AIUsageRecord.input_tokens,
                             AIUsageRecord.output_tokens, AIUsageRecord.latency_ms, AIUsageRecord.est_cost_usd)
                      .where(AIUsageRecord.is_test.is_(False), AIUsageRecord.created_at >= since)).all()
    groups: dict[tuple, dict] = {}
    by_task: dict[str, dict] = {}
    daily: dict[str, int] = defaultdict(int)
    for at, provider, model, task, i, o, lat, cost in rows:
        for bucket, key in ((groups, (provider, model)), (by_task, task)):
            g = bucket.setdefault(key, {"requests": 0, "input_tokens": 0, "output_tokens": 0, "est_cost_usd": 0.0, "lat": []})
            g["requests"] += 1
            g["input_tokens"] += i
            g["output_tokens"] += o
            g["est_cost_usd"] += cost
            g["lat"].append(lat)
        daily[at.date().isoformat()] += 1

    def shape(g):
        lat = g.pop("lat")
        return {**g, "est_cost_usd": round(g["est_cost_usd"], 4), "latency_median_ms": _pct(lat, 0.5), "latency_p95_ms": _pct(lat, 0.95)}

    every = [r[6] for r in rows]
    start = since.date()
    return {"days": days, "is_estimate": True, "requests": len(rows),
            "latency_median_ms": _pct(every, 0.5), "latency_p95_ms": _pct(every, 0.95),
            "by_provider_model": [{"provider": k[0], "model": k[1], **shape(g)} for k, g in sorted(groups.items(), key=lambda kv: -kv[1]["requests"])],
            "by_task": [{"task": k, **shape(g)} for k, g in sorted(by_task.items(), key=lambda kv: -kv[1]["requests"])],
            "requests_per_day": [{"date": (start + timedelta(days=n)).isoformat(), "requests": daily.get((start + timedelta(days=n)).isoformat(), 0)} for n in range(days + 1)],
            "tokens_note": "Token counts are what the provider reported. A provider that reports none shows zero."}


def _month(d) -> str:
    return f"{d.year:04d}-{d.month:02d}"


def _months_back(n: int) -> list[str]:
    now, out = utcnow(), []
    y, m = now.year, now.month
    for _ in range(n):
        out.append(f"{y:04d}-{m:02d}")
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return out[::-1]


@router.get("/costs/monthly")
def monthly(months: int = Query(6, ge=2, le=24), _: User = Depends(require("costs.view")), db: Session = Depends(get_db)):
    """Month by month: AI cost (estimate), typed-in invoices and estimates by category, and message volumes. Nothing is invented: a month with no entry is empty."""
    periods = _months_back(months)
    fx = CostAssumptions(**(get_setting(db, "cost_assumptions") or {})).usd_to_xaf
    first = utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    y, m = int(periods[0][:4]), int(periods[0][5:])
    oldest = first.replace(year=y, month=m)
    ai = defaultdict(float)
    for at, cost in db.execute(select(AIUsageRecord.created_at, AIUsageRecord.est_cost_usd).where(AIUsageRecord.is_test.is_(False), AIUsageRecord.created_at >= oldest)).all():
        ai[_month(at)] += cost
    entries = db.scalars(select(CostEntry).where(CostEntry.period.in_(periods))).all()
    table = {p: {"period": p, "ai_estimated_usd": round(ai.get(p, 0.0), 4), "billed_usd": 0.0, "estimated_usd": 0.0, "by_category": {}} for p in periods}
    for e in entries:
        usd = e.amount if e.currency == "USD" else e.amount / fx
        row = table[e.period]
        row["billed_usd" if e.kind == "billed" else "estimated_usd"] += usd
        cat = row["by_category"].setdefault(e.category, {"billed_usd": 0.0, "estimated_usd": 0.0})
        cat["billed_usd" if e.kind == "billed" else "estimated_usd"] += usd
    for row in table.values():
        for k in ("billed_usd", "estimated_usd"):
            row[k] = round(row[k], 4)
        for c in row["by_category"].values():
            c["billed_usd"], c["estimated_usd"] = round(c["billed_usd"], 4), round(c["estimated_usd"], 4)
    volumes = defaultdict(lambda: defaultdict(int))
    for at, channel in db.execute(select(Message.created_at, Conversation.channel).join(Conversation, Conversation.id == Message.conversation_id).where(Message.direction == "out", Message.created_at >= oldest, Message.sender_type != "system", Conversation.is_test.is_(False))).all():
        volumes[_month(at)][channel or "unknown"] += 1
    return {"months": list(table.values()), "volumes": {p: dict(v) for p, v in volumes.items()}, "usd_to_xaf": fx,
            "note": "AI cost is calculated from token use and the unit prices you set. Billed amounts are only what someone typed in from an invoice. A month with nothing typed in has no billed figure."}


class EntryIn(BaseModel):
    category: Literal["ai", "whatsapp", "email", "sms", "telephony", "infrastructure", "other"]
    period: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    kind: Literal["billed", "estimate"]
    amount: float = Field(gt=0, lt=1e9, allow_inf_nan=False)
    currency: Literal["USD", "XAF"] = "USD"
    reference: str = Field(default="", max_length=80)
    note: str = Field(default="", max_length=300)


def _can_edit(user: User) -> bool:
    return any(has_permission(user.role.permissions or [], p) for p in ("settings.manage", "pricing.approve"))


@router.get("/costs/entries")
def entries(period: str | None = None, _: User = Depends(require("costs.view")), db: Session = Depends(get_db)):
    stmt = select(CostEntry).order_by(CostEntry.period.desc(), CostEntry.created_at.desc()).limit(300)
    if period:
        stmt = stmt.where(CostEntry.period == period)
    return {"items": [{"id": e.id, "category": e.category, "period": e.period, "kind": e.kind, "amount": e.amount, "currency": e.currency, "reference": e.reference,
                       "note": e.note, "created_at": e.created_at.isoformat()} for e in db.scalars(stmt).all()]}


@router.post("/costs/entries", status_code=201)
def add_entry(body: EntryIn, user: User = Depends(require("costs.view")), db: Session = Depends(get_db)):
    if not _can_edit(user):
        raise HTTPException(403, "Typing in costs needs settings or pricing permission")
    if body.kind == "billed" and not body.reference.strip():
        raise HTTPException(422, "A billed amount needs an invoice or receipt reference")
    e = CostEntry(**body.model_dump(), created_by=user.id)
    db.add(e)
    audit(db, user, "costs.entry.add", "cost_entry", "", {"category": body.category, "period": body.period, "kind": body.kind})
    db.commit()
    return {"id": e.id}


@router.delete("/costs/entries/{entry_id}")
def delete_entry(entry_id: str, user: User = Depends(require("costs.view")), db: Session = Depends(get_db)):
    if not _can_edit(user):
        raise HTTPException(403, "Removing costs needs settings or pricing permission")
    e = get_or_404(db, CostEntry, entry_id)
    audit(db, user, "costs.entry.delete", "cost_entry", e.id, {"category": e.category, "period": e.period, "kind": e.kind})
    db.delete(e)
    db.commit()
    return {"deleted": True}
