"""Quality evaluations of staff.

  draft -> submitted -> reviewed -> approved. A reviewer can return an evaluation to draft.

Nobody can score, change, review or approve an evaluation about themselves, and the person who wrote an evaluation
cannot review or approve it. Only the writer changes the scores: a manager who disagrees returns the evaluation, so
nobody can rewrite an evaluation and then approve it under the name of another person. `qa.manage` (an older permission) allows everything except approval.
"""
from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import Page, get_or_404, require
from app.core.reports import rows_to_csv
from app.core.security import has_permission, utcnow
from app.db.models import CallRecord, Conversation, QAScorecard, User
from app.db.session import get_db
from app.services.common import audit, notify

router = APIRouter()
DIMENSIONS = ("professionalism", "accuracy", "communication", "empathy", "timeliness", "privacy", "escalation", "resolution", "language")
READ = ("qa.view", "qa.view_own", "qa.manage")


def _can(user: User, *perms: str) -> bool:
    return any(has_permission(user.role.permissions or [], p) for p in perms)


def _visible(user: User, stmt):
    """Everyone sees an evaluation about themselves only when it is final. `qa.view_own` alone shows nothing else."""
    if _can(user, "qa.view", "qa.manage"):
        return stmt.where(or_(QAScorecard.agent_id != user.id, QAScorecard.status == "approved"))
    return stmt.where(QAScorecard.agent_id == user.id, QAScorecard.status == "approved")


def scorecard_out(s: QAScorecard) -> dict:
    return {"id": s.id, "conversation_id": s.conversation_id, "call_id": s.call_id, "agent_id": s.agent_id, "reviewer_id": s.reviewer_id,
            "scores": s.scores, "overall_score": s.overall_score, "max_score": s.max_score, "coaching_notes": s.coaching_notes,
            "status": s.status, "ai_assisted": s.ai_assisted,
            "reviewed_by": s.reviewed_by, "reviewed_at": s.reviewed_at.isoformat() if s.reviewed_at else None,
            "approved_by": s.approved_by, "approved_at": s.approved_at.isoformat() if s.approved_at else None,
            "created_at": s.created_at.isoformat(), "updated_at": s.updated_at.isoformat()}


class ScorecardIn(BaseModel):
    conversation_id: str | None = None
    call_id: str | None = None
    agent_id: str
    scores: dict[str, int] = Field(default_factory=dict)
    coaching_notes: str = Field(default="", max_length=2000)
    status: str = Field(default="submitted", pattern="^(draft|submitted)$")


def _scores(given: dict[str, int], complete: bool) -> dict[str, int]:
    unknown = [k for k in given if k not in DIMENSIONS]
    if unknown:
        raise HTTPException(422, f"Unknown areas: {', '.join(sorted(unknown))}")
    if any(not 0 <= v <= 5 for v in given.values()):
        raise HTTPException(422, "Each score must be from 1 to 5")
    scores = {k: given.get(k, 0) for k in DIMENSIONS}
    if complete and not all(scores.values()):
        raise HTTPException(422, "Score every area from 1 to 5 before you submit")
    return scores


def _load(db: Session, user: User, scorecard_id: str) -> QAScorecard:
    s = db.scalar(_visible(user, select(QAScorecard).where(QAScorecard.id == scorecard_id)))
    if s is None:
        raise HTTPException(404, "QAScorecard not found")
    return s


def _not_self(s: QAScorecard, user: User) -> None:
    if s.agent_id == user.id:
        raise HTTPException(403, "You cannot change an evaluation about yourself")


def _second_person(s: QAScorecard, user: User) -> None:
    _not_self(s, user)
    if s.reviewer_id == user.id:
        raise HTTPException(409, "A different person must check your evaluation")


def _author_or_manager(s: QAScorecard, user: User) -> None:
    _not_self(s, user)
    if s.reviewer_id != user.id and not _can(user, "qa.approve"):
        raise HTTPException(403, "Only the person who wrote this evaluation, or a manager, can delete it")


def _status(s: QAScorecard, *allowed: str) -> None:
    if s.status not in allowed:
        raise HTTPException(409, f"This evaluation is '{s.status}' and cannot be changed in this way")


