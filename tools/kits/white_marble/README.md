# White marble kit (TenebrisUE)

Radiant, majestic white marble architecture: ashlar walls with gilded trim, arcades and a triumphal arch, fluted Corinthian columns,
a carved entablature and pediment, ribbed gilded domes, square towers with spires, grand stairs of five kinds, and matching
multi-level interiors (checker and medallion floors, coffered ceilings, groin vaults, panelled walls with niches and doors, a gallery
balcony, throne, fountain, chandelier). Built with pip `bpy` in the cloud, no GUI.

Kept apart from the elf kit on purpose: the elves are living trees woven with marble; this kit is pure cut stone, symmetrical and monumental.

Rebuild: `python build.py <fbx dir> [name filter ...]` (writes `<fbx dir>/<group>/<name>.fbx`, UCX_ collision inside each file).
Previews: `python preview_hero.py exterior|interior out.jpg`, `python test2.py <piece,piece,...> out.jpg`.
FBX (about 300 MB, not in git): `/mnt/project-files/white-marble/fbx/<group>/`.

## Grid and orientation
1 BU = 1 m. Bay 4 m wide, storey 5 m, exterior wall 0.6 m thick, interior wall 0.5 m. Pivot at the middle of the foot (floors: top at z = 0).
Walls run along X. The OUTSIDE is -y, the room side +y. Next bay: 4 m along x. Next storey: 5 m up. Every wall bay carries its own plinth
(bottom 0.55 m) and string course (top 0.55 m, dentils and a gold line), so a stack of bays reads as a storeyed facade with no extra pieces.
Joints sit on every bay edge, so two bays butt flush and the groove closes (half a groove on each side).
Columns, entablature and pediment: column top at z = 5, entablature (1.66 m) sits at z = 5, a pediment at z = 6.66. Columns every 4 m
carry one 4 m entablature each; the 12 m pediment covers three.
Domes: drum (8 m or 12 m across, 5 m tall) -> cap -> lantern on top. Towers: square 4 x 4 m, 5 m a storey (base with door, mid, belfry), then spire.
A vault bay must neighbour another vault bay or a wall (its side arches are open); coffered ceiling bays are flat and stand alone.

## Material slots (Unreal swaps by slot name)
`M_WhiteMarble_Wall, Floor, Column, Trim, Inlay, Gold, Glass, Bronze, Fabric`
Use Gabe's own white marble (Fab marble, `MI_Elf_Wall` white marble) on Wall/Column/Trim/Floor; Inlay is dark marble; Gold is a real metal.
The preview shaders in the FBX are stand-ins only (procedural veins), they are not meant to ship.
Vertex colour `Col`: R grime and cavity, G worn convex edges, B ambient occlusion, A random per part. Use R/G/B in the Unreal master material.
UVs: world metres projected on the dominant axis of each face (1.0 = 1 m); use world-aligned marble textures.

## How it was built (the Uron/orc methods, applied to stone)
- **Tight-jointed ashlar, not grey-box.** Every wall is a displaced grid: running-bond joints that differ course to course, V-shaped
  chamfered joint grooves, a small random offset per block, and the plinth, cove, dentil and cornice profile sampled right into the
  surface. Sample lines are packed 3 mm around every joint and 12 mm in mouldings, so the grooves are real geometry.
- **Openings are cut by a signed-distance outline**, the rim vertices are snapped onto the exact arch, and the reveal is closed.
  Architraves, a gold bead and a carved keystone are swept along the same outline. Windows have glass and gold glazing bars.
- **Carved relief from height maps** (`hmap.py`, from the orc interior kit): scroll panels, a rosette roundel with petals, the gold
  sunburst in the pediment, the carved frieze of the entablature, the throne back.
- **Columns are lathes with the carving in the radius function**: 24 fluted channels with arrises and entasis, a bell capital with two rows
  of acanthus leaves, corner volutes, a base with scotia and torus. The spiral column twists its flutes.
- Domes are lathes with 16 or 24 raised ribs and gold ribs along each; groin vaults are the maximum of two barrel vaults.
- Every piece: normals recalculated outward, quads kept, ngons triangulated, UVs on every face, hard edges marked, collision as separate convex `UCX_` hulls.

## Pieces (56)
walls: Plain, Door, Window, Window Tall, Arcade, Relief (rosette roundel and two scroll panels), Grand Arch 8 m x 10 m, Corner Pier
base: Stylobate steps 4 m, Stylobate corner
columns: Corinthian 5 m, Spiral 5 m, Pilaster 5 m, Entablature 4 m, Pediment 8 m and 12 m
roof: Balustrade 4 m, Parapet roof 4 x 4, Roof slab 4 x 4
stairs: Grand 8 m wide (2.5 m rise), 4 m wide (2.5 m and 5 m rise), Switchback (full storey), Spiral 5 m, Curved sweep
domes: Drum 8 m and 12 m, Cap 8 m and 12 m, Lantern
towers: Base with door, Mid, Belfry, Spire
floors: Tile, Checker, Medallion, Slab with stair opening
ceilings: Coffered, Groin vault (plain, edge and corner bays with tympanum)
interior walls: Panelled, Door, Niche, Gallery balcony
furnishings: Gilded door pair with fanlight, Pedestal, Urn, Candelabra, Chandelier, Bench, Throne, Tiered fountain, Round dais, Obelisk

## Known weak spots
- Heavy: wall bays 110k to 650k vertices, drums and towers up to 500k. Import with Nanite on.
- The marble is a stand-in; real quality depends on Gabe's Fab marble and the master material (use the vertex colour).
- Corinthian volutes and leaves are low relief, not undercut. The pediment's raking cornice meets at the apex with a small overlap.
- Switchback and spiral stairs have simplified collision (hulls per flight and per step). Stair rails are collision-free.
- Corner treatment of tower walls uses small corner blocks, not a full mitred cornice.

## Olympus set (added after Gabe: "more of an Olympus vibe")
Colossal Greek-temple architecture on an 8 m bay, open colonnades, no towers or spires (`pieces_olympus.py`, group `olympus`):
Doric column 8 m (20 sharp flutes, echinus), Ionic column 8 m (volutes, egg-and-dart), Doric entablature 8 m (triglyphs, gold-disc metopes),
Pediment 24 m, Stylobate 8 m (five steps, 2 m), Colossal stairs 16 m wide, Terrace 8 x 8 (stack for height), plain Cella wall 8 x 8 m, Tholos (round
temple, 12 columns, gold-ribbed cone roof), Gold brazier. Column top z = 8, entablature at z = 8 (2.4 m), pediment above it.
Preview: `python preview_hero.py olympus out.jpg`. Weak: Ionic volutes are simple tubes; stylobate corners and terrace sides are not mitred; cella wall is 870k vertices.
