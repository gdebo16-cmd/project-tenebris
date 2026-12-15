# Uron architecture kit (TenebrisUE)

Viking-style log, shingle and thatch pieces for the bear-like Uron. Built by script in Blender, exported as one FBX per piece.

Rebuild: `python uron_kit.py <fbx_dir> <render_dir>` (needs `pip install bpy`) or `blender -b -P uron_kit.py -- <fbx_dir> <render_dir>`. Add `nopreview` to skip the render.

- Units are centimetres, grid cell 400. Pivot is ground, centre of the piece.
- Walls: centre line on the cell edge, 400 long, 300 tall; stack a second storey at z=300. Roof slopes cover one cell, eave at the wall line (rotate 180 for the back side). Towers stack every 400.
- Material slots (names only, textures are made in Unreal): 0 M_Uron_Wall, 1 M_Uron_Roof, 2 M_Uron_Timber, 3 M_Uron_Stone, 4 M_Uron_Iron, 5 M_Uron_Paint and 6 M_Uron_Cloth (new: painted trim, and striped sail and awning cloth). Same tint idea as the human kit: Custom Primitive Data 0-2 walls, 3-5 roof, 6-8 timber, 1 1 1 = original.
- v5 (sculpted relief, 151 MB) FBX are not in git: they are in the project files at `uron/fbx_v5/`. `fbx/` here still holds v4.
- `fbx/manifest.json` lists each piece's bounds and triangle count. `render/uron_preview.png` is a sample village built only from the kit.
- Placement in the preview is in the bottom half of `uron_kit.py`.

Uron look: stave walls with carved sill, knotwork frieze and painted roundels; bear-head pillars, gate posts and palisade tops; steep (about 40 degrees) fish-scale and pointed-scale shingle roofs with painted rows; bear-tooth ridge crest; curled-claw finials and tower-roof hips; carved knot lintels over doors.

Restyle 2026-12-14 from Gabe's reference picture: stone ground floor under half-timbered carved upper walls (wall_stone_* pieces are full stone), very steep (about 49 degrees) plank-shingle roofs, arched gable windows, scrollwork on friezes, posts and gate, curled gable horns, striped sail and awning, stacked-stone chimney. Bear heads were removed from the architecture.
