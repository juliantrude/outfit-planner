"""Synchronise the database with the wardrobe folder and its manifest.

The folder is the source of truth for which items/outfits exist; the DB adds
user state (favourites, item status). Rows whose file disappeared are kept with
`present=False`, so their state comes back when the file returns.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path

from sqlmodel import Session, delete, select

from outfit_planner.manifest import file_problems, load_manifest
from outfit_planner.models import Item, Outfit, OutfitItem, utcnow
from outfit_planner.wardrobe import can_be_item, display_name, item_source, scan


@dataclass
class SyncReport:
    items_present: int = 0
    items_added: int = 0
    items_removed: int = 0  # newly marked present=False
    outfits_present: int = 0
    outfits_added: int = 0
    outfits_removed: int = 0
    categories: int = 0
    links: int = 0
    problems: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def sync(session: Session, garderobe_dir: Path) -> SyncReport:
    report = SyncReport()
    files = scan(Path(garderobe_dir))
    manifest = load_manifest(Path(garderobe_dir))
    report.problems = manifest.problems + [
        p for p in file_problems(manifest, files) if not p.startswith("collage without manifest")
    ]
    now = utcnow()

    # --- items -----------------------------------------------------------
    item_paths = set(files.items)
    for outfit in manifest.outfits:
        for mi in outfit.items:
            if mi.file in files.files and can_be_item(mi.file):
                item_paths.add(mi.file)

    items = {i.path: i for i in session.exec(select(Item)).all()}
    for path in sorted(item_paths):
        item = items.get(path)
        name, source = display_name(path), item_source(path)
        if item is None:
            item = Item(path=path, name=name, source=source, present=True)
            session.add(item)
            items[path] = item
            report.items_added += 1
        elif not item.present or item.name != name or item.source != source:
            item.present, item.name, item.source, item.updated_at = True, name, source, now
            session.add(item)
    for path, item in items.items():
        if path not in item_paths and item.present:
            item.present, item.updated_at = False, now
            session.add(item)
            report.items_removed += 1
    report.items_present = len(item_paths)

    # --- outfits ---------------------------------------------------------
    by_image = manifest.by_image()
    outfits = {o.path: o for o in session.exec(select(Outfit)).all()}
    for path, category in sorted(files.collages.items()):
        entry = by_image.get(path)
        name = entry.name if entry else display_name(path)
        in_manifest = entry is not None
        outfit = outfits.get(path)
        if outfit is None:
            outfit = Outfit(path=path, name=name, category=category, in_manifest=in_manifest)
            session.add(outfit)
            outfits[path] = outfit
            report.outfits_added += 1
        elif (
            not outfit.present
            or outfit.name != name
            or outfit.category != category
            or outfit.in_manifest != in_manifest
        ):
            outfit.present, outfit.name, outfit.category = True, name, category
            outfit.in_manifest, outfit.updated_at = in_manifest, now
            session.add(outfit)
    for path, outfit in outfits.items():
        if path not in files.collages and outfit.present:
            outfit.present, outfit.updated_at = False, now
            session.add(outfit)
            report.outfits_removed += 1
    report.outfits_present = len(files.collages)
    report.categories = len(set(files.collages.values()))
    session.flush()

    # --- links (replaced wholesale from the manifest) ---------------------
    session.exec(delete(OutfitItem))
    for path in files.collages:
        entry = by_image.get(path)
        if entry is None:
            continue
        outfit_id = outfits[path].id
        position = 0
        for mi in entry.items:
            if mi.file not in item_paths:
                continue  # missing file: already reported
            session.add(
                OutfitItem(
                    outfit_id=outfit_id, item_id=items[mi.file].id, position=position, note=mi.note
                )
            )
            position += 1
        report.links += position
    session.commit()
    return report
