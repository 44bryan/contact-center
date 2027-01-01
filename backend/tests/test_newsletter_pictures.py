import base64
import io
import json
from types import SimpleNamespace

from PIL import Image

from tests.test_api import API, admin, client  # noqa: F401


def _jpeg(color=(30, 120, 160)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (1600, 900), color).save(buf, "JPEG")
    return buf.getvalue()


AI_ANSWER = json.dumps({"subject": "Protect your eyes this summer", "preheader": "Simple tips", "blocks": [
    {"type": "header", "text": "Summer eye care", "sub": ""},
    {"type": "image", "query": "sunglasses summer", "alt": "Sunglasses on a table"},
    {"type": "image", "query": "family outdoors", "alt": "A family outdoors"},   # two in a row: the second is dropped
    {"type": "text", "text": "Hello {{first_name}}"},
    {"type": "columns", "columns": ["Tip one", "Tip two"]},
    {"type": "button", "label": "Book", "url": "https://made-up.example"},
    {"type": "footer", "text": ""}]})


def _fake_provider(monkeypatch, seen):
    from app.ai.providers.base import LLMResult
    from app.services import ai_tasks

    class Fake:
        kind, capabilities, used = "openai_compatible", set(), None
        def __init__(self): self.rows = [object()]
        def chat(self, system, messages, **kw):
            seen["system"] = system
            return LLMResult(text=AI_ANSWER, input_tokens=1, output_tokens=1, model="m", provider="groq")
    monkeypatch.setattr(ai_tasks, "provider_for", lambda db, task, allow_external=False: Fake())
    monkeypatch.setattr(ai_tasks, "is_local", lambda row: False)


def _stock_stand_in(monkeypatch):
    import httpx
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "pexels_api_key", "k")
    monkeypatch.setattr(get_settings(), "public_base_url", "https://hospital.example")
    photo = lambda n: {"photographer": "Ann", "src": {"large": f"https://images.pexels.com/photos/{n}/p.jpeg"}}  # noqa: E731
    def get(url, params=None, headers=None, timeout=None, follow_redirects=None):
        if "api.pexels.com" in url:
            return SimpleNamespace(status_code=200, json=lambda: {"photos": [photo(1), photo(2)]}, content=b"")
        return SimpleNamespace(status_code=200, content=_jpeg(), json=lambda: {})
    monkeypatch.setattr(httpx, "get", get)


