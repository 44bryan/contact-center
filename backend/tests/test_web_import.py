"""Website import: public addresses only, same site only, drafts only, preview before saving."""
import pytest

from tests.test_api import API, admin, client  # noqa: F401

HTML = """<html><head><title>Cataract surgery | MICEI</title></head><body><nav><a href="/other">Menu</a></nav>
<h1>Cataract surgery</h1><p>%s</p><a href="/other">other</a><a href="https://evil.example.com/x">out</a><script>var secret=1</script></body></html>""" % ("The hospital offers cataract surgery with modern equipment. " * 8)


def test_parse_and_crawl_stay_on_the_site(monkeypatch):
    from app.services import web_import as w
    title, text, links = w.parse(HTML)
    assert title == "Cataract surgery" and "secret" not in text and "Menu" not in text and "modern equipment" in text
    monkeypatch.setattr(w, "check_public", lambda url: url)
    seen = []

    def fetch(url):
        seen.append(url)
        return url, HTML if "other" not in url else "<html><body><p>short</p></body></html>"
    pages = w.crawl("https://micei.org", 5, fetch=fetch)
    assert len(pages) == 1 and pages[0]["category"] == "Cataract surgery information"
    assert not any("evil.example.com" in u for u in seen)


def test_private_addresses_are_refused():
    from app.services import web_import as w
    for bad in ("http://127.0.0.1/", "http://localhost:8000/", "ftp://example.com/", "http://169.254.169.254/latest"):
        with pytest.raises(w.UnsafeAddress):
            w.check_public(bad)


def test_route_previews_then_saves_drafts(client, admin, monkeypatch):  # noqa: F811
    from app.services import web_import as w
    monkeypatch.setattr(w, "crawl", lambda url, n=25: [{"url": "https://micei.org/cataract-test", "title": "Cataract test page", "text": "Cataract surgery is offered here. " * 20, "language": "en", "category": "Cataract surgery information"}])
    prev = client.post(f"{API}/knowledge/import-website", headers=admin, json={"url": "https://micei.org"}).json()
    assert prev["committed"] is False and prev["created"] == 0 and prev["pages"][0]["status"] == "new"
    assert client.post(f"{API}/knowledge/import-website", headers=admin, json={"url": "https://micei.org", "commit": True}).status_code == 422  # must confirm
    done = client.post(f"{API}/knowledge/import-website", headers=admin, json={"url": "https://micei.org", "commit": True, "confirm_own": True}).json()
    assert done["created"] == 1
    docs = client.get(f"{API}/knowledge/documents?limit=200", headers=admin).json()["items"]
    mine = next(d for d in docs if d["source_filename"] == "https://micei.org/cataract-test")
    assert mine["status"] == "draft"  # never live until a person publishes it
    again = client.post(f"{API}/knowledge/import-website", headers=admin, json={"url": "https://micei.org", "commit": True, "confirm_own": True}).json()
    assert again["created"] == 0 and again["pages"][0]["status"] == "already imported"
