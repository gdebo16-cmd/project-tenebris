# Armor made from a picture (picture to 3D), then cut into six worn pieces

One look, in order (needs the generated figure in `looks/<look>/`, Umbria's body in `body.npz`, and Blender as `bpy`):

1. `lab.py`, `align.py`: says which part and material every point belongs to, and lines the figure up with Umbria's body.
2. `wrapL.py`: puts the figure in her exact pose and size.
3. `patch.py` (backs torn skirts), `clean.py` (smooths crumpled metal, mail and cloth), `fix.py` (repairs per look), `boots.py`, `edge.py`.
   `over.py` (plain mail) and `btn.py` (tooled coat) are repairs for one look.
4. `gL.sh <look> "game out"`: `gameL.py` cuts, reduces, bakes maps (`pntL.py` paints) and gives bone weights; `game2.py` writes the FBX with 4 levels of detail; `sheet.py` puts it beside its picture.
5. `poses.sh`: crouch, run, raised arms, reach. `part.sh` bakes only some pieces again.
6. `pack.py`: zips for Unreal and `armor.json` (sizes the import checks against).

Helmets: `gH.py`, `hp.py`, `hp2.py`, `hsheet.py`. Paths are the cloud container's own and need changing elsewhere.
