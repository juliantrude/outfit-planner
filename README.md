<div align="center">

<img src="src/outfit_planner/static/icon.svg" width="120" alt="Gold clothes hanger on a dark square, the app icon">

# Garderobe-Terminal

**A touch terminal for the wall next to your wardrobe: every outfit, every item, always with photos.**

Your photo folder is the database · item ↔ outfit both ways · laundry dims outfits · tablet kiosk PWA · no build step

</div>

## Standing in front of your wardrobe

It's 7:40, you leave in ten minutes, and the outfits your style advisor put together for you are 45 collages buried in a photo folder on your laptop. Your dark skinny jeans are in the wash, and you can't remember which of those outfits need them.

With this app, a tablet hangs next to the wardrobe: you tap *Smart Casual*, flip through the collages, and tap one to see exactly which pieces it is made of. The jeans get one tap on *Wäsche*, and every outfit that needs them fades out.

What stays bright is what you can put on today, so you pick in seconds instead of guessing.

<img src="assets/readme/hero.svg" width="100%" alt="Four stages: wardrobe folder with item photos and outfit collages, outfits.json linking outfits to items, a sync into SQLite, and a wall tablet showing the result">

<img src="assets/readme/screenshot-outfits.png" width="100%" alt="Tablet screenshot: category tabs with counts above a grid of outfit collages; two outfits are dimmed with the badge 'Teile nicht verfügbar'">

## What makes it different

### 1 · Your photo folder is the database

Drop photos into a folder, the location says what they are. The app mounts it read-only, indexes it into SQLite on start or on "Neu einlesen", and keeps favourites and status for every path that did not change.

<img src="assets/readme/folder-rules.svg" width="100%" alt="Files on the left mapped to kinds on the right: root photo to owned item, '(geplant)' to planned item, Zukauf to item to buy, Outfits/Casual to an outfit in category Casual, Anproben and text files ignored">

### 2 · Item and outfit, both ways

`outfits.json` lists each outfit's items in collage order. Tap an outfit and you get its items; tap an item and you get every outfit that uses it, grouped by category.

<img src="assets/readme/both-ways.svg" width="100%" alt="The item 'hose dunkel skinny' linked to four outfits in Casual, Smart Casual, Streetwear and Klassisch">

### 3 · Laundry dims outfits

Mark an item as *Wäsche* or *Kaputt* and every outfit containing it fades out with a hint, so the bright tiles are the ones you can put on right now.

<img src="assets/readme/laundry.svg" width="100%" alt="Status buttons OK, Wäsche, Kaputt with Wäsche selected; two of four outfit tiles dim with an amber border and a hint 'Gerade in der Wäsche: hose dunkel skinny'">

<img src="assets/readme/screenshot-item.png" width="100%" alt="Tablet screenshot of an item detail: the trousers with status Wäsche selected, and its outfits grouped by category, all dimmed">

### 4 · Check the manifest first

A CLI compares `outfits.json` with the folder and prints every problem. The sync reports the same problems instead of crashing, also for folders it cannot read.

<img src="assets/readme/check.svg" width="100%" alt="Terminal running the check command: one missing item file, one collage without manifest entry, exit code 1">

## Quick start

```sh
uv sync                                                   # Python ≥ 3.12
uv run python scripts/make_fake_wardrobe.py /tmp/schrank  # or use your own folder
GARDEROBE_DIR=/tmp/schrank uv run uvicorn outfit_planner.app:create_app --factory
# open http://localhost:8000
```

On a server: `GARDEROBE_PATH=/srv/garderobe docker compose up -d --build`.

## More

- [Deployment, tablet kiosk mode and configuration](docs/deployment.md) (German): Docker, env vars, getting photos onto the server, Fully Kiosk Browser
- [`outfits.json` format](seed/README.md): fields and a real 45-outfit example
- [REST API](docs/api.md): the contract between server and UI
- [`CLAUDE.md`](CLAUDE.md): code layout and project rules
- [`scripts/readme_screenshots.py`](scripts/readme_screenshots.py): regenerates the screenshots from drawn demo garments

> The app has no login. Run it on your home network only, or put it behind an authenticating proxy.

Built with FastAPI, SQLModel and plain ES modules.
