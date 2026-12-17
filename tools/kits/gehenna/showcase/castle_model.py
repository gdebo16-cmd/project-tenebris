"""Gehenna castle model, laid out on a real fortress: Malbork (Marienburg), the Teutonic Order's brick castle on the Nogat,
rebuilt here in black marble at about 0.8 scale. Uses only the Gehenna castle kit (incl. its fortress pieces) and the city kit.

The real plan, south to north along the east bank of the river (river on the west, -x):
- High Castle: a closed quadrangle (51 x 61 m real, 40 x 48 m here) round a courtyard with a two-storey cloister and a well.
  East and west wings end in decorated show gables; corner turrets on the outer corners; the main tower rises from the east
  wing. The church of St Mary runs out of the north wing to the east and ends in a polygonal chancel. The entrance is in
  the west part of the north wing, over a bridge across the moat. The Dansker (latrine tower) stands out towards the river
  on a gallery of pointed arches that crosses the zwinger walls.
- Middle Castle: three wings round a big courtyard, open to the moat on the south. The west wing holds the Grand Master's
  Palace (a taller tower-house with a battlemented, turreted top, standing out towards the river) and the Great Refectory.
  The gate is in the north wing.
- Lower Ward (outer bailey): a long walled enclosure with square towers that wraps the north and east, with the Bridge Gate
  on the river, the coach house (Karwan) with gables, an infirmary with a big gable, and service houses.
- A zwinger wall rings the High Castle; a mill canal runs outside the east and north walls.
Cutaway: the High Castle's south-west corner has its outer walls and roof taken off, so the three furnished floors (refectory,
chapter house, dormitory and library) and the spiral stairs show.

Run:  python castle_model.py <castle fbx dir> <city fbx dir> <out dir> [hero|river|court|cutaway|plan|all|none]"""
import sys, os, json, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import town as T
from town import put
import bpy, bmesh
from shapely.geometry import Polygon, Point, box
from shapely.prepared import prep

RNG = random.Random(1309)
Z = (0, 5, 10)

# ------------------------------------------------------------------ plan (Blender metres, north +y, river to the west)
HC = (-20, -24, 20, 24)                 # High Castle outer wall centre lines
HC_IN = (-12, -16, 12, 16)              # courtyard wall centre lines
MC = (-24, 38, 40, 94)                  # Middle Castle outer lines
MC_IN = (-16, 38, 32, 86)               # its courtyard (open to the moat on the south)
LW = (-56, -34, 60, 150)                # Lower Ward / outer ring
ZW = (-30, -30, 46, 28)                 # zwinger round the High Castle
MOAT = box(-30, 28, 46, 36)             # moat between High and Middle Castle
CANAL = Polygon([(64, -50), (72, -50), (72, 162), (-80, 162), (-80, 154), (64, 154)])
RIVER = box(-400, -400, -68, 400)
WATER = [MOAT, CANAL, RIVER]
DANSKER = (-47.0, 4.0)
CUT_S = (-18, -14, -10, -6)             # south wing bays (x) cut open
CUT_W = (-22, -18, -14, -10)            # west wing bays (y) cut open


def run_x(x0, x1, y, rot, z, pick, skip=()):
    for i in range(int(round((x1 - x0) / 4))):
        x = x0 + 2 + 4 * i
        if any(abs(x - s) < 0.1 for s in skip):
            continue
        put(pick(x, z), x, y, z, rot)


def run_y(y0, y1, x, rot, z, pick, skip=()):
    for i in range(int(round((y1 - y0) / 4))):
        y = y0 + 2 + 4 * i
        if any(abs(y - s) < 0.1 for s in skip):
            continue
        put(pick(y, z), x, y, z, rot)


def facade(k, z, i):
    """Outer wings: blank ground storey with a few small windows, windows above, great windows on the top storey."""
    if z == 0:
        return 'SM_Geh_Wall_Window_4m' if i % 3 == 1 else 'SM_Geh_Wall_4m'
    if z == 5:
        return 'SM_Geh_Wall_Window_4m' if i % 2 == 0 else 'SM_Geh_Wall_Arcade_Blind_4m'
    return 'SM_Geh_Wall_Window_Great_4m' if k != 'blind' else 'SM_Geh_Wall_Arcade_Blind_4m'


