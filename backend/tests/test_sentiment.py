"""Sentiment signals: from the patient's own words, bilingual, honest about uncertainty, reviewable, permissioned."""
from tests.test_api import API, admin, client, make_user  # noqa: F401


def say(client, admin, phone, *texts):  # noqa: F811
    cid = None
    for t in texts:
        r = client.post(f"{API}/simulator/inbound", headers=admin, json={"phone": phone, "text": t, "name": "Sent Test"})
        assert r.status_code == 200, r.text
        cid = r.json()["conversation_id"]
    return cid


def test_the_rules_read_the_words_in_both_languages():
    from app.services.sentiment import analyse_rules as a
    assert a("Thank you so much, the staff were very helpful and kind").label == "positive"
    assert a("This is unacceptable, I waited two hours and nobody helped me, I want to complain").label == "negative"
    assert "complaint" in a("This is unacceptable, I want to complain about the staff").topics
    assert a("Merci beaucoup, très utile").label == "positive"
    assert a("Je suis furieux, le retard est inacceptable").label == "negative"
    assert a("Thank you but I am very disappointed with the long wait").label == "negative"  # politeness is not praise (Phase 4 review)
    assert a("I am not happy with the bill").label == "negative"  # a negated positive leans negative
    assert a("not bad at all thanks").label == "positive"
    assert a("What time do you open on Saturday please").label == "neutral"
    assert a("ok") is None and a("") is None  # too little text: no signal at all, not a guess


def test_sentiment_comes_from_wording_not_from_how_it_ended(client, admin):  # noqa: F811
    happy = say(client, admin, "+237677980001", "Thank you so much, the staff were wonderful and very helpful")
    angry = say(client, admin, "+237677980002", "This is unacceptable, I waited all day and nobody helped me, I want to complain")
    short = say(client, admin, "+237677980003", "ok")
    r = client.post(f"{API}/analytics/sentiment/analyze", headers=admin)
    assert r.status_code == 200 and r.json()["analyzed"] >= 2 and r.json()["too_little_text"] >= 1
    h = client.get(f"{API}/conversations/{happy}/sentiment", headers=admin).json()["result"]
    a = client.get(f"{API}/conversations/{angry}/sentiment", headers=admin).json()["result"]
    assert h["sentiment"] == "positive" and a["sentiment"] == "negative" and "complaint" in a["topics"]
    assert client.get(f"{API}/conversations/{short}/sentiment", headers=admin).json()["result"] is None


def test_dashboard_has_confidence_complaints_and_an_insufficient_data_flag(client, admin):  # noqa: F811
    d = client.get(f"{API}/analytics/sentiment?days=30", headers=admin).json()
    assert {"enough_data", "min_sample", "confidence_levels", "complaint_related", "models", "disclaimer", "by_department_names"} <= set(d)
    assert d["enough_data"] is (d["total_analyzed"] >= d["min_sample"])  # a handful of results is not a trend, and it says so
    few = client.get(f"{API}/analytics/sentiment?days=30&department=no-such-department", headers=admin).json()
    assert few["enough_data"] is False and few["has_data"] is False  # nothing to show: the page can say "not enough data", not draw an empty chart
    assert "not a judgement" in d["disclaimer"] or "not a judgement" in d["disclaimer"].lower()
    assert sum(d["confidence_levels"].values()) == d["total_analyzed"]


def test_supervisor_review_and_correction(client, admin):  # noqa: F811
    review = client.get(f"{API}/analytics/sentiment/review", headers=admin).json()["items"]
    assert review and all("body" not in r and "text" not in r for r in review)  # no patient text in the list
    rid = review[0]["id"]
    assert client.post(f"{API}/analytics/sentiment/{rid}/correct", headers=admin, json={"sentiment": "neutral"}).status_code == 200
    assert rid not in [r["id"] for r in client.get(f"{API}/analytics/sentiment/review", headers=admin).json()["items"]]
    client.post(f"{API}/analytics/sentiment/analyze?redo=true", headers=admin)
    again = client.get(f"{API}/analytics/sentiment?days=30", headers=admin).json()
    assert again["reviewed"] >= 1  # a person's review survives a re-run
    agent = make_user(client, admin, "Contact Centre Agent", "agent@sent.test")
    assert client.get(f"{API}/analytics/sentiment/review", headers=agent).status_code == 403
    assert client.post(f"{API}/analytics/sentiment/analyze", headers=agent).status_code == 403
    assert client.post(f"{API}/analytics/sentiment/{rid}/correct", headers=agent, json={"sentiment": "positive"}).status_code == 403
