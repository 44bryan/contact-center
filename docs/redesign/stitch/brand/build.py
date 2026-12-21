"""Builds the three MICEI Connect AI logo concepts as SVG and PNG, plus a review sheet.

Run: python build.py   (needs Google Chrome or Edge for the PNG export)
"""
import base64
import pathlib
import shutil
import subprocess
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
FONT = ROOT / "frontend/src/assets/fonts/atkinson-hyperlegible-next-latin-wght-normal.woff2"
TEAL, NAVY, LIGHT_TEAL, WHITE = "#0F766E", "#102A43", "#2DD4BF", "#FFFFFF"


def mark(concept, ink, accent, hole=WHITE):
    """Symbol on a 48 x 48 grid."""
    if concept == "a":  # an eye that is also a speech bubble
        return (
            f'<path fill="{accent}" d="M3 23C9.5 13 16.5 9 24 9s14.5 4 21 14c-6.5 10-13.5 14-21 14'
            f'-2.7 0-5.3-.5-7.9-1.600L6.5 41.5l2.9-10.2C7.1 29.100 5 26.300 3 23Z"/>'
            f'<circle cx="24" cy="23" r="9.5" fill="{hole}"/>'
            f'<circle cx="24" cy="23" r="5.500" fill="{ink}"/>'
        )
    if concept == "b":  # Landolt C optotype with a message node in the gap
        return (
            f'<path fill="{ink}" d="M43.400 19.200A20 20 0 1 0 43.400 28.800H31.300A8.600 8.600 0 1 1 31.300 19.200Z"/>'
            f'<circle cx="39.500" cy="24" r="4.800" fill="{accent}"/>'
        )
    # c: pupil with signal arcs that close into an eye
    return (
        f'<g fill="none" stroke-width="4.4" stroke-linecap="round">'
        f'<path stroke="{ink}" d="M14.500 9.500C8 13 4 18.200 3 24c1 5.800 5 11 11.500 14.500"/>'
        f'<path stroke="{ink}" d="M33.500 9.500C40 13 44 18.200 45 24c-1 5.800-5 11-11.500 14.500"/>'
        f'<path stroke="{accent}" d="M16 17.500c-2.200 1.800-3.400 4-3.400 6.500s1.200 4.700 3.400 6.500"/>'
        f'<path stroke="{accent}" d="M32 17.500c2.200 1.800 3.400 4 3.400 6.500s-1.200 4.700-3.400 6.500"/></g>'
        f'<circle cx="24" cy="24" r="5.800" fill="{accent}"/>'
    )


def svg(width, height, body, font=False):
    style = ""
    if font:
        data = base64.b64encode(FONT.read_bytes()).decode()
        style = f"<style>@font-face{{font-family:A;src:url(data:font/woff2;base64,{data})}}text{{font-family:A}}</style>"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="MICEI Connect AI">{style}{body}</svg>'
    )


def word(x, y, size, ink, accent, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="650" text-anchor="{anchor}" fill="{ink}">'
        f'MICEI Connect <tspan fill="{accent}">AI</tspan></text>'
    )


def files(c):
    light = (NAVY, TEAL, WHITE)
    dark = (WHITE, LIGHT_TEAL, NAVY)
    mono = (NAVY, NAVY, WHITE)
    out = {
        "symbol": svg(48, 48, mark(c, *light)),
        "symbol-on-dark": svg(48, 48, mark(c, *dark)),
        "symbol-mono": svg(48, 48, mark(c, *mono)),
        "favicon": svg(48, 48, f'<rect width="48" height="48" rx="10" fill="{NAVY}"/>'
                       f'<g transform="translate(3 3) scale(.875)">{mark(c, *dark)}</g>'),
        "app-icon": svg(512, 512, f'<rect width="512" height="512" rx="112" fill="{NAVY}"/>'
                        f'<g transform="translate(88 88) scale(7)">{mark(c, *dark)}</g>'),
    }
    for name, (ink, accent, hole) in (("horizontal", light), ("horizontal-on-dark", dark), ("horizontal-mono", mono)):
        out[name] = svg(264, 48, mark(c, ink, accent, hole) + word(60, 31.5, 23, ink, accent), font=True)
    out["compact"] = svg(
        144, 100,
        f'<g transform="translate(48 4)">{mark(c, *light)}</g>'
        f'<text x="72" y="74" font-size="21" font-weight="700" text-anchor="middle" fill="{NAVY}">MICEI</text>'
        f'<text x="72" y="93" font-size="13" font-weight="600" text-anchor="middle" fill="{TEAL}">Connect AI</text>',
        font=True,
    )
    return out


