"""Deterministic language detection and intent classification (English / French).

Rule-based on purpose: it is fast, free, auditable and behaves identically in tests and production.
An LLM classifier can be layered on top later for the long tail; this stays as the safety net.
"""
from __future__ import annotations

import re

from .textutil import normalize, tokens

_FR = {
    "bonjour", "bonsoir", "salut", "je", "veux", "voudrais", "rendez-vous", "rendez", "rdv", "prix",
    "combien", "merci", "est", "une", "le", "la", "les", "des", "pour", "avec", "quand", "ou",
    "svp", "mon", "ma", "mes", "oui", "non", "demain", "heure", "heures", "coute", "tarif",
    "tarifs", "plainte", "annuler", "docteur", "medecin", "yeux", "oeil", "quels", "quel", "vos",
    "votre", "sont", "etes", "suis", "j'ai", "c'est", "aujourd'hui", "horaires", "ouvert",
    "parler", "quelqu'un", "enfant", "besoin", "comment", "du", "de", "un", "ca", "va", "revoir", "bientot", "bonne", "journee",
}
_EN = {
    "hello", "hi", "hey", "i", "want", "would", "like", "appointment", "price", "how", "much",
    "thanks", "thank", "the", "is", "are", "for", "with", "when", "where", "please", "my", "yes",
    "no", "tomorrow", "today", "cost", "complaint", "cancel", "doctor", "eye", "eyes", "what",
    "do", "you", "your", "can", "need", "book", "open", "hours", "speak", "talk", "someone",
    "child", "have", "to", "of", "and", "a",
}


def detect_language(text: str, default: str = "en") -> str:
    """Return 'en' or 'fr'. Falls back to `default` when the message carries no signal (e.g. '2')."""
    toks = tokens(text)
    fr = sum(1 for t in toks if t in _FR)
    en = sum(1 for t in toks if t in _EN)
    if re.search(r"[àâçéèêëîïôùûœ]", (text or "").lower()):
        fr += 1
    if fr > en:
        return "fr"
    if en > fr:
        return "en"
    return default


