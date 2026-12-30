"""Reading text from scanned pages and photos (OCR). Runs on the server with the open-source RapidOCR engine (ONNX, no cloud service),
so no document leaves the server. If the engine cannot load, ingestion says so plainly instead of guessing."""
from __future__ import annotations

import io
import logging
import os
import threading

log = logging.getLogger("micei.ocr")
MAX_PAGES = int(os.getenv("OCR_MAX_PAGES", "12"))
MAX_SIDE = int(os.getenv("OCR_MAX_SIDE", "1800"))  # larger images are scaled down: keeps memory use small on a small server
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}

_lock = threading.Lock()
_engine = None
_failed: str | None = None


class OcrUnavailable(Exception):
    pass


def enabled() -> bool:
    return os.getenv("OCR_ENABLED", "true").lower() not in ("0", "false", "no", "off")


def _get():
    global _engine, _failed
    if not enabled():
        raise OcrUnavailable("Reading scanned documents is switched off on this server (OCR_ENABLED=false)")
    with _lock:
        if _engine is None and _failed is None:
            try:
                from rapidocr_onnxruntime import RapidOCR
                _engine = RapidOCR()
            except Exception as exc:  # noqa: BLE001 - missing package or a system library
                _failed = f"{type(exc).__name__}: {str(exc)[:160]}"
                log.warning("OCR engine could not start: %s", _failed)
        if _engine is None:
            raise OcrUnavailable("The OCR engine is not available on this server (" + (_failed or "unknown") + ")")
        return _engine


def available() -> bool:
    try:
        _get()
        return True
    except OcrUnavailable:
        return False


def _prepare(data: bytes):
    import numpy as np
    from PIL import Image
    img = Image.open(io.BytesIO(data))
    img.load()
    img = img.convert("RGB")
    if max(img.size) > MAX_SIDE:
        img.thumbnail((MAX_SIDE, MAX_SIDE))
    return np.array(img)


def read_image(data: bytes) -> str:
    """Text found in one image, in reading order, one line per detected text line."""
    engine = _get()
    try:
        result, _ = engine(_prepare(data))
    except Exception as exc:  # noqa: BLE001
        raise OcrUnavailable("The image could not be read: " + type(exc).__name__) from exc
    if not result:
        return ""
    lines = sorted(((box[0][1], box[0][0], text) for box, text, _conf in result), key=lambda r: (round(r[0] / 12), r[1]))
    return "\n".join(t for _, _, t in lines if t.strip())


def read_pdf_images(reader) -> str:
    """For a scanned PDF: OCR the picture on each page (scanners store a page as one image)."""
    parts, done = [], 0
    for page in reader.pages:
        if done >= MAX_PAGES:
            parts.append(f"[Only the first {MAX_PAGES} pages were read.]")
            break
        try:
            images = list(page.images)
        except Exception:  # noqa: BLE001 - unusual image encodings
            images = []
        text = "\n".join(t for t in (read_image(i.data) for i in images[:3]) if t)
        if text:
            parts.append(text)
        done += 1
    return "\n\n".join(parts)
