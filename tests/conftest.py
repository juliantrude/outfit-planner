from __future__ import annotations

from pathlib import Path

import pytest
from sqlmodel import Session

from outfit_planner.config import Settings
from fakewardrobe import EXTRA_ITEM, SEED, build_wardrobe, make_image, seed_manifest  # noqa: F401
from outfit_planner.db import create_db_and_tables, make_engine

@pytest.fixture
def wardrobe(tmp_path: Path) -> Path:
    """A fake wardrobe folder: a dummy image for every path in the seed manifest."""
    return build_wardrobe(tmp_path / "garderobe")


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
