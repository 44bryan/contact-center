"""Newsletter studio: design with blocks, preview, test email, templates, suppression list and delivery report."""
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import Page, get_or_404, require
from app.api.routes.campaigns import _require_status, newsletter_out
from app.ai.providers import ChatMessage, ProviderError
from app.core.config import get_settings
from app.core.security import utcnow
from app.db.models import Delivery, EmailSuppression, Newsletter, NewsletterTemplate, SandboxEmail, User
from app.db.session import get_db
from app.services import ai_tasks, approvals
from app.services import newsletter_studio as studio
from app.services import outbound
from app.services.common import audit
from app.services.suppression import ADDRESS, suppress

router = APIRouter(tags=["newsletter studio"])
EDIT = require("campaigns.manage", "settings.manage")
VIEW = require("campaigns.view", "campaigns.manage", "settings.manage")


class DesignIn(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    subject: str | None = Field(default=None, max_length=300)
    subject_fr: str | None = Field(default=None, max_length=300)
    preheader: str | None = Field(default=None, max_length=200)
    blocks: list[dict] = Field(max_length=studio.MAX_BLOCKS)
    design: dict = Field(default_factory=dict)
    template_key: str | None = Field(default=None, max_length=60)


def clean_blocks(blocks: list[dict]) -> list[dict]:
    """Keep only the fields each kind of block uses, with sane lengths, so nothing odd is stored or rendered."""
    keep = {"header": ("text", "sub"), "text": ("text",), "image": ("url", "alt", "link"), "button": ("label", "url"), "columns": ("columns",),
            "divider": (), "spacer": ("height",), "footer": ("text",)}
    out = []
    for b in blocks:
        t = b.get("type")
        if t not in keep:
            raise HTTPException(422, "Unknown kind of block")
        row: dict = {"type": t}
        for f in keep[t]:
            v = b.get(f)
            if f == "columns":
                row[f] = [str(c)[:3000] for c in (v or [])][:2]
            elif f == "height":
                row[f] = max(8, min(80, int(v or 24)))
            elif v is not None:
                row[f] = str(v)[:3000 if t in ("text", "footer") else 1000]
        out.append(row)
    return out


@router.get("/newsletter-studio/templates")
def templates(_: User = Depends(VIEW), db: Session = Depends(get_db)):
    mine = db.scalars(select(NewsletterTemplate).order_by(NewsletterTemplate.name)).all()
    return {"items": [{**t, "builtin": True} for t in studio.SYSTEM_TEMPLATES]
            + [{"key": t.id, "name": t.name, "description": t.description, "blocks": t.blocks, "design": t.design, "builtin": False} for t in mine],
            "placeholders": studio.TOKENS, "default_design": studio.DEFAULT_DESIGN}


class TemplateIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=300)
    blocks: list[dict] = Field(min_length=1, max_length=studio.MAX_BLOCKS)
    design: dict = Field(default_factory=dict)


@router.post("/newsletter-studio/templates", status_code=201)
def save_template(body: TemplateIn, user: User = Depends(EDIT), db: Session = Depends(get_db)):
    if db.scalar(select(NewsletterTemplate.id).where(NewsletterTemplate.name == body.name.strip())) or body.name.strip() in {t["name"] for t in studio.SYSTEM_TEMPLATES}:
        raise HTTPException(409, "A template with this name already exists")
    t = NewsletterTemplate(name=body.name.strip(), description=body.description, blocks=clean_blocks(body.blocks), design=studio.design_of(body.design), created_by=user.id)
    db.add(t)
    db.flush()
    audit(db, user, "newsletter.template_save", "newsletter_template", t.id)
    db.commit()
    return {"id": t.id, "name": t.name}


@router.delete("/newsletter-studio/templates/{template_id}", status_code=204)
def delete_template(template_id: str, user: User = Depends(EDIT), db: Session = Depends(get_db)):
    t = get_or_404(db, NewsletterTemplate, template_id)
    audit(db, user, "newsletter.template_delete", "newsletter_template", t.id)
    db.delete(t)
    db.commit()


