# REST API contract

This document is the contract between backend (`src/outfit_planner/api/`) and
frontend (`src/outfit_planner/static/`). Whoever changes an endpoint updates
this file in the same commit.

## Conventions

- Base path `/api`. All bodies are JSON (`Content-Type: application/json`),
  UTF-8, `snake_case` field names.
- Only **present** items and outfits (file exists in `GARDEROBE_DIR`) are
  returned by any endpoint. A non-present id behaves like an unknown id (`404`).
- `path` is the file path relative to `GARDEROBE_DIR`, `/`-separated, Unicode
  NFC. It is the stable identity; `id` is a DB key that stays stable as long as
  the path does.
- Enums:
  - item `source`: `"besitz"` (owned) | `"geplant"` (planned, e.g. to be dyed) | `"zukauf"` (to buy)
  - item `status`: `"ok"` | `"waesche"` (in the laundry) | `"kaputt"` (broken)
- Errors use FastAPI's shape: `{"detail": "..."}` (or a list of validation
  errors for `422`).
  - `404` unknown or non-present id, missing image
  - `400` invalid image path (absolute, contains `..`, escapes `GARDEROBE_DIR`)
  - `422` invalid query parameter or body
- Sorting is case-insensitive (`str.casefold`) everywhere it says "by name".

### Image URLs

Every item and outfit object carries two ready-to-use URLs; the frontend never
builds them itself:

- `thumb_url`: `/api/media/thumb?path=<url-encoded path>&size=400`
- `full_url`:  `/api/media/full?path=<url-encoded path>`

`path` is encoded with `urllib.parse.quote(path, safe="")` (spaces → `%20`,
`/` → `%2F`, umlauts as UTF-8 percent escapes).

## Shared objects

### ItemSummary

```json
{
  "id": 12,
  "path": "Leder Bomberjacke Daunen.jpg",
  "name": "Leder Bomberjacke Daunen",
  "source": "besitz",
  "status": "ok",
  "outfit_count": 6,
  "thumb_url": "/api/media/thumb?path=Leder%20Bomberjacke%20Daunen.jpg&size=400",
  "full_url": "/api/media/full?path=Leder%20Bomberjacke%20Daunen.jpg"
}
```

- `name`: file name without its last extension, trimmed.
- `outfit_count`: number of present outfits that contain this item.

### OutfitSummary

```json
{
  "id": 7,
  "path": "Outfits/Casual/Lederweste über Flanell.jpg",
  "name": "Lederweste über Flanell",
  "category": "Casual",
  "favorite": false,
  "in_manifest": true,
  "item_count": 4,
  "unavailable_items": [
    {"id": 31, "name": "hemd kariert gross", "status": "waesche"}
  ],
  "thumb_url": "/api/media/thumb?path=Outfits%2FCasual%2FLederweste%20%C3%BCber%20Flanell.jpg&size=400",
  "full_url": "/api/media/full?path=Outfits%2FCasual%2FLederweste%20%C3%BCber%20Flanell.jpg"
}
```

- `category`: the folder name under `Outfits/`.
- `in_manifest`: `false` for collages without an entry in `outfits.json`
  (they have no items, `item_count` 0).
- `unavailable_items`: the outfit's items whose status is `waesche` or
  `kaputt`, in outfit order; empty list if none. The UI dims outfits with a
  non-empty list.

## Endpoints

### `GET /api/health`

`200` → `{"status": "ok"}`

### `GET /api/categories`

Categories that have at least one present outfit, sorted by name.

`200`:

```json
[
  {"name": "Casual", "count": 9, "favorite_count": 1},
  {"name": "Klassisch", "count": 2, "favorite_count": 0}
]
```

### `GET /api/outfits`

Query parameters (all optional):

| param      | type   | meaning                                          |
|------------|--------|--------------------------------------------------|
| `category` | string | exact category name; unknown category → `[]`    |
| `favorite` | bool   | `true` only favourites, `false` only non-favourites |

`200`: array of **OutfitSummary**, sorted by category, then name.

```json
[
  {
    "id": 1,
    "path": "Outfits/Klassisch/Herbst gepflegt.jpg",
    "name": "Herbst gepflegt",
    "category": "Klassisch",
    "favorite": true,
    "in_manifest": true,
    "item_count": 4,
    "unavailable_items": [],
    "thumb_url": "/api/media/thumb?path=Outfits%2FKlassisch%2FHerbst%20gepflegt.jpg&size=400",
    "full_url": "/api/media/full?path=Outfits%2FKlassisch%2FHerbst%20gepflegt.jpg"
  }
]
```

### `GET /api/outfits/{id}`

`200`: **OutfitSummary** plus `items`: the outfit's items in display order
(manifest order). Each entry is an **ItemSummary** plus `position` (0-based)
and `note` (string or `null`).

```json
{
  "id": 7,
  "path": "Outfits/Casual/Lederweste über Flanell.jpg",
  "name": "Lederweste über Flanell",
  "category": "Casual",
  "favorite": false,
  "in_manifest": true,
  "item_count": 2,
  "unavailable_items": [],
  "thumb_url": "/api/media/thumb?path=Outfits%2FCasual%2FLederweste%20%C3%BCber%20Flanell.jpg&size=400",
  "full_url": "/api/media/full?path=Outfits%2FCasual%2FLederweste%20%C3%BCber%20Flanell.jpg",
  "items": [
    {
      "position": 0,
      "note": "als Weste (ohne Ärmel)",
      "id": 12,
      "path": "Leder Bomberjacke Daunen.jpg",
      "name": "Leder Bomberjacke Daunen",
      "source": "besitz",
      "status": "ok",
      "outfit_count": 6,
      "thumb_url": "/api/media/thumb?path=Leder%20Bomberjacke%20Daunen.jpg&size=400",
      "full_url": "/api/media/full?path=Leder%20Bomberjacke%20Daunen.jpg"
    },
    {
      "position": 1,
      "note": null,
      "id": 31,
      "path": "hemd kariert gross.jpg",
      "name": "hemd kariert gross",
      "source": "besitz",
      "status": "ok",
      "outfit_count": 3,
      "thumb_url": "/api/media/thumb?path=hemd%20kariert%20gross.jpg&size=400",
      "full_url": "/api/media/full?path=hemd%20kariert%20gross.jpg"
    }
  ]
}
```

