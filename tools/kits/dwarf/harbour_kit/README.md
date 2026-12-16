# Dwarf harbour house kit

The hand-made harbour test house (`../harbour_test/`) split into 21 snap-together pieces. The render shows a house built ONLY from these pieces.

- Build: `python harbour_kit.py <outdir> [samples] [--no-render]` with pip `bpy`. Units are metres; FBX imports at true size (1 m = 100 uu).
- Walls are 2 m long. Pivot: left end, on the ground, on the wall line, outside facing -Y. Ground storey is 0 to 3.2 m; upper pieces stack at z = 320.
- Front upper walls come in `_Jetty_` versions (stand out 38 cm on joist ends). Use `HB_Corner_Upper_Jetty_L/_R` at the two front corners.
- Corners pivot on the corner point. Gables (6 m) pivot at their bottom centre; place at z = 560 (front gable on the jetty line).
- Roof: `HB_Roof_2m` (both slopes) and `HB_Roof_End_1m` (carved bargeboards with beast heads), pivot on the ridge line at eave height z = 560. Snow sheets are separate pieces in the same spot. Mix `HB_Roof_Snow_2m_A/B/C`: they join without seams.
- Materials: stone and snow are Megascans. Wood and shingles are procedural stand-ins until the Megascans wood and roof sets are on the PC; Unreal swaps by slot name. Import with Nanite (the roof is about 83k tris).

## Docks (v2)
- `HB_Dock_2m` (3 m wide, plank deck with nail heads, stringers, cap beam, log piles, fender logs) and `HB_Dock_End_2m` (closed end with two rope-wrapped mooring posts). Pivot: left end, centre line, deck top. Chain them end to end along +X.
- `HB_Dock_Steps` (down to the water off the -Y side), `HB_Mooring_Post`, `HB_Crate` (stack at z = 70), `HB_Barrel`.
- The shore, boulders and water in the render are scenery only, not kit pieces.

## Stone quay streets, bridges, more building pieces (v3)
- Quay: `HB_Quay_Wall_2m` (water face at y = 0, water toward -Y, street level z = 0, runs 3.4 m down, darker tide band), `HB_Quay_Corner`, `HB_Quay_Stairs_4m` (in front of the wall face, down to -2.6 m), `HB_Quay_Bollard`, `HB_Quay_Ring` (pivot on the wall face).
- Street tiles 2 x 2 m, pivot at the -X -Y corner, top at z = 0: `HB_Street_Cobble_2m`, `HB_Street_Flags_2m`, `HB_Street_Curb_2m`.
- Bridges: `HB_Bridge_Stone_Arch_7m` (6 m clear span with a 0.6 m half pier at each end, so spans chained every 7.2 m make full piers; voussoir vault, parapets, cobbled deck; heavy, use Nanite). `HB_Bridge_Timber_6m` (footbridge on log piles).
- Building: `HB_Wall_Ground_Stone_2m` / `_Window_` / `_Door_` (same size and pivot as the timber ground walls, so they swap), `HB_Balcony_2m` (place like an upper wall), `HB_Door_Canopy`, `HB_Stair_Outside` (ground to first floor along a wall), `HB_Dormer` (set into a roof slope).
- The street render: `CAM=street python harbour_kit.py <out> 64`. Water there is at -2.2 m (low tide).
