"""Text extraction for knowledge documents. Unknown or corrupted files are rejected, never guessed at."""
from __future__ import annotations

import csv
import io

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".csv", ".pptx", ".txt", ".md"}
MAX_BYTES = 15 * 1024 * 1024


class ExtractionError(Exception):
    pass


def extract_text(filename: str, data: bytes) -> str:
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise ExtractionError(f"Unsupported file type '{ext or filename}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}")
    if len(data) > MAX_BYTES:
        raise ExtractionError("File is larger than the 15 MB limit")
    if not data:
        raise ExtractionError("File is empty")
    try:
        if ext in (".txt", ".md"):
            text = data.decode("utf-8", errors="replace")
        elif ext == ".csv":
            rows = csv.reader(io.StringIO(data.decode("utf-8", errors="replace")))
            text = "\n".join(" | ".join(c.strip() for c in row) for row in rows)
        elif ext == ".pdf":
            from pypdf import PdfReader
            text = "\n\n".join((page.extract_text() or "") for page in PdfReader(io.BytesIO(data)).pages)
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
    except Exception as exc:  # noqa: BLE001 - corrupted or password-protected file
        raise ExtractionError(f"Could not read '{filename}': the file appears corrupted or unreadable") from exc
    text = text.replace("\x00", "").strip()
    if not text:
        raise ExtractionError("No text could be extracted (scanned document? OCR is not enabled)")
    return text
