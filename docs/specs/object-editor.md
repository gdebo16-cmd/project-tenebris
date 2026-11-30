# Spec — Object editor (side track O1–O6)

Selecting, turning, sizing, moving, copying and deleting the objects a DM has placed on a board.

## Decided by Gabriel (2026-11-29)

- **Rotation is in 60° steps.** Six facings, matching the six sides of a hex, so walls and other connecting pieces line up.
- **A piece that covers more than one hex turns around one anchor hex.** On an uneven piece the DM picks which of its hexes is the anchor.
- **All of it is DM only.**
- **It works in a Play Session as well as the Map Editor** (Gabriel, 2026-11-30, "Sessions too"; see
  `docs/specs/table-toolbar.md`, TB4). The controls are a card by the board, not a panel.

## Assumed until Gabriel says otherwise

- An object that has never been turned keeps today's look (a fixed random facing for its hex), so old boards don't change.

## What an object stores

Today (`Feature` in `packages/rules/src/board/terrain.ts`): `kind`, `size`, `color`, `model`. An object is saved under the hex it stands on.

Added by this spec:

| Field | Values | Meaning |
|---|---|---|
| `turn` | whole number 0–5, optional | How many 60° steps the object is turned, clockwise seen from above. Missing = never turned (old random facing). |
| `anchor` | whole number, optional | Which hex of the model's footprint sits on the object's own hex. Missing = the first one (0). Only matters for footprints of more than one hex. |

No migration: `features` is already saved as one JSON value per scene, and both fields are optional.

## Rules (server is authoritative)

All in `packages/rules`, used by the server and by the browser's preview.

- **Turning a footprint.** One 60° clockwise step turns the hex offset `(q, r)` into `(-r, q + r)`. The hexes an object covers are: take each footprint hex, subtract the anchor hex, turn it `turn` times, add the object's own hex.
- `modelFootprint(origin, feature)` uses `turn` and `anchor`, so movement (`wallsOf`, `stepCost`) and sight (`sightOf`) follow the turned shape with no other change.
- The server checks every change: DM of the campaign, `turn` is 0–5, `anchor` is a hex the footprint has, the turned footprint stays on the board. A change that fails is refused with a reason and nothing is saved.
- The picture must match the rules: a model's own origin sits on its first footprint hex. With another anchor, the picture shifts by the anchor's offset before it turns.

## The tools

One new tool, **Select**, in the Map Editor's Objects tab. Clicking an object selects it: a ring on its anchor hex, its covered hexes tinted, and a small panel.

| Control | What it does | Keyboard |
|---|---|---|
| Name | Shows what the object is (e.g. "Eclipse Pine") | |
| Turn left / right | One 60° step | Q / E |
| Size | 0.5–2, as today | |
| Anchor | Only for footprints of more than one hex: click one of the tinted hexes to make it the anchor | |
| Move | Click another hex to move the object there | M |
| Duplicate | The next click places a copy with the same turn and size | D |
| Delete | Removes it | Delete |
| Deselect | | Esc |

A change that would push the footprint off the board, or that the server refuses, is not applied and the panel says why.

## Server

Placing keeps `POST /api/scenes/:id/paint` (it gains optional `turn` and `anchor` on `feature`).

New: `PATCH /api/scenes/:id/features/:hexKey` with any of `{ turn, size, anchor, moveTo }` → the scene's `features`. Move is "delete here, place there" in one save, so two browsers never see half a move. Everyone on the table gets the change through the existing `table` message.

## Steps

- **O1 Rules: turn and anchor.** `turn` and `anchor` on `Feature`, the turn function, `modelFootprint` using both. Done when: tests cover all six turns of a two-hex footprint, an anchor on the second hex, and a turned piece blocking the right hexes.
- **O2 Server: change an object.** The `PATCH` route with its checks; `paint` accepts `turn` and `anchor`. Done when: a turn, a resize and a move each save and reload, and a bad `turn`, a foreign campaign and an off-board footprint are each refused.
- **O3 Select.** The Select tool, the ring, the tinted footprint, the panel with the name. Done when: clicking an object selects it, clicking empty ground deselects, and brushes still work when Select is off.
- **O4 Turn and size.** Turn buttons, Q / E, the size control; models and simple shapes both draw the saved facing. Done when: a wall turned to each of the six facings reloads the same and a second browser sees it turn.
- **O5 Move, duplicate, delete.** Done when: each works from the panel and the keyboard, and a refused move leaves the object where it was.
- **O6 Anchor for uneven pieces.** Picking the anchor hex on a footprint of more than one hex; the picture shifts to match. Done when: a three-hex piece turned around each of its hexes covers exactly the hexes the server says it does.

O1–O2 change no screens and can be checked with tests alone. O6 can wait until the first model with more than one hex exists (today's three Eclipse models are one hex each).
