# Gehenna gothic kit (TenebrisUE)

52 modular pieces of dark, infernal gothic architecture: black-marble ashlar, fish-scale tile roofs (every scale is real geometry),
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
