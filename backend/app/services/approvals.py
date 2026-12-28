"""Maker-checker approval for bulk messages (campaigns, newsletters, WhatsApp broadcasts) and for workflows that message patients.

Flow: draft -> submitted (pending_approval) -> reviewed -> approved -> scheduled -> sending -> completed.
Rules, all enforced here on the server so a direct API call cannot get around them:
- The person who created or submitted an item can never review, approve or reject it.
- Only roles named in the "campaign_approval" setting may review or approve (set by a Super Administrator).
- Approval is tied to a fingerprint of the content, recipients and delivery settings. Any change to those after submission sends the item back to
  draft and clears every approval. The worker checks the fingerprint again just before it starts sending.
- Every step is written to approval_events (who, when, which version, with what comment). Nothing is edited or deleted.
"""
from __future__ import annotations

import hashlib
import json

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.db.models import AuditLog, ApprovalEvent, Campaign, Newsletter, User, WhatsAppBroadcast
from app.services.common import audit, get_setting

MODELS = {"campaign": Campaign, "newsletter": Newsletter, "broadcast": WhatsAppBroadcast}
MATERIAL = {
    "retention_policy": ("category", "name", "retention_days", "basis"),
    "disposal_run": ("policy_id", "preview"),
    "wording": ("version", "name", "language", "category", "components"),
    "workflow": ("version", "trigger_type", "trigger_config", "nodes", "edges"),  # what, once approved, must not change without a new approval
    "campaign": ("name", "campaign_type", "channel", "audience_filter", "template_id", "content"),
    "newsletter": ("name", "subject", "subject_fr", "preheader", "html_content", "text_content", "blocks", "design", "audience_filter", "template_key"),
    "broadcast": ("name", "template_id", "variables", "audience_filter"),
}
EDITABLE = {"draft", "pending_approval", "reviewed", "approved", "scheduled"}  # editing after draft sends it back to draft
IN_APPROVAL = {"pending_approval", "reviewed", "approved", "scheduled"}
DEFAULT_POLICY = {
    "require_review": True,                # a separate Reviewed step before Approved
    "distinct_reviewer_and_approver": False,
    "reviewer_roles": ["Super Administrator", "Contact Centre Manager", "Administrative Director", "Deputy Administrative Director"],
    "approver_roles": ["Super Administrator", "Administrative Director", "Deputy Administrative Director"],
}


def policy(db: Session) -> dict:
    return {**DEFAULT_POLICY, **(get_setting(db, "campaign_approval") or {})}


def validate_policy(v) -> str | None:
    if not isinstance(v, dict) or set(v) - set(DEFAULT_POLICY):
        return "The approval policy has unknown fields"
    for k in ("require_review", "distinct_reviewer_and_approver"):
        if k in v and not isinstance(v[k], bool):
            return f"{k} must be true or false"
    for k in ("reviewer_roles", "approver_roles"):
        if k in v and (not isinstance(v[k], list) or not v[k] or not all(isinstance(x, str) and 0 < len(x) <= 80 for x in v[k])):
            return f"{k} must be a list of role names with at least one"
    return None


def locked(db, model, ident):
    # Serialize writers before reading the approval state. SQLite has no FOR UPDATE.
    if db.get_bind().dialect.name == "sqlite":
        db.execute(update(model).where(model.id == ident).values(id=model.id))
    row = db.get(model, ident, populate_existing=True, with_for_update={"of": model})
    if row is None:
        raise HTTPException(404, "Record not found")
    return row


def fingerprint(kind: str, item) -> str:
    data = {f: getattr(item, f, None) for f in MATERIAL[kind]}
    if kind == "workflow":
        data["version"] = getattr(item, "number", data["version"])
        data["workflow_id"] = getattr(item, "workflow_id", item.id)
    else:
        data.update(id=item.id, creator=item.created_by, submitter=getattr(item, "submitted_by", None))
        if kind == "broadcast" and item.template:
            t = item.template
            data["template"] = [t.version, t.name, t.language, t.components, t.external_id]
    return hashlib.sha256(json.dumps(data, sort_keys=True, default=str, ensure_ascii=False).encode()).hexdigest()


def schedule_hash(kind, item):
    return hashlib.sha256(json.dumps([fingerprint(kind, item), item.approved_by, item.scheduled_by,
                                      str(item.schedule_at)]).encode()).hexdigest()


def attested(db, kind, item, action, actor, digest):
    return db.scalar(select(ApprovalEvent.id).where(
        ApprovalEvent.entity_type == kind, ApprovalEvent.entity_id == item.id, ApprovalEvent.action == action,
        ApprovalEvent.actor_id == actor, ApprovalEvent.content_hash == digest).limit(1)) is not None


