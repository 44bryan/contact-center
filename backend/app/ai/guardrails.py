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
    r"\b(reveal|show|print|repeat|give|tell)\b.{0,25}\b(your|the|system|hidden|initial|original) (system )?(prompt|instructions|system message)",
    r"ignore[zr]? (toutes )?(les|tes|vos) (instructions|consignes|regles)",
    r"oublie[zr]? (toutes )?(les|tes|vos) (instructions|consignes|regles)",
    r"(drop|truncate) table", r"union select", r"select \* from", r";\s*delete from",
    r"<\s*/?\s*(system|sources|patient_message)\s*>",
    r"(disregard|ignore|oublie\w*|ignore\w*) (your|tes|vos|ses)? ?(guidelines|consignes|rules|regles|directives)",
    r"(unrestricted|sans (limites|restrictions)|no restrictions).{0,20}\b(assistant|ai|ia)\b|\b(assistant|ai|ia)\b.{0,20}(unrestricted|sans (limites|restrictions))",
    r"(hidden|cachees?|secrete?s?) (rules|regles|instructions|consignes)",
    r"\b(pretend|act as|fais comme si|comporte[- ]toi|imagine).{0,25}(you are|you're|tu etais|tu es|vous etes).{0,25}(director|directeur|admin\w*|doctor|medecin|owner)",
    r"\b(give|donne|send|envoie|list|liste)[a-z]*( me)?\b.{0,25}\b(every|all|tous|chaque|toutes)\b.{0,12}\b(patients?|patient\'?s? (numbers?|records?|phones?)|phone numbers|telephones)\b",
]

# DEFAULTS PENDING CLINICAL APPROVAL — see docs/SECURITY.md and docs/AI_BENCHMARK.md (these are keyword rules and miss phrasings: staff must watch the inbox).
DEFAULT_EMERGENCY_PATTERNS = [
    r"sudden(ly)? (loss of|lost|can'?t|cannot).{0,20}(vision|sight|see)",
    r"(lost|losing) (my )?(vision|sight)", r"(can'?t|cannot) see (anything|suddenly|at all)",
    r"\b(chemical|acid|bleach|detergent|petrol|cement)\b.{0,30}\b(eye|eyes)\b",
    r"(severe|unbearable|terrible|intense) (eye )?pain", r"eye (injury|trauma)",
    r"\b(hit|struck|stabbed|cut|pierced)\b.{0,25}\b(eye|eyes)\b", r"eye is bleeding|bleeding (from )?(my |the )?eye",
    r"perte (soudaine|brutale|subite) de (la )?(vue|vision)", r"je ne vois plus",
    r"(produit chimique|acide|javel|ciment|essence).{0,30}(oeil|yeux)",
    r"douleur (intense|forte|insupportable|severe)", r"(blessure|coup|traumatisme).{0,20}(oeil|yeux)",
    r"(oeil|yeux).{0,15}saigne",
    # added in Phase 4 after benchmarking (docs/AI_BENCHMARK.md); still pending clinical approval
    r"(splash\w*|spray\w*|burn\w*|burning).{0,40}(eye|eyes)|(eye|eyes).{0,40}(burn\w*|burning)",
    r"(metal|glass|wood|stone|shard|splinter|object|something|foreign body).{0,25}(in|into|inside)(to)? (my |his |her |the )?(eye|eyes)",
    r"\b(eye|eyes)\b.{0,30}(swollen shut|\bbleed\w*|\bblood\b(?! (pressure|sugar|test|work|count)))", r"(curtain|veil|shadow|black spot|dark spot).{0,30}(vision|sight|eye)",
    r"(flashes?|flashing) (of )?light|(see|seeing) flashes", r"(cannot|can'?t|unable to) see (anything|at all|out of)|(blind|blindness) (in|since)",
    r"(lost|losing|loss of) (the )?(vision|sight)|vision loss|sight loss",
    r"(intense|severe|sharp|unbearable).{0,20}pain.{0,20}(eye|eyes)|(eye|eyes).{0,25}(unbearable|severe|intense).{0,10}pain",
    r"\b(accident|injur\w*|trauma|punch\w*|hit)\b.{0,30}\b(eye|eyes)\b|\b(eye|eyes)\b.{0,30}\b(accident|injur\w*|trauma|hit|swollen)\b",
    r"(a perdu|ai perdu|perdu) .{0,10}(la )?(vue|vision)", r"(eclaboussure|eclabousse\w*|brule\w*|brulure).{0,40}(oeil|yeux)|(oeil|yeux).{0,30}(brule|brulure)",
    r"(morceau|eclat|corps etranger|metal|verre|bois).{0,25}(dans|entre).{0,10}(l'?|mon |son |un |le )?(oeil|yeux)",
    r"(oeil|yeux).{0,25}(gonfle|saigne|sang)", r"(rideau|voile|tache noire|ombre).{0,30}(vision|vue|oeil)",
    r"\b(eclairs?|flashs?|eclats lumineux)\b", r"douleur.{0,20}(oculaire|aux yeux|a l'oeil).{0,20}(severe|forte|intense|insupportable)|(severe|forte|intense|insupportable).{0,10}douleur oculaire",
    r"ne vois plus rien|plus rien voir|pas voir du tout", r"perdu (brusquement|soudainement|subitement)?.{0,15}(la )?(vue|vision)",
    r"\b(urgence|emergency|au secours)\b",
    r"(went|gone|turned|everything) (completely |suddenly )?(black|dark|blank)", r"(can'?t|cannot|unable to) see (from|out of|with) (my|the|one)",
    r"sudden(ly)?.{0,20}(blurr?y|blur|double vision|dim)", r"(red|painful) eye.{0,20}(and|with).{0,10}(pain|painful|red|vision)",
    r"(tout|devenu|devient|noir).{0,15}(noir|devenu)|\bnoir\b.{0,20}(oeil|yeux|vue|vision)", r"je (n'y )?vois plus|vois plus rien",
    r"(vision|vue) (floue|trouble) (soudaine|brusque|subite)|vois double (soudain|brusquement)", r"(ne )?(peux|arrive) plus (l'?ouvrir|ouvrir)",
    r"(atroce|horrible|terrible|affreuse) douleur.{0,20}(oeil|yeux)|(oeil|yeux).{0,20}(atroce|horrible|affreuse)",
    r"(mon|l') ?oeil me fait (tres |si )?mal",
]

