"""Unit tests for the checkpoint-2 core: rescheduling, surveys, automation, TOTP, reports, backups, voice."""
from __future__ import annotations

import io
from datetime import date, datetime, timedelta

import pytest

from app.ai.intent import classify_intent
from app.channels.voice import MockSpeechToText, MockTextToSpeech, dtmf_to_text, to_speech
from app.core.automation import (SlidingWindowLimiter, consent_command, due_reminders, new_totp_secret, totp_code,
                                 totp_uri, verify_totp)
from app.core.reports import (BackupError, aggregate, bucket_key, decrypt_backup, encrypt_backup, new_backup_key, to_csv,
                              to_pdf, to_xlsx)
from tests.test_core import TODAY, Chat, make


# ---------------------------------------------------------------- rescheduling
@pytest.mark.parametrize("text", ["I need to reschedule my appointment", "can I move my appointment to monday",
                                  "je voudrais reporter mon rendez-vous", "changer mon rdv"])
def test_reschedule_intent(text):
    assert classify_intent(text) == "appointment_reschedule"


def _booked_chat():
    backend, ident, orch = make()
    c = Chat(orch)
    c.say("book retina appointment"); c.say("1"); c.say("Amina Test"); c.say("yes")
    return backend, ident, c


def test_reschedule_requires_identity_then_moves_and_verifies():
    backend, ident, c = _booked_chat()
    r = c.say("I need to reschedule my appointment")
    assert "6-digit code" in r.reply and backend.appointments["APT-0001"]["slot_id"] == "s1"
    r = c.say(ident.last_code)
    assert "New times available for appointment APT-0001" in r.reply and "1. Sun 29/11/2026" in r.reply  # s1 is taken
    r = c.say("2")
    assert "Move appointment APT-0001" in r.reply and backend.appointments["APT-0001"]["slot_id"] == "s1"
    r = c.say("yes")
    assert "appointment_rescheduled" in r.flags and "30/11/2026" in r.reply
    assert backend.appointments["APT-0001"]["slot_id"] == "s3"
    assert backend.slots["s1"]["booked"] == 0 and backend.slots["s3"]["booked"] == 1
    assert [t["tool"] for t in r.tool_calls][-2:] == ["reschedule_appointment", "get_appointment"]


def test_reschedule_declined_keeps_original():
    backend, ident, c = _booked_chat()
    c.say("reschedule my appointment"); c.say(ident.last_code); c.say("1")
    assert "nothing was changed" in c.say("no").reply and backend.appointments["APT-0001"]["slot_id"] == "s1"


def test_reschedule_slot_taken_reoffers_and_keeps_original():
    backend, ident, c = _booked_chat()
    c.say("reschedule my appointment"); c.say(ident.last_code); c.say("1")
    backend.slots["s2"]["booked"] = 1
    r = c.say("yes")
    assert "just been taken" in r.reply and backend.appointments["APT-0001"]["slot_id"] == "s1" and r.state["flow"]["step"] == "slot"


def test_reschedule_integration_failure_never_confirms():
    backend, ident, c = _booked_chat()
    c.say("reschedule my appointment"); c.say(ident.last_code); c.say("1")
    backend.fail = True
    r = c.say("yes")
    assert r.escalate and r.escalation_reason == "failed_integration" and "Done" not in r.reply


def test_reschedule_without_appointments():
    backend, ident, orch = make()
    c = Chat(orch)
    c.say("reschedule my appointment")
    assert "can't find any upcoming appointment" in c.say(ident.last_code).reply


# ---------------------------------------------------------------- survey
def test_survey_rating_is_captured_once():
    _, _, orch = make()
    c = Chat(orch)
    c.say("hello")
    c.state["survey_pending"] = True
    r = c.say("4")
    assert r.survey_rating == 4 and r.intent == "survey" and "survey_pending" not in r.state
    assert c.say("4").survey_rating is None


def test_survey_pending_does_not_block_a_real_question():
    _, _, orch = make()
    c = Chat(orch)
    c.state["survey_pending"] = True
    r = c.say("What are your opening hours?")
    assert r.survey_rating is None and "7:30" in r.reply and "survey_pending" not in r.state


# ---------------------------------------------------------------- consent / reminders / limiter
def test_consent_commands():
    assert consent_command("STOP") == "opt_out" and consent_command("Arrêt") == "opt_out" and consent_command("stop.") == "opt_out"
    assert consent_command("START") == "opt_in"
    assert consent_command("please stop sending me the wrong price") is None and consent_command("hello") is None


