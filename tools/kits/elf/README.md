# Elf building kit (Dawn Elf look)

Modular pieces for TenebrisUE, made with a script so they can be regenerated and tweaked.

Regenerate: `blender -b -P tools/kits/elf/elf_kit.py -- <fbx dir> <render dir>`
(or `pip install bpy` and `python elf_kit.py <fbx dir> <render dir>`; add `norender` as a third argument to skip the preview).

- `fbx/` one FBX per piece, plus `PIECES.md` with each piece's size.
- `preview/elf_kit_sheet.png` the contact sheet.

Rules every piece follows:
- 1 unit = 1 cm. Grid is 400. Walls are 400 wide x 400 high and tower levels stack every 400.
- Pivot at ground. Walls run along +X from the pivot (x 0..400), centred on Y, inside is +Y. Towers, columns, houses, clutter are centred on the pivot.
- One separate mesh per piece, so each can be moved on its own in the editor. Shells, floors and roofs are separate pieces.
- Each FBX also carries UCX_ collision hulls (boxes around the solid parts, open at doors, windows and gates).
- Quality bar matches the human kit: every stone, beam and roof tile is its own bevelled, lumpy, chipped solid; arches are real wedge stones; roofs are laid with leaf-shaped tiles. Walls are around 40k faces, house shells 280k to 340k, so use Nanite. `PIECES.md` lists faces per piece.
- Roof tile tips overhang the eave a little, so roofs measure about 20 cm wider than their nominal size.
- Six material slots, always in this order: M_Elf_Wall, M_Elf_Roof, M_Elf_Timber, M_Elf_Metal, M_Elf_Foliage, M_Elf_Banner. Colours in the FBX are placeholders; use Unreal materials with Custom Primitive Data (walls 0-2, roof 3-5, timber 6-8).
- Box UVs are projected at 200 cm per tile.


## v3 (2026-12-15)
Redesigned after feedback: tall cylindrical marble drums (towers R=200, pods R=400, halls oval 600x400) woven with bark roots and vines, living-tree trunk pieces (Trunk_Base/Mid/Crown, stack every 400), spiral stairs, leaf-tile domes. 36 pieces, same 400 grid, ground pivots, UCX hulls, six material slots (Wall, Roof, Timber, Metal, Foliage, Banner). Meshes are dense (up to ~200k tris): import with Nanite on. Pieces renamed or new vs v2: see fbx/PIECES.md.

## v4 (2026-12-15)
Trees made more prevalent: much thicker bark roots (two counter-spirals) wrapping towers and pods, big limbs with leaf crowns on trunks, and new Roof_Canopy_800x800 / 1200x800 living roofs (branches and leaves over the house). 38 pieces.

## v5 (2026-12-15)
Grown-from-tree look (Gabe reference): `grown_wall()` covers towers and houses with flowing bark strands that part around each opening; nested grown rib arches frame pointed windows (marble tracery, window boxes with leaves and blooms); planked doors; twisted rope band under roofs; slate roofs with moss. Towers keep a marble core showing between strands; houses are pale living wood. Close-up camera: ELF_FOCUS=<name> ELF_FZ ELF_FSCALE.

## v6 (2026-12-15)
Arches, tree pillars, elegance: `braid()` twists strands into living pillars and arches. New: Tree_Pillar (400), Tree_Pillar_Tall (800), Tree_Pillar_Vault (top fans into 4 ribs that meet neighbours placed 400 apart), Grown_Arch_400 / Grown_Arch_800 (sit on two pillars; pivot on the spring line, feet at +-span/2), Grown_Gate (800 wide, ~1200 tall), Tower_Spire. Doors get pillar-and-arch portals; roofs are steeper and taller, roof ribs are wood.

## v7 (2026-12-15)
Balconies and more grown pieces: Balcony_Grown_400 (pivot on the wall face at deck top, deck toward -y, root brackets below), Balcony_Grown_Round (half-round bay), Balcony_Grown_Tower (wraps a quarter of a tower drum, pivot = tower centre at deck height), Railing_Grown_400, Walkway_Grown_400, Bridge_Grown_800, Stairs_Grown_Spiral (stacks every 400), Wall_Grown_Straight/Window/Door (400x400x40, strands both faces).

