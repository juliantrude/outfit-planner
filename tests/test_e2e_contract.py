"""Every field the frontend JS reads must be present in the API responses.

The field lists are derived from src/outfit_planner/static/js/*.js (views.js, main.js).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from outfit_planner.app import STATIC_DIR, create_app

CATEGORY = {"name", "count", "favorite_count"}
UNAVAILABLE = {"id", "name", "status"}
ITEM = {"id", "name", "source", "status", "thumb_url", "full_url"}
OUTFIT = {"id", "name", "category", "favorite", "unavailable_items", "thumb_url", "full_url"}
OUTFIT_DETAIL = OUTFIT | {"items"}
OUTFIT_ITEM = ITEM | {"note"}
ITEM_DETAIL = ITEM | {"outfits"}
ITEM_OUTFIT = OUTFIT | {"note"}
SYNC = {
    "items_present", "items_added", "items_removed",
    "outfits_present", "outfits_added", "outfits_removed", "problems",
}


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as c:
        yield c


def has(obj: dict, fields: set[str]) -> None:
    assert fields <= obj.keys(), f"missing {fields - obj.keys()}"


def test_categories(client):
    cats = client.get("/api/categories").json()
    assert cats
    for c in cats:
        has(c, CATEGORY)


def test_outfits_and_detail(client):
    outfits = client.get("/api/outfits", params={"favorite": "true"}).json()
    assert outfits == []
    outfits = client.get("/api/outfits", params={"category": "Casual"}).json()
    assert outfits
    for o in outfits:
        has(o, OUTFIT)
    detail = client.get(f"/api/outfits/{outfits[0]['id']}").json()
    has(detail, OUTFIT_DETAIL)
    assert detail["items"]
    for it in detail["items"]:
        has(it, OUTFIT_ITEM)
    upd = client.patch(f"/api/outfits/{detail['id']}", json={"favorite": True}).json()
    has(upd, OUTFIT_DETAIL)
    assert upd["favorite"] is True


def test_items_and_detail(client):
    for params in ({}, {"source": "besitz"}, {"source": "zukauf"}, {"source": "geplant"},
                   {"status": "waesche"}, {"status": "kaputt"}, {"q": "jacke"}):
        for it in client.get("/api/items", params=params).json():
            has(it, ITEM)
    items = client.get("/api/items", params={"source": "besitz"}).json()
    detail = next(
        d for d in (client.get(f"/api/items/{i['id']}").json() for i in items) if d["outfits"]
    )
    has(detail, ITEM_DETAIL)
    for o in detail["outfits"]:
        has(o, ITEM_OUTFIT)
    upd = client.patch(f"/api/items/{detail['id']}", json={"status": "kaputt"}).json()
    has(upd, ITEM_DETAIL)
    assert upd["status"] == "kaputt"
    # an outfit containing the item now reports it as unavailable
    outfit = client.get(f"/api/outfits/{detail['outfits'][0]['id']}").json()
    assert outfit["unavailable_items"]
    for u in outfit["unavailable_items"]:
        has(u, UNAVAILABLE)


def test_sync(client):
    report = client.post("/api/sync").json()
    has(report, SYNC)
    assert isinstance(report["problems"], list)


def test_image_urls_serve_images(client):
    o = client.get("/api/outfits").json()[0]
    for url in (o["thumb_url"], o["full_url"]):
        r = client.get(url)
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("image/")


def test_js_only_requests_documented_endpoints():
    js = (Path(STATIC_DIR) / "js" / "api.js").read_text(encoding="utf-8")
    paths = set(re.findall(r"/api/[a-z]+", js))
    assert paths == {"/api/categories", "/api/outfits", "/api/items", "/api/sync"}
