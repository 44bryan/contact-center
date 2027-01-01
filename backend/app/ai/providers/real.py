"""Real provider adapters built on the vendors' official SDKs.

STATUS: written against the documented SDK surfaces but NOT exercised against live services in the
build environment (no credentials, no network). Run "Test connection" in Cloud Providers after
configuring credentials, and treat the first live call as an integration test.

SDKs are imported lazily so the hospital only installs the provider(s) it actually subscribes to
(see backend/requirements-providers.txt).
"""
from __future__ import annotations

import re
import time

from .base import Capabilities, ChatMessage, LLMProvider, LLMResult, ProviderError


def _need(value: str, what: str) -> str:
    if not value:
        raise ProviderError(f"{what} is not configured")
    return value


def _sdk(name: str):
    try:
        return __import__(name)
    except ImportError as exc:
        raise ProviderError(f"Python package '{name}' is not installed (see requirements-providers.txt)") from exc


class AnthropicProvider(LLMProvider):
    kind = "anthropic"
    capabilities = Capabilities(native_tools=True, streaming=True, notes="No embeddings endpoint; pair with another embedder.")

    def chat(self, system, messages, *, model=None, temperature=0.2, max_tokens=500) -> LLMResult:
        anthropic = _sdk("anthropic")
        client = anthropic.Anthropic(api_key=_need(self.config.api_key, "Anthropic API key"), timeout=float(self.config.extra.get("timeout_s", 30)), max_retries=0)
        mdl = _need(model or self.config.model, "Anthropic model id")
        t0 = time.monotonic()
        # temperature is never sent: current Claude models reject it
        request = {"model": mdl, "system": system, "max_tokens": max_tokens, "messages": [{"role": m.role, "content": m.content} for m in messages]}
        extra_body = {}
        if re.match(r"claude-(opus|sonnet|haiku|fable)-5", mdl):  # these think before answering, and the thinking counts towards max_tokens
            request["max_tokens"] = max(max_tokens, 4000)
            extra_body["output_config"] = {"effort": self.config.extra.get("effort", "low")}
        if re.fullmatch(r"claude-(opus-5(-[56])?|sonnet-5-[56]|fable-5-[12])", mdl):  # a declined request is retried on another Claude model
            extra_body["fallbacks"] = "default"
            request["extra_headers"] = {"anthropic-beta": "server-side-fallback-2026-07-01"}
        if extra_body:
            request["extra_body"] = extra_body
        try:
            resp = client.messages.create(**request)
        except Exception as exc:  # noqa: BLE001
            raise ProviderError(f"Anthropic call failed: {exc}") from exc
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        if getattr(resp, "stop_reason", "") == "refusal" or not text.strip():
            raise ProviderError(f"Anthropic gave no usable answer (stop reason: {getattr(resp, 'stop_reason', 'unknown')})")
        return LLMResult(text, resp.usage.input_tokens, resp.usage.output_tokens, getattr(resp, "model", None) or mdl, self.kind,
                         int((time.monotonic() - t0) * 1000))


class OpenAICompatibleProvider(LLMProvider):
    """OpenAI, Ollama (http://host:11434/v1) and any OpenAI-compatible endpoint."""
    kind = "openai_compatible"
    capabilities = Capabilities(native_tools=True, embeddings=True, streaming=True,
                                notes="Tool-calling and embeddings depend on the specific endpoint/model.")

    def _extra_body(self) -> dict:
        """Local "thinking" models (for example gemma on Ollama) are several times slower unless reasoning is switched off. Set extra.reasoning_effort to none, low, medium or high."""
        eff = (self.config.extra or {}).get("reasoning_effort")
        return {"extra_body": {"reasoning_effort": eff}} if eff in ("none", "low", "medium", "high") else {}

    def _client(self):
        openai = _sdk("openai")
        kwargs = {"api_key": self.config.api_key or "not-needed-for-local"}
        if self.config.base_url:
            kwargs["base_url"] = self.config.base_url
        kwargs.update(timeout=float(self.config.extra.get("timeout_s", 30)), max_retries=0)  # the task layer owns retries and fallback
        return openai.OpenAI(**kwargs)

    def chat(self, system, messages, *, model=None, temperature=0.2, max_tokens=500) -> LLMResult:
        client = self._client()
        mdl = _need(model or self.config.model, "Model id")
        t0 = time.monotonic()
        try:
            resp = client.chat.completions.create(
                model=mdl, temperature=temperature, max_tokens=max_tokens,
                messages=[{"role": "system", "content": system}] + [{"role": m.role, "content": m.content} for m in messages],
                **self._extra_body())
        except Exception as exc:  # noqa: BLE001
            raise ProviderError(f"{self.kind} call failed: {exc}") from exc
        usage = resp.usage
        return LLMResult(resp.choices[0].message.content or "", getattr(usage, "prompt_tokens", 0) or 0,
                         getattr(usage, "completion_tokens", 0) or 0, mdl, self.kind,
                         int((time.monotonic() - t0) * 1000))


