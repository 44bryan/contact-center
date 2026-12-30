"""The hospital's own hours, prices and booking details replace the example ones, once."""
from tests.test_api import API, admin, client  # noqa: F401


def test_facts_applied_once_and_replace_examples(client, admin):  # noqa: F811
    from sqlalchemy import select
    from app.db.models import Document, HospitalService, ServicePrice
    from app.db.session import SessionLocal
    from app.services import hospital_facts as hf
    from app.services.common import set_setting
    with SessionLocal() as db:
        for d in db.scalars(select(Document).where(Document.source_filename == "hospital details")):
            db.delete(d)  # as on a fresh start
        set_setting(db, hf.FLAG, None)
        db.commit()
        r = hf.apply(db)
        assert r["applied"] is True and r["documents"] == 6  # hours, booking, surgery preparation (location is added separately)
        docs = {d.title: d for d in db.scalars(select(Document).where(Document.source_filename == "hospital details"))}
        assert docs["Opening hours"].status == "published" and "Monday to Friday from 7:30 to 15:30" in docs["Opening hours"].content and "Saturday from 7:30 to 12:00" in docs["Opening hours"].content
        assert docs["Preparing for eye surgery"].status == "draft"  # clinical wording: a clinician approves it first
        assert not any(d.status != "archived" and "16:00" in d.content for d in db.scalars(select(Document)))
        svc = db.scalar(select(HospitalService).where(HospitalService.name_en == "General eye consultation"))
        if svc is not None:
            live = {p.category: p.amount_xaf for p in svc.prices if p.status == "approved"}
            assert live == {"Standard": 5000, "Fast Track/Express": 20000, "VIP": 50000}
        assert hf.apply(db)["applied"] is False  # only once


def test_older_hours_text_is_replaced(client, admin):  # noqa: F811
    from sqlalchemy import select
    from app.db.models import Document
    from app.db.session import SessionLocal
    from app.services import hospital_facts as hf
    from app.services.common import set_setting
    from app.services.hospital import checksum
    with SessionLocal() as db:
        for d in db.scalars(select(Document).where(Document.source_filename == "hospital details", Document.category == "Opening hours")):
            d.status = "archived"
        old = "The hospital is open from 7:30 to 15:30."
        db.add(Document(title="Opening hours", category="Opening hours", language="en", content=old, checksum=checksum(old), status="published", source_filename="hospital details"))
        set_setting(db, "hospital_hours_v2", None)
        db.commit()
        hf.apply(db)
        live = [d.content for d in db.scalars(select(Document).where(Document.category == "Opening hours", Document.language == "en", Document.status == "published"))]
        assert any("Saturday from 7:30 to 12:00" in c for c in live) and old not in live
