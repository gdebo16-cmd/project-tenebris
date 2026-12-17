# Uron castle kit (TenebrisUE)

Modular Viking stronghold (wood pass 2026-12-16: stone only as a low footing and the keep's ground storey; towers' upper storeys, walls above 190, stairs and the dais are carved timber) built with pip `bpy` in the cloud: 21 exterior pieces, 37 interior pieces, and 17 village-kit pieces
the castle needs (roofs, palisade, posts). FBX (not in git, about 560 MB): `/mnt/project-files/castles/uron/{exterior,interior,shared_village}/`.
Rebuild: `python castle_kit.py <out> all` then `python castle_preview.py <out> <render dir>` and `python compose_sheet.py ...`.
The village scripts `uron_lib.py`, `uron_sculpt.py`, `uron_shade.py`, `uron_pieces.py` are copied here unchanged (so this folder runs alone).

## Grid
Units cm. Cell 400, storey 300. Pivot = ground centre. Stackable pieces have local z=0 at their own base.
- Curtain wall: centre line y=0, outside -y, wall-walk on the inside (+y). Stone footing to 190, carved timber staves above to 591, plank deck at 600.
- Towers: square 400x400, stack every 300. Base_Door (stone, 0) + Mid (timber, 300) + Mid_Walkdoor(600, doors on the x faces meet the wall-walk) + Hoarding(900) + `tower_roof_400` at +222.
- Gate: Curtain_Gate_400 + Leaf_L at x=-132 + Leaf_R at x=+132; Gatehouse_Chamber_400 at z=600; `tower_roof_400` at z=900.
- Keep (jarl's hall, 800 wide like the village longhouse): Keep_Wall_300 / Window / Door per storey, Corner_Pier per storey, Upper_Jetty at the top, then village roofs at (top - 300).
- Interior: room side of a wall is +y, floor top z=0, storey 300; upper floor and gallery tops at z=300.

## Unique stairs (and the floor piece for each)
Grand carved stair with dragon newels (`Int_Stairs_Grand_300` + `Int_Floor_Stair_Opening_400`), stone spiral (`Int_Stairs_Spiral_Stone_300` + `Int_Floor_Spiral_Opening_400`),
timber switchback with landing (`Int_Stairs_Switchback_300` + `Int_Floor_Switchback_Opening_400`), ladder + `Int_Floor_Hatch_400`, curtain wall stair (800), keep outside stair.
`Int_Gallery_400` and `Int_Gallery_Stair_Gap_400` (balustrade gap where a stair arrives) give the multi-level hall.

## Method
Hand-laid rubble on a solid dark core (no see-through joints), carved plait/scroll relief from height maps, sculpted grain, vertex colour `Col`
(R grime, G worn edges, B AO+cavity, A part random), UCX_ convex collision (ramps for stairs, hollow towers, openings cut in walls),
normals checked per closed part by signed volume, every mesh has UVs. Slots: exterior `MI_Uron_{Wall,Roof,Timber,Stone,Iron,Paint,Cloth}`,
interior `M_UronCastleInt_{Wall,Floor,Timber,Stone,Metal,Paint,Fabric,Glow}` (Glow = embers and flames).

## Weak spots
Heavy (curtain wall 520k tris, tower 450k, stair wall 745k): import with Nanite. Preview shaders are stand-ins. Dragon heads are the village ones (long necks).
Interiors of towers are bare walls (floors and stairs are separate pieces). No roof for the gate chamber other than `tower_roof_400`.

## Model town showcase

`build_village.py <out>` builds the extra village pieces (log/stone walls, awnings, rune stone, totem, dock, longship) into `pieces_village.blend`.
`showcase.py <out> <render_dir>` lays the castle, village, palisade, dock and a cut-away mead hall out in one Blender scene (pieces stay separate; kit files unchanged), renders hero / street / hall shots and writes `uron_town_layout.json` (piece, x, y, z, rot_z; Blender cm, +Y north, rot_z in degrees counter-clockwise). Unreal flips Y and rotation direction, so negate y and rot_z when rebuilding as a level.

### Stronghold cutaway (separate model)
`stronghold.py <out> <render_dir>` assembles ONE complete stronghold from the castle kit (gate, curtain walls with a wall stair, four towers, the jarl's keep with its front wall and near roof slope left off) and fills the keep with the interior kit over three levels: great hall, gallery with grand stair, spiral stair and ladder to the top floor. `SHOTS=hero,cutaway,cutaway2,gate` picks renders. Layout: `uron_stronghold_layout.json` (same format as the town).
Town reference check: ring forts (Trelleborg/Fyrkat: gates on axes, houses in ordered rows) and trading towns (Hedeby, Kaupang, Birka: plots fenced off a street running to the shore, boats and jetties at the water) were compared from memory, not from photos.

### Ring fort (replaces the stronghold cutaway as the castle model)
`ringfort.py <out> <render_dir>` rebuilds the Uron castle model on real Viking-age plans. Trelleborg (National Museum of Denmark / Wikipedia figures): perfect circle 137 m across, 5 m rampart, two wood-paved roads crossing at the centre to four gates on the axes, 16 longhouses in four quarters of four round a yard (29.4 m long). Here: 64-sided rampart (about 1:4 scale, 8150 cm across), four gates, corner towers, two plank-paved roads, two quarters of four houses round a yard, a great hall (Lejre/Borg style, cut open: hearths, aisle posts, high seat, stair to gallery) in place of one quarter, and a Borgund-style stave tower (tiered roofs, steeple on the ridge, dragon heads) in another. Pieces are scaled 0.45-0.8 only for the steeple/lower roofs (layout records `scale`). Not done: the outer bailey, ditch and rampart earthwork, and a photo side-by-side (compared against published dimensions only).

### The castle (one joined building)
`castle_full.py <out> <render_dir>` (`MODE=closed` or `MODE=cut`, `SHOTS=hero,herocut,hall,throne,chapel,chapel2`). Per Gabe's definition a castle is ONE massive building, so this is a quadrangle (massing after Akershus/Bergenhus: ranges joined round a courtyard, corner blocks) standing on a one-storey stone base: great hall with gallery and grand stair (north range), throne room (north-east block), chapel (east range) with a dungeon of cells and a spiral stair beneath it, lodgings with switchback and spiral stairs (west range and south-west block), barracks over the gate (south range), enclosed flagstone courtyard. Stone ground floor, timber jettied upper storeys, shingle roofs with a pyramid over each corner block (kit tower roof scaled 2x). The cutaway removes the south range, the courtyard faces and the near roof slopes. Not done: no photo comparison, no real carved chapel furniture (altar is a table on a dais), dungeon has no bars/chains pieces, stair tower upper floors are unlit.
