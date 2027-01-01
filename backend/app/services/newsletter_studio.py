"""Newsletter blocks: validation and rendering to safe, email-friendly HTML and plain text.

Everything a person types is escaped. Links may only be https, mailto or tel. Images must be https and carry a text
alternative. The unsubscribe link is always added, and cannot be removed from a template.
"""
from __future__ import annotations

import re

from app.services import newsletter_images as pictures
from html import escape
from urllib.parse import urlparse

BLOCK_TYPES = ("header", "text", "image", "button", "columns", "divider", "spacer", "footer")
TOKENS = {"first_name": "First name", "name": "Full name", "hospital": "Hospital name"}
DEFAULT_DESIGN = {"brand": "#0F766E", "accent": "#CCFBF1", "ink": "#0F172A", "background": "#F1F5F9", "width": 600, "font": "Arial, Helvetica, sans-serif",
                  "hospital": "Magrabi ICO Cameroon Eye Institute", "address": "Douala, Cameroon", "reason": "You receive this email because you agreed to hear from the hospital."}
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
MAX_BLOCKS = 60


def safe_url(url: str, *, allow=("https", "mailto", "tel")) -> bool:
    p = urlparse((url or "").strip())
    return p.scheme in allow and bool(p.netloc or p.path) and len(url) <= 1000 and not re.search(r"[\s<>\"']", url.strip())


def contrast(a: str, b: str) -> float:
    def lum(h: str) -> float:
        r, g, bl = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
        f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4  # noqa: E731
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(bl)
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def design_of(raw: dict | None) -> dict:
    d = {**DEFAULT_DESIGN, **(raw or {})}
    for k in ("brand", "accent", "ink", "background"):
        if not HEX.match(str(d[k])):
            d[k] = DEFAULT_DESIGN[k]
    d["width"] = max(480, min(700, int(d["width"] or 600)))
    d["font"] = DEFAULT_DESIGN["font"] if not re.fullmatch(r"[\w ,'\-]{3,120}", str(d["font"])) else d["font"]
    for k in ("hospital", "address", "reason"):
        d[k] = str(d[k])[:300]
    d["logo"] = str(raw.get("logo", ""))[:1000] if raw and safe_url(str(raw.get("logo", "")), allow=("https",)) else ""
    return d


def validate(blocks: list, design: dict | None = None, subject: str = "") -> dict:
    """Problems that block sending (errors) and things worth a second look (warnings)."""
    errors, warnings = [], []
    if not isinstance(blocks, list) or not blocks:
        return {"errors": ["Add at least one block."], "warnings": []}
    if len(blocks) > MAX_BLOCKS:
        errors.append(f"A newsletter can have at most {MAX_BLOCKS} blocks.")
    if not subject.strip():
        errors.append("Write a subject.")
    d = design_of(design)
    if contrast("#FFFFFF", d["brand"]) < 4.5:
        warnings.append("White text on the brand colour is hard to read. Choose a darker colour.")
    for i, b in enumerate(blocks[:MAX_BLOCKS], 1):
        t = b.get("type") if isinstance(b, dict) else None
        if t not in BLOCK_TYPES:
            errors.append(f"Block {i}: unknown kind of block.")
            continue
        if t == "image":
            if not pictures.picture_url(b.get("url", "")):
                errors.append(f"Block {i} (image): upload a picture, choose a sample, or give an address that starts with https://")
            if not str(b.get("alt", "")).strip():
                errors.append(f"Block {i} (image): describe the picture for people who cannot see it.")
        if t == "button":
            if not str(b.get("label", "")).strip():
                errors.append(f"Block {i} (button): write the button text.")
            if not safe_url(b.get("url", "")):
                errors.append(f"Block {i} (button): the link must start with https://, mailto: or tel:")
        if t in ("text", "header") and not str(b.get("text", "")).strip():
            warnings.append(f"Block {i} is empty.")
        if t == "columns" and len([c for c in b.get("columns", []) if str(c).strip()]) < 2:
            warnings.append(f"Block {i} (columns) needs text in both columns.")
        for token in re.findall(r"\{\{\s*(\w+)\s*\}\}", " ".join(str(v) for v in b.values() if isinstance(v, str))):
            if token not in TOKENS:
                errors.append(f"Block {i}: {{{{{token}}}}} is not a known placeholder. Use {', '.join('{{' + k + '}}' for k in TOKENS)}.")
    if not any(isinstance(b, dict) and b.get("type") == "footer" for b in blocks):
        warnings.append("Add a footer block with the hospital address.")
    return {"errors": errors, "warnings": warnings}


