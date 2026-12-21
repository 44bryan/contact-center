"""The records connector layer: retries, circuit breaker, and the assistant handing over when records are down."""
import pytest

from tests.test_api import API, admin, client  # noqa: F401  (also sets the test environment)


class Flaky:
    def __init__(self, fail):
        self.fail, self.calls = fail, 0

    def _run(self):
        self.calls += 1
        if self.calls <= self.fail:
            raise TimeoutError
        return "ok"

    def get_departments(self):
        return self._run()

    def book_appointment(self):
        return self._run()

    def raw_query(self):
        return "never"


def test_reads_are_retried_writes_are_not_and_the_breaker_opens_then_recovers():
    from app.services.ehr import CircuitBreaker, EhrUnavailable, Guarded

    now = [0.0]
    breaker = CircuitBreaker(failures=2, reset_after=30, clock=lambda: now[0])
    assert Guarded(Flaky(2), breaker).get_departments() == "ok"
    system = Flaky(99)
    guarded = Guarded(system, breaker)
    for _ in range(2):
        with pytest.raises(EhrUnavailable):
            guarded.book_appointment()
    assert system.calls == 2 and breaker.state == "open"
    with pytest.raises(EhrUnavailable):
        guarded.get_departments()
    assert system.calls == 2  # not called while open
    now[0] = 31
    assert breaker.state == "half_open" and Guarded(Flaky(0), breaker).get_departments() == "ok" and breaker.state == "closed"
    with pytest.raises(AttributeError):
        guarded.raw_query


def test_an_outage_hands_the_patient_to_staff(client, admin, monkeypatch):  # noqa: F811
    from app.core.config import get_settings
    from app.services import ehr

    monkeypatch.setattr(get_settings(), "ehr_connector", "mock_ehr")
    monkeypatch.setattr(ehr.MockEhrBackend, "down", True)
    monkeypatch.setattr(ehr, "breaker", ehr.CircuitBreaker())
    r = client.post(f"{API}/simulator/inbound", headers=admin,
                    json={"phone": "+237688555001", "text": "How much is a consultation?"})
    assert r.status_code == 200, r.text
    assert r.json()["escalated"] is True and r.json()["escalation_reason"] == "failed_integration"
