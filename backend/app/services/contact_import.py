"""Import patients from a CSV or Excel file. Matching is by phone number, so one number is never saved twice.

Imported people have consent "unknown": a file is never proof that a patient agreed to be contacted.
"""
from __future__ import annotations

import csv
import io
import re
import unicodedata

from sqlalchemy.orm import Session

from app.db.models import Contact
from app.services import contact_points as cp

MAX_ROWS = 5000
MAX_BYTES = 5 * 1024 * 1024
FIELDS = {  # header words (English and French, accents removed) -> field
    "name": "name", "full name": "name", "patient": "name", "patient name": "name", "nom": "name", "nom complet": "name", "nom du patient": "name",
    "phone": "phone", "telephone": "phone", "tel": "phone", "mobile": "phone", "whatsapp": "phone", "cell": "phone", "numero": "phone", "gsm": "phone",
    "email": "email", "e-mail": "email", "mail": "email", "courriel": "email", "adresse email": "email",
    "language": "language", "langue": "language", "lang": "language",
    "tags": "tags", "tag": "tags", "etiquettes": "tags", "groupe": "tags", "group": "tags",
    "patient id": "ref", "patient ref": "ref", "reference": "ref", "ref": "ref", "dossier": "ref", "numero de dossier": "ref", "mrn": "ref",
    "notes": "notes", "note": "notes", "remarques": "notes",
}
LANG = {"en": "en", "english": "en", "anglais": "en", "fr": "fr", "french": "fr", "francais": "fr"}


def _key(h) -> str:
    s = unicodedata.normalize("NFKD", str(h or "")).encode("ascii", "ignore").decode().lower().strip()
    s = re.sub(r"[_\-]+", " ", s) if s not in ("e-mail",) else s
    return re.sub(r"\s*\d+$", "", s).strip()  # "phone 2" -> "phone"


def read_rows(filename: str, data: bytes) -> list[list]:
    if len(data) > MAX_BYTES:
        raise ValueError("The file is larger than 5 MB")
    name = (filename or "").lower()
    if name.endswith(".xlsx"):
        try:
            import zipfile
            with zipfile.ZipFile(io.BytesIO(data)) as z:  # a small file can unpack to something huge
                if sum(i.file_size for i in z.infolist()) > 40 * 1024 * 1024:
                    raise ValueError("This Excel file is too large when opened")
            from openpyxl import load_workbook
            ws = load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets[0]
            rows = [list(r) for r in ws.iter_rows(values_only=True, max_row=MAX_ROWS + 2)]
        except ValueError:
            raise
        except Exception:  # noqa: BLE001
            raise ValueError("This Excel file could not be read. Save it as .xlsx or as CSV") from None
    elif name.endswith((".csv", ".txt")):
        text = data.decode("utf-8-sig", errors="replace")
        try:
            dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        rows = [r for r in csv.reader(io.StringIO(text), dialect)][:MAX_ROWS + 2]
    else:
        raise ValueError("Use a .csv or .xlsx file")
    rows = [r for r in rows if any(str(c or "").strip() for c in r)]
    if len(rows) < 2:
        raise ValueError("The file has no rows under the header")
    if len(rows) - 1 > MAX_ROWS:
        raise ValueError(f"The file has more than {MAX_ROWS} rows. Split it in parts")
    return rows


def run(db: Session, rows: list[list], commit: bool) -> dict:
    head = [_key(h) for h in rows[0]]
    cols: dict[str, list[int]] = {}
    for i, h in enumerate(head):
        if h in FIELDS:
            cols.setdefault(FIELDS[h], []).append(i)
    if "name" not in cols or not (cols.get("phone") or cols.get("email")):
        raise ValueError("The first row must name the columns: at least Name and Phone (or Email)")
    out = {"dry_run": not commit, "total": len(rows) - 1, "created": 0, "updated": 0, "unchanged": 0, "skipped": 0, "errors": [], "columns": sorted(cols)}
    seen: set[str] = set()

    def cell(row, field):
        return [row[i] for i in cols.get(field, []) if i < len(row) and row[i] not in (None, "")]

    def err(n, why):
        out["skipped"] += 1
        if len(out["errors"]) < 100:
            out["errors"].append({"row": n, "reason": why})

    for n, row in enumerate(rows[1:], start=2):
        name = " ".join(str(x).strip() for x in cell(row, "name")).strip()
        if len(name) < 2:
            err(n, "Name is missing"); continue
        phones, bad = [], False
        for raw in (p for c in cell(row, "phone") for p in cp.split_cell(c)):
            v = cp.norm_phone(raw)
            if v is None:
                bad = True
            elif v not in phones:
                phones.append(v)
        emails = []
        for raw in (p for c in cell(row, "email") for p in cp.split_cell(c)):
            v = cp.norm_email(raw)
            if v is None:
                bad = True
            elif v not in emails:
                emails.append(v)
        if bad and not (phones or emails):
            err(n, "Phone or email is not valid"); continue
        if not (phones or emails):
            err(n, "No phone or email"); continue
        if any(p in seen for p in phones):
            err(n, "Same phone number appears twice in the file"); continue
        seen.update(phones)
        lang = LANG.get(_key(next(iter(cell(row, "language")), "")))
        tags = sorted({t.strip().lower()[:40] for c in cell(row, "tags") for t in cp.split_cell(c) if t.strip()})[:20]
        ref = str(next(iter(cell(row, "ref")), "") or "").strip()[:60] or None
        notes = " ".join(str(x).strip() for x in cell(row, "notes")).strip()[:4000]
        owners = {o for p in phones if (o := cp.owner_of_phone(db, p))}
        if len(owners) > 1:
            err(n, "These numbers belong to two different patients. Merge them first"); continue
        contact = db.get(Contact, owners.pop()) if owners else (cp.find_by_email(db, emails[0]) if emails and not phones else None)
        if contact is not None and contact.merged_into_id:
            from app.services import patients
            contact = patients.resolve(db, contact)
        if contact is not None and contact.is_synthetic:
            err(n, "This number belongs to a demonstration record"); continue
        if contact is None:
            out["created"] += 1
            if commit:
                c = Contact(display_name=name[:160], phone=phones[0] if phones else None, email=emails[0] if emails else None,
                            preferred_language=lang, patient_ref=ref, tags=tags, notes=notes)
                db.add(c); db.flush()
                for p in phones[1:]:
                    cp.add_point(db, c, "phone", p)
                for e in emails[1:]:
                    cp.add_point(db, c, "email", e)
            continue
        changed = False
        for p in phones:
            if cp.owner_of_phone(db, p) is None:
                changed = True
                if commit:
                    if contact.phone is None:
                        contact.phone = p
                    else:
                        cp.add_point(db, contact, "phone", p)
        for e in emails:
            if contact.email is None:
                changed = True
                if commit:
                    contact.email = e
            elif e != contact.email and not any(x.kind == "email" and x.value == e for x in cp.points(db, contact.id)):
                changed = True
                if commit:
                    cp.add_point(db, contact, "email", e)
        for field, value in (("preferred_language", lang), ("patient_ref", ref)):
            if value and not getattr(contact, field):
                changed = True
                if commit:
                    setattr(contact, field, value)
        if tags and set(tags) - set(contact.tags or []):
            changed = True
            if commit:
                contact.tags = sorted(set(contact.tags or []) | set(tags))[:20]
        out["updated" if changed else "unchanged"] += 1
    return out
