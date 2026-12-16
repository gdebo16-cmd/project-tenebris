# Gehenna showcase: a model town and a model castle

Two showcase layouts built only from the Gehenna castle kit (`tools/kits/gehenna`) and the Gehenna city kit
(`tools/kits/gehenna_city`). Neither kit changes: the scripts import the kits' FBX files and place separate, movable pieces.
Every layout JSON lists each piece with its FBX path and transform in Blender metres and in Unreal cm/yaw
(UE X = X*100, UE Y = -Y*100, Z*100, yaw_UE = -rot_z). Use it to rebuild the model as an Unreal level.

## 1. Town on a real plan: `town_plan.py`
`python town_plan.py <castle fbx dir> <city fbx dir> <out dir> [hero|street|ploenlein|plan|all|none]`

The street plan follows Rothenburg ob der Tauber's old town (a walled gothic hill town), scaled down to about
140 x 150 m and reworked for Gehenna. It is neither a grid nor random placement:
- The castle stands on the spur at the west end. Herrngasse, a wide street, runs east from the castle gate to the market.
- The market square is a slightly skewed quad. The town hall (arcaded ground floor and a tall gothic tower) stands on its west side.
- The parish church faces its own square north of the market. Klingengasse runs north from it to a gate.
- Hafengasse runs east through an inner gate tower on the old wall line and becomes Rodergasse out to the east gate.
- Schmiedgasse runs south to the Ploenlein fork. One branch passes an inner gate tower; the other runs down to a gate.
  A single narrow, tall house stands in the fork.
- Galgengasse runs north-west to a gate. Back lanes connect them, and the Alter Graben lane follows the ring of the old inner wall.
- Houses stand on narrow plots, mostly 1 to 3 bays with their gables to the street, in near-continuous rows. Each
  block is turned a little and has its own height of 2 to 4 storeys. Patrician houses face the market.
  Further rows stand inside the town wall, facing into the town. The land behind the rows stays open as hedged and fenced yards.
- The town wall follows the edge of the hill, with towers at the bends and on long stretches, and gate towers where the streets leave.
Streets are stored as polylines (`STREETS`), and houses are placed along them with a footprint check against streets,
the wall and other buildings. To change the town, move a street's points and run the script again.
Outputs: `gehenna_town_plan.jpg` (from above), `gehenna_town_hero.jpg`, `gehenna_town_street.jpg` (Herrngasse toward the
castle), `gehenna_town_ploenlein.jpg`, and `gehenna_town_layout.json` (it includes the street polylines).

## 2. Castle model: `castle_model.py`
`python castle_model.py <castle fbx dir> <city fbx dir> <out dir> [hero|cutaway|all|none]`

The complete castle has a 32 m ward, four corner towers with spires, a gatehouse, wall walks and wall stairs. In it
stands a 16 x 8 m three-storey keep whose west half is cut open, so every floor and the spiral stairs between them show:
- Ground floor: the great hall, with rib vaults on pier clusters, a throne, a feast table, the hellmouth fireplace, chandeliers and banners.
- First floor: the library, with bookcases, a reading table and a sarcophagus.
- Second floor: the bedchamber and chapel, with a bed, an altar and candelabras.
- A three-storey stair turret with a spire, and floor openings where the spiral stairs pass.
Outputs: `gehenna_castle_model.jpg`, `gehenna_castle_cutaway.jpg`, `gehenna_castle_layout.json`.

## 3. Earlier organic town: `town.py`
The first showcase (a winding street, a castle to the north, a raised garden quarter). `town_plan.py` and
`castle_model.py` reuse its loader and its house, row, chapel and castle builders.
`python town.py <castle fbx dir> <city fbx dir> <out dir> [hero|street|all|none]`
