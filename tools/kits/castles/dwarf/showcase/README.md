# Dwarf showcase: two separate models

- `castle_model.py` builds the CASTLE: walled courtyard, four square corner towers, front and back gate, wall-walks with rampart stairs, a keep with its front open (3 floors, 2 stairs) and a cut-away great hall. Kit: castle exterior + interior.
- `town_model.py` builds the TOWN: a curved shore street, a market square at a bend, five lanes climbing the hill at uneven spacing, 50+ houses of different depth, height, stone/timber, set-back and turn (collision-free placement), quay and piers. Kit: harbour kit only. The plan is Culross/Anstruther-style, drawn from memory, NOT traced from a map (no map data reachable from the cloud).
- `common.py` (materials, FBX loader, `put`, `house`) and `tail.py` (ground, water, light, render) are shared.
- Run: `python castle_model.py <fbx_root> <out> [all|hero|cutaway] [samples]` and `python town_model.py <fbx_root> <out> [all|hero|street|lane] [samples]`. `fbx_root` holds `harbour/`, `castle/exterior/`, `castle/interior/`.
- `castle_layout.json` / `town_layout.json`: piece, set, x, y, z (Blender metres), yaw (deg) for rebuilding in Unreal. Check one piece's axis sign first (Unreal flips Y).
- Materials are stand-ins by slot name; real ones are swapped in Unreal. Terrain is flat (lanes do not climb yet).