def pk(kind):
    return lambda c, z: facade(kind, z, int(round(c / 4)))


# ------------------------------------------------------------------ High Castle
def high_castle():
    x0, y0, x1, y1 = HC
    ix0, iy0, ix1, iy1 = HC_IN
    for z in Z:
        run_x(x0, x1, y0, 0, z, pk('o'), skip=CUT_S)                                  # south
        run_x(x0, x1, y1, 180, z, lambda c, z: 'SM_Geh_Wall_Portal_4m' if (z == 0 and abs(c + 10) < 0.1) else facade('o', z, int(c / 4)))
        run_y(y0, y1, x1, 90, z, pk('o'), skip=(18, 22))                              # east (north end opens into the church)
        run_y(y0, y1, x0, -90, z, pk('o'), skip=CUT_W)                                # west
        # courtyard walls (behind the cloister)
        cw = lambda c, z: 'SM_Geh_Wall_Portal_4m' if z == 0 and abs(c) < 2.1 and c > 0 else ('SM_Geh_Wall_Window_4m' if z else 'SM_Geh_Wall_4m')
        run_x(ix0, ix1, iy1, 0, z, cw)
        run_x(ix0, ix1, iy0, 180, z, cw)
        run_y(iy0, iy1, ix1, -90, z, cw)
        run_y(iy0, iy1, ix0, 90, z, cw)
        for (x, y) in ((x1, y0), (x0, y1)):
            put('SM_Geh_Pier_Corner_5m', x, y, z)
    # roofs: east and west wings run north-south; north and south wings between them
    for y in range(-22, 23, 4):
        put('SM_Geh_Roof_Gable_4m', 16, y, 15, 90)
        if y == -6:                                              # the roof closes with a gable where the cut begins
            put('SM_Geh_Roof_Gable_End_4m', -16, y, 15, -90)
        elif y not in CUT_W:
            put('SM_Geh_Roof_Gable_4m', -16, y, 15, 90)
    for x in range(-14, 15, 4):
        put('SM_Geh_Roof_Gable_4m', x, 20, 15)
        if x == -2:
            put('SM_Geh_Roof_Gable_End_4m', x, -20, 15, 180)
        elif x not in CUT_S:
            put('SM_Geh_Roof_Gable_4m', x, -20, 15)
    for x, y, r in ((16, y0, 0), (16, y1, 180), (-16, y1, 180)):                     # show gables (the SW one is cut away)
        put('SM_Geh_Gable_Show_8m', x, y, 15, r)
    for x, y, r in ((x1, y0, 0), (x1, y1, 90), (x0, y1, 180)):                         # corner turrets
        put('SM_GehC_Bartizan_Corner', x, y, 12.4, r)
        put('SM_GehC_Spire_Needle_4m', x + (0.45 if x > 0 else -0.45), y + (0.45 if y > 0 else -0.45), 15.8)
    # main tower in the east wing
    tx, ty = 16.0, -6.0
    for k, z in enumerate(range(0, 45, 5)):
        put('SM_Geh_Tower_Shaft_Window_5m' if (k % 2 and z >= 15) else 'SM_Geh_Tower_Shaft_Plain_5m', tx, ty, z)
    put('SM_Geh_Tower_Belfry_5m', tx, ty, 45)
    put('SM_Geh_Tower_Crown_Square_2m', tx, ty, 50)
    put('SM_Geh_Roof_Spire_Square_6m', tx, ty, 51.6)
    # cloister round the courtyard (corners left open, as at Malbork)
    for x in (-6, -2, 2, 6):
        put('SM_Geh_Cloister_Bay_4m', x, iy1 - 3.6, 0, 0)
        put('SM_Geh_Cloister_Bay_4m', x, iy0 + 3.6, 0, 180)
    for y in (-10, -6, -2, 2, 6, 10):
        put('SM_Geh_Cloister_Bay_4m', ix1 - 3.6, y, 0, -90)
        put('SM_Geh_Cloister_Bay_4m', ix0 + 3.6, y, 0, 90)
    for x in range(-10, 11, 4):
        for y in range(-14, 15, 4):
            put('SM_GehC_Street_Paving_4x4', x, y, 0.0)
    put('SM_GehC_Well_Roofed', 0, 0, 0, 0)
    for x, y in ((-5.0, -5.5), (5.0, 5.5)):
        put('SM_GehI_Brazier_Hellfire', x, y)
    church()
    cutaway()
    # entrance forecourt and the bridge over the moat
    for x in (-14, -10, -6):
        put('SM_GehC_Street_Paving_4x4', x, 26, 0.0)
    put('SM_Geh_Bridge_Arch_8m', -10, 32, -5, 90)
    for x in (-13.2, -6.8):
        put('SM_GehI_Brazier_Hellfire', x, 26.6)


