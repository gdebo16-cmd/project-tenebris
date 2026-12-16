# Elf interior kit

Themed modular interiors for the elf style (buildings grown from trees). Built with `pip install bpy`:

    python elf_interior.py <fbx dir> <render dir>      # all pieces, FBX with UCX hulls, preview sheets and a room picture
    ELF_ONLY=Wall_Window,Bed python elf_interior.py <fbx dir> <render dir>   # a few pieces
    ELF_ROOM=1 python elf_interior.py <fbx dir> <render dir>                  # only the room picture

It reuses the exterior elf kit (`tools/kits/elf/elf_kit.py`: strands, braids, tubes, pointed arches, tracery), same
400 grid, same baked vertex colour "Shade" (R crevice, G edge wear, B moss/grime).

## Pieces (40)
- Walls, 400 x 400, 36 thick, centred on x, room side = +Y: Straight, Window, Door, BigWindow (tall tracery + window seat),
  Niche, Bookshelf, Partition_Straight / Partition_Door (both faces), Corner_Post.
- Trunk linings for the giant hollow trees (SM_Elf_Hollow_Tree_Base / Door / Mid): curved inner bark wall, ribs round the
  same openings, inner radius 365. If the trunks grow, run with `ELF_TRUNK_R=<new inner radius>`. Trunk_Ceiling_Dome caps one.
- Floors (top at z=0): Plank, Marble. Ceilings (pivot at the underside): Beams, Vault (groined, ribbed).
- Stairs_Straight_200, Balustrade_400, Door_Leaf (hinge pivot), Archway_Free.
- Furniture: Table_Long, Table_Round, Chair, Armchair, Daybed, Stool, Bed, Chest, Wardrobe, Rug_Round, Brazier.
- Lamps: Chandelier_Ring, Lamp_Hanging, Sconce, Lamp_Floor, Banner_Hanging. Planters: Planter_Hanging, Planter_Floor_Large, Vine_Curtain.
- Pairs with the exterior kit's Tree_Pillar_Vault (pillars flaring into roots, ribs that meet the Ceiling_Vault bays).

Walls run along X. Material slots, in order: M_ElfInt_Wall, M_ElfInt_Floor, M_ElfInt_Timber, M_ElfInt_Metal,
M_ElfInt_Foliage, M_ElfInt_Fabric, M_ElfInt_Glow. The materials in the FBX are procedural preview stand-ins.
Meshes are heavy sculpted shells (walls 10-50k triangles): import with Nanite.

Needs `tools/kits/elf/elf_kit.py` (the exterior kit, branch `claude/project-thread-jwr2tx`, draft PR 21, v12 or later) next to it:
the script adds `../../elf` to its import path.
