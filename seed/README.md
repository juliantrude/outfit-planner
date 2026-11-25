# Seed

`outfits.json` maps all 45 outfit collages in the wardrobe folder to the item photos they were built from.
It was extracted once (2026-11-26) from the ImageMagick `montage` calls in the style-advisor sessions;
the names were reconciled with later renames, so every path exists in the wardrobe folder.

The live copy is `<GARDEROBE_DIR>/outfits.json`; the style advisor appends new outfits there.
This copy is test data and documents the format:

- `outfits[].category` – folder under `Outfits/`
- `outfits[].image` – collage path relative to the wardrobe folder
- `outfits[].items[].file` – item photo relative to the wardrobe folder (root = owned, `Zukauf/` = to buy)
- `outfits[].items[].note` – optional, how the item is worn (e.g. "als Weste (ohne Ärmel)")
