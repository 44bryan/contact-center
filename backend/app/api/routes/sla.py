"""Reply targets: policies, the state of one conversation, and performance."""
import re

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_or_404, require
from app.core.reports import rows_to_csv
from app.core.security import has_permission
from app.db.models import Conversation, Department, SLAPolicy, User
from app.db.session import get_db
from app.services import sla
from app.services.common import audit

router = APIRouter()


def sla_policy_out(p: SLAPolicy) -> dict:
    return {"id": p.id, "name": p.name, "description": p.description, "department_id": p.department_id, "priority": p.priority,
            "first_response_target_min": p.first_response_minutes, "resolution_target_min": p.resolution_minutes,
            "business_hours_only": p.business_hours_only, "business_start": p.business_start, "business_end": p.business_end,
            "business_days": p.business_days, "is_active": p.is_active, "created_at": p.created_at.isoformat()}


class SLAPolicyIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=300)
    department_id: str | None = None
    priority: str = Field(default="normal", pattern="^(low|normal|high|urgent)$")
    first_response_minutes: int = Field(default=30, ge=1, le=43200)
    resolution_minutes: int = Field(default=1440, ge=1, le=43200)
    business_hours_only: bool = True
    # Optional, so that callers written before these fields existed keep the stored values.
    business_start: str | None = None
    business_end: str | None = None
    business_days: list[int] | None = None
    is_active: bool = True

    @model_validator(mode="after")
    def check_hours(self):
        for v in (self.business_start, self.business_end):
            if v is not None and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", v):
                raise ValueError("Working hours must look like 07:30")
        if self.business_days is not None and (not self.business_days or any(not 1 <= d <= 7 for d in self.business_days)):
            raise ValueError("Choose at least one working day")
        return self


def _fill(db: Session, p: SLAPolicy, body: SLAPolicyIn) -> dict:
    if body.department_id:
        get_or_404(db, Department, body.department_id)
    values = {k: v for k, v in body.model_dump().items() if v is not None or k == "department_id"}
    if "business_days" in values:
        values["business_days"] = sorted(set(values["business_days"]))
    if values.get("business_start", p.business_start or "07:00") >= values.get("business_end", p.business_end or "18:00"):
        raise HTTPException(422, "Working hours must end after they start")
    for k, v in values.items():
        setattr(p, k, v)
    return values


@router.get("/sla/policies")
def list_sla_policies(_: User = Depends(require("conversations.reply", "settings.manage", "sla.supervise")), db: Session = Depends(get_db)):
    rows = db.scalars(select(SLAPolicy).order_by(SLAPolicy.priority, SLAPolicy.name)).all()
    return {"items": [sla_policy_out(p) for p in rows]}


@router.post("/sla/policies")
def create_sla_policy(body: SLAPolicyIn, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    p = SLAPolicy()
    values = _fill(db, p, body)
    db.add(p)
    db.flush()
    audit(db, user, "sla.policy_create", "sla_policy", p.id, values)
    db.commit()
    return sla_policy_out(p)


@router.put("/sla/policies/{policy_id}")
def update_sla_policy(policy_id: str, body: SLAPolicyIn, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    p = get_or_404(db, SLAPolicy, policy_id)
    audit(db, user, "sla.policy_update", "sla_policy", p.id, _fill(db, p, body))
    sla.alerts_from(db, p.id)
    db.commit()
    return sla_policy_out(p)


@router.delete("/sla/policies/{policy_id}")
def delete_sla_policy(policy_id: str, user: User = Depends(require("settings.manage")), db: Session = Depends(get_db)):
    p = get_or_404(db, SLAPolicy, policy_id)
    audit(db, user, "sla.policy_delete", "sla_policy", p.id, {"name": p.name})
    db.delete(p)
    db.commit()
    return {"ok": True}


@router.get("/sla/status/{conversation_id}")
def sla_status(conversation_id: str, _: User = Depends(require("conversations.view")), db: Session = Depends(get_db)):
    conv = get_or_404(db, Conversation, conversation_id)
    e = sla.evaluate_many(db, [conv]).get(conv.id)
    if e is None:
        raise HTTPException(404, "No matching SLA policy found for this conversation")
    f, r = e["first_response"], e["resolution"]
    return {**sla.sla_out(e), "first_response_target_min": e["policy"].first_response_minutes, "resolution_target_min": e["policy"].resolution_minutes,
            "first_response_elapsed_min": f["elapsed_min"] if f else None, "resolution_elapsed_min": r["elapsed_min"] if r else None,
            "first_response_status": f["state"] if f else "not_applicable", "resolution_status": r["state"] if r else "not_applicable",
            "first_response_at": f["done_at"].isoformat() if f and f["done_at"] else None,
            "is_resolved": conv.status in ("resolved", "closed")}


CSV_KEYS = [("met", "met"), ("missed", "missed"), ("running", "running"), ("met_percent", "met %"), ("average_min", "average minutes")]


def _csv(data: dict) -> bytes:
    head = ["Group", "Value", "Conversations"] + [f"{part}: {label}" for part in ("First reply", "Resolution") for _, label in CSV_KEYS]
    groups = [("All", [{**data, "key": "", "conversations": data["with_target"]}]), ("Priority", data["by_priority"]),
              ("Channel", data["by_channel"]), ("Day", data["by_day"])]
    return rows_to_csv(head, [[g, r["key"], r["conversations"]] + [r[p][k] for p in sla.PARTS for k, _ in CSV_KEYS] for g, items in groups for r in items])


@router.get("/sla/performance")
def sla_performance(days: int = Query(30, ge=1, le=366), channel: str | None = None, format: str = Query("json", pattern="^(json|csv)$"),
                    user: User = Depends(require("dashboard.view", "sla.supervise")), db: Session = Depends(get_db)):
    data = sla.performance(db, days, channel)
    if format == "csv":
        audit(db, user, "report.export", "report", "", {"report": "sla", "days": days, "format": "csv"})
        db.commit()
        return Response(_csv(data), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="micei-sla-{days}d.csv"'})
    if not has_permission(user.role.permissions or [], "conversations.view"):
        data["late"] = []  # reading the names of patients needs permission to read conversations
    return data
