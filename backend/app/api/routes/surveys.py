"""Patient surveys with the hospital's own questions.

Staff write the questions and publish a link. The link is sent through the usual approved channels (a campaign, a newsletter or a WhatsApp
broadcast), so consent, approval and "simulated" labelling all still apply. Patients answer on a public page without signing in.
Answers are anonymous: no name, number or address is stored with them.
"""
from __future__ import annotations

import secrets
from html import escape
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_or_404, require
from app.core.automation import SlidingWindowLimiter
from app.core.config import get_settings
from app.db.models import Survey, SurveyAnswer, SurveyQuestion, SurveySubmission, User
from app.db.session import get_db
from app.services.common import audit

router = APIRouter(tags=["surveys"])
public_router = APIRouter()
_limiter = SlidingWindowLimiter(8, 600)  # submissions per address per 10 minutes
MAX_QUESTIONS = 20


class QuestionIn(BaseModel):
    kind: Literal["rating", "yesno", "choice", "text"]
    text: str = Field(min_length=3, max_length=300)
    text_fr: str = Field(default="", max_length=300)
    options: list[dict] = Field(default_factory=list, max_length=10)
    required: bool = False

    @model_validator(mode="after")
    def _check(self):
        if self.kind == "choice":
            clean = []
            for o in self.options:
                en = str(o.get("en", "")).strip()[:120]
                if en:
                    clean.append({"en": en, "fr": str(o.get("fr", "")).strip()[:120]})
            if len(clean) < 2:
                raise ValueError("A multiple-choice question needs at least two answers")
            self.options = clean
        else:
            self.options = []
        return self