def _done(db: Session, user: User, s: QAScorecard, action: str, detail: dict | None = None) -> dict:
    audit(db, user, f"qa.{action}", "qa_scorecard", s.id, {"agent_id": s.agent_id, "overall_score": s.overall_score, **(detail or {})})
    db.commit()
    return scorecard_out(s)


# ---------------------------------------------------------------- read
@router.get("/qa/scorecards")
def list_scorecards(agent_id: str | None = None, status: str | None = None, page: Page = Depends(),
                    user: User = Depends(require(*READ)), db: Session = Depends(get_db)):
    stmt = _visible(user, select(QAScorecard))
    if agent_id:
        stmt = stmt.where(QAScorecard.agent_id == agent_id)
    if status:
        stmt = stmt.where(QAScorecard.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(QAScorecard.created_at.desc()).offset(page.offset).limit(page.limit)).all()
    return {"total": total, "items": [scorecard_out(s) for s in rows]}


@router.get("/qa/scorecards/{scorecard_id}")
def get_scorecard(scorecard_id: str, user: User = Depends(require(*READ)), db: Session = Depends(get_db)):
    return scorecard_out(_load(db, user, scorecard_id))


@router.get("/qa/summary")
def qa_summary(days: int = Query(30, ge=1, le=366), user: User = Depends(require(*READ)), db: Session = Depends(get_db)):
    rows = db.scalars(_visible(user, select(QAScorecard)).where(
        QAScorecard.created_at >= utcnow() - timedelta(days=days), QAScorecard.status != "draft")).all()
    if not rows:
        return {"total_evaluations": 0, "avg_score": 0, "avg_pct": 0, "by_dimension": {}, "by_agent": []}
    agents: dict[str, list] = {}
    for r in rows:
        agents.setdefault(r.agent_id, []).append(r.overall_score)
    by_agent = [{"agent_id": a, "evaluations": len(v), "avg_score": round(sum(v) / len(v), 1)} for a, v in agents.items()]
    return {"total_evaluations": len(rows), "avg_score": round(sum(r.overall_score for r in rows) / len(rows), 1),
            "avg_pct": round(sum(r.overall_score / (r.max_score or 45) for r in rows) / len(rows) * 100, 1),
            "by_dimension": {d: round(sum((r.scores or {}).get(d, 0) for r in rows) / len(rows), 2) for d in DIMENSIONS},
            "by_agent": sorted(by_agent, key=lambda x: x["avg_score"], reverse=True)}


