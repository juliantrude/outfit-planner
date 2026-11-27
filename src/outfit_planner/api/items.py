from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session

from outfit_planner import queries
from outfit_planner.db import get_session
from outfit_planner.models import ItemSource, ItemStatus

router = APIRouter(prefix="/api")
SessionDep = Annotated[Session, Depends(get_session)]


class StatusBody(BaseModel):
    status: ItemStatus


@router.get("/items")
def items(
    session: SessionDep,
    source: ItemSource | None = None,
    status: ItemStatus | None = None,
    q: str | None = None,
) -> list[dict]:
    return queries.list_items(session, source, status, q)


@router.get("/items/{item_id}")
def item(item_id: int, session: SessionDep) -> dict:
    data = queries.get_item(session, item_id)
    if data is None:
        raise HTTPException(404, "item not found")
    return data


@router.patch("/items/{item_id}")
def patch_item(item_id: int, body: StatusBody, session: SessionDep) -> dict:
    data = queries.set_status(session, item_id, body.status)
    if data is None:
        raise HTTPException(404, "item not found")
    return data
