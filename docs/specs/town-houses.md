# Spec — Town houses and token scale (side track)

Gabriel wants houses and buildings like his medieval-town references (2026-11-30: a Photobash medieval town, a Skymods
street, his Prism diorama): two storeys, a stone ground floor, a half-timbered upper floor jutting over the street,
steep dark slate roofs with gable ends, chimneys, lit windows. And everything **tall enough for a token to pass**.

**Status: decisions made, nothing built.**

## Scale today

- A token is a standee about **1.6** tall (0.12 base + a 1.3 card) and about **1** wide.
- Walls are **1.2** tall (all types), houses 1.2, the house doorway 0.85 high and 0.7 wide, the gatehouse arch about
  0.9 wide, towers 2.4. A token would stick out of a house and not fit its door.

## Decided by Gabriel (2026-11-30)

1. **Two storeys:** a stone ground floor tall enough to walk in, a half-timbered upper floor that juts out, a steep
   roof (about 6 to the ridge).
2. **Steep gabled roofs in dark slate**, with gable ends, chimneys and a dormer or two (the Photobash town, and the
   diorama's cool palette).
3. **Scale it all:** castle walls, towers, the gatehouse, gates and doors grow to token scale too, one scale for the
   whole board.
- Art style stays the Prism diorama (docs/specs/wall-types-castle.md, "Art style").

## Plan

- The rules don't change: a building is still one object whose hexes are wall, door or floor (buildings.ts).
- **The look becomes a rectangular house standing on those hexes** (a gable roof needs a rectangle: two flat slopes
  and two straight triangular ends). Each shape gets its body: its length and width, set so the walls run through its
  ring of wall hexes, the door on the door hex.
- **Cutaway:** a two-storey house would hide a token inside, so while a token is inside, the upper floor and the roof
  fade (the ground floor walls stay), as the roof fades today.

## Steps

- **H1 Token scale:** walls about 2.6 tall (every type; posts, merlons), towers about 4.6, the gatehouse arch wide and
  tall enough for a token, Gates and Doors wider and taller, painted roofs on the new wall height, wall torches
  higher. Sizes in Tune.
- **H2 The town house body:** a rectangle per shape; a stone ground floor (the castle's ashlar blocks) with the door
  and small windows; an upper floor jutting out, plaster with dark timber framing (posts, rails, diagonal braces),
  lit windows.
- **H3 The roof:** steep slate gables (two slopes, a ridge, timber-framed gable ends), a chimney, a dormer; a Poly
  Haven slate picture (asked for before downloading).
- **H4 Cutaway:** upper floor and roof fade while a token is inside; faint in the Map Editor.
- **H5 Check:** a token walks in through a house door and a gatehouse without sticking out; roofs and upper floors fade.

## Not in this track

- Several houses joined into a terrace, balconies, signs, market stalls (later, as objects).
