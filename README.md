<div align="center">

<img src="src/outfit_planner/static/icon.svg" width="120" alt="Gold clothes hanger on a dark square, the app icon">

# Garderobe-Terminal

**Know in seconds what you can wear today.**

For anyone with more outfit ideas than mornings: a touch screen next to the wardrobe.<br>
Unlike a photo folder, it knows which outfits are out because a piece is in the wash.

</div>

## Stuck in front of the wardrobe?

<img src="assets/readme/story.svg" width="100%" alt="Four-panel story: at 7:40 a puzzled person stands in front of the wardrobe; their dark jeans spin in the washing machine; on the tablet next to the wardrobe a finger taps 'Wäsche' and every outfit with the jeans fades out; at 7:42 the person is dressed in an outfit that works and heads for the door">

## Why a photo folder is not enough

<img src="assets/readme/alternatives.svg" width="100%" alt="Today versus with the terminal: on the left a worried person scrolls through 45 outfit photos on a phone and wonders which ones need the jeans in the wash; on the right the jeans are marked Wäsche, their outfits are dimmed and the three that still work glow">

In the wardrobe this was built for, the dark skinny jeans are in **19 of 45 outfits**. One wash, and four in ten outfits are out, and a folder of photos cannot tell you which.

## Three steps to a calm morning

<img src="assets/readme/plan.svg" width="100%" alt="Three steps: item photos and outfit collages go into a folder on a laptop; a tablet on the wall next to the wardrobe shows them; a finger taps an outfit that still works and the person is dressed">

## What only it does

### 1 · No typing, just photos

A photo in the folder is an item; where it lies says what it is (owned, planned, to buy, or an outfit in a category). The app only reads the folder and keeps favourites and status on its own side.

<img src="assets/readme/folder-rules.svg" width="100%" alt="Files on the left mapped to kinds on the right: root photo to owned item, '(geplant)' to planned item, Zukauf to item to buy, Outfits/Casual to an outfit in category Casual, Anproben and text files ignored">

### 2 · Every outfit a piece belongs to

Tap an outfit and you see its pieces; tap the jeans and you see every outfit that needs them, grouped by style.

<img src="assets/readme/both-ways.svg" width="100%" alt="The item 'hose dunkel skinny' linked to four outfits in Casual, Smart Casual, Streetwear and Klassisch">

### 3 · Only what you can wear lights up

One tap on *Wäsche* or *Kaputt*, and every outfit with that piece fades out with a hint. The bright tiles are the ones you can put on right now.

<img src="assets/readme/laundry.svg" width="100%" alt="Status buttons OK, Wäsche, Kaputt with Wäsche selected; two of four outfit tiles dim with an amber border and a hint 'Gerade in der Wäsche: hose dunkel skinny'">

<img src="assets/readme/screenshot-item.png" width="100%" alt="Tablet screenshot of an item detail: the trousers with status Wäsche selected, and its outfits grouped by category, all dimmed">

### 4 · Mix-ups caught before the morning

A check compares the outfit list with the photos and names every missing or extra file, so a renamed photo never leaves an outfit half empty at 7:40.

<img src="assets/readme/check.svg" width="100%" alt="Terminal running the check command: one missing item file, one collage without manifest entry, exit code 1">

### How it works inside

<img src="assets/readme/hero.svg" width="100%" alt="Four stages: wardrobe folder with item photos and outfit collages, outfits.json linking outfits to items, a sync into SQLite, and a wall tablet showing the result">

## Already running a real wardrobe

45 outfits in 8 styles, put together by an AI style advisor from 53 real pieces: the wardrobe this app was built for. 48 tests cover the folder sync, the API and the contract with the UI.

<img src="assets/readme/screenshot-outfits.png" width="100%" alt="Tablet screenshot: category tabs with counts above a grid of outfit collages; two outfits are dimmed with the badge 'Teile nicht verfügbar'">

## Try it in two minutes

```sh
uv sync                                                   # Python ≥ 3.12
uv run python scripts/make_fake_wardrobe.py /tmp/schrank  # or use your own folder
GARDEROBE_DIR=/tmp/schrank uv run uvicorn outfit_planner.app:create_app --factory
# open http://localhost:8000
```

On a server: `GARDEROBE_PATH=/srv/garderobe docker compose up -d --build`.

Tomorrow at 7:40 the jeans are in the wash, and at 7:42 you are out the door.

## More

- [Deployment, tablet kiosk mode and configuration](docs/deployment.md) (German): Docker, env vars, getting photos onto the server, Fully Kiosk Browser
- [`outfits.json` format](seed/README.md): fields and a real 45-outfit example
- [REST API](docs/api.md): the contract between server and UI
- [`CLAUDE.md`](CLAUDE.md): code layout and project rules
- [`scripts/readme_screenshots.py`](scripts/readme_screenshots.py): regenerates the screenshots from drawn demo garments

> The app has no login. Run it on your home network only, or put it behind an authenticating proxy.

Built with FastAPI, SQLModel and plain ES modules.
