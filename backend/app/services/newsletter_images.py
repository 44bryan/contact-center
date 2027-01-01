"""Pictures for newsletters: staff uploads (re-encoded and stripped of metadata) and built-in sample illustrations.

Email programs fetch pictures from a public address, so the files are served without login from random names.
Only pictures made here are ever served: a name that does not match the pattern, or a file that is not there, is a 404.
"""
from __future__ import annotations

import io
import re
import uuid
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from app.core.config import get_settings

MAX_UPLOAD = 4 * 1024 * 1024
MAX_PIXELS = 30_000_000
WIDTH = 1200
NAME = re.compile(r"^(sample-[a-z]{3,20}|[0-9a-f]{32})\.jpg$")
PUBLIC = "/api/v1/public/newsletter-images/"
SAMPLES = {  # key -> (what the picture shows, background top, background bottom)
    "eyecare": ("An eye with a protective shield", (11, 95, 128), (110, 190, 215)),
    "screening": ("A magnifying glass over an eye", (27, 107, 74), (130, 205, 165)),
    "checkup": ("A calendar with a tick", (91, 63, 196), (175, 160, 235)),
    "sunglasses": ("A pair of sunglasses", (180, 68, 14), (245, 185, 130)),
    "thanks": ("A heart", (163, 34, 79), (240, 150, 180)),
    "news": ("A speech bubble", (11, 95, 128), (150, 200, 225)),
}


def folder() -> Path:
    p = Path(get_settings().upload_dir) / "newsletter"
    p.mkdir(parents=True, exist_ok=True)
    return p


def base_url() -> str:
    return get_settings().public_base_url.rstrip("/") + PUBLIC


def picture_url(raw: str) -> str | None:
    """The address to put in an email for a picture block: a sample, one of our own uploads, or any https address. Otherwise None."""
    raw = (raw or "").strip()
    if raw.startswith("sample:") and raw[7:] in SAMPLES:
        return f"{base_url()}sample-{raw[7:]}.jpg"
    if raw.startswith(base_url()) and NAME.match(raw[len(base_url()):]):
        return raw
    return raw if raw.startswith("https://") and len(raw) <= 1000 and not re.search(r"[\s<>\"']", raw) else None


def save_upload(data: bytes) -> str:
    """Check, shrink and re-save an uploaded picture as a plain JPEG (this also removes any location or camera data). Returns its file name."""
    if len(data) > MAX_UPLOAD:
        raise ValueError("The picture is larger than 4 MB")
    try:
        im = Image.open(io.BytesIO(data))
        if im.format not in ("JPEG", "PNG", "WEBP"):
            raise ValueError("Use a JPEG, PNG or WebP picture")
        if im.width * im.height > MAX_PIXELS:
            raise ValueError("The picture has too many pixels. Make it smaller")
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (255, 255, 255))
            bg.paste(im, mask=im.getchannel("A"))
            im = bg
        else:
            im = im.convert("RGB")
        if im.width > WIDTH:
            im = im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS)
    except ValueError:
        raise
    except Exception:  # noqa: BLE001 - anything Pillow cannot read
        raise ValueError("This file is not a readable picture") from None
    name = f"{uuid.uuid4().hex}.jpg"
    im.save(folder() / name, "JPEG", quality=85, optimize=True)
    return name