def test_due_reminders():
    now = datetime(2026, 11, 27, 9, 0)
    appts = [
        {"ref": "A", "status": "booked", "start_at": now + timedelta(hours=20)},   # inside 24h window
        {"ref": "B", "status": "booked", "start_at": now + timedelta(hours=1)},    # inside 2h window
        {"ref": "C", "status": "booked", "start_at": now + timedelta(hours=40)},   # too early
        {"ref": "D", "status": "cancelled", "start_at": now + timedelta(hours=3)},
        {"ref": "E", "status": "booked", "start_at": now - timedelta(hours=1)},    # already started
    ]
    assert [(a["ref"], h) for a, h in due_reminders(appts, now, [24, 2], set())] == [("A", 24), ("B", 2)]
    assert [(a["ref"], h) for a, h in due_reminders(appts, now, [24, 2], {("A", 24), ("B", 2)})] == []
    # B already got its 24h reminder yesterday; the 2h one is still due today
    assert [(a["ref"], h) for a, h in due_reminders(appts, now, [24, 2], {("A", 24), ("B", 24)})] == [("B", 2)]
    assert due_reminders(appts, now, [], set()) == []


def test_rate_limiter():
    lim = SlidingWindowLimiter(3, 60)
    assert [lim.allow("a", t) for t in (0, 1, 2, 3)] == [True, True, True, False]
    assert lim.allow("b", 3) and lim.allow("a", 62)


# ---------------------------------------------------------------- TOTP
def test_totp_matches_rfc6238_vector():
    secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"  # base32 of "12345678901234567890"
    assert totp_code(secret, at=59, digits=8) == "94287082"
    assert totp_code(secret, at=59) == "287082"
    assert verify_totp(secret, "287082", at=59) and verify_totp(secret, "287 082", at=80)  # next step, within drift
    assert not verify_totp(secret, "287082", at=59 + 120) and not verify_totp(secret, "abc", at=59)
    assert not verify_totp("not base32 !!", "123456")


def test_totp_secret_and_uri():
    s = new_totp_secret()
    assert len(s) == 32 and verify_totp(s, totp_code(s))
    assert totp_uri(s, "a@b.org", "MICEI CC").startswith("otpauth://totp/MICEI%20CC:a%40b.org?secret=" + s)


# ---------------------------------------------------------------- reports
def test_bucket_keys():
    d = date(2026, 11, 27)
    assert (bucket_key(d, "daily"), bucket_key(d, "weekly"), bucket_key(d, "monthly"), bucket_key(d, "annual")) == (
        "2026-11-27", "2026-W48", "2026-11", "2026")
    with pytest.raises(ValueError):
        bucket_key(d, "hourly")


EVENTS = [
    (date(2026, 11, 26), "conversations", 1), (date(2026, 11, 27), "conversations", 1), (date(2026, 11, 27), "conversations", 1),
    (date(2026, 11, 27), "escalated", 1), (date(2026, 11, 27), "survey_responses", 1), (date(2026, 11, 27), "survey_score", 4),
    (date(2026, 11, 27), "survey_responses", 1), (date(2026, 11, 27), "survey_score", 5), (date(2026, 12, 1), "est_ai_cost_usd", 0.01234),
]


def test_aggregate_sums_and_averages():
    daily = aggregate(EVENTS, "daily")
    assert [r["period"] for r in daily] == ["2026-11-26", "2026-11-27", "2026-12-01"]
    assert daily[1]["conversations"] == 2 and daily[1]["escalated"] == 1 and daily[1]["avg_satisfaction"] == 4.5
    assert daily[0]["avg_satisfaction"] is None and daily[2]["est_ai_cost_usd"] == 0.0123
    monthly = aggregate(EVENTS, "monthly")
    assert [(r["period"], r["conversations"]) for r in monthly] == [("2026-11", 3), ("2026-12", 0)]
    assert aggregate([], "daily") == []


def test_exports_are_real_files():
    rows = aggregate(EVENTS, "daily")
    csv_text = to_csv(rows).decode("utf-8-sig")
    assert csv_text.splitlines()[0].startswith("Period,Conversations") and "2026-11-27,2,0,1" in csv_text
    from openpyxl import load_workbook
    ws = load_workbook(io.BytesIO(to_xlsx(rows, "Test report"))).active
    assert ws["A1"].value == "Test report" and ws["A4"].value == "2026-11-26" and ws["B5"].value == 2
    pdf = to_pdf(rows, "Test report", "synthetic")
    assert pdf.startswith(b"%PDF") and len(pdf) > 1500
    assert to_pdf([], "Empty").startswith(b"%PDF")


# ---------------------------------------------------------------- backups
def test_backup_roundtrip_and_tamper_detection():
    key = new_backup_key()
    data = b'{"tables": {"users": []}}' * 100
    token, digest = encrypt_backup(data, key)
    assert data not in token and decrypt_backup(token, key, digest) == data
    with pytest.raises(BackupError):
        decrypt_backup(token[:-3] + b"abc", key, digest)          # checksum mismatch
    with pytest.raises(BackupError):
        decrypt_backup(token[:-3] + b"abc", key)                  # authentication failure
    with pytest.raises(BackupError):
        decrypt_backup(token, new_backup_key(), digest)            # wrong key
    with pytest.raises(BackupError):
        encrypt_backup(data, "not-a-key")