def church():
    """St Mary's: the nave runs east out of the north wing (y 16..24) and ends in the polygonal chancel."""
    for z in Z:
        for x in (22, 26, 30):
            put('SM_Geh_Wall_4m' if z == 0 else 'SM_Geh_Wall_Window_Great_4m', x, 24, z, 180)
            put('SM_Geh_Wall_4m' if z == 0 else 'SM_Geh_Wall_Window_Great_4m', x, 16, z, 0)
    for x in (22, 26, 30):
        put('SM_Geh_Roof_Gable_4m', x, 20, 15)
    put('SM_Geh_Chancel_Apse_8m', 32, 20, 0, 90)
    for x in (24, 28):                                           # buttresses between the nave bays, with pinnacles
        for y, r in ((24, 180), (16, 0)):
            put('SM_Geh_Buttress_Pier_5m', x, y, 0, r)
            put('SM_Geh_Buttress_Pier_5m', x, y, 5, r)
            put('SM_Geh_Pinnacle_Small_3m', x, y + (1.25 if y > 20 else -1.25), 10.0)


def cutaway():
    """South-west corner of the High Castle opened up: floors, partitions, stairs and furniture on three storeys."""
    sw = [(x, -22) for x in CUT_S] + [(x, -18) for x in CUT_S] + [(-18, y) for y in CUT_W if y > -18] + [(-14, y) for y in CUT_W if y > -18]
    stair = (-6, -22)
    for z in Z:
        for (x, y) in sw:
            hole = (x, y) == stair and z > 0
            put('SM_GehI_Floor_Marble_Opening_4x4' if hole else 'SM_GehI_Floor_Marble_4x4', x, y, z, 180 if hole else 0)
        # partitions where the cut ends: across the south wing at x = -4 and across the west wing at y = -8
        for y in (-22, -18):
            put('SM_GehC_WallInt_Door_4m' if y == -18 else 'SM_GehC_WallInt_Plain_4m', -4, y, z, 90)
        for x in (-18, -14):
            put('SM_GehC_WallInt_Plain_4m', x, -8, z, 180)
    for z in (0, 5):
        put('SM_GehI_Stairs_Spiral_Newel_5m', stair[0], stair[1], z)
    # ground floor: the refectory, rib vaults on pier clusters
    for x in (-16, -12, -8):
        put('SM_GehI_Pier_Cluster_5m', x, -20, 0)
    for (x, y) in sw:
        if (x, y) != stair:
            put('SM_GehI_Ceiling_RibVault_4x4', x, y, 0)
    put('SM_GehI_Table_Long_Carved_3m', -13.0, -21.4, 0)
    put('SM_GehI_Table_Long_Carved_3m', -13.0, -18.2, 0)
    for k in (-14.0, -13.0, -12.0):
        put('SM_GehI_Chair_Tall_Carved', k, -22.2, 0, 0); put('SM_GehI_Chair_Tall_Carved', k, -17.4, 0, 180)
    put('SM_GehI_Fireplace_Hellmouth_4m', -14, -17.3, 0, 0)
    put('SM_GehI_Chandelier_Iron_Wheel', -13, -20, 4.6); put('SM_GehI_Chandelier_Iron_Wheel', -17.8, -12, 4.6)
    put('SM_GehC_Barrel_Iron_Bound', -18.8, -10.2); put('SM_GehC_Crates_Stack', -16.2, -9.6, 0, 20)
    # first floor: the chapter house (throne of the master, chairs round the walls)
    put('SM_GehI_Throne_Spired_Dais', -16.5, -20.0, 5, -90)
    for k in (-14.0, -12.0, -10.0, -8.0):
        put('SM_GehI_Chair_Tall_Carved', k, -16.9, 5, 180)
    put('SM_GehI_Banner_Wall_Long', -16.3, -16.6, 5.9, 180); put('SM_GehI_Banner_Wall_Long', -11.3, -16.6, 5.9, 180)
    put('SM_GehI_Candelabra_Standing_Iron', -15.2, -22.4, 5); put('SM_GehI_Candelabra_Standing_Iron', -9.2, -22.4, 5)
    put('SM_GehI_Chandelier_Iron_Wheel', -12, -20, 9.6)
    put('SM_GehI_Sarcophagus_Carved', -16.0, -12.0, 5, 90)
    put('SM_GehI_Brazier_Hellfire', -14.5, -10.5, 5)
    # second floor: dormitory and library
    for k, x in enumerate((-17.6, -14.4, -11.2)):
        put('SM_GehI_Bed_Canopy_Gothic', x, -18.4, 10, 180)
    put('SM_GehI_Brazier_Hellfire', -14.0, -21.0, 10)
    for x in (-17.0, -15.0):
        put('SM_GehI_Bookcase_Gothic_2m', x, -8.6, 10, 180)
    put('SM_GehI_Bookcase_Gothic_2m', -12.42, -11.0, 10, 90)
    put('SM_GehI_Table_Long_Carved_3m', -16.0, -11.8, 10)
    put('SM_GehI_Chair_Tall_Carved', -17.0, -12.8, 10, 0); put('SM_GehI_Chair_Tall_Carved', -15.0, -12.8, 10, 0)
    put('SM_GehI_Candelabra_Standing_Iron', -9.0, -21.8, 10); put('SM_GehI_Altar_Block_Carved', -8.0, -17.4, 10, 0)


