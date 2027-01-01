"""Search by meaning with Voyage AI (multilingual), used only when VOYAGE_API_KEY is set.

Only text of PUBLIC published documents and the patient's question (phone numbers and the like removed) are sent.
Any failure returns None and the caller carries on with the local word search.
"""
from __future__ import annotations

import logging
from functools import lru_cache

import httpx

from app.ai.guardrails import redact

log = logging.getLogger("micei.search")

URL = "https://api.voyageai.com/v1/embeddings"
BATCH = 128


class VoyageEmbedder:
    def __init__(self, api_key: str, model: str, min_similarity: float):
        self.api_key, self.model, self.min_similarity = api_key, model, min_similarity
        self.name = f"voyage:{model}"[:60]

    def _call(self, texts: list[str], input_type: str, timeout: float) -> list[list[float]]:
        r = httpx.post(URL, headers={"Authorization": f"Bearer {self.api_key}"},
                       json={"model": self.model, "input": texts, "input_type": input_type}, timeout=timeout)
        r.raise_for_status()
        rows = sorted(r.json()["data"], key=lambda d: d["index"])
        if len(rows) != len(texts):
            raise ValueError("Voyage returned a different number of vectors")
        return [d["embedding"] for d in rows]

    def documents(self, texts: list[str]) -> list[list[float]] | None:
        try:
            return [v for i in range(0, len(texts), BATCH) for v in self._call(texts[i:i + BATCH], "document", 30)]
        except Exception as exc:  # noqa: BLE001
            log.warning("Voyage could not index a document: %s", exc)
            return None

    def query(self, text: str) -> list[float] | None:
        try:
            return self._call([redact(text)[:2000]], "query", 6)[0]
        except Exception as exc:  # noqa: BLE001
            log.warning("Voyage search unavailable, using word search: %s", exc)
            return None

    def confidence(self, similarity: float) -> float:
        """Similarity on the engine's scale, where 0.5 means good enough to answer from: `min_similarity` maps to 0.5."""
        t = self.min_similarity
        if similarity >= t:
            return min(1.0, 0.5 + 0.5 * (similarity - t) / max(1e-6, 1 - t))
        return 0.49 * max(0.0, similarity) / max(1e-6, t)


@lru_cache(maxsize=4)
def _build(api_key: str, model: str, min_similarity: float) -> VoyageEmbedder:
    return VoyageEmbedder(api_key, model, min_similarity)


def configured() -> VoyageEmbedder | None:
    from app.core.config import get_settings
    s = get_settings()
    return _build(s.voyage_api_key, s.voyage_model, s.voyage_min_similarity) if s.voyage_api_key else None
