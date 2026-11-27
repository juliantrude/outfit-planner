from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session

from outfit_planner import queries
from outfit_planner.db import get_session

router = APIRouter(prefix="/api")
SessionDep = Annotated[Session, Depends(get_session)]


class FavoriteBody(BaseModel):
    favorite: bool


@router.get("/categories")
def categories(session: SessionDep) -> list[dict]:
    return queries.list_categories(session)


@router.get("/outfits")
def outfits(
    session: SessionDep, category: str | None = None, favorite: bool | None = None
) -> list[dict]:
    return queries.list_outfits(session, category, favorite)


@router.get("/outfits/{outfit_id}")
def outfit(outfit_id: int, session: SessionDep) -> dict:
    data = queries.get_outfit(session, outfit_id)
    if data is None:
        raise HTTPException(404, "outfit not found")
    return data


@router.patch("/outfits/{outfit_id}")
def patch_outfit(outfit_id: int, body: FavoriteBody, session: SessionDep) -> dict:
    data = queries.set_favorite(session, outfit_id, body.favorite)
    if data is None:
        raise HTTPException(404, "outfit not found")
    return data
