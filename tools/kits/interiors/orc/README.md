# Orc interior kit (TenebrisUE)

60 modular interior pieces (51 approved + 9 multi-level pieces) in the tribal-timber and rough-stone orc style, built with pip `bpy` in the cloud.
Needs the orc kit (draft PR 19, `tools/kits/orc/`) next to it for the shared Piece/carving helpers.
Rebuild: `python orc_interior.py <fbx dir> <render dir>`; previews: `python preview.py <render dir>`.
FBX (61 MB, not in git): `/mnt/project-files/interiors/orc/fbx/<group>/`.

## Grid and orientation
1 BU = 1 m. 4 m cell, 3 m storey (same bays as `SM_OrcT_Wall_Lap_*`). Walls run along X, pivot at the middle of the foot.
The weather side (lap siding) is -y and the room side is +y. Floor tops are at z = 0 (an upper floor goes at z = 3); ceilings,
beams and trusses are already at their z. Wall-hung pieces have their back at y = 0 and face +y. Rotate 180 for a far wall.

## Material slots (Unreal swaps by slot name)
`M_OrcInt_Wall, Floor, Timber, Stone, Metal, Fabric, Fur, Pottery, Glow, Foliage, Straw, Trim` (Trim = bone, tusks, skulls).
Vertex colour `Col`: R soot, G worn edges, B occlusion + cavity, A part random. The preview materials read these; use them for
soot/wear/AO in the Unreal material.

## Pieces
- walls: Plank Plain/Door/Window/Arch, Stone (rubble) Plain/Door/Window, Half wall, Lattice partition, Corner post, Carved pillar, Heavy braced post
- floors: Plank, Stone, Stair cutout, Loft rail
- ceilings: Beamed ceiling, Carved beam, Open truss 8 m and 6 m
- stairs: Straight 3 m rise, Ladder
- hearth: War hearth, Hall fire pit, Brazier, Torch sconce, Bone chandelier
- furniture: Long table and bench, Stool, Chieftain chair, Fur bed, Fur bunk, Chest, Shelf, Water barrel, Barrel table, High stool, Table clutter, Bear-fur rug (sculpted combed pelt), Sacks, Crates
- trophies: Boar skull, Horns rack, Shield, Crossed axes, Banner, Stretched hide, Skull pile, Tusk pair, Herbs

## Sculpt detail
Carved relief (knotwork plait and scrollwork height maps from the Uron kit method, `hmap.py`, `carving.py`) on the heavy post, pillar, corner post, carved beams, ceiling beams, truss tie beams and the hearth mantel. The stone floor is a seamless sculpted flagstone tile (periodic Voronoi: every stone tilted, rounded, deep joints; tiles butt flush). Walls in stone use hand-laid rubble. Rugs and bedding are combed fur surfaces.

## Known weak spots
Preview shaders are stand-ins (the blocky colour patches on big flat faces are the stand-in noise, not geometry). Fur is real tufts
(about 4,000 on the bear rug) but reads best with a fur material in Unreal. Trusses are plain. No interior reference picture exists,
so the preview is set beside the cliff-village exterior reference for material and carving language.


## Multi-level pieces (added 2026-12-16, `pieces_levels.py`)
Build only these: `python orc_interior.py <fbx dir> <render dir> levels`. Preview: `preview/orc_levels_a.jpg`, `orc_levels_b.jpg`. Upper floors sit at z = 3.
- `SM_OrcI_Stair_Spiral_Totem_3m`: skull-banded totem post, 15 wedge treads. Pair with `Floor_Spiral_Cutout_4x4`.
- `SM_OrcI_Stair_Switchback_3m`: U-shaped with landing. Pair with `Floor_Stairwell_Open_4x4`.
- `SM_OrcI_Stair_Log_Steep_3m`: half-log treads, rope-lashed rails. Pair with `Floor_Hatch_4x4`.
- `SM_OrcI_Stair_Dais_Hall_1m2`: stone steps to a dais.
- `SM_OrcI_Floor_Stairwell_Open_4x4`, `Floor_Spiral_Cutout_4x4`, `Floor_Mezzanine_Half_4x4`, `Floor_Hatch_4x4`, `SM_OrcI_Gallery_Bracket_4m`.

## Normals
The exporter now recalculates normals outward on every mesh and asserts UVs exist. `fbx_fixed/` holds all 60 pieces built this way; `fbx/` keeps the original 51 untouched.