def _fill(text: str, ctx: dict) -> str:
    return re.sub(r"\{\{\s*(\w+)\s*\}\}", lambda m: ctx.get(m[1], ""), text)


def fill_subject(subject: str, design: dict | None, ctx: dict) -> str:
    """The subject line with its placeholders filled, as the body already is."""
    return _fill(subject, {"hospital": design_of(design)["hospital"], "first_name": "", "name": "", **ctx}).strip()


def _inline(text: str, ctx: dict, color: str) -> str:
    """Bold, italic and [links](https://...) over escaped text."""
    t = escape(_fill(text, {k: v for k, v in ctx.items()}))
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", t)
    def link(m):
        url = m[2].replace("&amp;", "&")
        return f'<a href="{escape(url, quote=True)}" style="color:{color};text-decoration:underline">{m[1]}</a>' if safe_url(url) else m[1]
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, t).replace("\n", "<br>")


def _paragraphs(text: str, ctx: dict, d: dict, size=16) -> str:
    out, items = [], []
    flush = lambda: (out.append("<ul style=\"margin:0 0 16px 20px;padding:0\">" + "".join(f"<li style=\"margin:0 0 6px\">{i}</li>" for i in items) + "</ul>"), items.clear()) if items else None  # noqa: E731
    for para in re.split(r"\n{2,}", _fill(text, ctx).strip()):
        lines = para.split("\n")
        if all(l.strip().startswith(("- ", "• ")) for l in lines if l.strip()):
            items.extend(_inline(l.strip()[2:], ctx, d["brand"]) for l in lines if l.strip())
            continue
        flush()
        out.append(f'<p style="margin:0 0 16px;font-size:{size}px;line-height:1.55;color:{d["ink"]}">{_inline(para, ctx, d["brand"])}</p>')
    flush()
    return "".join(out)


