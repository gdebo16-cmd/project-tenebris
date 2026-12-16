# Uron longhall interior kit (TenebrisUE)

Detail pass for the Uron Viking interiors, built by script in Blender (`pip install bpy numpy pillow`). It reuses the approved
Uron v6 exterior code in `tools/kits/uron/` (branch `claude/project-thread-0tau27`: `uron_lib`, `uron_sculpt` relief carving,
`uron_shade` baked vertex colours), so the carving, grain and shading match the outside.

Rebuild: `python uron_interior_kit.py <fbx_dir> <render_dir>` (add `nopreview` to export only). `SAMPLES=` and `RES=` set render quality.

- Centimetres, grid cell 400, pivot on the ground at the piece centre. Walls run along X.
- Wall pieces are inner linings: centre line = the wall line, the room is on +y. Rotate 180 for the opposite wall, -90/90 for the gable ends.
  Door and window openings match the exterior wall pieces (door -75..75 x 0..250, window -60..60 x 130..226).
- Floors: top at z=0, one cell. `int_hearth_half_*`: two halves (one rotated 180 across a cell edge) close into one 400 x 112 fire pit.
- `int_truss_800`: one roof truss across a two-cell (800) span at the underside of the Uron roof (49 degree slope); `int_roof_underside_400` has the same local frame as `roof_slope_shingle_400`.
- `int_gable_plank_R/L_400`: board fill under the roof at the gable ends.
- Wall dressing (shield rows, tapestry, racks, shelves, herbs) is modelled to hang about 10 cm off the lining.

Material slots (names only, in this order): M_UronInt_Wall, Floor, Timber, Stone, Metal, Fabric, Fur, Pottery, Glow, Foliage, Straw, Trim.
Vertex colour `Col` is the same as the exterior kit: R grime, G worn edges, B baked AO + cavity, A random per part (per hair tuft, board, stone).

Fur (rugs, bed blankets, high seat) is real geometry: a lumpy skin plus thousands of closed, bent hair tufts, longer at the rim.
FBX are not in git; they are in the project files under `interiors/uron/fbx_v2/`. `manifest.json` there lists bounds and triangle counts. Meshes are heavy (50k-180k triangles), meant for Nanite.
