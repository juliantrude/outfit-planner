from __future__ import annotations

import posixpath
import re
import shutil
import subprocess
from html.parser import HTMLParser
from urllib.parse import urlparse

import pytest
from fastapi.testclient import TestClient

from outfit_planner.app import STATIC_DIR, create_app

IMPORT_RE = re.compile(r"""(?:^|\n)\s*(?:import|export)\s[^'"]*?from\s*['"]([^'"]+)['"]|(?:^|\n)\s*import\s*['"]([^'"]+)['"]""")


class _Refs(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.refs: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "script" and a.get("src"):
            self.refs.append(a["src"])
        if tag == "link" and a.get("href"):
            self.refs.append(a["href"])


def _local(ref: str) -> bool:
    return not urlparse(ref).scheme and not ref.startswith("//")


def _collect(client: TestClient) -> tuple[set[str], list[str]]:
    parser = _Refs()
    parser.feed(client.get("/").text)
    urls = {r for r in parser.refs if _local(r)}
    assert not {r for r in parser.refs if not _local(r)}, "no external resources allowed"
    queue = [u for u in urls if u.endswith(".js")]
    seen: set[str] = set()
    while queue:
        url = queue.pop()
        if url in seen:
            continue
        seen.add(url)
        src = client.get(url).text
        for m in IMPORT_RE.finditer(src):
            spec = m.group(1) or m.group(2)
            if spec.startswith("."):
                target = posixpath.normpath(posixpath.join(posixpath.dirname(url), spec))
                urls.add(target)
                queue.append(target)
    return urls, sorted(seen)


def test_index_and_referenced_assets_served(settings):
    with TestClient(create_app(settings)) as client:
        r = client.get("/")
        assert r.status_code == 200
        assert "<html" in r.text
        urls, _ = _collect(client)
        assert any(u.endswith(".css") for u in urls)
        assert any(u.endswith(".webmanifest") for u in urls)
        assert any(u.endswith(".svg") for u in urls)
        for url in urls:
            assert client.get(url).status_code == 200, url


def test_manifest_icons_served(settings):
    with TestClient(create_app(settings)) as client:
        manifest = client.get("/static/manifest.webmanifest").json()
        assert manifest["name"] == "Garderobe"
        assert manifest["display"] == "fullscreen"
        for icon in manifest["icons"]:
            assert client.get(icon["src"]).status_code == 200


@pytest.mark.skipif(shutil.which("node") is None, reason="node not available")
def test_js_syntax():
    for js in (STATIC_DIR / "js").glob("*.js"):
        subprocess.run(["node", "--check", str(js)], check=True)