# ------------------------------------------------------------------ Dansker, zwinger, moat
def dansker():
    dx, dy = DANSKER
    for x in (-24.0, -32.0, -40.0):
        put('SM_GehC_Viaduct_Span_8m', x, dy, 0, 0)
    for k, z in enumerate((0, 5, 10, 15)):
        put('SM_Geh_Tower_Shaft_Door_5m' if z == 5 else ('SM_Geh_Tower_Shaft_Window_5m' if k % 2 else 'SM_Geh_Tower_Shaft_Plain_5m'), dx, dy, z)
    put('SM_Geh_Tower_Crown_Square_2m', dx, dy, 20)
    put('SM_Geh_Roof_Pyramid_8m', dx, dy, 21.6)


def zwinger():
    x0, y0, x1, y1 = ZW
    dy = DANSKER[1]
    def wall(x, y, rot):
        put('SM_Geh_Wall_4m', x, y, 0, rot); put('SM_Geh_WallWalk_Battlement_4m', x, y, 5, rot)
    for i in range(int((x1 - x0) / 4)):
        x = x0 + 2 + 4 * i
        if abs(x) > 4.5:                                   # a postern gate in the middle of the south side
            wall(x, y0, 0)
    put('SM_Geh_Gate_Arch_6m', 0, y0, 0, 0)
    for i in range(int((y1 - y0) / 4)):
        y = y0 + 2 + 4 * i
        wall(x1, y, 90)
        if abs(y - dy) > 2.5:
            wall(x0, y, -90)
    for (x, y) in ((x0, y0), (x1, y0)):
        T.tower(x, y, 'SM_Geh_Roof_Pyramid_8m')
    # moat revetments (wall tops level with the ground) and the moat's flanks
    mx0, my0, mx1, my1 = MOAT.bounds
    for i in range(int((mx1 - mx0) / 4)):
        x = mx0 + 2 + 4 * i
        if abs(x + 10) > 2.5:
            put('SM_Geh_Wall_4m', x, my0, -5, 180); put('SM_Geh_Wall_4m', x, my1, -5, 0)
    for y in (30, 34):
        put('SM_Geh_Wall_4m', mx0, y, -5, 90); put('SM_Geh_Wall_4m', mx1, y, -5, -90)


