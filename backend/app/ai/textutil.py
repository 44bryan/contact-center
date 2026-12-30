"""Small text helpers shared by intent detection, guardrails and retrieval."""
from __future__ import annotations

import re
import unicodedata
from datetime import date, timedelta

_TOKEN = re.compile(r"[a-z0-9']+")

STOPWORDS = {
    # English
    "the", "a", "an", "is", "are", "am", "do", "does", "did", "you", "your", "i", "we", "my", "me",
    "to", "of", "in", "on", "at", "for", "and", "or", "it", "what", "when", "where", "how", "can",
    "please", "have", "has", "be", "that", "this", "with", "there", "tell", "about", "want", "would",
    "like", "know", "need", "get", "any", "much", "many", "which", "who", "will", "from",
    # French (accent-stripped)
    "le", "la", "les", "un", "une", "des", "du", "de", "est", "sont", "je", "vous", "nous", "mon",
    "ma", "mes", "et", "ou", "il", "elle", "que", "quoi", "quand", "comment", "pour", "avec", "sur",
    "dans", "au", "aux", "ce", "cette", "ces", "avez", "votre", "vos", "svp", "quel", "quelle",
    "quels", "quelles", "sont", "pas", "ne", "en", "veux", "voudrais", "savoir", "sil", "plait",
    "qui", "est-ce", "y", "a",
}


def normalize(text: str) -> str:
    """Lower-case, strip accents and collapse whitespace."""
    text = unicodedata.normalize("NFKD", (text or "").lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    for q in "’‘ʼ´`":
        text = text.replace(q, "'")
    text = text.replace("œ", "oe")
    return re.sub(r"\s+", " ", text).strip()


def tokens(text: str) -> list[str]:
    return _TOKEN.findall(normalize(text))


def stem(tok: str) -> str:
    """Very light stemming so 'prices' matches 'price' and 'horaires' matches 'horaire'."""
    if len(tok) > 4 and tok.endswith("es"):
        return tok[:-1] if tok.endswith("ses") else tok[:-1]
    if len(tok) > 3 and tok.endswith("s"):
        return tok[:-1]
    return tok


# Different ways of asking the same thing are matched together, so "where is the hospital", "your address" and "où se trouve l'hôpital"
# all find a document that says "located in Obak". Applied to the question and to the documents alike.
_SAME = {w: "location" for w in ("location", "located", "locate", "locat", "address", "addres", "adresse", "situe", "situee", "situes", "trouve", "trouver", "find", "directions", "direction",
                                 "itineraire", "map", "lieu", "emplacement", "ou", "route", "chemin", "come", "venir", "arriver", "reach", "atteindre")}
_SAME.update({w: "hospital" for w in ("hopital", "clinic", "clinique", "institute", "institut", "micei", "centre", "center")})
_ELISION = re.compile(r"^(?:l|d|j|n|s|m|t|c|qu)'")


def content_tokens(text: str) -> list[str]:
    out = []
    for t in tokens(text):
        t = _ELISION.sub("", t).replace("'s", "").strip("'")  # l'hopital -> hopital, hospital's -> hospital
        if t == "where":
            out.append("location")  # a "where" question is about places
            continue
        if t in STOPWORDS or len(t) <= 1:
            continue
        t = stem(t)
        out.append(_SAME.get(t, t))
    return out


_WEEKDAYS = {
    "monday": 0, "lundi": 0, "tuesday": 1, "mardi": 1, "wednesday": 2, "mercredi": 2,
    "thursday": 3, "jeudi": 3, "friday": 4, "vendredi": 4, "saturday": 5, "samedi": 5,
    "sunday": 6, "dimanche": 6,
}


def parse_date(text: str, today: date) -> date | None:
    """Parse the common ways a patient names a day (EN/FR). Returns None when no date is found."""
    t = normalize(text)
    if "after tomorrow" in t or "apres-demain" in t or "apres demain" in t:
        return today + timedelta(days=2)
    if re.search(r"\b(tomorrow|demain)\b", t):
        return today + timedelta(days=1)
    if re.search(r"\b(today|aujourd'?hui)\b", t):
        return today
    m = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", t)
    if m:
        return _safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.search(r"\b(\d{1,2})[/.](\d{1,2})(?:[/.](\d{2,4}))?\b", t)
    if m:
        year = int(m.group(3)) if m.group(3) else today.year
        if year < 100:
            year += 2000
        d = _safe_date(year, int(m.group(2)), int(m.group(1)))  # day/month order used in Cameroon
        if d and not m.group(3) and d < today:
            d = _safe_date(year + 1, d.month, d.day)
        return d
    for name, idx in _WEEKDAYS.items():
        if re.search(rf"\b{name}\b", t):
            delta = (idx - today.weekday()) % 7
            return today + timedelta(days=delta or 7)
    return None


def _safe_date(y: int, m: int, d: int) -> date | None:
    try:
        return date(y, m, d)
    except ValueError:
        return None
