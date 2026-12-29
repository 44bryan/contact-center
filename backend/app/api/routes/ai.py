from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_or_404, require
from app.ai.providers import REGISTRY
from app.ai.tools import TOOL_SCHEMAS
from app.core.config import get_settings
from app.core.security import utcnow
from app.db.models import AIAgent, AIFeedback, AIProviderConfig, AIUsageRecord, Message, PromptVersion, User
from app.db.session import get_db
from app.services import conversation as svc
from app.services.ai_control import limit_reached
from app.services.common import audit, get_setting, hub, notify, set_setting, staff_with

router = APIRouter()


def agent_out(a: AIAgent) -> dict:
    return {"id": a.id, "key": a.key, "name": a.name, "description": a.description, "system_instructions": a.system_instructions,
            "tools": a.tools or [], "channels": a.channels or [], "languages": a.languages or [], "model": a.model,
            "temperature": a.temperature, "max_tokens": a.max_tokens, "is_active": a.is_active, "prompt_version": a.prompt_version}


@router.get("/ai/agents")
def list_agents(_: User = Depends(require("ai.view")), db: Session = Depends(get_db)):
    rows = db.scalars(select(AIAgent).order_by(AIAgent.name)).all()
    return {"items": [agent_out(a) for a in rows], "available_tools": sorted(TOOL_SCHEMAS)}