@router.put("/newsletters/{newsletter_id}/design")
def save_design(newsletter_id: str, body: DesignIn, user: User = Depends(EDIT), db: Session = Depends(get_db)):
    n = approvals.locked(db, Newsletter, newsletter_id)
    if n.status not in approvals.EDITABLE:
        raise HTTPException(409, f"This newsletter is '{n.status}' and cannot be modified in this way")
    before, was = approvals.fingerprint("newsletter", n), n.status
    n.blocks, n.design = clean_blocks(body.blocks), studio.design_of(body.design)
    for f in ("name", "subject", "subject_fr", "preheader", "template_key"):
        if getattr(body, f) is not None:
            setattr(n, f, getattr(body, f))
    n.html_content, n.text_content = studio.render(n.blocks, n.design, {"first_name": "Sample", "name": "Sample Patient"}, subject=n.subject, preheader=n.preheader,
                                                    unsubscribe_url="https://example.invalid/unsubscribe")  # kept for the list; each recipient gets their own
    if approvals.fingerprint("newsletter", n) != before:
        approvals.record(db, "newsletter", n, "edit", user)
        n.last_edited_by = user.id
    if was != "draft" and approvals.fingerprint("newsletter", n) != before:  # changed after submission: every approval is cleared
        approvals.invalidate(db, "newsletter", n, user, "Design edited after submission")
    audit(db, user, "newsletter.design", "newsletter", n.id, {"blocks": len(n.blocks)})
    db.commit()
    return {**newsletter_out(n), "blocks": n.blocks, "design": n.design, "check": studio.validate(n.blocks, n.design, n.subject)}


@router.get("/newsletters/{newsletter_id}/design")
def get_design(newsletter_id: str, _: User = Depends(VIEW), db: Session = Depends(get_db)):
    n = get_or_404(db, Newsletter, newsletter_id)
    return {**newsletter_out(n), "blocks": n.blocks or [], "design": studio.design_of(n.design), "check": studio.validate(n.blocks or [], n.design, n.subject)}


class PreviewIn(BaseModel):
    blocks: list[dict] = Field(max_length=studio.MAX_BLOCKS)
    design: dict = Field(default_factory=dict)
    subject: str = Field(default="", max_length=300)
    preheader: str = Field(default="", max_length=200)
    language: Literal["en", "fr"] = "en"


@router.post("/newsletter-studio/preview")
def preview(body: PreviewIn, _: User = Depends(VIEW)):
    """Renders the current design for a made-up recipient. Nothing is saved or sent."""
    blocks = clean_blocks(body.blocks)
    html, text = studio.render(blocks, body.design, {"first_name": "Amina", "name": "Amina Demo"}, subject=body.subject, preheader=body.preheader,
                               unsubscribe_url="https://example.invalid/unsubscribe", french=body.language == "fr")
    return {"html": html, "text": text, "check": studio.validate(blocks, body.design, body.subject)}


class TestSend(BaseModel):
    to: str = Field(max_length=200)
    language: Literal["en", "fr"] = "en"


@router.post("/newsletters/{newsletter_id}/test-send")
def test_send(newsletter_id: str, body: TestSend, user: User = Depends(EDIT), db: Session = Depends(get_db)):
    """A single test copy to any address a member of staff types: it need not be a contact, a member or staff. One address at a time, never a list.
    With no mail provider connected it is kept in the test mailbox, and the answer says so."""
    n = get_or_404(db, Newsletter, newsletter_id)
    to = body.to.strip().lower()
    if not ADDRESS.match(to):
        raise HTTPException(422, "Enter an email address")
    from app.db.models import AuditLog, EmailSuppression
    if db.scalar(select(EmailSuppression.id).where(EmailSuppression.email == to)):
        raise HTTPException(409, "This address asked not to receive email, or its mailbox does not exist")
    since = utcnow() - timedelta(hours=24)
    sent_today = db.scalar(select(func.count()).select_from(AuditLog).where(AuditLog.action == "newsletter.test_send", AuditLog.user_id == user.id, AuditLog.created_at >= since)) or 0
    if sent_today >= 30:
        raise HTTPException(429, "You have sent 30 test emails in the last 24 hours. Try again tomorrow")
    check = studio.validate(n.blocks or [], n.design, n.subject)
    errors = [e for e in check["errors"] if "(button): the link must start" not in e]  # a test may go out before the links are chosen
    if errors:
        raise HTTPException(422, errors[0])
    subject = studio.fill_subject((n.subject_fr if body.language == "fr" else "") or n.subject, n.design, {"first_name": "Test", "name": "Test Recipient"})
    html, text = studio.render(n.blocks, n.design, {"first_name": "Test", "name": "Test Recipient"}, subject=f"[TEST] {subject}", preheader=n.preheader,
                               unsubscribe_url="https://example.invalid/unsubscribe", french=body.language == "fr")
    s = get_settings()
    live = bool(s.smtp_host and s.smtp_from) and s.app_mode != "demo"
    if live:
        from app.channels.voice import SmtpEmailSender
        r = SmtpEmailSender(s.smtp_host, s.smtp_port, s.smtp_user, s.smtp_password, s.smtp_from).send(to, f"[TEST] {subject}", text, html=html)
        if not r.get("ok"):
            raise HTTPException(502, r.get("error") or "The mail server refused the test email")
        audit(db, user, "newsletter.test_send", "newsletter", n.id, {"delivered": True})
        db.commit()
        return {"delivered": True, "captured": False, "message": "The test email was handed to the mail server."}
    db.add(SandboxEmail(recipient=to, subject=f"[TEST] {subject}", html=html, text=text, newsletter_id=n.id, created_by=user.id))
    audit(db, user, "newsletter.test_send", "newsletter", n.id, {"delivered": False, "captured": True})
    db.commit()
    return {"delivered": False, "captured": True,
            "message": "No mail provider is connected, so nothing was delivered. The test email was kept in the test mailbox."}


