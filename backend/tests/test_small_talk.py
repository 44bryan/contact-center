"""Small talk is answered like a person would: no searching, no handover, and no sentence twice in a row."""
import pytest

pytest.importorskip("fastapi")

from app.ai.intent import classify_intent, detect_language  # noqa: E402
from app.ai.messages import msg  # noqa: E402
from app.ai.orchestrator import Orchestrator, TurnContext  # noqa: E402
from app.ai.providers import ChatMessage  # noqa: E402


@pytest.mark.parametrize("text,intent", [
    ("how are you", "how_are_you"), ("Hello, how are you doing?", "how_are_you"), ("hi how are you today", "how_are_you"),
    ("comment ça va ?", "how_are_you"), ("Bonjour, comment allez-vous ?", "how_are_you"),
    ("who are you", "who_are_you"), ("are you a real person?", "who_are_you"), ("Vous êtes un robot ?", "who_are_you"),
    ("ok", "ack"), ("alright thanks", "ack"), ("d'accord", "ack"),
    ("ok bye", "bye"), ("au revoir", "bye"), ("have a nice day", "bye"),
    ("hello", "greeting"), ("thank you", "thanks"),
])
def test_small_talk_is_recognised(text, intent):
    assert classify_intent(text) == intent


@pytest.mark.parametrize("text,intent", [
    ("how are you, how much is a consultation", "price"), ("ok I want to book an appointment", "appointment_book"),
    ("I want to speak to a real person", "human"), ("how are your opening hours", "knowledge"), ("yes", "knowledge"),
])
def test_questions_are_not_mistaken_for_small_talk(text, intent):
    assert classify_intent(text) == intent


def test_french_small_talk_is_answered_in_french():
    assert detect_language("ca va", default="en") == "fr"


def _talk(texts):
    """The engine alone: small talk must not need the model, the documents or the tools."""
    class Tools:
        executions: list = []
    bot = Orchestrator(provider=None, tools=Tools(), retriever=None, identity=None)
    history, state, out = [], {}, []
    for text in texts:
        r = bot.handle(TurnContext("c", "p", text, state=state, history=list(history)))
        state = r.state
        history += [ChatMessage("user", text), ChatMessage("assistant", r.reply)]
        out.append(r)
    return out


def test_chit_chat_never_hands_over_or_repeats():
    turns = _talk(["hello", "how are you", "hello how are you", "who are you", "ok", "ok", "hello", "hello", "bye"])
    replies = [t.reply for t in turns]
    assert not any(t.escalate for t in turns)
    assert all(a != b for a, b in zip(replies, replies[1:]))
    assert replies[1] == msg("how_are_you", "en") and replies[2] == msg("how_are_you_again", "en")


def test_two_greetings_in_a_row_get_one_answer(monkeypatch):
    """"Hi" then "Good morning" on WhatsApp is one greeting; after anything else, a greeting is answered again."""
    class Tools:
        executions: list = []
    bot = Orchestrator(provider=None, tools=Tools(), retriever=None, identity=None)
    history, state, replies = [], {}, []
    for text in ["Hi", "Good morning", "how are you", "hello"]:
        r = bot.handle(TurnContext("c", "p", text, state=state, history=list(history), may_stay_quiet=True))
        state = r.state
        history.append(ChatMessage("user", text))
        if r.reply:
            history.append(ChatMessage("assistant", r.reply))
        replies.append(r.reply)
    assert replies[0] and replies[1] == "" and replies[2] and replies[3]
