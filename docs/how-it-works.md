# How it works inside

The README shows what the Garderobe-Terminal does for you; this page shows how it does it.

## 1 · No typing, just photos

A photo in the folder is an item; where it lies says what it is (owned, planned, to buy, or an outfit in a category). The app only reads the folder and keeps favourites and status on its own side.

<img src="../assets/readme/folder-rules.svg" width="100%" alt="Files on the left mapped to kinds on the right: root photo to owned item, '(geplant)' to planned item, Zukauf to item to buy, Outfits/Casual to an outfit in category Casual, Anproben and text files ignored">

## 2 · Every outfit a piece belongs to

Tap an outfit and you see its pieces; tap the jeans and you see every outfit that needs them, grouped by style.

<img src="../assets/readme/both-ways.svg" width="100%" alt="The item 'hose dunkel skinny' linked to four outfits in Casual, Smart Casual, Streetwear and Klassisch">

## 3 · Only what you can wear lights up

One tap on *Wäsche* or *Kaputt*, and every outfit with that piece fades out with a hint. The bright tiles are the ones you can put on right now.

<img src="../assets/readme/laundry.svg" width="100%" alt="Status buttons OK, Wäsche, Kaputt with Wäsche selected; two of four outfit tiles dim with an amber border and a hint 'Gerade in der Wäsche: hose dunkel skinny'">

<img src="../assets/readme/screenshot-item.png" width="100%" alt="Tablet screenshot of an item detail: the trousers with status Wäsche selected, and its outfits grouped by category, all dimmed">

## 4 · Mix-ups caught before the morning

A check compares the outfit list with the photos and names every missing or extra file, so a renamed photo never leaves an outfit half empty at 7:40.

<img src="../assets/readme/check.svg" width="100%" alt="Terminal running the check command: one missing item file, one collage without manifest entry, exit code 1">

## The whole system

<img src="../assets/readme/hero.svg" width="100%" alt="Four stages: wardrobe folder with item photos and outfit collages, outfits.json linking outfits to items, a sync into SQLite, and a wall tablet showing the result">

The outfit list format is in [`seed/README.md`](../seed/README.md), the server API in [`api.md`](api.md).
