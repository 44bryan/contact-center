"""Read the pages of the hospital's own website into draft Knowledge Base documents. Nothing is published: staff review each draft first.
Only public http(s) addresses on the same website are read; private or internal addresses are refused."""
from __future__ import annotations

import ipaddress
import re
import socket
from html.parser import HTMLParser
from urllib.parse import urldefrag, urljoin, urlsplit

import httpx

MAX_PAGES = 40
MAX_BYTES = 1_500_000
MIN_TEXT = 250
SKIP_PATH = re.compile(r"(/produit/|/product/|/shop|/doctor/|/doctors|/team/|/shop-|/checkout|/my-account|/wishlist|/wp-|/feed|/xmlrpc|/category/|/tag/|/author/|/comments|/search|/cart|/login|\.(pdf|jpe?g|png|gif|webp|svg|zip|docx?|xlsx?|mp4|mp3|css|js|ico|xml)$)", re.I)
SKIP_TAGS = {"script", "style", "noscript", "nav", "header", "footer", "form", "aside", "svg", "iframe", "button", "select", "option"}
BLOCK = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "div", "section", "article", "br", "td", "th"}


class UnsafeAddress(ValueError):
    pass


def check_public(url: str) -> str:
    """The URL, if it is an http(s) address that resolves only to public internet addresses."""
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise UnsafeAddress("Enter a web address that starts with http:// or https://")
    try:
        infos = socket.getaddrinfo(parts.hostname, parts.port or (443 if parts.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise UnsafeAddress("That website could not be found") from None
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            raise UnsafeAddress("That address is not a public website")
    return url


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.h1, self.links, self.lines = "", "", [], []
        self._skip, self._in_title, self._cur, self._head = 0, False, [], None

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS:
            self._skip += 1
        if tag == "title":
            self._in_title = True
        if tag == "a" and not self._skip:
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)
        if tag == "a" and self._skip:  # menus: links still count for discovery
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)
        if tag in BLOCK:
            self._flush()
            self._head = tag if tag in ("h1", "h2", "h3", "h4") else None

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS and self._skip:
            self._skip -= 1
        if tag == "title":
            self._in_title = False
        if tag in BLOCK:
            self._flush()

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            self._cur.append(data)

    def _flush(self):
        text = re.sub(r"\s+", " ", "".join(self._cur)).strip()
        self._cur = []
        if len(text) < 2:
            return
        if self._head == "h1" and not self.h1:
            self.h1 = text
        self.lines.append(("## " + text) if self._head in ("h2", "h3", "h4") else text)
        self._head = None


def _clean_title(title: str, site: str) -> str:
    t = re.sub(r"\s+", " ", title).strip()
    t = re.split(r"\s[\|–—-]\s", t)[0].strip() or t
    return t[:200] or site


def parse(html: str) -> tuple[str, str, list[str]]:
    p = _Page()
    p.feed(html)
    p._flush()
    seen, out = set(), []
    for line in p.lines:  # a menu or banner repeated on many lines is dropped
        if line in seen:
            continue
        seen.add(line)
        out.append(line)
    return (p.h1 or p.title).strip(), "\n\n".join(out), p.links


def _same_site(host: str, root: str) -> bool:
    strip = lambda h: h.lower().removeprefix("www.")  # noqa: E731
    return strip(host) == strip(root)


def category_for(url: str, text: str) -> str:
    u = (url + " " + text[:600]).lower()
    for words, cat in ((("optical", "optique"), "Optical shop"), (("pharmacy", "pharmacie"), "Pharmacy"), (("cataract", "cataracte"), "Cataract surgery information"),
                       (("retina", "rétine"), "Retina services"), (("glaucoma", "glaucome"), "Glaucoma services"), (("pediatric", "paediatric", "pédiatr"), "Paediatric ophthalmology"),
                       (("outreach",), "Outreach programmes"), (("contact", "location", "adresse"), "Hospital locations and directions"), (("appointment", "rendez-vous"), "Appointment procedures"),
                       (("department", "service"), "Consultation services"), (("investigation", "imaging", "imagerie"), "Diagnostic investigations")):
        if any(w in u for w in words):
            return cat
    return "Hospital overview"


def crawl(root_url: str, max_pages: int = MAX_PAGES, fetch=None) -> list[dict]:
    """Pages of the same website: [{url, title, text, language, category}]. `fetch(url)` returns (final_url, html) and is replaceable in tests."""
    check_public(root_url)
    root_host = urlsplit(root_url).hostname or ""
    client = httpx.Client(timeout=15, follow_redirects=False, headers={"User-Agent": "MICEI-Knowledge-Import/1.0"})

    def get(url: str):
        for _ in range(4):  # follow a few redirects ourselves, re-checking every address
            check_public(url)
            r = client.get(url)
            if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("location"):
                url = urljoin(url, r.headers["location"])
                if not _same_site(urlsplit(url).hostname or "", root_host):
                    return url, ""
                continue
            ctype = r.headers.get("content-type", "")
            if r.status_code != 200 or "html" not in ctype or len(r.content) > MAX_BYTES:
                return url, ""
            return url, r.text
        return url, ""

    fetch = fetch or get
    todo, seen, pages = [root_url], set(), []
    while todo and len(pages) < max_pages and len(seen) < max_pages * 3:
        url = urldefrag(todo.pop(0))[0].rstrip("/") or root_url
        if url in seen:
            continue
        seen.add(url)
        try:
            final, html = fetch(url)
        except (httpx.HTTPError, UnsafeAddress):
            continue
        if not html:
            continue
        title, text, links = parse(html)
        for href in links:
            nxt = urldefrag(urljoin(final, href))[0]
            sp = urlsplit(nxt)
            if sp.query:  # list pages (?pagenum=2) repeat the same content
                continue
            if sp.scheme in ("http", "https") and _same_site(sp.hostname or "", root_host) and not SKIP_PATH.search(sp.path) and nxt.rstrip("/") not in seen:
                todo.append(nxt)
        if len(text) < MIN_TEXT or re.search(r"X{3}[\s-]*X{3}", text):  # too short, or contains a placeholder such as +237 XXX XXX XXX
            continue
        lang = "fr" if re.search(r"/fr(/|$)", urlsplit(final).path) else "en"
        pages.append({"url": final, "title": _clean_title(title, root_host), "text": text[:60_000], "language": lang, "category": category_for(final, text)})
    return pages