# ------------------------------------------------------------------ Middle Castle
def middle_castle():
    x0, y0, x1, y1 = MC
    ix0, iy0, ix1, iy1 = MC_IN
    for z in Z:
        run_y(54, y1, x0, -90, z, lambda c, z: 'SM_Geh_Wall_Window_Great_4m' if (z == 5 and c < 78) else facade('o', z, int(c / 4)))  # west (refectory)
        run_y(54, y1, ix0, 90, z, lambda c, z: 'SM_Geh_Wall_Window_Great_4m' if (z == 5 and c < 78) else ('SM_Geh_Wall_Window_4m' if z else 'SM_Geh_Wall_4m'), skip=(86, 90))
        run_x(x0, x1, y1, 180, z, lambda c, z: 'SM_Geh_Wall_Portal_4m' if (z == 0 and abs(c - 10) < 0.1) else facade('o', z, int(c / 4)))   # north
        run_x(ix0, ix1, iy1, 0, z, lambda c, z: 'SM_Geh_Wall_Portal_4m' if (z == 0 and abs(c - 10) < 0.1) else ('SM_Geh_Wall_Window_4m' if z else 'SM_Geh_Wall_4m'))
        run_y(y0, y1, x1, 90, z, pk('o'))                                                              # east
        run_y(y0, iy1, ix1, -90, z, lambda c, z: 'SM_Geh_Wall_Window_4m' if z else 'SM_Geh_Wall_Portal_4m' if abs(c - 62) < 0.1 else 'SM_Geh_Wall_4m')
        run_x(ix1, x1, y0, 0, z, pk('o'))                                                              # east wing's south end
        for (x, y) in ((x0, y1), (x1, y1), (x1, y0)):
            put('SM_Geh_Pier_Corner_5m', x, y, z)
    for y in range(56, 93, 4):
        put('SM_Geh_Roof_Gable_4m', -20, y, 15, 90)
    for x in range(-14, 39, 4):
        put('SM_Geh_Roof_Gable_4m', x, 90, 15)
    for y in range(40, 85, 4):
        put('SM_Geh_Roof_Gable_4m', 36, y, 15, 90)
    put('SM_Geh_Gable_Show_8m', 36, y0, 15, 0)
    put('SM_Geh_Gable_Show_8m', -20, y1, 15, 180)
    put('SM_Geh_Gable_Show_8m', x1, 90, 15, 90)
    # south side: a low curtain with a gate facing the High Castle bridge
    for x in range(ix0 + 2, ix1, 4):
        if abs(x + 10) < 0.1:
            put('SM_Geh_Wall_Portal_4m', x, y0, 0, 0)
        else:
            put('SM_Geh_Wall_4m', x, y0, 0, 0)
        put('SM_Geh_WallWalk_Battlement_4m', x, y0, 5, 0)
    palace()
    # the gate tower on the north wing, towards the lower ward
    put('SM_GehC_Gate_Tower_6m', 10, y1 + 4.0, 0, 0)
    put('SM_GehC_Gate_Tower_Roof_6m', 10, y1 + 4.0, 13, 0)
    # courtyard paving, well and furniture
    for x in range(ix0 + 2, ix1, 4):
        for y in range(iy0 + 2, iy1, 4):
            if (x + y) % 8 == 0 or abs(x - 10) < 3 or abs(y - 62) < 3:
                put('SM_GehC_Street_Paving_4x4', x, y, 0.0)
    put('SM_GehC_Well_Roofed', 4, 66, 0, 10)
    put('SM_GehC_Fountain_Plaza', 10, 52, 0, 0)
    for x, y in ((2, 46), (18, 46), (2, 78), (18, 78)):
        put('SM_GehC_Lamp_Post_Iron', x, y, 0, 0)