@router.get("/newsletter-studio/test-mailbox")
def test_mailbox(newsletter_id: str | None = None, user: User = Depends(VIEW), db: Session = Depends(get_db)):
    stmt = select(SandboxEmail).order_by(SandboxEmail.created_at.desc()).limit(30)
    if newsletter_id:
        stmt = stmt.where(SandboxEmail.newsletter_id == newsletter_id)
    return {"items": [{"id": e.id, "recipient": e.recipient, "subject": e.subject, "html": e.html, "text": e.text, "created_at": e.created_at.isoformat()} for e in db.scalars(stmt)]}


@router.get("/newsletters/{newsletter_id}/audience")
def audience_count(newsletter_id: str, _: User = Depends(VIEW), db: Session = Depends(get_db)):
    n = get_or_404(db, Newsletter, newsletter_id)
    eligible, excluded = outbound.audience(db, "email", n.audience_filter or {})
    return {"eligible": len(eligible), "excluded": dict(excluded),
            "note": "Only people with an email address who agreed to receive email, and not on the suppression list."}


@router.get("/newsletters/{newsletter_id}/report")
def report(newsletter_id: str, _: User = Depends(VIEW), db: Session = Depends(get_db)):
    """Delivery results counted from the send records. Opens and clicks are not tracked and are not shown as zero."""
    n = get_or_404(db, Newsletter, newsletter_id)
    rows = db.execute(select(Delivery.status, Delivery.error, func.count()).where(Delivery.kind == "newsletter", Delivery.target_id == n.id)
                      .group_by(Delivery.status, Delivery.error)).all()
    by_status: dict[str, int] = {}
    reasons: dict[str, int] = {}
    for status, error, c in rows:
        by_status[status] = by_status.get(status, 0) + c
        if error and status in ("skipped", "failed"):
            reasons[error] = reasons.get(error, 0) + c
    total = sum(by_status.values())
    unsub = db.scalar(select(func.count()).select_from(EmailSuppression).where(EmailSuppression.reason == "unsubscribed",
                      EmailSuppression.created_at >= (n.sent_at or n.created_at))) or 0
    simulated = by_status.get("simulated", 0)
    return {"status": n.status, "total": total, "by_status": by_status, "skipped_reasons": reasons,
            "delivered_for_real": by_status.get("sent", 0), "simulated": simulated,
            "rates": {"failed": round(by_status.get("failed", 0) / total, 4) if total else None, "skipped": round(by_status.get("skipped", 0) / total, 4) if total else None},
            "unsubscribed_since_send": unsub if n.sent_at else None,
            "tracking": {"opens": None, "clicks": None, "note": "Open and click tracking is switched off. Reading and clicking are not recorded, so no figure is shown."},
            "note": "Simulated sends were not delivered to anyone." if simulated else ""}


# ----------------------------------------------------------------------- suppression list
@router.get("/email-suppressions")
def suppressions(q: str | None = Query(None, max_length=100), reason: Literal["unsubscribed", "bounced", "complaint", "manual"] | None = None,
                 page: Page = Depends(), _: User = Depends(VIEW), db: Session = Depends(get_db)):
    stmt = select(EmailSuppression)
    if q:
        stmt = stmt.where(func.lower(EmailSuppression.email).like(f"%{q.lower()}%"))
    if reason:
        stmt = stmt.where(EmailSuppression.reason == reason)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(EmailSuppression.created_at.desc()).limit(page.limit).offset(page.offset)).all()
    counts = dict(db.execute(select(EmailSuppression.reason, func.count()).group_by(EmailSuppression.reason)).all())
    return {"total": total, "counts": counts, "items": [{"id": s.id, "email": s.email, "reason": s.reason, "source": s.source, "created_at": s.created_at.isoformat()} for s in rows]}


