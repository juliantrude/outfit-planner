from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from PIL import Image
from sqlmodel import Session

from outfit_planner.config import Settings
from outfit_planner.db import create_db_and_tables, make_engine

SEED = Path(__file__).resolve().parent.parent / "seed" / "outfits.json"
EXTRA_ITEM = "Socken bunt.jpg"


def seed_manifest() -> dict:
    return json.loads(SEED.read_text(encoding="utf-8"))


def make_image(path: Path, color: tuple[int, int, int] = (120, 80, 40)) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fmt = {".png": "PNG", ".webp": "WEBP"}.get(path.suffix.lower(), "JPEG")
    Image.new("RGB", (8, 8), color).save(path, format=fmt)


@pytest.fixture
def wardrobe(tmp_path: Path) -> Path:
    """A fake wardrobe folder: a dummy image for every path in the seed manifest."""
    root = tmp_path / "garderobe"
    root.mkdir()
    manifest = seed_manifest()
    for outfit in manifest["outfits"]:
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


@pytest.fixture
def settings(tmp_path: Path, wardrobe: Path) -> Settings:
    return Settings(garderobe_dir=wardrobe, data_dir=tmp_path / "data")


@pytest.fixture
def session(settings: Settings):
    engine = make_engine(settings)
    create_db_and_tables(engine)
    with Session(engine) as s:
        yield s
    engine.dispose()