def palace():
    """Grand Master's Palace: four storeys, standing out 4 m to the river side, battlemented and turreted on top."""
    px0, py0, px1, py1 = -28, 38, -16, 54
    for z in (0, 5, 10, 15):
        g = (lambda c, z: 'SM_Geh_Wall_Window_4m' if z == 0 else 'SM_Geh_Wall_Window_Great_4m')
        run_y(py0, py1, px0, -90, z, g)
        run_x(px0, px1, py0, 0, z, g)
        run_x(px0, px1, py1, 180, z, lambda c, z: g(c, z) if c < -24 else 'SM_Geh_Wall_4m')
        run_y(py0, py1, px1, 90, z, lambda c, z: 'SM_Geh_Wall_Window_4m' if z else ('SM_Geh_Wall_Portal_4m' if abs(c - 46) < 0.1 else 'SM_Geh_Wall_4m'))
        for (x, y) in ((px0, py0), (px0, py1), (px1, py0)):
            put('SM_Geh_Pier_Corner_5m', x, y, z)
    run_y(py0, py1, px0, -90, 20, lambda c, z: 'SM_Geh_Parapet_Pierced_4m')
    run_x(px0, px1, py0, 0, 20, lambda c, z: 'SM_Geh_Parapet_Pierced_4m')
    run_x(px0, px1, py1, 180, 20, lambda c, z: 'SM_Geh_Parapet_Pierced_4m')
    run_y(py0, py1, px1, 90, 20, lambda c, z: 'SM_Geh_Parapet_Pierced_4m')
    for x, y, r in ((px0, py0, 270), (px0, py1, 180)):
        put('SM_GehC_Bartizan_Corner', x, y, 17.4, r)
        put('SM_GehC_Spire_Needle_4m', x - 0.45, y + (0.45 if y > 40 else -0.45), 20.8)
    put('SM_Geh_Roof_Pyramid_8m', -22, 42, 20, 0)
    put('SM_Geh_Roof_Pyramid_8m', -22, 50, 20, 0)
    for y in (40, 44, 48, 52):                                   # flying buttresses / pinnacles on the river front
        put('SM_Geh_Pinnacle_Small_3m', px0 - 0.6, y + 2, 20) if y < 52 else None


