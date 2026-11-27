"""Scanning the wardrobe folder (read-only) and classifying its files.

All paths handed out are relative to GARDEROBE_DIR, '/'-separated and
Unicode NFC-normalised.
"""

from __future__ import annotations

import os
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from outfit_planner.models import ItemSource

IMAGE_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png", ".webp"})
MANIFEST_NAME = "outfits.json"
OUTFITS_DIR = "Outfits"
ZUKAUF_DIR = "Zukauf"
PLANNED_MARKER = "(geplant)"
# Folders whose contents are never items (prefix match on relative path).
EXCLUDED_ITEM_PREFIXES = ("Anproben/", "Zukauf/so_ne_jacke_will_ich_haben/", "Outfits/")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def normalize_rel(path: str) -> str:
    """NFC-normalise a relative path and use '/' separators."""
    return nfc(path.replace("\\", "/")).strip("/")


def is_image(rel: str) -> bool:
    return PurePosixPath(rel).suffix.lower() in IMAGE_EXTENSIONS


def display_name(rel: str) -> str:
    """File name without its last extension, trimmed."""
    name = PurePosixPath(rel).name
    stem, dot, _ext = name.rpartition(".")
    return (stem if dot else name).strip()


def can_be_item(rel: str) -> bool:
    """Whether a file may ever become an item (exclusion rules)."""
    if not is_image(rel) or rel == MANIFEST_NAME:
        return False
    return not rel.startswith(EXCLUDED_ITEM_PREFIXES)


def item_source(rel: str) -> ItemSource:
    if rel.startswith(ZUKAUF_DIR + "/"):
        return ItemSource.zukauf
    if PLANNED_MARKER in PurePosixPath(rel).name:
        return ItemSource.geplant
    return ItemSource.besitz


@dataclass
class WardrobeScan:
    """Snapshot of the files in the wardrobe folder."""

    files: set[str] = field(default_factory=set)  # every file, NFC rel paths
    items: set[str] = field(default_factory=set)  # scanned item photos
    collages: dict[str, str] = field(default_factory=dict)  # rel path -> category
    # Directories that could not be listed (NFC rel paths; "" = the root itself).
    unreadable: list[str] = field(default_factory=list)
    unreadable_reasons: dict[str, str] = field(default_factory=dict)

    def under_unreadable(self, rel: str) -> bool:
        """Whether `rel` lies inside a directory that could not be read."""
        return any(u == "" or rel == u or rel.startswith(u + "/") for u in self.unreadable)


def scan(garderobe_dir: Path) -> WardrobeScan:
    result = WardrobeScan()
    root = Path(garderobe_dir)

    def on_error(exc: OSError) -> None:
        try:
            rel = Path(str(exc.filename)).relative_to(root).as_posix()
        except ValueError:
            return
        rel = "" if rel == "." else normalize_rel(rel)
        if rel not in result.unreadable_reasons:
            result.unreadable.append(rel)
            result.unreadable_reasons[rel] = exc.strerror or type(exc).__name__

    for dirpath, dirnames, filenames in os.walk(root, onerror=on_error):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        rel_dir = Path(dirpath).relative_to(root).as_posix()
        rel_dir = "" if rel_dir == "." else normalize_rel(rel_dir)
        for fname in filenames:
            if fname.startswith("."):
                continue
            rel = normalize_rel(f"{rel_dir}/{fname}" if rel_dir else fname)
            result.files.add(rel)
            parts = rel.split("/")
            if not is_image(rel):
                continue
            if len(parts) == 1 or (len(parts) == 2 and parts[0] == ZUKAUF_DIR):
                if can_be_item(rel):
                    result.items.add(rel)
            elif len(parts) == 3 and parts[0] == OUTFITS_DIR:
                result.collages[rel] = parts[1]
    return result
