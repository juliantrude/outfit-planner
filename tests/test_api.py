from __future__ import annotations

import io
import os
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from outfit_planner.app import create_app
from conftest import make_image


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings)) as c:
        yield c


def item_by_name(client, name):
    return next(i for i in client.get("/api/items").json() if i["name"] == name)


def test_categories(client):
    cats = client.get("/api/categories").json()
    assert len(cats) == 8
    assert sum(c["count"] for c in cats) == 45
    assert [c["name"] for c in cats] == sorted((c["name"] for c in cats), key=str.casefold)


def test_outfits_list_and_filters(client):
    allo = client.get("/api/outfits").json()
    assert len(allo) == 45
    cat = allo[0]["category"]
    only = client.get("/api/outfits", params={"category": cat}).json()
    assert only and all(o["category"] == cat for o in only)
    assert client.get("/api/outfits", params={"category": "Nope"}).json() == []
    assert client.get("/api/outfits", params={"favorite": "true"}).json() == []
    assert len(client.get("/api/outfits", params={"favorite": "false"}).json()) == 45
    assert client.get("/api/outfits", params={"favorite": "x"}).status_code == 422
    o = allo[0]
    assert o["thumb_url"].startswith("/api/media/thumb?path=" + quote(o["path"], safe=""))


def test_outfit_detail(client):
    o = client.get("/api/outfits").json()[0]
    d = client.get(f"/api/outfits/{o['id']}").json()
    assert d["item_count"] == len(d["items"]) > 0
    assert [i["position"] for i in d["items"]] == list(range(len(d["items"])))
    assert client.get("/api/outfits/99999").status_code == 404


def test_item_detail_lists_all_outfits(client):
    it = item_by_name(client, "hose dunkel skinny")
    d = client.get(f"/api/items/{it['id']}").json()
    assert it["outfit_count"] == len(d["outfits"]) > 3
    for o in d["outfits"]:
        detail = client.get(f"/api/outfits/{o['id']}").json()
        assert it["id"] in [i["id"] for i in detail["items"]]
    assert client.get("/api/items/99999").status_code == 404


def test_item_filters(client):
    allo = client.get("/api/items").json()
    assert {i["source"] for i in allo} >= {"besitz"}
    assert [i["source"] for i in allo] == sorted(
        (i["source"] for i in allo), key=["besitz", "geplant", "zukauf"].index
    )
    bes = client.get("/api/items", params={"source": "besitz"}).json()
    assert bes and all(i["source"] == "besitz" for i in bes)
    q = client.get("/api/items", params={"q": "  SKINNY "}).json()
    assert q and all("skinny" in i["name"].casefold() for i in q)
    assert client.get("/api/items", params={"status": "kaputt"}).json() == []
    assert client.get("/api/items", params={"status": "bogus"}).status_code == 422
    assert len(client.get("/api/items", params={"q": " "}).json()) == len(allo)


def test_patch_status_marks_outfits_unavailable(client):
    it = item_by_name(client, "hose dunkel skinny")
    r = client.patch(f"/api/items/{it['id']}", json={"status": "waesche"})
    assert r.status_code == 200 and r.json()["status"] == "waesche"
    assert client.get("/api/items", params={"status": "waesche"}).json()[0]["id"] == it["id"]
    affected = [o for o in client.get("/api/outfits").json() if o["unavailable_items"]]
    assert len(affected) == it["outfit_count"]
    assert affected[0]["unavailable_items"] == [
        {"id": it["id"], "name": it["name"], "status": "waesche"}
    ]
    assert client.patch(f"/api/items/{it['id']}", json={"status": "x"}).status_code == 422
    assert client.patch("/api/items/99999", json={"status": "ok"}).status_code == 404


