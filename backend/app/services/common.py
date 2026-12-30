"""Settings store, audit trail, realtime event hub and small shared helpers."""
from __future__ import annotations

import asyncio
import secrets
import string
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import has_permission
from app.db.models import AppSetting, AuditLog, Notification, User

SETTING_DEFAULTS: dict = {
    "ai_enabled": True,                 # global kill switch (False = humans only)
    "ai_disabled_reason": "",
    "confidence_threshold": 0.5,
    "default_language": "en",
    "task_escalation_hours": 24,  # an open follow-up this long overdue is passed to a supervisor
    "delegated_roles": ["Contact Centre Agent"],  # roles an IT Administrator may create and manage
    "default_theme": "",                # "" = each browser's own choice
    "emergency_message": {"en": "", "fr": ""},  # hospital-approved wording; empty = built-in default
    "emergency_patterns": [],           # empty = built-in defaults (pending clinical approval)
    "complaint_sla_hours": 72,
    "cost_assumptions": {},
    "hospital_contact": {"phone": "", "email": "", "address": ""},
    "automation": {"reminders_enabled": True, "reminder_offsets_hours": [24, 2], "survey_enabled": True,
                   "ticket_notifications_enabled": True, "whatsapp_reminder_template": ""},
    "webchat_enabled": True,
    "routing": {"auto_assign": False, "max_open_per_agent": 8, "reassign_minutes": 0},
    "workforce": {"enforce": False, "min_coverage": 1},
    "campaign_approval": {"require_review": True, "distinct_reviewer_and_approver": False,
                          "reviewer_roles": ["Super Administrator", "Contact Centre Manager", "Administrative Director", "Deputy Administrative Director"],
                          "approver_roles": ["Super Administrator", "Administrative Director", "Deputy Administrative Director"]},
    # days: 0 = Monday. Times are hospital local time. The hospital must confirm these before switching them on.
    "opening_hours": {"enabled": False, "days": [0, 1, 2, 3, 4], "start": "07:30", "end": "17:00"},
    "out_of_hours_message": {
        "en": "Our team is not at work at the moment. Your message is recorded and someone will reply when we open. "
              "If your eyes or health need urgent attention, go to the nearest emergency service now.",
        "fr": "Notre équipe n'est pas disponible pour le moment. Votre message est enregistré et une réponse vous sera "
              "donnée à la réouverture. En cas d'urgence pour vos yeux ou votre santé, rendez-vous immédiatement au "
              "service d'urgence le plus proche."},
    # 0 = no limit. external_assist: may staff send conversation text to an outside model to draft with.
    "ai_limits": {"daily_requests": 0, "daily_tokens": 0, "stop_at_budget": False, "max_replies_per_conversation": 0,
                  "external_assist": False},
    # How long a sign-in lasts: absolute_hours whatever the activity, idle_minutes without any request. Takes effect for new sign-ins
    # (idle applies at once). The defaults come from SESSION_ABSOLUTE_HOURS / SESSION_IDLE_MINUTES.
    "session_policy": {"absolute_hours": None, "idle_minutes": None},
    "monthly_budget_usd": 0,            # 0 = no budget set
    "budget_alert_percent": 80,
}


def get_setting(db: Session, key: str):
    row = db.get(AppSetting, key)
    return row.value.get("v") if row else SETTING_DEFAULTS.get(key)


def set_setting(db: Session, key: str, value, user_id: str | None = None) -> None:
    row = db.get(AppSetting, key)
    if row:
        row.value, row.updated_by = {"v": value}, user_id
    else:
        db.add(AppSetting(key=key, value={"v": value}, updated_by=user_id))
        db.flush()  # a second change to the same new setting in one request must find this row, not add a duplicate


def audit(db: Session, user: User | None, action: str, entity: str = "", entity_id: str = "",
          detail: dict | None = None, ip: str = "") -> None:
    """Append an audit record. The caller commits (so the record is atomic with the change it describes)."""
    db.add(AuditLog(user_id=user.id if user else None, actor=user.email if user else "system", action=action,
                    entity=entity, entity_id=entity_id or "", detail=detail or {}, ip=ip))


def new_ref(prefix: str) -> str:
    alphabet = string.ascii_uppercase.replace("O", "").replace("I", "") + "23456789"
    return f"{prefix}-" + "".join(secrets.choice(alphabet) for _ in range(6))


def local_now() -> datetime:
    """Current hospital local time as a naive datetime (appointment slots are stored in local time)."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo(get_settings().timezone)).replace(tzinfo=None)
    except Exception:  # noqa: BLE001 - tz database missing: Africa/Douala is UTC+1 all year
        return (datetime.now(timezone.utc) + timedelta(hours=1)).replace(tzinfo=None)


class EventHub:
    """In-process WebSocket fan-out. With several API replicas, back this with Redis pub/sub."""

    def __init__(self):
        self.clients: set = set()
        self.loop: asyncio.AbstractEventLoop | None = None

    async def connect(self, ws) -> None:
        await ws.accept(subprotocol="bearer" if ws.scope.get("subprotocols") else None)
        self.loop = asyncio.get_running_loop()
        self.clients.add(ws)

    def disconnect(self, ws) -> None:
        self.clients.discard(ws)

    async def _send(self, event: dict) -> None:
        for ws in list(self.clients):
            try:
                if event.get("type") in ws.state.allowed:
                    await ws.send_json(event)
            except Exception:  # noqa: BLE001
                self.clients.discard(ws)

    def publish(self, event: dict) -> None:
        """Safe to call from sync request handlers and background threads; never raises."""
        if not self.clients or not self.loop:
            return
        try:
            asyncio.run_coroutine_threadsafe(self._send(event), self.loop)
        except RuntimeError:
            pass


hub = EventHub()


def staff_with(db: Session, permission: str, department_id: str | None = None) -> list[str]:
    """Active staff whose role has this permission. People from another department are left out.

    Super Administrators can do everything, so they are only used when nobody else has the permission.
    """
    users = [u for u in db.scalars(select(User).where(User.is_active.is_(True))).all()
             if not (department_id and u.department_id and u.department_id != department_id)]
    named = [u.id for u in users if permission in (u.role.permissions or [])]
    return named or [u.id for u in users if has_permission(u.role.permissions or [], permission)]


def notify(db: Session, user_id: str, kind: str, title: str, body: str = "",
           link: str = "", entity_type: str = "", entity_id: str = "") -> Notification:
    """Create an in-app notification for a user."""
    n = Notification(user_id=user_id, kind=kind, title=title, body=body,
                     link=link, entity_type=entity_type, entity_id=entity_id)
    db.add(n)
    return n


# The three current themes must match frontend/src/theme.ts. The earlier eleven are still ACCEPTED (and kept if already saved)
# so that nothing stored becomes invalid; the web app maps them to the nearest current theme when it reads them.
THEME_IDS = ("micei", "graphite", "contrast",
             "clinical", "blue", "ocean", "emerald", "indigo", "platinum", "midnight", "champagne", "amethyst")
