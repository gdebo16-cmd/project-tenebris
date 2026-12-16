# Human model-town showcase

A walled human town laid out from the unchanged human reference kits (`ref/` = read-only copies of `house_kit.py`, `castle_kit.py`, `city_kit.py` from branch claude/project-thread-jkbaib).

- Plan after Ludlow, a planned medieval town: the castle (square towers only) on the west edge, a market square at its gate, the High Street east to the East Gate, Broad Street south to the South Gate, Mill Street and Old Street as back lanes, a town wall with square towers. 2,693 placed pieces on the 3 m grid.
- Houses vary (`house()` in human_town.py): gable-fronted (6 m wide, 6-12 m deep) or eave-fronted (6-12 m wide), 2-3 storeys, stone or timber ground floor, corner turrets, dormers, terraced with the odd alley.
- `python human_town.py <out dir> town` builds every piece in Blender (pip `bpy`, ~2 min) and renders the hero shot and two street shots (CPU, ~5 min). `house` mode renders one assembled house, `quick` lowers samples.
- `preview/human_town_layout.json`: every piece (SM_HK_* FBX name), location, Z rotation, mirror flag, plus unreal_loc_cm / unreal_yaw (X=x*100, Y=-y*100, yaw=-rz).
- House assembly rule: walls run +X from the grid corner, outside faces -Y; gables go on the roof ends turned +-90 degrees (mirror for the other half).
- Not included: castle interior pieces (not visible from outside), terrain beyond a flat ground, textures (preview shaders only; Unreal swaps in textured materials by slot name).