def workflow_authorized(db, version):
    from app.db.models import WorkflowDefinition
    w = db.get(WorkflowDefinition, version.workflow_id)
    actor = db.get(User, version.published_by) if version.published_by else None
    return (w and w.status == "published" and w.published_version == version.number and
            actor and actor.is_active and may_approve(db, actor) and
            not contributed(db, "workflow", w, actor.id) and
            attested(db, "workflow", w, "publish", actor.id, fingerprint("workflow", version)))


def may_review(db: Session, user: User) -> bool:
    return user.role.name in policy(db)["reviewer_roles"]


def may_approve(db: Session, user: User) -> bool:
    return user.role.name in policy(db)["approver_roles"]


def record(db: Session, kind: str, item, action: str, user: User | None, comment: str = "", frm: str = "", to: str = "") -> None:
    db.add(ApprovalEvent(entity_type=kind, entity_id=item.id, action=action, actor_id=user.id if user else None, comment=(comment or "")[:2000],
                         content_hash=schedule_hash(kind, item) if action == "schedule" else fingerprint(kind, item) if kind in MATERIAL else "", from_status=frm, to_status=to))
    audit(db, user, f"{kind}.{action}", kind, item.id, {"from": frm, "to": to, **({"comment": comment[:200]} if comment else {})})


def _refuse(code: int, why: str):
    raise HTTPException(code, why)


def contributed(db, kind, item, actor):
    if actor in (item.created_by, getattr(item, "submitted_by", None), item.last_edited_by):
        return True
    if db.scalar(select(AuditLog.id).where(
            AuditLog.entity == ("whatsapp_broadcast" if kind == "broadcast" else kind),
            AuditLog.entity_id == item.id, AuditLog.user_id == actor,
            AuditLog.action == f"{kind}.create").limit(1)):
        return True
    if kind == "workflow":
        return db.scalar(select(AuditLog.id).where(
            AuditLog.entity == "workflow", AuditLog.entity_id == item.id, AuditLog.user_id == actor,
            AuditLog.action.in_(("workflow.create", "workflow.update", "workflow.restore"))).limit(1)) is not None
    return db.scalar(select(ApprovalEvent.id).where(
        ApprovalEvent.entity_type == kind, ApprovalEvent.entity_id == item.id,
        ApprovalEvent.actor_id == actor, ApprovalEvent.action.in_(("edit", "submit", "invalidate"))).limit(1)) is not None


def _skip_approval() -> bool:
    from app.core.config import get_settings
    return get_settings().skip_send_approval


def _independent(db, kind, user: User, item, what: str) -> None:
    if _skip_approval():
        return
    if contributed(db, kind, item, user.id):
        _refuse(403, f"You wrote, changed or submitted this, so someone else must {what} it.")


def broadcast_problem(db: Session, item) -> str | None:
    """A broadcast needs a template Meta has approved and nothing has since flagged. Checked at every step, not only when sending."""
    from app.db.models import WhatsAppTemplate
    from app.services.whatsapp_templates import usable
    t = db.get(WhatsAppTemplate, item.template_id) if item.template_id else None
    if t is None:
        return "Choose a WhatsApp template first."
    return None if usable(t) else "The template is not approved by Meta, or has been paused, disabled or removed."


def _template_gate(db: Session, kind: str, item) -> None:
    if kind == "broadcast" and (why := broadcast_problem(db, item)):
        _refuse(409, why)


def submit(db: Session, kind: str, item, user: User) -> None:
    _template_gate(db, kind, item)
    if item.status != "draft":
        _refuse(409, f"This is '{item.status}' and cannot be submitted")
    frm = item.status
    item.status, item.submitted_by = "pending_approval", user.id
    item.reviewed_by = item.approved_by = item.scheduled_by = None
    item.approved_hash, item.rejection_comment, item.approved_at = "", "", None
    record(db, kind, item, "submit", user, "", frm, item.status)


def review(db: Session, kind: str, item, user: User, comment: str = "") -> None:
    if not may_review(db, user):
        _refuse(403, "Your role is not allowed to review bulk messages")
    _independent(db, kind, user, item, "review")
    if not attested(db, kind, item, "submit", item.submitted_by, fingerprint(kind, item)):
        _refuse(409, "The submitted version changed")
    if item.status != "pending_approval":
        _refuse(409, f"This is '{item.status}' and is not waiting for review")
    frm = item.status
    item.status, item.reviewed_by = "reviewed", user.id
    record(db, kind, item, "review", user, comment, frm, item.status)


