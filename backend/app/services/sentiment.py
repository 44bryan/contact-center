"""Sentiment signals from what patients wrote. A signal in the wording, never a diagnosis of how a person feels or of their health.

The analyser is replaceable: fixed bilingual rules work with nothing connected; a model can be chosen for the "sentiment" AI task. Voice notes use the
same code once a transcript exists. Text sent to a model is redacted and only goes to a provider the hospital has authorised for this task.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import guardrails
from app.ai.providers import ChatMessage, ProviderError
from app.db.models import Conversation, Message, SentimentResult, Ticket
from app.services.common import get_setting

LABELS = ("positive", "negative", "neutral", "mixed", "uncertain")
RULES_ID = "rules-bilingual-v1"
MIN_WORDS = 3

NEG = {  # cue -> weight
    "en": {"angry": 2, "terrible": 2, "awful": 2, "unacceptable": 2, "disappointed": 1.5, "disappointing": 1.5, "complaint": 2, "complain": 2, "waiting": 0.5, "waited": 1, "rude": 2,
           "worst": 2, "never": 0.5, "unhappy": 1.5, "frustrated": 1.5, "frustrating": 1.5, "refund": 1, "wrong": 1, "mistake": 1, "late": 1, "ignored": 2, "cancelled": 0.5, "again": 0.3, "problem": 1, "bad": 1.5, "slow": 1, "still no": 1.5, "mess": 1.5, "overcharged": 2, "horrible": 2, "disorganised": 1.5, "disorganized": 1.5, "confusing": 1.2, "poor": 1.5, "nobody": 1, "no one": 1, "disrespect": 2, "lack of respect": 2, "never coming back": 2, "never got": 1.5, "unhelpful": 1.5, "disgusting": 2},
    "fr": {"colère": 2, "fâché": 2, "furieux": 2, "terrible": 2, "inacceptable": 2, "déçu": 1.5, "décevant": 1.5, "plainte": 2, "réclamation": 2, "attendu": 1, "attente": 0.5, "impoli": 2,
           "pire": 2, "mécontent": 1.5, "énervé": 1.5, "remboursement": 1, "erreur": 1, "retard": 1, "ignoré": 2, "problème": 1, "mauvais": 1.5, "lent": 1, "toujours pas": 1.5, "honte": 2, "scandaleux": 2, "désordre": 1.5, "surfactur": 2, "horrible": 2, "désorganisé": 1.5, "confus": 1.2, "médiocre": 1.5, "personne": 1, "manque de respect": 2, "ne reviendrai pas": 2, "peu serviable": 1.5, "décu": 1.5, "colere": 2, "decu": 1.5, "mecontent": 1.5},
}
POS = {
    "en": {"thank": 0.6, "thanks": 0.6, "kindly": 0.3, "great": 1.5, "excellent": 2, "perfect": 2, "helpful": 1.5, "happy": 1.5, "grateful": 2, "appreciate": 1.5, "wonderful": 2, "good": 1, "pleased": 1.5, "kind": 1.5, "satisfied": 1.5, "resolved": 1, "loved": 2, "love": 1.5, "friendly": 1.5, "efficient": 1.5, "clean": 1, "organised": 1, "organized": 1, "smooth": 1.5, "smoothly": 1.5, "quick": 1, "caring": 1.5, "well looked after": 1.5, "nothing to complain": 1},
    "fr": {"merci": 0.6, "super": 1.5, "excellent": 2, "parfait": 2, "utile": 1.5, "content": 1.5, "reconnaissant": 2, "apprécie": 1.5, "formidable": 2, "bien": 1, "satisfait": 1.5, "gentil": 1.5, "résolu": 1, "aimable": 1.5, "propre": 1, "organisé": 1, "rapide": 1, "efficace": 1.5, "aimé": 2, "formidables": 2, "bonnes": 1, "bons soins": 1.5, "reconnaissant": 2, "rien à redire": 2, "aucun problème": 1.5, "pris en charge": 1.5},
}
NEGATORS = {"not", "no", "never", "n't", "pas", "jamais", "aucun", "ne"}
COMPLAINT = re.compile(r"\b(complain\w*|complaint|unacceptable|plainte|réclamation|inacceptable|scandaleux|honte|refund|remboursement|rude|impoli)\b", re.I)
TOPICS = {"waiting": r"\b(wait\w*|attent\w+|attendu|late|retard|slow|lent|queue|file d.attente)\b", "billing": r"\b(bill\w*|invoice|price|cost|paiement|facture|prix|coût|refund|remboursement)\b",
          "staff_attitude": r"\b(rude|impoli|attitude|ignored|ignoré|behaviou?r|comportement)\b", "appointment": r"\b(appointment|rendez-vous|rdv|booking|cancel\w*|annul\w+)\b",
          "results": r"\b(results?|résultats?|report|rapport)\b", "optical_order": r"\b(glasses|lenses|frame|lunettes|verres|monture|order|commande)\b", "complaint": COMPLAINT.pattern}


@dataclass
class Signal:
    label: str
    confidence: float
    intensity: float
    topics: list[str] = field(default_factory=list)
    model_id: str = RULES_ID


def _words(text: str) -> list[str]:
    return re.findall(r"[\w'’-]+", (text or "").lower())


def _score(toks: list[str]) -> tuple[float, float]:
    """Weights of negative and positive wording. Both languages are always checked, so a mixed English and French message works.
    A cue just after a negator ("not happy", "pas content") counts half, for the other side."""
    neg = {**NEG["en"], **NEG["fr"]}
    pos = {**POS["en"], **POS["fr"]}
    n = p = 0.0
    low = " ".join(toks)
    for cue, w in neg.items():
        if " " in cue and cue in low:
            n += w
    for cue, w in pos.items():
        if " " in cue and cue in low:
            p += w
    for i, tok in enumerate(toks):
        flipped = any(t in NEGATORS or t.endswith("n't") or t.endswith("n’t") for t in toks[max(0, i - 2):i])
        for table, side in ((neg, "n"), (pos, "p")):
            hit = next((w for cue, w in table.items() if " " not in cue and (tok == cue or (len(cue) >= 6 and tok.startswith(cue)))), None)
            if hit is None:
                continue
            if flipped:
                if side == "n":
                    p += hit * 0.5
                else:
                    n += hit * 0.5
            elif side == "n":
                n += hit
            else:
                p += hit
    return n, p


def analyse_rules(text: str) -> Signal | None:
    """None when there is too little text to say anything."""
    toks = _words(text)
    if len(toks) < MIN_WORDS:
        return None
    neg, pos = _score(toks)
    topics = sorted(t for t, pat in TOPICS.items() if re.search(pat, text or "", re.I))
    total = neg + pos
    if total < 0.7:
        return Signal("neutral" if len(toks) >= 4 else "uncertain", 0.4 if len(toks) >= 4 else 0.25, 0.0, topics)
    share = max(neg, pos) / total
    if min(neg, pos) >= 1.5 and share < 0.75:
        return Signal("mixed", round(min(0.85, 0.45 + total / 12), 2), round(min(1, total / 10), 2), topics)
    label = "negative" if neg > pos else "positive"
    return Signal(label, round(min(0.9, 0.4 + share * 0.3 + min(total, 8) / 20), 2), round(min(1, total / 8), 2), topics)


def analyse_model(db: Session, text: str, state: dict | None = None) -> Signal | None:
    """Ask the provider chosen for the sentiment task. Redacted text only. None if there is no usable model or answer.

    A model is used only when someone has chosen a provider for this task on purpose (the default provider is never borrowed for it).
    `state` is shared across a batch: after the first failure the rest of the batch uses the rules, so a slow or down model cannot hold the page."""
    from app.services import ai_tasks
    if state is not None and not state.get("ok", True):
        return None
    if not ai_tasks.config(db, "sentiment").get("provider_id"):
        return None
    prov = ai_tasks.provider_for(db, "sentiment")
    if prov.kind == "mock" or not prov.cfg["enabled"] or not prov.rows:
        return None
    if not all(ai_tasks.is_local(r) for r in prov.rows) and not (get_setting(db, "ai_limits") or {}).get("external_assist"):
        return None  # patient wording would leave the network without the hospital's authorisation
    system = ('Classify the sentiment of a message a hospital patient wrote. Answer with JSON only: {"label": "positive|negative|neutral|mixed|uncertain", "confidence": 0 to 1, '
              '"topics": []}. Describe the wording only. Never guess health or feelings beyond the words.')
    try:
        out = prov.chat(system, [ChatMessage("user", guardrails.redact(text)[:1500])], temperature=0, max_tokens=80)
        data = json.loads(re.search(r"\{.*\}", out.text, re.S).group(0))
        label = data.get("label")
        if label not in LABELS:
            return None
        return Signal(label, max(0.0, min(0.9, float(data.get("confidence", 0.5)))), 0.0,  # a model's own confidence is never shown as certainty
                       [str(t)[:30] for t in (data.get("topics") or [])][:5], f"{out.provider}:{out.model}")
    except (ProviderError, ValueError, AttributeError, TypeError, KeyError):
        if state is not None:
            state["ok"] = False
        return None


def analyse(db: Session | None, text: str, source: str = "text", state: dict | None = None) -> Signal | None:
    """`source` is "text" or "voice_transcript"; both are treated the same, and the result is tagged so reports can tell them apart."""
    sig = (analyse_model(db, text, state) if db is not None else None) or analyse_rules(text)
    if sig is not None and source != "text":
        sig.topics = sorted({*sig.topics, source})
    return sig


def conversation_signal(db: Session, conv: Conversation, use_model: bool = True, state: dict | None = None) -> Signal | None:
    """One signal for the patient's side of a conversation, from their own words (not from how the conversation ended)."""
    msgs = db.scalars(select(Message).where(Message.conversation_id == conv.id, Message.direction == "in").order_by(Message.created_at)).all()
    texts = [m.body for m in msgs if (m.body or "").strip() and not (m.meta or {}).get("media_only")]
    joined = " . ".join(texts)[-4000:]
    sig = analyse(db if use_model else None, joined, state=state)
    if sig is None:
        return None
    if db.scalar(select(Ticket.id).where(Ticket.conversation_id == conv.id, Ticket.kind == "complaint").limit(1)):
        sig.topics = sorted({*sig.topics, "complaint"})
    return sig


def store(db: Session, conv: Conversation, sig: Signal) -> SentimentResult:
    row = db.scalar(select(SentimentResult).where(SentimentResult.conversation_id == conv.id, SentimentResult.scope == "conversation"))
    if row is None:
        row = SentimentResult(conversation_id=conv.id, scope="conversation", sentiment=sig.label)
        db.add(row)
    elif row.human_correction:
        return row  # a person's review is never overwritten
    row.sentiment, row.confidence, row.intensity, row.topics, row.model_id, row.model_version = sig.label, sig.confidence, sig.intensity, sig.topics, sig.model_id, "1"
    return row
