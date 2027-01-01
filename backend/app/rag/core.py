"""RAG core: chunking, embeddings and hybrid retrieval.

The default embedder is a local, deterministic hashing embedder. It is LEXICAL, not semantic, and
exists so the platform works with zero cloud spend. Swap in a provider embedder (Bedrock, OpenAI,
Vertex) by implementing `Embedder`; re-index documents after any change of embedder.
"""
from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from app.ai.textutil import content_tokens


def chunk_text(text: str, max_chars: int = 700, overlap: int = 100) -> list[str]:
    """Paragraph-aware chunking with a small overlap so answers are not cut at chunk borders."""
    text = re.sub(r"\r\n?", "\n", text or "").strip()
    if not text:
        return []
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        while len(para) > max_chars:  # hard-split very long paragraphs on a sentence/space boundary
            cut = max(para.rfind(". ", 0, max_chars), para.rfind(" ", 0, max_chars))
            cut = cut + 1 if cut > max_chars // 2 else max_chars
            if current:
                chunks.append(current)
                current = ""
            chunks.append(para[:cut].strip())
            para = para[max(0, cut - overlap):].strip()
        if current and len(current) + len(para) + 2 > max_chars:
            chunks.append(current)
            current = (current[-overlap:] + "\n\n" + para) if overlap and len(current) > overlap else para
            if len(current) > max_chars:
                current = para
        else:
            current = f"{current}\n\n{para}" if current else para
    if current:
        chunks.append(current)
    return chunks


class Embedder(Protocol):
    name: str
    dim: int
    def embed(self, text: str) -> list[float]: ...


class HashingEmbedder:
    name = "local-hashing-256"
    dim = 256

    def embed(self, text: str) -> list[float]:
        toks = content_tokens(text)
        feats = toks + [f"{a}_{b}" for a, b in zip(toks, toks[1:])]
        vec = np.zeros(self.dim, dtype=np.float32)
        for f in feats:
            h = int.from_bytes(hashlib.md5(f.encode()).digest()[:8], "big")
            vec[h % self.dim] += 1.0 if (h >> 63) & 1 else -1.0
        norm = float(np.linalg.norm(vec))
        return (vec / norm).tolist() if norm else vec.tolist()


@dataclass
class Chunk:
    id: str
    document_id: str
    title: str
    text: str
    language: str
    access_level: str  # public | internal | restricted
    embedding: list[float]
    semantic: list[float] | None = None  # a vector by meaning, when an outside search model made one


@dataclass
class Hit:
    chunk: Chunk
    score: float       # confidence in [0, 1]
    cosine: float
    coverage: float


class HybridRetriever:
    """Semantic (cosine) + keyword (BM25) search fused with reciprocal-rank fusion.

    `score` is a calibrated-enough confidence used for the answer / clarify / escalate decision:
    0.6 * share of the question's content words present in the chunk + 0.4 * cosine similarity.
    """

    def __init__(self, chunks: list[Chunk], embedder: Embedder | None = None, semantic=None):
        self.chunks = chunks
        self.semantic = semantic
        self.embedder = embedder or HashingEmbedder()
        self._tokens = [content_tokens(c.title + " " + c.text) for c in chunks]
        self._df = Counter(t for toks in self._tokens for t in set(toks))
        self._avg_len = (sum(len(t) for t in self._tokens) / len(self._tokens)) if self._tokens else 0.0

    @property
    def name(self) -> str:
        return self.semantic.name if self.semantic else self.embedder.name

    def _bm25(self, q: list[str], i: int, k1: float = 1.5, b: float = 0.75) -> float:
        toks = self._tokens[i]
        if not toks:
            return 0.0
        tf = Counter(toks)
        n = len(self.chunks)
        score = 0.0
        for term in q:
            if term not in tf:
                continue
            idf = math.log(1 + (n - self._df[term] + 0.5) / (self._df[term] + 0.5))
            score += idf * tf[term] * (k1 + 1) / (tf[term] + k1 * (1 - b + b * len(toks) / (self._avg_len or 1)))
        return score

    def search(self, query: str, *, language: str | None = None, allowed_access: tuple[str, ...] = ("public",),
               k: int = 3) -> list[Hit]:
        q_tokens = content_tokens(query)
        if not q_tokens or not self.chunks:
            return []
        q_vec = np.array(self.embedder.embed(query), dtype=np.float32)
        idx = [i for i, c in enumerate(self.chunks) if c.access_level in allowed_access]
        if not idx:
            return []
        cos = {i: float(np.dot(q_vec, np.array(self.chunks[i].embedding, dtype=np.float32))) if self.chunks[i].embedding else 0.0
               for i in idx}
        bm = {i: self._bm25(q_tokens, i) for i in idx}
        meaning: dict[int, float] = {}
        if self.semantic and any(self.chunks[i].semantic for i in idx):
            asked = self.semantic.query(query)
            if asked:
                q_sem = np.array(asked, dtype=np.float32)
                meaning = {i: float(np.dot(q_sem, np.array(self.chunks[i].semantic, dtype=np.float32)))
                           for i in idx if self.chunks[i].semantic and len(self.chunks[i].semantic) == len(q_sem)}
        rank_cos = {i: r for r, i in enumerate(sorted(idx, key=lambda j: -meaning.get(j, cos[j])))}
        rank_bm = {i: r for r, i in enumerate(sorted(idx, key=lambda j: -bm[j]))}
        q_set = set(q_tokens)
        hits = []
        for i in idx:
            coverage = len(q_set & set(self._tokens[i])) / len(q_set)
            conf = 0.6 * coverage + 0.4 * max(0.0, cos[i])
            if i in meaning:  # never lower than the word search, so turning this on cannot lose an answer
                conf = max(conf, self.semantic.confidence(meaning[i]))
            rrf = 1 / (60 + rank_cos[i]) + 1 / (60 + rank_bm[i])
            if language and self.chunks[i].language == language:
                rrf *= 1.15  # prefer sources already written in the patient's language
            hits.append((rrf, Hit(self.chunks[i], round(min(1.0, conf), 3), round(meaning.get(i, cos[i]), 3), round(coverage, 3))))
        hits.sort(key=lambda x: (-x[1].score, -x[0]))
        return [h for _, h in hits[:k]]
