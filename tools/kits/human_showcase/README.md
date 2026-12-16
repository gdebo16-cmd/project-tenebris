# Human model-town showcase

A walled human town laid out from the unchanged human reference kits (`ref/` = read-only copies of `house_kit.py`, `castle_kit.py`, `city_kit.py` from branch claude/project-thread-jkbaib).

- Plan after Ludlow, a planned medieval town: the castle (square towers only) on the west edge, a market square at its gate, the High Street east to the East Gate, Broad Street south to the South Gate, Mill Street and Old Street as back lanes, a town wall with square towers. 2,693 placed pieces on the 3 m grid.
- Houses vary (`house()` in human_town.py): gable-fronted (6 m wide, 6-12 m deep) or eave-fronted (6-12 m wide), 2-3 storeys, stone or timber ground floor, corner turrets, dormers, terraced with the odd alley.
- `python human_town.py <out dir> town` builds every piece in Blender (pip `bpy`, ~2 min) and renders the hero shot and two street shots (CPU, ~5 min). `house` mode renders one assembled house, `quick` lowers samples.
- `preview/human_town_layout.json`: every piece (SM_HK_* FBX name), location, Z rotation, mirror flag, plus unreal_loc_cm / unreal_yaw (X=x*100, Y=-y*100, yaw=-rz).
- House assembly rule: walls run +X from the grid corner, outside faces -Y; gables go on the roof ends turned +-90 degrees (mirror for the other half).
- Not included: castle interior pieces (not visible from outside), terrain beyond a flat ground, textures (preview shaders only; Unreal swaps in textured materials by slot name).

## Castle model: after the Château de Vincennes (`castle_vincennes.py`)

- Real plan (published sizes): enceinte 330 x 175 m, six towers and three gate towers, a stone-lined moat, a ~50 m walled enclosure (11.5 m high, corner turrets) round a 50 m keep 16.5 m square with full-height corner towers, the Sainte-Chapelle, two pavilions at the south end.
- Model at about half scale: enceinte 78 x 144 m, keep enclosure 36 m square with a twin-towered gate, keep of five 6 m storeys built from the castle INTERIOR kit (stores, great hall, king's chamber, council/library, oratory) shown as a cutaway, chapel from interior-kit hall walls and vaults, pavilions from the house kit. 1,750 pieces; 57 cutaway pieces listed in the layout but not rendered.
- Corner towers are square (kit rule), where the real keep's are round.
- `plan_compare_sheet.py` draws the real plan schematic beside the model's top view.
