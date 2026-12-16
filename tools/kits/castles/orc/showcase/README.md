# Orc showcase models: a castle and a town

Two separate models, both built only by placing existing kit pieces (kit files are unchanged). Each has a layout file
(piece name + transform) so the PC thread can rebuild it as an Unreal level.

## 1. Castle (`castle_layout.json`, `castle_layout.py`, `castle_build.py`)
One complete castle from the orc castle set: gatehouse with portcullis, doors and drawbridge, four corner towers, curtain walls with
wall-walk stairs, a postern, and a 31 m keep (base, two mids, top, hip roof, steps). Cutaways show the interior levels and stairs:
the war hall (6 m, gallery, trusses, throne dais, war table, pillars) and an open three-storey stair block (switchback stair level 0 to 1,
spiral stair level 1 to 2, stairwell openings in the floors). 120 placements of 37 pieces.
Previews: `preview/castle_hero.jpg`, `castle_approach.jpg`, `castle_cutaway.jpg`, `castle_cutaway_stairs.jpg`, `castle_cutaway_hall.jpg`.

## 2. Town (`hill_layout.json`, `hill_plan.py`, `town_scene.py`)
An orc HILL town on a REAL plan: the old town of Gjirokaster (Albania), a stone town stacked up a steep hillside under its fortress, with
winding lanes and terraces (Rothenburg was used by another style's town). Footprints come from OpenStreetMap tiles (`ref/gjirokaster_osm_z18.png`,
zoom 18, 329 x 329 m crop; map data (c) OpenStreetMap contributors, ODbL) and the slope from AWS Terrarium elevation tiles (`ref/dem15_*.png`,
86 m of relief). `hill_plan.py`: every real building footprint gets one tribal-kit house (fitted rectangle, front turned to the nearest lane,
scale 0.5 to 1.3; big merged blocks are packed with several houses); the terrain is levelled under each house into a terrace and a stone
retaining pad is added down to the slope; well and market in the widest open place; three watch towers on the high ground.
`hill_layout.json` holds every placement (house floors at `z`, `pad` z range, `unreal` block) and the terrain grid description;
`hill_terrain.npy` is the 2 m height grid (float32, rows south to north). `ref/hill_plan_check.png` shows the footprints on the map.
Previews: `preview/town_hero.jpg`, `town_street.jpg`. `ground_hill.png` is the lane/earth/grass texture made from the same map.

## Rebuild
- `python castle_layout.py castle_layout.json` then `python castle_build.py castle_layout.json <castle fbx root> <render dir> [save.blend]`
- `python hill_plan.py hill_layout.json ground_hill.png hill_terrain.npy` then `python town_scene.py hill_layout.json <tribal fbx root> <castle fbx root> ground_hill.png <render dir> [save.blend]`
- Castle FBX: `/mnt/project-files/castles/orc/fbx`. Tribal FBX: branch `claude/project-thread-3jqhja`, `tools/kits/orc/tribal/fbx`.
- Layout files: metres, Blender axes, `rot` degrees CCW, optional `scale`; each entry also has an `unreal` block (cm, Y and yaw mirrored; check one piece after import).
- Materials are the kits' stand-in shaders (Unreal swaps by slot name); ground, cobbles and plinth are showcase-only procedural shaders.