def render(blocks: list, design: dict | None, ctx: dict, *, subject: str = "", preheader: str = "", unsubscribe_url: str = "", french: bool = False) -> tuple[str, str]:
    """(html, text). `ctx` supplies the placeholders: first_name, name, hospital."""
    d = design_of(design)
    ctx = {"hospital": d["hospital"], "first_name": "", "name": "", **ctx}
    rows, plain = [], []
    for b in blocks[:MAX_BLOCKS]:
        t = b.get("type")
        if t == "header":
            logo = f'<img src="{escape(d["logo"], quote=True)}" alt="{escape(d["hospital"])}" height="40" style="display:block;height:40px;width:auto;border:0;margin:0 0 14px">' if d.get("logo") else ""
            rows.append(f'<tr><td style="background:{d["brand"]};padding:24px 32px;color:#FFFFFF">{logo}<h1 style="margin:0;font-size:24px;line-height:1.3;color:#FFFFFF">{_inline(b.get("text", ""), ctx, "#FFFFFF")}</h1>'
                        + (f'<p style="margin:6px 0 0;font-size:14px;color:#FFFFFF">{escape(_fill(b.get("sub", ""), ctx))}</p>' if b.get("sub") else "") + "</td></tr>")
            plain.append(_fill(b.get("text", ""), ctx).upper())
        elif t == "text":
            rows.append(f'<tr><td style="padding:20px 32px 4px">{_paragraphs(b.get("text", ""), ctx, d)}</td></tr>')
            plain.append(_fill(b.get("text", ""), ctx))
        elif t == "image" and pictures.picture_url(b.get("url", "")):
            img = f'<img src="{escape(pictures.picture_url(b["url"]), quote=True)}" alt="{escape(str(b.get("alt", "")))}" width="{d["width"] - 64}" style="display:block;width:100%;max-width:{d["width"] - 64}px;height:auto;border:0;border-radius:6px">'
            if safe_url(b.get("link", "")):
                img = f'<a href="{escape(b["link"], quote=True)}">{img}</a>'
            rows.append(f'<tr><td style="padding:12px 32px">{img}</td></tr>')
            plain.append(f"[{b.get('alt', '')}]")
        elif t == "button" and safe_url(b.get("url", "")):
            rows.append(f'<tr><td style="padding:12px 32px"><a href="{escape(b["url"], quote=True)}" style="display:inline-block;background:{d["brand"]};color:#FFFFFF;text-decoration:none;font-weight:bold;font-size:16px;padding:12px 24px;border-radius:6px">{escape(_fill(str(b.get("label", "")), ctx))}</a></td></tr>')
            plain.append(f"{_fill(str(b.get('label', '')), ctx)}: {b['url']}")
        elif t == "columns":
            cols = [str(c) for c in b.get("columns", [])][:2]
            cells = "".join(f'<td class="col" width="50%" valign="top" style="padding:0 8px">{_paragraphs(c, ctx, d, 15)}</td>' for c in cols)
            rows.append(f'<tr><td style="padding:12px 24px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>{cells}</tr></table></td></tr>')
            plain.extend(_fill(c, ctx) for c in cols)
        elif t == "divider":
            rows.append(f'<tr><td style="padding:8px 32px"><hr style="border:0;border-top:1px solid {d["accent"]};margin:0"></td></tr>')
        elif t == "spacer":
            rows.append(f'<tr><td style="height:{max(8, min(80, int(b.get("height", 24) or 24)))}px;line-height:1px;font-size:1px">&nbsp;</td></tr>')
        elif t == "footer":
            rows.append(f'<tr><td style="padding:20px 32px;background:{d["background"]};color:#475569;font-size:13px;line-height:1.5"><p style="margin:0 0 6px"><strong>{escape(d["hospital"])}</strong><br>{escape(d["address"])}</p>'
                        f'<p style="margin:0 0 6px">{escape(_fill(b.get("text", "") or d["reason"], ctx))}</p>{"{{UNSUB}}"}</td></tr>')
            plain.append(f"{d['hospital']}, {d['address']}\n{_fill(b.get('text', '') or d['reason'], ctx)}")
    label = "Se désabonner" if french else "Unsubscribe"
    unsub = f'<p style="margin:0"><a href="{escape(unsubscribe_url, quote=True)}" style="color:#475569;text-decoration:underline">{label}</a></p>' if unsubscribe_url else ""
    body = "".join(rows)
    if "{{UNSUB}}" in body:
        body = body.replace("{{UNSUB}}", unsub)
    else:  # no footer block: the unsubscribe link still goes at the end
        body += f'<tr><td style="padding:16px 32px;font-size:13px">{unsub}</td></tr>'
    pre = f'<div style="display:none;max-height:0;overflow:hidden;opacity:0">{escape(preheader)}</div>' if preheader else ""
    html = (f'<!doctype html><html lang="{"fr" if french else "en"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(subject)}</title>'
            f'<style>@media (max-width:600px){{.col{{display:block!important;width:100%!important}}.wrap{{width:100%!important}}}}</style></head>'
            f'<body style="margin:0;padding:0;background:{d["background"]};font-family:{d["font"]}">{pre}'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{d["background"]}"><tr><td align="center" style="padding:16px 8px">'
            f'<table role="presentation" class="wrap" width="{d["width"]}" cellpadding="0" cellspacing="0" style="width:{d["width"]}px;max-width:100%;background:#FFFFFF;border-radius:8px;overflow:hidden">{body}</table>'
            f'</td></tr></table></body></html>')
    text = "\n\n".join(p for p in plain if p.strip())
    if unsubscribe_url:
        text += f"\n\n{label}: {unsubscribe_url}"
    return html, text


def _t(title: str, sub: str, body: str, button: tuple[str, str] | None = None) -> list:
    blocks = [{"type": "header", "text": title, "sub": sub}, {"type": "text", "text": body}]
    if button:
        blocks.append({"type": "button", "label": button[0], "url": button[1]})
    return [*blocks, {"type": "divider"}, {"type": "footer", "text": ""}]


