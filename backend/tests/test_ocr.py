import io

import pytest

from app.rag import ocr
from app.rag.extract import ExtractionError, extract_text


def _picture(text: str) -> bytes:
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (900, 220), "white")
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 54)
    except OSError:
        font = ImageFont.load_default(54)
    d.text((30, 30), text, fill="black", font=font)
    d.text((30, 120), "Monday to Friday", fill="black", font=font)
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


@pytest.mark.skipif(not ocr.available(), reason="OCR engine not installed here")
def test_a_photographed_page_is_read_and_a_scanned_pdf_too():
    png = _picture("Opening hours 7:30")
    text = extract_text("scan.png", png).lower()
    assert "opening" in text and "monday" in text
    from PIL import Image
    pdf = io.BytesIO()
    Image.open(io.BytesIO(png)).save(pdf, "PDF")
    assert "monday" in extract_text("scan.pdf", pdf.getvalue()).lower()


def test_ocr_off_gives_a_plain_message(monkeypatch):
    monkeypatch.setenv("OCR_ENABLED", "false")
    with pytest.raises(ExtractionError, match="switched off"):
        extract_text("scan.png", _picture("x"))


def test_a_blank_image_is_refused_not_invented(monkeypatch):
    if not ocr.available():
        pytest.skip("OCR engine not installed here")
    from PIL import Image
    out = io.BytesIO()
    Image.new("RGB", (300, 200), "white").save(out, "PNG")
    with pytest.raises(ExtractionError):
        extract_text("blank.png", out.getvalue())
