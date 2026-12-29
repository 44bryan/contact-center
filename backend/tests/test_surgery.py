"""Surgery status: staff keep it, the patient gets it only with the EHR number and date of birth, changes queue an update for staff to send."""
from tests.test_api import API, admin, client  # noqa: F401

PHONE = "+237677800001"


def _case(client, admin, contact_id, **kw):  # noqa: F811
    body = {"ehr_number": "EHR 7001", "date_of_birth": "1985-03-14", "patient_name": "Joseph Mbarga", "contact_id": contact_id,
            "procedure": "Cataract surgery", "status": "assessment", "patient_note": "Come fasting, bring your ID card.", "staff_note": "PRIVATE staff only"}
    return client.post(f"{API}/surgery/cases", headers=admin, json={**body, **kw})


def test_status_release_checks_updates_and_lockout(client, admin):  # noqa: F811
    first = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": PHONE, "name": "Surgery Sim", "text": "Hello"}).json()
    cid = client.get(f"{API}/conversations/{first['conversation_id']}", headers=admin).json()["contact"]["id"]
    made = _case(client, admin, cid)
    assert made.status_code == 201, made.text
    case = made.json()
    say = lambda t: client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": PHONE, "name": "Surgery Sim", "text": t}).json()  # noqa: E731
    assert "EHR number" in say("I want an update on my surgery")["reply"]
    say("ehr7001")
    ok = say("14/03/1985")["reply"]
    assert "Cataract surgery" in ok and "fasting" in ok and "PRIVATE" not in ok  # staff notes never reach the patient
    # a change of stage or date queues an update for staff
    upd = client.put(f"{API}/surgery/cases/{case['id']}", headers=admin, json={"ehr_number": "EHR7001", "date_of_birth": "1985-03-14", "patient_name": "Joseph Mbarga", "contact_id": cid,
                                                                             "procedure": "Cataract surgery", "status": "scheduled", "scheduled_at": "2027-01-12T08:30:00", "patient_note": "Come fasting."})
    assert upd.status_code == 200 and upd.json()["notice_created"] is True
    notices = client.get(f"{API}/updates", headers=admin).json()["items"]
    mine = [n for n in notices if n["entity_id"] == case["id"]]
    assert mine and "12/01/2027" in mine[0]["text_en"] and "Reply STATUS" in mine[0]["text_en"]
    # the chat shows the new date after the checks
    say("status of my surgery"); say("EHR7001")
    assert "12/01/2027" in say("14/03/1985")["reply"]
    assert client.post(f"{API}/updates/{mine[0]['id']}/decide", headers=admin, json={"status": "dismissed"}).status_code == 200
    assert all(n["id"] != mine[0]["id"] for n in client.get(f"{API}/updates", headers=admin).json()["items"])
    # three wrong tries lock it
    for _ in range(3):
        say("status of my surgery"); say("EHR0000"); r = say("01/01/2000")
    assert r["escalated"] and r["escalation_reason"] == "status_check_locked"


def test_import_and_validation(client, admin):  # noqa: F811
    assert _case(client, admin, None, date_of_birth="2999-01-01").status_code == 422
    assert _case(client, admin, None, status="nonsense").status_code == 422
    csv = "EHR number,Name,Date of birth,Procedure,Status\nEHR8001,Ana Test,12/05/1990,Glaucoma surgery,scheduled\nEHR8002,,01/01/1980,Cataract,enquiry\n".encode()
    r = client.post(f"{API}/surgery/import", headers=admin, files={"file": ("cases.csv", csv, "text/csv")}, data={"commit": "false"}).json()
    assert r["created"] == 1 and r["skipped"] == 1 and r["dry_run"] is True
    done = client.post(f"{API}/surgery/import", headers=admin, files={"file": ("cases.csv", csv, "text/csv")}, data={"commit": "true"}).json()
    assert done["created"] == 1
    again = client.post(f"{API}/surgery/import", headers=admin, files={"file": ("cases.csv", csv, "text/csv")}, data={"commit": "true"}).json()
    assert again["created"] == 0 and again["updated"] == 1  # a second upload updates, never duplicates