SYSTEM_TEMPLATES = [
    {"key": "health-update", "name": "Health update", "description": "A short article from the hospital with one call to action.",
     "blocks": _t("{{hospital}}", "News and advice", "Hello {{first_name}},\n\nWrite your main message here. Keep it short and clear: one idea, in plain words.\n\n- A point worth remembering\n- Another useful point", ("Book an appointment", "https://example.org/book"))},
    {"key": "eye-health-tips", "name": "Eye-health tips", "description": "Three practical tips in two columns.",
     "blocks": [{"type": "header", "text": "Looking after your eyes", "sub": "{{hospital}}"}, {"type": "text", "text": "Hello {{first_name}},\n\nThree habits that protect your sight."},
                {"type": "columns", "columns": ["**Rest your eyes.** Look away from screens every 20 minutes.", "**Protect them.** Wear sunglasses with UV protection outdoors."]},
                {"type": "text", "text": "**Get checked.** A regular eye examination finds problems early."}, {"type": "button", "label": "Find out more", "url": "https://example.org/eye-health"}, {"type": "divider"}, {"type": "footer", "text": ""}]},
    {"key": "clinic-announcement", "name": "Clinic announcement", "description": "A change to opening hours, services or a new clinic.",
     "blocks": _t("An update from the clinic", "Please read", "Hello {{first_name}},\n\nTell patients what is changing, from when, and what they need to do.", None)},
    {"key": "campaign-invitation", "name": "Screening campaign invitation", "description": "Invite patients to a free screening day.",
     "blocks": _t("Free eye screening day", "Open to everyone", "Hello {{first_name}},\n\nJoin us for a free screening.\n\n- **When:** date and time\n- **Where:** place\n- **Bring:** your identity card", ("Reserve my place", "https://example.org/screening"))},
    {"key": "blank", "name": "Blank", "description": "Start from a header, one text block and a footer.",
     "blocks": [{"type": "header", "text": "{{hospital}}", "sub": ""}, {"type": "text", "text": ""}, {"type": "footer", "text": ""}]},
]


# Thirty ready-made designs: six layouts in five colour schemes. The text is a starting point for staff to change; nothing is sent from here.
PALETTES = [
    ("ocean", "Ocean blue", {"brand": "#0B5F80", "accent": "#DCEFF7", "ink": "#11202B", "background": "#EEF4F8"}),
    ("sunset", "Sunset orange", {"brand": "#B4440E", "accent": "#FCE8DA", "ink": "#2A1A12", "background": "#FAF3EE"}),
    ("forest", "Forest green", {"brand": "#1B6B4A", "accent": "#DDF1E7", "ink": "#10241B", "background": "#EFF6F2"}),
    ("violet", "Violet", {"brand": "#5B3FC4", "accent": "#E8E2FA", "ink": "#1D1638", "background": "#F3F0FB"}),
    ("berry", "Berry rose", {"brand": "#A3224F", "accent": "#F9E0E8", "ink": "#2B1019", "background": "#FBF1F4"}),
]
LAYOUTS = [
    ("news", "News and advice", "A short article with one call to action.", _t("{{hospital}}", "News and advice", "Hello {{first_name}},\n\nWrite your main message here. One idea, in plain words.\n\n- A point worth remembering\n- Another useful point", ("Learn more", "https://example.org"))),
    ("tips", "Eye-health tips", "Two practical tips side by side.", [{"type": "header", "text": "Looking after your eyes", "sub": "{{hospital}}"}, {"type": "text", "text": "Hello {{first_name}},\n\nHabits that protect your sight."}, {"type": "columns", "columns": ["**Rest your eyes.** Look away from screens every 20 minutes.", "**Protect them.** Wear sunglasses with UV protection outdoors."]}, {"type": "button", "label": "Book a check-up", "url": "https://example.org/book"}, {"type": "divider"}, {"type": "footer", "text": ""}]),
    ("event", "Screening day invitation", "Invite patients to a free screening day.", _t("Free eye screening day", "Open to everyone", "Hello {{first_name}},\n\nJoin us.\n\n- **When:** date and time\n- **Where:** place\n- **Bring:** your identity card", ("Reserve my place", "https://example.org/screening"))),
    ("announce", "Clinic announcement", "A change to opening hours, services or a new clinic.", _t("An update from the clinic", "Please read", "Hello {{first_name}},\n\nTell patients what is changing, from when, and what they need to do.", None)),
    ("reminder", "Check-up reminder", "Remind patients it is time for a visit.", _t("Time for your eye check-up", "A friendly reminder", "Hello {{first_name}},\n\nIt has been a while since your last visit. A regular examination finds problems early.", ("Book an appointment", "https://example.org/book"))),
    ("thanks", "Thank you and feedback", "Thank patients and ask how the visit went.", _t("Thank you for visiting us", "We would like to hear from you", "Hello {{first_name}},\n\nThank you for trusting us with your eyes. Tell us how your visit went so we can improve.", ("Share your feedback", "https://example.org/feedback"))),
]
HERO = {"news": ("news", "A speech bubble"), "tips": ("eyecare", "An eye with a protective shield"), "event": ("screening", "A magnifying glass over an eye"),
        "announce": ("news", "A speech bubble"), "reminder": ("checkup", "A calendar with a tick"), "thanks": ("thanks", "A heart")}


