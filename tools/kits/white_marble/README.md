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
Preview: `python preview_hero.py olympus out.jpg`. Ionic column now has real rolled volutes (log-spiral band, channelled faces, gold eyes);
Stylobate_Corner_Out / Stylobate_Corner_In turn the five steps on a true mitre; the Terrace's moulded edge is mitred all round. Cella wall is 870k vertices.

## Olympus castle: citadel (`pieces_citadel.py`, group `citadel`)
Greek fortification (drafted-margin, pillow-faced isodomic blocks) on the 8 m bay. Curtain wall 3 m thick, wall-walk at z = 10, merlons with gabled
caps on the outside (-y), low parapet inside. Every corner is a true mitre (`greek.run_wall` logic: each leg's outside face runs to the outer arris,
its inside face stops at the inner one; coursing continues round the corner with alternating quoins).
- Wall_8m; Wall_Corner_Out / Wall_Corner_In (pivot = crossing of the centre lines, legs 4 m, so the next wall is 8 m away); Wall_Stair_16m (40-step
  stair up the inside face to the wall-walk).
- Gate_16m (5 x 7.5 m arched passage, voussoirs, keystone, carved Greek-key frieze), Gate_Doors_Bronze, Gate_Portico_16m (Doric temple front with
  pediment, put at the gate's pivot).
- Square towers 8 x 8 m centred on the wall line: Tower_Base_10m (door on the inside) + Tower_Chamber_6m (doors onto both wall-walks, arched windows)
  + Tower_Roof_Gable (Greek tiled roof, pediments, gold acroteria and antefixes) or Tower_Top_Battlement.

## Olympus castle: palace (`pieces_palace.py`, group `palace`)
Fine ashlar, two 6 m storeys (12 m), walls 1.2 m, Ionic pilasters, gold Greek-key bands. Wall_8m, Wall_Door_8m (bronze leaves), Wall_Loggia_8m (open
upper storey with two Ionic columns and balustrade), Corner_Out (mitred), Cornice_8m and Cornice_Corner (z 12 - 13.8; gold key frieze, dentils),
Roof_Tiled_8m (16 m span, pitch 0.3, eave at z 13.8), Pediment_16m, Propylon_16m (Ionic porch, real volutes).
Preview (castle + palace): `python preview_hero.py citadel out.jpg` (CAM env var = "x,y,z;tx,ty,tz;lens").

## Olympus interiors (`pieces_olyint.py`, group `olympus_int`)
8 m bay, 6 m storeys, decorated face -y. Wall_8m, Wall_Door_8m, Wall_Niche_8m (shell half-dome); floors 8 x 8 (slabs, Greek-key inlay border,
sunburst medallion); Ceiling_Coffered_8x8 (16 deep coffers, gold stars); multi-level: Colonnade_TwoTier_8m (Doric below, gallery at z 6, Ionic above,
entablature to z 12), Gallery_Deck_8x4, Floor_Opening_Round_8x8. Unique stairs (all 6 m rise): Imperial (one flight splits into two return flights),
Horseshoe (two curved flights meeting at the back), Helix_Open (no centre post, floating soffit, gold rails), Arched_Flight (straight flight on a
bridge with two arched passages). Furniture: Throne_Olympian, Pedestal_Colossal_3m, Altar_Hearth_Round, Kline_Gold, Lampstand_Gold.
Preview: `python preview_hero.py olyint out.jpg`.

Weak spots of the castle/interior sets: heavy (fortress and palace walls 170k - 620k vertices; Nanite), marble is still the stand-in shader,
the tiled roofs are height fields (cover tiles are not separate pieces), throne carving is shallow, stair collision is hulls per few steps.

## Round 2 (`pieces_round2.py`, same groups), after Gabe: "Perfect. Expand on it"
Citadel (`citadel`): Wall_4m (half bay), Wall_Postern_8m (side door, bronze leaf), Tower_Gatehouse_10m (3.6 m passage straight through the tower,
voussoirs both faces, key frieze), Tower_Stair_10m (square-newel stair inside the tower: 8 flights with corner landings, two turns to the deck,
balustraded deck opening), Tower_Top_Pavilion (eight Ionic columns, balustrade, key entablature, tiled pyramid roof, gold finial; sits at z 16),
Bridge_Arch_16m (deck z 0, 14 m arch springing at z -8, half piers to z -14; two end to end make a full pier), Banner_Gold (8 m pole, swallow-tail
banner, gold border and sun; fabric slot).
Palace (`palace`): Corner_In + Cornice_Corner_In (mitred re-entrant corner, legs 4 m along -y and +x, outside faces +x and -y), Wall_Balcony_8m
(glazed upper door, balcony on two scrolled consoles), Stoa_8m (courtyard colonnade bay: Ionic column on the pivot, coffered ceiling, lean-to tiled
roof back to a wall at y = 5), Roof_Terrace_8m (flat paved roof over the 16 m span, balustrades and urns on the cornices), Approach_Stair_16m
(10 m wide, rises 2.4 m = two Olympus terraces, sloping cheeks, pedestals with gold fire bowls).
Interiors (`olympus_int`): Wall_Window_8m, Archway_8m (4 m round arch, walk-through), Ceiling_Oculus_8x8 (4 m open oculus), Pool_8x8 (sunken
impluvium, water on the glass slot, steps, key border, fountain), Throne_Canopy (baldachin over the throne dais: four Ionic columns, sagging
cloth, scalloped valances with gold fringe), Balcony_Overlook (half-round balcony on a corbel for the gallery front), Stairs_Cantilever_6m (floating
treads out of a wall, gold rods and rail), Table_Banquet_6m, Drape_Swag_8m (swag and tails between two columns, gold rod and tassels).
Previews: `python preview_hero.py citadel2|palace2|olyint2 out.jpg`.

## Showcase models: castle and town (Olympus)

Both are laid out from the exported FBX of this kit and the Olympus city set (`/mnt/project-files/olympus-city/fbx/`);
every piece stays separate and no kit file changes. Each writes a layout file (mesh, FBX path, Blender and Unreal
transforms, tags, plus "terrain" boxes the model stands on) so it can be rebuilt as an Unreal level.

    python model_palace_castle.py <outdir> complete cutaway throne hall dusk   # olympus_castle_layout.json
    python model_split.py  <outdir> complete sea peristyle cutaway   # olympus_stronghold_layout.json
    python model_castle.py <outdir> complete cutaway inside   # olympus_citadel_layout.json
    python model_town.py  <outdir> aerial agora hero          # olympus_town_layout.json
    # SAMPLES=32 RES=1600x900 for the previews; CAM_<SHOT>="x,y,z;tx,ty,tz;lens" overrides a camera

- **Castle model** (`model_palace_castle.py`, about 1,080 pieces). Gabe's definition: a castle is ONE massive joined
  building with halls, staircases, throne room, great hall, chapel, dungeon and a courtyard, not buildings inside walls.
  Built on the plan of the **Palace of Knossos** (Crete): one building of several storeys wrapped round an enclosed
  central court (48 x 32 m), 112 x 96 m outside, all on a 6 m podium. Two rings of 16 m deep halls: ring A outside
  (tiled roofs), ring B round the court (flat roof terraces). Main floor z 6, upper floor z 12, cornice z 18. Square
  towers at the corners, a gate pair at the south door, one each on the west and north fronts. Rooms: throne room on the
  west of the court as at Knossos (double height, colonnade, throne on a dais under its canopy), great hall in the east
  range (double height, banquet tables, chandeliers), chapel / shrine of Zeus north of the court, grand staircase climbing
  an open light well east of the court (also as at Knossos) to a gallery, a processional corridor from the south porch to
  the court, guard halls, apartments upstairs, bath and kitchen in the north range, and the labyrinth: the podium storey
  under the south ranges is a maze of corridors (generated, seeded) with storerooms of great jars, reached by a helix
  stair that runs dungeon -> main floor -> upper floor. Tags for the cutaway: `cut_roof` (roofs + ceilings), `cut_front`
  (south facade, podium, gate towers, porch), `cut_deep` (south ranges west half, both storeys: shows the labyrinth),
  `cut_upper` (south ranges east half, upper storey). Deviations: Knossos had no towers and flat roofs throughout; towers
  and tiled outer roofs make it read as a castle.
- **Stronghold model** (`model_split.py`, about 1,000 pieces, `olympus_stronghold_*`; was the castle model) is built on a real example, **Diocletian's Palace at Split**:
  the walled rectangle (216 x 176 m) with square towers at the corners, beside the gates and between them; the Golden
  (north), Silver (east) and Iron (west) gates; the colonnaded cardo and decumanus; barracks ranges round drill yards in the north half (military, unlike the town's houses);
  the peristyle with arcades on Corinthian columns, the protyron with its arched pediment, the vestibule; the
  octagonal mausoleum in its precinct (east) and the Temple of Jupiter with two round temples (west); the imperial
  apartments along the sea front behind the arcaded sea gallery with three loggias. The cutaway hides the pieces
  tagged `cut_*` (middle of the sea gallery, the apartments' front wall, roofs and ceilings) to show the throne hall,
  upper floors and stairs. Deviations from the real palace: no domes or pavilion tower tops (Gabe: no Taj Mahal look),
  so the vestibule, round temples and dining hall have Greek tiled roofs; all towers square (the real gate towers were
  octagonal); walls are the kit's 13 m curtain (real 17-20 m).
  New pieces for it (`pieces_split.py`): Citadel_Wall_Sea_Gallery_8m, Citadel_Wall_Sea_Loggia_8m,
  Palace_Arcade_Corinthian_8m, Palace_Arcade_Column_End, Palace_Protyron_16m, Palace_Vestibule_Rotunda_16m,
  Palace_Mausoleum_Octagon, Palace_Temple_Prostyle, Olympus_Tholos_Doric (Greek round temple, tiled cone roof).
- `model_castle.py` is the first, simpler citadel model (`olympus_citadel_*`); `palace()` there is reused by the castle.
- **Town** (`model_town.py`, about 1,350 pieces) follows the plan of Priene: a Hippodamian grid of 24 m blocks and 8 m
  streets, terraces 2 m apart with stairs on every N-S street, the agora with stoas on three sides, the Sacred Stoa on the
  terrace above it, the Temple of Athena (peripteral Doric) to the north-west, the council hall to the north-east, a
  gymnasium in the south, courtyard houses, two-storey houses and shop/tenement blocks, town walls with square towers and
  a south gate, and a Greek acropolis on the cliff above (after Athens): a three-flight stair cut into the rock on the
  line of the avenue, the Propylaea, a small temple on the bastion, a colossal Athena, a Parthenon-style Doric temple
  (`greek_temple(bays=5)`), a second temple and a stoa inside square-towered walls. The hero shot is at dusk, eye level
  up the lamp-lit avenue to the acropolis (`model_common.dusk()`: preview lighting only).
- Previews: `preview/olympus_castle_{complete,cutaway,throne,hall,dusk}.jpg`, `preview/olympus_stronghold_{complete,sea,peristyle,cutaway}.jpg`, `preview/olympus_town_{hero,aerial,agora}.jpg`.