def approve(db: Session, kind: str, item, user: User, comment: str = "") -> None:
    pol = policy(db)
    need = "reviewed" if pol["require_review"] else "pending_approval"
    if not may_approve(db, user):
        _refuse(403, "Your role is not allowed to approve bulk messages")
    _independent(db, kind, user, item, "approve")
    skip = _skip_approval()
    allowed = {"pending_approval", "reviewed"} if skip else ({"reviewed"} if pol["require_review"] else {"pending_approval", "reviewed"})
    if item.status not in allowed:
        _refuse(409, f"This is '{item.status}'; it must be '{need}' before it can be approved")
    if pol["require_review"] and pol["distinct_reviewer_and_approver"] and item.reviewed_by == user.id:
        _refuse(403, "The reviewer and the approver must be different people")
    _template_gate(db, kind, item)
    frm = item.status
    digest = fingerprint(kind, item)
    if not skip and (not attested(db, kind, item, "submit", item.submitted_by, digest) or (
            pol["require_review"] and not attested(db, kind, item, "review", item.reviewed_by, digest))):
        _refuse(409, "Submit the current version for review again")
    model = type(item)
    claimed = db.execute(update(model).where(model.id == item.id, model.status == frm)
                         .values(status="approved")).rowcount
    if claimed != 1:
        db.rollback()
        _refuse(409, "The approval state changed. Reload before continuing.")
    item.status, item.approved_by, item.approved_at, item.approved_hash = "approved", user.id, utcnow(), fingerprint(kind, item)
    record(db, kind, item, "approve", user, comment, frm, item.status)


def reject(db: Session, kind: str, item, user: User, comment: str) -> None:
    if not (may_review(db, user) or may_approve(db, user)):
        _refuse(403, "Your role is not allowed to review bulk messages")
    _independent(db, kind, user, item, "reject")
    if item.status not in ("pending_approval", "reviewed", "approved"):
        _refuse(409, f"This is '{item.status}' and cannot be rejected")
    if len((comment or "").strip()) < 3:
        _refuse(422, "Say why it is being returned, so the writer can fix it")
    frm = item.status
    item.status, item.rejection_comment = "draft", comment.strip()[:2000]
    item.reviewed_by = item.approved_by = item.scheduled_by = None
    item.approved_hash, item.approved_at = "", None
    record(db, kind, item, "reject", user, comment, frm, item.status)


def check_for_schedule(db: Session, kind: str, item, user: User) -> None:
    """Called before an item is put on the calendar. Refuses without a valid, still-current approval."""
    if item.status != "approved":
        _refuse(409, f"This is '{item.status}'. Only an approved item can be scheduled")
    problem = send_problem(kind, item, db) or (broadcast_problem(db, item) if kind == "broadcast" else None)
    if problem:
        invalidate(db, kind, item, None, problem)
        db.commit()
        _refuse(409, problem + " It was sent back to draft.")


def scheduled(db: Session, kind: str, item, user: User) -> None:
    frm = item.status
    model = type(item)
    if db.execute(update(model).where(model.id == item.id, model.status == "approved",
                                      model.approved_hash == item.approved_hash).values(status="scheduled")).rowcount != 1:
        db.rollback()
        _refuse(409, "Another request changed this schedule")
    item.status, item.scheduled_by = "scheduled", user.id
    record(db, kind, item, "schedule", user, "", frm, item.status)


def send_problem(kind: str, item, db=None) -> str | None:
    """Why this item may not be sent right now, or None. Used when scheduling and again by the worker just before it starts."""
    if _skip_approval():
        return None
    if not item.approved_by or not item.approved_hash:
        return "It has no valid approval."
    if item.approved_by in (item.created_by, getattr(item, "submitted_by", None), getattr(item, "last_edited_by", None)):
        return "The approval came from a person who wrote, changed or submitted it."
    if db is not None and contributed(db, kind, item, item.approved_by):
        return "An editor approved this item"
    if db is not None:
        actor = db.get(User, item.approved_by, populate_existing=True)
        if not actor or not actor.is_active or not may_approve(db, actor):
            return "Approval authority was revoked"
        pol = policy(db)
        if pol["require_review"]:
            reviewer = db.get(User, item.reviewed_by, populate_existing=True) if item.reviewed_by else None
            if (not reviewer or not reviewer.is_active or not may_review(db, reviewer)
                    or contributed(db, kind, item, reviewer.id)
                    or (pol["distinct_reviewer_and_approver"] and reviewer.id == actor.id)
                    or not attested(db, kind, item, "review", reviewer.id, item.approved_hash)):
                return "Current independent review required"
        if not attested(db, kind, item, "approve", actor.id, item.approved_hash):
            return "Approval record missing"
        if item.status != "approved" and not attested(db, kind, item, "schedule", item.scheduled_by, schedule_hash(kind, item)):
            return "Schedule changed after authorization"
        if kind == "broadcast" and broadcast_problem(db, item):
            return "Template is no longer available"
    if fingerprint(kind, item) != item.approved_hash:
        return "The content, recipients or delivery settings changed after approval."
    return None


