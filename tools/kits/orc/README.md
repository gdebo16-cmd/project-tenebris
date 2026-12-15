# Orc building kit (TenebrisUE)

Modular pieces, 4 m grid (400 Unreal units), 1 Blender unit = 1 m. Pivot at the footprint centre on the ground
(gate doors: at the hinge line). Every piece is its own mesh/FBX, so each can be placed and moved on its own.

Rebuild: `pip install bpy` then `python tools/kits/orc/orc_kit.py <fbx dir> <render dir>`.

Material slots per mesh (map to material instances; tint with Custom Primitive Data, same layout as the human kit):
`MI_Orc_Stone` (0-2), `MI_Orc_Roof` (3-5), `MI_Orc_Timber` (6-8), `MI_Orc_Hide`, `MI_Orc_Iron`.
Primitive data is set in Unreal, not in the FBX. UVs are world-aligned (1 UV unit = 1 m) for tiling materials.

Pieces: walls (straight, corner, end, hoarded, gatehouse 8x4, gate doors), stairs (2 m rise) and landing, square
towers (base, door base, mid, top, hip roof), houses (small 8x4, long 12x4, great hall 16x8 shells, plus separate gable
roofs that sit on the wall top at z = 4, hall timber arch, floor slab), clutter (barrel, crate, hide rack, weapon rack,
fire pit, fence, bench, firewood). Wall tops (merlons) reach about 4.05 m; roofs overhang their footprint.
Detail pass (v2, matches the human kit's `block()` helper): bevelled, lumpy, chipped facing stones on a core slab, with a battered footing; hewn timbers with pegs and slight sag; shaped shingle tabs with moss; vertex colour `Col` carries grime near the ground and per-stone variation (multiply it into the material). Noise-mottled preview materials. Meshes are smooth-shaded with a 50 degree sharp angle. Piece names, pivots and grid dimensions are unchanged (footings kick out up to 0.22 m at the base). Heavy (towers about 60k faces, great hall about 230k): intended for Nanite.
Old look: rough ashlar, corbelled arches, heavy timber frames, shingle roofs with gently upswept ridge ends.

## v3 (taller and more individual)
Houses are now two storeys: stone ground floor plus a timber-framed upper storey (plank infill, posts, rails, braces), jettied on the front. Wall heights: small and long houses 6 m, great hall 8 m, curtain wall and gatehouse 6 m, each tower segment 6 m (stack towers every 6 m, not 4). Roofs are steeper (50 deg) with flicked eaves and bigger overhangs. Orc signatures: log ends through the stone, carved horn-crest door posts, shingled door hoods, corbel ring under tower parapets, swept crest beam over the gate and a swept finial on the tower roof. Floor-to-roof positions: roofs sit at z = 6 (houses), 8 (hall), 6 (tower top).

## v4 (traditional orc vibe + boulder masonry)
Masonry is now cyclopean: big irregular boulders in wandering courses with chinking stones wedged in the joints (cooler grey stone). Orc dressing mixed into it: curved bone tusks on door posts, ridge ends, gate crest and tower roofs; sharpened log stakes leaning out below wall and tower parapets; iron-spiked gate doors; hide door hoods, bands and trophy strips; bone spikes at eaves. New material slot `MI_Orc_Bone` (slot 5, after the existing five). Fixed: a buttress that blocked the great hall door.

## v5 (tribal cliff-village timber, from Gabe's ArtStation reference)
Houses: 3 m rock base, two timber-framed tiers above it (8 m tall, hall 10 m), a deep front gallery on posts with pointed timber arches and a criss-cross lattice rail, steep A-frame roofs (56-60 deg) in thatch-like strands, lattice vents and a red-paintable chevron barge board (material slot `hide`) on the gable ends. New pieces: `SM_Orc_Rope_Bridge_8m`, `SM_Orc_Gallery_Walkway_4`, `SM_Orc_Arcade_Bay_4`. Roofs sit at z = 8 (houses) and 10 (hall).

## Hero house test (hero_house.py)
A single close-up house built against the cliff-village reference: lap siding, carved posts with stepped capitals, red tooth friezes, framed double-layer lattice gables with scalloped barge boards, deck with arcade and lattice rail, second roof over the deck. `python hero_house.py <out dir>` renders `hero.png`. Not yet exported to FBX and not yet in the kit; the kit FBX in `fbx/` were not regenerated after the gable-lattice upgrade in `roof_gable`.

## v6 tribal timber kit (tribal_kit.py, FBX in tribal/fbx)
Built from the hero house style, new names (`SM_OrcT_*`) so the earlier orc pieces stay as they are: `House_Small` (7x8, two timber tiers on a rock base), `House_Tall` (three tiers, two decks), `Longhouse` (7x16), `Watch_Tower` (5x5 rock base, two timber tiers, balcony ring, slatted drum, two stacked hip roofs with tusks), modular `Wall_Lap_Blank/Door/Window` (4 m bays, 3 m tall), `Post_Carved_3m`, `Roof_Gable_8x7`. Reuses `gallery_front` (deck + arcade + lattice rail), the rope bridge, walkway and arcade bay from v5. Heavy meshes (130k to 430k faces per house): intended for Nanite. Run `python tribal_kit.py <fbx dir> <render dir>`.

## v7 (tribal defence set, thatch fix)
Added `SM_OrcT_Wall_Straight` (4 m: rock base, timber hoarding tier with lattice slit, thatch lean-to), `SM_OrcT_Wall_Corner`, `SM_OrcT_Gatehouse` (8x4: corbelled rock passage, timber tier with front gallery, A-frame roof, tusks), `SM_OrcT_Bridge_Tower` (4x4, landing deck at z = 4.5 for the rope bridge). Roofs use finer thatch strands and a thatch ridge roll; the Tall house has a porch roof on its upper deck only.

### Tribal v8
Added stairs (`SM_OrcT_Stair_3m2`, `_1m6`), market stall and table, lantern post, banner pole, totem post, well, 4 m fence and bridge pylon. Preview: `tribal/tribal_props_sheet.png`. Colour/texture comes from the Unreal materials; previews use stand-in colours.

### Tribal v9
Rope bridges: `SM_OrcT_Rope_Bridge_8m`, `_12m_Pier`, `_16m` (2.2 m wide, deck top z=0.1, long axis x; snap end to end). Preview: `tribal/tribal_bridges_sheet.png`.
