from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import FileResponse

from outfit_planner import media

router = APIRouter(prefix="/api/media")


def _resolve(request: Request, path: str):
    try:
        return media.resolve_image(request.app.state.settings.garderobe_dir, path)
    except media.InvalidPath:
        raise HTTPException(400, "invalid image path") from None
    except media.NotFound:
        raise HTTPException(404, "image not found") from None


@router.get("/thumb")
def thumb(
    request: Request, path: str, size: Annotated[int, Query(ge=64, le=1600)] = 400
) -> FileResponse:
    src = _resolve(request, path)
    try:
        dest = media.make_thumb(src, request.app.state.settings.thumb_dir, path, size)
    except media.NotFound:
        raise HTTPException(404, "image not found") from None
    return FileResponse(
        dest, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=86400"}
    )


@router.get("/full")
def full(request: Request, path: str) -> FileResponse:
    return FileResponse(_resolve(request, path))
