# Spec — Board shapes (side track B1–B4)

Letting the DM pick the outline of a whole board from a dropdown: hexagon (today's), rectangle or square.
The hexes do not change. A rectangle board is still made of hexes, 5 ft each; only which hexes are on the board changes.

**Status: decisions made, nothing built.** B1 is next, with Gabriel's go-ahead.

## Decided by Gabriel (2026-11-30)

- A board's shape is a choice in a dropdown: **hex, rectangle, square**.
- **A square is square in feet, not in hex count.** Hex columns sit about 4.33 ft apart and hexes in a column 5 ft
  apart, so a 100 ft square is 20 hexes tall and 23 columns wide. (Claude suggested it; Gabriel: "Yes, use them".)
- **A rectangle is any width and height** the DM picks, inside a minimum and a maximum. Not a fixed list.
- **Changing the shape of a board that has things on it follows today's resize rule:** what falls outside is removed,
  and the change is refused while a token would be left outside. The browser asks first and says how much goes.
- **The rim runs straight** along a rectangle's stepped sides and covers the steps.

## Assumed until Gabriel says otherwise

- The limits: `cols` and `rows` are each from 6 to 60. (Today's smallest board is 21 hexes across and its biggest 61.)
- A square stores `rows` only. Its columns are worked out: `cols = round(rows × 2 / √3)`.
- The dropdown sits next to **Board size** in the Scene tab, **DM only**, and works in the Map Editor and in a Play Session
  wherever Board size does today.
- A board with no saved shape is a hexagon of its saved radius, so **old boards do not change**.
- The centre of every shape is hex `0,0`, as today.
- The biggest board of any shape holds no more hexes than today's biggest (radius 30, about 2,800 hexes; 60 × 46 is the widest rectangle that fits), so a full
  board costs the same to draw and to send.

## What a board stores

Today (`SceneLook` in `packages/rules/src/board/scene.ts`): `radius`, one of `BOARD_SIZES`. Missing = 12.

Added by this spec, all inside `look`:

| Field | Values | Meaning |
|---|---|---|
| `shape` | `'hex'`, `'rect'`, `'square'`, optional | The outline. Missing = `'hex'`. |
| `cols` | whole number, optional | Rectangle only: how many columns of hexes wide. |
| `rows` | whole number, optional | Rectangle and square: how many hexes tall. |

`radius` stays and still sizes a hexagon. No migration: `look` is already saved as one JSON value per scene.
A square saves `rows` only; `boardOf` works out its `cols` (see Assumed), so a square can never be saved lopsided.

## Rules (server is authoritative)

All in `packages/rules`, used by the server and the browser.

- **One answer to "what is this board?"** `boardOf(look)` → `{ shape, radius }` or `{ shape, cols, rows }`. It replaces
  `radiusOf(look)` wherever a caller means "the board", and gives the old answer for a board with no shape.
- **One answer to "is this hex on it?"** `onBoard(hex, board)`:
  - hexagon: within `radius` steps of the centre (today's sum);
  - rectangle and square: the hex's column is within `cols`, and its place in that column is within `rows`. A hex's
    column is `q`; its place in the column is `r + floor(q / 2)` (every other column sits half a hex lower).
- `boardHexes(board)` lists every hex on the board, for the browser to draw and for sight.
- `keepOnBoard`, `footprintOnBoard`, `checkFeatureChange`, `findWalk` (`Walker.radius`) and `visibleFrom` take the
  board in place of a radius. Nothing about movement cost, walls or sight lines changes.
- `checkLookChange` accepts `shape`, `cols` and `rows`, and refuses a shape it does not know or a size outside the limits.

## Server

`sceneController.js` passes `boardOf(scene.look)` in the nine places that pass `radiusOf(scene.look)` today (paint, place
and move a token, the object editor, the look change).

A change of shape or size goes through `PUT /api/scenes/:id/look`, as a size change does now: refused while a token
would be left outside ("Move the tokens inside the smaller board first"), then terrain, surfaces, features, fog memory
and heights are trimmed with `keepOnBoard`, in one save, and the table is told once.

## The picture

These draw from the radius today and must draw from the board's outline:

| File | What changes |
|---|---|
| `ground/TableScenery.tsx` | The wooden rim (`rimOuter`): six-sided today, four-sided for a rectangle. The most new drawing code. |
| `ground/TableNatural.tsx`, `ground/hexMath.ts` | The blended ground covers the outline. |
| `HexGrid.tsx`, `HoverLayer.tsx` | The grid lines and the hexes that take clicks. |
| `BoardCamera.tsx` | `boardBox`: what "Fit" frames. |
| `lighting/BoardWorld.tsx`, `lighting/BoardAtmosphere.tsx` | Fog, dust and light reach, sized to the board. |
| `toolbar/BoardSize.tsx` | Gains the Shape dropdown, and width and height boxes when the shape is not a hexagon. |

## Steps

- **B1 Rules: shapes.** `shape`, `cols`, `rows` on `SceneLook`; `boardOf`, `onBoard(hex, board)`, `boardHexes`; the
  other rules take a board. Done when: tests cover each shape's outline (corner hexes on, the hex just outside off),
  a board with no shape behaving exactly as today, and a walk and a line of sight stopping at a rectangle's edge.
- **B2 Server: every check uses the shape.** The look change accepts and checks a shape. Done when: a paint, a token
  move and an object move outside a rectangle are each refused, and a shape change trims the board in one save and is
  refused while a token would be left outside.
- **B3 The picture follows the outline.** Rim, ground, grid, hover, fog and camera. Done when: each shape draws with no
  ground or grid outside its rim, in both Tiles and Natural, and "Fit" frames the whole board.
- **B4 The dropdown.** Shape, and width and height, beside Board size. Done when: the DM switches a board between the
  three shapes, reloads, and a second browser sees the change on the live board.

B1 and B2 change no screens and can be checked with tests and requests alone. B3 is where most of the time goes.

## Not in this spec

- Free-form boards (painting which hexes exist), round boards, or boards with holes.
- Changing a hex's size or the 5 ft scale.

## As built

**B1 (2026-11-30, Claude, branch `feat/board-shapes`):**
- The outline type is `BoardOutline`, not `Board`: the rules already have a `Board` (the terrain a token walks on).
- `onBoard(hex, board)` takes a `BoardOutline` or, as before, a plain number meaning a hexagon of that radius. So
  every caller from before B1 still works unchanged, and B2 swaps them over one at a time.
- `keepOnBoard`, `footprintOnBoard`, `checkFeatureChange` and `Walker.radius` accept the same two things.
- `visibleFrom(eyes, blockers, radius, board?)`: `radius` is still how far the eyes see; the new optional `board`
  keeps what is seen on the board.
- `onRectBoard(hex, cols, rows)` is the rectangle rule; `boardHexes` asks it, so "on the board" and "drawn" cannot differ.
- With an even number of columns or rows, the extra one is on the low side (4 columns are q -2..1).
- The biggest square that fits the limits is 48 rows (240 ft): 55 columns, 2,640 hexes.
- **Correction:** an earlier note here said `tableNews.js` had a bug in `.filter(onBoard)`. It did not. That `onBoard`
  was the file's own small helper, which takes a hex key and ignores the second thing `filter` hands it. Claude misread it.

**B2 (2026-11-30, Claude, branch `feat/board-shapes`):**
- `sceneController.js`: paint, placing and moving a token, and the object editor all pass `boardOf(look)`.
- `setLook`: works out the outline the change would give and compares it with today's. If it differs, the change is
  refused while a token would be left outside ("Move the tokens inside the new board first"), then terrain, surfaces,
  features, fog memory and heights are trimmed. A `radius` sent to a rectangle board is saved but trims nothing,
  because the outline did not change.
- The trim is one request and one message to the table, but four small saves and then the look, as a resize was before.
- `tableNews.js`: fog sight passes the board to `visibleFrom` and reaches `cols + rows` on a rectangle.
- Switching shape leaves the old `cols` / `rows` / `radius` in the saved look. `boardOf` ignores the ones the shape
  does not use, so switching back to a hexagon gives the radius the board had before.
- The browser's "this removes N hexes" confirm (Gabriel's decision 3) is B4's: the server just trims.

**B3 (2026-11-30, Claude, branch `feat/board-shapes`):**
- `ground/hexMath.ts`: `frameOf(board)` works out once where a board sits in the world: `reach` (how many rings of
  hexes hold it; a hexagon's radius) and `box` (a rect board's straight rim edges; null for a hexagon). `sheetOf`
  gives the flat sheet the ground and grid are drawn on.
- `useTableController.ts`: `frame`, with `hexes` from `boardHexes` and `radius` = `frame.reach`. So everything that
  only needs "how big" (lights, weather, dust, the room, the mouse sheet) still takes a radius and was not changed.
- The pieces that need the outline take the frame: the rim (`TableScenery.tsx`, four-sided for a rect), the Natural
  ground (`TableNatural.tsx`, a `uRimBox` clip), the grid (`HexGrid.tsx`), hover and clicks (`HoverLayer.tsx`), the
  brush (`brushAround`), and the camera's Fit (`BoardCamera.tsx`).
- A rect board's middle is not exactly hex `0,0` (every other column sits half a hex lower, and an even count puts
  the extra on one side), so the sheets and the camera use the box's own middle.
- The rim sits just outside the outermost hexes and runs straight. In Tiles the small gaps along the stepped sides
  show the tabletop, as the gaps along a hexagon board's sides always have; in Natural the ground fills to the rim.
- The room's table (`Room`) is still six-sided under any board, sized to hold it.

**B4 (2026-11-30, Claude, branch `feat/board-shapes`):**
- `toolbar/BoardSize.tsx` is now the board picker: a Shape dropdown (Hexagon, Rectangle, Square), then the radius list
  for a hexagon, Columns and Rows for a rectangle, or Rows for a square, with the size in feet shown under them.
- **Changes are sent with an Apply button**, which shows only when the choice differs from the saved board. Before
  B4 the radius list saved as soon as it was changed; with number boxes that would send a board on every keystroke.
- Before a change that leaves work outside the new board, the browser asks, with the count from `hexesOutside`
  (rules, unit-tested): terrain, ground, objects and raised ground, each hex counted once.
- After a size or shape change the browser fetches the board again (`useSetLook`), because the server may have
  trimmed it. Before B4 a smaller radius left the removed objects on screen until a reload.
- A size that isn't allowed hides Apply and says what the limits are.