def test_favorite_persists_across_sync(client):
    o = client.get("/api/outfits").json()[3]
    it = item_by_name(client, "hose dunkel skinny")
    r = client.patch(f"/api/outfits/{o['id']}", json={"favorite": True})
    assert r.json()["favorite"] is True and "items" in r.json()
    client.patch(f"/api/items/{it['id']}", json={"status": "kaputt"})
    report = client.post("/api/sync")
    assert report.status_code == 200
    assert report.json()["outfits_present"] == 45 and report.json()["problems"] == []
    assert client.get(f"/api/outfits/{o['id']}").json()["favorite"] is True
    assert [x["id"] for x in client.get("/api/outfits", params={"favorite": "true"}).json()] == [
        o["id"]
    ]
    assert client.get(f"/api/items/{it['id']}").json()["status"] == "kaputt"
    assert client.patch(f"/api/outfits/{o['id']}", json={}).status_code == 422
    assert client.patch("/api/outfits/99999", json={"favorite": True}).status_code == 404


def test_non_present_is_404(client, wardrobe):
    it = item_by_name(client, "Socken bunt")
    (wardrobe / "Socken bunt.jpg").unlink()
    client.post("/api/sync")
    assert client.get(f"/api/items/{it['id']}").status_code == 404
    assert all(i["id"] != it["id"] for i in client.get("/api/items").json())


def test_thumb_orientation_and_cache(client, wardrobe, settings):
    p = wardrobe / "gedreht.jpg"
    im = Image.new("RGB", (200, 100), (200, 0, 0))
    exif = Image.Exif()
    exif[0x0112] = 6
    im.save(p, format="JPEG", exif=exif)
    r = client.get("/api/media/thumb", params={"path": "gedreht.jpg", "size": 64})
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"
    assert "max-age" in r.headers["cache-control"]
    out = Image.open(io.BytesIO(r.content))
    assert out.size == (32, 64)  # rotated to portrait, aspect kept
    assert list((settings.data_dir / "thumbs").glob("*.jpg"))
    r2 = client.get("/api/media/thumb", params={"path": "gedreht.jpg", "size": 64})
    assert r2.content == r.content
    # never scaled up
    r3 = client.get("/api/media/thumb", params={"path": "gedreht.jpg", "size": 1600})
    assert Image.open(io.BytesIO(r3.content)).size == (100, 200)


def test_thumb_rgba_png(client, wardrobe):
    Image.new("RGBA", (10, 10), (255, 0, 0, 0)).save(wardrobe / "t.png")
    r = client.get("/api/media/thumb", params={"path": "t.png"})
    out = Image.open(io.BytesIO(r.content))
    assert out.mode == "RGB" and out.getpixel((5, 5)) == (18, 18, 18)


def test_thumb_size_validation(client):
    p = {"path": "Socken bunt.jpg"}
    assert client.get("/api/media/thumb", params={**p, "size": 10}).status_code == 422
    assert client.get("/api/media/thumb", params={**p, "size": 5000}).status_code == 422


def test_full_streams_original(client, wardrobe):
    r = client.get("/api/media/full", params={"path": "Socken bunt.jpg"})
    assert r.status_code == 200 and r.content == (wardrobe / "Socken bunt.jpg").read_bytes()
    assert r.headers["content-type"] == "image/jpeg"


@pytest.mark.parametrize("endpoint", ["thumb", "full"])
def test_path_traversal_rejected(client, wardrobe, endpoint):
    outside = wardrobe.parent / "secret.jpg"
    make_image(outside)
    url = f"/api/media/{endpoint}"
    for bad in ["../secret.jpg", "Outfits/../../secret.jpg", str(outside), "/etc/passwd"]:
        assert client.get(url, params={"path": bad}).status_code == 400, bad
    os.symlink(outside, wardrobe / "link.jpg")
    assert client.get(url, params={"path": "link.jpg"}).status_code == 400


@pytest.mark.parametrize("endpoint", ["thumb", "full"])
def test_missing_and_non_image(client, endpoint):
    url = f"/api/media/{endpoint}"
    assert client.get(url, params={"path": "nope.jpg"}).status_code == 404
    assert client.get(url, params={"path": "outfits.json"}).status_code == 404
    assert client.get(url, params={"path": "Zukauf/Quellen.txt"}).status_code == 404
