# Dwarf harbour INTERIOR kit (60 pieces)

Built with pip `bpy`: `python interior_kit.py <outdir> [samples] [--no-render]`; `SHOT=room|A|B` picks the preview (room, structure sheet, furniture sheet).
Same 2 m grid and look as the harbour house kit (`tools/kits/dwarf/harbour_kit/`). Metres; FBX imports at true size.

- Carving: curved swept braces on the pillar and tie beam, bead-and-reel mouldings, panelled wainscot, fieldstone hearth hood. Stone walls are hand-laid coursed rubble (`rubble_cells()` + `fieldstone()`: rounded, domed stones that touch, over a mortar core); arches and door/window frames are wedge-cut voussoirs and dressed jambs (`cut_stone()`); the flagstone floor is a tilted periodic Voronoi tile (seamless). Chair, stool and tables have lathe-turned legs.
- **Walls** (`HI_Partition_Timber_*`, `HI_Wall_Stone_*`): 2 m, run along +X, pivot at the left end, centre of the wall thickness, on the floor, 3.2 m high. A room lies toward +Y.
  Plain / window / door (timber and stone) and a stone arch. `HI_Door_Leaf` hangs in the 1.1 x 2.1 m door openings (pivot on the hinge edge). `HI_Wainscot_2m` lines an outer wall.
- **Floors and ceilings**: 2 x 2 m tiles, pivot at the -X -Y corner. Floors top at z = 0 (`HI_Floor_Plank_2m`, `HI_Floor_Flagstone_2m`). `HI_Ceiling_Beams_2m` has its walkable plank top at z = 0 and beams hanging below: place it at z = 320 (ceiling of ground storey = floor of upper storey) or 560. `HI_Ceiling_Stairwell_2m` has a 1 m opening (x 0.5 to 1.5) for `HI_Stairs_Straight_320` (place it at x = 0.5 of the tile, climbs toward +Y).
- `HI_Pillar_Post`, `HI_Beam_Carved_2m` (place at z = 320 so the beam hangs from the ceiling line), `HI_Ladder_Loft`.
- **Hearth and stove**: `HI_Hearth_Stone_2m` (set against a wall at y = 0, firebox with logs, embers, crane and pot), `HI_Stove_Iron`.
- **Furniture, nautical clutter**: tables, benches, stool, chair, sea chest, cupboard, wall shelf, box bed, hammock, rope coil, net, oar rack, ship wheel, anchor, buoys, fish rack, hanging lamp, candlestick, tableware, casks, crates. Pivot: middle of the base on the floor; wall pieces sit on the wall line (y = 0).
- **Soft things**: `HI_Rug_Fur_Bear` (pelt with ~2,000 modelled tufts, head, ears), `HI_Rug_Wool_Woven`, `HI_Bedroll_Straw` (folded blanket, sheepskin, bolster), `HI_Pelt_Throw`; the box bed also has a folded blanket, fur throw and bolster.
- **Material slots** (Unreal swaps by name): `M_DwarfInt_<Wall|Floor|Timber|Stone|Metal|Fabric|Fur|Pottery|Glow|Straw|Trim>`. The floor slot is used for plank AND flagstone floors (Megascans Flagstone_Floor_vhogcgc is the intended Floor material for `HI_Floor_Flagstone_2m`; if you want planks and flagstone different, split them).
- **Shading**: `Col` vertex colour has baked ambient occlusion, crevice grime and edge lightening in RGB (it multiplies the material), alpha = edge-wear mask. Materials in the FBX are procedural stand-ins; Megascans maps are on Gabe's PC only.
- Heavy: stone walls 7-17k tris, hearth 27k, fur rug 57k. Import with Nanite.

## Stairs and multi-level (added 2026-12-16)
- Stairs: `HI_Stairs_Spiral_Stone` (stone wedges round a turned newel, 16 steps), `HI_Stairs_Ship_Companionway` (steep, open risers, rope rails), `HI_Stairs_Switchback_Landing` (stone lower flight, landing, timber upper flight), `HI_Stairs_Cellar_Stone` (solid stone steps between a stone wall and a rail). Rise 3.2 m, so each reaches an upper floor made from `HI_Ceiling_Beams_2m` placed at z = 320.
- Upper storey: `HI_Partition_Timber_Upper_2m`, `HI_Partition_Timber_Window_Upper_2m`, `HI_Wall_Stone_Upper_2m`, `HI_Wall_Stone_Window_Upper_2m` are 2.4 m high; stand them on the upper floor at z = 320.
- `HI_Gallery_2m` (balcony with brackets and balusters, place at z = 320, wall at y = 0), `HI_Rail_Balustrade_2m`, `HI_Floor_Rim_2m` (edge trim for an open floor edge), `HI_Floor_Trapdoor_2m`.
- Sculpt pass: all stone and flagstone is subdivided to ~3 cm and displaced (chisel facets, pits, cracks, strata; edges stay crisp). Stone walls are 70-120k tris, cellar stair 300k, hearth 150k: import with Nanite. Timber is not yet relief-sculpted.
- Export: every shell has outward normals (recalculated) and a UV map (1 UV = 1 m box projection). Not yet tested in Unreal; the stair/landing joins are the thing to check first. Preview: `preview/interior_sheet_levels.png`.
