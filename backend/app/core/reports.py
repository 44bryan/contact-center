"""Report aggregation, export (CSV / Excel / PDF) and encrypted backup helpers. Pure functions, unit-tested."""
from __future__ import annotations

import csv
import hashlib
import io
from collections import defaultdict
from datetime import date

PERIODS = ("daily", "weekly", "monthly", "annual")

REPORT_COLUMNS = [
    ("conversations", "Conversations"), ("ai_contained", "AI-contained"), ("escalated", "Escalated"),
    ("human_resolved", "Resolved by staff"), ("appointments_booked", "Appointments booked"),
    ("appointments_cancelled", "Appointments cancelled"), ("tickets_opened", "Tickets opened"),
    ("tickets_resolved", "Tickets resolved"), ("survey_responses", "Survey responses"),
    ("avg_satisfaction", "Avg satisfaction (1-5)"), ("est_ai_cost_usd", "Est. AI cost (USD)"),
]


def bucket_key(d: date, period: str) -> str:
    if period == "daily":
        return d.isoformat()
    if period == "weekly":
        iso = d.isocalendar()
        return f"{iso[0]}-W{iso[1]:02d}"
    if period == "monthly":
        return f"{d.year}-{d.month:02d}"
    if period == "annual":
        return str(d.year)
    raise ValueError(f"unknown period '{period}'")


def aggregate(events: list[tuple[date, str, float]], period: str) -> list[dict]:
    """events: (day, metric, value). Returns one row per period bucket with every report column filled.

    'survey_score' events are averaged into avg_satisfaction; all other metrics are summed.
    """
    buckets: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for day, metric, value in events:
        buckets[bucket_key(day, period)][metric] += value
    rows = []
    for key in sorted(buckets):
        b = buckets[key]
        row: dict = {"period": key}
        for col, _ in REPORT_COLUMNS:
            if col == "avg_satisfaction":
                n = b.get("survey_responses", 0)
                row[col] = round(b.get("survey_score", 0) / n, 2) if n else None
            elif col == "est_ai_cost_usd":
                row[col] = round(b.get(col, 0.0), 4)
            else:
                row[col] = int(b.get(col, 0))
        rows.append(row)
    return rows


def _table(rows: list[dict]) -> tuple[list[str], list[list]]:
    headers = ["Period"] + [label for _, label in REPORT_COLUMNS]
    body = [[r["period"]] + ["" if r[c] is None else r[c] for c, _ in REPORT_COLUMNS] for r in rows]
    return headers, body


def rows_to_csv(headers: list[str], body: list[list]) -> bytes:
    """CSV for tables with text that people typed. A leading formula character is neutralised."""
    def cell(v):
        return "'" + v if isinstance(v, str) and v[:1] in "=+-@\t\r" and v else "" if v is None else v
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(headers)
    w.writerows([[cell(v) for v in row] for row in body])
    return buf.getvalue().encode("utf-8-sig")


def to_csv(rows: list[dict]) -> bytes:
    headers, body = _table(rows)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(headers)
    w.writerows(body)
    return buf.getvalue().encode("utf-8-sig")  # BOM so Excel opens accents correctly


def to_xlsx(rows: list[dict], title: str) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    headers, body = _table(rows)
    wb = Workbook()
    ws = wb.active
    ws.title = "Report"
    ws.append([title])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append([])
    ws.append(headers)
    for cell in ws[3]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="173F70")
    for line in body:
        ws.append(line)
    for i, h in enumerate(headers, 1):
        ws.column_dimensions[ws.cell(row=3, column=i).column_letter].width = max(12, len(h) + 2)
    ws.freeze_panes = "B4"
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def to_pdf(rows: list[dict], title: str, subtitle: str = "") -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    headers, body = _table(rows)
    styles = getSampleStyleSheet()
    small = styles["BodyText"].clone("small", fontSize=7, leading=8)
    out = io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=landscape(A4), leftMargin=24, rightMargin=24, topMargin=28, bottomMargin=24, title=title)
    table = Table([[Paragraph(h, small) for h in headers]] + [[str(c) for c in line] for line in body], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E1EAF5")), ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#94A3B8")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
    ]))
    story = [Paragraph(title, styles["Title"])]
    if subtitle:
        story.append(Paragraph(subtitle, styles["BodyText"]))
    story += [Spacer(1, 10), table if body else Paragraph("No data in this period.", styles["BodyText"])]
    doc.build(story)
    return out.getvalue()


# ---------------------------------------------------------------- encrypted backups
class BackupError(Exception):
    pass


def new_backup_key() -> str:
    from cryptography.fernet import Fernet
    return Fernet.generate_key().decode()


def encrypt_backup(data: bytes, key: str) -> tuple[bytes, str]:
    """Return (ciphertext, sha256 of the ciphertext). Fernet = AES-128-CBC + HMAC-SHA256, authenticated."""
    from cryptography.fernet import Fernet
    try:
        token = Fernet(key.encode()).encrypt(data)
    except (ValueError, TypeError) as exc:
        raise BackupError("BACKUP_KEY is not a valid Fernet key") from exc
    return token, hashlib.sha256(token).hexdigest()


def decrypt_backup(token: bytes, key: str, expected_sha256: str | None = None) -> bytes:
    from cryptography.fernet import Fernet, InvalidToken
    if expected_sha256 and hashlib.sha256(token).hexdigest() != expected_sha256:
        raise BackupError("Checksum mismatch: the backup file is corrupted or was modified")
    try:
        return Fernet(key.encode()).decrypt(token)
    except InvalidToken as exc:
        raise BackupError("Cannot decrypt: wrong key or damaged file") from exc
    except (ValueError, TypeError) as exc:
        raise BackupError("BACKUP_KEY is not a valid Fernet key") from exc
