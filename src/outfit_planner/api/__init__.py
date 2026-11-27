"""API routers. Add each new router to `routers`; `create_app` includes them all."""

from fastapi import APIRouter

from outfit_planner.api import items, media, outfits
from outfit_planner.api import sync as sync_api

routers: list[APIRouter] = [outfits.router, items.router, media.router, sync_api.router]
