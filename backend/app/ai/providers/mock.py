"""Deterministic mock model for demonstration mode and automated tests.

It is NOT a language model: it answers by quoting the first approved source it was given.
The UI labels every reply produced through it as coming from the mock provider.
"""
from __future__ import annotations

import re

from .base import Capabilities, ChatMessage, LLMProvider, LLMResult, ProviderError


class MockProvider(LLMProvider):
    kind = "mock"
    capabilities = Capabilities(notes="Deterministic extractive mock; no network calls.")

    def chat(self, system: str, messages: list[ChatMessage], *, model: str | None = None,
             temperature: float = 0.2, max_tokens: int = 500) -> LLMResult:
        if self.config.extra.get("fail"):
            raise ProviderError("mock provider configured to fail")
        last = messages[-1].content if messages else ""
        forced = self.config.extra.get("reply")
        if forced:
            text = forced
        else:
            m = re.search(r"\[1\][^\n]*\n(.*?)\n---", last, re.S)
            text = m.group(1).strip() if m else "OK"
        prompt_chars = len(system) + sum(len(x.content) for x in messages)
        return LLMResult(text=text, input_tokens=prompt_chars // 4, output_tokens=max(1, len(text) // 4),
                         model=model or self.config.model or "mock-extractive-1", provider="mock", latency_ms=1)
