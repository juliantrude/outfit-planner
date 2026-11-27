from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import make_image, seed_manifest
from outfit_planner.check import main


def test_check_ok(wardrobe: Path, capsys):
    assert main([str(wardrobe)]) == 0
    assert "OK" in capsys.readouterr().out


def test_check_reports_every_problem(wardrobe: Path, capsys):
    data = seed_manifest()
    data["outfits"][0]["items"].append({"file": "fehlt.jpg"})
    data["outfits"].append(dict(data["outfits"][1]))  # duplicate outfit
    data["outfits"].append(
        {"category": "Casual", "name": "Phantom", "image": "Outfits/Casual/Phantom.jpg", "items": []}
    )
    (wardrobe / "outfits.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    make_image(wardrobe / "Outfits" / "Casual" / "Ohne Eintrag.jpg")

    assert main([str(wardrobe)]) == 1
    out = capsys.readouterr().out
    assert "fehlt.jpg" in out
    assert "duplicate outfit" in out and data["outfits"][1]["image"] in out
    assert "Outfits/Casual/Phantom.jpg" in out
    assert "Outfits/Casual/Ohne Eintrag.jpg" in out


def test_check_module_entrypoint(wardrobe: Path):
    (wardrobe / "Bomberjacke.jpg").unlink()
    proc = subprocess.run(
        [sys.executable, "-m", "outfit_planner.check", str(wardrobe)],
        capture_output=True, text=True,
    )
    assert proc.returncode == 1
    assert "Bomberjacke.jpg" in proc.stdout


def test_check_usage_errors(tmp_path: Path):
    assert main([]) == 2
    assert main([str(tmp_path / "nope")]) == 2


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores file permissions")
def test_check_reports_unreadable_folder(wardrobe: Path, capsys):
    folder = wardrobe / "Outfits" / "Casual"
    folder.chmod(0o000)
    try:
        assert main([str(wardrobe)]) == 1
    finally:
        folder.chmod(0o755)
    assert "Outfits/Casual" in capsys.readouterr().out
