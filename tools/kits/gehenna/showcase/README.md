# Gehenna model town (showcase)

A showcase layout built only from the Gehenna castle kit (`tools/kits/gehenna`) and the Gehenna city kit (`tools/kits/gehenna_city`).
Both kits are unchanged: the script imports their FBX files and places 687 separate pieces, plus 1 earth-fill box under the raised garden quarter.

- `town.py`: the layout. `python town.py <castle fbx dir> <city fbx dir> <out dir> [hero|street|all|none]`
- `gehenna_town_layout.json`: every piece with its FBX path and transform, in Blender metres and in Unreal cm/yaw
  (UE X = X, UE Y = -Y, yaw_UE = -rot_z). Use it to rebuild the town as an Unreal level. `TERRAIN_FILL_BOX` entries are
  not kit pieces: use landscape or a cube there.
- `gehenna_town_hero.jpg`, `gehenna_town_street.jpg`: renders.

## Layout
Laid out to avoid a gridded, mirrored look: the main street wanders, house blocks are 1-4 bays wide, 2-4 storeys high, set back by different amounts, turned up to 9 degrees off the street, and separated by lanes of different widths.
- Castle (north, centre 0,40): 32 m ward, four corner towers with spires, battlement walks, south gatehouse, wall stairs, a two-storey great hall with stair turret, and a paved courtyard.
- Town (y -46..24): a town wall with towers and a south gate, and a winding paved main street from the town gate to the castle gate. A chapel square sits on the west, set at an angle. An open fountain square on the east has a market, a well, hedges and lamps.
- One raised garden quarter (west, x -50) with a needle tower, reached by a two-span viaduct from the town wall.
