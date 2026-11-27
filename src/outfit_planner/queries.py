"""Read/write helpers behind the REST API (no FastAPI imports)."""

from __future__ import annotations

from urllib.parse import quote

from sqlmodel import Session, select

from outfit_planner.models import Item, ItemSource, ItemStatus, Outfit, OutfitItem

SOURCE_ORDER = {ItemSource.besitz: 0, ItemSource.geplant: 1, ItemSource.zukauf: 2}


def thumb_url(path: str, size: int = 400) -> str:
    return f"/api/media/thumb?path={quote(path, safe='')}&size={size}"


def full_url(path: str) -> str:
    return f"/api/media/full?path={quote(path, safe='')}"


def _links(session: Session) -> list[tuple[OutfitItem, Item]]:
    """All links between present outfits and present items, in outfit order."""
    rows = session.exec(
        select(OutfitItem, Item)
        .join(Item, Item.id == OutfitItem.item_id)
        .join(Outfit, Outfit.id == OutfitItem.outfit_id)
        .where(Item.present == True, Outfit.present == True)  # noqa: E712
        .order_by(OutfitItem.outfit_id, OutfitItem.position)
    ).all()
    return list(rows)


class Index:
    """Snapshot of links used to build summaries without N+1 queries."""

    def __init__(self, session: Session) -> None:
        self.by_outfit: dict[int, list[tuple[OutfitItem, Item]]] = {}
        self.outfits_of_item: dict[int, dict[int, str | None]] = {}
        for link, item in _links(session):
            self.by_outfit.setdefault(link.outfit_id, []).append((link, item))
            self.outfits_of_item.setdefault(item.id, {}).setdefault(link.outfit_id, link.note)

    def item_summary(self, item: Item) -> dict:
        return {
            "id": item.id,
            "path": item.path,
            "name": item.name,
            "source": item.source.value,
            "status": item.status.value,
            "outfit_count": len(self.outfits_of_item.get(item.id, {})),
            "thumb_url": thumb_url(item.path),
            "full_url": full_url(item.path),
        }

    def outfit_summary(self, outfit: Outfit) -> dict:
        links = self.by_outfit.get(outfit.id, [])
        return {
            "id": outfit.id,
            "path": outfit.path,
            "name": outfit.name,
            "category": outfit.category,
            "favorite": outfit.favorite,
            "in_manifest": outfit.in_manifest,
            "item_count": len(links),
            "unavailable_items": [
                {"id": i.id, "name": i.name, "status": i.status.value}
                for _, i in links
                if i.status != ItemStatus.ok
            ],
            "thumb_url": thumb_url(outfit.path),
            "full_url": full_url(outfit.path),
        }

    def outfit_detail(self, outfit: Outfit) -> dict:
        data = self.outfit_summary(outfit)
        data["items"] = [
            {"position": link.position, "note": link.note, **self.item_summary(item)}
            for link, item in self.by_outfit.get(outfit.id, [])
        ]
        return data


def _present_outfits(session: Session) -> list[Outfit]:
    rows = session.exec(select(Outfit).where(Outfit.present == True)).all()  # noqa: E712
    return sorted(rows, key=lambda o: (o.category.casefold(), o.name.casefold()))


def list_categories(session: Session) -> list[dict]:
    cats: dict[str, dict] = {}
    for o in _present_outfits(session):
        c = cats.setdefault(o.category, {"name": o.category, "count": 0, "favorite_count": 0})
        c["count"] += 1
        c["favorite_count"] += int(o.favorite)
    return sorted(cats.values(), key=lambda c: c["name"].casefold())


def list_outfits(session: Session, category: str | None, favorite: bool | None) -> list[dict]:
    index = Index(session)
    return [
        index.outfit_summary(o)
        for o in _present_outfits(session)
        if (category is None or o.category == category)
        and (favorite is None or o.favorite == favorite)
    ]


def _get_outfit(session: Session, outfit_id: int) -> Outfit | None:
    o = session.get(Outfit, outfit_id)
    return o if o is not None and o.present else None


def get_outfit(session: Session, outfit_id: int) -> dict | None:
    o = _get_outfit(session, outfit_id)
    return None if o is None else Index(session).outfit_detail(o)


def set_favorite(session: Session, outfit_id: int, favorite: bool) -> dict | None:
    o = _get_outfit(session, outfit_id)
    if o is None:
        return None
    o.favorite = favorite
    session.add(o)
    session.commit()
    return Index(session).outfit_detail(o)


def list_items(
    session: Session,
    source: ItemSource | None,
    status: ItemStatus | None,
    q: str | None,
) -> list[dict]:
    index = Index(session)
    needle = (q or "").strip().casefold()
    items = session.exec(select(Item).where(Item.present == True)).all()  # noqa: E712
    items = [
        i
        for i in items
        if (source is None or i.source == source)
        and (status is None or i.status == status)
        and (not needle or needle in i.name.casefold())
    ]
    items.sort(key=lambda i: (SOURCE_ORDER[i.source], i.name.casefold()))
    return [index.item_summary(i) for i in items]


def _get_item(session: Session, item_id: int) -> Item | None:
    i = session.get(Item, item_id)
    return i if i is not None and i.present else None


def _item_detail(session: Session, item: Item) -> dict:
    index = Index(session)
    data = index.item_summary(item)
    outfits = [
        (o, index.outfits_of_item[item.id][o.id])
        for o in _present_outfits(session)
        if o.id in index.outfits_of_item.get(item.id, {})
    ]
    data["outfits"] = [{"note": note, **index.outfit_summary(o)} for o, note in outfits]
    return data


def get_item(session: Session, item_id: int) -> dict | None:
    i = _get_item(session, item_id)
    return None if i is None else _item_detail(session, i)


def set_status(session: Session, item_id: int, status: ItemStatus) -> dict | None:
    i = _get_item(session, item_id)
    if i is None:
        return None
    i.status = status
    session.add(i)
    session.commit()
    return _item_detail(session, i)