class AgentPatch(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    system_instructions: str | None = Field(default=None, max_length=8000)
    tools: list[str] | None = None
    model: str | None = Field(default=None, max_length=120)
    temperature: float | None = Field(default=None, ge=0, le=1)
    max_tokens: int | None = Field(default=None, ge=50, le=2000)
    is_active: bool | None = None


@router.patch("/ai/agents/{agent_id}")
def update_agent(agent_id: str, body: AgentPatch, user: User = Depends(require("ai.manage")), db: Session = Depends(get_db)):
    a = get_or_404(db, AIAgent, agent_id)
    data = body.model_dump(exclude_none=True)
    if "tools" in data:
        unknown = [t for t in data["tools"] if t not in TOOL_SCHEMAS]
        if unknown:
            raise HTTPException(422, f"Unknown tools: {', '.join(unknown)}")
    if "system_instructions" in data and data["system_instructions"] != a.system_instructions:
        a.prompt_version += 1
        db.add(PromptVersion(agent_id=a.id, version=a.prompt_version, instructions=data["system_instructions"], created_by=user.id))
    for k, v in data.items():
        setattr(a, k, v)
    audit(db, user, "ai.agent.update", "ai_agent", a.id, {k: (v if k != "system_instructions" else "(changed)") for k, v in data.items()})
    db.commit()
    return agent_out(a)


@router.get("/ai/agents/{agent_id}/versions")
def agent_versions(agent_id: str, _: User = Depends(require("ai.view")), db: Session = Depends(get_db)):
    rows = db.scalars(select(PromptVersion).where(PromptVersion.agent_id == agent_id).order_by(PromptVersion.version.desc())).all()
    return {"items": [{"version": v.version, "instructions": v.instructions, "created_at": v.created_at.isoformat()} for v in rows]}


# ---------------------------------------------------------------- providers
def provider_out(p: AIProviderConfig) -> dict:
    import os
    return {"id": p.id, "name": p.name, "kind": p.kind, "model": p.model, "base_url": p.base_url, "region": p.region,
            "extra": p.extra or {}, "secret_env": p.secret_env, "is_default": p.is_default,
            "secret_present": bool(p.secret_env and os.getenv(p.secret_env)),  # presence only — the value is never returned
            "usd_per_million_input": p.usd_per_million_input, "usd_per_million_output": p.usd_per_million_output,
            "last_health": p.last_health or {}}


@router.get("/ai/providers")
def list_providers(_: User = Depends(require("ai.view")), db: Session = Depends(get_db)):
    rows = db.scalars(select(AIProviderConfig).order_by(AIProviderConfig.name)).all()
    kinds = [{"kind": k, "capabilities": vars(cls.capabilities)} for k, cls in REGISTRY.items()]
    return {"items": [provider_out(p) for p in rows], "kinds": kinds}


class ProviderIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    kind: str
    model: str = Field(default="", max_length=160)
    base_url: str = Field(default="", max_length=300)
    region: str = Field(default="", max_length=60)
    extra: dict = {}
    secret_env: str = Field(default="", pattern=r"^[A-Z0-9_]*$", max_length=80)
    usd_per_million_input: float = Field(default=0, ge=0)
    usd_per_million_output: float = Field(default=0, ge=0)


@router.post("/ai/providers")
def create_provider(body: ProviderIn, user: User = Depends(require("ai.manage")), db: Session = Depends(get_db)):
    if body.kind not in REGISTRY:
        raise HTTPException(422, f"Unknown provider kind. Allowed: {', '.join(REGISTRY)}")
    if svc.provider_problem(body.secret_env, body.base_url):
        raise HTTPException(422, svc.provider_problem(body.secret_env, body.base_url))
    if db.scalar(select(AIProviderConfig).where(AIProviderConfig.name == body.name)):
        raise HTTPException(409, "A provider with this name already exists")
    p = AIProviderConfig(**body.model_dump())
    db.add(p)
    db.flush()
    audit(db, user, "ai.provider.create", "ai_provider", p.id, {"name": p.name, "kind": p.kind})
    db.commit()
    return provider_out(p)


# One-click setups: the provider's address, type and key setting are known, so staff choose only the model.
QUICK = {"groq": {"name": "Groq", "kind": "openai_compatible", "base_url": "https://api.groq.com/openai/v1", "secret_env": "GROQ_API_KEY",
                  "models": ["llama-3.3-70b-specdec", "llama3-70b-8192", "llama-3.1-8b-instant"]}}


class QuickIn(BaseModel):
    model: str = Field(min_length=2, max_length=160)
    use_for: Literal["newsletter", "all"] = "newsletter"
    make_default: bool = False


@router.post("/ai/providers/quick/{preset}")
def quick_provider(preset: str, body: QuickIn, user: User = Depends(require("ai.manage")), db: Session = Depends(get_db)):
    """Create (or update) a ready-made provider and choose it for AI jobs. It never reads or returns the key: the key stays in the server settings."""
    import os
    from app.services import ai_tasks
    q = QUICK.get(preset)
    if not q:
        raise HTTPException(404, "Unknown quick setup")
    p = db.scalar(select(AIProviderConfig).where(AIProviderConfig.name == q["name"]))
    if p is None:
        p = AIProviderConfig(name=q["name"], kind=q["kind"], base_url=q["base_url"], secret_env=q["secret_env"], model=body.model, usd_per_million_input=0.0, usd_per_million_output=0.0)
        db.add(p)
        db.flush()
    else:
        p.kind, p.base_url, p.secret_env, p.model = q["kind"], q["base_url"], q["secret_env"], body.model
    if body.make_default:
        for other in db.scalars(select(AIProviderConfig).where(AIProviderConfig.is_default.is_(True))).all():
            other.is_default = False
        p.is_default = True
    tasks = [k for k, (_, needs, _wired) in ai_tasks.TASKS.items() if needs == "chat"] if body.use_for == "all" else ["newsletter"]
    for k in tasks:
        ai_tasks.save(db, k, ai_tasks.validate(db, k, {"provider_id": p.id, "model": body.model}))
    audit(db, user, "ai.provider.quick", "ai_provider", p.id, {"preset": preset, "use_for": body.use_for, "tasks": tasks})
    db.commit()
    return {**provider_out(p), "assigned": tasks, "key_present": bool(os.getenv(q["secret_env"]))}


@router.patch("/ai/providers/{provider_id}")
def update_provider(provider_id: str, body: ProviderIn, user: User = Depends(require("ai.manage")), db: Session = Depends(get_db)):
    p = get_or_404(db, AIProviderConfig, provider_id)
    if body.kind not in REGISTRY:
        raise HTTPException(422, "Unknown provider kind")
    if svc.provider_problem(body.secret_env, body.base_url):
        raise HTTPException(422, svc.provider_problem(body.secret_env, body.base_url))
    for k, v in body.model_dump().items():
        setattr(p, k, v)
    audit(db, user, "ai.provider.update", "ai_provider", p.id, {"name": p.name})
    db.commit()
    return provider_out(p)


@router.post("/ai/providers/{provider_id}/test")
def test_provider(provider_id: str, user: User = Depends(require("ai.manage")), db: Session = Depends(get_db)):
    p = get_or_404(db, AIProviderConfig, provider_id)
    try:
        health = svc.provider_from_row(p).health()
    except Exception as exc:  # noqa: BLE001
        health = {"ok": False, "error": str(exc)[:300]}
    p.last_health = {**health, "checked_at": utcnow().isoformat()}
    audit(db, user, "ai.provider.test", "ai_provider", p.id, {"ok": health["ok"]})
    db.commit()
    return p.last_health


@router.post("/ai/providers/{provider_id}/default")
def set_default_provider(provider_id: str, user: User = Depends(require("ai.manage")), db: Session = Depends(get_db)):
    """Switching provider changes where patient text is processed: it is an explicit, audited admin action —
    there is deliberately no silent automatic fallback to another provider."""
    p = get_or_404(db, AIProviderConfig, provider_id)
    for other in db.scalars(select(AIProviderConfig)).all():
        other.is_default = other.id == p.id
    audit(db, user, "ai.provider.set_default", "ai_provider", p.id, {"name": p.name, "kind": p.kind})
    db.commit()
    return provider_out(p)


# ---------------------------------------------------------------- playground
class PlaygroundIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    session: str = Field(default="default", pattern=r"^[A-Za-z0-9]{1,12}$")


@router.post("/ai/playground")
def playground(body: PlaygroundIn, user: User = Depends(require("ai.playground")), db: Session = Depends(get_db)):
    """Run a message through the full production pipeline as TEST traffic (excluded from KPIs, never delivered)."""
    return svc.handle_inbound(db, channel="playground", sender=f"pg:{user.id[:12]}:{body.session}", text=body.text,
                              sender_name=f"Playground ({user.full_name})", is_test=True, synthetic=True)


# ---------------------------------------------------------------- governance
@router.get("/ai/governance")
def governance(_: User = Depends(require("ai.view", "governance.manage")), db: Session = Depends(get_db)):
    default = svc.default_provider_row(db)
    return {"ai_enabled": bool(get_setting(db, "ai_enabled")), "reason": get_setting(db, "ai_disabled_reason") or "",
            "confidence_threshold": get_setting(db, "confidence_threshold"),
            "limits": get_setting(db, "ai_limits"), "limit_reached": limit_reached(db),
            "default_provider": {"name": default.name, "kind": default.kind} if default else {"name": "Mock", "kind": "mock"},
            "app_mode": get_settings().app_mode}


class KillSwitchIn(BaseModel):
    enabled: bool
    reason: str = Field(default="", max_length=300)


@router.post("/ai/governance/kill-switch")
def kill_switch(body: KillSwitchIn, user: User = Depends(require("governance.manage")), db: Session = Depends(get_db)):
    if not body.enabled and not body.reason.strip():
        raise HTTPException(422, "A reason is required to disable AI responses")
    set_setting(db, "ai_enabled", body.enabled, user.id)
    set_setting(db, "ai_disabled_reason", "" if body.enabled else body.reason, user.id)
    audit(db, user, "ai.kill_switch", "setting", "ai_enabled", {"enabled": body.enabled, "reason": body.reason})
    db.commit()
    hub.publish({"type": "governance.updated"})
    return {"ai_enabled": body.enabled}


@router.get("/ai/usage")
def usage(_: User = Depends(require("ai.view", "costs.view")), db: Session = Depends(get_db)):
    rows = db.execute(select(AIUsageRecord.provider, AIUsageRecord.model, func.count(), func.sum(AIUsageRecord.input_tokens),
                             func.sum(AIUsageRecord.output_tokens), func.sum(AIUsageRecord.est_cost_usd),
                             func.avg(AIUsageRecord.latency_ms))
                      .where(AIUsageRecord.is_test.is_(False)).group_by(AIUsageRecord.provider, AIUsageRecord.model)).all()
    return {"items": [{"provider": r[0], "model": r[1], "requests": r[2], "input_tokens": int(r[3] or 0),
                       "output_tokens": int(r[4] or 0), "est_cost_usd": round(float(r[5] or 0), 4),
                       "avg_latency_ms": round(float(r[6] or 0))} for r in rows]}


class FeedbackIn(BaseModel):
    verdict: Literal["good", "wrong", "unsafe"]
    note: str = Field(default="", max_length=500)


@router.post("/messages/{message_id}/feedback")
def rate_reply(message_id: str, body: FeedbackIn, user: User = Depends(require("conversations.reply")),
               db: Session = Depends(get_db)):
    """One rating per person per AI reply; rating again replaces it."""
    m = get_or_404(db, Message, message_id)
    if m.sender_type != "ai":
        raise HTTPException(422, "Only AI replies can be rated")
    row = db.scalar(select(AIFeedback).where(AIFeedback.message_id == m.id, AIFeedback.user_id == user.id))
    row = row or AIFeedback(message_id=m.id, user_id=user.id)
    was_unsafe = row.verdict == "unsafe"
    row.verdict, row.note = body.verdict, body.note.strip()
    db.add(row)
    if body.verdict == "unsafe" and not was_unsafe:
        for uid in staff_with(db, "governance.manage"):
            notify(db, uid, "ai_unsafe", "An AI reply was marked unsafe", row.note[:200], link="/ai/governance",
                   entity_type="conversation", entity_id=m.conversation_id)
    audit(db, user, "ai.feedback", "message", m.id, {"verdict": body.verdict})
    db.commit()
    return {"message_id": m.id, "verdict": row.verdict}


@router.get("/ai/evaluation")
def evaluation(days: int = Query(30, ge=1, le=366), _: User = Depends(require("ai.view", "governance.manage")),
               db: Session = Depends(get_db)):
    """How staff rated AI replies. A share is only meaningful next to the number of replies actually rated."""
    since = utcnow() - timedelta(days=days)
    replies = db.scalar(select(func.count()).select_from(Message).where(Message.sender_type == "ai", Message.created_at >= since))
    rows = db.execute(select(AIFeedback, Message).join(Message, Message.id == AIFeedback.message_id)
                      .where(AIFeedback.created_at >= since).order_by(AIFeedback.created_at.desc())).all()
    counts = {v: sum(1 for f, _m in rows if f.verdict == v) for v in ("good", "wrong", "unsafe")}
    return {"days": days, "ai_replies": replies, "rated": len(rows), **counts,
            "flagged": [{"message_id": f.message_id, "conversation_id": m.conversation_id, "verdict": f.verdict, "note": f.note,
                         "reply": m.body[:300], "created_at": f.created_at.isoformat()}
                        for f, m in rows if f.verdict != "good"][:20]}


# ---------------------------------------------------------------- one provider per AI task
@router.get("/ai/tasks")
def list_tasks(_: User = Depends(require("ai.view", "ai.manage")), db: Session = Depends(get_db)):
    """Every AI job, which provider does it, its limits, its fallbacks and how that provider has been doing."""
    from app.services import ai_tasks
    return {"items": [ai_tasks.describe(db, t) for t in ai_tasks.TASKS],
            "note": "A task with no provider chosen uses the default provider. If every provider fails the conversation simply goes to staff."}


class TaskIn(BaseModel):
    enabled: bool | None = None
    provider_id: str | None = None
    model: str | None = None
    timeout_s: int | None = None
    retries: int | None = None
    fallback_ids: list[str] | None = None
    allow_external_fallback: bool | None = None
    min_confidence: float | None = None


@router.put("/ai/tasks/{task}")
def update_task(task: str, body: TaskIn, user: User = Depends(require("ai.manage")), db: Session = Depends(get_db)):
    from app.services import ai_tasks
    if task not in ai_tasks.TASKS:
        raise HTTPException(404, "Unknown AI task")
    sent = body.model_dump(exclude_unset=True)
    try:
        cfg = ai_tasks.validate(db, task, sent)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    before = ai_tasks.config(db, task)
    ai_tasks.save(db, task, cfg)
    audit(db, user, "ai.task.update", "ai_task", task, {"changed": sorted(k for k in sent if before.get(k) != cfg.get(k))})
    db.commit()
    return ai_tasks.describe(db, task)


@router.post("/ai/tasks/{task}/test")
def test_task(task: str, user: User = Depends(require("ai.manage")), db: Session = Depends(get_db)):
    """Checks every provider in the task's chain, one by one. Sends the word ping and nothing else."""
    from app.services import ai_tasks
    if task not in ai_tasks.TASKS:
        raise HTTPException(404, "Unknown AI task")
    results = []
    for row in ai_tasks.chain(db, task):
        try:
            h = svc.provider_from_row(row).health()
        except Exception as exc:  # noqa: BLE001
            h = {"ok": False, "error": str(exc)[:300]}
        ai_tasks.record_health(row, bool(h.get("ok")), int(h.get("latency_ms") or 0), h.get("error", ""))
        results.append({"id": row.id, "name": row.name, "local": ai_tasks.is_local(row), **{k: h.get(k) for k in ("ok", "model", "latency_ms", "error")}})
    audit(db, user, "ai.task.test", "ai_task", task, {"providers": len(results), "ok": sum(1 for r in results if r["ok"])})
    db.commit()
    return {"task": task, "results": results or [{"name": "Built-in mock", "ok": True, "local": True, "model": "mock"}]}


@router.get("/ai/health")
def ai_health(_: User = Depends(require("ai.view", "ai.manage")), db: Session = Depends(get_db)):
    """Each provider's last check, and how its calls went in the last 24 hours (from the calls themselves)."""
    from datetime import timedelta
    from app.core.security import utcnow
    from app.services.ai_tasks import is_local as ai_tasks_is_local
    since = utcnow() - timedelta(hours=24)
    calls = {r[0]: (r[1], r[2]) for r in db.execute(select(AIUsageRecord.provider, func.count(), func.avg(AIUsageRecord.latency_ms))
                                                    .where(AIUsageRecord.created_at >= since, AIUsageRecord.is_test.is_(False)).group_by(AIUsageRecord.provider)).all()}
    out = []
    for p in db.scalars(select(AIProviderConfig).order_by(AIProviderConfig.name)).all():
        n, avg = calls.get(p.kind, (0, 0))
        h = p.last_health or {}
        out.append({"id": p.id, "name": p.name, "kind": p.kind, "model": p.model, "is_default": p.is_default, "local": ai_tasks_is_local(p),
                    "last_check": h, "calls_24h": n, "avg_latency_ms_24h": round(float(avg or 0)),
                    "state": "unchecked" if not h else ("healthy" if h.get("ok") else "failing")})
    return {"items": out}
