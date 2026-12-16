# Dwarf castle kit (exterior + multi-level interior)

Nordic-harbour fortress in the dwarf style: dark dressed stone, steep slate, crow-stepped parapets, rune bands carved by the Uron height-map method (`hmap.py`).
Built in the cloud with pip `bpy`: `python exterior.py <out> [filters]`, `python interior.py <out> [filters]`, previews with `python preview.py <blend> <png> <spec.json>`.
FBX (about 140 MB, not in git): `/mnt/project-files/castles/dwarf/fbx/{exterior,interior}/`. Metres, FBX imports at true size. Every mesh has outward normals and box-projected UVs.

## Exterior (`DC_*`, slots: M_Stone_Megascans, M_Wood_Dark, M_Wood_Door, M_Shingle, M_Iron, M_Glow)
- Curtain wall 4 m long, 1.6 m thick, 6 m to the walk: `DC_Wall_4m`, `_Slit_4m`, `_Postern_4m`. Pivot: left end, centre of thickness, outside -y. `DC_Wallwalk_4m` sits on top (pivot at wall top).
- Towers, square 6 m, pivot at footprint centre on the floor: `DC_Tower_Base_6m` (4 m, slits), `_Door_6m` (4 m, arched door with rune lintel), `_Mid_6m`, `_Window_6m`, `_Plain_6m` (3 m storeys, stack every 3 m after the 4 m base), `DC_Tower_Top_6m` (corbelled crow-step parapet and flag roof with stair hatch), `DC_Tower_Roof_6m` (steep slate roof; use on a Plain storey instead of the Top).
- Gatehouse, pivot at the middle of the passage floor, outside -y, 10 x 6 m: `DC_Gate_Lower` (6 m, vaulted passage 3.8 m wide), `DC_Gate_Upper` (stacks at z = 6), `DC_Portcullis`, `DC_Door_Leaf_Gate`, `DC_Door_Leaf_Postern` (pivot on hinge edge).
- Keep, 2 m thick, 3 m storeys: `DC_Keep_Wall_4m/_Slit/_Window/_Door`, pivot left end ON the outer face line, body +y. `DC_Keep_Corner` is 2 x 2 at the outer corner point (walls start 2 m along each side; rotate 90 steps for the other corners). `DC_Keep_Parapet_4m`, `DC_Keep_Roof_4m` (12 m span, pivot on the ridge at eave height), `DC_Keep_Gable_Crowstep`.
- Stairs: `DC_Forestair_3m` (1.5 m wide, 3 m rise, rises +x), `DC_Stair_Landing` (2 x 2 at z = 3), `DC_Stair_Rampart_3m`. Also `DC_Rune_Plaque_2m`.

## Interior (`DCI_*`, slots: M_DwarfCastleInt_Stone/Floor/Timber/Metal/Fabric/Fur/Glow/Trim/Pottery)
Grid as the orc interior kit: 4 m cell, 3 m storey, walls pivot at the middle of the foot, room side +y, floor tops z = 0 (upper floor at z = 3).
- Walls: Stone, Door, Window, Arch_Wide, Half. Pillar_Stout (3 m), Hall_Pillar_6m (double-height, carved).
- Floors: sculpted Flagstone 4x4 (seamless), Plank 4x4, Plank_Stair 4x4 (stair opening). Gallery_4m (mezzanine strip with corbels and balustrade) and Rail_4m. Ceilings: Beams 4x4, Vault 4x4 (laid stone segmental barrel), Truss_Hammerbeam_8m (great-hall roof, pivot on the truss line, at z = 6).
- Stairs, each with a different character: Straight_3m, Switchback_3m (U-turn in a 4 x 4 well), Spiral_3m (turnpike, carved newel), Grand_3m (3 m wide, for the hall), Loft_Timber.
- Hearth_Great (carved rune frieze), Forge, Brazier, Sconce, Chandelier (hangs from its pivot). Furniture: Table_Long, Bench, Stool, Chair, Throne (carved), Bed_Box, Chest, Shelf_Wall, Weapon_Rack, Armor_Stand, Barrel, Crates, Banner, Rug, Tableware.

## Honest notes
- Preview materials are procedural stand-ins (Megascans are only on the PC); Unreal swaps by slot name. Vertex colour `Col` carries baked occlusion (B), wear (G) and soot (R).
- Collision: every FBX carries UCX_ convex hulls (`collision.py`, at most 80 per piece, openings stay open). Pieces are Nanite-heavy on purpose (walls 40-60k tris, gate 480k).
- Known weak spots: truss timbers are chunky, the spiral stair is plain, interiors have no lighting set-up, wall pieces were not butt-tested in engine.

## Update: sculpt pass
Interior stone has real chisel facets (terraced noise, `lib.FACET`), the great-hall truss carries plait and scroll relief on rafters, braces and posts, and the spiral stair newel is wrapped with carved plait and rune bands (Uron height-map relief).

## Perimeter pass (2026-12-16)
`python perimeter.py <out> [filters]` rebuilds `DC_Wall_4m`, `_Slit_4m`, `_Postern_4m`, `DC_Wallwalk_4m`, `DC_Gate_Lower` and `DC_Stair_Rampart_3m` under the same names, sizes and pivots, so a reimport replaces them in place. Dwarf border walls were grey ashlar with crenels like the human and orc castles; they are now Icelandic/Scottish coastal fieldstone: big rounded boulders, a leaning (battered) outer face, no crenels (low parapet capped with leaning slate slabs), a flat-lintelled gate on upright jambs under a timber-beam ceiling, and a stair whose slabs jut out of the wall. FBX: `/mnt/project-files/style-perimeter/fbx/dwarf/`. Gate_Upper and the tower tops still carry the old crow-step parapet and are untouched.
Second round (same day): `DC_Gate_Upper`, `DC_Tower_Top_6m`, `DC_Keep_Parapet_4m` now use a rubble parapet capped with leaning slates instead of the crow-step crenels.
