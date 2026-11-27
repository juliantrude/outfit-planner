"""SQLModel tables.

Identity of items and outfits is their NFC-normalised path relative to
GARDEROBE_DIR. Later ERP features (wear log, tags, purchase data) go into new
tables referencing `item.id` / `outfit.id`; these tables stay as they are.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(UTC)


class ItemSource(StrEnum):
    besitz = "besitz"
    geplant = "geplant"
    zukauf = "zukauf"


class ItemStatus(StrEnum):
    ok = "ok"
    waesche = "waesche"
    kaputt = "kaputt"


class Item(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    path: str = Field(unique=True, index=True)
    name: str
    source: ItemSource
    status: ItemStatus = ItemStatus.ok
    present: bool = True
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class Outfit(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    path: str = Field(unique=True, index=True)
    name: str
    category: str = Field(index=True)
    favorite: bool = False
    in_manifest: bool = False
    present: bool = True
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class OutfitItem(SQLModel, table=True):
    outfit_id: int = Field(foreign_key="outfit.id", primary_key=True, ondelete="CASCADE")
    position: int = Field(primary_key=True)
    item_id: int = Field(foreign_key="item.id", index=True, ondelete="CASCADE")
    note: str | None = None
