"""In controlled mode patients' messages go to staff, but the Playground and listed staff test phones get the full assistant."""
from tests.test_api import API, admin, client  # noqa: F401


def test_controlled_mode_patients_to_staff_playground_and_test_phone_get_ai(client, admin, monkeypatch):  # noqa: F811
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "app_mode", "sandbox")
    monkeypatch.setenv("PILOT_MODE", "true")  # the controlled pilot: a person answers real patients
    monkeypatch.setenv("PILOT_AI_TEST_PHONES", "+237677500002")
    patient = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": "+237677500001", "name": "Real Patient Sim", "text": "What are your opening hours?"}).json()
    assert patient.get("escalated") is True and patient["escalation_reason"] == "pilot_human_review" and patient["reply"] is None
    tester = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": "+237677500002", "name": "Staff Test Phone", "text": "What are your opening hours?"}).json()
    assert tester["handled_by"] == "ai" and tester["reply"], tester
    # an emergency from a test phone still goes to a person
    emergency = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": "+237677500002", "name": "Staff Test Phone", "text": "I suddenly lost vision in my eye"}).json()
    assert emergency.get("escalated") is True


def test_playground_answers_in_controlled_mode(client, admin, monkeypatch):  # noqa: F811
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "app_mode", "sandbox")
    monkeypatch.setenv("PILOT_MODE", "true")
    r = client.post(f"{API}/ai/playground", headers=admin, json={"text": "What are your opening hours?", "session": "t1"}).json()
    assert r["handled_by"] == "ai" and r["reply"], r
