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


def test_a_money_question_inside_a_bigger_question_gets_the_approved_prices_as_a_source():
    rows = [{"service_en": "General eye consultation", "category": "Standard", "amount_xaf": 5000, "price_type": "fixed"},
            {"service_en": "General eye consultation", "category": "VIP", "amount_xaf": 50000, "price_type": "fixed"},
            {"service_en": "Cataract surgery", "category": "", "amount_xaf": None, "price_type": "assessment"},
            {"service_en": "Sample", "category": "", "amount_xaf": 99, "price_type": "fixed", "is_illustrative": True}]
    stub = SimpleNamespace(PRICE_ASK=Orchestrator.PRICE_ASK, tools=SimpleNamespace(call=lambda *a, **k: rows))
    r = SimpleNamespace(steps=[])
    block = Orchestrator._price_block(stub, ctx("What is consultation like there with regards to pricing and time waiting?"), r)
    assert "5 000 FCFA" in block and "50 000 FCFA" in block and "99" not in block and "Cataract" not in block
    assert Orchestrator._price_block(stub, ctx("Where is the hospital?"), SimpleNamespace(steps=[])) == ""


def test_an_english_question_finds_a_french_page_through_a_translated_search():
    from app.rag.core import Chunk, HashingEmbedder, HybridRetriever
    emb = HashingEmbedder()
    text = "L'hôpital est situé à Obak, sur la route d'Okola. Horaires : du lundi au vendredi de 7h30 à 15h30."
    chunks = [Chunk("c1", "d1", "Horaires", text, "fr", "public", emb.embed("Horaires " + text))]
    retriever = HybridRetriever(chunks, emb)
    fake = Fake("Quels sont les horaires d'ouverture de l'hôpital ?")
    fake.kind = "openai_compatible"
    stub = SimpleNamespace(retriever=retriever, provider=fake, cfg=SimpleNamespace(confidence_threshold=0.5))
    stub._translate = lambda text, to, names=(): Orchestrator._translate(stub, text, to, names)
    r = SimpleNamespace(steps=[])
    english = "What are the opening hours of the hospital?"
    assert not [h for h in retriever.search(english, language="en", allowed_access=("public",), k=5) if h.score >= 0.5]  # alone it finds nothing
    hits = Orchestrator._find(stub, english, "en", ctx(english), r)
    assert hits and hits[0].chunk.id == "c1" and "retrieval:translated" in r.steps