class SuppressIn(BaseModel):
    email: str = Field(max_length=200)
    note: str = Field(default="", max_length=120)


@router.post("/email-suppressions", status_code=201)
def add_suppression(body: SuppressIn, user: User = Depends(EDIT), db: Session = Depends(get_db)):
    row = suppress(db, body.email, "manual", body.note or "added by staff", user.id)
    if row is None:
        raise HTTPException(422, "Enter an email address")
    db.flush()
    audit(db, user, "email.suppress", "email_suppression", row.id)
    db.commit()
    return {"id": row.id, "email": row.email, "reason": row.reason}


class UnsuppressIn(BaseModel):
    why: str = Field(min_length=5, max_length=300)


@router.post("/email-suppressions/{suppression_id}/remove")
def remove_suppression(suppression_id: str, body: UnsuppressIn, user: User = Depends(EDIT), db: Session = Depends(get_db)):
    """Taking someone off the list is only for a mistake. A person who unsubscribed or whose address bounced cannot be put back this way."""
    row = get_or_404(db, EmailSuppression, suppression_id)
    if row.reason != "manual":
        raise HTTPException(409, "Only addresses that staff added can be removed. People who unsubscribed or whose address bounced must ask to be added again themselves.")
    audit(db, user, "email.unsuppress", "email_suppression", row.id, {"why": body.why})
    db.delete(row)
    db.commit()
    return {"ok": True}


_PERSONAL_WORDS = __import__('re').compile(r"[\w.+-]+@[\w-]+\.[\w.]+|\+?\d[\d\s().-]{7,}\d")


class AIDraftIn(BaseModel):
    description: str = Field(min_length=1, max_length=1500)
    language: Literal["en", "fr"] = "en"
    design: dict = Field(default_factory=dict)  # the colours chosen in the studio, so the writing and the pictures match them
    pictures: Literal["stock", "ai", "samples", "none"] = "stock"


def _palette_words(design: dict) -> str:
    names = {"brand": "main colour", "accent": "soft colour", "background": "page colour"}
    got = [f"{names[k]} {v}" for k, v in (design or {}).items() if k in names and isinstance(v, str) and studio.HEX.match(v)]
    return ", ".join(got) or "the hospital's blue and white"


def _resolve_pictures(blocks: list[dict], mode: str, topic: str = "") -> tuple[list[dict], list[str]]:
    from app.services import newsletter_images as pics
    out, credits = [], []
    for b in blocks:
        if b["type"] != "image":
            out.append(b)
            continue
        if mode == "none":
            continue
        got = pics.choose(b.get("query", ""), b.get("alt", ""), mode, 0, topic)
        out.append({"type": "image", "url": got["url"], "alt": got["alt"] or "A picture for this newsletter", "link": "", "source": got["source"]})
        if got["credit"]:
            credits.append(got["credit"])
    return out, credits


@router.get("/newsletter-studio/picture-sources")
def picture_sources(_: User = Depends(VIEW)):
    """Which kinds of pictures the AI can use here, so the screen only offers what works."""
    from app.services import newsletter_images as pics
    return pics.sources()


