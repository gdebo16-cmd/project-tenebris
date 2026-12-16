# Gehenna gothic kit (TenebrisUE)

69 modular pieces of dark, infernal gothic architecture: black-marble ashlar, fish-scale tile roofs (every scale is real geometry),
pointed arches and tracery windows, stepped buttresses, flying buttresses, pinnacles, square towers with spires, demon gargoyles,
and matching multi-level interiors with unique stairs. Built in the cloud with pip `bpy` + `shapely`; no outside content.

Rebuild: `pip install bpy shapely numpy pillow`, then `python gehenna_kit.py <fbx dir> [name filter]`.
Previews: `python preview.py <render dir> [hero|room|sheets]`.
FBX (about 19 MB, not in git): `/mnt/project-files/gehenna/fbx/<group>/`.

## Grid and orientation
1 BU = 1 m. Bay 4 m, storey 5 m, square towers 6 m. Walls run along X, pivot at the middle of the foot; the weather side is -y and the
room side +y. Floors are 4 x 4 m with the top at z = 0 (an upper floor goes at z = 5). Every outer face stands inside its cell
(the wall, floor and vault pieces are exactly 4.0 m wide), so copies butt flush.
Pieces are separate and individually movable. Towers are SQUARE.

## Pieces
- walls (7): plain, pointed portal, two-light tracery window, three-light great window, blind arcade, pierced parapet, gate arch (6 m)
- buttress (6): stepped wall pier, corner pier, outer pier, flying buttress (voussoir-jointed, pierced), small and great pinnacles
- towers (5): 6 x 6 m shafts (plain, windows, door, open belfry) and a corbelled crown with pierced parapet
- roofs (5): gable bay and gable end (marble gable wall with a rose window), square spire, 9 m pyramid roof, needle spire
- details (2): spout gargoyle (water spout) and perched gargoyle (demon, ember eyes)
- interior: inlaid floor, floor with stair opening, rib-vault ceiling, clustered pier, fluted column, arcade bay, balcony, tracery balustrade,
  stairs (straight, grand straight, switchback, spiral with newel, open spiral), hellmouth fireplace, braziers, sconce, door, chandelier,
  candelabra, banner, throne on dais, table, chair, canopy bed, bookcase, altar, sarcophagus

## Fortress pieces (round 3, for the Malbork-style castle model)

FBX group `fortress`. Built in `pieces_fortress.py`.

| Piece | Fit |
|---|---|
| SM_Geh_Gable_Show_8m | decorated end gable for a 9 m gable roof (the `SM_Geh_Roof_Gable_4m` span). Stands on the end wall's top (z = 15 on a three-storey wing) in the wall plane, weather side -y. Seven pinnacled pilaster strips, stepped blind lancet panels and a rose; it rises 1.9 m above the ridge |
| SM_Geh_Chancel_Apse_8m | three-storey polygonal apse: half a hexagon of 4 m facets on an 8 m open side (local y = 0, bulges to -y). Tall two-light lancets, stepped corner buttresses with pinnacles, wimpergs, and a fish-scale half-pyramid roof whose apex meets a 9 m nave roof's ridge at z = 20.76 |
| SM_Geh_Cloister_Bay_4m | two-storey courtyard cloister bay: open pointed arcade with a rib vault below, unglazed three-light tracery above, and a lean-to roof. Arcade face on y = 0 (courtyard -y); the walk runs 3.2 m to +y, where it meets a wing wall whose centre line is 3.6 m back |

## Castle access (round 2)

Preview: `preview/gehenna_castle.jpg` (`python preview.py <dir> castle`).

| Piece | Fit |
|---|---|
| SM_Geh_WallWalk_Battlement_4m | on top of a 4 m wall at z = 5; flagstone walk to y = 1.6 on corbels, merlons with slits on the -y weather side |
| SM_Geh_Stairs_WallWalk_5m | 26 steps along the bailey (+y) face of a wall, foot x = 0, landing x = 9.6 at z = 5 |
| SM_Geh_StairTurret_Square_5m / _Upper_5m / SM_Geh_StairTurret_Spire_4m | 3.6 m square turret with a spiral stair, stacks every 5 m, door on -y in the bottom piece |
| SM_Geh_Steps_Entrance_8m | 8 risers to 1.52 m over 3.2 m, foot at y = -3.2, top at y = 0; fire-bowl pedestals |
| SM_Geh_Terrace_4x4 | landing, top at 1.52 m (meets the entrance steps and the ramp) |
| SM_Geh_Ramp_Flagstone_8m | 4 m wide cart ramp rising 1.52 m along +y |
| SM_Geh_Bridge_Arch_8m | pointed-arch bridge along x, deck top at z = 5 (wall-walk height) |

## Fish-scale roofs

Every scale is real geometry: a pointed dragon scale (same shape and slot values as the Gehenna city set), dark slate, about 0.36 m wide, 0.56 m long, each scale its own tint via vertex colour A).
Each roof also has a `_Tex` twin (group `roofs_tex`): same frame, ridges, hips and finials, but the slopes are a smooth
0.5 m quad deck in the Tile slot with UVs along the slope (1 UV = 1 m, U along the eave, V up the slope), ready for a
fish-scale texture with Nanite displacement.


Unreal texture for the Tile slot (to confirm with Gabe): the only dark roof-type Megascan added to TenebrisUE 5.9 on 2026-12-15/16 is
`/Game/Fab/Megascans/Surfaces/Slate_Facade_uducad1g/Raw/uducad1g_tier_0/Materials/MI_uducad1g` (8K B/N/ORM).
Put it on the `_Tex` roofs' M_Gehenna_Tile slot. On the modelled-scale roofs, use only its colour and roughness, because a
scale pattern on top of modelled scales doubles up.

## Material slots (Unreal swaps by slot name)
`M_Gehenna_Marble` (wall ashlar), `Trim` (mouldings, carved), `Floor` (inlaid floor), `Tile` (fish scale), `Metal`, `Wood`, `Glass`, `Glow` (embers, flames, eyes), `Fabric`.
Vertex colour `Col`: R soot, G worn edges (convex), B occlusion + cavity, A per-part random (per-scale tint on the tile).
Every piece has UVs (planar per face, 2 m per UV unit so the marble tiles in Unreal) and `UCX_<name>_NN` collision.
Normals are recalculated outward on every piece. Preview materials in the FBX are stand-ins only.

## Notes
- Roof pieces are heavy (22-39k triangles): import with Nanite. Walls and towers (1-18k) are fine too; use classic LODs only if needed.
- Gable roof: eave at z = 0, span 9 m along y, ridge along x. Put it on a wall top at z = 5 or 10; use the End piece rotated at each end.
- Spire pieces: eave at z = 0; sit on a tower crown (crown is about 2 m tall).
- Room side of walls has big polished panels (Trim slot); outside has hand-laid ashlar in tight joints, each block tilted a little and bevelled.
