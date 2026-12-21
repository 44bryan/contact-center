"""Provider registry: the admin picks a provider by configuration, never by code change."""
from __future__ import annotations

from .base import Capabilities, ChatMessage, LLMProvider, LLMResult, ProviderConfig, ProviderError
from .mock import MockProvider
from .real import AnthropicProvider, AzureOpenAIProvider, BedrockProvider, GoogleProvider, OpenAICompatibleProvider

REGISTRY: dict[str, type[LLMProvider]] = {
    "mock": MockProvider,
    "anthropic": AnthropicProvider,
    "openai": OpenAICompatibleProvider,
    "openai_compatible": OpenAICompatibleProvider,
    "ollama": OpenAICompatibleProvider,
    "azure_openai": AzureOpenAIProvider,
    "bedrock": BedrockProvider,
    "google": GoogleProvider,
}


def build_provider(config: ProviderConfig) -> LLMProvider:
    cls = REGISTRY.get(config.kind)
    if cls is None:
        raise ProviderError(f"Unknown provider kind '{config.kind}'")
    provider = cls(config)
    provider.kind = config.kind
    return provider


__all__ = ["Capabilities", "ChatMessage", "LLMProvider", "LLMResult", "ProviderConfig", "ProviderError",
           "REGISTRY", "build_provider"]
