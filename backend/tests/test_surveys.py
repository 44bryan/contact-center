"""Custom patient surveys: staff write questions, patients answer anonymously on a public link."""
from tests.test_api import API, admin, client  # noqa: F401

BODY = {"title": "Visit feedback", "title_fr": "Avis sur la visite", "questions": [
    {"kind": "rating", "text": "How was your visit?", "required": True},
    {"kind": "yesno", "text": "Would you recommend us?"},
    {"kind": "choice", "text": "How long did you wait?", "options": [{"en": "Under 15 minutes", "fr": "Moins de 15 minutes"}, {"en": "Over 15 minutes"}]},
    {"kind": "text", "text": "Anything we should improve?"}]}


def test_survey_lifecycle_and_anonymous_answers(client, admin):  # noqa: F811
    r = client.post(f"{API}/surveys", headers=admin, json=BODY)
    assert r.status_code == 201, r.text
    s = r.json()
    qid = {q["kind"]: q["id"] for q in s["questions"]}
    slug = s["link"].rsplit("/", 1)[1]
    assert client.get(f"{API}/public/survey/{slug}").status_code == 200 and "closed" in client.get(f"{API}/public/survey/{slug}").text  # draft: not open
    assert client.post(f"{API}/public/survey/{slug}", json={"answers": {qid["rating"]: "5"}}).status_code == 404
    assert client.post(f"{API}/surveys/{s['id']}/status", headers=admin, json={"status": "open"}).status_code == 200
    page = client.get(f"{API}/public/survey/{slug}?lang=fr")
    assert page.status_code == 200 and "Avis sur la visite" in page.text and "anonymes" in page.text
    bad = client.post(f"{API}/public/survey/{slug}", json={"answers": {qid["yesno"]: "1"}})  # required rating missing
    assert bad.status_code == 422
    assert client.post(f"{API}/public/survey/{slug}", json={"answers": {qid["rating"]: "9"}}).status_code == 422
    ok = client.post(f"{API}/public/survey/{slug}", json={"answers": {qid["rating"]: "4", qid["yesno"]: "1", qid["choice"]: "0", qid["text"]: "Faster check-in"}})
    assert ok.status_code == 200, ok.text
    res = client.get(f"{API}/surveys/{s['id']}/results", headers=admin).json()
    assert res["responses"] == 1
    by = {i["kind"]: i for i in res["items"]}
    assert by["rating"]["average"] == 4 and by["yesno"]["yes"] == 1 and by["choice"]["options"][0]["count"] == 1 and by["text"]["texts"] == ["Faster check-in"]
    # questions are frozen once there are answers; open surveys with answers cannot be deleted
    assert client.put(f"{API}/surveys/{s['id']}", headers=admin, json=BODY).status_code == 409
    assert client.delete(f"{API}/surveys/{s['id']}", headers=admin).status_code == 409
    client.post(f"{API}/surveys/{s['id']}/status", headers=admin, json={"status": "closed"})
    assert client.post(f"{API}/public/survey/{slug}", json={"answers": {qid["rating"]: "5"}}).status_code == 404
    # staff routes need a login
    assert client.get(f"{API}/surveys").status_code in (401, 403)


def test_choice_needs_two_answers(client, admin):  # noqa: F811
    bad = {"title": "Bad one", "questions": [{"kind": "choice", "text": "Pick one", "options": [{"en": "Only"}]}]}
    assert client.post(f"{API}/surveys", headers=admin, json=bad).status_code == 422


def test_thank_you_text_is_not_written_as_html():
    from app.api.routes.surveys import survey_page  # the page script must use textContent, never innerHTML with server text
    import inspect
    src = inspect.getsource(survey_page)
    assert "innerHTML" not in src and "textContent" in src