@router.get("/qa/export")
def export_scorecards(days: int = Query(90, ge=1, le=1830), user: User = Depends(require("qa.export", "qa.manage")),
                      db: Session = Depends(get_db)):
    rows = db.scalars(_visible(user, select(QAScorecard)).where(QAScorecard.created_at >= utcnow() - timedelta(days=days))
                      .order_by(QAScorecard.created_at.desc())).all()
    names = dict(db.execute(select(User.id, User.full_name)).all())
    head = ["Date (UTC)", "Staff", "Scored by", "Status", "Score", "Out of", *(d.capitalize() for d in DIMENSIONS), "Advice"]
    body = [[f"{s.created_at:%Y-%m-%d %H:%M}", names.get(s.agent_id, s.agent_id), names.get(s.reviewer_id, s.reviewer_id), s.status,
             s.overall_score, s.max_score, *((s.scores or {}).get(d, 0) for d in DIMENSIONS), s.coaching_notes] for s in rows]
    audit(db, user, "qa.export", "qa_scorecard", "", {"days": days, "rows": len(body)})
    db.commit()
    return Response(rows_to_csv(head, body), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="micei-quality-{days}d.csv"'})


# ---------------------------------------------------------------- write
@router.post("/qa/scorecards")
def create_scorecard(body: ScorecardIn, user: User = Depends(require("qa.create", "qa.manage")), db: Session = Depends(get_db)):
    if body.status == "submitted" and not _can(user, "qa.submit", "qa.manage"):
        raise HTTPException(403, "You can save a draft, but not submit it")
    if body.agent_id == user.id:
        raise HTTPException(403, "You cannot evaluate yourself")
    get_or_404(db, User, body.agent_id)
    if body.conversation_id:
        get_or_404(db, Conversation, body.conversation_id)
    if body.call_id:
        get_or_404(db, CallRecord, body.call_id)
    scores = _scores(body.scores, body.status == "submitted")
    s = QAScorecard(conversation_id=body.conversation_id, call_id=body.call_id, agent_id=body.agent_id, reviewer_id=user.id, scores=scores,
                    overall_score=sum(scores.values()), max_score=len(DIMENSIONS) * 5, coaching_notes=body.coaching_notes, status=body.status)
    db.add(s)
    db.flush()
    return _done(db, user, s, "create", {"status": s.status})


class ScorecardEdit(BaseModel):
    """The person and the conversation are fixed once an evaluation exists. Older callers may still send them."""
    scores: dict[str, int] = Field(default_factory=dict)
    coaching_notes: str = Field(default="", max_length=2000)


@router.put("/qa/scorecards/{scorecard_id}")
def update_scorecard(scorecard_id: str, body: ScorecardEdit, user: User = Depends(require("qa.edit", "qa.manage")),
                     db: Session = Depends(get_db)):
    s = _load(db, user, scorecard_id)
    _not_self(s, user)
    if s.reviewer_id != user.id:
        raise HTTPException(403, "Only the person who wrote this evaluation can change it. Return it to the writer instead")
    _status(s, "draft", "submitted")
    before = s.overall_score
    s.scores = _scores(body.scores, s.status == "submitted")
    s.overall_score, s.coaching_notes = sum(s.scores.values()), body.coaching_notes
    return _done(db, user, s, "update", {"previous_score": before})


@router.post("/qa/scorecards/{scorecard_id}/submit")
def submit_scorecard(scorecard_id: str, user: User = Depends(require("qa.submit", "qa.manage")), db: Session = Depends(get_db)):
    s = _load(db, user, scorecard_id)
    _not_self(s, user)
    if s.reviewer_id != user.id:
        raise HTTPException(403, "Only the person who wrote this evaluation can submit it")
    _status(s, "draft")
    _scores(s.scores or {}, True)
    s.status = "submitted"
    return _done(db, user, s, "submit")


@router.post("/qa/scorecards/{scorecard_id}/review")
def review_scorecard(scorecard_id: str, user: User = Depends(require("qa.review", "qa.manage")), db: Session = Depends(get_db)):
    s = _load(db, user, scorecard_id)
    _second_person(s, user)
    _status(s, "submitted")
    s.status, s.reviewed_by, s.reviewed_at = "reviewed", user.id, utcnow()
    return _done(db, user, s, "review")


class ReturnIn(BaseModel):
    reason: str = Field(min_length=3, max_length=300)


@router.post("/qa/scorecards/{scorecard_id}/return")
def return_scorecard(scorecard_id: str, body: ReturnIn, user: User = Depends(require("qa.review", "qa.manage")), db: Session = Depends(get_db)):
    s = _load(db, user, scorecard_id)
    _second_person(s, user)
    _status(s, "submitted", "reviewed")
    s.status, s.reviewed_by, s.reviewed_at = "draft", None, None
    notify(db, s.reviewer_id, "quality", "An evaluation was returned to you", body.reason, link=f"/qa?id={s.id}",
           entity_type="qa_scorecard", entity_id=s.id)
    return _done(db, user, s, "return", {"reason": body.reason})


@router.post("/qa/scorecards/{scorecard_id}/approve")
def approve_scorecard(scorecard_id: str, user: User = Depends(require("qa.approve")), db: Session = Depends(get_db)):
    s = _load(db, user, scorecard_id)
    _second_person(s, user)
    _status(s, "reviewed")
    s.status, s.approved_by, s.approved_at = "approved", user.id, utcnow()
    target = db.get(User, s.agent_id)
    if target and has_permission(target.role.permissions or [], "qa.view_own"):
        notify(db, target.id, "quality", "You have a new quality evaluation", link=f"/qa?id={s.id}", entity_type="qa_scorecard", entity_id=s.id)
    return _done(db, user, s, "approve")


@router.delete("/qa/scorecards/{scorecard_id}")
def delete_scorecard(scorecard_id: str, user: User = Depends(require("qa.delete", "qa.manage")), db: Session = Depends(get_db)):
    s = _load(db, user, scorecard_id)
    _author_or_manager(s, user)
    _status(s, "draft", "submitted")
    audit(db, user, "qa.delete", "qa_scorecard", s.id, scorecard_out(s))
    db.delete(s)
    db.commit()
    return {"ok": True}
