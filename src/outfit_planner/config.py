"""Settings from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    garderobe_dir: Path
    data_dir: Path

    @property
    def db_path(self) -> Path:
        return self.data_dir / "garderobe.db"

    @property
    def db_url(self) -> str:
        return f"sqlite:///{self.db_path}"

    @property
    def thumb_dir(self) -> Path:
        return self.data_dir / "thumbs"


def get_settings() -> Settings:
    """Read settings from the environment. `GARDEROBE_DIR` is required."""
    garderobe = os.environ.get("GARDEROBE_DIR")
    if not garderobe:
        raise RuntimeError("GARDEROBE_DIR is not set (path to the wardrobe photo folder)")
    data_dir = os.environ.get("DATA_DIR") or "./data"
    return Settings(
        garderobe_dir=Path(garderobe).expanduser().resolve(),
        data_dir=Path(data_dir).expanduser().resolve(),
    )
