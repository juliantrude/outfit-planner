# Outfit Planner (Garderobe-Terminal)

Tablet kiosk web app: outfit collages by category and clothing items from a wardrobe photo folder.

## Layout

- `src/outfit_planner/`
  - `config.py` – env `GARDEROBE_DIR` (required), `DATA_DIR` (default `./data`); DB `DATA_DIR/garderobe.db`
  - `models.py` – SQLModel tables `Item`, `Outfit`, `OutfitItem`. ERP extensions = new tables, don't change these.
  - `wardrobe.py` – folder scan + classification rules; `manifest.py` – `outfits.json` parsing/validation
  - `sync.py` – `sync(session, dir) -> SyncReport`; `check.py` – CLI
  - `api/` – thin routers; add each to `api.routers` (included by `app.create_app`)
  - `static/` – plain HTML/CSS/JS ES modules, German UI, no build step, no CDN
- `docs/api.md` – REST contract between backend and frontend; update it in the same commit as any endpoint change.
- `seed/outfits.json` – real manifest used as test data. Do not edit.

## Commands

- Tests: `uv run pytest -q`
- Check a wardrobe manifest: `uv run python -m outfit_planner.check <dir>`
- Run: `GARDEROBE_DIR=... uv run uvicorn outfit_planner.app:create_app --factory`

## Agreements

- Never write into `GARDEROBE_DIR`; all state in `DATA_DIR`.
- Identity = path relative to `GARDEROBE_DIR`, NFC-normalised. Never store absolute paths.
- Display name = file name without last extension, trimmed.
- Never commit real photos; tests make dummy images with Pillow in `tmp_path`.
- No business logic in routes (keep it in `sync`/`manifest`/domain modules).
- UI text German; code, identifiers, comments, docs English.