_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("human", re.compile(
        r"(speak|talk|parler|discuter|chat).{0,25}(human|agent|person|someone|operator|humain|conseiller|quelqu'?un|personne|staff)"
        r"|\b(human agent|real person|operateur|operator|un humain|a human)\b"
        # The single word the greeting tells patients to write, alone or with please.
        r"|^\W*(an? |un )?(agent|human|humain|conseiller)( please| svp| s'?il vous plait)?\W*$"
        r"|\b(want|need|veux|voudrais|besoin d)\b.{0,15}\b(an agent|un agent|un conseiller)\b")),
    ("complaint", re.compile(
        r"\b(complain\w*|plainte\w*|reclamation\w*|me plaindre|unhappy|dissatisfied|mecontent\w*|insatisfait\w*|rude|impoli\w*)\b")),
    ("appointment_reschedule", re.compile(
        r"\b(reschedul\w*|postpone|move|change|put back|push back|deplacer|reporter|decaler|changer|modifier|repousser)\b.{0,30}(appoint?ments?|rdv|rendez[- ]?vous|bookings?|reservations?|consultations?|visits?|visites?|slot|creneau\w*)"
        r"|(appoint?ments?|rdv|rendez[- ]?vous|bookings?|reservations?|consultations?|visits?|visites?|slot|creneau\w*).{0,30}(reschedul\w*|postpone|deplacer|reporter|decaler|repousser|put back)")),
    ("appointment_cancel", re.compile(
        r"(cancel|annul|delete|remove|supprim|retirer)\w*.{0,30}(appoint?ments?|rdv|rendez[- ]?vous|bookings?|reservations?|consultations?|visits?|visites?|slot|creneau\w*)|(appoint?ments?|rdv|rendez[- ]?vous|bookings?|reservations?|consultations?|visits?|visites?|slot|creneau\w*).{0,30}(cancel|annul)\w*"
        r"|(can'?t|cannot|won'?t|will not|not) (come|attend|be attending|make it)|ne (peux|pourrai|viendrai|viens) pas|free (the|up the) slot|liberez? le creneau")),
    ("appointment_view", re.compile(
        r"\b(my|mes|mon|ma)\b.{0,15}\b(appoint?ments?|rdv|rendez[- ]?vous|bookings?|reservations?|consultations?|visits?|visites?|slot|creneau\w*)|when is my|quand est mon|(do|did) i have (an? )?(appoint?ment|booking)|\bai-je (un |une )?(rdv|rendez|reservation)|a quelle heure est")),
    ("price", re.compile(
        r"\b(price|prices|cost|costs|how much|fee|fees|tarif|tarifs|prix|combien|coute|coutent|frais)\b")),
    ("optical", re.compile(
        r"\b(lunettes?|glasses|spectacles?|eyeglasses?|montures?|verres? (correcteurs?|progressifs?|de lunettes)|lentilles|contact lenses?|optical order|commande (d.?optique|de lunettes))\b")),
    ("surgery_status", re.compile(
        r"\b(status|update|updates|news|progress|follow ?up|statut|suivi|nouvelles?|avancement|ou en est|ou en sont)\b.{0,50}\b(surgery|operation|admission|chirurgie|intervention|dossier)\b"
        r"|\b(surgery|operation|admission|chirurgie|intervention|dossier)\b.{0,50}\b(status|update|updates|news|progress|statut|suivi|avancement|date|quand|when)\b"
        r"|\b(quand|when|date)\b.{0,30}\b(surgery|operation|chirurgie|intervention)\b"
        r"|^\W*(status|statut)\W*$")),
    ("admission", re.compile(
        r"\b(admission|admissions|admit\w*|admis|hospitali[sz]\w*)\b"
        r"|\b(surgery|surgical|operation|operations|operer|operation|chirurgie|chirurgical\w*|intervention)\b.{0,50}\b(book|schedule|date|arrange|plan|programm\w*|prevoir|fixer|inscri\w*|want|need|veux|voudrais|besoin|souhait\w*|inquir\w*|enquir\w*|renseign\w*|information|informations)\b"
        r"|\b(book|schedule|arrange|plan|programm\w*|prevoir|fixer|inscri\w*|want|need|veux|voudrais|besoin|souhait\w*|inquir\w*|enquir\w*|renseign\w*)\b.{0,50}\b(surgery|surgical|operation|operations|operer|chirurgie|intervention)\b")),
    ("appointment_book", re.compile(
        r"\b(appointment|apointment|appointement|booking|book|rdv|rendez[- ]?vous|schedule|reserver|"
        r"see (a|the) doctor|voir (un|le) (docteur|medecin)|consult a doctor|consulter|"
        r"(slots?|appointments?|times?|dates?|doctors?|creneaux?|rendez[- ]?vous|rdv|medecins?).{0,15}(availab\w+|disponib\w*)|(availab\w+|disponib\w*).{0,15}(slots?|appointments?|times?|dates?|doctors?|creneaux?|rendez[- ]?vous|rdv|medecins?)|free slot|place libre|creneau\w*|"
        r"(see|voir|recevoir|receive|examine) (me|moi|un|une|a|an|the|le|la)?\b.{0,25}(doctor|docteur|medecin|ophtalmo\w*|eye doctor|someone|quelqu'?un|specialist|specialiste)|"
        r"(someone|quelqu'?un|you|vous) (can|could|peut|pouvez|peuvent) (see|recevoir|voir) (me|moi))\b")),
    ("services", re.compile(
        r"\b(services?|specialt\w+|specialit\w+|departments?|departements?|what do you (offer|treat)|que proposez)\b")),
]
_GREETING = re.compile(r"^(hi|hello|hey|good (day|morning|afternoon|evening)|greetings|bonjour|bonsoir|salut|coucou)\b(?:[\s!.,]*(?:good (?:day|morning|afternoon|evening)|there|everyone|all|team|sir|madam|please|\w+))?[\s!.,]*$")
_HELLO = r"(hi|hello|hey|good (day|morning|afternoon|evening)|greetings|bonjour|bonsoir|salut|coucou)"
# "Hi good day, it's for some inquiries": the patient says they want to ask something but has not asked it yet.
_OPENER = re.compile(
    rf"^(?:{_HELLO}[\s!.,]*)*(?:please|s'?il vous plait|svp|sir|madam|madame|monsieur|team|there|everyone|all)?[\s!.,]*"
    r"(?:(?:i |we )?(?:have|got|had|would like to ask something|would like to ask|want to ask something|want to ask|wanted to ask|need to ask something|need to ask|would like to make|want to make|j'?ai|je voudrais poser|je veux poser)\s+"
    r"(?:a |an |some |one |another |des |une |un )?(?:few |little )?(?:question|questions|inquiry|inquiries|enquiry|enquiries|information|info|renseignements?|questions?)|"
    r"(?:it'?s|its|this is|that'?s|c'?est|ce sont)\s+(?:just |only )?(?:for|about|pour|a|some|des)\s*(?:a |an |some |one |des |une |un )?(?:few |little )?(?:question|questions|inquiry|inquiries|enquiry|enquiries|information|info|renseignements?)|"
    r"(?:i |we )?(?:want|wish|would like|need|am looking|j'?aimerais|je voudrais|je souhaite)\s+(?:to )?(?:ask(?: you)?(?: something| a question)?|inquire|enquire|know something|some (?:help|information|info)|help|information|info|se renseigner|des renseignements|une information)|"
    r"(?:can|could|may) (?:you|i|someone) (?:please )?(?:help|assist|ask)(?: me| us)?(?: please)?|"
    r"(?:just |only )?(?:a |some )?(?:question|questions|inquiry|inquiries|enquiry|enquiries|renseignements?)(?: please)?|"
    r"i need (?:some )?help|help me|besoin d'?aide)"
    r"[\s!.,?]*(?:please|s'?il vous plait|svp|thanks|thank you|merci)?[\s!.,?]*$")
