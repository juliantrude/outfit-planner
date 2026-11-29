<div align="center">

<img src="src/outfit_planner/static/icon.svg" width="120" alt="Gold clothes hanger on a dark square, the app icon">

# Garderobe-Terminal

**Know in seconds what you can wear today.**

A touch screen next to your wardrobe that shows only the outfits you can put on right now.

</div>

## Stuck in front of the wardrobe?

<img src="assets/readme/story.svg" width="100%" alt="Four-panel story: at 7:40 a puzzled person stands in front of the wardrobe; their dark jeans spin in the washing machine; on the tablet next to the wardrobe a finger taps 'Wäsche' and every outfit with the jeans fades out; at 7:42 the person is dressed in an outfit that works and heads for the door">

## How you use it

<img src="assets/readme/plan.svg" width="100%" alt="Three steps: photos of your clothes and outfits go into a folder on a laptop; a tablet on the wall next to the wardrobe shows them; a finger taps an outfit that still works and the person is dressed">

## What it looks like

<img src="assets/readme/screenshot-outfits.png" width="100%" alt="Tablet screenshot: style tabs above a grid of outfit pictures; outfits with a piece in the wash are faded">

Faded outfits need something that is in the wash. Everything bright, you can wear.

## Try it

```sh
uv sync
uv run python scripts/make_fake_wardrobe.py /tmp/schrank
GARDEROBE_DIR=/tmp/schrank uv run uvicorn outfit_planner.app:create_app --factory
```

Then open http://localhost:8000.

## More

- [How it works inside](docs/how-it-works.md): for developers
- [Set it up on a server and a wall tablet](docs/deployment.md) (German)

> The app has no login. Run it on your home network only.
