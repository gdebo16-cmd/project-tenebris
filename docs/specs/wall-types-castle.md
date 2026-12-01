# Spec — Wall types and a castle set (side track)

Gabriel wants several kinds of wall, and a castle set like his reference pictures (2026-11-30): thick ashlar stone
with **capped merlons** (battlements with a sloped stone cap), **square towers** where walls meet (a crenellated top
with a stone band under it, or a steep **slate pyramid roof**), a **timber wall-walk** inside the wall, and **arched
wooden doors** in stone. His own Prism pictures show the stone and wood he's after: weathered ashlar with moss, dark
weathered planks.

**Status: decisions made, nothing built.**

## Art style (Gabriel, 2026-11-30): keep to his Prism diorama

The reference is Gabriel's Prism picture "Three-quarter view diorama of a semi-realistic dark fantasy hex-board
terrain set on a slate table" (weathered ashlar wall with an arched wooden door, hex flagstones, dark plank tile,
mossy boulders, pines, a lantern), plus his "Tenebris Hex Floor Tile" (dark weathered planks with iron nails).
Every board piece aims at it:

- **Chunky, separate stone blocks:** walls are built from big ashlar blocks in courses, slightly uneven in size,
  edges bevelled and chipped, dark mortar between them; caps and merlons are single big stones. Not a smooth box
  with a picture on it.
- **Moss and wear:** moss on upward faces and in cracks; weathered faces.
- **Cool palette, warm accents:** blue-grey stone and deep blue night air; one warm amber light pooling on the ground
  (lanterns, windows, torches).
- **Dark weathered wood with iron:** heavy planks, iron bands and nails (doors, floors, palisades).
- **Hex flagstones on a slate base:** stone hexes with gaps; the board reads as a diorama slab.
- **Semi-realistic, slightly stylised:** real materials, chunky readable shapes, like a painted miniature.

Pieces already built that don't match yet: the plaster-and-timber houses (R2). In this style they'd have a stone
lower half, dark timber above and darker plaster; to be adjusted later.

## How it works today

- A painted Block line is drawn as one joined stone wall (T9): posts on each hex, plain merlons, 1.2 tall, one stone
  picture for every wall. Gates and doors open it. Rules: a Block hex blocks walking and sight.
- Buildings are objects drawn as plaster-and-timber houses (rework R1 / R2).

## Decided by Gabriel (2026-11-30)

1. **The wall type is picked per wall, with the brush:** Paint → Block gets a type choice; each painted line keeps its
   own type, so one board can have a castle wall and a wooden palisade. Changing a line's type = repaint it.
2. **The castle set is built in code**, so towers join walls at any angle and any shape works. The realism comes from
   **stone and wood textures Gabriel makes in Prism** (weathered ashlar, moss; dark planks), laid across the pieces.
   Towers and the gatehouse are objects placed on a wall.

## Wall types (first set, Claude's suggestion)

- **Castle:** thick ashlar, capped merlons, a timber wall-walk along one side, joins towers and the gatehouse.
- **Stone:** today's wall (rough stone, plain merlons).
- **Palisade:** a wooden stake wall with pointed tops.
- **Plaster:** the houses' plaster and timber, as a garden or town wall.
- **Ruin:** castle stone, broken: uneven heights and gaps in the top (still blocks like any wall).

Looks only: every type blocks walking and sight the same way (rules unchanged).

## Steps

- **W1 Wall type on the brush:** `look.wallTypes` ({ "q,r": type }, looks only, like roofs and cliffs); Paint → Block
  shows the types; painting Block with a type marks those hexes; the eraser, Clear Map and a smaller board remove it.
- **W2 The types drawn:** each type's shape (castle, stone, palisade, plaster, ruin); where two types meet, each
  draws its own half. Sizes and colours in Tune ('Walls: castle', …).
- **W3 Textures:** a folder per type in `assets/textures/wall/` for Gabriel's Prism pictures (colour, and a bump /
  roughness picture if he has them); plain colours until they're there.
- **W4 Towers:** a `tower` object placed on a wall hex: square, taller than the wall, walls stop at it; two tops,
  crenellated (with the stone band) or a slate pyramid roof. Blocks like a wall.
- **W5 Gatehouse:** in a castle wall a Gate becomes an arched gateway with heavy wooden doors.
- **W6 Check:** a castle with towers, a gatehouse and a palisade on one board; movement and sight unchanged.

## As built (2026-11-30)

- **W1** `ccb4545`: `look.wallTypes`, the type row under Paint → Block. **W2** `4c7f575`: `ground/wallKinds.ts` (castle
  blocks, ruin, palisade, plaster; moss shader; each hex draws its own half). **W4** `b891950`: `tower` / `roofTower`
  objects, `models/Towers.tsx`. **W5** `ba17838`: a Gate between castle or ruin walls draws as a gatehouse.
- **W6 check** on scene 11 as saved, with the server's own rule calls: through the gatehouse (-2,6 > -2,7 > -2,8)
  walks and sees; the castle, ruin and plaster walls and both towers refuse a step and block sight; the palisade
  blocks sight and the walk goes round its end. Wall types change no rule.
- **W3** (textures) waits for Gabriel's Prism stone and wood pictures.

## Not in this track

- Climbing walls, walking on the wall-walk, doors that open and close, siege damage.
