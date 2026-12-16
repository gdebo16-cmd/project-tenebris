# Gehenna CITY kit (TenebrisUE)

91 modular pieces for a black-marble gothic town, the street-level partner of the Gehenna castle kit (`tools/kits/gehenna/`, same grid, pivots, slots).
Every roof is **real fish-scale tile geometry** (one solid per scale). Built with pip `bpy` + `shapely`; no outside content.

Rebuild: `pip install bpy shapely numpy pillow`, then `python gehenna_city_kit.py <fbx dir> [name filter]`.
Previews: `python preview_city.py <render dir> [hero|room|sheets]`. FBX (15 MB, not in git): `/mnt/project-files/gehenna-city/fbx/<group>/`.

## Grid
1 BU = 1 m. House bay 4 m wide, storey 4 m (castle bay is also 4 m, so castle and city pieces butt). Walls run along X, pivot at the middle of
the foot, weather side -y, room side +y. Floors 4 x 4 m with the top at z = 0; the next floor is at z = 4. Pieces are separate and movable.

## Pieces
- **walls (8)**: plain, portal with plank door, twin-lancet window, tall lancet, shopfront (arched glazing, bulkhead, display board, hanging sign), oriel bay window, door onto a corbelled balcony, pierced parapet
- **corners (2)**: quoin pier, corbelled square bartizan (take Roof_Hip_Turret on top)
- **lanes (2)**: 6 m lane arch (two storeys), 4 m alley arch
- **chapel (3)**: 8 m gabled facade with great portal, rose window, bell-gable; nave bay (two-light window); buttress
- **roofs (10)**: front gable (street-facing, 4 m deep), crow-stepped front gable, gable run 4 m (join behind a front gable), wide gable (ridge along the street), hip turret, square hip, lean-to, dormer, chapel nave roof, two chimneys
- **street (6)**: setts paving, paving with a runnel, kerb + raised pavement, climbing lane steps (8 steps, 1.2 m), plaza inlay, drain grate
- **props (12)**: lamp post, wall lantern, plaza fountain, roofed well, bench, barrel, crates, market stall (tiled roof), bollard, two gargoyles
- **homey (12)**: the lived-in alternative to cold marble. Timber-frame plaster walls (plain, casement, twin casement) for upper storeys, cottage door and cottage window with a marble plinth, striped shop awning, porch canopy with tiled roof, shutters, flower boxes, planter, picket fence, plaster-and-timber front gable. Windows have a warm lit pane. New slots `M_Gehenna_Plaster` and `M_Gehenna_Foliage`. Stack them on the marble ground floor pieces (same 4 m bay and pivots).
- **sky (8)**: the tall terraced look. `Viaduct_Span_8m` (8 m long, deck top z = 7.4, pointed arch, pierced parapets, lamps), `Terrace_Arcade_4m` (6 m retaining wall with blind arches and a planted top), `Hedge_Clipped_4m`, `Wall_Gothic_Tall_4m` (8 m lit traceried window), `Spire_Needle_4m` (dragon-scale spire for a 4 x 4 tower), small and great pinnacles, flying buttress. Marble windows now carry a warm lit pane.
  A 4 x 4 m tower is four walls at (x, y-2), (x, y+2) rot 180, (x+2, y) rot 90, (x-2, y) rot -90 plus `Corner_Pier_4m` at the corners; set the spire on top. Terraces: stack rows 6 m higher, retaining wall in front.
- **interior**: plank floor, floor with stairwell, beamed ceiling, three partitions (plain, door, arch), cottage hearth, shop counter, wall shelf, stool, table, chair, bed, bookcase, altar, brazier, candelabra, chandelier, banner, sconce
- **stairs (6, all different)**: timber dogleg with landing, spiral stone around a carved newel, steep stone flight between walls, sweeping curved quarter-turn, iron-and-oak ladder to a hatch, entry stoop for a raised ground floor (door sill at z = 0.9)

## Notes
- Slots `M_Gehenna_{Marble,Trim,Floor,Tile,Metal,Wood,Glass,Glow,Fabric}`; vertex colour `Col` R soot, G worn edges, B occlusion, A per-part random. UVs on every piece, `UCX_` collision in each FBX, normals outward.
- Front-gable house: wall pieces up to z = 12, `Roof_Gable_Front_4m` at z = 12, then `Roof_Gable_Run_4m` rotated 90 degrees 4 m behind it. Roofs are 11k-21k triangles: import with Nanite.
- Dormer and chimney bases are buried (below z = 0) so they sit through a roof slope; set them on the tile plane.
- Curved stair rises into the neighbouring cell (top at x = -2, y = +0.9 from its corner centre); Floor_StairOpening matches the dogleg and steep stairs.
- Known gaps: not imported or walk-tested in Unreal; no real gothic photo reference could be fetched from the cloud, so it was compared with the castle kit.

## Gate tower (`gate/`)
- `SM_GehC_Gate_Tower_6m`: 6 x 6 m, 12 m high (3 storeys), black marble. A 4 m wide pointed passage runs through along Y (street direction), centred on x = 0. Pivot at the middle of the foot. Lit windows on all four sides, lanterns and portcullis teeth at the arch.
- `SM_GehC_Gate_Tower_Roof_6m`: pointed dragon-scale pyramid roof; place at z = 12 (eave) on the tower. Nanite recommended (about 48k triangles).
