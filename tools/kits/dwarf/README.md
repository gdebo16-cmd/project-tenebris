# Dwarf kit ("shipwright stone")

Modular pieces for TenebrisUE. Dwarves in the lore are small, stout, practical seafarers who run Lys's craft and engineering, so the style is
low stone bases, tarred plank upper floors, upturned-hull roofs, iron bands, verdigris copper and brass fittings, and quay cranes.

Rebuild: `python dwarf_kit.py <fbx dir> <render dir>` (needs `pip install bpy`) or `blender -b -P dwarf_kit.py -- <fbx dir> <render dir>`.
Add `--no-render` to skip the preview sheet.

- Units: 1 Blender unit = 1 Unreal unit (cm). Pivot on the ground at the piece centre. Sizes are in `fbx/manifest.json`.
- Grid: walls and towers are 400 wide and stack every 400. House storeys are 300 (small folk, lower ceilings). Towers are square.
- Material slots (FBX material names): 0 `M_Dwarf_Stone` (CPD 0-2), 1 `M_Dwarf_Timber` (CPD 6-8), 2 `M_Dwarf_Roof` (CPD 3-5), 3 `M_Dwarf_Iron`, 4 `M_Dwarf_Brass` (untinted).
  UVs are world-projected, 1 UV = 100 cm, so one tiling texture runs flush across pieces. Vertex colour `Col` holds a per-block tint for variation.
- Placement notes: `Wall_Parapet` sits at Z=400 on a wall. `Wall_Walk` sits at Z=300 behind a wall. `Tower_Crown` sits at Z=400 on a tower, `Tower_HullRoof` above it.
  `Roof_Hull_Straight` (ridge along X, 540 wide) sits on a 400-deep house; `Roof_Hull_Gable` closes an end; `Roof_Hull_Rib` is the interior ship-frame rib.
  Corner pieces have the post at the origin with arms running +X and +Y to 200.

Detail pass (v2): stones are sliced, rounded, lumpy and chipped blocks in uneven courses (same method as the human kit's `block()`),
plank boards are tilted with butt joints, and roofs are staggered copper tiles. Meshes are heavy (about 1M triangles for the whole set, the gatehouse
alone 350k), so turn **Nanite on** when importing. New pieces: `Roof_Hull_Hip` (540 square cap) and `Roof_Hull_End` (rounded prow, 270 long, joins a Straight at x=0).
Names, pivots and dimensions of the v1 pieces are unchanged.

Oceanside pass (v3, Icelandic and Scottish): 19 new pieces, none of the older ones changed. Three new material slots at the end (5 `M_Dwarf_Turf`,
6 `M_Dwarf_Plaster` (use wall CPD 0-2), 7 `M_Dwarf_Slate` (roof CPD 3-5; turf also uses 3-5)).
- Scottish: `Harled_Wall_Straight/Door/Window`, `Harled_Corner`, `Gable_CrowStep` (428 wide with its coping), `Chimney_Stack`, `Roof_Slate_Straight`.
- Icelandic: `Turf_Wall_Straight/Door/Window` (110 thick on a boulder footing), `Turf_Corner`, `Turf_Roof_Straight`, `Turf_Roof_Gable`.
- Shore: `SeaWall_Straight`, `Harbour_Steps`, `Bollard`, `Fish_Rack`, `Boat_Upturned`, `Peat_Stack`.
The `--only=Name,Name` flag renders just those pieces (`render/dwarf_coast_sheet.jpg`).

Harbour pass (v4, from Gabe's Nordic harbour reference): `Harbour_House_Straight/Door/Window/Corner` (dark plank walls on a stone footing, pointed-arch door),
`Harbour_Gable` (steep, carved bargeboards), `Ridge_Finial` (dragon head), `Roof_Shingle_Steep`, `Dock_Straight`, `Dock_Post`, `Market_Stall`, and `Longship`
(1200 long, keel at Z=0, dragon bow, shields and mast). The shingle roof and house pieces use the slate and timber slots.

Not yet done: interiors, a longhouse-specific set, and the textures themselves. Not yet imported or walk-tested in Unreal.
