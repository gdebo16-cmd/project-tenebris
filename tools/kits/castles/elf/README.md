# Elf castle set (TenebrisUE)

Modular castle for the elf style: buildings **grown from living marble trees**. Two kits built with `pip install bpy numpy pillow`
(Blender 5.3 as a Python module), no hand-placed art:

- `elf_castle.py`: exterior (`SM_ElfCastle_*`), slots `M_Elf_Wall, Roof, Timber, Metal, Foliage, Banner, Glass` (same as the elf exterior kit, `MI_Elf_*`).
- `elf_castle_int.py`: interior (`SM_ElfCastleInt_*`), slots `M_ElfCastleInt_Wall, Floor, Timber, Metal, Foliage, Fabric, Glow`.
- `common.py`: shared helpers (living marble trunks, carved relief, preview scenes). `hmap.py`: height maps from the orc interior kit (PR 25).

Needs the elf exterior kit (`tools/kits/elf/elf_kit.py`, draft PR 21) and the elf interior kit (`tools/kits/interiors/elf/elf_interior.py`, draft PR 26)
checked out next to it; they are imported, not copied.

```
python elf_castle.py     <fbx dir> <render dir>          # sheet preview too; add `norender` to skip
python elf_castle_int.py <fbx dir> <render dir>
CASTLE_SCENE=1 python elf_castle.py x r                  # the assembled gatehouse picture (no export)
CASTLE_SCENE=1 python elf_castle_int.py x r              # the assembled throne hall picture
CASTLE_ONLY=Gate,Tower python elf_castle.py ...          # build only pieces whose name contains these
```

FBX output (not in git): `/mnt/project-files/castles/elf/exterior/` and `/interior/`, each with `PIECES.md` (size, faces, hulls per piece).

## Grid and pivots (1 unit = 1 cm, grid 400)
Exterior: curtain walls 400 x 800 (two storeys), 140 thick, pivot at the left foot (x 0..400), outside -y, inside +y. Wall-walk (`Wall_Walk_400`) pivots on
the wall top (z 800). `Stairs_Wall_800` climbs 400 along the inside; stack two (second at x 800, z 400) to reach the walk.
Round towers R 300 stack every 400 (Door/Base, Mid, then Top, Belvedere or Spire); the six marble trees on each tower share one strand pattern so they continue level to level.
Gate arch 800 x 400 x 800, centred (the wall-walk goes on top: `Gate_Walk_800x400`). Palace walls 800 x 1200 (left pivot), arcade bays 800 (left pivot at a pillar),
pillars on an 800 grid (the vault pillar's ribs meet at 400), flying buttress pivots on the wall's centre line. Marble tree: Base, Mid (stack, repeat), Crown.
Interior: hall walls 800 high (room side +y, centred), pillars on the 800 grid with shaft top at z 800, `Vault_Bay_800` pivots on the spring line,
gallery floors (top at z = 0, set at z 400), three staircases: `Stairs_Grand_Straight_400` (rise 400 over 800), `Stairs_Spiral_Tree` (round a living marble trunk, climbs 400 per turn, stacks),
`Stairs_Sweep_Curved_180` (half-circle sweep, climbs 400). Hanging pieces (chandelier, banner) have the pivot at the ceiling.

## What makes it sculpted, not grey-box
Hand-laid ashlar (every stone its own bevelled, lumpy, chipped solid), voussoirs round every opening, carved knotwork and leaf-scroll relief pushed from height maps
(`hmap.py`, orc interior method) on plinths, friezes, the arch tympana and the dais, sculpted seamless marble paving (periodic Voronoi: tilted slabs, deep joints, tiles butt flush),
and living marble trees: twisted marble strands with spreading roots, sprigs and leaves.

## Export checks
`finalize_meshes()` recalculates normals outward on every mesh and asserts UVs exist before export. Each FBX carries `UCX_` collision hulls and the baked vertex colour `Shade`
(R crevice light, G edge wear, B moss/dust). Preview materials are stand-ins: Unreal swaps by slot name.

## Update 2026-12-16 (v15 style pass)
- Tree crowns are now v15 petal-spire roofs on a short marble drum (no branch crowns); tower spires are the v15 bell spire / petal spire with gold finials.
- Six-pointed star towers (Gabe: "still all cylinders"): `Tower_Star_Door/Base/Mid/Top/Spire` (plan R 360 / 205, 12 faces, marble tree at every point, six-lobed spire). Stack every 400 like the round ones.
- Vault bay: each pillar capital sends a fan of limbs that fork twice into twigs (branching web) under the marble shell.
- Roots slimmed (root_k 0.34 default, 0.17 on the big trees). Window tracery is two nested layers (`deep_tracery`).
- Nothing brown: timber slots are marble, door leaves marble, the brown royal bed/chest/wardrobe are gone, chamber walls are marble ashlar (`hall_wall` kinds c_*).

- Hexagon towers (Gabe: centred doors, faces curved inward): `Tower_Hex_Door/Base/Mid/Top/Spire`. Six corners R 360, each face hollowed 40 cm over its middle 190 cm, centred pointed door (Door level, faces -y) or lancet window (Mid) on every face, marble tree at each corner, six-lobed spire. Stack every 400. Cornice corbels now only sit on faces that are long enough.

- Star roofs: `Tower_Star_Spire` / `Tower_Hex_Spire` now have a sharp six-pointed star eave (straight point-to-valley edges, upturned points, crisp up the roof) via `star_surface()`.
- Showcase: `showcase_town.py <castle_fbx> <elf_kit_fbx> <out> [test|final|street|layout]` lays the castle set plus the elf kit (PR 21 FBX, unchanged) out as a walled castle with a street, plaza and town; writes `elf_town_layout.json` (piece, location cm, yaw) for rebuilding in Unreal. Pictures in preview/elf_town_*.jpg. Interiors are not visible in this layout.

## Known weak spots
Preview shaders are stand-ins (blotchy marble). Vault is still a shell under the web (not fully open). Palace roof is the plain elf gable roof. Great window glass is flat behind the tracery.
Spiral stair treads are plain wedges. Contact sheets crop wide rows: use the assembled pictures in preview/. Star tower plan is not on the palace/gate pieces (they stay rectangular).
