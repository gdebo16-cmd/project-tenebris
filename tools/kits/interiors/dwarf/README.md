# Dwarf harbour INTERIOR kit (48 pieces)

Built with pip `bpy`: `python interior_kit.py <outdir> [samples] [--no-render]`; `SHOT=room|A|B` picks the preview (room, structure sheet, furniture sheet).
Same 2 m grid and look as the harbour house kit (`tools/kits/dwarf/harbour_kit/`). Metres; FBX imports at true size.

- Carving: curved swept braces on the pillar and tie beam, bead-and-reel mouldings, panelled wainscot, fieldstone hearth hood. Stone walls and flagstone floors are fitted fieldstone (`fieldstone()`: irregular polygon stones with domed faces and narrow joints over a dark mortar core), not coursed boxes. Chair, stool and tables have lathe-turned legs.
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