# ------------------------------------------------------------------ Lower Ward
def lower_ward():
    x0, y0, x1, y1 = LW
    towers = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, 10), (x0, 58), (x1, 10), (x1, 58), (x1, 106), (-20, y1), (24, y1), (2, y0)]
    gate = (x0, 110)
    def near(x, y):
        return any(abs(x - tx) < 4.5 and abs(y - ty) < 4.5 for tx, ty in towers + [gate])
    def wall(x, y, rot):
        if not near(x, y):
            put('SM_Geh_Wall_4m', x, y, 0, rot); put('SM_Geh_WallWalk_Battlement_4m', x, y, 5, rot)
    for i in range(int((x1 - x0) / 4)):
        x = x0 + 2 + 4 * i
        wall(x, y0, 0); wall(x, y1, 180)
    for i in range(int((y1 - y0) / 4)):
        y = y0 + 2 + 4 * i
        wall(x0, y, -90); wall(x1, y, 90)
    for k, (x, y) in enumerate(towers):
        T.tower(x, y, 'SM_Geh_Roof_Spire_Square_6m' if k < 4 else 'SM_Geh_Roof_Pyramid_8m')
    put('SM_GehC_Gate_Tower_6m', gate[0], gate[1], 0, 90)                # the Bridge Gate onto the Nogat bridge
    put('SM_GehC_Gate_Tower_Roof_6m', gate[0], gate[1], 13, 90)
    # coach house (Karwan): long, two storeys, gabled at both ends
    for z in (0, 5):
        for x in range(-38, -1, 4):
            put('SM_Geh_Wall_Portal_4m' if (z == 0 and x % 8 == 2) else ('SM_Geh_Wall_Window_4m' if z else 'SM_Geh_Wall_4m'), x, 132, z, 0)
            put('SM_Geh_Wall_Window_4m' if z else 'SM_Geh_Wall_4m', x, 140, z, 180)
        for y in (134, 138):
            put('SM_Geh_Wall_4m', -40, y, z, -90); put('SM_Geh_Wall_4m', 0, y, z, 90)
    for x in range(-38, -1, 4):
        put('SM_Geh_Roof_Gable_4m', x, 136, 10)
    put('SM_Geh_Gable_Show_8m', -40, 136, 10, -90); put('SM_Geh_Gable_Show_8m', 0, 136, 10, 90)
    # infirmary in the east strip with its big gables
    for z in (0, 5):
        for y in range(42, 63, 4):
            put('SM_Geh_Wall_Window_4m' if z else ('SM_Geh_Wall_Portal_4m' if y == 50 else 'SM_Geh_Wall_4m'), 44, y, z, -90)
            put('SM_Geh_Wall_Window_4m' if z else 'SM_Geh_Wall_4m', 52, y, z, 90)
        for x in (46, 50):
            put('SM_Geh_Wall_4m', x, 40, z, 0); put('SM_Geh_Wall_4m', x, 64, z, 180)
    for y in range(42, 63, 4):
        put('SM_Geh_Roof_Gable_4m', 48, y, 10, 90)
    put('SM_Geh_Gable_Show_8m', 48, 40, 10, 0); put('SM_Geh_Gable_Show_8m', 48, 64, 10, 180)
    # St Lawrence chapel by the north-east, and service houses along the walls
    for z in (0, 5, 10):
        for x in (34, 38):
            put('SM_Geh_Wall_Window_Great_4m' if z else 'SM_Geh_Wall_4m', x, 116, z, 0)
            put('SM_Geh_Wall_Window_Great_4m' if z else 'SM_Geh_Wall_4m', x, 124, z, 180)
        for y in (118, 122):
            put('SM_Geh_Wall_Portal_4m' if (z == 0 and y == 118) else 'SM_Geh_Wall_4m', 32, y, z, -90)
    for x in (34, 38):
        put('SM_Geh_Roof_Gable_4m', x, 120, 15)
    put('SM_Geh_Gable_Show_8m', 32, 120, 15, -90)
    put('SM_Geh_Chancel_Apse_8m', 40, 120, 0, 90)
    T.row(-46.6, 66.0, 90, 3, 711, storeys=2)       # houses backed onto the west wall (facades face east)
    T.row(-46.6, 86.0, 90, 2, 712, storeys=3)
    T.row(8.0, 140.6, 0, 3, 713, storeys=2)         # on the north wall, facing south
    T.row(50.6, 88.0, -90, 3, 714, storeys=2)       # on the east wall, facing west
    T.row(50.6, 104.0, -90, 2, 715, storeys=3)
    T.row(-46.6, 118.0, 90, 3, 716, storeys=2)
    T.row(-46.6, 132.0, 90, 3, 717, storeys=3)
    T.row(24.0, 140.6, 0, 3, 718, storeys=3)
    T.row(38.0, 140.6, 0, 2, 719, storeys=2)
    T.row(50.6, 140.0, -90, 3, 720, storeys=2)
    T.row(50.6, 26.0, -90, 3, 721, storeys=2)
    T.row(50.6, 6.0, -90, 3, 722, storeys=3)
    T.row(-46.6, -24.0, 90, 3, 723, storeys=2)
    # roads: from the Bridge Gate to the Middle Castle gate
    for x in range(-50, 10, 4):
        put('SM_GehC_Street_Paving_4x4', x, 110, 0.0)
    for y in range(102, 109, 4):
        put('SM_GehC_Street_Paving_4x4', 10, y, 0.0)
    put('SM_GehC_Market_Stall_Roofed', -20, 114.5, 0, 180); put('SM_GehC_Market_Stall_Roofed', -12, 114.5, 0, 186)
    put('SM_GehC_Well_Roofed', 20, 104, 0, 30)
    for x in (-40, -24, -4):
        put('SM_GehC_Lamp_Post_Iron', x, 107.4, 0, 0)


def build():
    high_castle()
    dansker()
    zwinger()
    middle_castle()
    lower_ward()


