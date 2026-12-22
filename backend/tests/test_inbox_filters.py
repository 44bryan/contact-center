"""Inbox filters and search."""
import pytest

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)
from tests.test_workspace import new_conversation, route  # noqa: F401

@pytest.fixture(scope="module")
def team(client, admin):  # noqa: F811
    h = {name: make_user(client, admin, role, f"{name}@filters.test") for name, role in (
        ("one", "Contact Centre Agent"), ("two", "Contact Centre Agent"), ("viewer", "Auditor"))}
    return h, {name: client.get(f"{API}/auth/me", headers=head).json()["id"] for name, head in h.items()}



def ids_of(client, head, **params):  # noqa: F811
    r = client.get(f"{API}/conversations", params={"limit": 100, **params}, headers=head)
    assert r.status_code == 200, r.text
    return {c["id"] for c in r.json()["items"]}


def test_every_filter_narrows_the_list(client, admin, team):  # noqa: F811
    h, ids = team
    a = new_conversation(client, admin, "+237699100001", "Marker alpha lens question")
    b = new_conversation(client, admin, "+237699100002", "Marker beta glasses question")
    route(client, h["one"], b, user_id=ids["one"], priority="urgent")
    assert b in ids_of(client, h["one"], assigned="me") and a not in ids_of(client, h["one"], assigned="me")
    assert b in ids_of(client, admin, assigned=ids["one"]) and a not in ids_of(client, admin, assigned=ids["one"])
    assert b not in ids_of(client, admin, assigned="none")
    assert b in ids_of(client, admin, priority="urgent") and a not in ids_of(client, admin, priority="urgent")
    assert b in ids_of(client, admin, control="human") and b not in ids_of(client, admin, control="ai")
    assert ids_of(client, admin, unread=True) <= ids_of(client, admin)
    assert a in ids_of(client, admin, handover=True) or a in ids_of(client, admin, control="ai")


def test_message_text_search_is_opt_in(client, admin, team):  # noqa: F811
    a = new_conversation(client, admin, "+237699100011", "Zebracode lens question")
    assert a not in ids_of(client, admin, q="zebracode")
    assert a in ids_of(client, admin, q="zebracode", in_messages=True)
    assert a not in ids_of(client, admin, q="neverwritten", in_messages=True)


def test_tag_filter_and_bad_values(client, admin, team):  # noqa: F811
    a = new_conversation(client, admin, "+237699100021")
    client.post(f"{API}/conversations/{a}/tags", headers=admin, json={"tag": "Billing"})
    assert a in ids_of(client, admin, tag="billing")
    assert client.get(f"{API}/conversations", params={"priority": "bogus"}, headers=admin).status_code == 422
    assert client.get(f"{API}/conversations", params={"control": "robot"}, headers=admin).status_code == 422
    assert client.get(f"{API}/conversations", params={"assigned": "x" * 41}, headers=admin).status_code == 422