`404` unknown id.

### `PATCH /api/outfits/{id}`

Body: `{"favorite": true}` (`favorite` required, boolean).

`200`: the updated outfit in the same shape as `GET /api/outfits/{id}`.
`404` unknown id, `422` invalid body.

### `GET /api/items`

Query parameters (all optional, combined with AND):

| param    | type   | meaning                                                         |
|----------|--------|-----------------------------------------------------------------|
| `source` | enum   | `besitz` \| `geplant` \| `zukauf`                               |
| `status` | enum   | `ok` \| `waesche` \| `kaputt`                                   |
| `q`      | string | case-insensitive substring match on `name` (blank = no filter)  |

Invalid enum values → `422`.

`200`: array of **ItemSummary**, sorted by source (`besitz`, `geplant`,
`zukauf`), then name.

```json
[
  {
    "id": 3,
    "path": "Bomberjacke.jpg",
    "name": "Bomberjacke",
    "source": "besitz",
    "status": "waesche",
    "outfit_count": 2,
    "thumb_url": "/api/media/thumb?path=Bomberjacke.jpg&size=400",
    "full_url": "/api/media/full?path=Bomberjacke.jpg"
  }
]
```

UI filter mapping: "Alle" → no params, "Besitz" → `source=besitz`,
"Zukauf" → `source=zukauf`, "Wäsche" → `status=waesche`, "Kaputt" → `status=kaputt`.

### `GET /api/items/{id}`

`200`: **ItemSummary** plus `outfits`: every present outfit containing the
item, sorted by category, then name. Each entry is an **OutfitSummary** plus
`note` (the note of this item in that outfit, or `null`).

```json
{
  "id": 12,
  "path": "Leder Bomberjacke Daunen.jpg",
  "name": "Leder Bomberjacke Daunen",
  "source": "besitz",
  "status": "ok",
  "outfit_count": 1,
  "thumb_url": "/api/media/thumb?path=Leder%20Bomberjacke%20Daunen.jpg&size=400",
  "full_url": "/api/media/full?path=Leder%20Bomberjacke%20Daunen.jpg",
  "outfits": [
    {
      "note": "als Weste (ohne Ärmel)",
      "id": 7,
      "path": "Outfits/Casual/Lederweste über Flanell.jpg",
      "name": "Lederweste über Flanell",
      "category": "Casual",
      "favorite": false,
      "in_manifest": true,
      "item_count": 4,
      "unavailable_items": [],
      "thumb_url": "/api/media/thumb?path=Outfits%2FCasual%2FLederweste%20%C3%BCber%20Flanell.jpg&size=400",
      "full_url": "/api/media/full?path=Outfits%2FCasual%2FLederweste%20%C3%BCber%20Flanell.jpg"
    }
  ]
}
```

`404` unknown id.

### `PATCH /api/items/{id}`

Body: `{"status": "waesche"}` (`status` required, one of `ok`, `waesche`,
`kaputt`).

`200`: the updated item in the same shape as `GET /api/items/{id}`.
`404` unknown id, `422` invalid body.

### `POST /api/sync`

Re-reads `GARDEROBE_DIR` and `outfits.json` and updates the DB (same as on
startup). No body. Runs synchronously; takes about a second for a few hundred
photos.

`200`: the sync report.

```json
{
  "items_present": 54,
  "items_added": 1,
  "items_removed": 0,
  "outfits_present": 45,
  "outfits_added": 0,
  "outfits_removed": 0,
  "categories": 8,
  "links": 161,
  "problems": [
    "item file missing: 'gibt es nicht.jpg' (outfit 'Herbst gepflegt')"
  ]
}
```

- `*_added`: rows created in this run; `*_removed`: rows newly marked as not
  present (file disappeared). User state of removed rows is kept and returns
  with the file.
- `problems`: human-readable strings (English), empty list if none. Problems
  never make the sync fail.

### `GET /api/media/thumb`

Query: `path` (required, relative to `GARDEROBE_DIR`), `size` (optional int,
default `400`, allowed `64`–`1600`; outside → `422`): the longest edge in pixels.

`200` `image/jpeg`: the image with EXIF orientation applied, scaled down to fit
`size`×`size` (never scaled up), converted to RGB. Thumbnails are cached under
`DATA_DIR/thumbs/` keyed by path, size and the file's mtime; the app never
writes into `GARDEROBE_DIR`. Response header `Cache-Control: public, max-age=86400`.

`400` invalid path (absolute, contains `..`, resolves outside `GARDEROBE_DIR`).
`404` file missing or not an image (`.jpg`, `.jpeg`, `.png`, `.webp`,
case-insensitive).

### `GET /api/media/full`

Query: `path` (required). `200`: the original file, unchanged, with the content
type from its extension. Same `400`/`404` rules as `thumb`.

### Static

- `GET /` → `static/index.html`
- `GET /static/...` → files from `src/outfit_planner/static/`
