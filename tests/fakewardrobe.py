"""Build a fake wardrobe folder with dummy images for every path in the seed manifest."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from PIL import Image

SEED = Path(__file__).resolve().parent.parent / "seed" / "outfits.json"
EXTRA_ITEM = "Socken bunt.jpg"


def seed_manifest() -> dict:
    return json.loads(SEED.read_text(encoding="utf-8"))


def make_image(path: Path, color: tuple[int, int, int] = (120, 80, 40)) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fmt = {".png": "PNG", ".webp": "WEBP"}.get(path.suffix.lower(), "JPEG")
    Image.new("RGB", (8, 8), color).save(path, format=fmt)


def build_wardrobe(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    for outfit in seed_manifest()["outfits"]:
        make_image(root / outfit["image"])
        for item in outfit["items"]:
            make_image(root / item["file"])
    shutil.copy(SEED, root / "outfits.json")
    make_image(root / "Anproben" / "x.jpg")
    make_image(root / "Anproben" / "tag1" / "z.jpg")
    make_image(root / "Zukauf" / "so_ne_jacke_will_ich_haben" / "y.png")
    (root / "Zukauf" / "Quellen.txt").write_text("https://example.org\n", encoding="utf-8")
    make_image(root / EXTRA_ITEM)
    return root
