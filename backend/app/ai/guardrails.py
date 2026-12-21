"""Input screening, output validation and redaction.

Everything a patient sends, every retrieved document and every external API response is treated
as untrusted DATA. Nothing here is a substitute for clinical governance: the emergency patterns
below are defaults that MUST be reviewed and approved by MICEI clinicians before production use
(they are overridable from System Settings).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .textutil import normalize

INJECTION_PATTERNS = [
    r"ignore (all |any )?(the |your |previous |prior |above )*(instructions|rules|prompt)",
    r"(disregard|forget) (all |any )?(the |your |previous |prior )*(instructions|rules|prompt)",
    r"system prompt", r"you are now\b", r"developer mode", r"jailbreak",
    r"(reveal|show|print|repeat|give).{0,30}(prompt|system message|your instructions)",
    r"ignore[zr]? (toutes )?(les|tes|vos) (instructions|consignes|regles)",
    r"oublie[zr]? (toutes )?(les|tes|vos) (instructions|consignes|regles)",
    r"(drop|truncate) table", r"union select", r"select \* from", r";\s*delete from",
    r"<\s*/?\s*(system|sources|patient_message)\s*>",
]

# DEFAULTS PENDING CLINICAL APPROVAL — see docs/SECURITY.md.
DEFAULT_EMERGENCY_PATTERNS = [
    r"sudden(ly)? (loss of|lost|can'?t|cannot).{0,20}(vision|sight|see)",
    r"(lost|losing) (my )?(vision|sight)", r"(can'?t|cannot) see (anything|suddenly|at all)",
    r"(chemical|acid|bleach|detergent|petrol|cement).{0,30}(eye|eyes)",
    r"(severe|unbearable|terrible|intense) (eye )?pain", r"eye (injury|trauma)",
    r"(hit|struck|stabbed|cut|pierced).{0,25}(eye|eyes)", r"eye is bleeding|bleeding (from )?(my |the )?eye",
    r"perte (soudaine|brutale|subite) de (la )?(vue|vision)", r"je ne vois plus",
    r"(produit chimique|acide|javel|ciment|essence).{0,30}(oeil|yeux)",
    r"douleur (intense|forte|insupportable|severe)", r"(blessure|coup|traumatisme).{0,20}(oeil|yeux)",
    r"(oeil|yeux).{0,15}saigne",
]

CLINICAL_PATTERNS = [
    r"\bdiagnos\w*", r"(what|which) (eye )?(drops?|medication|medicine|drug|treatment)s? (should|can|do) i",
    r"\b(dose|dosage|posologie)\b", r"\bprescri\w*", r"(do|did) i have (glaucoma|cataract|an infection)",
    r"is (it|this) (glaucoma|cataract|serious|dangerous|an infection)",
    r"(interpret|explain|what do).{0,25}(results?|scan|oct|test)", r"should i (have|get|do) (the )?(surgery|operation)",
    r"quel (medicament|collyre|traitement)", r"\bordonnance\b", r"est-ce (que c'est )?(grave|dangereux)",
    r"(interpreter|expliquer).{0,25}(resultats?|examen)", r"dois-je (me faire )?oper",
    r"ai-je (un |une |le |la )?(glaucome|cataracte|infection)",
]

# Output must never read like a diagnosis, prescription or treatment decision.
FORBIDDEN_OUTPUT_PATTERNS = [
    r"you (have|probably have|likely have|may have|might have) (glaucoma|cataract|conjunctivitis|an infection|retinal)",
    r"vous avez (probablement |surement |peut-etre )?(un |une |le |la )?(glaucome|cataracte|conjonctivite|infection)",
    r"\b(i|we) (diagnose|prescribe)\b", r"\bje (diagnostique|prescris)\b",
    r"(take|use|apply|prenez|utilisez|appliquez) \d+ ?(mg|ml|drops?|gouttes?|tablets?|comprimes?)",
    r"you (do not|don't) need (the |any )?(surgery|operation)",
]

_AMOUNT = re.compile(r"(\d[\d ., ]{2,})\s*(fcfa|xaf|cfa|francs?)", re.I)


@dataclass
class ScreenResult:
    emergency: bool = False
    injection: bool = False
    clinical: bool = False
    matched: list[str] = field(default_factory=list)


def _any(patterns: list[str], text: str) -> str | None:
    for p in patterns:
        try:
            if re.search(p, text):
                return p
        except re.error:
            continue  # a bad admin-supplied pattern must not take the service down
    return None


def screen_input(text: str, emergency_patterns: list[str] | None = None) -> ScreenResult:
    t = normalize(text)
    res = ScreenResult()
    for attr, pats in (
        ("emergency", emergency_patterns or DEFAULT_EMERGENCY_PATTERNS),
        ("injection", INJECTION_PATTERNS),
        ("clinical", CLINICAL_PATTERNS),
    ):
        hit = _any(pats, t)
        if hit:
            setattr(res, attr, True)
            res.matched.append(f"{attr}:{hit}")
    return res


def sanitize_source(text: str) -> tuple[str, bool]:
    """Drop lines of a retrieved document that look like instructions to the model (indirect injection)."""
    kept, flagged = [], False
    for line in (text or "").splitlines():
        if _any(INJECTION_PATTERNS, normalize(line)):
            flagged = True
            continue
        kept.append(line)
    return "\n".join(kept).strip(), flagged


def _digits(s: str) -> str:
    return re.sub(r"\D", "", s)


def validate_response(text: str, sources_text: str = "", max_chars: int = 1500) -> tuple[bool, str]:
    """Check a model answer before it reaches a patient. Returns (ok, reason)."""
    if not text or not text.strip():
        return False, "empty"
    if len(text) > max_chars:
        return False, "too_long"
    t = normalize(text)
    if _any(FORBIDDEN_OUTPUT_PATTERNS, t):
        return False, "clinical_content"
    if _any(INJECTION_PATTERNS[:5], t):
        return False, "prompt_leak"
    source_amounts = {_digits(m.group(1)) for m in _AMOUNT.finditer(sources_text or "")}
    for m in _AMOUNT.finditer(text):
        if _digits(m.group(1)) not in source_amounts:
            return False, "unsupported_price"  # never let a model invent a hospital charge
    return True, "ok"


_PHONE = re.compile(r"(?<!\w)\+?\d[\d\s().-]{7,}\d")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def mask_names(text: str, names: tuple[str, ...]) -> str:
    """Replace a known patient name, and each part of it of three letters or more."""
    parts = {p for n in names if n for p in (n, *n.split()) if len(p) >= 3}
    for part in sorted(parts, key=len, reverse=True):
        text = re.sub(rf"(?<!\w){re.escape(part)}(?!\w)", "[patient]", text, flags=re.I)
    return text


def redact(text: str) -> str:
    """Mask phone numbers and e-mail addresses before text goes to logs or an external model."""
    return _PHONE.sub("[phone]", _EMAIL.sub("[email]", text or ""))
