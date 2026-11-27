"""FastAPI application factory."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session

from outfit_planner.api import routers
from outfit_planner.config import Settings, get_settings
from outfit_planner.db import create_db_and_tables, make_engine
from outfit_planner.sync import sync

STATIC_DIR = Path(__file__).parent / "static"
log = logging.getLogger("outfit_planner")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = make_engine(settings)
        app.state.engine = engine
        create_db_and_tables(engine)
        with Session(engine) as session:
            report = sync(session, settings.garderobe_dir)
        log.info(
            "sync: %d items, %d outfits, %d problems",
            report.items_present,
            report.outfits_present,
            len(report.problems),
        )
        for problem in report.problems:
            log.warning("sync problem: %s", problem)
        yield
        engine.dispose()

    app = FastAPI(title="Outfit Planner", lifespan=lifespan)
    app.state.settings = settings

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    for router in routers:
        app.include_router(router)

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    return app
