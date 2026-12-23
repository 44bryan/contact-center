"""Regression tests for the Phase 4 security remediation: SEC-05 (redaction), SEC-06 (archive bombs), SEC-07 (general rate limit)."""
import io
import zipfile

import pytest

from tests.test_api import API, admin, client  # noqa: F401


@pytest.mark.parametrize("text,gone", [("passport AB1234567", "AB1234567"), ("CNI no. 112233445 please", "112233445"), ("Dossier: MN-2024-0099", "MN-2024-0099"),
                                       ("assurance n° AXA-778899-Z", "AXA-778899-Z"), ("register RC/2024/00123", "RC/2024/00123")])
def test_sec05_identity_and_record_numbers_are_masked(text, gone):
    from app.ai.guardrails import redact
    assert gone not in redact(text) and "[id]" in redact(text)


def test_sec05_ordinary_clinical_text_is_left_alone():
    from app.ai.guardrails import redact
    for t in ("The OCT of 5 mm and COVID19 are fine", "Appointment on 2026-12-22 at 10:00", "Cataract surgery costs 150000 XAF"):
        assert "[id]" not in redact(t), t


def bomb(name: str, size_mb: int) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(name, b"\0" * (size_mb * 1_000_000))
    return buf.getvalue()


def test_sec06_a_decompression_bomb_is_refused_before_any_library_opens_it():
    from app.rag.extract import ExtractionError, extract_text
    data = bomb("word/document.xml", 60)
    assert len(data) < 200_000  # tiny on disk
    with pytest.raises(ExtractionError, match="decompression bomb|far more"):
        extract_text("bomb.docx", data)


def test_sec06_too_many_parts_and_non_zip_office_files_are_refused():
    from app.rag.extract import ExtractionError, extract_text
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for i in range(2100):
            z.writestr(f"p{i}.xml", "x")
    with pytest.raises(ExtractionError, match="too many"):
        extract_text("many.xlsx", buf.getvalue())
    with pytest.raises(ExtractionError, match="not a real Office|corrupted"):
        extract_text("fake.docx", b"this is not a zip file at all")


def test_sec06_the_upload_route_answers_with_a_clear_error_for_a_bomb(client, admin):  # noqa: F811
    r = client.post(f"{API}/knowledge/upload", headers=admin, files={"file": ("bomb.docx", bomb("word/document.xml", 60))}, data={"title": "bomb"})
    assert r.status_code == 422, r.text
    assert "bomb" in r.text.lower() or "unpack" in r.text.lower() or "extract" in r.text.lower() or "could not" in r.text.lower()


def test_sec07_a_person_who_makes_too_many_requests_is_slowed_down(client, admin):  # noqa: F811
    from app.core import ratelimit
    ratelimit.reset(5)
    try:
        import os
        os.environ["API_RATE_LIMIT_PER_MINUTE"] = "5"
        codes = [client.get(f"{API}/notifications", headers=admin).status_code for _ in range(8)]
        assert codes[:5] == [200] * 5 and set(codes[5:]) == {429}, codes
        r = client.get(f"{API}/notifications", headers=admin)
        assert r.status_code == 429 and r.headers["retry-after"]
        assert client.get(f"{API}/health").status_code != 429  # health checks are never limited
        other = client.get(f"{API}/notifications")  # a different caller (no token) has its own count
        assert other.status_code == 401
    finally:
        os.environ["API_RATE_LIMIT_PER_MINUTE"] = "0"
        ratelimit.reset(1)
