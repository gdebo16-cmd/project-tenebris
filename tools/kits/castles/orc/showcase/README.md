# Orc model town showcase

A diorama of the orc style: the orc castle set (walled keep, gatehouse, towers, cutaway war hall) behind a tribal timber
town (houses, longhouses, watch towers, rope bridge, market, well, palisade). Kit files are untouched; the scene only places them.

- `town_layout.py` writes `layout.json`: one entry per placed piece (`piece`, `x`, `y`, `z`, `rot`) in Blender metres,
  plus an `unreal` block (cm, Y mirrored, yaw mirrored; check one piece after import, then trust the rest).
  198 placements of 48 distinct pieces. Edit the python, rerun, and the layout changes.
- `town_build.py layout.json <tribal fbx root> <castle fbx root> <render dir> [save.blend]` imports each FBX once, places linked
  copies, adds the plinth, grass, cobbles and sun, and renders `town_hero.png` and `town_street.png` (Cycles, 64 samples, ~7 min on CPU).
- Tribal FBX come from branch `claude/project-thread-3jqhja` (`tools/kits/orc/tribal/fbx`); castle FBX from `/mnt/project-files/castles/orc/fbx`.
- Previews: `preview/town_hero.jpg`, `preview/town_street.jpg`. Materials are the kits' stand-in shaders (Unreal swaps by slot name);
  ground and cobbles are showcase-only procedural shaders.

Layout: street along x = 0 from the tribal gate (y = -76) to the castle gatehouse (y = 0). Castle courtyard y 0..64, keep at y = 50,
cutaway war hall at (-17, 34), barracks longhouse at (17, 31). Fronts face -y; side walls turn the outer face outward.
