"""A short follow-up is restated as a full question before searching, as a chat assistant does."""
from types import SimpleNamespace

from app.ai.orchestrator import Orchestrator, TurnContext
from app.ai.providers import ChatMessage


class Fake:
    kind = "openai_compatible"

    def __init__(self, text):
        self.text, self.seen = text, []

    def chat(self, system, messages, **kw):
        self.seen.append(messages[-1].content)
        return SimpleNamespace(text=self.text)


def ctx(text="How does each of this work"):
    return TurnContext("c", "p", text, history=[ChatMessage("user", "What consultation types and prices do you have?"),
                                                 ChatMessage("assistant", "Standard 5000 FCFA, Fast Track 20000 FCFA, VIP 50000 FCFA.")])


def test_a_vague_follow_up_becomes_a_full_question():
    fake = Fake('"How does each consultation type (Standard, Fast Track, VIP) work?"')
    out = Orchestrator._standalone(SimpleNamespace(provider=fake), ctx())
    assert out.startswith("How does each consultation type") and "Standard 5000" in fake.seen[0]


def test_no_rewrite_for_the_demo_model_or_without_history_or_on_a_bad_answer():
    stub = SimpleNamespace(provider=SimpleNamespace(kind="mock"))
    assert Orchestrator._standalone(stub, ctx()) == ""
    assert Orchestrator._standalone(SimpleNamespace(provider=Fake("x")), TurnContext("c", "p", "hi")) == ""
    assert Orchestrator._standalone(SimpleNamespace(provider=Fake("a\nb")), ctx()) == ""
