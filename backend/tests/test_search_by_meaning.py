"""Search by meaning: finds a passage that shares no words with the question, and never breaks the word search."""
import pytest

pytest.importorskip("numpy")

from app.rag import voyage  # noqa: E402
from app.rag.core import Chunk, HashingEmbedder, HybridRetriever  # noqa: E402

HASH = HashingEmbedder()


def _chunk(i, text, meaning):
    return Chunk(str(i), str(i), "Page", text, "en", "public", HASH.embed(text), meaning)


def _model(monkeypatch, vector):
    model = voyage.VoyageEmbedder("key", "voyage-4", 0.45)
    monkeypatch.setattr(model, "query", lambda text: vector)
    return model


CHUNKS = [_chunk(1, "Consultation fee: 5000 FCFA.", [1.0, 0.0]), _chunk(2, "The car park is behind the building.", [0.0, 1.0])]
QUESTION = "how much money to get my eyes checked"


def test_finds_the_right_passage_with_different_words(monkeypatch):
    assert HybridRetriever(CHUNKS).search(QUESTION)[0].score < 0.5
    top, other = HybridRetriever(CHUNKS, semantic=_model(monkeypatch, [0.8, 0.1])).search(QUESTION)[:2]
    assert top.chunk.id == "1" and top.score >= 0.5 and other.score < 0.5


def test_if_voyage_is_down_the_word_search_still_answers(monkeypatch):
    plain = HybridRetriever(CHUNKS).search("consultation fee")
    down = HybridRetriever(CHUNKS, semantic=_model(monkeypatch, None)).search("consultation fee")
    assert [(h.chunk.id, h.score) for h in down] == [(h.chunk.id, h.score) for h in plain]


def test_phone_numbers_are_not_sent(monkeypatch):
    sent = {}

    def post(url, headers, json, timeout):
        sent.update(json)
        raise RuntimeError("offline")

    monkeypatch.setattr(voyage.httpx, "post", post)
    assert voyage.VoyageEmbedder("key", "voyage-4", 0.45).query("call me on +237 677 123 456") is None
    assert "677 123 456" not in sent["input"][0]


def test_stored_documents_are_reindexed_and_still_work_if_the_key_is_removed(monkeypatch, tmp_path):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    from app.db.models import Base, Document
    from app.services import hospital

    engine = create_engine(f"sqlite:///{tmp_path}/s.db")
    Base.metadata.create_all(engine)
    model = voyage.VoyageEmbedder("key", "voyage-4", 0.45)
    monkeypatch.setattr(model, "documents", lambda texts: [[1.0, 0.0] for _ in texts])
    monkeypatch.setattr(model, "query", lambda text: [1.0, 0.0])
    with Session(engine) as db:
        for title, access in (("Fees", "public"), ("Staff rota", "internal")):
            doc = Document(title=title, content="Consultation fee: 5000 FCFA.", language="en", access_level=access, status="published", checksum=title)
            db.add(doc)
            db.flush()
            hospital.index_document(db, doc)
        db.commit()

        monkeypatch.setattr(voyage, "configured", lambda: model)
        assert hospital.refresh_search_index(db) == 1  # the internal document is never sent out
        assert hospital.refresh_search_index(db) == 0
        found = hospital.load_retriever(db)
        assert found.name == "voyage:voyage-4" and found.search(QUESTION)[0].score >= 0.5

        monkeypatch.setattr(voyage, "configured", lambda: None)
        assert hospital.load_retriever(db).search("consultation fee")[0].score >= 0.5