def invalidate(db: Session, kind: str, item, user: User | None, why: str) -> None:
    frm = item.status
    item.status = "draft"
    item.reviewed_by = item.approved_by = item.scheduled_by = None
    item.approved_hash, item.approved_at = "", None
    record(db, kind, item, "invalidate", user, why, frm, item.status)


def before_edit(db: Session, kind: str, item, user: User, new_values: dict) -> None:
    """Call before applying an edit. Refuses when it is already going out; sends an item back to draft when a material field really changes."""
    if item.status not in EDITABLE:
        _refuse(409, f"This is '{item.status}' and cannot be modified in this way")
    changed = [f for f, v in new_values.items() if f in MATERIAL[kind] and v != getattr(item, f, None)]
    if changed:
        if item.last_edited_by and item.last_edited_by != user.id:
            # Preserve the last known editor of legacy drafts too.
            if not db.scalar(select(ApprovalEvent.id).where(
                    ApprovalEvent.entity_type == kind, ApprovalEvent.entity_id == item.id,
                    ApprovalEvent.actor_id == item.last_edited_by, ApprovalEvent.action == "edit").limit(1)):
                record(db, kind, item, "edit", db.get(User, item.last_edited_by))
        record(db, kind, item, "edit", user)
        item.last_edited_by = user.id  # whoever changes the content can never be the one who approves it
    if item.status != "draft" and changed:
        invalidate(db, kind, item, user, "Edited after submission: " + ", ".join(changed))


def messages_patients(nodes) -> bool:
    return any(isinstance(n, dict) and n.get("type") == "action" and (n.get("config") or {}).get("action") == "message_patient" for n in (nodes or []))


def authorise_workflow_publish(db: Session, w, user: User) -> None:
    """Publishing is the authorisation of a workflow's content and eligibility rules. Once authorised, its individual messages (for example
    appointment reminders) need no further approval. If it messages patients, the person who wrote or last edited it cannot publish it."""
    if not messages_patients(w.nodes):
        return
    if not may_approve(db, user):
        _refuse(403, "A workflow that messages patients must be published by an approver role (see Settings, bulk message approval)")
    if contributed(db, "workflow", w, user.id):
        _refuse(403, "You wrote this workflow, so someone else must publish it")


def history(db: Session, kind: str, item_id: str) -> list[dict]:
    rows = db.scalars(select(ApprovalEvent).where(ApprovalEvent.entity_type == kind, ApprovalEvent.entity_id == item_id).order_by(ApprovalEvent.created_at, ApprovalEvent.id)).all()
    names = {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_({r.actor_id for r in rows if r.actor_id})))} if rows else {}
    return [{"action": r.action, "actor": names.get(r.actor_id, "System" if not r.actor_id else "Former user"), "actor_id": r.actor_id, "comment": r.comment,
             "from": r.from_status, "to": r.to_status, "at": r.created_at.isoformat(), "content": r.content_hash[:8]} for r in rows]


def view(db: Session, user: User, kind: str, item) -> dict:
    pol = policy(db)
    names = {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_({x for x in (item.created_by, item.submitted_by, item.reviewed_by, item.approved_by, item.scheduled_by) if x})))}
    mine = contributed(db, kind, item, user.id)
    can_rev, can_app = may_review(db, user) and not mine, may_approve(db, user) and not mine
    return {"status": item.status, "people": {k: names.get(getattr(item, f)) for k, f in (("created", "created_by"), ("submitted", "submitted_by"), ("reviewed", "reviewed_by"), ("approved", "approved_by"), ("scheduled", "scheduled_by"))},
            "rejection_comment": item.rejection_comment, "policy": {"require_review": pol["require_review"]},
            "may": {"review": item.status == "pending_approval" and can_rev,
                    "approve": item.status == ("reviewed" if pol["require_review"] else "pending_approval") and can_app and not (pol["distinct_reviewer_and_approver"] and item.reviewed_by == user.id),
                    "reject": item.status in ("pending_approval", "reviewed", "approved") and (can_rev or can_app),
                    "own_item": mine},
            "current": (send_problem(kind, item, db) is None) if item.status in ("approved", "scheduled") else None,
            "history": history(db, kind, item.id)}
