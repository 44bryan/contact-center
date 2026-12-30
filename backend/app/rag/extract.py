"""Text extraction for knowledge documents. Unknown or corrupted files are rejected, never guessed at."""
from __future__ import annotations

import csv
import io

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".csv", ".pptx", ".txt", ".md", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
MAX_BYTES = 15 * 1024 * 1024


class ExtractionError(Exception):
    pass


def ocr_ext():
    from app.rag.ocr import IMAGE_EXTENSIONS
    return IMAGE_EXTENSIONS


def _Unavailable():
    from app.rag.ocr import OcrUnavailable
    return OcrUnavailable


MAX_ARCHIVE_ENTRIES = 2000
MAX_UNPACKED_BYTES = 150 * 1024 * 1024  # all parts together
MAX_RATIO = 200                          # one part may not unpack to more than 200 times its packed size (unless tiny)


def check_archive(data: bytes) -> None:
    """Office files are zip archives. Refuse one that would unpack into something huge (a decompression bomb) before any library opens it. (SEC-06)"""
    import zipfile
    try:
        parts = zipfile.ZipFile(io.BytesIO(data)).infolist()
    except zipfile.BadZipFile as exc:
        raise ExtractionError("The file appears corrupted or is not a real Office document") from exc
    if len(parts) > MAX_ARCHIVE_ENTRIES:
        raise ExtractionError("The file contains too many parts to be a normal document")
    if sum(p.file_size for p in parts) > MAX_UNPACKED_BYTES:
        raise ExtractionError("The file would unpack to far more than a normal document")
    for p in parts:
        if p.file_size > 5_000_000 and p.file_size > MAX_RATIO * max(p.compress_size, 1):
            raise ExtractionError("The file is packed in a way normal documents are not (possible decompression bomb)")


def extract_text(filename: str, data: bytes) -> str:
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise ExtractionError(f"Unsupported file type '{ext or filename}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}")
    if len(data) > MAX_BYTES:
        raise ExtractionError("File is larger than the 15 MB limit")
    if not data:
        raise ExtractionError("File is empty")
    if ext in (".docx", ".xlsx", ".pptx"):
        check_archive(data)
    try:
        if ext in (".txt", ".md"):
            text = data.decode("utf-8", errors="replace")
        elif ext == ".csv":
            rows = csv.reader(io.StringIO(data.decode("utf-8", errors="replace")))
            text = "\n".join(" | ".join(c.strip() for c in row) for row in rows)
        elif ext == ".pdf":
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            text = "\n\n".join((page.extract_text() or "") for page in reader.pages)
            if len(text.strip()) < 20 * max(1, len(reader.pages)) / 4:  # almost no text layer: a scanned document
                from app.rag import ocr
                text = ocr.read_pdf_images(reader)
        elif ext in ocr_ext():
            from app.rag import ocr
            text = ocr.read_image(data)
        elif ext == ".docx":
            import docx
            text = "\n\n".join(p.text for p in docx.Document(io.BytesIO(data)).paragraphs if p.text.strip())
        elif ext == ".xlsx":
            import openpyxl
            wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
            parts = []
            for ws in wb.worksheets:
                parts.append(f"# {ws.title}")
                for row in ws.iter_rows(values_only=True):
                    cells = [str(c) for c in row if c is not None]
                    if cells:
                        parts.append(" | ".join(cells))
            text = "\n".join(parts)
        else:  # .pptx
            from pptx import Presentation
            parts = []
            for slide in Presentation(io.BytesIO(data)).slides:
                for shape in slide.shapes:
                    if shape.has_text_frame and shape.text_frame.text.strip():
                        parts.append(shape.text_frame.text)
            text = "\n\n".join(parts)
    except ExtractionError:
        raise
    except _Unavailable() as exc:
        raise ExtractionError(str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - corrupted or password-protected file
        raise ExtractionError(f"Could not read '{filename}': the file appears corrupted or unreadable") from exc
    text = text.replace("\x00", "").strip()
    if not text:
        raise ExtractionError("No text could be found in this file. If it is a scan or photo, make sure it is sharp, upright and well lit")
    return text
