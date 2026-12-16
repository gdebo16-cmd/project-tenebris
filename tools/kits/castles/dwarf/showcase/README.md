# Dwarf model-town showcase
`town.py` lays the harbour kit, the castle kit (exterior) and a cut-away great hall (interior kit) out as separate, movable instances. Kit files are not changed.
Run: `python town.py <root> <out> [hero|street|both] [samples]`, where root holds `harbour/`, `castle/exterior/`, `castle/interior/` (the FBX folders in the project files).
`layout.json`: one entry per piece (`piece`, `set`, `x`, `y`, `z` in Blender metres, `yaw` in degrees about z, counter-clockwise from above). Pivots are the kits' own.
For Unreal: the FBX were exported forward -Y / up Z. Rebuild by importing the FBX unchanged and placing each at (x, y, z) times 100 cm; check the sign of Y and yaw against ONE piece first (`DC_Gate_Lower` at x 0, y 40.2 faces the quay), then apply to all. Not yet verified in the engine.
Layout: quay along y = 0 (water at -y), two house rows, an avenue at x = 0 up to the castle gate at y = 40, keep behind it, cut-away hall to the right of the keep. Textures are stand-in procedural materials chosen by slot name.