class AzureOpenAIProvider(OpenAICompatibleProvider):
    kind = "azure_openai"

    def _client(self):
        openai = _sdk("openai")
        return openai.AzureOpenAI(
            api_key=_need(self.config.api_key, "Azure OpenAI key"),
            azure_endpoint=_need(self.config.base_url, "Azure endpoint"),
            api_version=_need(self.config.extra.get("api_version", ""), "Azure api_version"),
            timeout=float(self.config.extra.get("timeout_s", 30)), max_retries=0)


class BedrockProvider(LLMProvider):
    """Amazon Bedrock through the Converse API. Credentials come from the standard AWS chain (IAM role preferred)."""
    kind = "bedrock"
    capabilities = Capabilities(native_tools=True, embeddings=True, streaming=True,
                                notes="Feature support varies per Bedrock model; check the model card.")

    def chat(self, system, messages, *, model=None, temperature=0.2, max_tokens=500) -> LLMResult:
        boto3 = _sdk("boto3")
        mdl = _need(model or self.config.model, "Bedrock model id")
        client = boto3.client("bedrock-runtime", region_name=_need(self.config.region, "AWS region"))
        t0 = time.monotonic()
        try:
            resp = client.converse(
                modelId=mdl, system=[{"text": system}],
                messages=[{"role": m.role, "content": [{"text": m.content}]} for m in messages],
                inferenceConfig={"maxTokens": max_tokens, "temperature": temperature})
        except Exception as exc:  # noqa: BLE001
            raise ProviderError(f"Bedrock call failed: {exc}") from exc
        text = "".join(part.get("text", "") for part in resp["output"]["message"]["content"])
        usage = resp.get("usage", {})
        return LLMResult(text, usage.get("inputTokens", 0), usage.get("outputTokens", 0), mdl, self.kind,
                         int((time.monotonic() - t0) * 1000))


class GoogleProvider(LLMProvider):
    """Gemini via the google-genai SDK (Vertex AI when project/region are set, API key otherwise)."""
    kind = "google"
    capabilities = Capabilities(native_tools=True, embeddings=True, streaming=True)

    def chat(self, system, messages, *, model=None, temperature=0.2, max_tokens=500) -> LLMResult:
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise ProviderError("Python package 'google-genai' is not installed") from exc
        mdl = _need(model or self.config.model, "Gemini model id")
        project = self.config.extra.get("project")
        client = (genai.Client(vertexai=True, project=project, location=_need(self.config.region, "GCP region"))
                  if project else genai.Client(api_key=_need(self.config.api_key, "Google API key")))
        contents = [types.Content(role="user" if m.role == "user" else "model", parts=[types.Part(text=m.content)])
                    for m in messages]
        t0 = time.monotonic()
        try:
            resp = client.models.generate_content(
                model=mdl, contents=contents,
                config=types.GenerateContentConfig(system_instruction=system, temperature=temperature,
                                                   max_output_tokens=max_tokens))
        except Exception as exc:  # noqa: BLE001
            raise ProviderError(f"Google call failed: {exc}") from exc
        um = resp.usage_metadata
        return LLMResult(resp.text or "", getattr(um, "prompt_token_count", 0) or 0,
                         getattr(um, "candidates_token_count", 0) or 0, mdl, self.kind,
                         int((time.monotonic() - t0) * 1000))
