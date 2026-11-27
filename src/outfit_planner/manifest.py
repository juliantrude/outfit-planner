"""Parsing and validating `outfits.json` (the outfit -> item manifest)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from outfit_planner.wardrobe import (
    MANIFEST_NAME,
    OUTFITS_DIR,
    WardrobeScan,
    can_be_item,
    nfc,
    normalize_rel,
    scan,
)


@dataclass(frozen=True)
class ManifestItem:
    file: str
    note: str | None = None


@dataclass(frozen=True)
class ManifestOutfit:
    category: str
    name: str
    image: str
    items: tuple[ManifestItem, ...] = ()


@dataclass
class Manifest:
    version: int = 1
    outfits: list[ManifestOutfit] = field(default_factory=list)
    # Structural problems found while parsing (bad JSON, missing fields, duplicates).
    problems: list[str] = field(default_factory=list)
    # The manifest exists but could not be read; its content is unknown.
    unreadable: bool = False

    def by_image(self) -> dict[str, ManifestOutfit]:
        """Outfits keyed by collage path; the first entry wins on duplicates."""
        result: dict[str, ManifestOutfit] = {}
        for outfit in self.outfits:
            result.setdefault(outfit.image, outfit)
        return result


def _opt_str(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return nfc(text) or None


def parse_manifest(data: object) -> Manifest:
    manifest = Manifest()
    if not isinstance(data, dict):
        manifest.problems.append("manifest: top level is not a JSON object")
        return manifest
    version = data.get("version", 1)
    manifest.version = version if isinstance(version, int) else 1
    raw_outfits = data.get("outfits", [])
    if not isinstance(raw_outfits, list):
        manifest.problems.append("manifest: 'outfits' is not a list")
        return manifest
    seen: set[str] = set()
    for idx, raw in enumerate(raw_outfits):
        where = f"manifest outfit #{idx + 1}"
        if not isinstance(raw, dict) or not isinstance(raw.get("image"), str) or not raw["image"].strip():
            manifest.problems.append(f"{where}: missing 'image'")
            continue
        image = normalize_rel(raw["image"])
        parts = image.split("/")
        folder_cat = parts[1] if len(parts) == 3 and parts[0] == OUTFITS_DIR else None
        category = _opt_str(raw.get("category")) or folder_cat or ""
        if folder_cat is None:
            manifest.problems.append(f"{where}: image '{image}' is not under Outfits/<category>/")
        elif category != folder_cat:
            manifest.problems.append(
                f"{where}: category '{category}' does not match folder of '{image}'"
            )
        name = _opt_str(raw.get("name")) or Path(image).stem.strip()
        items: list[ManifestItem] = []
        raw_items = raw.get("items", [])
        if not isinstance(raw_items, list):
            manifest.problems.append(f"{where} ('{image}'): 'items' is not a list")
            raw_items = []
        for jdx, raw_item in enumerate(raw_items):
            if isinstance(raw_item, str):
                raw_item = {"file": raw_item}
            if not isinstance(raw_item, dict) or not isinstance(raw_item.get("file"), str):
                manifest.problems.append(f"{where} ('{image}'): item #{jdx + 1} has no 'file'")
                continue
            items.append(
                ManifestItem(file=normalize_rel(raw_item["file"]), note=_opt_str(raw_item.get("note")))
            )
        if image in seen:
            manifest.problems.append(f"duplicate outfit in manifest: '{image}'")
        seen.add(image)
        manifest.outfits.append(
            ManifestOutfit(category=category, name=name, image=image, items=tuple(items))
        )
    return manifest


def load_manifest(garderobe_dir: Path) -> Manifest:
    """Load `<garderobe_dir>/outfits.json`; a missing manifest is an empty one."""
    path = Path(garderobe_dir) / MANIFEST_NAME
    try:
        # is_file() may raise EACCES on Python < 3.13, so check and read together.
        if not path.is_file():
            return Manifest()
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        reason = exc.strerror or type(exc).__name__
        return Manifest(
            problems=[f"manifest: cannot read {MANIFEST_NAME}: {reason}"], unreadable=True
        )
    try:
        data = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return Manifest(problems=[f"manifest: cannot read {MANIFEST_NAME}: {exc}"])
    return parse_manifest(data)


def unreadable_problems(files: WardrobeScan) -> list[str]:
    return [
        f"unreadable: '{rel or '.'}' ({files.unreadable_reasons.get(rel, 'error')})"
        for rel in files.unreadable
    ]


def file_problems(manifest: Manifest, files: WardrobeScan) -> list[str]:
    """Problems of the manifest against the folder contents.

    Files below unreadable directories are not reported as missing; the
    directory itself is reported by `unreadable_problems`.
    """
    problems: list[str] = []
    for outfit in manifest.outfits:
        if outfit.image not in files.files and not files.under_unreadable(outfit.image):
            problems.append(f"collage missing: '{outfit.image}' (outfit '{outfit.name}')")
        for item in outfit.items:
            if item.file not in files.files:
                if files.under_unreadable(item.file):
                    continue
                problems.append(f"item file missing: '{item.file}' (outfit '{outfit.name}')")
            elif not can_be_item(item.file):
                problems.append(
                    f"item file cannot be an item: '{item.file}' (outfit '{outfit.name}')"
                )
    images = {o.image for o in manifest.outfits}
    for collage in sorted(files.collages):
        if collage not in images:
            problems.append(f"collage without manifest entry: '{collage}'")
    return problems


def check(garderobe_dir: Path) -> list[str]:
    """All problems of `<garderobe_dir>/outfits.json` against the folder."""
    manifest = load_manifest(garderobe_dir)
    files = scan(garderobe_dir)
    return manifest.problems + unreadable_problems(files) + file_problems(manifest, files)
