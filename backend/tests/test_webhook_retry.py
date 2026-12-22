"""A failure after the duplicate marker is saved must not turn the provider's retry into a silently dropped message."""
from tests.test_api import API, admin, client  # noqa: F401


def test_a_failed_inbound_can_be_retried(client, admin):  # noqa: F811
    from sqlalchemy import select
    from app.db.models import WebhookEvent
    from app.db.session import SessionLocal
    from app.services import conversation as svc
    real = svc.get_or_create_contact
    calls = {"n": 0}

    def boom(*a, **k):
        calls["n"] += 1
        raise RuntimeError("database went away")
    svc.get_or_create_contact = boom
    try:
        with SessionLocal() as db:
            try:
                svc.handle_inbound(db, channel="whatsapp", sender="+237677990001", text="hello retry", external_id="wamid.RETRY1", synthetic=True)
                assert False, "should have raised"
            except RuntimeError:
                pass
            assert db.scalar(select(WebhookEvent).where(WebhookEvent.external_id == "wamid.RETRY1")) is None  # marker removed
    finally:
        svc.get_or_create_contact = real
    with SessionLocal() as db:
        out = svc.handle_inbound(db, channel="whatsapp", sender="+237677990001", text="hello retry", external_id="wamid.RETRY1", synthetic=True)
        assert not out.get("duplicate")  # the retry is processed
        again = svc.handle_inbound(db, channel="whatsapp", sender="+237677990001", text="hello retry", external_id="wamid.RETRY1", synthetic=True)
        assert again.get("duplicate") is True  # a real duplicate is still ignored
