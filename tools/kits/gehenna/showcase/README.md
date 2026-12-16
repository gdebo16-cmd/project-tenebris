# Gehenna model town (showcase)

A showcase layout built only from the Gehenna castle kit (`tools/kits/gehenna`) and the Gehenna city kit (`tools/kits/gehenna_city`).
Both kits are unchanged: the script imports their FBX files and places 717 separate pieces (244 castle, 471 city), plus 2 earth-fill boxes under the raised garden quarters.

- `town.py`: the layout. `python town.py <castle fbx dir> <city fbx dir> <out dir> [hero|street|all|none]`
- `gehenna_town_layout.json`: every piece with its FBX path and transform, in Blender metres and in Unreal cm/yaw
  (UE X = X, UE Y = -Y, yaw_UE = -rot_z). Use it to rebuild the town as an Unreal level. `TERRAIN_FILL_BOX` entries are
  not kit pieces: use landscape or a cube there.
- `gehenna_town_hero.jpg`, `gehenna_town_street.jpg`: renders.

## Layout
- Castle (north, centre 0,40): 32 m ward, four corner towers with spires, battlement walks, south gatehouse, wall stairs, a two-storey great hall with stair turret, and a paved courtyard.
- Town (y -46..24): a town wall with corner and middle towers and a south gate; an 8 m main street from the town gate to the castle gate; a plaza with a fountain, a market, a well and a chapel; and rows of 2-3 storey houses (marble and timber-and-plaster upper storeys, front-gable, stepped and wide roofs, shops with awnings).
- Garden quarters (x ±50): raised 12 m platforms on terrace arcades, each with a needle tower, reached by two-span viaducts from the town wall's middle towers.
