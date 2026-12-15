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
