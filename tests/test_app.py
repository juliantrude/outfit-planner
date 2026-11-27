from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

from outfit_planner.app import create_app


def test_app_starts_syncs_and_serves(settings):
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/health").json() == {"status": "ok"}
        assert "Garderobe" in client.get("/").text
    assert settings.db_path.is_file()


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores file permissions")
def test_app_starts_with_unreadable_wardrobe(settings, caplog):
    root = settings.garderobe_dir
    root.chmod(0o000)
    try:
        with TestClient(create_app(settings)) as client:
            assert client.get("/api/health").status_code == 200
    finally:
        root.chmod(0o755)
    assert "unreadable" in caplog.text
