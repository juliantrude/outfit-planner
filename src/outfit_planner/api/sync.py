from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlmodel import Session

from outfit_planner.db import get_session
from outfit_planner.sync import sync

router = APIRouter(prefix="/api")


@router.post("/sync")
def run_sync(request: Request, session: Annotated[Session, Depends(get_session)]) -> dict:
    return sync(session, request.app.state.settings.garderobe_dir).to_dict()
