# Human interior kit (v1)

Built in the cloud with pip `bpy`: `python build_kit.py fbx` (export), `python preview.py <dir>` (preview renders).
Files: `interior_lib.py` (bevelled, lumpy solids, cloth, fur), `interior_pieces.py` (every piece), `interior_shade.py`
(vertex-colour bake, same as the Uron kit), `build_kit.py`, `preview.py`. 121 pieces in `fbx/`, each `SM_HI_<Name>.fbx` with `UCX_` collision.

## Grid (matches the exterior human kit, 3 m, units exported so 1 m = 100 uu)
- **Walls**: pivot on the grid corner, run along +X, 3 m long x 3 m tall, centred on the grid line (y = 0). Both faces are finished, so
  one wall serves two rooms. At a corner use `Post_Corner`. Rotate 90 degrees to run along Y.
- **Floors**: cover x 0..3, y 0..3, top at z = 0, joists hang 0.3 m below (they are the ceiling of the room under).
- **Ceilings**: `Ceiling_Beams` underside at z = 0, place at z = 3 (or 6). `Truss_Open` and `Beam_Tie` for open halls.
- **Stairs** `Stair_Straight`: 1.2 m wide, climbs 3 m over 3 m of +Y. `Floor_Stairwell` has the matching hole (x 0..1.3, y 0.45..3).
- **Hearths** project +Y from the wall line; rotate 180 to push them into a room against a wall at y = 6.
- Furniture: pivot at the floor, front faces +Y. `Chandelier_Wheel`, `Lantern_Hanging`, `Herb_Bundle` hang from their pivot.
  `Sconce_Wall`, `Tapestry_Wall`, `Shelf_Wall` have their pivot on the wall face. `Door_Leaf` pivots on its hinge edge; place at x = 0.95 of `Wall_Door`.
- Snap check (done 2026-12-16): all wall, floor and ceiling pieces stay within 0..3 m (+-5 mm of bevel).

## Material slots (the names the PC import uses, `M_HumanInt_*`)
| Slot | Used for | Suggested Unreal instance |
|---|---|---|
| Wall | plaster between timbers | MI_Building_Ms_plaster_old |
| Timber | oak frames, floors, furniture | MI_Building_Timber |
| Stone | ashlar walls, hearths, thresholds | MI_Building_Ms_stonewall |
| Floor | flagstones, hearth apron | Megascans Flagstone_Floor_vhogcgc |
| Metal | straps, hinges, cauldron, candlesticks | Gear metal |
| Fabric | linen, wool blankets, rugs, tapestry | cloth |
| Fur | bearskin, bed throw, chair pelt | fur (hair clumps are real geometry) |
| Pottery | jugs, plates, candles | ceramic |
| Glow | flames, embers | emissive |
| Foliage | dried herbs, potted plant | leaf |
| Straw | mattress tick, bale, broom | straw |
| Trim | window glass (translucent) | glass |

## Vertex colour `Col` (every piece; the master material reads it)
R grime, G worn edges, B AO + cavity, A one random value per board / stone / hair clump.

## Weights
Pieces are 1k to 66k triangles (fieldstone walls and worn floor ~60k, walls ~45k, props 1-20k). Import with Nanite on; none of this is skinned.

## v2 (2026-12-16, after feedback)
Fine sculpt pass on timber (grain, splits), stone (chiselled faces, pits) and plaster (trowel waves, hairline cracks), done as
real geometry. New: `Wall_Rubble`, `Wall_Rubble_Window`, `Wall_Rubble_Arch` (irregular fieldstone, dressed arch stones),
`Floor_Plank_Worn` (warped planks, nails, grass in gaps), `Shield_Wall`, `Banner_Hanging`, `Onion_String`, `Fruit_Bowl`, `Candle_Cluster`.

## v3 (2026-12-16): great-hall pieces
`Vault_Bay_3m` / `Vault_Bay_6m` (pointed timber vault, 3 m bay along Y, plates at z = 0 so place on walls at z = 3 or 6; ribs on the bay lines,
intermediate rafters, collar beams, carved corbels; the 6 m one spans x 0..6), `Balcony_3m` (gallery deck, arcaded balustrade, brackets;
pivot on the wall face, projects +Y, deck top at z = 0), `Balcony_Corner`, `Chandelier_Grand` (24 candles, pivot at the hanging point).

## v4 (2026-12-16): carving pass
`interior_carve.py` (height-map relief, adapted from the Uron kit): plait and scroll carving as real geometry on vault ribs, rib corbels,
balcony fascia and balustrade infill panels, and the hearth mantel. New `Wall_Rubble_Plastered` (scalloped lime plaster over fieldstone) and
`Wall_Rubble_Patched` (flaking plaster patches). Vault bay is ~200k triangles: Nanite only.

## v5/v6 (2026-12-16): stone variety, open roof, stairs, levels, castle
- `rubble()` rewritten: running courses of very different heights and lengths, jittered/cut corners, proud stones, ~1 in 5 stones in the
  second rock slot (`M_HumanInt_Floor`) for colour variety. New `Truss_Bay_6m` / `Truss_Bay_3m` (steep open timber roof with carved principal
  rafters, arched braces, collar, king strut, pendants, boarding) replace the round barrel vault for halls; `String_Course_3m`, `Pier_Stone`,
  `Wall_Rubble_Window_Tall` (two-light tracery with oculus).
- Stairs, one per character: `Stair_L_Turn` (timber, quarter landing, up +Y then +X), `Stair_Spiral_Stone` (castle newel, pivot at the newel),
  `Stair_Grand` (2.4 m, carved strings, arcaded balustrades, finials), `Stair_Castle` (solid stone with parapet), plus the earlier `Stair_Straight`.
- Multi-level: `Floor_Opening_Grand`, `Floor_Opening_L` (over the second flight of the L stair), `Floor_Spiral_Opening` (round hole with iron rail),
  `Loft_Half_Floor` (half-depth loft with carved front beam and railing), `Balcony_*`, `Stair_Landing`.
- Castle: `Wall_Castle_Thick` (0.7 m ashlar), `Wall_Castle_Arrow_Slit` (splayed), `Wall_Castle_Portcullis`, `Throne_Dais`, `Torch_Sconce`, `Floor_Castle_Slab`.
- Export safety (coordinator note): `fix_normals()` flips every closed part whose signed volume is negative, so no faces are inside out; every piece
  gets a UV map (1 UV = 1 m box projection), asserted in `build_kit.py`.

## v7
Added Wall_Rubble_Door, Weapon_Rack, Armour_Stand, Lectern, Wine_Rack (121 pieces). Not yet render-checked beside a reference.

## v8
Added carved Wardrobe/Chest/Dresser, bedroom (Bed_Four_Poster, Nightstand, Washstand, Mirror_Standing, Cradle), library (Bookcase_Ladder, Reading_Table, Globe, Scroll_Rack), kitchen (Kitchen_Table, Pot_Rack, Cupboard_Dish, Butter_Churn, Spit_Roast), tavern (Bar_Counter, Barstool, Keg_Rack, Tavern_Sign), shop (Shop_Counter, Scales_Balance, Cloth_Bolts, Display_Table). `python preview.py <dir> --v8-only` renders sheet_sets.png. Known: sheet views the back of pieces (fronts face +Y), so carving is not visible there.
