"""Writes the review page and route tracker from the previews in previews/pages.

Run: python package.py   (after collect.py)
"""
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = "https://stitch.google.com/projects/6803300725859442158"
PROPOSED = {"F01": "Email mailbox", "F02": "Newsletter studio", "F03": "Campaign calendar and audiences",
            "F04": "Channel configuration", "M03": "Phone: email composer"}
EXTRA = {"M04": "Phone: newsletter editor", "M05": "Phone: reports", "M06": "Phone: users",
         "T01": "Tablet: inbox", "T02": "Tablet: reports", "T03": "Tablet: newsletter editor", "T04": "Tablet: users"}
# Narrow-screen layouts per route number.
NARROW = {1: ["m-overview"], 2: ["m-inbox", "T01"], 12: ["M04", "T03"], 22: ["M05", "T02"], 30: ["M06", "T04"]}
EARLIER = [("shell", "Application shell"), ("appearance", "Themes and appearance"), ("system", "Design system"),
           ("m-overview", "Phone: overview"), ("m-inbox", "Phone: conversation")]


def figure(path, title):
    return (f'<figure><figcaption>{title}</figcaption><a href="{path}">'
            f'<img loading="lazy" src="{path}" alt="{title}"></a></figure>')


def section(title, figures):
    return f"<h2>{title}</h2><main>{''.join(figures)}</main>"


def main():
    app = (HERE.parents[2] / "frontend/src/App.tsx").read_text(encoding="utf-8")
    routes = re.findall(r'path:\s*"(/[^"]*)",\s*label:\s*"([^"]+)"', app)
    assert len(routes) == 36, f"route list changed ({len(routes)}); check the page numbering"
    screens = [(f"P{i:02}", path, label) for i, (path, label) in enumerate(routes, 1)]
    screens += [("P37", "login", "Sign in"), ("P38", "login", "Two-step verification and session states")]

    pages = HERE / "previews" / "pages"
    have = {p.stem for p in pages.glob("*.png")}
    have |= {n for n, _ in EARLIER if (HERE / "previews" / f"{n}.png").exists()}

    body = (section("Every page of the application", [figure(f"previews/pages/{c}.png", f"{label} ({path})")
                                                      for c, path, label in screens if c in have])
            + section("Proposed, not built: needs backend work", [figure(f"previews/pages/{c}.png", t)
                                                                  for c, t in PROPOSED.items() if c in have])
            + section("Phone and tablet", [figure(f"previews/pages/{c}.png", t) for c, t in EXTRA.items() if c in have])
            + section("Shell, themes and design system", [figure(f"previews/{n}.png", t) for n, t in EARLIER if n in have]))
    (HERE / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>MICEI Connect AI: design review</title><style>'
        'body{margin:0;padding:32px;font:14px system-ui;background:#F1F5F9;color:#102A43}h2{margin-top:40px}'
        'main{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:24px;align-items:start}'
        'figure{margin:0;background:#fff;border:1px solid #DCE4EC;border-radius:10px;padding:12px}'
        'figcaption{font-weight:600;margin-bottom:8px}img{width:100%;max-height:520px;object-fit:cover;object-position:top}</style>'
        f'<h1>MICEI Connect AI: design review</h1><p><a href="{PROJECT}">Stitch project</a> · '
        '<a href="brand/review.png">Logo</a> · <a href="themes.json">Theme tokens</a> · '
        '<a href="IMPLEMENTATION_PLAN.md">Implementation plan</a></p>'
        '<p>Names and figures are invented samples. Click a preview to see it full size.</p>' + body, encoding="utf-8")

    rows = []
    for code, path, label in screens:
        narrow = [n for n in NARROW.get(int(code[1:]), []) if n in have]
        rows.append(f"| `{path}` | {label} | {code if code in have else 'Missing'} | {', '.join(narrow) or 'Build step 9'} |")
    missing = [c for c, _, _ in screens if c not in have]
    (HERE / "TRACKER.md").write_text(
        f"# Stitch design tracker\n\nProject: {PROJECT}\n\n"
        "Waiting for final approval. No frontend or backend code has been changed.\n\n"
        "## Known limits of the designs\n\n"
        "- Page screens show content only. The one shared sidebar and top bar is added at build time.\n"
        "- The tablet screens draw their own slim icon rails, which differ from each other. The shell board is the reference.\n"
        "- The canvas keeps older versions of edited screens. The review page shows the latest.\n"
        "- Only the Clinical Teal light theme is drawn page by page. The other themes are defined in `themes.json`.\n"
        "- The design system sheet shows some colours that differ from `themes.json`, and mentions offline drafts, which do not exist.\n"
        "- There is no clickable prototype.\n"
        "- Logo wordmarks are live text with the font embedded, not outlined paths.\n\n"
        f"## Routes ({len(routes)} plus sign-in)\n\n| Route | Page | Desktop | Phone or tablet design |\n|---|---|---|---|\n"
        + "\n".join(rows) + "\n\n## Proposed, needs backend work\n\n"
        + "".join(f"- {c}: {t}\n" for c, t in PROPOSED.items()), encoding="utf-8")
    print(len(have), "previews; missing:", missing or "none")


if __name__ == "__main__":
    main()
