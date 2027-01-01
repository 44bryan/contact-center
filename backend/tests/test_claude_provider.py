from types import SimpleNamespace

import pytest

from app.ai.providers import real
from app.ai.providers.base import ProviderError


def _run(monkeypatch, model, stop="end_turn", text="Hello"):
    sent = {}

    def create(**kw):
        sent.update(kw)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=text)] if text else [], stop_reason=stop, model=model,
                               usage=SimpleNamespace(input_tokens=1, output_tokens=1))

    fake = SimpleNamespace(Anthropic=lambda **kw: SimpleNamespace(messages=SimpleNamespace(create=create)))
    monkeypatch.setattr(real, "_sdk", lambda name: fake)
    provider = real.AnthropicProvider.__new__(real.AnthropicProvider)
    provider.config = SimpleNamespace(api_key="k", model=model, extra={})
    return sent, provider.chat("sys", [SimpleNamespace(role="user", content="hi")], temperature=0.2, max_tokens=500)


def test_current_models_get_no_temperature_and_room_to_think(monkeypatch):
    sent, out = _run(monkeypatch, "claude-sonnet-5-6")
    assert "temperature" not in sent and sent["max_tokens"] == 4000 and out.text == "Hello"
    assert sent["extra_body"] == {"output_config": {"effort": "low"}, "fallbacks": "default"}


def test_older_models_get_no_new_settings(monkeypatch):
    sent, _ = _run(monkeypatch, "claude-haiku-4-5")
    assert "temperature" not in sent and "extra_body" not in sent and sent["max_tokens"] == 500


@pytest.mark.parametrize("stop,text", [("refusal", "part"), ("max_tokens", "")])
def test_a_refusal_or_empty_answer_is_an_error(monkeypatch, stop, text):
    with pytest.raises(ProviderError):
        _run(monkeypatch, "claude-sonnet-5-6", stop, text)
