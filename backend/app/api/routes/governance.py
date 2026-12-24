"""Retention policies, holds, patient data requests and controlled clean-up runs. See services/governance.py for the rules."""
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_or_404, require
from app.core.security import utcnow
from app.db.models import AuditLog, Contact, Conversation, DataRequest, DisposalRun, RetentionHold, RetentionPolicy, User
from app.db.session import get_db
from app.services import approvals, governance as svc
from app.services.common import audit, get_setting, new_ref, set_setting

router = APIRouter()
perm = require("governance.manage")


def cfg(db: Session) -> dict:
    return {"request_days": 30, **(get_setting(db, "governance") or {}), "second_approver": True}


def who(db: Session) -> dict[str, str]:
    return {u.id: u.full_name for u in db.scalars(select(User)).all()}


def policy_out(p: RetentionPolicy, nm: dict) -> dict:
    meta = svc.CATEGORIES.get(p.category, {})
    return {"id": p.id, "category": p.category, "category_label": meta.get("label", p.category), "action": meta.get("action"), "what": meta.get("what", ""), "name": p.name,
            "retention_days": p.retention_days, "basis": p.basis, "status": p.status, "created_by": nm.get(p.created_by or "", ""), "approved_by": nm.get(p.approved_by or "", ""),
            "approved_at": p.approved_at.isoformat() if p.approved_at else None, "created_at": p.created_at.isoformat()}


def run_out(r: DisposalRun, nm: dict, pol: dict) -> dict:
    return {"id": r.id, "policy_id": r.policy_id, "policy": pol.get(r.policy_id, ""), "status": r.status, "preview": {k: v for k, v in (r.preview or {}).items() if k not in ("ids", "ids_all")}, "result": r.result,
            "created_by": nm.get(r.created_by or "", ""), "approved_by": nm.get(r.approved_by or "", ""), "approved_at": r.approved_at.isoformat() if r.approved_at else None,
            "executed_at": r.executed_at.isoformat() if r.executed_at else None, "created_at": r.created_at.isoformat()}


def request_out(r: DataRequest, nm: dict, c: Contact | None) -> dict:
    return {"id": r.id, "ref": r.ref, "kind": r.kind, "status": r.status, "contact_id": r.contact_id, "patient": (c.display_name if c else ""), "requester_note": r.requester_note,
            "correction": r.correction, "identity_method": r.identity_method, "identity_checked_by": nm.get(r.identity_checked_by or "", ""),
            "due_at": r.due_at.isoformat() if r.due_at else None, "overdue": bool(r.due_at and r.due_at < utcnow() and r.status not in ("completed", "rejected")),
            "created_by": nm.get(r.created_by or "", ""), "decided_by": nm.get(r.decided_by or "", ""), "decision_note": r.decision_note, "result": r.result,
            "completed_at": r.completed_at.isoformat() if r.completed_at else None, "created_at": r.created_at.isoformat()}


# ---------------------------------------------------------------- overview and settings
@router.get("/governance/overview")
def overview(user: User = Depends(perm), db: Session = Depends(get_db)):
    now = utcnow()
    open_ = ("received", "verified", "approved", "blocked")
    return {"categories": [{"key": k, **{x: v[x] for x in ("label", "action", "what", "class")}} for k, v in svc.CATEGORIES.items()], "never": svc.NEVER,
            "policies": {s: db.scalar(select(func.count()).select_from(RetentionPolicy).where(RetentionPolicy.status == s)) for s in ("draft", "approved", "retired")},
            "active_holds": db.scalar(select(func.count()).select_from(RetentionHold).where(RetentionHold.active.is_(True))),
            "requests_open": db.scalar(select(func.count()).select_from(DataRequest).where(DataRequest.status.in_(open_))),
            "requests_overdue": db.scalar(select(func.count()).select_from(DataRequest).where(DataRequest.status.in_(open_), DataRequest.due_at < now)),
            "settings": cfg(db),
            "notice": "No retention period is set by this system. The hospital decides each period and the rule it comes from. Nothing is removed automatically."}


