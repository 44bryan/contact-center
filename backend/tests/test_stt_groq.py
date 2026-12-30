def _fresh():
    from app.core.config import get_settings
    get_settings.cache_clear()
    try:
        return get_settings()
    finally:
        get_settings.cache_clear()


def test_groq_voice_notes_are_off_until_the_hospital_asks_for_them(monkeypatch):
    from app.core.config import get_settings
    for k in ("STT_API_URL", "STT_API_KEY", "STT_MODEL", "STT_PROVIDER"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "k")
    assert _fresh().stt_api_url == ""                      # a chat key alone never sends voice notes anywhere
    monkeypatch.setenv("STT_PROVIDER", "groq")
    s = _fresh()
    assert s.stt_api_url.endswith("/audio/transcriptions") and s.stt_api_key == "k" and s.stt_model == "whisper-large-v3-turbo"
