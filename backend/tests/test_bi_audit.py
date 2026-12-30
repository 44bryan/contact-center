"""The dashboard figures come from stored records: filters, date ranges, AI versus staff, no invented numbers."""
from datetime import date, timedelta

import pytest

from tests.test_api import API, admin, client, make_user  # noqa: F401  (also sets the test environment)
from tests.test_workspace import new_conversation  # noqa: F401


def dash(client, head, **params):  # noqa: F811
    r = client.get(f"{API}/analytics/dashboard", params=params, headers=head)
    assert r.status_code == 200, r.text
    return r.json()


def test_every_figure_has_a_definition_and_nothing_is_invented(client, admin):  # noqa: F811
    d = dash(client, admin, days=30)
    shown = {k for k in d["totals"]}
    missing = [k for k in ("conversations", "avg_first_response_seconds", "avg_first_response_ai_seconds", "avg_first_response_staff_seconds", "escalation_rate",
                           "ai_containment_rate", "estimated_ai_cost_usd") if k not in d["kpi_definitions"]]
    assert not missing and "avg_first_response_ai_seconds" in shown
    assert "patient satisfaction score" in d["not_measured_yet"]  # what is not measured is said so, not filled in


def test_a_date_range_and_a_department_filter_change_the_figures(client, admin):  # noqa: F811
    new_conversation(client, admin, "+237677950001", "Opening hours please")
    today = date.today()
    full = dash(client, admin, days=30)["totals"]["conversations"]
    assert full >= 1
    window = dash(client, admin, date_from=(today - timedelta(days=1)).isoformat(), date_to=(today + timedelta(days=1)).isoformat())
    assert window["totals"]["conversations"] >= 1 and window["range"]["from"] == (today - timedelta(days=1)).isoformat()
    past = dash(client, admin, date_from="2020-01-01", date_to="2020-01-31")
    assert past["totals"]["conversations"] == 0 and past["totals"]["appointments_booked"] == 0 and past["totals"]["estimated_ai_cost_usd"] == 0
    assert client.get(f"{API}/analytics/dashboard", params={"date_from": "2026-02-01", "date_to": "2026-01-01"}, headers=admin).status_code == 422
    assert client.get(f"{API}/analytics/dashboard", params={"date_from": "2020-01-01", "date_to": "2026-01-01"}, headers=admin).status_code == 422
    other = dash(client, admin, days=30, department_id="no-such-department")
    assert other["totals"]["conversations"] == 0
    chan = dash(client, admin, days=30, channel="voice")
    assert chan["totals"]["conversations"] <= full


def test_ai_and_staff_are_told_apart(client, admin):  # noqa: F811
    cid = new_conversation(client, admin, "+237677950002", "Can I speak to a person please?")
    client.post(f"{API}/conversations/{cid}/takeover", headers=admin)
    client.post(f"{API}/conversations/{cid}/messages", headers=admin, json={"body": "Hello, a person here."})
    t = dash(client, admin, days=7)["totals"]
    assert t["conversations_answered_by_staff"] >= 1
    assert t["conversations_answered_by_ai_only"] + t["conversations_answered_by_staff"] <= t["conversations"] + t["conversations_answered_by_staff"]
    assert t["avg_first_response_ai_seconds"] is None or t["avg_first_response_ai_seconds"] >= 0
    assert t["conversations_not_answered_yet"] >= 0


def test_the_dashboard_needs_permission(client, admin):  # noqa: F811
    h = make_user(client, admin, "Quality Assurance Officer", "qa@bi.test")
    assert client.get(f"{API}/analytics/dashboard", headers=h).status_code == 200
    nobody = make_user(client, admin, "Knowledge Base Manager", "kb@bi.test")
    assert client.get(f"{API}/analytics/dashboard", headers=nobody).status_code == 403


def test_dashboard_figures_match_an_independent_sql_recount(client, admin):  # noqa: F811
    """The figures are recomputed here with plain SQL, not with the application's own query code."""
    from datetime import datetime
    from sqlalchemy import text
    from app.db.session import SessionLocal
    cid = new_conversation(client, admin, "+237677950777", "Hello, what are your opening hours?")
    client.post(f"{API}/conversations/{cid}/takeover", headers=admin)
    client.post(f"{API}/conversations/{cid}/messages", headers=admin, json={"body": "A person here."})
    today = date.today()
    d = dash(client, admin, date_from=(today - timedelta(days=300)).isoformat(), date_to=today.isoformat())
    t = d["totals"]
    since = datetime.combine(today - timedelta(days=300), datetime.min.time())
    until = datetime.combine(today + timedelta(days=1), datetime.min.time())
    p = {"s": since, "u": until}
    with SessionLocal() as db:
        one = lambda sql: db.execute(text(sql), p).scalar() or 0  # noqa: E731
        conv = "FROM conversations WHERE is_test = 0 AND created_at >= :s AND created_at < :u"
        in_win = "conversation_id IN (SELECT id " + conv + ")"
        assert t["conversations"] == one("SELECT COUNT(*) " + conv)
        assert t["messages_in"] == one(f"SELECT COUNT(*) FROM messages WHERE direction = 'in' AND {in_win}")
        assert t["messages_out"] == one(f"SELECT COUNT(*) FROM messages WHERE direction = 'out' AND {in_win}")
        assert t["ai_replies"] == one(f"SELECT COUNT(*) FROM messages WHERE direction = 'out' AND sender_type = 'ai' AND {in_win}")
        assert t["human_handled_conversations"] == one(f"SELECT COUNT(DISTINCT conversation_id) FROM messages WHERE direction = 'out' AND sender_type = 'agent' AND {in_win}")
        assert t["escalated_conversations"] == one(f"SELECT COUNT(DISTINCT conversation_id) FROM escalations WHERE {in_win}")
        assert t["active_conversations"] == one("SELECT COUNT(*) " + conv + " AND status IN ('new', 'ai_handling', 'awaiting_patient', 'awaiting_human', 'assigned', 'in_progress', 'escalated')")
        assert t["appointments_booked"] == one("SELECT COUNT(*) FROM appointments WHERE status = 'booked' AND created_at >= :s AND created_at < :u")
        assert t["appointments_cancelled"] == one("SELECT COUNT(*) FROM appointments WHERE status = 'cancelled' AND created_at >= :s AND created_at < :u")
        assert t["tickets_open"] == one("SELECT COUNT(*) FROM tickets WHERE status IN ('open', 'in_progress') AND created_at >= :s AND created_at < :u")
        assert t["tickets_resolved"] == one("SELECT COUNT(*) FROM tickets WHERE status IN ('resolved', 'closed') AND created_at >= :s AND created_at < :u")
        cost = db.execute(text("SELECT COALESCE(SUM(est_cost_usd), 0) FROM ai_usage_records WHERE is_test = 0 AND created_at >= :s AND created_at < :u"), p).scalar()
        assert abs(t["estimated_ai_cost_usd"] - round(float(cost), 4)) < 0.0001
        assert sum(x["conversations"] for x in d["daily_conversations"]) == t["conversations"]
        assert sum(d["by_channel"].values()) == sum(d["by_status"].values()) == t["conversations"]
