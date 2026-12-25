# Armor made from a picture (picture to 3D), then cut into six worn pieces

One look, in order (needs the generated figure in `looks/<look>/`, Umbria's body in `body.npz`, and Blender as `bpy`):

1. `lab.py`, `align.py`: says which part and material every point belongs to, and lines the figure up with Umbria's body.
2. `wrapL.py`: puts the figure in her exact pose and size.
3. `patch.py` (backs torn skirts), `clean.py` (smooths crumpled metal, mail and cloth), `fix.py` (repairs per look), `boots.py`, `edge.py`.
   `over.py` (plain mail) and `btn.py` (tooled coat) are repairs for one look.
4. `gL.sh <look> "game out"`: `gameL.py` cuts, reduces, bakes maps (`pntL.py` paints) and gives bone weights; `game2.py` writes the FBX with 4 levels of detail; `sheet.py` puts it beside its picture.
5. `poses.sh`: crouch, run, raised arms, reach. `part.sh` bakes only some pieces again.
6. `pack.py`: zips for Unreal and `armor.json` (sizes the import checks against).

7. `skirt.py <look>`: replaces what came out torn (hems, coat backs, feathers, scales, knees, cuffs) by clean parts modelled
   on the generated shape. Reads `hwA.npz` (the untouched original), writes `hw.npz`. `skv.py` is a quick look at the result.
   Each modelled part brings its own light mesh, so nothing is lost when the piece is reduced.
   After a change bake the pieces it touches: `sb.sh <look>:Chest <look>:Legs` (at most 3 at once, 15 GB memory).
   The Legs piece of the tan scout and iron mail depends on the coat, so bake it again with the Chest.
8. `rall.sh <look>...` renders front and back beside the picture; `seven.py` makes the big sheets.

Helmets are fully modelled against their pictures, because small hard metal shapes did not come out crisp when generated:
`helm.py` (shapes), `gH.py` (bake), `ho.sh` (game files and pictures), `hsheet.py` (sheet). Paths are the cloud container's own and need changing elsewhere.

Helmets worn with every set: `helmet_dump.py` poses them, `helmet_cross.py` counts and draws where they cross.

Slimmer helmets (Dec 25): `helm.py` moves each finished helmet in towards the head (SLIM, HOOD/NEW) and lays the closed helmet's ring and the hood's hem on her neck (tuck). `helmet_gap.py` measures the gap to the head, `bl4.py` has the side views.