_THANKS = re.compile(r"^(ok )?(thanks|thank you|thx|merci)( beaucoup| a lot| very much)?[\s!.,]*$")
_YES = re.compile(r"^(yes|y|yeah|yep|oui|ok|okay|confirm|confirme|d'accord|je confirme|i confirm)\b")
_NO = re.compile(r"^(no|n|non|nope|cancel|stop|annuler|annule|arreter)\b")


# Small talk: the WHOLE message must be chit-chat, so "how are you, what does a consultation cost" is still a question.
_LEAD = rf"^(?:(?:{_HELLO}|ok|okay|oh|and|so|alors|et)\b[\s!.,]*)*"
_TAIL = r"(?:[\s!.,?]*(?:there|sir|madam|team|doctor|docteur|today|aujourd'?hui))?[\s!.,?:)]*$"


def _small(pattern: str) -> re.Pattern[str]:
    return re.compile(_LEAD + r"(?:" + pattern + r")" + _TAIL)


_SMALL_TALK: list[tuple[str, re.Pattern[str]]] = [
    ("how_are_you", _small(
        r"how (?:are|r) (?:you|u|ya)(?: all)?(?: doing| today)?|how(?:'?s| is) (?:it going|your day|everything)|how do you do|how you (?:dey|doing)|"
        r"(?:comment )?(?:ca|sa) va(?: bien)?|comment (?:allez[- ]vous|vas[- ]tu|tu vas|vous allez)|vous allez bien|tu vas bien")),
    ("who_are_you", _small(
        r"who (?:are|r) (?:you|u)|what are you|(?:are|r) (?:you|u) (?:a |an )?(?:real |actual )?(?:robot|bot|human|person|machine|ai)|"
        r"am i (?:talking|speaking|chatting) (?:to|with) (?:a |an )?(?:robot|bot|human|real person|person|machine)|what(?:'?s| is) your name|"
        r"qui (?:etes[- ]vous|es[- ]tu)|vous etes qui|(?:etes[- ]vous|es[- ]tu|vous etes|tu es) (?:un |une )?(?:robot|bot|humain|personne|machine|ia)|comment (?:vous appelez[- ]vous|tu t'appelles)")),
    ("bye", _small(r"(?:good ?)?bye(?:[- ]bye)?|see (?:you|u)(?: later| soon)?|have a (?:good|nice|great) (?:day|one|evening)|good ?night|au revoir|a bientot|a plus(?: tard)?|bonne (?:journee|soiree|nuit)")),
    ("ack", re.compile(r"^(?:ok|okay|okey|alright|all right|cool|great|nice|fine|good|perfect|noted|i see|got it|sure|d'accord|d'acc|super|parfait|tres bien|bien|entendu|ca marche|je vois)"
                       r"(?: (?:ok|okay|thanks|thank you|merci))?[\s!.,]*$")),
]


def classify_intent(text: str) -> str:
    t = normalize(text)
    for name, rx in _SMALL_TALK:  # first, so "are you a real person?" is answered instead of read as a request for staff
        if rx.match(t):
            return name
    for name, rx in _RULES:
        if rx.search(t):
            return name
    if _OPENER.match(t):
        return "opener"
    if _GREETING.match(t):
        return "greeting"
    if _THANKS.match(t):
        return "thanks"
    return "knowledge"


def is_yes(text: str) -> bool:
    return bool(_YES.match(normalize(text)))


def is_no(text: str) -> bool:
    return bool(_NO.match(normalize(text)))


DEPARTMENT_SYNONYMS: dict[str, list[str]] = {
    "retina": ["retina", "retine", "retinal"],
    "glaucoma": ["glaucoma", "glaucome"],
    "paediatric": ["paediatric", "pediatric", "child", "children", "kid", "enfant", "enfants", "pediatrie", "pediatrique", "bebe", "baby"],
    "cataract": ["cataract", "cataracte"],
    "general": ["general", "generale", "eye test", "check-up", "checkup", "check up", "examen", "routine"],
}


def match_department(text: str, departments: list[dict]) -> str | None:
    """Match free text against the configured departments (code, names) plus common synonyms."""
    t = normalize(text)
    for dep in departments:
        names = [normalize(dep.get("name_en", "")), normalize(dep.get("name_fr", "")), dep["code"]]
        names += DEPARTMENT_SYNONYMS.get(dep["code"], [])
        if any(n and re.search(rf"\b{re.escape(n)}\b", t) for n in names):
            return dep["code"]
    return None
