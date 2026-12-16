# Orc showcase models: a castle and a town

Two separate models, both built only by placing existing kit pieces (kit files are unchanged). Each has a layout file
(piece name + transform) so the PC thread can rebuild it as an Unreal level.

## 1. Castle (`castle_layout.json`, `castle_layout.py`, `castle_build.py`)
One complete castle from the orc castle set: gatehouse with portcullis, doors and drawbridge, four corner towers, curtain walls with
wall-walk stairs, a postern, and a 31 m keep (base, two mids, top, hip roof, steps). Cutaways show the interior levels and stairs:
the war hall (6 m, gallery, trusses, throne dais, war table, pillars) and an open three-storey stair block (switchback stair level 0 to 1,
spiral stair level 1 to 2, stairwell openings in the floors). 120 placements of 37 pieces.
Previews: `preview/castle_hero.jpg`, `castle_approach.jpg`, `castle_cutaway.jpg`, `castle_cutaway_stairs.jpg`, `castle_cutaway_hall.jpg`.

## 2. Town (`town_layout.json`, `town_plan.py`, `town_scene.py`)
Laid out from a REAL city plan: the centre of Rothenburg ob der Tauber (Marktplatz, 214 x 198 m) from OpenStreetMap tiles
(`ref/rothenburg_osm_z18.png`, map data (c) OpenStreetMap contributors, ODbL). `town_plan.py` reads street, green and building areas from
the map colours, packs tribal-kit houses (small, tall, longhouse, scaled 0.55 to 0.9 to fit the real lots) into the building area front
rows first, turns each so its front faces the nearest street, and adds a well, stalls and totems on the Marktplatz. `ref/town_plan_check.png`
shows the footprints on the map. The St. Jakob church footprint is left open as a square. 166 houses.
Previews: `preview/town_hero.jpg`, `town_street.jpg`. `ground.png` is the street/earth/grass texture made from the same map.

## Rebuild
- `python castle_layout.py castle_layout.json` then `python castle_build.py castle_layout.json <castle fbx root> <render dir> [save.blend]`
- `python town_plan.py town_layout.json ground.png` then `python town_scene.py town_layout.json <tribal fbx root> <castle fbx root> ground.png <render dir> [save.blend]`
- Castle FBX: `/mnt/project-files/castles/orc/fbx`. Tribal FBX: branch `claude/project-thread-3jqhja`, `tools/kits/orc/tribal/fbx`.
- Layout files: metres, Blender axes, `rot` degrees CCW, optional `scale`; each entry also has an `unreal` block (cm, Y and yaw mirrored; check one piece after import).
- Materials are the kits' stand-in shaders (Unreal swaps by slot name); ground, cobbles and plinth are showcase-only procedural shaders.