def with_hero(blocks: list, key: str) -> list:
    """A sample picture under the header. Staff replace it with their own."""
    pic, alt = HERO[key]
    return [blocks[0], {"type": "image", "url": f"sample:{pic}", "alt": alt, "link": ""}, *blocks[1:]]


for _t in SYSTEM_TEMPLATES:  # the first five templates
    _t["blocks"] = with_hero(_t["blocks"], {"health-update": "news", "eye-health-tips": "tips", "clinic-announcement": "announce", "campaign-invitation": "event"}[_t["key"]]) if _t["key"] != "blank" else _t["blocks"]
for _lk, _ln, _ld, _lb in LAYOUTS:
    for _pk, _pn, _pd in PALETTES:
        SYSTEM_TEMPLATES.append({"key": f"{_lk}-{_pk}", "name": f"{_ln}, {_pn}", "description": _ld, "blocks": [dict(b) for b in with_hero(_lb, _lk)], "design": dict(_pd), "layout": _lk, "palette": _pk})


# ---- Drafting with an AI model. The model sees only the description staff type. It never sees patient records. ----
AI_SYSTEM = """You are a senior email designer and copywriter for {hospital}, an eye hospital. You create warm, polished, easy-to-read patient newsletters.
Reply with ONE JSON object and nothing else:
{{"subject": "...", "preheader": "...", "blocks": [ ... ]}}
Each block is one of: {{"type":"header","text":"...","sub":"..."}}, {{"type":"text","text":"..."}}, {{"type":"columns","columns":["...","..."]}}, {{"type":"image","query":"2 to 5 plain words to search a photo library","alt":"what the picture shows, for people who cannot see it"}}, {{"type":"button","label":"...","url":""}}, {{"type":"divider"}}, {{"type":"footer","text":""}}.
Design rules:
- Write in {language}. Plain, warm, short sentences for patients. Subject under 60 characters, preheader under 100.
- Structure: header, then a hero image, then a short opening paragraph, then the body in two or three small sections, then one clear button, then the footer.
- Use {pictures} Use at most 3 image blocks, never two images in a row, and keep each section short. Use "columns" for two tips side by side and a divider between sections.
- Every image "query" must be about the newsletter's own subject in the description (for a glaucoma screening day: "eye examination", "optician checking eyes"; for sunglasses: "sunglasses summer"). Never a generic picture. Use words a photo library understands, for example "optician eye test", "family smiling outdoors", "healthy eyes eating vegetables", "sunglasses summer". Never ask for surgery, injuries, children's faces, or sick people.
- The newsletter uses these colours: {palette}. Match the mood of the colours in your wording (calm for blues and greens, energetic for orange, caring for rose, modern for violet). Do not write colour codes in the text.
- Only if the description asks for particular colours, add "colours": {{"brand":"#RRGGBB","accent":"#RRGGBB","background":"#RRGGBB"}} to the object: brand is a deep colour that white text can be read on, accent a soft light colour, background a very light one.
- When the description asks for particular objects, scenes or colours in the pictures (candles, fireworks, gold), every image "query" must name them.
- You may use **bold**, lists starting with "- ", and the placeholders {{{{first_name}}}} and {{{{hospital}}}}. Leave every button url empty: staff add real links. Make the button label say what happens, such as "Book your screening".
- Never invent facts: no dates, prices, doctor names, phone numbers or medical claims that the description does not give; write a short bracketed gap such as [date] instead.
- Never include patient information."""
_PERSONAL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|\+?\d[\d\s().-]{7,}\d")