@router.post("/newsletter-studio/ai-draft")
def ai_draft(body: AIDraftIn, user: User = Depends(EDIT), db: Session = Depends(get_db)):
    """A first draft from a description. Only the description (and the colours) leave this server, never patient data. Nothing is saved or sent: staff review and edit it in the studio."""
    problem = studio.ai_check_description(body.description)
    if problem:
        raise HTTPException(422, problem)
    provider = ai_tasks.provider_for(db, "newsletter", allow_external=True)
    if not provider.rows or provider.kind == "mock":
        raise HTTPException(409, "No AI provider is chosen for newsletters. Add one under AI Providers and pick it for Newsletter drafts under AI tasks.")
    from app.services import newsletter_images as pics
    available = pics.sources()
    mode = body.pictures if body.pictures in ("none", "samples") or available.get(body.pictures) else "samples"
    wording = {"none": "no image blocks.", "samples": "image blocks for the hero and one more picture; they are filled with built-in drawings.",
               "stock": "image blocks with a photo-library query for the hero and one or two other sections.", "ai": "image blocks; each query is one full sentence describing the picture to create, with the objects and colours the description asks for."}[mode]
    hospital = get_settings().hospital_name
    system = studio.AI_SYSTEM.format(hospital=hospital, language="French" if body.language == "fr" else "English", pictures=wording, palette=_palette_words(body.design))
    ask = [ChatMessage(role="user", content=body.description.strip())]
    try:
        result = provider.chat(system, ask, max_tokens=6000)  # room for a reasoning model to think and still finish the design
        try:
            draft = studio.ai_parse(result.text)
        except ValueError:  # one more try, with a firmer reminder
            result = provider.chat(system, [*ask, ChatMessage(role="assistant", content=(result.text or "")[:1500]),
                                            ChatMessage(role="user", content="That was not the JSON object. Reply again with ONLY the JSON object described, starting with { and ending with }.")], max_tokens=6000)
            draft = studio.ai_parse(result.text)
    except ProviderError as exc:
        raise HTTPException(502, f"The AI provider did not answer: {exc}") from exc
    except ValueError as exc:
        raise HTTPException(502, str(exc)) from exc
    if not studio.asks_for_colours(body.description):
        draft.pop("design", None)  # the colours picked in the studio stay unless the description asks for others
    # an image model gets the whole description, so no detail is lost; a photo library only searches a few words
    topic = body.description.strip() if mode == "ai" else " ".join(body.description.split()[:8])
    draft["blocks"], credits = _resolve_pictures(draft["blocks"], mode, topic)
    site = get_settings().hospital_website
    for b in draft["blocks"]:
        if b["type"] == "button" and not b.get("url") and studio.safe_url(site):
            b["url"] = site  # a visible starting point; staff replace it with the exact page
    audit(db, user, "newsletter.ai_draft", "newsletter", "", {"provider": result.provider, "model": result.model, "characters": len(body.description), "pictures": mode})
    db.commit()
    return {**draft, "provider": result.provider, "model": result.model, "external": not ai_tasks.is_local(provider.used), "pictures": mode, "credits": credits}


class PictureIn(BaseModel):
    query: str = Field(min_length=2, max_length=200)
    mode: Literal["stock", "ai", "samples"] = "stock"
    variant: int = Field(default=0, ge=0, le=50)


@router.post("/newsletter-studio/find-picture")
def find_picture(body: PictureIn, user: User = Depends(EDIT), db: Session = Depends(get_db)):
    """Another picture for one image block. Only the few words typed here go to the photo or image service."""
    from app.services import newsletter_images as pics
    if _PERSONAL_WORDS.search(body.query):
        raise HTTPException(422, "Describe the picture in plain words, without phone numbers or email addresses")
    available = pics.sources()
    mode = body.mode if available.get(body.mode) else "samples"
    got = pics.choose(body.query, "", mode, body.variant)
    audit(db, user, "newsletter.find_picture", "newsletter_image", "", {"source": got["source"]})
    db.commit()
    return {"url": got["url"], "source": got["source"], "credit": got["credit"], "alt": got["alt"]}


# ---- pictures ----
public_router = APIRouter()


@router.post("/newsletter-studio/images", status_code=201)
async def upload_image(file: UploadFile = File(...), user: User = Depends(EDIT), db: Session = Depends(get_db)):
    """A picture for a newsletter. It is shrunk and re-saved as a plain JPEG, then served from a random public address (email programs need one)."""
    from app.services import newsletter_images as pictures
    data = await file.read(pictures.MAX_UPLOAD + 1)
    try:
        name = pictures.save_upload(data)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    audit(db, user, "newsletter.image.upload", "newsletter_image", name, {})
    db.commit()
    return {"url": pictures.base_url() + name}


@router.get("/newsletter-studio/samples")
def sample_pictures(_: User = Depends(VIEW)):
    from app.services import newsletter_images as pictures
    return {"items": [{"key": k, "alt": v[0], "url": f"{pictures.base_url()}sample-{k}.jpg"} for k, v in pictures.SAMPLES.items()]}


@public_router.get("/public/newsletter-images/{name}")
def public_image(name: str):
    """Served to email programs without a login. Only pictures made by this application, by random name; nothing else can be asked for."""
    from fastapi.responses import FileResponse
    from app.services import newsletter_images as pictures
    path = pictures.file_for(name)
    if path is None:
        raise HTTPException(404, "Not found")
    return FileResponse(path, media_type="image/jpeg", headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "public, max-age=86400"})