class SurveyIn(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    title_fr: str = Field(default="", max_length=200)
    intro: str = Field(default="", max_length=2000)
    intro_fr: str = Field(default="", max_length=2000)
    thanks: str = Field(default="", max_length=1000)
    thanks_fr: str = Field(default="", max_length=1000)
    questions: list[QuestionIn] = Field(min_length=1, max_length=MAX_QUESTIONS)


def link(s: Survey) -> str:
    return f"{get_settings().public_base_url.rstrip('/')}/api/v1/public/survey/{s.slug}"


def qs_of(db: Session, survey_id: str) -> list[SurveyQuestion]:
    return list(db.scalars(select(SurveyQuestion).where(SurveyQuestion.survey_id == survey_id).order_by(SurveyQuestion.position)))


def out(db: Session, s: Survey, detail: bool = False) -> dict:
    n = db.scalar(select(func.count()).select_from(SurveySubmission).where(SurveySubmission.survey_id == s.id)) or 0
    d = {"id": s.id, "title": s.title, "status": s.status, "responses": n, "link": link(s), "created_at": s.created_at.isoformat()}
    if detail:
        d |= {"title_fr": s.title_fr, "intro": s.intro, "intro_fr": s.intro_fr, "thanks": s.thanks, "thanks_fr": s.thanks_fr,
              "questions": [{"id": q.id, "kind": q.kind, "text": q.text, "text_fr": q.text_fr, "options": q.options, "required": q.required} for q in qs_of(db, s.id)]}
    return d


@router.get("/surveys")
def list_surveys(_: User = Depends(require("campaigns.view", "campaigns.manage", "settings.manage")), db: Session = Depends(get_db)):
    return {"items": [out(db, s) for s in db.scalars(select(Survey).order_by(Survey.created_at.desc()))]}


@router.get("/surveys/{survey_id}")
def get_survey(survey_id: str, _: User = Depends(require("campaigns.view", "campaigns.manage", "settings.manage")), db: Session = Depends(get_db)):
    return out(db, get_or_404(db, Survey, survey_id), True)


def _write(db: Session, s: Survey, body: SurveyIn) -> None:
    for f in ("title", "title_fr", "intro", "intro_fr", "thanks", "thanks_fr"):
        setattr(s, f, getattr(body, f).strip())
    for i, q in enumerate(body.questions):
        db.add(SurveyQuestion(survey_id=s.id, position=i, kind=q.kind, text=q.text.strip(), text_fr=q.text_fr.strip(), options=q.options, required=q.required))


@router.post("/surveys", status_code=201)
def create_survey(body: SurveyIn, user: User = Depends(require("campaigns.manage", "settings.manage")), db: Session = Depends(get_db)):
    s = Survey(slug=secrets.token_urlsafe(12), title="", created_by=user.id)
    db.add(s)
    db.flush()
    _write(db, s, body)
    audit(db, user, "survey.create", "survey", s.id, {"questions": len(body.questions)})
    db.commit()
    return out(db, s, True)


@router.put("/surveys/{survey_id}")
def update_survey(survey_id: str, body: SurveyIn, user: User = Depends(require("campaigns.manage", "settings.manage")), db: Session = Depends(get_db)):
    """Questions can be changed only before the first answer, so that the answers always match the questions asked."""
    s = get_or_404(db, Survey, survey_id)
    if db.scalar(select(func.count()).select_from(SurveySubmission).where(SurveySubmission.survey_id == s.id)):
        raise HTTPException(409, "This survey already has answers. Close it and make a new one")
    for q in qs_of(db, s.id):
        db.delete(q)
    db.flush()
    _write(db, s, body)
    audit(db, user, "survey.update", "survey", s.id, {"questions": len(body.questions)})
    db.commit()
    return out(db, s, True)


class StatusIn(BaseModel):
    status: Literal["open", "closed"]


@router.post("/surveys/{survey_id}/status")
def set_status(survey_id: str, body: StatusIn, user: User = Depends(require("campaigns.manage", "settings.manage")), db: Session = Depends(get_db)):
    s = get_or_404(db, Survey, survey_id)
    s.status = body.status
    audit(db, user, "survey.status", "survey", s.id, {"status": body.status})
    db.commit()
    return out(db, s)


@router.delete("/surveys/{survey_id}")
def delete_survey(survey_id: str, user: User = Depends(require("campaigns.manage", "settings.manage")), db: Session = Depends(get_db)):
    s = get_or_404(db, Survey, survey_id)
    if s.status == "open" or db.scalar(select(func.count()).select_from(SurveySubmission).where(SurveySubmission.survey_id == s.id)):
        raise HTTPException(409, "Only a survey with no answers that is not open can be deleted. Close it instead")
    for q in qs_of(db, s.id):
        db.delete(q)
    db.delete(s)
    audit(db, user, "survey.delete", "survey", survey_id, {})
    db.commit()
    return {"ok": True}


@router.get("/surveys/{survey_id}/results")
def results(survey_id: str, _: User = Depends(require("campaigns.view", "campaigns.manage", "settings.manage")), db: Session = Depends(get_db)):
    s = get_or_404(db, Survey, survey_id)
    total = db.scalar(select(func.count()).select_from(SurveySubmission).where(SurveySubmission.survey_id == s.id)) or 0
    items = []
    for q in qs_of(db, s.id):
        rows = db.scalars(select(SurveyAnswer).where(SurveyAnswer.question_id == q.id)).all()
        item = {"id": q.id, "kind": q.kind, "text": q.text, "answered": len(rows)}
        nums = [r.number for r in rows if r.number is not None]
        if q.kind == "rating":
            item |= {"average": round(sum(nums) / len(nums), 2) if nums else None, "counts": {k: nums.count(k) for k in range(1, 6)}}
        elif q.kind == "yesno":
            item |= {"yes": nums.count(1), "no": nums.count(0)}
        elif q.kind == "choice":
            item |= {"options": [{"label": o["en"], "count": nums.count(i)} for i, o in enumerate(q.options)]}
        else:
            item |= {"texts": [r.text for r in rows if r.text][:200]}
        items.append(item)
    return {"title": s.title, "responses": total, "items": items}


# ---- public page ----
def _lang(request: Request, lang: str | None) -> str:
    return "fr" if (lang or request.headers.get("accept-language", "")[:2]) == "fr" else "en"


def _shell(title: str, body: str, lang: str) -> HTMLResponse:
    return HTMLResponse(
        f'<!doctype html><html lang="{lang}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<meta name="referrer" content="no-referrer"><title>{escape(title)}</title>'
        '<style>body{font-family:system-ui,sans-serif;max-width:36rem;margin:1.5rem auto;padding:0 1rem;color:#12202b;line-height:1.5}'
        'fieldset{border:1px solid #cfd8de;border-radius:10px;margin:0 0 14px;padding:12px 14px}legend{font-weight:600;padding:0 6px}'
        'label{display:block;padding:6px 0}textarea{width:100%;min-height:80px;font:inherit;padding:8px;border:1px solid #9aa9b3;border-radius:8px}'
        'button{font:inherit;font-weight:600;background:#0b6b87;color:#fff;border:0;border-radius:10px;padding:12px 22px;min-height:44px;cursor:pointer}'
        '.r{display:flex;gap:8px}.r label{flex:1;border:1px solid #9aa9b3;border-radius:8px;text-align:center;padding:10px 0}.err{color:#b00020}'
        f'</style><body><h1 style="font-size:1.4rem">{escape(title)}</h1>{body}</body></html>', headers={"Cache-Control": "no-store"})


@public_router.get("/public/survey/{slug}", response_class=HTMLResponse)
def survey_page(slug: str, request: Request, lang: str | None = None, db: Session = Depends(get_db)):
    fr = _lang(request, lang) == "fr"
    s = db.scalar(select(Survey).where(Survey.slug == slug))
    if s is None or s.status != "open":
        return _shell("MICEI", f"<p>{'Ce questionnaire est fermé ou n’existe pas.' if fr else 'This survey is closed or does not exist.'}</p>", "fr" if fr else "en")
    title = (s.title_fr if fr else "") or s.title
    parts = [f"<p>{escape((s.intro_fr if fr else '') or s.intro)}</p>", f'<form id="f" data-slug="{escape(slug)}">']
    for q in qs_of(db, s.id):
        text = escape((q.text_fr if fr else "") or q.text) + (" *" if q.required else "")
        name = f"q_{q.id}"
        req = " required" if q.required else ""
        if q.kind == "rating":
            inner = '<div class="r">' + "".join(f'<label><input type="radio" name="{name}" value="{k}"{req} style="display:none">{k}</label>' for k in range(1, 6)) + "</div>"
        elif q.kind == "yesno":
            inner = "".join(f'<label><input type="radio" name="{name}" value="{v}"{req}> {escape(t)}</label>' for v, t in ((1, "Oui" if fr else "Yes"), (0, "Non" if fr else "No")))
        elif q.kind == "choice":
            inner = "".join(f'<label><input type="radio" name="{name}" value="{i}"{req}> {escape((o["fr"] if fr else "") or o["en"])}</label>' for i, o in enumerate(q.options))
        else:
            inner = f'<textarea name="{name}" maxlength="1000"{req}></textarea>'
        parts.append(f"<fieldset><legend>{text}</legend>{inner}</fieldset>")
    parts.append(f'<p class="small">{"Vos réponses sont anonymes." if fr else "Your answers are anonymous."}</p><button>{"Envoyer" if fr else "Send"}</button><p id="m" role="status"></p></form>')
    parts.append("""<script>
document.querySelectorAll('.r label').forEach(l=>l.addEventListener('click',()=>{document.querySelectorAll('.r label').forEach(x=>{if(x.parentNode===l.parentNode)x.style.background=''});l.style.background='#d6eef5'}));
document.getElementById('f').addEventListener('submit',async e=>{e.preventDefault();const f=e.target,a={};
for(const el of f.querySelectorAll('[name^=q_]')){const k=el.name.slice(2);if(el.type==='radio'){if(el.checked)a[k]=el.value}else if(el.value.trim())a[k]=el.value.trim()}
const r=await fetch('/api/v1/public/survey/'+f.dataset.slug,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({answers:a,language:document.documentElement.lang})});
const j=await r.json().catch(()=>({}));if(r.ok){const t=document.createElement('p');t.style.fontSize='1.2rem';t.textContent=j.message;document.body.replaceChildren(t)}else{const m=document.getElementById('m');m.className='err';m.textContent=j.detail||'Error'}});
</script>""")
    return _shell(title, "".join(parts), "fr" if fr else "en")


class SubmitIn(BaseModel):
    answers: dict[str, str] = Field(default_factory=dict, max_length=MAX_QUESTIONS)
    language: Literal["en", "fr"] = "en"


@public_router.post("/public/survey/{slug}")
def submit(slug: str, body: SubmitIn, request: Request, db: Session = Depends(get_db)):
    s = db.scalar(select(Survey).where(Survey.slug == slug))
    if s is None or s.status != "open":
        raise HTTPException(404, "This survey is closed or does not exist")
    if not _limiter.allow(client_ip(request)):
        raise HTTPException(429, "Too many answers from this address. Please try again later")
    fr = body.language == "fr"
    rows = []
    for q in qs_of(db, s.id):
        raw = (body.answers.get(q.id) or "").strip()
        if not raw:
            if q.required:
                raise HTTPException(422, "Merci de répondre à toutes les questions marquées *" if fr else "Please answer every question marked *")
            continue
        if q.kind == "text":
            rows.append(SurveyAnswer(question_id=q.id, text=raw[:1000]))
            continue
        try:
            n = int(raw)
        except ValueError:
            raise HTTPException(422, "Invalid answer") from None
        if (q.kind == "rating" and not 1 <= n <= 5) or (q.kind == "yesno" and n not in (0, 1)) or (q.kind == "choice" and not 0 <= n < len(q.options)):
            raise HTTPException(422, "Invalid answer")
        rows.append(SurveyAnswer(question_id=q.id, number=n))
    if not rows:
        raise HTTPException(422, "Aucune réponse" if fr else "No answers given")
    sub = SurveySubmission(survey_id=s.id, language=body.language)
    db.add(sub)
    db.flush()
    for r in rows:
        r.submission_id = sub.id
        db.add(r)
    db.commit()
    return {"message": ((s.thanks_fr if fr else "") or s.thanks) or ("Merci pour vos réponses." if fr else "Thank you for your answers.")}
