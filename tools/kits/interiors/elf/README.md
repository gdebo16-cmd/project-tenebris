# Elf interior kit

Themed modular interiors for the elf style (buildings grown from trees). Built with `pip install bpy`:

    python elf_interior.py <fbx dir> <render dir>      # all pieces, FBX with UCX hulls, preview sheets and a room picture
    ELF_ONLY=Wall_Window,Bed python elf_interior.py <fbx dir> <render dir>   # a few pieces
    ELF_ROOM=1 python elf_interior.py <fbx dir> <render dir>                  # only the room picture

It reuses the exterior elf kit (`tools/kits/elf/elf_kit.py`: strands, braids, tubes, pointed arches, tracery), same
400 grid, same baked vertex colour "Shade" (R crevice, G edge wear, B moss/grime).

## Pieces (66)
Architecture is living marble (the Wall slot); floors, planks, furniture and tread inlays use the wood slots.
- Walls, 400 x 400, 36 thick, centred on x, room side = +Y: Straight, Window, Door, BigWindow, Window_Grand (one huge
  tracery window), Window_Pair, Door_Balcony (wide arch to a balcony), Arch_Tall, Arcade, Niche, Bookshelf,
  Partition_Straight / Partition_Door, Corner_Post. Wall_Lunette_400 (200 high band that sits on a wall top and closes
  the half-moon under the vault edge arch, so an exterior roof can go on). Pillar_Branch (free-standing),
  Pillar_Branch_Half (wall line, engaged in the wall joint), Pillar_Branch_Corner (room corner): twisted tree trunks of
  ONE width all the way up (outer radius 40), centred on the grid point in every mode, ending flat at z 400 under a collar.
- Trunk linings (curved inner bark wall, openings match the exterior kit v13): 8 m round (Base/Door/Mid), Hall_ (12 x 8 m
  oval) and Giant_ (16 m). Trunk_Ceiling_Dome and Trunk_Ceiling_Dome_Giant. `ELF_TRUNK_R` rescales the 8 m one.
- Balconies: Balcony_Outer_400 (outside a wall at y = 0, deck to -y, top z = 0), Balcony_Gallery_400 (inside gallery,
  deck top z = 200, on tree pillars).
- Stairs (all with UCX hulls): Stairs_Floating_200 (marble leaf treads on a living spine, the elven signature), Stairs_Straight_200,
  Stairs_Wide_360, Stairs_Half_200 (rise 200), Stairs_Landing_200 (deck at z = 200), Stairs_Turn_L (rise 400, ends at x 600 / y 400),
  Stairs_Spiral (rise 400, radius 160), Floor_Stairwell_400 (upper floor tile with a 200 x 280 opening and railing), Balustrade_400.
- Floors (top at z=0): Plank, Marble, Floor_Stairwell. Ceilings (pivot at the underside): Beams, Vault (groined, ribbed), Vault_Web (open branch web under one continuous glowing glass sheet; same surface as Vault, so pillars fit both).
  Each vault bay carries a quarter capital on every corner (abacus radius 44 plus a fan of strands into the ribs), so
  four bays (two on a wall, one in a corner) form one capital exactly as wide as the pillar under it.
- Door_Leaf (hinge pivot), Archway_Free.
- Furniture: Table_Long, Table_Round, Chair, Armchair, Daybed, Stool, Bed, Chest, Wardrobe, Rug_Round, Brazier.
- Lamps: Chandelier_Ring, Lamp_Hanging, Sconce, Lamp_Floor, Banner_Hanging. Planters: Planter_Hanging, Planter_Floor_Large, Vine_Curtain.

## No overlaps: how the pieces fit
- Walls, floors and vaults are cut flush to their 400 cell, so neighbours butt instead of overlapping. Walls stop at z = 400,
  where the vaults spring. Vault edge ribs sit 12 inside the bay, so two bays side by side show a paired rib.
- Put a pillar on every 400 grid corner under the vaults: Corner in room corners (turn it so +x +y points into the room),
  Half on wall lines (+y into the room), Pillar_Branch in the open. Their roots reach about 110 from the trunk: keep furniture
  outside that.
- Balcony_Outer starts at the wall's outer face (y = -18); Balcony_Gallery_400 is 300 long and starts 40 off the wall, so it
  fits between two wall pillars.
- `ELF_ROOM=1 ELF_CHECK=1 python elf_interior.py <fbx dir> <render dir>` lays out the sample room and prints every pair of
  pieces whose meshes cut into each other (resting contacts and flush joints are ignored). Only the two room corners remain,
  where the corner pillar covers the wall joint.

## Roofs (exterior kit, PR 21)
The vaults rise about 200 above the wall top (crown z 600 on a 400 wall). The exterior elf roofs come down to about
z 430-500 just inside the walls, so put straight on a 400 wall the vault crowns poke about 1 m through them. Stack
Wall_Lunette_400 (z 400 to 600) on the walls and place the roof at z 200 (the roof's own +400 lands on the lunette
top). Checked with `ELF_ROOM=1 ELF_CHECK=1 ELF_VIEW=roof ELF_ROOF=<name>`: Swept_800x800, LeafGable_800x800,
Canopy_800x800 and Terrace_800x800 all fit with no clashes.

Export check: closed meshes are recalculated outward, every piece has UVs (`fix_normals_and_uvs()`).
Multi-level rooms: Floor_Stairwell_400 above, stairs from below, Balcony_Gallery along a wall, Balcony_Outer outside.

Walls run along X. Material slots, in order: M_ElfInt_Wall, M_ElfInt_Floor, M_ElfInt_Timber, M_ElfInt_Metal,
M_ElfInt_Foliage, M_ElfInt_Fabric, M_ElfInt_Glow. The materials in the FBX are procedural preview stand-ins.
Meshes are heavy sculpted shells (walls 10-50k triangles): import with Nanite.

Needs `tools/kits/elf/elf_kit.py` (the exterior kit, branch `claude/project-thread-jwr2tx`, draft PR 21, v12 or later) next to it:
the script adds `../../elf` to its import path.
