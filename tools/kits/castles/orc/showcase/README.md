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
House variety (Gabe: no copy-paste houses, more than hip roofs): each footprint gets one of 8 house types: the tribal timber house stretched, squashed,
mirrored and made taller or squatter; the Gjirokaster-style tower house (stone ground storey with the timber house jutting above); or a
castle-kit stone body (1 or 2 storeys, stretched to the lot) under a new roof from `../roofs.py`: gable, lean-to (shed), flat terrace with
parapet and awning, cone (tent), stepped two-tier, or cross gable (`preview/roofs.jpg`). Lanterns, banner poles and totems stand by some doors.
`hill_layout.json` lists every part as its own entry (`kind` says the house type, `scale` may be [x, y, z], a negative x means mirrored).
Previews: `preview/town_hero.jpg`, `town_street.jpg`. `ground_hill.png` is the lane/earth/grass texture made from the same map.

## Sculpt and texture pass (Gabe: very plain, bone is blocky)
`../tube_sweep.py` replaces the orc kit's `sweep()` (a chain of boxes) with a smooth round tube on a Catmull-Rom curve: tapering, slow twist,
growth ridges and a real point for bone, rough grain for timber. `../preview_mat.py` has richer stand-in shaders for the exterior slots (stone:
strata, cracks, moss in crevices, chipped pale edges; bone: cream to amber, stained crevices; timber: long weathered grain, silvered where worn;
roof: tile colour change, lichen). The castle kit and roofs were rebuilt with them. `tribal_sculpted.py` rebuilds the tribal houses/props used
here with the same tubes (showcase only; the tribal branch is untouched), FBX in `/mnt/project-files/castles/orc/showcase/tribal_sculpted/`.
Timber walls: every lap board is a displaced sheet (long grain ridges, thick lower lap edge, knots with rings, hairline cracks, dents) and every post carries knotwork or scroll relief from `carving.py` (`grain_sheet()`, `laps_sculpt()`, `carved_post_sculpt()` in `tribal_sculpted.py`). Also sculpted: hewn beams (rounded-square, bowed, adze-rough) for all braces, window grilles and gable lattice; hide fangs with bone binding on the friezes; turned balusters, carved top rails and grained decking on the galleries; curled, grained, chip-cornered roof shingles; round tapered stakes. Houses are now 0.7 to 1.0 M faces each (Nanite). The street shot is dusk, eye level. Unreal still swaps the real Megascans-style masters by slot name.

## Rebuild
- `python castle_layout.py castle_layout.json` then `python castle_build.py castle_layout.json <castle fbx root> <render dir> [save.blend]`
- `python hill_plan.py hill_layout.json ground_hill.png hill_terrain.npy` then `python town_scene.py hill_layout.json <tribal fbx root> <castle fbx root> ground_hill.png <render dir> [save.blend]`
- Castle FBX: `/mnt/project-files/castles/orc/fbx`. Tribal FBX: branch `claude/project-thread-3jqhja`, `tools/kits/orc/tribal/fbx`.
- Layout files: metres, Blender axes, `rot` degrees CCW, optional `scale`; each entry also has an `unreal` block (cm, Y and yaw mirrored; check one piece after import).
- Materials are the kits' stand-in shaders (Unreal swaps by slot name); ground, cobbles and plinth are showcase-only procedural shaders.


## Update 2026-12-17: castle is now ONE joined building

`fortress_layout.py` writes `castle_layout.json` (309 placements, 44 pieces): a quadrangle castle with four square corner towers, mid towers, a gatehouse range, a 4-storey keep, and ranges around an enclosed cobbled courtyard. Inside: great hall (north range: gallery, trusses, dais, grand stair), throne room (west), chapel with altar dais (east), a stair block in the gate range (switchback + spiral), and a dungeon pit with cells and a stair down. Facades and roofs are tagged `cut_*` and hidden in cutaway shots. `castle_build.py` renders: hero, cutaway_hall, cutaway_court, cutaway_chapel, dungeon (`CASTLE_SHOTS=a,b`, `quick` as last arg for 16 samples). The older walled-compound `castle_layout.py` is kept for history only.
Town fix: cobble/earth/grass ground is a procedural mask-driven material (`ground_mats.py`); tribal house boards are longer with offset courses (no brick-checker look).
