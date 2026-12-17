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

## 2. Castle model on a real fortress: `castle_model.py`
`python castle_model.py <castle fbx dir> <city fbx dir> <out dir> [hero|river|court|cutaway|plan|all|none]`

The layout follows Malbork (Marienburg), the Teutonic Order's castle on the Nogat, at about 0.8 scale in black marble
(1,893 pieces). The Middle Castle and the Lower Ward are shortened north to south to keep the model compact.
- High Castle: a closed 40 x 48 m quadrangle round a courtyard with a two-storey cloister and a well. The east and west wings
  end in show gables, turrets stand on the outer corners, and the main tower (about 58 m with its spire) rises from the east
  wing. St Mary's church runs east out of the north wing and ends in the polygonal chancel. The entrance is in the west part
  of the north wing, over an arched bridge across the moat.
- The Dansker (latrine tower) stands out towards the river on three pointed arches that cross the zwinger.
- Middle Castle: three wings round a big courtyard, open to the moat. The west wing holds the Grand Master's Palace, four
  storeys high, standing out to the river, with a pierced parapet and corner turrets, and the Great Refectory with great
  windows. A gate tower stands on the north wing.
- Lower Ward: a walled ring with square towers and the Bridge Gate on the river. Inside are the coach house and the infirmary
  (both gabled), St Lawrence's chapel with a chancel, service houses along the walls, and a road and market stalls.
- A zwinger wall rings the High Castle, and a mill canal runs outside the east and north walls.
- Cutaway: the High Castle's south-west corner has no outer walls or roof. The roofs close with gable ends, and three
  furnished floors show: the vaulted refectory, the chapter house with the master's throne, and the dormitory and library.
  Spiral stairs join them.
- Water and ground are render stand-ins, not kit pieces. Their sizes are in the layout JSON (`water_not_kit_pieces`).

The model needs three new kit pieces: `SM_Geh_Gable_Show_8m`, `SM_Geh_Chancel_Apse_8m` and `SM_Geh_Cloister_Bay_4m`
(group `fortress`, see the kit README).
Outputs:
- renders: `gehenna_castle_model.jpg` (aerial), `gehenna_castle_river.jpg` (from across the river),
  `gehenna_castle_court.jpg` (cloister courtyard), `gehenna_castle_cutaway.jpg`
- `gehenna_castle_plan_vs_malbork.jpg`: our plan beside Malbork's plan, drawn from its published dimensions
- `gehenna_castle_layout.json`

## 3. The castle as ONE building: `castle_keep.py`
`python castle_keep.py <castle fbx dir> <city fbx dir> <out dir> [hero|south|west|court|all|none]`

This is a castle in Gabe's sense: one massive joined building, not separate buildings inside walls (1,518 pieces). It is
Malbork's High Castle scaled up to 64 x 72 m:
- Four wings, 16 m deep and four storeys high under double roofs, close round a 32 x 40 m courtyard. The courtyard has a
  two-storey cloister, stair turrets in its corners and a fountain.
- There is a dungeon level under the wings, and a dry moat with a bridge to the north portal and a gate tower on the far bank.
- Three corner towers stand on the outer corners, with the great keep tower (about 70 m) at the north-east. Show gables
  close the wing ends, and buttresses with pinnacles run along every outer face.
- Cutaway: the south-west corner has no outer walls or roof, and the ground in front is dug away as a section. It shows:
  - the stair hall, with flights on every level and a spiral down to the dungeon
  - the double-height great hall (piers, rib vaults, two feast tables, two hellmouth fireplaces)
  - the double-height throne room above it (columns, throne on its dais, banners)
  - the chapel (piers, pews, altar), with the library and two bedchambers above it
  - the dungeon cells and stores
Outputs: `gehenna_castle_keep.jpg` (aerial), `gehenna_castle_keep_south.jpg` and `gehenna_castle_keep_west.jpg` (the two
cut faces), `gehenna_castle_keep_court.jpg`, and `gehenna_castle_keep_layout.json`.

## 4. Earlier organic town: `town.py`
The first showcase (a winding street, a castle to the north, a raised garden quarter). `town_plan.py` and
`castle_model.py` reuse its loader and its house, row and tower builders.
`python town.py <castle fbx dir> <city fbx dir> <out dir> [hero|street|all|none]`
