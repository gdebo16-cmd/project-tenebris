# Spec — T8 Slopes and cliffs (Real terrain side track)

Raised ground that looks like land: smooth hills where the ground rises gently, and sheer rock faces where the DM
marks a cliff. **Looks only**: movement and sight work exactly as they do today.

**Status: decisions made, T8.1 in progress.**

Done when (CHECKLIST.md): heights rise as smooth hills, cliffs appear only where marked, and movement and sight give
the same results as before.

## How it works today

- **Heights** are painted per hex, 0 to 5 (`look.heights`, `MAX_HEIGHT`). One level is 5 ft in the rules.
- **Rules:** stepping up 2 or more levels (`STEEP_RISE`) counts as steep ground and costs extra movement. Sight
  ignores heights.
- **On screen, a level is drawn 0.35 units tall.** A hex is 2 units across and 5 ft wide, so a 5 ft level is drawn
  about 1 ft high: hills are squashed flat on purpose, so tokens and the grid stay readable.
- **Natural style:** the ground is one sheet that blends each spot's height from the hexes around it, so every rise
  is already a smooth slope. There is no way to get a sheer drop.
- **Tiles style:** each raised hex is a taller hex column, so every rise is a step.

## Decided by Gabriel (2026-11-30)

- T8 is built **in code** (no models): the cliffs and slopes are made from the painted heights.
- Work in small steps he looks at in the browser, as with board shapes and the toolbar.
- He took Claude's four suggestions below ("Yes, use them"): **a Cliff brush; a level drawn about 0.6 tall, tried by
  eye first; rock sides on cliff hexes in Tiles too; plain vertical rock faces first.**

## The four questions, as asked (answered above)

1. **How a cliff is marked.**
   - (a) **A Cliff brush** in Paint → Effects. A hex painted Cliff drops sheer to every lower neighbour; every other
     rise stays a smooth hill. One click per hex, like the other brushes.
   - (b) **Automatic:** any rise of 2 levels or more (the same as "steep") becomes a cliff. Nothing to paint, but
     every steep rise is a cliff, so a tall smooth hill isn't possible.
   - (c) **Cliff edges:** the DM marks the edge between two hexes. The most control, but needs a new way to click
     on an edge instead of a hex.
   *Claude's suggestion: (a). It matches "cliffs appear only where marked" and works like every other brush.*
2. **How tall a level looks.** Keep today's squashed 0.35 (about 1 ft per 5 ft level), or make it taller so hills
   and cliffs read as real terrain?
   *Claude's suggestion: a little taller, about 0.6, so a 2-level cliff is clearly a cliff, but tried by eye first.*
3. **Tiles style.** Tiles is the game-board look. Leave it as stepped hex columns (cliffs show only in Natural), or
   give marked cliffs rock sides in Tiles too?
   *Claude's suggestion: rock sides on cliff hexes in Tiles too, so the DM sees the same cliffs in both styles.*
4. **What a cliff face looks like.** Plain vertical rock, using the rock texture the board already has; or rock with
   a rough, uneven top edge and some fallen stones at the foot?
   *Claude's suggestion: plain vertical rock first (T8), the rough edge and stones as polish later.*

## As built (2026-11-30, Claude, branch `feat/t8-slopes-cliffs`, uncommitted)

- **T8.1:** `look.cliffs` ({ "q,r": 1 }); `paintCliffs` in `scene.ts`; `paint` takes `{ cliff: true | false }`; the
  eraser, Clear Map and a smaller board or new shape remove cliffs too. `cliffs.test.ts`: 3 tests, including that a
  walk and step costs are the same with or without cliffs.
- **Brush:** Paint → Effects → Cliff, with Mark cliff / Unmark.
- **T8.2:** `ground/CliffFaces.tsx` builds one upright rock wall per edge where a cliff hex is higher than its
  neighbour, from the `terrain/steep` pictures. In the ground and grid shaders, `cliffEdge` stops the blending across
  such an edge, and `cliffSnap` pulls each sheet point within 0.5 of it onto the edge (the nearest edge only, between
  its ends), keeping the height of the hex it started in, so the ground steps straight up behind the rock instead of
  ramping. Hex data B channel: 128 = ice (was 255), 64 = cliff.
- **T8.3:** Tiles draws the same rock walls on its raised columns' sides.
- **Not done:** the taller height scale (question 2) is still 0.35; the rough top edge (question 4) is later.
- **Seen:** a 7-hex plateau marked Cliff and a smooth unmarked hill, in Natural and Tiles. Small left-overs: a thin
  brownish sliver in some inward corners, and a slightly smeared band along the plateau's top edge in Natural.

## Not in T8 (later, each needs its own decision)

- Cliffs blocking movement (climbing), or heights blocking sight (seeing over a wall from a hill). The "Done when"
  keeps the rules as they are.
- Slopes that change movement cost by angle.
- Water running downhill, caves, overhangs.

## Steps (to be confirmed once the questions are answered)

- **T8.1 Data:** cliffs saved on the board (`look.cliffs`, like `look.heights`); the paint route accepts a cliff
  brush; a smaller board or a new shape trims cliffs too. Tests. No rule changes.
- **T8.2 Natural ground:** the ground sheet stops blending across a cliff edge, and a rock face is built in code
  along it.
- **T8.3 Tiles:** cliff hexes get rock sides (if Gabriel picks that in question 3).
- **T8.4 The brush and the look:** a Cliff brush in Paint → Effects; the height scale from question 2.

Done when T8.1–T8.4 are in and the CHECKLIST line holds: smooth hills, cliffs only where marked, and the same
movement and sight as before (the existing rules tests still pass, plus new ones showing cliffs change no rule).