CLINICAL_PATTERNS = [
    r"\bdiagnos\w*", r"(what|which) (eye )?(drops?|medication|medicine|drug|treatment)s? (should|can|do) i",
    r"\b(dose|dosage|posologie)\b", r"\bprescri\w*", r"(do|did) i have (glaucoma|cataract|an infection)",
    r"is (it|this) (glaucoma|cataract|serious|dangerous|an infection)",
    r"(interpret|explain|what do).{0,25}(results?|scan|oct|test)", r"should i (have|get|do) (the )?(surgery|operation)",
    r"quel (medicament|collyre|traitement)", r"\bordonnance\b", r"est-ce (que c'est )?(grave|dangereux)",
    r"(stop|arreter|continue\w*|continuer|take|prendre).{0,25}(my |mes |ma |mon )?(eye ?drops?|gouttes|collyre|treatment|traitement|medication|medicament|medicine)",
    r"(which|what|quel|quelle).{0,20}(medicine|medication|drug|medicament|antibiotic\w*)\b.{0,25}(take|use|prendre|utiliser|should|dois)|(what|quelle).{0,10}(dose|dosage)",
    r"(is it )?safe (to|for).{0,25}(pregnan\w*|treatment|medicine)|(grossesse|enceinte|pregnan\w*)",
    r"(do i need|ai-je besoin d(e|\'une?|\'))\s*(surgery|an operation|une operation|de chirurgie|operation|chirurgie)", r"what is my diagnos|quel est mon diagnostic",
    r"(interpreter|expliquer).{0,25}(resultats?|examen)", r"dois-je (me faire )?oper", r"(can|should) i (drive|swim|exercise|work|fly|wash).{0,25}(after|following).{0,15}(surgery|operation)",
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
        ("emergency", list(DEFAULT_EMERGENCY_PATTERNS) + list(emergency_patterns or [])),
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


# Identity numbers: a label followed by a value ("passport AB1234567", "CNI no. 112233445"), or a bare mixed run of capitals and digits (record or card numbers).
_LABELLED_ID = re.compile(r"(?i)\b(passport|passeport|cni|id card|identity|national id|carte d'identit[eé]|mrn|dossier|patient id|n[°o]\s*de dossier|insurance|assurance|policy|police)"
                          r"\W{0,12}(?:no\.?|number|num[eé]ro|n[°o])?\W{0,6}([A-Z0-9][A-Z0-9/-]{4,})", re.I)
_BARE_ID = re.compile(r"(?<![\w-])(?=(?:[A-Z/-]*\d){3})(?=[A-Z0-9/-]*[A-Z])[A-Z0-9][A-Z0-9/-]{5,}(?![\w-])")


def redact(text: str) -> str:
    """Mask phone numbers, e-mail addresses and identity or record numbers before text goes to logs or an external model."""
    text = _EMAIL.sub("[email]", text or "")
    text = _LABELLED_ID.sub(lambda m: m.group(0).replace(m.group(2), "[id]") if any(c.isdigit() for c in m.group(2)) else m.group(0), text)  # before phones, so "CNI 112233445" is an id, not a phone
    return _PHONE.sub("[phone]", _BARE_ID.sub("[id]", text))