@router.put("/governance/settings")
def put_settings(body: dict, user: User = Depends(perm), db: Session = Depends(get_db)):
    days, second = body.get("request_days"), body.get("second_approver")
    if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= 90 or second is not True:
        raise HTTPException(422, "request_days must be 1 to 90 and second_approver must be true")
    set_setting(db, "governance", {"request_days": days, "second_approver": second})
    audit(db, user, "governance.settings", "setting", "governance", {"request_days": days, "second_approver": second})
    db.commit()
    return cfg(db)


# ---------------------------------------------------------------- policies
class PolicyIn(BaseModel):
    category: Literal["conversation_text", "media_files", "call_records", "inactive_contacts", "test_mail"]
    name: str = Field(min_length=3, max_length=160)
    retention_days: int = Field(ge=30, le=3650)
    basis: str = Field(min_length=15, max_length=2000)


@router.get("/governance/policies")
def policies(_: User = Depends(perm), db: Session = Depends(get_db)):
    nm = who(db)
    return {"items": [policy_out(p, nm) for p in db.scalars(select(RetentionPolicy).order_by(RetentionPolicy.created_at.desc())).all()]}


@router.post("/governance/policies", status_code=201)
def add_policy(body: PolicyIn, user: User = Depends(perm), db: Session = Depends(get_db)):
    p = RetentionPolicy(**body.model_dump(), created_by=user.id)
    db.add(p)
    db.flush()
    audit(db, user, "retention.policy_create", "retention_policy", p.id, {"category": p.category, "days": p.retention_days})
    db.commit()
    return policy_out(p, who(db))


@router.put("/governance/policies/{pid}")
def edit_policy(pid: str, body: PolicyIn, user: User = Depends(perm), db: Session = Depends(get_db)):
    p = approvals.locked(db, RetentionPolicy, pid)
    if p.status != "draft":
        raise HTTPException(409, "Only a draft can be changed. Retire this policy and write a new one.")
    for k, v in body.model_dump().items():
        setattr(p, k, v)
    audit(db, user, "retention.policy_update", "retention_policy", p.id, {"days": p.retention_days})
    db.commit()
    return policy_out(p, who(db))


@router.post("/governance/policies/{pid}/approve")
def approve_policy(pid: str, user: User = Depends(perm), db: Session = Depends(get_db)):
    p = approvals.locked(db, RetentionPolicy, pid)
    if p.status != "draft":
        raise HTTPException(409, "Only a draft can be approved")
    if p.created_by == user.id or db.scalar(select(AuditLog.id).where(
            AuditLog.entity == "retention_policy", AuditLog.entity_id == p.id, AuditLog.user_id == user.id,
            AuditLog.action.in_(("retention.policy_create", "retention.policy_update"))).limit(1)):
        raise HTTPException(403, "Someone other than the author must approve a retention policy")
    p.status, p.approved_by, p.approved_at = "approved", user.id, utcnow()
    approvals.record(db, "retention_policy", p, "approve", user)
    audit(db, user, "retention.policy_approve", "retention_policy", p.id, {"category": p.category, "days": p.retention_days})
    db.commit()
    return policy_out(p, who(db))


@router.post("/governance/policies/{pid}/retire")
def retire_policy(pid: str, user: User = Depends(perm), db: Session = Depends(get_db)):
    p = approvals.locked(db, RetentionPolicy, pid)
    p.status = "retired"
    audit(db, user, "retention.policy_retire", "retention_policy", p.id)
    db.commit()
    return policy_out(p, who(db))


@router.get("/governance/policies/{pid}/preview")
def policy_preview(pid: str, _: User = Depends(perm), db: Session = Depends(get_db)):
    p = approvals.locked(db, RetentionPolicy, pid)
    out = svc.preview(db, p.category, p.retention_days)
    out.pop("ids", None)
    out.pop("ids_all", None)
    return out


# ---------------------------------------------------------------- clean-up runs
class RunIn(BaseModel):
    policy_id: str


