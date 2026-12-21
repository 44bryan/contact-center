"""Provider-independent LLM contract. The application only ever talks to this interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


class ProviderError(Exception):
    """Raised for any provider failure (auth, network, quota, missing SDK)."""


@dataclass
class ChatMessage:
    role: str  # "user" | "assistant"
    content: str


@dataclass
class LLMResult:
    text: str
    input_tokens: int
    output_tokens: int
    model: str
    provider: str
    latency_ms: int = 0


@dataclass
class Capabilities:
    """Never assume providers are interchangeable: each adapter declares what it really supports."""
    chat: bool = True
    native_tools: bool = False
    embeddings: bool = False
    streaming: bool = False
    notes: str = ""


@dataclass
class ProviderConfig:
    kind: str                      # mock | anthropic | openai | openai_compatible | ollama | azure_openai | bedrock | google
    model: str = ""
    api_key: str = ""              # resolved from an environment variable / secret manager, never from the DB
    base_url: str = ""
    region: str = ""
    extra: dict = field(default_factory=dict)


class LLMProvider(ABC):
    kind: str = "base"
    capabilities = Capabilities()

    def __init__(self, config: ProviderConfig):
        self.config = config

    @abstractmethod
    def chat(self, system: str, messages: list[ChatMessage], *, model: str | None = None,
             temperature: float = 0.2, max_tokens: int = 500) -> LLMResult: ...

    def health(self) -> dict:
        """Cheap connection test used by the Cloud Providers screen."""
        try:
            res = self.chat("Reply with the single word OK.", [ChatMessage("user", "ping")], max_tokens=5)
            return {"ok": True, "model": res.model, "latency_ms": res.latency_ms}
        except Exception as exc:  # noqa: BLE001 - surfaced to the admin, never to patients
            return {"ok": False, "error": str(exc)[:300]}
