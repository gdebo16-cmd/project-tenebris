# Human model-town showcase

A walled human town laid out from the unchanged human reference kits (`ref/` = read-only copies of `house_kit.py`, `castle_kit.py`, `city_kit.py` from branch claude/project-thread-jkbaib).

- Castle on the north (square towers only, keep, gatehouse), town wall with a second gate, a cobbled street with 14 half-timbered houses (2-3 storeys), an overpass, lanterns and market stalls. 1,042 placed pieces on the 3 m grid.
- `python human_town.py <out dir> town` builds every piece in Blender (pip `bpy`, ~2 min) and renders the hero and street shots (CPU, ~5 min). `house` mode renders one assembled house, `quick` lowers samples.
- `preview/human_town_layout.json`: every piece (SM_HK_* FBX name), location, Z rotation in degrees, scale, in metres, Blender axes. Use it to rebuild the level in Unreal (convert to UE units and axes).
- House assembly rule: walls run +X from the grid corner, outside faces -Y; gables go on the roof ends turned +-90 degrees (mirror for the other half).
- Not included: castle interior pieces (not visible from outside), terrain beyond a flat ground, textures (preview shaders only; Unreal swaps in textured materials by slot name).
