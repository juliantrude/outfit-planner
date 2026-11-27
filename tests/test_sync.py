from __future__ import annotations

import contextlib
import json
import os
from pathlib import Path

import pytest
from sqlmodel import Session, select

from conftest import EXTRA_ITEM, make_image, seed_manifest
from outfit_planner.models import Item, ItemSource, ItemStatus, Outfit, OutfitItem
from outfit_planner.manifest import load_manifest
from outfit_planner.sync import sync


def present_items(session: Session) -> dict[str, Item]:
    return {i.path: i for i in session.exec(select(Item).where(Item.present == True))}  # noqa: E712


def present_outfits(session: Session) -> dict[str, Outfit]:
    return {o.path: o for o in session.exec(select(Outfit).where(Outfit.present == True))}  # noqa: E712


def links_of(session: Session, outfit: Outfit) -> list[tuple[str, str | None]]:
    rows = session.exec(
        select(OutfitItem, Item)
        .join(Item, Item.id == OutfitItem.item_id)
        .where(OutfitItem.outfit_id == outfit.id)
        .order_by(OutfitItem.position)
    ).all()
    return [(item.path, link.note) for link, item in rows]


def write_manifest(root: Path, data: dict) -> None:
    (root / "outfits.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def test_full_seed_sync(session: Session, wardrobe: Path):
    report = sync(session, wardrobe)
    assert report.problems == []
    outfits = present_outfits(session)
    assert len(outfits) == 45
    assert len({o.category for o in outfits.values()}) == 8
    assert report.outfits_present == 45 and report.categories == 8

    manifest = seed_manifest()
    total_links = 0
    for entry in manifest["outfits"]:
        outfit = outfits[entry["image"]]
        assert outfit.name == entry["name"]
        assert outfit.category == entry["category"]
        assert outfit.in_manifest
        expected = [(i["file"], i.get("note")) for i in entry["items"]]
        assert links_of(session, outfit) == expected
        total_links += len(expected)
    assert report.links == total_links

    weste = outfits["Outfits/Casual/Lederweste über Flanell.jpg"]
    assert ("Leder Bomberjacke Daunen.jpg", "als Weste (ohne Ärmel)") in links_of(session, weste)


def test_item_sources_and_names(session: Session, wardrobe: Path):
    sync(session, wardrobe)
    items = present_items(session)
    assert items["Bomberjacke.jpg"].source == ItemSource.besitz
    assert items["Hemd leinen beige gefärbt (geplant).png"].source == ItemSource.geplant
    assert items["Zukauf/Wolltunika krapprot.jpg"].source == ItemSource.zukauf
    assert items["trenchcoat dunkel gross .jpg"].name == "trenchcoat dunkel gross"
    assert items[EXTRA_ITEM].source == ItemSource.besitz
    assert all(i.status == ItemStatus.ok for i in items.values())


def test_exclusions(session: Session, wardrobe: Path):
    make_image(wardrobe / "lederjacke_hinten.jpg.jpg")
    make_image(wardrobe / "Zukauf" / "Mütze.webp")
    (wardrobe / "notizen.txt").write_text("x", encoding="utf-8")
    sync(session, wardrobe)
    paths = set(present_items(session))
    assert "lederjacke_hinten.jpg.jpg" in paths
    assert present_items(session)["lederjacke_hinten.jpg.jpg"].name == "lederjacke_hinten.jpg"
    assert "Zukauf/Mütze.webp" in paths
    for path in paths:
        assert not path.startswith(("Anproben/", "Outfits/", "Zukauf/so_ne_jacke_will_ich_haben/"))
        assert path.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
    assert "outfits.json" not in paths
    assert "Zukauf/Quellen.txt" not in paths
    assert "notizen.txt" not in paths


def test_manifest_reference_into_excluded_folder_is_reported(session: Session, wardrobe: Path):
    data = seed_manifest()
    data["outfits"][0]["items"].append({"file": "Anproben/x.jpg"})
    write_manifest(wardrobe, data)
    report = sync(session, wardrobe)
    assert "Anproben/x.jpg" not in present_items(session)
    assert any("Anproben/x.jpg" in p for p in report.problems)


def test_idempotent(session: Session, wardrobe: Path):
    first = sync(session, wardrobe)
    snapshot = lambda: (  # noqa: E731
        sorted((i.id, i.path, i.present) for i in session.exec(select(Item))),
        sorted((o.id, o.path, o.present) for o in session.exec(select(Outfit))),
        sorted((l.outfit_id, l.position, l.item_id, l.note) for l in session.exec(select(OutfitItem))),
    )
    before = snapshot()
    second = sync(session, wardrobe)
    assert snapshot() == before
    assert second.items_added == second.outfits_added == 0
    assert second.items_removed == second.outfits_removed == 0
    assert second.links == first.links


def test_state_survives_rename_removal_and_readd(session: Session, wardrobe: Path):
    sync(session, wardrobe)
    outfit_path = "Outfits/Klassisch/Herbst gepflegt.jpg"
    outfit = present_outfits(session)[outfit_path]
    outfit.favorite = True
    item = present_items(session)["Bomberjacke.jpg"]
    item.status = ItemStatus.waesche
    extra = present_items(session)[EXTRA_ITEM]
    extra.status = ItemStatus.kaputt
    session.add_all([outfit, item, extra])
    session.commit()

    # Remove the collage and the item file temporarily, rename the extra item.
    collage = wardrobe / outfit_path
    collage_bytes = collage.read_bytes()
    collage.unlink()
    (wardrobe / "Bomberjacke.jpg").rename(wardrobe / "Bomberjacke.bak")
    (wardrobe / EXTRA_ITEM).rename(wardrobe / "Socken gestreift.jpg")
    report = sync(session, wardrobe)
    assert outfit_path not in present_outfits(session)
    assert "Bomberjacke.jpg" not in present_items(session)
    assert EXTRA_ITEM not in present_items(session)
    assert present_items(session)["Socken gestreift.jpg"].status == ItemStatus.ok
    assert any("Bomberjacke.jpg" in p for p in report.problems)
    assert any(outfit_path in p for p in report.problems)
    assert len(present_outfits(session)) == 44

    # Files come back: state is restored.
    collage.write_bytes(collage_bytes)
    (wardrobe / "Bomberjacke.bak").rename(wardrobe / "Bomberjacke.jpg")
    sync(session, wardrobe)
    session.expire_all()
    assert present_outfits(session)[outfit_path].favorite is True
    assert present_items(session)["Bomberjacke.jpg"].status == ItemStatus.waesche
    assert len(present_outfits(session)) == 45
    streetwear = [
        o for o in present_outfits(session).values()
        if any(p == "Bomberjacke.jpg" for p, _ in links_of(session, o))
    ]
    assert streetwear, "links to the returned item are rebuilt"


def test_manifest_changes_update_links_and_names(session: Session, wardrobe: Path):
    sync(session, wardrobe)
    data = seed_manifest()
    entry = data["outfits"][0]
    entry["name"] = "Umbenannt"
    entry["items"] = list(reversed(entry["items"]))[:2]
    write_manifest(wardrobe, data)
    sync(session, wardrobe)
    outfit = present_outfits(session)[entry["image"]]
    assert outfit.name == "Umbenannt"
    assert links_of(session, outfit) == [(i["file"], None) for i in entry["items"]]


def test_collage_without_manifest_entry(session: Session, wardrobe: Path):
    make_image(wardrobe / "Outfits" / "Neu" / "Spontan kombiniert .jpg")
    report = sync(session, wardrobe)
    outfit = present_outfits(session)["Outfits/Neu/Spontan kombiniert .jpg"]
    assert outfit.name == "Spontan kombiniert"
    assert outfit.category == "Neu"
    assert outfit.in_manifest is False
    assert links_of(session, outfit) == []
    assert report.categories == 9


def test_manifest_entry_pointing_to_missing_files(session: Session, wardrobe: Path):
    data = seed_manifest()
    data["outfits"][0]["items"].insert(1, {"file": "gibt es nicht.jpg"})
    data["outfits"].append(
        {"category": "Casual", "name": "Phantom", "image": "Outfits/Casual/Phantom.jpg",
         "items": [{"file": "Bomberjacke.jpg"}]}
    )
    write_manifest(wardrobe, data)
    report = sync(session, wardrobe)
    assert any("gibt es nicht.jpg" in p for p in report.problems)
    assert any("Outfits/Casual/Phantom.jpg" in p for p in report.problems)
    assert "Outfits/Casual/Phantom.jpg" not in present_outfits(session)
    first = present_outfits(session)[data["outfits"][0]["image"]]
    assert [p for p, _ in links_of(session, first)] == [
        i["file"] for i in data["outfits"][0]["items"] if i["file"] != "gibt es nicht.jpg"
    ]


def test_missing_and_broken_manifest(session: Session, wardrobe: Path):
    (wardrobe / "outfits.json").unlink()
    report = sync(session, wardrobe)
    assert report.outfits_present == 45
    assert all(not o.in_manifest for o in present_outfits(session).values())
    assert session.exec(select(OutfitItem)).first() is None

    (wardrobe / "outfits.json").write_text("{ kaputt", encoding="utf-8")
    report = sync(session, wardrobe)
    assert report.problems and "outfits.json" in report.problems[0]


def test_nfd_filenames_are_normalised(session: Session, wardrobe: Path):
    import unicodedata

    make_image(wardrobe / unicodedata.normalize("NFD", "Hose grün.jpg"))
    sync(session, wardrobe)
    assert "Hose grün.jpg" in present_items(session)


needs_user = pytest.mark.skipif(os.geteuid() == 0, reason="root ignores file permissions")


@contextlib.contextmanager
def chmod(path: Path, mode: int):
    old = path.stat().st_mode & 0o777
    path.chmod(mode)
    try:
        yield
    finally:
        path.chmod(old)


@needs_user
def test_unreadable_subfolder_keeps_state(session: Session, wardrobe: Path):
    sync(session, wardrobe)
    casual = {p: o for p, o in present_outfits(session).items() if o.category == "Casual"}
    assert casual
    fav = next(iter(casual.values()))
    fav.favorite = True
    session.add(fav)
    session.commit()
    links_before = [links_of(session, o) for o in casual.values()]

    with chmod(wardrobe / "Outfits" / "Casual", 0o000):
        report = sync(session, wardrobe)

    assert any(p.startswith("unreadable: 'Outfits/Casual'") for p in report.problems)
    session.expire_all()
    now_present = present_outfits(session)
    assert set(casual) <= set(now_present)
    assert now_present[fav.path].favorite
    assert [links_of(session, o) for o in casual.values()] == links_before
    assert report.outfits_present == 45 and report.outfits_removed == 0


@needs_user
def test_unreadable_zukauf_keeps_items(session: Session, wardrobe: Path):
    make_image(wardrobe / "Zukauf" / "Hut.jpg")
    sync(session, wardrobe)
    before = set(present_items(session))
    assert "Zukauf/Hut.jpg" in before
    with chmod(wardrobe / "Zukauf", 0o000):
        report = sync(session, wardrobe)
    assert any("Zukauf" in p for p in report.problems)
    assert report.items_removed == 0
    session.expire_all()
    assert set(present_items(session)) == before


@needs_user
def test_unreadable_root_changes_nothing(session: Session, wardrobe: Path):
    sync(session, wardrobe)
    items, outfits = set(present_items(session)), set(present_outfits(session))
    with chmod(wardrobe, 0o000):
        report = sync(session, wardrobe)
    assert any(p.startswith("unreadable:") for p in report.problems)
    session.expire_all()
    assert set(present_items(session)) == items
    assert set(present_outfits(session)) == outfits


def test_missing_root_changes_nothing(session: Session, wardrobe: Path, tmp_path: Path):
    sync(session, wardrobe)
    items = set(present_items(session))
    report = sync(session, tmp_path / "nope")
    assert report.problems
    session.expire_all()
    assert set(present_items(session)) == items


def test_load_manifest_permission_error(wardrobe: Path, monkeypatch: pytest.MonkeyPatch):
    def deny(*_a, **_k):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(Path, "is_file", deny)
    manifest = load_manifest(wardrobe)
    assert manifest.outfits == [] and len(manifest.problems) == 1
    assert "Permission denied" in manifest.problems[0]
    monkeypatch.undo()
    monkeypatch.setattr(Path, "read_text", deny)
    assert "Permission denied" in load_manifest(wardrobe).problems[0]
