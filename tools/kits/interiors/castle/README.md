# Castle interior kit (TenebrisUE)

Human castle interiors: great hall, throne room, keep chambers, tower rooms with spiral stairs, grand stairs, galleries, vaults.
Built with pip `bpy` in the cloud; stands alone (no other kit needed). `python castle_interior.py <fbx dir>`; previews: `python preview.py <render dir>`.
FBX (not in git) and renders: `/mnt/project-files/interiors/castle/`.

## Grid
1 BU = 1 m. 4 m cell, 3 m storey (the human castle's square towers stack every 3 m = 300 uu), hall walls are 6 m (two storeys).
Walls run along X, pivot at the middle of the foot, ROOM side +y, 0.8 m thick. Floor tops z = 0. Vaults and trusses have their origin on the
springing line: place them at the top of the wall (z = 3 or 6). Wall-hung and gallery pieces have their back at y = 0 and face +y.
Tower interior is 4.6 m square (castle tower 5.8 m outside, 0.6 m walls): `Tower_*` pieces.

## Slots and vertex colour
`M_CastleInt_{Wall,Floor,Timber,Stone,Metal,Fabric,Fur,Pottery,Glow,Foliage,Straw,Trim}` (Trim = gilt, brass, cream marble inlay).
Vertex colour `Col`: R soot, G worn edges, B occlusion + cavity (joints darker), A per-stone random. Collision: `UCX_<piece>_NN` hulls in each FBX
(per-step boxes on stairs, boxes round openings on walls). Every piece has UVs and outward normals (checked on build, `check()`).

## How the stone is made (the orc-interior methods)
- Masonry is a **height field**: coursed ashlar, every stone with its own height, tilt and pillow, rounded edges, 1.6 cm closed joints that wobble
  a little (hand-cut). Both wall faces are one watertight mesh, so there are no gaps and no tessellated look (`stone.py: ashlar_field`).
- Openings are cut out of the grid and dressed with real voussoir rings, alternating quoins, keystone, hood mould (`arch_ring`, `quoins`).
- Vault webs are the same field wrapped on the vault surface (courses follow the arch), ribs are moulded stone, carved boss at the crown.
- Carved relief (scrollwork) uses the Uron height-map method (`hmap.py`, `carving.py`) on beams, mantel, trestles, bed head, throne back.
  Linenfold oak panelling is a sculpted height field too.

## Pieces (96)
- walls: Ashlar Plain/Door/Window/ArrowSlit/Arch/Arcade 4 m, Panelled Plain/Door/Window (oak + plaster on the room side)
- hall (6 m): Plain, Tracery window (three lights and rose), Great door, Arcade + clerestory, Fireplace (hood, mantel, fire-back)
- columns: Round hall pier, Clustered pier, Triple wall shaft, Free pointed arch
- floors: Flagstone, Marble checker, Joisted oak (upper floor, doubles as ceiling below), Joisted with stairwell
- ceilings: Rib vault (pointed), Barrel vault, Low groin vault, Beamed oak, Hammerbeam truss 8 m, Collar truss 6 m
- stairs (a type each): Straight stone, Straight timber, Quarter turn with landing, Spiral tower (right and left hand), Grand imperial (central flight splitting to two, gallery), Dais steps
- galleries: Stone corbelled balcony 4 m, Balcony corner, Oak minstrel gallery, Stone and oak balustrades
- tower: Floor, Floor with stair well, Floor with stair landing, Rib vault 4.6 m, Wall plain, Wall with door
- chapel (altar, pew, font, pulpit, tomb with effigy, saint niche), dungeon (rough walls, cell door, barred slit, portcullis, chains, stocks, cot, drain grate, bucket), kitchen (hearth with spit, cauldron, butcher table, hams, grain sacks, pot shelf), armoury (forge, anvil, armour stand, shield rack), library (long bookcase, scholar desk, globe, scroll rack)
- furniture, lights, hangings: Throne, armed chair, stool, high table, bench, round table, four-poster bed, chest, bookshelf, lectern, barrel, feast clutter, chandelier, candelabra, torch sconce, brazier, tapestry, banner, shield, rug, weapon rack

## Multi-level use
Upper floor = `Floor_Joisted_Oak` at z = 3 (its joists are the room ceiling below). Stairwell variant for a straight stair, `Tower_Floor_StairHole` for the spiral
(stacked spirals pass through it), `Tower_Floor_StairLanding` for the last floor. Galleries sit on a hall wall at z = 3 with the balustrade on the open edge.

## Known weak spots
Preview shaders are stand-ins (the cloudy patches are their noise, not geometry). No glass: add it in Unreal. Props are lighter than the structure
(no sculpted fur, tableware is simple). Spiral stair has no outer shaft wall (the square tower wall is the outer wall). Trusses are carved flat, not branching.
