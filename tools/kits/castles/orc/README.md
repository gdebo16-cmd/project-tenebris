# Orc castle kit (TenebrisUE)

Modular orc castle, built with pip `bpy` in the cloud: **28 exterior pieces** and **27 multi-level interior pieces**, each its own mesh and FBX.
Style: cyclopean boulder masonry (rough, church-ruin-like stone), carved timber war-galleries, log ends through the stone, stakes under the
parapets, tusks, skulls and hide strips. Towers are SQUARE.

    pip install bpy
    python orc_castle.py <fbx dir> [only-substring]        # builds, welds, fixes normals, checks UVs, writes FBX + manifest.json
    python preview.py <fbx dir> <render dir> beauty|check  # beauty = textured previews, check = backface test (red = inside-out face)

FBX (139 MB, not in git): `/mnt/project-files/castles/orc/fbx/{exterior,interior}/<group>/`. `manifest.json` lists size, faces and slots per piece.

## Grid and orientation
1 BU = 1 m. Walls are 4 m bays, 1.6 m thick, deck at z = 6.0, merlons to about 7.15. Towers and keep storeys stack every 6 m.
Interior is a 4 m cell with a 3 m storey (the same grid as the orc interior kit); an upper floor's top is z = 0 in the piece (place at z = 3).
- **Exterior wall bays**: run along x, centred on the origin. The battlements (outer side) are on **-y**, i.e. on the RIGHT when you draw/walk in +x.
  `Wall_Corner_4x4`: arms run +x (battlement -y) and +y (battlement -x) to the cell edges.
- **Interior walls**: weather side -y, room side +y (rotate 180 for a far wall). Hall pieces that hang on a wall have their back at y = 0.
- Pivots: wall pieces the middle of the foot; towers, gatehouse, keep: centre of the footprint on the ground.

## Material slots (Unreal swaps by slot name)
Exterior: `MI_Orc_Stone, MI_Orc_Roof, MI_Orc_Timber, MI_Orc_Hide, MI_Orc_Iron, MI_Orc_Bone` (same as the orc kit).
Interior: `M_OrcCastleInt_{Stone, Timber, Wall, Floor, Metal, Fabric, Fur, Trim, Pottery, Glow, Foliage, Straw}`.
Vertex colour `Col`: R grime (exterior: mud splash from the ground, soot under overhangs; interior: soot rising to the ceiling), G worn edges,
B ambient occlusion + cavity, A random per part. UVs are world-aligned (1 UV unit = 1 m) for tiling materials. Preview shaders in the renders are
stand-ins; the Megascans church-ruin stone goes on `MI_Orc_Stone` / `M_OrcCastleInt_Stone` in Unreal.

## Exterior pieces
- walls: Straight, Hoarded (timber war-gallery with shingled roof), Arrowslit, Buttress, Skull, Postern (door through the wall), Corner 4x4, End cap
- towers (6 x 6): Base, Base_Door, Mid (walk doors on +-x at z 6..), Mid_Balcony, Top (corbels + timber hoarding ring), Roof_Hip, Floor_Hatch, Stair_Spiral_6m (square newel stair, fits the 3.2 m hollow)
- gatehouse (12 x 8, passage along y): Base (corbelled vault, beam ceiling, portcullis grooves), Upper (floor over the passage, crown), Portcullis, Gate_Door_Leaf, Drawbridge 4x6
- war keep (12 x 12 storeys): Base (3.2 m door), Mid, Top (hoarding), Roof_Hip 14x14, Corner_Turret_3m (square), Steps_6m
- stairs: Wall stair 12 m (rise 6 m, inside the wall)

Stack: tower Base z 0, Mid z 6, Top z 12, Roof z 17.9. Keep: Base 0, Mid 6, Top 12, Roof 17.85. Gatehouse: Base 0, Upper 6. Wall deck meets the tower Mid's walk doors at z 6.

## Interior pieces (SM_OrcCI_*)
- walls: Stone Plain, Door, Arch_3m (corbel vault), Arrowslit, Window_Barred
- war hall (6 m, two storeys): Hall_Wall_6m Plain / Window / Gallery (door out to the gallery), Hall_Pillar_Carved_6m (plait and scroll relief), Gallery_4m (deck at z 3), Truss_Open 8 m and 12 m, Dais_Throne_4x4, Table_War_Map_3m, Armory_Rack_Wall_3m, Banner_Hall_Long
- floors: Flagstone_4x4 (sculpted seamless, butt-flush), Plank_4x4, Stairwell_4x4 (hole for a stair), Ceiling_Beamed_4x4
- **five different staircases**: Switchback 4x4 (stone dog-leg), Spiral_Newel 4x4 (carved newel), Stone_Wide (broad stone flight), Grand_Y 8x6 (central flight splitting to the gallery), Ladder_Hatch; plus the tower's own square spiral in the exterior set
- doors: Door_Iron_Leaf, Cell_Bars_4m
The orc interior kit (PR 25) props (fire pit, braziers, furniture, trophies) share the interior look and drop straight into these rooms.

## Export checks (found on import of the interior kit)
Pieces are built from loose quads, so Blender had nothing to orient normals against and some solids came out inside-out (holes in Unreal).
Now: each solid is welded on its exact corners, normals are recalculated outward, open sheets (carved relief, flagstone tops) keep the
winding they were built with, and the flagstone floor has a skirt and an up-facing top. Every mesh has UVs and a `Col` layer; `orc_castle.py`
fails loudly otherwise. `preview.py ... check` renders everything with back faces in red: the only red left is the inside of hoarding boards (relief edges are closed now; see below), and
one-sided boards seen through firing slits (correct: that is the back of a one-sided board).

## Known weak spots
Heavy meshes (gatehouse base 170k, keep shells about 130k faces, 2.2 M faces for the whole set): import with Nanite. Stairs are solid stone with
timber caps; the tower and newel stairs are cantilevered treads on a newel, as real newel stairs are. Preview shaders are stand-ins.


## Collision (added 2026-12-16)
Every FBX carries `UCX_<piece>_NN` boxes (Unreal picks them up on import as the piece's custom collision). They are
made by `collision.py`: the baked mesh is voxelised at 0.5 m (surface voxels) and merged greedily into boxes, so doorways,
passages and stair openings stay open. 3,570 boxes over 55 pieces (largest piece 386). Hollow shells collide on their
walls only; stairs collide on their treads. The count is in `manifest.json` (`ucx_boxes`).

## Relief edges
Carved panels fade to the surface over their last 3 cm and the border sinks 2 cm into the body, so no lip or back face
shows at a panel edge. The flagstone skirt reaches down inside the slab. `check_*.jpg` are rendered without a denoiser
(it smears thin red lines): the only red left is the inside of one-sided hoarding boards and a few specks.

## Perimeter pass (2026-12-16)
`python perimeter.py <fbx dir> [render.png]` replaces `SM_OrcC_Stair_Wall_12m` (same pivot and size): boulder mass with rough treads, a carved plait-relief cheek wall (hmap.py) topped with tusks and a skull, no timber rail, so it no longer matches the human/dwarf block stair. FBX: `/mnt/project-files/style-perimeter/fbx/orc/`. The orc walls themselves already differ (log ends, stakes, trophies, hoardings) and are unchanged.
Second round: `perimeter.py` also rebuilds every `SM_OrcC_Wall_*` with a fang skyline (three stepped boulders ending in a bone point instead of square merlons) and `SM_OrcC_Gatehouse_Base_12x8` with giant tusks framing the passage mouth (openings stay clear).
