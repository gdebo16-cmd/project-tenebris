# Olympus city set (TenebrisUE)

The CITY half of the radiant white marble "Olympus" style: townhouses and villas with colonnaded porches, stoas, shops, a ceremonial gate,
paved streets and plazas, fountains, statues, lamps and gardens, plus plain multi-level house interiors with four unique stairs.
The castle and its great interiors are the white marble kit (`tools/kits/white_marble`, PR 34); this set reuses that kit's code
(`lib.py` Piece, `walls.py` ashlar, `hmap.py` carved relief, `pieces_ext.py` columns / pediment / balustrade, `pieces_olympus.py` Doric
column and entablature) and the same material slots, so one master material dresses both.

Built with pip `bpy` in the cloud, no GUI. Needs `tools/kits/white_marble` next to this folder.

    python build.py <fbx dir> [name filter ...]     # writes <fbx dir>/<group>/<name>.fbx with UCX_ collision inside each file
    python check.py <fbx dir>                       # UVs, UCX_, slots, outward normals on every file
    python preview.py out.jpg NAME NAME ...         # contact sheet (names, or prefix*)
    python hero.py out.jpg city|interior            # the textured street / stair preview
FBX (not in git): `/mnt/project-files/olympus-city/fbx/<group>/`.

## Grid and orientation (same as the Olympus pieces of the white marble kit)
1 BU = 1 m. Bay 8 m, storey 5 m, wall 0.6 m thick (interior walls 0.4 m). Pivot at the middle of the foot; floors and paving have their top at z = 0.
Walls run along X, the OUTSIDE is -y. Stack storeys 5 m up, next bay 8 m along x. Paving tiles are 8 x 8 m and their joints line up on every edge.
Stoa colonnades keep a 4 m column rhythm across bays (columns at x = -2 and +2 of each bay).

## Material slots
The kit's nine `M_WhiteMarble_{Wall,Floor,Column,Trim,Inlay,Gold,Glass,Bronze,Fabric}` plus two for the city: `M_WhiteMarble_Foliage` (hedges, olive, cypress)
and `M_WhiteMarble_Terracotta` (amphora, urn soil). Vertex colour `Col`: R grime/cavity, G worn edges, B ambient occlusion, A random per part.
The shaders inside the FBX are stand-ins; use Gabe's own marble in the master material.

## Pieces
buildings: Wall Plain / Door / Window / Wide Window / Upper Window / Shopfront / Relief (8 m), Wall Tall Plain 8 x 10 m, Corner Pier, Balcony
roofs: Gable 8 x 8, Gable End (pediment), Hip 8 x 8, Terrace 8 x 8 with balustrade
colonnades: Stoa Bay, Stoa Roof, Stoa Corner Column, Porch Prostyle (four Doric columns and pediment), Gate Propylaea 16 m
terraces: Terrace Wall and Corner, Terrace Stairs 8 m and Grand 16 m, Steps Low
streets: Paving Street / Agora / Sun medallion (8 x 8), Sidewalk, Kerb Planter
fountains: Basin 8 m, Nymphaeum 8 m, Well Head
statues: Athena on plinth, Orator on plinth, Plinth, Altar, Stele
lamps: Lamp Post, Wall Bracket, Brazier Pedestal
gardens: Planter Trough, Olive urn, Cypress, Hedge
furniture: Bench, Exedra, Market Stall
interiors: Floor Tile, Mosaic, Stairwell Rect / Round, Impluvium, Gallery Edge, Ceiling Beams, Walls (Plain, Door, Arcade), Peristyle Column and Beam, Door Leaf Pair
stairs: Spiral with column ring (round well), Quarter-landing L, Imperial split, Straight on columns with open soffit
props: Kline, Klismos, Tripod Table, Amphora, Hearth, Lampstand

## Known weak spots
- Wall bays are 200k to 400k vertices (the kit's tight-jointed ashlar): import with Nanite. Roof and column pieces are lighter.
- Statues are stylised (draped, no fine face or hands); a hand-sculpted hero statue would beat them.
- Foliage is lumpy lathe clumps, a base for a real foliage material, not a speedtree.
- A few pieces where separate solids touch have edges shared by more than two faces (harmless in Unreal).