def ai_check_description(text: str) -> str:
    """Why this description may not be sent to a model, or ''. Staff describe the newsletter; they must not paste patient details."""
    if len(text.strip()) < 10:
        return "Describe the newsletter in a sentence or two."
    if _PERSONAL.search(text):
        return "The description looks like it contains a phone number or email address. Remove personal details: the description is sent to the AI provider."
    return ""


_COLOUR_WORDS = re.compile(r"\b(colou?rs?|couleurs?|red|rouge|blue|bleue?|green|verte?|yellow|jaune|orange|purple|violet(te)?|pink|rose|gold(en)?|dor[ée]e?|silver|argent[ée]?|"
                           r"black|noire?|white|blanc(he)?|brown|marron|gr[ae]y|gris|teal|turquoise|navy|maroon|bordeaux|beige|cream|cr[èe]me|amber|magenta|cyan)s?\b|#[0-9a-f]{6}", re.I)


def asks_for_colours(description: str) -> bool:
    return bool(_COLOUR_WORDS.search(description or ""))


def readable_colours(raw) -> dict:
    """Colours a model proposed, kept only when valid and nudged until text on them can be read."""
    out = {}
    for key, against, toward in (("brand", "#FFFFFF", 0), ("accent", DEFAULT_DESIGN["ink"], 255), ("background", DEFAULT_DESIGN["ink"], 255)):
        value = str(raw.get(key, "")).strip() if isinstance(raw, dict) else ""
        if not HEX.match(value):
            continue
        for _ in range(20):
            if contrast(value, against) >= 4.5:
                break
            value = "#" + "".join(f"{round(int(value[i:i + 2], 16) * 0.85 + toward * 0.15):02X}" for i in (1, 3, 5))
        out[key] = value.upper()
    return out


def ai_parse(raw: str) -> dict:
    """Pull the JSON out of the model's answer and keep only blocks the studio understands. Raises ValueError with a plain message."""
    import json
    text = re.sub(r"<think>.*?</think>", "", raw or "", flags=re.S)  # some models print their reasoning first
    data, dec = None, json.JSONDecoder()
    for m in re.finditer(r"\{", text):  # the first object that parses and has blocks, even inside a code fence or after some words
        try:
            obj, _ = dec.raw_decode(text[m.start():])
        except ValueError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("blocks"), list):
            data = obj
            break
    if data is None:
        raise ValueError("The AI did not return a design. Try again." + (f" It answered: {text.strip()[:140]!r}" if text.strip() else " It sent an empty answer: the model may be busy or limited."))
    allowed = {"header": ("text", "sub"), "text": ("text",), "columns": ("columns",), "image": ("query", "alt"), "button": ("label", "url"), "divider": (), "footer": ("text",)}
    blocks, pictures_kept = [], 0
    for b in data.get("blocks", [])[:MAX_BLOCKS]:
        if isinstance(b, dict) and isinstance(b.get("type"), str):
            b = {**b, "type": b["type"].strip().lower()}
        if not isinstance(b, dict) or b.get("type") not in allowed:
            continue
        if b["type"] == "image":
            pictures_kept += 1
            if pictures_kept > 3 or (blocks and blocks[-1]["type"] == "image"):
                continue
        row: dict = {"type": b["type"]}
        for f in allowed[b["type"]]:
            v = b.get(f)
            if f == "columns":
                row[f] = [str(c)[:1500] for c in (v if isinstance(v, list) else [])][:2]
            elif f == "url":
                row[f] = ""  # never keep a link the model made up
            elif v is not None:
                row[f] = str(v)[:3000]
        blocks.append(row)
    if not any(b["type"] == "header" for b in blocks) and str(data.get("subject", "")).strip() and blocks:
        blocks.insert(0, {"type": "header", "text": str(data["subject"])[:200], "sub": ""})  # the model forgot the title: use the subject
    if not any(b["type"] == "header" for b in blocks):
        raise ValueError("The AI did not return a usable design. Try again.")
    if not any(b["type"] == "footer" for b in blocks):
        blocks.append({"type": "footer", "text": ""})
    colours = readable_colours(data.get("colours") or data.get("colors"))
    return {"subject": str(data.get("subject", ""))[:300], "preheader": str(data.get("preheader", ""))[:200], "blocks": blocks, **({"design": colours} if colours else {})}
