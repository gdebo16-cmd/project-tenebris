# Spec — T9 Walls (Real terrain side track)

A line of Block hexes becomes one joined wall that looks like a wall, in both board styles, with a gate where the DM
wants one. Built in code, like the T8 cliffs. Picking the wall's look (stone, brick, wooden palisade...) comes later.

**Status: done, T9 ticked 2026-11-30.**

Done when (CHECKLIST.md): a painted wall line with a bend and a gate makes one joined wall that blocks movement and
sight.

## How it works today

- **Rules:** Block is painted per hex (`terrain: 'block'`). A Block hex can't be walked into or seen through. That
  stays exactly as it is.
- **Tiles style:** each Block hex is a whole hex-shaped stone block, a little taller or shorter at random, with one
  stone picture laid across all of them so a row reads as one mass.
- **Natural style:** the same hex blocks, but **with no stone picture**: plain grey. This is the "Natural should show
  a wall" problem.
- Walls stand about 1 unit tall. A height level is now drawn 0.6 (T8), so a wall is under two levels high.

## Decided by Gabriel (2026-11-30)

- Block hexes should **look like walls**, and Natural must show them as walls too.
- **Built in code** (no models).
- **The wall's look will be pickable later**; T9 uses one look.
- His answers to the five questions below (he wrote each one out):
  1. **A wall along the line**, with a post where lines meet.
  2. **2 levels tall** (1.2).
  3. **A Gate object**: an archway joined to the wall that tokens walk through. Open and close come later.
  4. **Battlements.**
  5. **The same walls in both styles.**

## The five questions, as asked (answered above)

1. **The wall's shape.**
   - (a) **Keep whole-hex blocks**, but with the stone picture in Natural too and tidier joins. Least change; still
     reads as stacked blocks.
   - (b) **A wall along the line:** a thick wall runs from the centre of each Block hex to the centre of each
     neighbouring Block hex, with a squared post where lines meet. A lone Block hex is a short pillar. Reads as a
     real wall with clean bends; the wall is thinner than the hex, so a strip of ground shows beside it (still
     blocked by the rules).
   *Claude's suggestion: (b). It's what makes a wall look like a wall, and bends and corners come out right on their own.*
2. **How tall a wall stands.** Today about 1 unit (under two levels). A town or castle wall would be taller.
   *Claude's suggestion: 2 levels (1.2) for a plain wall, so tokens beside it are still visible from the usual angle.*
3. **Gates.** The "Done when" needs one.
   - (a) **A Gate object** the DM places in a gap in the wall: an archway joined to the wall on both sides. Tokens
     walk through it, and it doesn't block sight (an open gate). Opening and closing come later.
   - (b) **Automatic:** any single open hex between two wall hexes in a straight line gets an archway.
   *Claude's suggestion: (a). An automatic arch would appear in every one-hex gap, even where the DM didn't want one.*
4. **The top of the wall.** Plain flat top, or battlements (the square notches on castle walls)?
   *Claude's suggestion: battlements on walls; they make it read as a defended wall at a glance.*
5. **Tiles style.** Same new walls in Tiles, or keep Tiles' whole-hex blocks as the game-board look?
   *Claude's suggestion: the same new walls in both, so the DM sees one board in both styles (as with cliffs).*

## As built (2026-11-30)

- **T9.1 / T9.2** (`e37159c`): `buildWalls` in `ground/TableScenery.tsx`. A six-sided post on each Block hex, a wall to each
  Block neighbour, battlements on top; 1.2 tall, 0.5 thick; one shape with the stone picture laid across the world.
  Same walls in Tiles and Natural. A Block hex keeps its ground tile under the wall.
- **T9.3** (`7b49965`): `gate` object, rule `'none'` (walk through at plain cost, sight passes). Drawn by the wall
  builder: two gate posts and a lintel (opening 0.9 tall) with battlements, facing along the wall it joins, or its own
  turn when alone. Walls from neighbouring Block hexes run up to the gate posts. Tests: `packages/rules/test/gates.test.ts`.
- **T9.4** (`cd8caaf`): checked on scene 11 with the server's own rule calls: walking through the gate, the wall beside
  it and the bend blocking, sight through the gate but not the wall. The check found that **a Gate placed on a Block
  hex** left the wall's paint, so it still blocked. Gabriel chose: **a Gate replaces the wall** (the server takes the
  Block paint off; other paint stays). Removing the gate leaves a gap; repaint Block to close it.
- Not done: painting Block onto a gate hex keeps the gate (the hex is then blocked, with the gate drawn in the wall).

## Not in T9 (later)

- Picking the wall's look (stone, brick, palisade...), and different looks on one board.
- Gates that open and close, doors, and climbing walls.
- Towers as their own piece (a model from Eclipse could stand on a corner later).
- Walls standing on raised ground follow the hex's height (T9 does that), but walls that step down a slope are later.

## Steps (to be confirmed once the questions are answered)

- **T9.1 The wall shape:** the joined wall built from the Block hexes, in both styles, with the stone picture.
  No rule change.
- **T9.2 The top:** battlements (if chosen).
- **T9.3 The gate:** a Gate object in the rules (walkable, sight passes) and its archway joined to the wall.
- **T9.4 Check:** a wall line with a bend and a gate; movement and sight tested against it on the server.
