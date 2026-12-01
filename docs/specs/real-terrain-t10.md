# Spec — T10 Buildings (Real terrain side track)

A building the DM makes on the board: walls, a door a token walks through, and a roof that fades while a token is
inside. Built in code, like the T8 cliffs and the T9 walls.

**Status: done, T10 ticked 2026-11-30.**

## Decided by Gabriel (2026-11-30)

- **Question 1: "a combination of the first two"** (paint it + a Building object). As Claude reads it: the DM can
  **paint** a building of any shape (Block walls, Door, Roof brush), **or place a ready-made building** (a few set
  shapes, turnable) that lays down those same walls, door and roof in one click. After that it is ordinary paint
  and objects, so the DM can widen a room or move the door with the usual brushes. One set of rules and one way of
  drawing for both.
- **Questions 2–5: "Yes, use them"** (Claude's suggestions): a **Door** object like the Gate, house-sized, standing
  open, opening the wall where it's placed; a roof **sloped on every side**; the roof fades for **everyone** while any
  token is inside (always faint in the Map Editor); walls next to a roof have a **plain top**.

Done when (CHECKLIST.md): a multi-hex building stands on the board, a token walks in through its door, and its roof
fades while it's inside.

## What there is already

- **T9 walls:** a line of Block hexes is drawn as one joined stone wall with posts and battlements, 1.2 tall.
- **T9 gate:** an object that opens a wall: walkable, sight passes, drawn as an arch joined to the wall.
- **Objects with a footprint (T7):** a model can cover several hexes and turn. Only one-hex models exist today.
- **Fog (step 18):** players only see hexes their tokens can see. Walls block sight, so the inside of a closed building
  is already hidden from a player whose token is outside.

## Questions (Claude's suggestion after each)

1. **How the DM makes a building.**
   - (a) **Paint it:** walls with the Block brush (as today), a **Door** object in the wall, and a new **Roof** brush
     (Paint → Effects, like Cliff) over the inside hexes. Any shape and size; uses what T9 built.
   - (b) **A Building object** with a few set shapes (2-hex hut, 7-hex house…) placed and turned like other objects.
   - (c) **Eclipse models** with a footprint, roof as a separate piece.
   *Claude: (a). Any shape, the DM already knows the brushes, and the walls and their rules are done.*
2. **The door.** A **Door** object: like the Gate (walkable, sight passes) but house-sized: a doorway with a wooden
   door standing open. Open and closed come later, as for gates. Placing it on a wall opens the wall there, like the
   Gate. *Claude: yes, a Door object.*
3. **The roof's shape.**
   - (a) **Flat** with a low edge, slate on top. Works for any shape.
   - (b) **Sloped on every side** (a hip roof): each hex's roof is higher the further it is from the outside, so the
     roof rises to a ridge in the middle. Works for any shape, and a long house gets a long ridge by itself.
   *Claude: (b). It reads as a house from above, and needs no rule for which way the ridge runs.*
4. **Who sees the roof fade.** The roof turns see-through while a token stands inside under it.
   - (a) **Everyone** sees it fade while any token is inside. Fog still hides what a player's token can't see.
   - (b) Only the players with a token inside (and the DM).
   *Claude: (a). Simpler, and fog already keeps the inside secret. The DM's Map Editor always shows roofs faint, so
   the inside can be painted.*
5. **The walls of a house.** Battlements look wrong on a house. *Claude: a wall next to a Roof hex has a plain top
   (no battlements) and the roof sits on it.*

## Steps

- **T10.1 Roof brush:** `look.roofs` (look only, like cliffs), paint and erase, Clear Map and a smaller board remove it.
- **T10.2 Door object:** rules (walkable, sight passes, opens a wall when placed) and its doorway drawn in the wall.
- **T10.3 The roof drawn:** the roof shape over each joined patch of Roof hexes; walls under a roof lose battlements.
- **T10.4 The fade:** a roof turns see-through while a token is inside it; faint in the Map Editor.
- **T10.5 Ready-made buildings:** a few set shapes in the Object tab (hut, house, long hall), turnable; placing one
  paints its walls, door and roof in one go (one server call, checked on the board and against tokens first).
- **T10.6 Check:** a building with a door on scene 11; a token walks in through the door and the roof fades.

## As built (2026-11-30)

- **T10.1 Roof brush** (`4790894`): `look.roofs` (`paintRoofs`), Paint → Effects → Roof (Add roof / Remove); the eraser,
  Clear Map and a smaller board remove roofs too.
- **T10.2 Door** (`75089b0`): `door` object, rule `'none'`; `WALL_OPENINGS = ['gate', 'door']` open a wall when placed.
  The gate code became "openings" with a size table; a door has a wooden door hinged on one post. Tune → Doors.
- **T10.3 Roof** (`19b66e9`): `ground/Roofs.tsx`, one hip roof per joined patch: height = distance to the patch's
  edge × slope (capped), eaves pushed out over the walls. Walls next to a roof hex have a plain top. Tune → Roofs.
- **T10.4 Fade** (`6265bce`): one shape per patch, drawn from `BoardCanvas`; see-through while any token stands on it
  (for everyone), faint in the Map Editor. Tune → Roofs (`insideOpacity`, `editorOpacity`, `fadeSpeed`).
- **T10.5 Ready-made buildings** (`0773ef0`): `packages/rules/src/board/buildings.ts` (Hut, House, Long hall: roof
  hexes + a door; walls = every neighbour of the roof that isn't roof). Paint brush `{ building: { id, turn } }` lays
  down Block walls, a Door and Roof marks. Object tab → Buildings, Turn left / right. Tests in `buildings.test.ts`.
- **T10.6 Check:** scene 11 put live: a token onto a wall was refused; a token walked into the house through its door
  (path 1,0 → 0,0 → -1,0 door → -2,0, from the server's own path-finding on the saved board); its roof was open in
  the Play Session while it was inside and solid again after it left. "Test" put back as the live board.
- Not done: no outline of a building under the mouse before it's placed.

## Rework: buildings as objects (Gabriel, 2026-11-30)

After trying T10.5: placed buildings were **very hard to delete** (loose wall paint, a door and roof marks, each erased
on its own) and **looked like walls with doors** (the castle walls with their posts, no house look). His answers:

- **A building is one object.** One click selects it; Delete removes all of it; Select moves, turns and copies it
  (the object editor already does this for objects that cover several hexes). Its walls block movement and sight;
  its inside and its door are walkable. Painted Block walls stay walls; buildings are their own thing.
- **Built in code now, his Eclipse models later:** a proper house: thin plaster walls with dark timber beams,
  windows, a wooden door, a tiled roof with a ridge and eaves, a chimney; colours and sizes in Tune. Later some
  buildings can use an Eclipse model instead.

### Steps

- **R1 Rules:** a `building` object (`{ kind: 'building', building: 'house', turn }`) whose footprint is the
  shape's hexes; each hex has its own rule: wall hexes block movement and sight, the inside and the door don't.
  Placing checks the board edge and tokens (only under walls); select / move / turn / copy / delete use the object
  editor. Tests.
- **R2 The look:** the house built in code over its footprint (walls along the outline, timber, windows, door, tiled
  roof that fades while a token is inside, chimney); a 'Houses' group in Tune.
- **R3 Swap the buttons:** Object → Buildings places the object; the old "lay down paint" building brush goes.
  Buildings already stamped as paint on scene 11 stay as paint (erase them by hand once).
- **R4 Check:** place, walk in through the door, roof fades, then move, turn and delete a building in one go each.

## Not in T10 (later)

- Doors that open and close or lock; windows; floors inside; several storeys; buildings as models from Eclipse.
- Picking roof and wall looks (thatch, wood…).
