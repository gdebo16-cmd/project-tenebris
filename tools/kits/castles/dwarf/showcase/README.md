# Dwarf showcase: two separate models

- `castle_dunnottar.py` builds the CASTLE on the plan of Dunnottar Castle (sea-cliff headland, narrow neck with a paved approach, gatehouse, tower house, palace range, chapel, outbuildings round an irregular yard, curtain wall along the cliff edge with tall towers and squat bastions). The tower house and the east range (great hall) are cut open. Drawn from what I know of Dunnottar, not traced from a survey. The cliff is a stand-in rock surface.
- `town_model.py` builds the TOWN: a curved shore street, a market square at a bend, five lanes climbing the hill at uneven spacing, 50+ houses of different depth, height, stone/timber, set-back and turn (collision-free placement), quay and piers. Kit: harbour kit only. The plan is Culross/Anstruther-style, drawn from memory, NOT traced from a map (no map data reachable from the cloud).
- `common.py` (materials, FBX loader, `put`, `house`) and `tail.py` (ground, water, light, render) are shared.
- Run: `python castle_dunnottar.py <fbx_root> <out> [all|hero|cutaway|cutaway2|gate] [samples]` and `python town_model.py <fbx_root> <out> [all|hero|street|lane] [samples]`. `fbx_root` holds `harbour/`, `castle/exterior/`, `castle/interior/`.
- `castle_layout.json` / `town_layout.json`: piece, set, x, y, z (Blender metres), yaw (deg) for rebuilding in Unreal. Check one piece's axis sign first (Unreal flips Y).
- Materials are stand-ins by slot name; real ones are swapped in Unreal. Terrain is flat (lanes do not climb yet).