## v8 (2026-12-15)
Closer to the reference photo: Gable_Wall_400 (gable end, apex 920, tall gothic window with lattice, rose and glass), Wall_Grown_BigWindow, Roof_Gable_400 (steep slate wing, tiles every 400, pivot = wall top), Dormer, Trunk_Platform (trunk flaring into a round floor at 800 so a house shell stacks on Trunk_Base + Platform), Knot_Window (stick-on round window), Ivy_Drape. New 7th material slot M_Elf_Glass (warm windows). Every grown-wall opening now has a strand bundle rising from the ground as pillars round the arch.

## v9 (2026-12-15)
Gable_Wall_Door_400 (entrance, sunburst door head, knot window above), Gable_Wall_800 + Roof_Gable_800 (great hall, apex 1300), Wall_Grown_Knot, Stairs_Grown_200 (Stairs_Narrow footprint), Floor_Grown_400, Arbor_400, and grown clutter: Lamp_Grown (glass seed-pod), Bench_Grown, Planter_Grown, Banner_Grown.

## v10 (2026-12-15)
Wall styles: Wall_Grown_Woven (wattle), Wall_Grown_Lattice (open trellis), Wall_Grown_Marble (ashlar in wood frames), Wall_Grown_Arcade (walk-through), Wall_Grown_Roots. Shading: every mesh carries a vertex colour "Shade" (exported to FBX): R = crevice light (multiply), G = worn convex edges (lighten), B = moss/grime mask (blend moss). Preview materials use it plus AO; M_Elf_Glass glows.

## v11 (2026-12-15)
- Tree trunks rebuilt: Trunk_Base/Mid/Crown and Trunk_Platform are now twisted bundles of strands (strand_trunk) with flared bases.
- ground_roots(): roots leave the trunk, bend down, run along the ground with side roots and sink into the soil (no more cut stump ends).
- Roots slimmer where they leave the trunk; trunk strands start below the soil so no cut ends show. Tower_Base roots sink below ground; house-pod roots taper out along the floor.

## v12 (2026-12-16): hollow trees
- SM_Elf_Hollow_Tree_Base/Mid/Door/Platform/Crown/Branch_Deck. 800 across (R=400, wall 70) = House_Small_Shell footprint, so the shell, Floor_800x800 and 800x800 roofs stack straight on top; towers (R=200) fit inside.
- Inside: plank floor at each 400 top with a 175 stair well for Stairs_Grown_Spiral. Base has a ground floor, big doorway with portal, and spreading roots.
- Platform: flares into a 700-radius deck at +400 (fits House_Hall_Shell). Branch_Deck: pivot at trunk centre, a limb carrying a 420-radius deck centred 880 out on +X, top at +400; turn it round the trunk.
- Door: doorway at floor level to step out onto walkways/bridges/Branch_Deck.

## v13 (2026-12-16): bigger trees, roofs on top
- Hollow_Tree_Hall_Base/Mid/Door: oval 1200x800 hollow trees = House_Hall_Shell plan; the hall shell, Floor_1200x800 and 1200x800 roofs stack on top.
- Giant_Tree_Base/Mid/Door (R=800, 1600 across): the tree is the house. Plank floor per level with a stair well, six slim tree pillars inside branching under the ceiling, tall windows with planters, grand doorway; Door level has a grown balcony.
- Crowns removed (Gabe: tree tops should be roofs). New Roof_Swept_1600 and Roof_LeafGable_1600 for the giant tree; the 800 and 1200 roofs cap the other trees.
- Roots and strands kept clear of front doorways (hollow trees, Tower_Base, house pods).

## v14 (2026-12-16): living marble trees, high arches
- All tree pieces (Trunk_*, Trunk_Platform, Hollow_Tree_*, Giant_Tree_*) are now living marble: grown strands use slot 0 (M_Elf_Wall, marble) instead of timber; floors and doors stay wood; leafy shoots break out of the marble. Code: Piece.marble / Piece.marble_all remap TIM to WALL in tube/wedge/box.
- New: Nave_High_800 (pillars branch into a pointed vault; line up along Y), Arcade_High_400 (800 tall open bay with marble band on top), Pavilion_Round (R=400, 8 pillars, 800 tall; 800 roofs go at +400), Grand_Arch_800 (apex ~1500), Wall_High_Window (400x800 tracery window).

