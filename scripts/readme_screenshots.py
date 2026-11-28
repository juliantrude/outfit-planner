"""Regenerate the README screenshots: python scripts/readme_screenshots.py

Builds a demo wardrobe from seed/outfits.json with drawn garment pictures
(no real photos), starts the app on it, sets some state and screenshots the
tablet UI with Playwright and the system Chromium:

    uv run --with playwright python scripts/readme_screenshots.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "seed" / "outfits.json"
OUT = ROOT / "assets" / "readme"
PORT = 8799
BASE = f"http://127.0.0.1:{PORT}"

COLORS = [  # keyword -> fabric colour, first match wins
    ("schwar", (38, 38, 42)), ("dunkel blau", (34, 48, 84)), ("dunkelblau", (34, 48, 84)),
    ("himmelblau", (140, 180, 220)), ("waidblau", (60, 90, 150)), ("dunkel rot", (110, 30, 40)),
    ("krapprot", (160, 60, 45)), ("rot", (170, 40, 45)), ("grün", (70, 110, 70)),
    ("beige", (200, 180, 140)), ("natur", (220, 205, 175)), ("cognac", (150, 90, 45)),
    ("braun", (110, 70, 40)), ("leder", (90, 55, 35)), ("grau", (130, 130, 135)),
    ("hell", (205, 210, 215)), ("wiess", (235, 235, 230)), ("weiss", (235, 235, 230)),
    ("jeans", (70, 95, 140)), ("camo", (95, 105, 70)), ("dunkel", (50, 52, 60)),
    ("silber", (190, 195, 200)),
]
SHAPES = [  # keyword -> silhouette
    ("hose", "pants"), ("jeans mit", "pants"), ("jeans nomal", "pants"), ("jeans hell", "pants"),
    ("gamasch", "pants"), ("stiefel", "boot"), ("gürtel", "belt"), ("tasche", "bag"),
    ("anhänger", "ring"), ("armreif", "ring"), ("fibel", "ring"), ("kappe", "cap"),
    ("schal", "scarf"), ("umhang", "coat"), ("mantel", "coat"), ("trench", "coat"),
    ("weste", "vest"),
]


def pick(name: str, table, default):
    low = name.lower()
    return next((v for k, v in table if k in low), default)


def garment(name: str, size: int = 600) -> Image.Image:
    color = pick(name, COLORS, (120, 110, 100))
    shape = pick(name, SHAPES, "top")
    im = Image.new("RGB", (size, size), (236, 233, 228))
    d = ImageDraw.Draw(im)
    s = size / 100
    P = lambda pts: [(x * s, y * s) for x, y in pts]  # noqa: E731
    edge = tuple(max(0, c - 35) for c in color)
    kw = {"fill": color, "outline": edge, "width": int(1.5 * s)}
    if shape == "pants":
        d.polygon(P([(30, 12), (70, 12), (74, 90), (56, 90), (50, 38), (44, 90), (26, 90)]), **kw)
    elif shape == "coat":
        d.polygon(P([(36, 10), (64, 10), (84, 22), (88, 72), (76, 72), (74, 40), (72, 92), (28, 92),
                     (26, 40), (24, 72), (12, 72), (16, 22)]), **kw)
        d.line(P([(50, 14), (50, 92)]), fill=edge, width=int(1.5 * s))
    elif shape == "vest":
        d.polygon(P([(34, 12), (44, 12), (50, 30), (56, 12), (66, 12), (74, 30), (72, 82), (28, 82), (26, 30)]), **kw)
    elif shape == "boot":
        d.polygon(P([(36, 14), (56, 14), (56, 66), (82, 74), (82, 86), (36, 86)]), **kw)
    elif shape == "belt":
        d.rectangle(P([(10, 44), (90, 56)]), **kw)
        d.rectangle(P([(44, 40), (58, 60)]), outline=(190, 170, 110), width=int(2 * s))
    elif shape == "bag":
        d.rounded_rectangle(P([(24, 34), (76, 80)]), radius=8 * s, **kw)
        d.line(P([(30, 34), (50, 14), (70, 34)]), fill=edge, width=int(2 * s))
    elif shape == "ring":
        d.ellipse(P([(26, 26), (74, 74)]), outline=color, width=int(7 * s))
    elif shape == "cap":
        d.chord(P([(22, 30), (78, 86)]), 180, 360, **kw)
    elif shape == "scarf":
        d.polygon(P([(20, 20), (80, 20), (80, 36), (62, 36), (62, 90), (48, 90), (48, 36), (20, 36)]), **kw)
    else:  # top: shirt, pullover, jacket
        d.polygon(P([(36, 14), (64, 14), (86, 28), (78, 44), (70, 38), (70, 86), (30, 86), (30, 38),
                     (22, 44), (14, 28)]), **kw)
        if any(k in name.lower() for k in ("hemd", "jacke", "shirt")):
            d.line(P([(50, 16), (50, 86)]), fill=edge, width=int(1.5 * s))
    return im


def collage(items: list[str], size: int = 900) -> Image.Image:
    n = len(items)
    cols = 2 if n <= 4 else 3
    rows = -(-n // cols)
    cell = size // cols
    im = Image.new("RGB", (cols * cell, rows * cell), (250, 248, 244))
    for i, name in enumerate(items):
        tile = garment(name, cell - 12)
        im.paste(tile, ((i % cols) * cell + 6, (i // cols) * cell + 6))
    return im


def build(root: Path) -> None:
    manifest = json.loads(SEED.read_text(encoding="utf-8"))
    for o in manifest["outfits"]:
        names = [Path(i["file"]).stem for i in o["items"]]
        for i in o["items"]:
            p = root / i["file"]
            p.parent.mkdir(parents=True, exist_ok=True)
            if not p.exists():
                garment(Path(i["file"]).stem).save(p, format="PNG" if p.suffix.lower() == ".png" else "JPEG")
        p = root / o["image"]
        p.parent.mkdir(parents=True, exist_ok=True)
        collage(names).save(p, format="JPEG", quality=88)
    shutil.copy(SEED, root / "outfits.json")


def call(method: str, path: str, body: dict | None = None):
    req = urllib.request.Request(BASE + path, method=method,
                                 data=json.dumps(body).encode() if body else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def main() -> None:
    from playwright.sync_api import sync_playwright

    tmp = Path(tempfile.mkdtemp(prefix="garderobe-demo-"))
    build(tmp / "garderobe")
    env = {**os.environ, "GARDEROBE_DIR": str(tmp / "garderobe"), "DATA_DIR": str(tmp / "data")}
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "outfit_planner.app:create_app", "--factory",
                               "--port", str(PORT)], env=env, cwd=ROOT)
    try:
        for _ in range(50):
            try:
                call("GET", "/api/health")
                break
            except OSError:
                time.sleep(0.2)
        items = {i["name"]: i for i in call("GET", "/api/items")}
        hose = items["hose dunkel skinny"]
        call("PATCH", f"/api/items/{hose['id']}", {"status": "waesche"})
        outfits = call("GET", "/api/outfits")
        for o in outfits[:2] + outfits[6:7]:
            call("PATCH", f"/api/outfits/{o['id']}", {"favorite": True})
        detail = next(o for o in outfits if o["name"] == "Cognac und Bordeaux")

        OUT.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
            page = browser.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=1.5)
            shots = {
                "screenshot-outfits.png": "#/outfits/Kreuzfahrt%20Mittelmeer",
                "screenshot-outfit.png": f"#/outfit/{detail['id']}",
                "screenshot-item.png": f"#/item/{hose['id']}",
                "screenshot-items.png": "#/items",
            }
            for file, route in shots.items():
                page.goto(f"{BASE}/{route}")
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(400)
                page.screenshot(path=str(OUT / file))
            browser.close()
    finally:
        server.terminate()
        server.wait()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
