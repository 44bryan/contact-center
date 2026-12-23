"""Shared by tests that need a bulk message through the two-person approval. The creator is the test admin; an Administrative Director approves."""
from tests.test_api import API, make_user

_cache: dict = {}


def director(client, admin):
    if "h" not in _cache:
        _cache["h"] = make_user(client, admin, "Administrative Director", "director@approvals.test")
    return _cache["h"]


def approve(client, admin, base, item_id):
    """submit (as the creator), then review and approve (as someone else). `base` is e.g. /campaigns."""
    d = director(client, admin)
    for who, step in ((admin, "submit"), (d, "review"), (d, "approve")):
        r = client.post(f"{API}{base}/{item_id}/{step}", headers=who, json={} if step != "submit" else None)
        assert r.status_code == 200, (step, r.status_code, r.text)
