"""The optical shop, glasses questions answered by the AI, surgery admission enquiries, and a booking by the AI showing in Appointments."""
from tests.test_api import API, admin, client  # noqa: F401

PHONE = "+237677700001"


def say(client, admin, text, name="Glasses Sim"):  # noqa: F811
    return client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": PHONE, "name": name, "text": text}).json()


def test_glasses_orders_and_the_ai_answer(client, admin):  # noqa: F811
    first = say(client, admin, "Hello")
    conv = client.get(f"{API}/conversations/{first['conversation_id']}", headers=admin).json()
    cid = conv["contact"]["id"]
    assert "I cannot see any glasses order" in say(client, admin, "Are my glasses ready?")["reply"]
    o = client.post(f"{API}/optical/orders", headers=admin, json={"contact_id": cid, "patient_name": "Mikarla Eva", "description": "Child glasses"})
    assert o.status_code == 201, o.text
    order = o.json()
    assert "not ready yet" in say(client, admin, "Are the glasses of Mikarla ready?")["reply"]
    assert client.post(f"{API}/optical/orders/{order['id']}/status", headers=admin, json={"status": "nonsense"}).status_code == 422
    assert client.post(f"{API}/optical/orders/{order['id']}/notify", headers=admin).status_code == 409  # not ready yet
    client.post(f"{API}/optical/orders/{order['id']}/status", headers=admin, json={"status": "ready"})
    ready = say(client, admin, "Je voudrais savoir si les lunettes de ma fille sont prêtes")["reply"]
    assert "Mikarla" in ready and order["ref"] in ready
    assert order["ref"] in [x["ref"] for x in client.get(f"{API}/optical/orders?status=ready", headers=admin).json()["items"]]
    client.post(f"{API}/optical/orders/{order['id']}/status", headers=admin, json={"status": "collected"})
    assert "I cannot see any glasses order" in say(client, admin, "Are my glasses ready?")["reply"]  # collected orders are no longer open


def test_admission_enquiry_makes_a_ticket_and_a_booking_shows_in_appointments(client, admin):  # noqa: F811
    phone = "+237677700002"
    s = lambda t: client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": phone, "name": "Admission Sim", "text": t}).json()  # noqa: E731
    assert "full name" in s("I want to book my father's cataract surgery")["reply"] or "nom complet" in s("x")["reply"]
    s("Joseph Mbarga")
    done = s("next month")
    assert done["escalated"] and done["escalation_reason"] == "admission_inquiry"
    tickets = client.get(f"{API}/tickets?limit=50", headers=admin).json()
    items = tickets.get("items", tickets)
    assert any("Surgery / admission inquiry" in (t.get("description") or "") and "Joseph Mbarga" in t["description"] for t in items)


def test_an_appointment_booked_by_the_ai_is_in_the_appointments_list(client, admin):  # noqa: F811
    phone = "+237677700003"
    s = lambda t: client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": phone, "name": "Booking Sim", "text": t}).json()  # noqa: E731
    s("Bonjour"); s("Je voudrais prendre rendez-vous"); s("Général"); s("1"); s("Virginia Elandi")
    done = s("Oui")
    assert "APT-" in (done["reply"] or ""), done
    ref = done["reply"].split("APT-")[1][:6]
    listed = client.get(f"{API}/appointments?status=booked&limit=200", headers=admin).json()["items"]
    row = [a for a in listed if a["ref"] == f"APT-{ref}"]
    assert row and row[0]["patient_name"] == "Virginia Elandi" and row[0]["source"] == "ai"