@router.get("/governance/runs")
def runs(_: User = Depends(perm), db: Session = Depends(get_db)):
    nm = who(db)
    pol = {p.id: p.name for p in db.scalars(select(RetentionPolicy)).all()}
    return {"items": [run_out(r, nm, pol) for r in db.scalars(select(DisposalRun).order_by(DisposalRun.created_at.desc()).limit(50)).all()]}


@router.post("/governance/runs", status_code=201)
def start_run(body: RunIn, user: User = Depends(perm), db: Session = Depends(get_db)):
    p = approvals.locked(db, RetentionPolicy, body.policy_id)
    if p.status != "approved":
        raise HTTPException(409, "Only an approved retention policy can be run")
    if db.scalar(select(DisposalRun.id).where(DisposalRun.policy_id == p.id, DisposalRun.status.in_(("previewed", "approved")))):
        raise HTTPException(409, "There is already a clean-up waiting for this policy")
    r = DisposalRun(policy_id=p.id, preview=svc.preview(db, p.category, p.retention_days), created_by=user.id)
    if not r.preview["count"]:
        raise HTTPException(409, "Nothing is old enough under this policy yet")
    db.add(r)
    db.flush()
    audit(db, user, "retention.run_preview", "disposal_run", r.id, {"policy": p.id, "count": r.preview["count"]})
    db.commit()
    return run_out(r, who(db), {p.id: p.name})


@router.post("/governance/runs/{rid}/approve")
def approve_run(rid: str, user: User = Depends(perm), db: Session = Depends(get_db)):
    r = approvals.locked(db, DisposalRun, rid)
    if r.status != "previewed":
        raise HTTPException(409, "This clean-up is not waiting for approval")
    if r.created_by == user.id:
        raise HTTPException(403, "Someone other than the person who prepared it must approve a clean-up")
    r.status, r.approved_by, r.approved_at = "approved", user.id, utcnow()
    approvals.record(db, "disposal_run", r, "approve", user)
    audit(db, user, "retention.run_approve", "disposal_run", r.id, {"count": r.preview.get("count")})
    db.commit()
    return run_out(r, who(db), {})


@router.post("/governance/runs/{rid}/execute")
def execute_run(rid: str, user: User = Depends(perm), db: Session = Depends(get_db)):
    r = approvals.locked(db, DisposalRun, rid)
    p = db.get(RetentionPolicy, r.policy_id)
    if r.status != "approved":
        raise HTTPException(409, "Only an approved clean-up can be carried out")
    if not r.approved_by or r.approved_by == r.created_by or not p.approved_by or p.approved_by == p.created_by:
        raise HTTPException(409, "Independent approvals required for both policy and clean-up")
    if p.status != "approved":
        raise HTTPException(409, "The policy is no longer approved")
    for kind, item in (("retention_policy", p), ("disposal_run", r)):
        actor = db.get(User, item.approved_by)
        if not actor or not actor.is_active or not approvals.attested(
                db, kind, item, "approve", item.approved_by, approvals.fingerprint(kind, item)):
            raise HTTPException(409, "Approval missing or approved content changed")
    if utcnow() - r.approved_at > timedelta(hours=48):
        r.status = "cancelled"
        audit(db, user, "retention.run_expired", "disposal_run", r.id)
        db.commit()
        raise HTTPException(409, "The approval is older than 48 hours. Prepare the clean-up again.")
    # What is eligible now, not what was eligible at preview: a hold or a new message since then protects the record.
    still = svc.eligible(db, p.category, p.retention_days)
    previewed = set(r.preview.get("ids_all") or [])
    chosen = [i for i in still if i in previewed]  # only what the approver was shown
    result = svc.carry_out(db, p.category, chosen)
    result["skipped_since_preview"] = max(int(r.preview.get("count", 0)) - len(chosen), 0)
    r.status, r.executed_at, r.result = "executed", utcnow(), result
    audit(db, user, "retention.run_execute", "disposal_run", r.id, {"category": p.category, **result})
    db.commit()
    return run_out(r, who(db), {p.id: p.name})


