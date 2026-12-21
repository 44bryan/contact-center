"""Decodes downloaded Stitch previews into named PNG files and makes review sheets.

Run: python collect.py <tool-results folder> <map file with lines "NAME suffix">
"""
import base64
import json
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "previews" / "pages"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def main(results, mapping):
    OUT.mkdir(parents=True, exist_ok=True)
    names = []
    for line in pathlib.Path(mapping).read_text().split("\n"):
        if not line.strip():
            continue
        name, suffix = line.split()
        source = pathlib.Path(results) / f"mcp-stitch-download_file-{suffix}.txt"
        if source.exists():
            (OUT / f"{name}.png").write_bytes(base64.b64decode(json.loads(source.read_text())["image"]))
        if (OUT / f"{name}.png").exists():
            names.append(name)
    for number in range(0, len(names), 9):
        cells = "".join(f'<figure><figcaption>{n}</figcaption><img src="{(OUT / (n + ".png")).as_uri()}"></figure>'
                        for n in names[number:number + 9])
        sheet = pathlib.Path(tempfile.gettempdir()) / f"micei-sheet-{number // 9 + 1}.html"
        sheet.write_text('<style>body{margin:0;background:#334;display:grid;grid-template-columns:repeat(3,640px);gap:8px}'
                         'figure{margin:0;background:#fff;height:520px;overflow:hidden}figcaption{font:bold 16px system-ui;'
                         'background:#fd4;padding:2px 8px}img{width:640px;display:block}</style>' + cells, encoding="utf-8")
        png = HERE / "previews" / f"sheet-{number // 9 + 1}.png"
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        f"--user-data-dir={tempfile.gettempdir()}/micei-logo-render", "--window-size=1936,1576",
                        f"--screenshot={png}", sheet.as_uri()], check=True, capture_output=True, timeout=120)
    print(len(names), "previews,", (len(names) + 8) // 9, "sheets")


if __name__ == "__main__":
    main(*sys.argv[1:3])