## v15 (2026-12-16): elegant roofs, all living marble, new shapes
- Roofs: Swept = slender bell spire with up-curled eaves; LeafGable = ogee petal spire with 8 lobes; marble ribs, tall gold finials, blue-green slate preview. Tower_Spire and Tower_Top reshaped to match. Code: roof_shape()/roof_body().
- Living marble is now the default for every piece (Piece.marble/marble_all); doors, floors, planters and plank decks stay wood (box(..., wood=True), block()).
- New shapes: Spire_Tower (swelling tower, ring balcony at 800, spire to ~2300), Pod_House (teardrop pod on a twisted stem, door/landing at +420), Crescent_Wing_45 (45 deg of a R=1000 ring, 800 high; pivot at ring centre, 8 copies close a courtyard). Helpers: lathe_house(), Arc.

## v16 (2026-12-16): six-pointed star buildings
- Star_Hall_Base/Mid (tips at R=600, 12 m point to point), Star_Tower_Base/Mid (R=320), Roof_Star_1200 / Roof_Star_640 (six ridged points sweeping into a needle). Tips at 0,60,... deg; a notch faces -Y; doorway in a front face. Stack every 400; wood floor at each top.
- Helpers: PolyLoop (any polygon plan with the Loop interface, corners rounded), star_pts(), poly_slab(), star roof via a star-shaped scale on dome_surface. hull_ring(n=).

## v17: clear, centred doors and windows
- Grown-wall strands take their side from where the strand starts, so none jump across a door or window (the old bars are gone).
- No tree-pillar portals in front of doors; the curl above an opening is only drawn when the wall has room for it.
- On star buildings every door and window sits centred between two corners.
- Same 105 pieces and names as v16.

## v18: star door bay
- Star_Hall_Base and Star_Tower_Base get an entrance bay that fills the front notch: a straight front face in line with the two front points, with the door centred on it (faces -Y).
- A steep slate hood with a marble gable, trefoil light, braided ridge and gold finial covers the bay.
- Mid pieces and roofs are unchanged; same 105 pieces and names.

## v20: Grove set (exteriors in the interior kit's style)
Gabe: less circular, base the buildings on the elf interior kit's roofing and shapes; sculpted, not code-looking;
no visible difference between levels; better marble. New script `elf_grove.py` (needs `elf_interior.py` from PR 26 at
tools/kits/interiors/elf/, not committed here). 15 pieces in `grove/fbx/`, showcase in `grove/preview/`:
- Grove_Wall_Plain / Window / Window_Grand / Window_Pair / Door / Door_Grand / Arcade: 400 x 400 x 44, outside -Y.
  Sculpted: strands and core melted into one surface (voxel remesh + smoothing + decimate), strands placed by index
  and cut flat top and bottom so stacked walls join without a seam; no level ropes. Interior kit tracery and frames.
- Grove_Pillar_Base / Mid / Branch / Branch_Base: branch pillars on the 400 grid corners; Branch grows into the vault.
- Grove_Roof_Web_400: the interior web vault as a glass roof. Grove_Gable_Web_400 fills the vault's edge arch over an
  outer wall (with a braided cornice). Grove_Spire_Web_400: lattice glass spire for a tower bay.
- Shared material preview: veined, slightly translucent marble; clear pale glass.
- v21: no branch sprouts (Gabe): pillars end in a clean capital under the roof's own ribs, no twigs or outward
  branches, no leaf tufts on the roof, no curls on the spire, no sprout above doors.
- v22: gable strands part round the window on their own side and never cross it (Gabe); new
  Grove_Gable_Web_400_Vesica with a tall pointed-oval window for variety. 15 pieces in all (7 walls, 4 pillars, roof, 2 gables, spire).
- v23 (Gabe: "do the optional step"): pieces for buildings of several storeys, 24 in all.
  Grove_Floor_400 (marble flags, braided ribs under; top z 0, set at z 400), Grove_Floor_Stairwell_400 (200 x 300
  opening, railing on three sides, +y open), Grove_Stairs_Straight (rise 400, run 600, 200 wide, along +y; place it at
  bay centre y - 450 to land in the stairwell), Grove_Stairs_Spiral (fits one bay), Grove_Balcony_400 (outside, -y,
  deck at floor level), Grove_Wall_Door_Balcony, Grove_Wall_Plain_200 / Window_200 (half-width), Grove_Railing_400.
  Railings have marble knobs, no leaf buds. Stack: Pillar_Base below, Pillar_Branch on the top storey.
  Showcase: ELF_SHOW=tall renders the two-storey house (grove/preview/elf_grove_tall.png).
