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
