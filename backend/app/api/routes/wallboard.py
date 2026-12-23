"""Wall display and morning briefing. Counts only, so they can be shown on a shared screen."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require
from app.db.models import User
from app.db.session import get_db
from app.services import briefing as svc

router = APIRouter()


@router.get("/wallboard")
def wallboard(_: User = Depends(require("sla.supervise", "dashboard.view")), db: Session = Depends(get_db)):
    return svc.wallboard(db)


@router.get("/briefing")
def morning_briefing(_: User = Depends(require("conversations.view", "sla.supervise")), db: Session = Depends(get_db)):
    return svc.briefing(db)