@router.post("/governance/runs/{rid}/cancel")
def cancel_run(rid: str, user: User = Depends(perm), db: Session = Depends(get_db)):
    r = approvals.locked(db, DisposalRun, rid)
    if r.status not in ("previewed", "approved"):
        raise HTTPException(409, "This clean-up is already finished")
    r.status = "cancelled"
    audit(db, user, "retention.run_cancel", "disposal_run", r.id)
    db.commit()
    return run_out(r, who(db), {})


# ---------------------------------------------------------------- holds
class HoldIn(BaseModel):
    scope: Literal["contact", "conversation"]
    subject_id: str
    reason: str = Field(min_length=5, max_length=300)


@router.get("/governance/holds")
def holds(active: bool | None = None, _: User = Depends(perm), db: Session = Depends(get_db)):
    stmt = select(RetentionHold).order_by(RetentionHold.created_at.desc()).limit(200)
    if active is not None:
        stmt = stmt.where(RetentionHold.active.is_(active))
    nm = who(db)
    out = []
    for h in db.scalars(stmt).all():
        subject = db.get(Contact if h.scope == "contact" else Conversation, h.subject_id)
        label = (subject.display_name if h.scope == "contact" and subject else (subject.contact.display_name if subject else ""))
        out.append({"id": h.id, "scope": h.scope, "subject_id": h.subject_id, "subject": label, "reason": h.reason, "active": h.active, "placed_by": nm.get(h.placed_by or "", ""),
                    "released_by": nm.get(h.released_by or "", ""), "created_at": h.created_at.isoformat()})
    return {"items": out}


@router.post("/governance/holds", status_code=201)
def place_hold(body: HoldIn, user: User = Depends(perm), db: Session = Depends(get_db)):
    get_or_404(db, Contact if body.scope == "contact" else Conversation, body.subject_id)
    if db.scalar(select(RetentionHold.id).where(RetentionHold.scope == body.scope, RetentionHold.subject_id == body.subject_id, RetentionHold.active.is_(True))):
        raise HTTPException(409, "There is already a hold on this")
    h = RetentionHold(scope=body.scope, subject_id=body.subject_id, reason=body.reason.strip(), placed_by=user.id)
    db.add(h)
    db.flush()
    audit(db, user, "retention.hold_place", "retention_hold", h.id, {"scope": h.scope, "subject": h.subject_id})
    db.commit()
    return {"id": h.id}


@router.post("/governance/holds/{hid}/release")
def release_hold(hid: str, user: User = Depends(perm), db: Session = Depends(get_db)):
    h = get_or_404(db, RetentionHold, hid)
    if not h.active:
        raise HTTPException(409, "This hold is already released")
    h.active, h.released_by, h.released_at = False, user.id, utcnow()
    audit(db, user, "retention.hold_release", "retention_hold", h.id, {"scope": h.scope, "subject": h.subject_id})
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- patient data requests
class RequestIn(BaseModel):
    kind: Literal["access", "correction", "deletion"]
    contact_id: str
    requester_note: str = Field(default="", max_length=2000)
    correction: dict = Field(default_factory=dict)


@router.get("/governance/requests")
def list_requests(status: str | None = None, _: User = Depends(perm), db: Session = Depends(get_db)):
    stmt = select(DataRequest).order_by(DataRequest.created_at.desc()).limit(200)
    if status:
        stmt = stmt.where(DataRequest.status == status)
    nm = who(db)
    return {"items": [request_out(r, nm, db.get(Contact, r.contact_id)) for r in db.scalars(stmt).all()]}


@router.post("/governance/requests", status_code=201)
def new_request(body: RequestIn, user: User = Depends(perm), db: Session = Depends(get_db)):
    c = get_or_404(db, Contact, body.contact_id)
    if c.merged_into_id:
        raise HTTPException(409, "This record was merged into another. Use the surviving record.")
    if body.kind == "correction":
        if not body.correction or set(body.correction) - set(svc.CORRECTABLE):
            raise HTTPException(422, f"Say what to correct: {', '.join(svc.CORRECTABLE)}")
    r = DataRequest(ref=new_ref("DSR"), kind=body.kind, contact_id=c.id, requester_note=body.requester_note.strip(), correction=body.correction if body.kind == "correction" else {},
                    due_at=utcnow() + timedelta(days=cfg(db)["request_days"]), created_by=user.id)
    db.add(r)
    db.flush()
    audit(db, user, "datarequest.create", "data_request", r.id, {"kind": r.kind, "ref": r.ref})
    db.commit()
    return request_out(r, who(db), c)


