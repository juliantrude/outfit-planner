from __future__ import annotations

from fastapi.testclient import TestClient

from outfit_planner.app import create_app


def test_app_starts_syncs_and_serves(settings):
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/health").json() == {"status": "ok"}
        assert "Garderobe" in client.get("/").text
    assert settings.db_path.is_file()