# ---------------------------------------------------------------- voice
def test_speech_formatting():
    chat = "Available appointments for Retina:\n1. Sat 28/11/2026 at 09:00 — Dr Demo — Standard\n2. Sun 29/11/2026 at 09:00\nReply with the number."
    spoken = to_speech(chat)
    assert "Option 1: Sat 28/11 at 09:00, Dr Demo, Standard." in spoken and "\n" not in spoken and "2026" not in spoken
    assert to_speech("Prices:\n• General consultation: 10 000 FCFA") == "Prices: General consultation: 10 000 FCFA"
    assert dtmf_to_text("1#") == "1" and dtmf_to_text("12 34*56") == "123456"
    assert MockSpeechToText().transcribe("bonjour".encode()) == "bonjour"
    assert MockTextToSpeech().synthesize("a\nb", "en") == b"a. b"


def test_voice_turn_uses_the_same_engine():
    _, _, orch = make()
    r = Chat(orch).say(MockSpeechToText().transcribe(b"What are your opening hours?"))
    assert "7:30" in to_speech(r.reply) and TODAY.year == 2026


def test_restore_rehearsal_matches_the_backup_and_leaves_live_data_alone(tmp_path, monkeypatch):
    from app.core.config import get_settings
    from app.db.models import BackupRecord
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.db.models import AppSetting, Base
    from app.services import automation as auto
    s = get_settings()
    eng = create_engine(f"sqlite:///{tmp_path / 'live.db'}")
    Base.metadata.create_all(eng)
    SessionLocal = sessionmaker(eng)
    monkeypatch.setattr(s, "backup_key", new_backup_key())
    monkeypatch.setattr(s, "backup_dir", str(tmp_path))
    with SessionLocal() as db:
        db.add(AppSetting(key="probe", value="1"))
        db.commit()
        rec = auto.create_backup(db, None)
        result = auto.rehearse_restore(db, rec)
        assert result["ok"] and result["rows"] > 0 and result["mismatched_tables"] == []
        assert rec.status == "verified" and "restore rehearsal ok" in rec.detail
        # a damaged file is refused, not half-restored
        path = tmp_path / rec.filename
        path.write_bytes(path.read_bytes()[:-5] + b"xxxxx")
        bad = auto.rehearse_restore(db, rec)
        assert bad["ok"] is False and rec.status == "failed"
        db.delete(rec)
        db.commit()


def test_restore_refuses_a_target_that_already_has_data():
    import json
    import pytest
    from sqlalchemy import create_engine
    from app.services import automation as auto
    from app.core.reports import BackupError
    eng = create_engine("sqlite://")
    payload = json.dumps({"format": "micei-backup-1", "tables": {}}).encode()
    auto.restore_into(eng, payload)
    from app.db.models import AppSetting
    with eng.begin() as c:
        c.execute(AppSetting.__table__.insert(), [{"key": "x", "value": "1"}])
    with pytest.raises(BackupError):
        auto.restore_into(eng, payload)


def test_restore_replaces_current_data_and_rolls_back_on_failure(tmp_path, monkeypatch):
    import json
    import pytest
    from sqlalchemy import create_engine, select
    from sqlalchemy.orm import sessionmaker
    from app.core.config import get_settings
    from app.db.models import AppSetting, Base
    from app.services import automation as auto
    s = get_settings()
    monkeypatch.setattr(s, "backup_key", new_backup_key())
    monkeypatch.setattr(s, "backup_dir", str(tmp_path))
    eng = create_engine(f"sqlite:///{tmp_path / 'live.db'}")
    Base.metadata.create_all(eng)
    Session = sessionmaker(eng)
    with Session() as db:
        db.add(AppSetting(key="keep", value={"v": 1}))
        db.commit()
        rec = auto.create_backup(db, None)
        fname, digest = rec.filename, rec.sha256
        db.add(AppSetting(key="added-after-backup", value={"v": 2}))
        db.commit()
    payload = auto.decrypt_backup((tmp_path / fname).read_bytes(), s.backup_key, digest)
    counts = auto.restore_live(eng, payload)
    assert counts["app_settings"] == 1
    with Session() as db:
        assert [r.key for r in db.scalars(select(AppSetting))] == ["keep"]   # the later change is gone
    # a broken backup must leave the current data exactly as it was
    broken = json.loads(payload)
    broken["tables"]["app_settings"] = [{"key": "dup", "value": {}}, {"key": "dup", "value": {}}]
    with pytest.raises(Exception):
        auto.restore_live(eng, json.dumps(broken).encode())
    with Session() as db:
        assert [r.key for r in db.scalars(select(AppSetting))] == ["keep"]
