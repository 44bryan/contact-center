"""Several numbers and emails per patient, and importing patients without ever saving one number twice."""
import io

from tests.test_api import API, admin, client  # noqa: F401


def up(client, admin, name, data, commit):  # noqa: F811
    return client.post(f"{API}/contacts/import", headers=admin, data={"commit": "true" if commit else "false"}, files={"file": (name, io.BytesIO(data))})


CSV = ("Nom;Téléphone;Téléphone 2;Email;Langue;Tags\n"
       "Awa Mbarga;677 11 22 33;+237 699 00 11 22;awa@example.org;Français;vip\n"
       "Paul Etoa;00237655443322;;paul@example.org;en;\n"
       "Awa Doublon;+237677112233;;;fr;\n"          # same number as Awa: must not create a second person
       "X;123;;;;\n"                                 # short name, bad phone
       "Sans Telephone;;;;;\n").encode()


def test_import_preview_then_commit_and_no_duplicates(client, admin):  # noqa: F811
    pre = up(client, admin, "p.csv", CSV, False).json()
    assert pre["dry_run"] and pre["created"] == 2 and pre["updated"] == 0 and pre["skipped"] == 3, pre
    assert client.get(f"{API}/contacts?q=Awa", headers=admin).json()["items"] == []  # preview saved nothing
    done = up(client, admin, "p.csv", CSV, True).json()
    assert done["created"] == 2 and done["skipped"] == 3, done
    awa = client.get(f"{API}/contacts?q=Awa", headers=admin).json()["items"]
    assert len(awa) == 1 and awa[0]["phone"] == "+237677112233" and awa[0]["consent_status"] == "unknown"
    pts = client.get(f"{API}/contacts/{awa[0]['id']}/points", headers=admin).json()
    assert [p["value"] for p in pts["items"]] == ["+237699001122"]
    again = up(client, admin, "p.csv", CSV, True).json()  # importing the same file twice creates nobody
    assert again["created"] == 0
    assert up(client, admin, "x.pdf", b"x", False).status_code == 422


def test_points_rules(client, admin):  # noqa: F811
    a = client.post(f"{API}/contacts", headers=admin, json={"display_name": "Marie Nkou", "phone": "+237670000001"}).json()
    b = client.post(f"{API}/contacts", headers=admin, json={"display_name": "Jean Fouda", "phone": "+237670000002"}).json()
    r = client.post(f"{API}/contacts/{a['id']}/points", headers=admin, json={"kind": "phone", "value": "670000003", "label": "work"})
    assert r.status_code == 201 and r.json()["value"] == "+237670000003"
    # a number already used by anyone is refused, as main or extra number
    assert client.post(f"{API}/contacts/{b['id']}/points", headers=admin, json={"kind": "phone", "value": "+237670000003"}).status_code == 409
    assert client.post(f"{API}/contacts/{b['id']}/points", headers=admin, json={"kind": "phone", "value": "+237670000001"}).status_code == 409
    assert client.patch(f"{API}/contacts/{b['id']}", headers=admin, json={"phone": "+237670000003"}).status_code == 409
    assert client.post(f"{API}/contacts", headers=admin, json={"display_name": "Copie", "phone": "+237670000003"}).status_code == 409
    e = client.post(f"{API}/contacts/{a['id']}/points", headers=admin, json={"kind": "email", "value": "M.Nkou@Example.org"})
    assert e.status_code == 201 and e.json()["value"] == "m.nkou@example.org"
    assert client.post(f"{API}/contacts/{a['id']}/points", headers=admin, json={"kind": "email", "value": "m.nkou@example.org"}).status_code == 409
    sw = client.post(f"{API}/contacts/{a['id']}/points/{r.json()['id']}/primary", headers=admin).json()
    assert sw["phone"] == "+237670000003" and [p["value"] for p in sw["items"] if p["kind"] == "phone"] == ["+237670000001"]
    # a message from the extra number reaches the same patient
    from app.db.session import SessionLocal
    from app.services.conversation import get_or_create_contact
    with SessionLocal() as db:
        assert get_or_create_contact(db, "237670000001", "", False).id == a["id"]
    gone = [p for p in sw["items"] if p["kind"] == "phone"][0]["id"]
    assert client.delete(f"{API}/contacts/{a['id']}/points/{gone}", headers=admin).status_code == 200