# ------------------------------------------------------------------ terrain: moats, canal, river (render only, not kit pieces)
def terrain():
    xs = range(-200, 121, 1)
    ys = range(-110, 231, 1)
    wet = [prep(w.buffer(0.01)) for w in WATER]
    def h(x, y):
        p = Point(x, y)
        if any(w.contains(p) for w in wet):
            return -5.0
        return -0.03
    me = bpy.data.meshes.new('terrain'); bm = bmesh.new()
    V = {}
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            V[i, j] = bm.verts.new((x, y, h(x, y)))
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            bm.faces.new((V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]))
    bm.to_mesh(me); bm.free()
    g = bpy.data.materials.new('earth'); g.use_nodes = True
    b = g.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.035, 0.032, 0.03, 1); b.inputs['Roughness'].default_value = 0.85
    me.materials.append(g)
    o = bpy.data.objects.new('terrain', me); bpy.context.scene.collection.objects.link(o)
    wm = bpy.data.materials.new('water'); wm.use_nodes = True
    b = wm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.004, 0.006, 0.008, 1); b.inputs['Roughness'].default_value = 0.04
    bpy.ops.mesh.primitive_plane_add(size=1600, location=(-40, 60, -3.9))
    bpy.context.object.data.materials.append(wm)
    # far land beyond the modelled ground: east of the river and the west bank (plain, flat)
    for (fx0, fy0, fx1, fy1) in ((120, -800, 800, 800), (-68, 230, 120, 800), (-68, -800, 120, -110), (-800, -800, -200, 800)):
        bpy.ops.mesh.primitive_plane_add(size=1, location=((fx0 + fx1) / 2, (fy0 + fy1) / 2, -0.05))
        o = bpy.context.object; o.scale = (fx1 - fx0, fy1 - fy0, 1)
        o.data.materials.append(g)


def shoot(out, which):
    scn = bpy.context.scene
    q = os.environ.get('QUICK')
    T.setup(scn, 1200 if q else 2400, 750 if q else 1500, 12 if q else 40)
    T.world_dusk(scn)
    scn.world.node_tree.nodes['Background'].inputs[1].default_value = 0.1
    terrain()
    sun = T.light('SUN', (0, 0, 60), 2.6, (1.0, 0.95, 0.9), rot=(56, 0, -48), size=0.03)
    T.light('SUN', (0, 0, 60), 0.5, (0.5, 0.58, 0.9), rot=(65, 0, 140), size=0.2)
    for z in Z:                                              # warm room light on each opened floor
        T.light('AREA', (-12.0, -19.0, z + 3.9), 1100, (1.0, 0.55, 0.25), size=7.0)
        T.light('AREA', (-16.0, -11.0, z + 3.9), 500, (1.0, 0.55, 0.25), size=4.0)
    shots = {
        'hero': ((-118, -112, 70), (4, 30, 8), 32, 'gehenna_castle_model.png'),
        'river': ((-176, 8, 30), (-10, 34, 14), 30, 'gehenna_castle_river.png'),
        'court': ((-3.0, -8.5, 1.7), (2.0, 12.0, 8.0), 20, 'gehenna_castle_court.png'),
        'cutaway': ((-30, -62, 26), (-12, -19, 6), 30, 'gehenna_castle_cutaway.png'),
    }
    if which in ('plan', 'all'):
        c = T.cam((2, 58, 400), (2, 58.01, 0), 50)
        c.data.type = 'ORTHO'; c.data.ortho_scale = 230; c.data.clip_end = 1000
        sun.rotation_euler = (math.radians(35), 0, math.radians(-48))
        scn.render.resolution_x, scn.render.resolution_y = (1000, 1100) if q else (2000, 2200)
        scn.render.filepath = os.path.join(out, 'gehenna_castle_plan.png'); bpy.ops.render.render(write_still=True)
        scn.render.resolution_x, scn.render.resolution_y = (1200, 750) if q else (2400, 1500)
        sun.rotation_euler = (math.radians(56), 0, math.radians(-48))
    for k, (loc, tgt, lens, fn) in shots.items():
        if which in (k, 'all'):
            T.cam(loc, tgt, lens)
            scn.render.filepath = os.path.join(out, fn); bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    out = a[2]; os.makedirs(out, exist_ok=True)
    T.TOWN = T.load(a[0], a[1])
    build()
    json.dump({'name': 'Gehenna castle model (plan after Malbork)', 'units': 'Blender metres; ue_* in Unreal cm/yaw',
               'water_not_kit_pieces': {'moat_box_m': list(MOAT.bounds), 'canal_m': list(CANAL.exterior.coords),
                                        'river_east_bank_x_m': -68, 'water_z_m': -3.9, 'moat_floor_z_m': -5},
               'pieces': T.LAYOUT}, open(os.path.join(out, 'gehenna_castle_layout.json'), 'w'), indent=1)
    print('placed', len(T.LAYOUT), 'pieces')
    if len(a) > 3 and a[3] != 'none':
        shoot(out, a[3])