def shoot(browser, page, png, width, height):
    subprocess.run(
        [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
         f"--user-data-dir={tempfile.gettempdir()}/micei-logo-render",
         f"--window-size={width},{height}", f"--screenshot={png}", page.as_uri()],
        check=True, capture_output=True, timeout=90,
    )


ENDORSEMENT = "Magrabi ICO Cameroon Eye Institute"


def final(browser):
    """The chosen identity (concept B): every variant as SVG and PNG."""
    folder = HERE / "final"
    folder.mkdir(exist_ok=True)
    made = files("b")
    made["app-icon-light"] = svg(512, 512, f'<rect width="512" height="512" rx="112" fill="{WHITE}"/>'
                                 f'<g transform="translate(88 88) scale(7)">{mark("b", NAVY, TEAL)}</g>')
    for name, ink, accent in (("endorsed", NAVY, TEAL), ("endorsed-on-dark", WHITE, LIGHT_TEAL)):
        made[name] = svg(300, 60, f'<g transform="translate(0 6)">{mark("b", ink, accent)}</g>'
                         + word(60, 29, 23, ink, accent)
                         + f'<text x="60" y="49" font-size="12" fill="{ink}">{ENDORSEMENT}</text>', font=True)
    for name, text in made.items():
        (folder / f"{name}.svg").write_text(text, encoding="utf-8")
        w, h = (int(v) for v in text.split('viewBox="0 0 ')[1].split('"')[0].split())
        scale = 1 if w >= 512 else 16 if w == 48 else 4
        page = folder / "_render.html"
        page.write_text(f'<style>body{{margin:0}}img{{display:block}}</style>'
                        f'<img src="{name}.svg" width="{w * scale}" height="{h * scale}">', encoding="utf-8")
        shoot(browser, page, folder / f"{name}.png", w * scale, h * scale)
        page.unlink()
    for size in (16, 32, 180, 512):
        page = folder / "_render.html"
        page.write_text(f'<style>body{{margin:0}}img{{display:block}}</style>'
                        f'<img src="favicon.svg" width="{size}" height="{size}">', encoding="utf-8")
        shoot(browser, page, folder / f"favicon-{size}.png", size, size)
        page.unlink()


def main():
    browser = shutil.which("chrome") or next(
        p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
        if pathlib.Path(p).exists())
    final(browser)
    names = {"a": "A  Eye Bubble", "b": "B  Landolt Signal", "c": "C  Iris Signal"}
    columns = ""
    for c, title in names.items():
        folder = HERE / f"concept-{c}"
        folder.mkdir(exist_ok=True)
        made = files(c)
        for name, text in made.items():
            (folder / f"{name}.svg").write_text(text, encoding="utf-8")
        for name, scale in (("symbol", 16), ("horizontal", 4), ("app-icon", 1), ("favicon", 1)):
            w, h = (int(v) for v in made[name].split('viewBox="0 0 ')[1].split('"')[0].split())
            page = folder / "_render.html"
            page.write_text(f'<style>body{{margin:0}}img{{display:block}}</style>'
                            f'<img src="{name}.svg" width="{w * scale}" height="{h * scale}">', encoding="utf-8")
            shoot(browser, page, folder / f"{name}.png", w * scale, h * scale)
            page.unlink()
        img = lambda n, w: f'<img src="concept-{c}/{n}.svg" width="{w}">'
        columns += (
            f'<section><h2>{title}</h2><div class="box big">{img("symbol", 150)}</div>'
            f'<div class="box">{img("horizontal", 330)}</div>'
            f'<div class="box dark">{img("horizontal-on-dark", 330)}</div>'
            f'<div class="box">{img("horizontal-mono", 264)}</div>'
            f'<div class="box">{img("compact", 144)}{img("app-icon", 96)}</div>'
            f'<div class="box">{img("favicon", 32)}{img("favicon", 16)}{img("symbol", 24)}{img("symbol-mono", 24)}</div></section>'
        )
    sheet = HERE / "review.html"
    sheet.write_text(
        '<!doctype html><meta charset="utf-8"><title>MICEI Connect AI logo concepts</title><style>'
        f'body{{margin:0;padding:32px;background:#F1F5F9;color:{NAVY};font:14px system-ui}}h1{{margin:0 0 20px}}'
        'main{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}'
        '.box{display:flex;align-items:center;justify-content:center;gap:28px;background:#fff;'
        'border:1px solid #DCE4EC;border-radius:10px;padding:22px;margin-bottom:12px}'
        f'.big{{height:200px}}.dark{{background:{NAVY}}}</style>'
        f'<h1>MICEI Connect AI: three logo concepts</h1><main>{columns}</main>',
        encoding="utf-8",
    )
    shoot(browser, sheet, HERE / "review.png", 1440, 1000)


if __name__ == "__main__":
    main()