def test_the_draft_gets_the_chosen_colours_and_real_stock_photos(client, admin, monkeypatch):  # noqa: F811
    seen = {}
    _fake_provider(monkeypatch, seen)
    _stock_stand_in(monkeypatch)
    r = client.post(f"{API}/newsletter-studio/ai-draft", headers=admin, json={
        "description": "A newsletter about summer eye protection", "design": {"brand": "#A3224F", "accent": "#F9E0E8"}, "pictures": "stock"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert "#A3224F" in seen["system"] and "photo-library query" in seen["system"]          # the model is told the colours and that pictures are wanted
    kinds = [b["type"] for b in j["blocks"]]
    assert kinds.count("image") == 1 and kinds[:2] == ["header", "image"]                      # no two pictures in a row
    pic = j["blocks"][1]
    assert pic["source"] == "stock" and pic["url"].startswith("https://hospital.example/api/v1/public/newsletter-images/") and pic["alt"] == "Sunglasses on a table"
    assert j["credits"] == ["Photo by Ann on Pexels"]
    assert [b for b in j["blocks"] if b["type"] == "button"][0]["url"] == "https://micei.org"   # the model's made-up link is dropped; the hospital's own site is the starting point
    got = client.get(f"{API}/public/newsletter-images/{pic['url'].rsplit('/', 1)[1]}")
    assert got.status_code == 200 and Image.open(io.BytesIO(got.content)).size == (1200, 560)  # copied here, one wide shape, metadata gone


def test_without_a_photo_service_pictures_fall_back_to_drawings_never_empty(client, admin, monkeypatch):  # noqa: F811
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "pexels_api_key", "")
    monkeypatch.setattr(get_settings(), "image_api_key", "")
    _fake_provider(monkeypatch, {})
    assert client.get(f"{API}/newsletter-studio/picture-sources", headers=admin).json() == {"stock": False, "ai": False, "samples": True}
    j = client.post(f"{API}/newsletter-studio/ai-draft", headers=admin, json={"description": "A newsletter about summer eye protection", "pictures": "stock"}).json()
    pic = [b for b in j["blocks"] if b["type"] == "image"][0]
    assert pic["source"] == "sample" and pic["url"].endswith("sample-sunglasses.jpg") and j["pictures"] == "samples"
    none = client.post(f"{API}/newsletter-studio/ai-draft", headers=admin, json={"description": "A newsletter about summer eye protection", "pictures": "none"}).json()
    assert not [b for b in none["blocks"] if b["type"] == "image"]


def test_a_failing_photo_service_falls_back_and_another_picture_can_be_asked_for(client, admin, monkeypatch):  # noqa: F811
    import httpx
    _stock_stand_in(monkeypatch)
    first = client.post(f"{API}/newsletter-studio/find-picture", headers=admin, json={"query": "eye test", "mode": "stock", "variant": 0}).json()
    second = client.post(f"{API}/newsletter-studio/find-picture", headers=admin, json={"query": "eye test", "mode": "stock", "variant": 1}).json()
    assert first["source"] == second["source"] == "stock" and first["url"] != second["url"]
    def boom(*a, **k):
        raise httpx.ConnectError("down")
    monkeypatch.setattr(httpx, "get", boom)
    down = client.post(f"{API}/newsletter-studio/find-picture", headers=admin, json={"query": "eye test", "mode": "stock"}).json()
    assert down["source"] == "sample" and down["url"].endswith("sample-eyecare.jpg")
    assert client.post(f"{API}/newsletter-studio/find-picture", headers=admin, json={"query": "call +237 600 000 018", "mode": "stock"}).status_code == 422


def test_ai_made_pictures_use_the_image_service_and_only_download_from_the_photo_host(client, admin, monkeypatch):  # noqa: F811
    import httpx
    from app.core.config import get_settings
    from app.services import newsletter_images as pics
    s = get_settings()
    monkeypatch.setattr(s, "image_api_url", "https://images.example/v1/images/generations")
    monkeypatch.setattr(s, "image_api_key", "k")
    monkeypatch.setattr(s, "public_base_url", "https://hospital.example")
    sent = {}
    def post(url, json=None, headers=None, timeout=None):
        sent["body"] = json
        return SimpleNamespace(status_code=200, json=lambda: {"data": [{"b64_json": base64.b64encode(_jpeg((200, 40, 90))).decode()}]})
    monkeypatch.setattr(httpx, "post", post)
    out = client.post(f"{API}/newsletter-studio/find-picture", headers=admin, json={"query": "a heart made of leaves", "mode": "ai"}).json()
    assert out["source"] == "ai" and "no text" in sent["body"]["prompt"] and "heart made of leaves" in sent["body"]["prompt"]
    import pytest
    with pytest.raises(ValueError):
        pics._download("https://evil.example/x.jpg")
    with pytest.raises(ValueError):
        pics._download("http://images.pexels.com/x.jpg")


def test_the_draft_reader_copes_with_fences_reasoning_and_a_missing_title():
    import pytest
    from app.services import newsletter_studio as s
    fenced = "<think>let me plan {x}</think>Sure!\n```json\n" + AI_ANSWER + "\n```\nHope this helps."
    assert [b["type"] for b in s.ai_parse(fenced)["blocks"]][0] == "header"
    untitled = '{"subject": "Eye care", "blocks": [{"type": "TEXT", "text": "Hello"}]}'
    d = s.ai_parse(untitled)
    assert d["blocks"][0] == {"type": "header", "text": "Eye care", "sub": ""} and d["blocks"][1]["type"] == "text"
    with pytest.raises(ValueError, match="empty answer"):
        s.ai_parse("")
    with pytest.raises(ValueError, match="It answered"):
        s.ai_parse("I cannot help with that.")


def test_a_bad_first_answer_is_retried_once(client, admin, monkeypatch):  # noqa: F811
    from app.ai.providers.base import LLMResult
    from app.services import ai_tasks
    calls = []

    class Flaky:
        kind, capabilities, used = "openai_compatible", set(), None
        def __init__(self): self.rows = [object()]
        def chat(self, system, messages, **kw):
            calls.append(len(messages))
            return LLMResult(text="Sorry, here is a description instead." if len(calls) == 1 else AI_ANSWER, input_tokens=1, output_tokens=1, model="m", provider="groq")
    monkeypatch.setattr(ai_tasks, "provider_for", lambda db, task, allow_external=False: Flaky())
    monkeypatch.setattr(ai_tasks, "is_local", lambda row: False)
    r = client.post(f"{API}/newsletter-studio/ai-draft", headers=admin, json={"description": "A newsletter about summer eye protection", "pictures": "none"})
    assert r.status_code == 200 and calls == [1, 3] and r.json()["blocks"][0]["type"] == "header"


def test_a_test_email_may_go_out_before_the_button_links_are_chosen(client, admin):  # noqa: F811
    from tests.test_newsletter_studio import new_newsletter
    nid = new_newsletter(client, admin)
    blocks = [{"type": "header", "text": "Hi", "sub": ""}, {"type": "button", "label": "Book", "url": ""}, {"type": "footer", "text": ""}]
    assert client.put(f"{API}/newsletters/{nid}/design", headers=admin, json={"blocks": blocks}).status_code == 200
    r = client.post(f"{API}/newsletters/{nid}/test-send", headers=admin, json={"to": "anyone@example.org"})
    assert r.status_code == 200, r.text


def test_a_search_with_no_result_tries_simpler_words_then_the_newsletter_topic(monkeypatch):
    from app.services import newsletter_images as pics
    tried = []
    monkeypatch.setattr(pics, "stock_photo", lambda q, v=0: tried.append(q) or ({"url": "u", "source": "stock", "credit": "c"} if q == "glaucoma screening" else None))
    got = pics.choose("friendly optician checking patient eyes", "", "stock", 0, "glaucoma screening")
    assert got["source"] == "stock" and tried == ["friendly optician checking patient eyes", "friendly optician", "glaucoma screening"]


def test_placeholders_in_the_subject_are_filled():
    from app.services import newsletter_studio as s
    assert s.fill_subject("Happy New Year {{first_name}} from {{hospital}}!", {"hospital": "MICEI"}, {"first_name": "Ann"}) == "Happy New Year Ann from MICEI!"


def test_described_colours_are_used_and_kept_readable():
    from app.services import newsletter_studio as s
    got = s.ai_parse(json.dumps({"subject": "x", "colours": {"brand": "#FFD700", "accent": "#222222", "background": "nonsense"},
                                 "blocks": [{"type": "header", "text": "x"}]}))["design"]
    assert set(got) == {"brand", "accent"}
    assert s.contrast(got["brand"], "#FFFFFF") >= 4.5 and s.contrast(got["accent"], s.DEFAULT_DESIGN["ink"]) >= 4.5
    assert s.asks_for_colours("candles in warm gold") and s.asks_for_colours("des bougies dorées") and not s.asks_for_colours("a screening day with candles")