class VerifyIn(BaseModel):
    method: str = Field(min_length=3, max_length=60)


@router.post("/governance/requests/{rid}/verify")
def verify(rid: str, body: VerifyIn, user: User = Depends(perm), db: Session = Depends(get_db)):
    r = get_or_404(db, DataRequest, rid)
    if r.status != "received":
        raise HTTPException(409, "The identity has already been checked")
    r.status, r.identity_method, r.identity_checked_by, r.identity_checked_at = "verified", body.method.strip(), user.id, utcnow()
    audit(db, user, "datarequest.verify", "data_request", r.id, {"method": r.identity_method})
    db.commit()
    return request_out(r, who(db), db.get(Contact, r.contact_id))


class DecideIn(BaseModel):
    approve: bool
    note: str = Field(default="", max_length=1000)


@router.post("/governance/requests/{rid}/decide")
def decide(rid: str, body: DecideIn, user: User = Depends(perm), db: Session = Depends(get_db)):
    r = get_or_404(db, DataRequest, rid)
    if r.status != "verified":
        raise HTTPException(409, "Check the person's identity before deciding")
    if r.created_by == user.id:
        raise HTTPException(403, "Someone other than the person who recorded the request must decide")
    if not body.approve and len(body.note.strip()) < 5:
        raise HTTPException(422, "Say why the request is refused")
    r.status, r.decided_by, r.decided_at, r.decision_note = ("approved" if body.approve else "rejected"), user.id, utcnow(), body.note.strip()
    audit(db, user, f"datarequest.{r.status}", "data_request", r.id, {"kind": r.kind})
    db.commit()
    return request_out(r, who(db), db.get(Contact, r.contact_id))


@router.post("/governance/requests/{rid}/complete")
def complete(rid: str, user: User = Depends(perm), db: Session = Depends(get_db)):
    """Carry out an approved request. An access request returns the data once and keeps no copy."""
    r = get_or_404(db, DataRequest, rid)
    if r.status not in ("approved", "blocked"):
        raise HTTPException(409, "Only an approved request can be carried out")
    c = get_or_404(db, Contact, r.contact_id)
    export = None
    if r.kind == "access":
        export = svc.export_for(db, c)
        r.result = {"conversations": len(export["conversations"]), "appointments": len(export["appointments"])}
    elif r.kind == "correction":
        try:
            r.result = {"fields_changed": svc.apply_correction(db, c, r.correction)}
        except ValueError as e:
            raise HTTPException(422, str(e)) from None
    else:
        stops = svc.obligations(db, c.id)
        if c.id in svc.held(db)[0]:
            stops.append("A retention hold is active on this person.")
        if db.scalar(select(RetentionHold.id).join(Conversation, Conversation.id == RetentionHold.subject_id).where(
                RetentionHold.active.is_(True), RetentionHold.scope == "conversation", Conversation.contact_id == c.id).limit(1)):
            stops.append("A retention hold is active on one of their conversations.")
        if stops:
            r.status, r.result = "blocked", {"reasons": stops}
            audit(db, user, "datarequest.blocked", "data_request", r.id, {"reasons": len(stops)})
            db.commit()
            return request_out(r, who(db), c)
        r.result = {**svc.anonymise_contact(db, c), "kept": "Dates, counts and outcomes stay in reports. Audit logs are kept. Medical records are held elsewhere and must be handled by the hospital's records team."}
    r.status, r.completed_at = "completed", utcnow()
    audit(db, user, "datarequest.complete", "data_request", r.id, {"kind": r.kind, **{k: v for k, v in r.result.items() if isinstance(v, int)}})
    db.commit()
    return {**request_out(r, who(db), c), **({"export": export} if export else {})}
