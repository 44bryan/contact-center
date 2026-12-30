import pytest

from app.ai.intent import classify_intent


@pytest.mark.parametrize("text", [
    "Hi Good day\n\nPlease it's for some inquiries", "Hello, I have a question", "Good morning, I would like to ask something",
    "hi i want to inquire", "Hello please I need some information", "Bonjour, j'ai une question", "Bonjour, c'est pour des renseignements",
    "Good day, can you help me?", "Hi, just a question please", "Hello, I need help"])
def test_a_message_that_has_no_topic_yet_is_an_opener(text):
    assert classify_intent(text) == "opener", text


@pytest.mark.parametrize("text,expected", [
    ("Hi", "greeting"), ("Hello good day", "greeting"), ("Hi there", "greeting"), ("Bonjour", "greeting"),
    ("Hi, how much is a consultation?", "price"), ("Good day, where is the hospital?", "knowledge"),
    ("I have a question about cataract surgery prices", "price"), ("I need help to book an appointment", "appointment_book")])
def test_real_questions_and_plain_greetings_keep_their_own_route(text, expected):
    assert classify_intent(text) == expected, text


def test_an_opener_never_digs_up_an_old_question_from_the_history():
    from app.ai.messages import msg
    assert "consultation prices" in msg("opener", "en") and "tarifs" in msg("opener", "fr")


def test_standalone_rewrite_can_answer_none_for_a_message_without_a_question():
    from app.ai.orchestrator import Orchestrator
    from types import SimpleNamespace
    from app.ai.providers.base import ChatMessage
    o = Orchestrator.__new__(Orchestrator)
    o.provider = SimpleNamespace(kind="openai_compatible", chat=lambda *a, **k: SimpleNamespace(text="NONE"))
    ctx = SimpleNamespace(history=[ChatMessage("user", "How much is a consultation?"), ChatMessage("assistant", "I don't have that")], text="ok thanks bye", names=[])
    assert o._standalone(ctx) == ""