def _sample(key: str) -> Image.Image:
    _, top, bottom = SAMPLES[key]
    s = 2  # draw at double size, then shrink for smooth edges
    w, h = WIDTH * s, 480 * s
    im = Image.new("RGB", (w, h))
    px = ImageDraw.Draw(im)
    for y in range(h):
        t = y / h
        px.line([(0, y), (w, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    d = ImageDraw.Draw(im, "RGBA")
    for cx, cy, r, a in ((0.1, 0.2, 260, 28), (0.92, 0.85, 340, 24), (0.8, 0.1, 150, 30)):  # soft circles for depth
        d.ellipse([w * cx - r * s, h * cy - r * s, w * cx + r * s, h * cy + r * s], fill=(255, 255, 255, a))
    cx, cy, white, ink = w // 2, h // 2, (255, 255, 255, 255), (*top, 255)

    def eye(scale: float) -> None:
        ew, eh = 300 * s * scale, 150 * s * scale
        d.ellipse([cx - ew, cy - eh, cx + ew, cy + eh], fill=white)
        r = 105 * s * scale
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ink)
        d.ellipse([cx - r * 0.45, cy - r * 0.45, cx + r * 0.45, cy + r * 0.45], fill=(20, 30, 40, 255))
        d.ellipse([cx + r * 0.1, cy - r * 0.6, cx + r * 0.45, cy - r * 0.25], fill=white)

    if key == "eyecare":
        eye(0.95)
        d.polygon([(cx + 330 * s, cy - 170 * s), (cx + 470 * s, cy - 130 * s), (cx + 470 * s, cy + 20 * s), (cx + 400 * s, cy + 120 * s), (cx + 330 * s, cy + 20 * s)], fill=white)
        d.line([(cx + 355 * s, cy - 40 * s), (cx + 395 * s, cy)], fill=ink, width=14 * s)
        d.line([(cx + 395 * s, cy), (cx + 445 * s, cy - 70 * s)], fill=ink, width=14 * s)
    elif key == "screening":
        eye(0.8)
        lx, ly, lr = cx + 150 * s, cy - 10 * s, 170 * s
        d.ellipse([lx - lr, ly - lr, lx + lr, ly + lr], outline=white, width=26 * s, fill=(255, 255, 255, 40))
        d.line([(lx + lr * 0.7, ly + lr * 0.7), (lx + lr * 1.45, ly + lr * 1.45)], fill=white, width=40 * s)
    elif key == "checkup":
        x0, y0, x1, y1 = cx - 260 * s, cy - 190 * s, cx + 260 * s, cy + 190 * s
        d.rounded_rectangle([x0, y0, x1, y1], radius=36 * s, fill=white)
        d.rounded_rectangle([x0, y0, x1, y0 + 90 * s], radius=36 * s, fill=ink)
        d.rectangle([x0, y0 + 50 * s, x1, y0 + 90 * s], fill=ink)
        for rx in (x0 + 110 * s, x1 - 110 * s):
            d.rounded_rectangle([rx - 14 * s, y0 - 36 * s, rx + 14 * s, y0 + 40 * s], radius=12 * s, fill=white)
        d.line([(cx - 110 * s, cy + 40 * s), (cx - 30 * s, cy + 120 * s), (cx + 130 * s, cy - 30 * s)], fill=ink, width=40 * s, joint="curve")
    elif key == "sunglasses":
        for sx in (-1, 1):
            lx = cx + sx * 170 * s
            d.rounded_rectangle([lx - 140 * s, cy - 80 * s, lx + 140 * s, cy + 110 * s], radius=80 * s, fill=(25, 35, 45, 255))
            d.ellipse([lx - 90 * s, cy - 50 * s, lx - 20 * s, cy - 10 * s], fill=(255, 255, 255, 70))
        d.line([(cx - 30 * s, cy - 20 * s), (cx + 30 * s, cy - 20 * s)], fill=(25, 35, 45, 255), width=26 * s)
        d.line([(cx - 310 * s, cy - 50 * s), (cx - 420 * s, cy - 90 * s)], fill=(25, 35, 45, 255), width=22 * s)
        d.line([(cx + 310 * s, cy - 50 * s), (cx + 420 * s, cy - 90 * s)], fill=(25, 35, 45, 255), width=22 * s)
    elif key == "thanks":
        r = 130 * s
        d.ellipse([cx - 2 * r + 20 * s, cy - 1.45 * r, cx + 20 * s, cy + 0.25 * r], fill=white)
        d.ellipse([cx - 20 * s, cy - 1.45 * r, cx + 2 * r - 20 * s, cy + 0.25 * r], fill=white)
        d.polygon([(cx - 2 * r + 50 * s, cy - 0.25 * r), (cx + 2 * r - 50 * s, cy - 0.25 * r), (cx, cy + 1.75 * r)], fill=white)
    else:  # news: a speech bubble with three lines
        x0, y0, x1, y1 = cx - 330 * s, cy - 150 * s, cx + 330 * s, cy + 120 * s
        d.rounded_rectangle([x0, y0, x1, y1], radius=60 * s, fill=white)
        d.polygon([(cx - 200 * s, y1 - 4 * s), (cx - 110 * s, y1 - 4 * s), (cx - 230 * s, y1 + 90 * s)], fill=white)
        for i, ln in enumerate((520, 420, 300)):
            d.rounded_rectangle([x0 + 70 * s, y0 + (60 + i * 70) * s, x0 + (70 + ln) * s, y0 + (88 + i * 70) * s], radius=14 * s, fill=ink if i == 0 else (*top, 150))
    return im.resize((WIDTH, 480), Image.LANCZOS)


def file_for(name: str) -> Path | None:
    """The file behind a public picture name, made on first use for the samples. None for anything that is not ours."""
    if not NAME.match(name):
        return None
    path = folder() / name
    if name.startswith("sample-") and not path.exists():
        key = name[7:-4]
        if key not in SAMPLES:
            return None
        _sample(key).save(path, "JPEG", quality=88, optimize=True)
    return path if path.is_file() else None


# ---- Real pictures chosen for a newsletter: stock photographs, or pictures made by an image model ----
STOCK_HOSTS = ("images.pexels.com",)
PEXELS_URL = "https://api.pexels.com/v1/search"
KEYWORDS = (("screen", "screening"), ("check", "checkup"), ("appoint", "checkup"), ("remind", "checkup"), ("sun", "sunglasses"), ("thank", "thanks"),
            ("feedback", "thanks"), ("eye", "eyecare"), ("vision", "eyecare"), ("glasses", "eyecare"), ("tip", "eyecare"))
STYLE = "Soft, friendly, modern flat illustration for a hospital newsletter, wide format, calm colours unless others are described, no text, no letters, no logos, no faces of real people, nothing graphic or medical-procedure related. Subject: "


def sources() -> dict:
    s = get_settings()
    return {"stock": bool(s.pexels_api_key), "ai": bool(s.image_api_url and s.image_api_key), "samples": True}


def sample_for(text: str) -> str:
    t = (text or "").lower()
    return next((k for w, k in KEYWORDS if w in t), "news")


def _download(url: str) -> bytes:
    import httpx
    from urllib.parse import urlparse
    if urlparse(url).scheme != "https" or urlparse(url).hostname not in STOCK_HOSTS:
        raise ValueError("Pictures are only taken from the stock photo service")
    r = httpx.get(url, timeout=20, follow_redirects=False)
    if r.status_code != 200 or len(r.content) > MAX_UPLOAD * 2:
        raise ValueError("The stock photo could not be downloaded")
    return r.content


def stock_photo(query: str, variant: int = 0) -> dict | None:
    """The Nth photograph that matches the words, copied to this server (re-encoded, metadata removed). None when nothing suitable is found."""
    import httpx
    s = get_settings()
    if not s.pexels_api_key or not query.strip():
        return None
    try:
        r = httpx.get(PEXELS_URL, params={"query": query.strip()[:120], "per_page": 10, "orientation": "landscape"}, headers={"Authorization": s.pexels_api_key}, timeout=15)
        photos = r.json().get("photos", []) if r.status_code == 200 else []
        if not photos:
            return None
        p = photos[variant % len(photos)]
        data = _download(p["src"].get("large") or p["src"]["original"])
        name = save_wide(data)
    except (ValueError, KeyError, OSError, httpx.HTTPError):
        return None
    return {"url": base_url() + name, "source": "stock", "credit": f"Photo by {str(p.get('photographer', ''))[:80]} on Pexels"}


def save_wide(data: bytes) -> str:
    """Save as a cropped wide picture so every newsletter picture has the same shape."""
    im = Image.open(io.BytesIO(data)).convert("RGB")
    im = ImageOps.exif_transpose(im)
    im = ImageOps.fit(im, (WIDTH, 560), Image.LANCZOS)
    name = f"{uuid.uuid4().hex}.jpg"
    im.save(folder() / name, "JPEG", quality=85, optimize=True)
    return name


def ai_picture(prompt: str) -> dict | None:
    """A picture made by an image model. Only the description of the picture leaves this server. None when the service is off or fails."""
    import base64
    import httpx
    s = get_settings()
    if not (s.image_api_url and s.image_api_key and prompt.strip()):
        return None
    try:
        body = {"prompt": STYLE + prompt.strip()[:1200], "n": 1, "size": "1536x1024"}
        if s.image_model:
            body["model"] = s.image_model
        r = httpx.post(s.image_api_url, json=body, headers={"Authorization": f"Bearer {s.image_api_key}"}, timeout=90)
        item = (r.json().get("data") or [{}])[0] if r.status_code == 200 else {}
        raw = base64.b64decode(item["b64_json"]) if item.get("b64_json") else b""
        if not raw:
            return None
        name = save_wide(raw)
    except (ValueError, KeyError, OSError, httpx.HTTPError):
        return None
    return {"url": base_url() + name, "source": "ai", "credit": "Picture made by an AI image model"}


def choose(query: str, alt: str, mode: str, variant: int = 0, topic: str = "") -> dict:
    """A picture for one block. Tries what the editor asked for, then simpler words, then the newsletter's own topic, then a drawing."""
    found = None
    if mode == "ai":
        found = ai_picture(f"{query or alt}. Context: {topic}" if topic else (query or alt))
    elif mode == "stock":
        words = [query, alt, " ".join((query or alt).split()[:2]), topic]
        for w in dict.fromkeys(x.strip() for x in words if x and x.strip()):
            found = stock_photo(w, variant)
            if found:
                break
    if found:
        return {**found, "alt": alt}
    key = sample_for(f"{query} {alt} {topic}")
    return {"url": f"{base_url()}sample-{key}.jpg", "source": "sample", "credit": "", "alt": alt or SAMPLES[key][0]}
