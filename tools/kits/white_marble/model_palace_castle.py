"""Olympus castle model: ONE massive joined palace-castle, laid out on the plan of the Palace of Knossos (Crete).

Knossos is a single building of many storeys wrapped round one enclosed central court: the throne room on the west side of
the court, a grand staircase climbing round an open light well on the east side, long storerooms of great jars, shrines,
halls and baths, and under it all the maze of corridors that gave the story of the Labyrinth. Here it is in white marble
and made a castle:

    outer footprint 112 x 96 m, everything on a 6 m podium (the dungeon storey)
    ring A (outer, 16 m deep) and ring B (inner, 16 m deep) of halls round the court (48 x 32 m)
    main floor z 6, upper floor z 12, cornice z 18-19.8, tiled roofs on ring A, flat roof terraces on ring B
    square towers at the four corners, two gate towers at the south door, two more on the west and north fronts

    rooms: throne room (ring B west, double height, throne facing down the room), great hall (ring A east, double height,
    banquet tables), chapel / shrine of Zeus (ring B north, double height), grand staircase in an open light well (ring B
    east), a processional corridor from the south door to the court, guard halls, apartments upstairs, bath and kitchen
    (ring A north), and the labyrinth dungeon (podium storey under the south wings) with storerooms of great jars, reached
    by a helix stair that runs from the dungeon to the upper floor.

    python model_palace_castle.py <out dir> [complete cutaway throne hall dusk]

The cutaway hides pieces tagged cut_roof (roofs, ceilings), cut_front (south facade, podium, gate towers, porch), cut_deep
(main and upper storey of the south wings, west half: shows the labyrinth) and cut_upper (upper storey of the south wings,
east half: shows the main-floor rooms). The layout JSON lists every piece with its tag so Unreal can build either version.
"""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from model_common import Layout, build_scene, shoot, dusk

Z0, Z1, ZC = 6.0, 12.0, 18.0          # main floor, upper floor, cornice
XS = [-52 + 8 * i for i in range(14)]  # cell centres
YS = [-44 + 8 * i for i in range(12)]
L = Layout('Olympus castle model: one palace-castle on the plan of the Palace of Knossos')
put = L.put


def court(x, y):
    return abs(x) < 24 and abs(y) < 16


def ring_a(x, y):
    return abs(x) > 40 or abs(y) > 32


def south_tag(x, y, upper):
    """Tag for interior pieces of the south wings (y < -16) in the cutaway."""
    if y >= -16:
        return ''
    if x < 0:
        return 'cut_deep'
    return 'cut_upper' if upper else ''


# ------------------------------------------------------------------ the shell
def podium():
    L.tag = ''
    for z in (0.0, 2.0, 4.0):
        for x in XS[1:-1]:
            put('OC_Terrace_Wall_8m', x, -48.3, z, 0, tag='cut_front')
            put('OC_Terrace_Wall_8m', x, 48.3, z, 180)
        for y in YS[1:-1]:
            put('OC_Terrace_Wall_8m', -56.3, y, z, -90)
            put('OC_Terrace_Wall_8m', 56.3, y, z, 90)


SOUTH = {0: 'Palace_Wall_Door_8m', 8: 'Palace_Wall_8m', 16: 'Palace_Wall_8m', 24: 'Palace_Wall_Balcony_8m',
         32: 'Palace_Wall_Loggia_8m', 40: 'Palace_Wall_8m', 48: 'Palace_Wall_Balcony_8m'}
NORTH = {-48: 'Palace_Wall_Loggia_8m', -40: 'Palace_Wall_8m', -32: 'Palace_Wall_Balcony_8m', -24: 'Palace_Wall_8m',
         -16: 'Palace_Wall_Loggia_8m', -8: 'Palace_Wall_8m', 0: 'Palace_Wall_Door_8m', 8: 'Palace_Wall_8m',
         16: 'Palace_Wall_8m', 24: 'Palace_Wall_Loggia_8m', 32: 'Palace_Wall_Balcony_8m', 40: 'Palace_Wall_8m',
         48: 'Palace_Wall_Loggia_8m'}


def outer_walls():
    for x in range(-48, 49, 8):
        put(SOUTH[abs(x)], x, -48, Z0, 0, tag='cut_front')
        put('Palace_Cornice_8m', x, -48, ZC, 0, tag='cut_front')
        put(NORTH[x], x, 48, Z0, 180)
        put('Palace_Cornice_8m', x, 48, ZC, 180)
    for y in range(-40, 41, 8):
        w = 'Palace_Wall_Balcony_8m' if y in (-24, 24) else 'Palace_Wall_8m' if y % 16 == 0 else 'Palace_Wall_Loggia_8m'
        put(w, -56, y, Z0, -90)
        put('Palace_Cornice_8m', -56, y, ZC, -90)
        e = 'Palace_Wall_Loggia_8m' if y % 16 else 'Palace_Wall_Balcony_8m' if y == 0 else 'Palace_Wall_8m'
        put(e, 56, y, Z0, 90)                        # great hall: tall loggia windows
        put('Palace_Cornice_8m', 56, y, ZC, 90)


def tower(x, y, r, storeys, top, tag=''):
    put('Citadel_Tower_Base_10m', x, y, 0, r, tag=tag)
    for i in range(storeys):
        put('Citadel_Tower_Chamber_6m', x, y, 10 + 6 * i, r, tag=tag)
    put(top, x, y, 10 + 6 * storeys, r, tag=tag)


def towers():
    for (x, y, r) in ((-56, -48, 0), (56, -48, 90), (56, 48, 180), (-56, 48, -90)):
        tower(x, y, r, 3, 'Citadel_Tower_Roof_Gable')
    for sx in (-1, 1):                               # gate towers either side of the south door
        tower(sx * 12, -48, 0, 2, 'Citadel_Tower_Top_Battlement', tag='cut_front')
    tower(-56, 0, -90, 2, 'Citadel_Tower_Top_Battlement')
    tower(8, 48, 180, 3, 'Citadel_Tower_Roof_Gable')


COURT_S = {-16: 'Palace_Wall_Loggia_8m', -8: 'Palace_Wall_Balcony_8m', 0: 'Palace_Wall_Door_8m', 8: 'Palace_Wall_Balcony_8m',
           16: 'Palace_Wall_Loggia_8m'}
COURT_N = {-16: 'Palace_Wall_Loggia_8m', -8: 'Palace_Wall_Balcony_8m', 0: 'Palace_Wall_Door_8m', 8: 'Palace_Wall_Balcony_8m',
           16: 'Palace_Wall_Loggia_8m'}


def court_walls():
    for x in range(-16, 17, 8):
        put(COURT_S[x], x, -16, Z0, 180)
        put('Palace_Cornice_8m', x, -16, ZC, 180)
        put(COURT_N[x], x, 16, Z0, 0)
        put('Palace_Cornice_8m', x, 16, ZC, 0)
    for y in (-8, 0, 8):
        put('Palace_Wall_Door_8m' if y == 0 else 'Palace_Wall_Loggia_8m', -24, y, Z0, 90)   # throne room front
        put('Palace_Cornice_8m', -24, y, ZC, 90)
        put('Palace_Wall_Door_8m' if y == -8 else 'Palace_Wall_Loggia_8m', 24, y, Z0, -90)  # stair hall front
        put('Palace_Cornice_8m', 24, y, ZC, -90)
    for (x, y, r) in ((-24, 16, 0), (24, 16, -90), (24, -16, 180), (-24, -16, 90)):
        put('Palace_Corner_In', x, y, Z0, r)
        put('Palace_Cornice_Corner_In', x, y, ZC, r)
    # the court: paving, horned altar (Knossos' horns of consecration), fountain, braziers
    for x in (-20, -12, -4, 4, 12, 20):
        for y in (-12, -4, 4, 12):
            put('OC_Paving_Sun_8x8' if (x, y) == (-4, -4) else 'OC_Paving_Agora_8x8', x, y, Z0)
    put('OC_Fountain_Basin_8m', 8, -2, Z0)
    put('OC_Altar_Horned', -8, 4, Z0, 0)
    for (x, y) in ((-20, -12), (20, -12), (-20, 12), (20, 12)):
        put('OC_Brazier_Stone_Pedestal', x * 0.9, y * 0.85, Z0)
    for x in (-16, 16):
        put('OC_Cypress_Tall_6m', x, 11, Z0)


# ------------------------------------------------------------------ floors, inner walls, roofs
THRONE = {(-36, y) for y in (-12, -4, 4, 12)} | {(-28, y) for y in (-12, -4, 4, 12)}
HALL = {(x, y) for x in (44, 52) for y in range(-28, 29, 8)}
CHAPEL = {(-4, 20), (4, 20), (-4, 28), (4, 28)}
WELL = {(28, -12), (28, -4), (36, -12), (36, -4)}
HELIX = (28, -28)


def floors():
    for x in XS:
        for y in YS:
            if court(x, y):
                continue
            n = 'OlyInt_Floor_8x8'
            if (x, y) in THRONE or (x, y) in HALL:
                n = 'OlyInt_Floor_8x8_KeyBorder'
            if (x, y) in ((-4, 28), (4, 20)):
                n = 'OlyInt_Floor_8x8_Sunburst'
            if (x, y) == HELIX:
                n = 'OlyInt_Floor_Opening_Round_8x8'
            if (x, y) == (44, 44):
                n = 'OlyInt_Pool_8x8'               # bath, north-east
            put(n, x, y, Z0, 0, tag=south_tag(x, y, False))
            if (x, y) in THRONE or (x, y) in HALL or (x, y) in CHAPEL or (x, y) in WELL:
                continue
            n = 'OlyInt_Floor_Opening_Round_8x8' if (x, y) == HELIX else 'OlyInt_Floor_8x8'
            put(n, x, y, Z1, 0, tag=south_tag(x, y, True))
    for y in (-12, -4):                               # gallery landing at the top of the grand stair
        put('OlyInt_Gallery_Deck_8x4', 39.6, y, Z1, 90)


def iw(name, x, y, r, z=Z0, both=None):
    """Interior wall (6 m storey). both = name for the upper storey as well."""
    put(name, x, y, z, r, tag=south_tag(x, y, z > Z0))
    if both:
        put(both, x, y, z + 6, r, tag=south_tag(x, y, True))


def inner_walls():
    # ring line between ring A and ring B
    for y in range(-28, 29, 8):
        low = 'OlyInt_Wall_Door_8m' if y in (-20, 20) else 'OlyInt_Wall_Niche_8m' if y in (-4, 4) else 'OlyInt_Wall_8m'
        iw(low, -40, y, 90, both='OlyInt_Wall_8m')
        low = 'OlyInt_Archway_8m' if y in (-12, 12) else 'OlyInt_Wall_Door_8m' if y == 28 else 'OlyInt_Wall_8m'
        iw(low, 40, y, -90, both='OlyInt_Wall_Window_8m')
    for x in range(-36, 37, 8):
        iw('OlyInt_Archway_8m' if x == 0 else 'OlyInt_Wall_Door_8m' if x in (-20, 28) else 'OlyInt_Wall_8m', x, -32, 0,
           both='OlyInt_Wall_8m')
        iw('OlyInt_Wall_Door_8m' if x in (0, -28, 28) else 'OlyInt_Wall_8m', x, 32, 180, both='OlyInt_Wall_8m')
    # processional corridor from the south door to the court
    for y in (-44, -36, -28, -20):
        for sx in (-1, 1):
            iw('OlyInt_Wall_Niche_8m' if y in (-36, -20) else 'OlyInt_Wall_8m', sx * 4, y, -sx * 90)
    # throne room ends, chapel sides, light well, great hall ends
    for x in (-36, -28):
        iw('OlyInt_Wall_Door_8m' if x == -28 else 'OlyInt_Wall_8m', x, -16, 180, both='OlyInt_Wall_8m')
        iw('OlyInt_Wall_8m', x, 16, 0, both='OlyInt_Wall_8m')
    for sx in (-1, 1):
        for y in (20, 28):
            iw('OlyInt_Wall_Door_8m' if y == 20 else 'OlyInt_Wall_Niche_8m', sx * 8, y, -sx * 90, both='OlyInt_Wall_8m')
    for x in (28, 36):
        iw('OlyInt_Wall_8m', x, -16, 180, both='OlyInt_Wall_8m')
        iw('OlyInt_Archway_8m', x, 0, 0, both='OlyInt_Wall_Window_8m')
    for x in (44, 52):
        iw('OlyInt_Wall_Door_8m', x, -32, 180, both='OlyInt_Wall_8m')
        iw('OlyInt_Wall_Door_8m', x, 32, 0, both='OlyInt_Wall_8m')
    # rooms in the wings
    for (x, y, r) in ((-24, -40, 90), (24, -40, -90), (-24, -24, 90), (24, -24, -90), (-16, 40, 90), (24, 40, -90),
                      (-24, 24, 90), (24, 24, -90)):
        iw('OlyInt_Wall_Door_8m', x, y, r, both='OlyInt_Wall_8m')
    for y in (-16, 16):
        iw('OlyInt_Wall_Door_8m', -48, y, 0, both='OlyInt_Wall_Door_8m')


def roofs():
    L.tag = 'cut_roof'
    zr = ZC + 1.8
    for x in range(-44, 45, 8):
        put('Palace_Roof_Tiled_8m', x, -40, zr, 0)
        put('Palace_Roof_Tiled_8m', x, 40, zr, 0)
    for y in range(-28, 29, 8):
        put('Palace_Roof_Tiled_8m', -48, y, zr, 90)
        put('Palace_Roof_Tiled_8m', 48, y, zr, 90)
    for sx in (-1, 1):
        for sy in (-1, 1):
            put('Palace_Roof_Terrace_8m', sx * 52, sy * 40, zr, 0)
            put('Palace_Pediment_16m', sx * 48.3, sy * 40, zr, sx * 90)
    for x in range(-36, 37, 8):
        put('Palace_Roof_Terrace_8m', x, -24, zr, 0)
        put('Palace_Roof_Terrace_8m', x, 24, zr, 0)
    for y in (-12, -4, 4, 12):
        put('Palace_Roof_Terrace_8m', -32, y, zr, 90)
        if y > 0:                                    # the light well over the grand stair stays open to the sky
            put('Palace_Roof_Terrace_8m', 32, y, zr, 90)
    # ceilings of the double-height rooms
    for (x, y) in sorted(THRONE | HALL | CHAPEL):
        put('OlyInt_Ceiling_Oculus_8x8' if (x, y) in ((-28, 4), (4, 28)) else 'OlyInt_Ceiling_Coffered_8x8', x, y, ZC)
    L.tag = ''


# ------------------------------------------------------------------ rooms
def throne_room():
    for y in (-12, -4, 4, 12):
        put('OlyInt_Colonnade_TwoTier_8m', -35.7, y, Z0, 90)
    put('Dais_Round_6m', -30, 12.0, Z0)
    put('OlyInt_Throne_Olympian', -30, 12.0, Z0 + 0.6, 0)
    put('OlyInt_Throne_Canopy', -30, 12.0, Z0 + 0.6, 0)
    for y in (-10, -2, 6):
        for x in (-33.0, -27.0):
            put('OlyInt_Lampstand_Gold', x, y, Z0)
    put('OlyInt_Drape_Swag_8m', -30, 15.2, Z0 + 5.6, 0)
    for y in (-14, 5):
        put('OC_Statue_Orator_Plinth', -26, y, Z0)


def great_hall():
    for y in range(-28, 29, 8):
        put('OlyInt_Colonnade_TwoTier_8m', 51.7, y, Z0, -90)
    for y in (-22, -11, 0, 11):
        put('OlyInt_Table_Banquet_6m', 45.5, y, Z0, 90)
        for sx in (-1, 1):
            put('OC_Bench_Marble_3m', 45.5 + sx * 1.6, y, Z0, 90)
    put('OlyInt_Altar_Hearth_Round', 45.5, 23, Z0)
    put('OlyInt_Throne_Olympian', 45.5, 29.0, Z0, 0)
    for y in (-28, -16, -6, 6, 16):
        put('OlyInt_Lampstand_Gold', 42.0, y, Z0)
    put('Chandelier_Gold_Grand', 45.5, -4, Z0 + 7.5)
    put('Chandelier_Gold_Grand', 45.5, 12, Z0 + 7.5)


def chapel():
    put('OlyInt_Pedestal_Colossal_3m', 0, 28.5, Z0)
    put('OC_Statue_Orator_Plinth', 0, 28.5, Z0 + 3.0, 0, scale=(1.5, 1.5, 1.5))
    put('OlyInt_Altar_Hearth_Round', 0, 22.0, Z0)
    for sx in (-1, 1):
        put('OlyInt_Lampstand_Gold', sx * 4.5, 26.0, Z0)
        put('OlyInt_Lampstand_Gold', sx * 4.5, 19.5, Z0)
        put('OC_Altar_Horned', sx * 5.5, 30.0, Z0, 0)


def grand_stair():
    put('OlyInt_Stairs_Imperial_6m', 27.55, -8.0, Z0, -90)        # climbs +x to the gallery at z 12
    put('OlyInt_Lampstand_Gold', 26.5, -14.5, Z0)
    put('OlyInt_Lampstand_Gold', 26.5, -1.5, Z0)
    put('OC_Planter_Urn_Olive', 37.5, -14.0, Z0)
    put('OC_Planter_Urn_Olive', 37.5, -2.0, Z0)
    # helix stair: dungeon -> main floor -> upper floor
    put('OlyInt_Stairs_Helix_Open_6m', HELIX[0], HELIX[1], 0.0, 0, tag='')
    put('OlyInt_Stairs_Helix_Open_6m', HELIX[0], HELIX[1], Z0, 0, tag='')


def wings():
    # guard halls either side of the processional corridor (main floor), apartments upstairs
    for x in (-36, -24, 24, 36):
        put('OC_Bench_Marble_3m', x, -46.0, Z0, 0, tag=south_tag(x, -46, False))
        put('OC_Lampstand_Tall_Bronze', x + 3, -35.0, Z0, tag=south_tag(x, -35, False))
    for x in (20, 32, 44):
        put('OlyInt_Kline_Gold', x, -44.5, Z1, 0, tag=south_tag(x, -44, True))
        put('OC_Table_Tripod_Round', x, -42.0, Z1, tag=south_tag(x, -42, True))
        put('OC_Chair_Klismos', x + 2, -41.0, Z1, 0, tag=south_tag(x, -41, True))
    for x in (8, 20, 32):
        put('OlyInt_Kline_Gold', x, -29.5, Z1, 180, tag=south_tag(x, -29, True))
    # west wing (ring A): long hall of the double axes, apartments upstairs
    for y in (-28, -14, 12, 22):
        put('OlyInt_Kline_Gold', -52.5, y, Z1, -90)
        put('OC_Table_Tripod_Round', -50.0, y, Z1)
        put('OC_Lampstand_Tall_Bronze', -44.0, y + 3, Z0)
    for y in (-24, -8, 8, 24):
        put('OC_Statue_Athena_Plinth' if y % 16 else 'OC_Statue_Orator_Plinth', -44.0, y, Z0)
    # north wing: bath (pool in the north-east corner), kitchen hearth, apartments upstairs
    put('OC_Hearth_Round_Bronze', -44, 40, Z0)
    put('OC_Hearth_Round_Bronze', -28, 44, Z0)
    for x in (-12, 20, 30):
        put('OC_Amphora_Large', x, 46.2, Z0)
        put('OlyInt_Kline_Gold', x, 45.0, Z1, 180)
    for x in (36, 44):
        put('OC_Lampstand_Tall_Bronze', x, 36.0, Z0)
    put('OlyInt_Lampstand_Gold', 50, 37.0, Z0)
    # ring B south: hall of columns (main floor)
    for x in (-36, -28, 12, 20, 36):
        put('OC_Peristyle_Column_Ionic_5m', x, -24, Z0, 0, tag=south_tag(x, -24, False))
    # ring B north wings: shrine store / audience rooms
    for x in (-32, -16, 16, 32):
        put('OlyInt_Lampstand_Gold', x, 24.0, Z0)
    put('OlyInt_Table_Banquet_6m', -16, 24, Z1, 0)
    put('OlyInt_Kline_Gold', 16, 24, Z1, 0)


# ------------------------------------------------------------------ the labyrinth (podium storey)
def labyrinth():
    random.seed(7)
    xs, ys = XS, [-44, -36, -28, -20]
    cells = {(x, y) for x in xs for y in ys}
    seen, stack, open_ = set(), [(-4, -44)], set()
    seen.add(stack[0])
    while stack:
        c = stack[-1]
        nb = [(c[0] + dx, c[1] + dy) for dx, dy in ((8, 0), (-8, 0), (0, 8), (0, -8))]
        nb = [n for n in nb if n in cells and n not in seen]
        if not nb:
            stack.pop()
            continue
        n = random.choice(nb)
        open_.add(frozenset((c, n)))
        seen.add(n)
        stack.append(n)
    # a few loops, so it is a labyrinth and not a tree
    for _ in range(6):
        c = random.choice(sorted(cells))
        n = (c[0] + 8, c[1])
        if n in cells:
            open_.add(frozenset((c, n)))
    for x in xs:
        for y in ys:
            if (x + 8, y) in cells and frozenset(((x, y), (x + 8, y))) not in open_:
                put('OlyInt_Wall_8m', x + 4, y, 0, 90, tag='')
            if (x, y + 8) in cells and frozenset(((x, y), (x, y + 8))) not in open_:
                put('OlyInt_Wall_8m', x, y + 4, 0, 0, tag='')
    for x in xs:                                     # dungeon's north wall, under the court wall
        put('OlyInt_Wall_8m', x, -16.4, 0, 180, tag='')
    # storerooms: dead ends get rows of great jars, corridors get lamps
    deg = {c: 0 for c in cells}
    for e in open_:
        for c in e:
            deg[c] += 1
    n = 0
    for c in sorted(cells):
        if deg[c] == 1 and c != HELIX and abs(c[0]) not in (12,) and n < 12:
            n += 1
            for i in (-2.4, 0, 2.4):
                for j in (-1.6, 1.6):
                    put('OC_Amphora_Large', c[0] + i, c[1] + j, 0, tag='')
        elif deg[c] >= 3:
            put('OC_Lampstand_Tall_Bronze', c[0] + 2.5, c[1] + 2.5, 0, tag='')


# ------------------------------------------------------------------ approach
def approach():
    L.tag = 'cut_front'
    put('Palace_Propylon_16m', 0, -48.6, Z0, 0)
    L.block(-9.2, -55.2, 0, 9.2, -48.9, Z0 - 0.02, 'quay')
    for x in (-4, 4):
        put('OlyInt_Floor_8x8', x, -52.0, Z0, 0)
    for sx in (-1, 1):
        for z in (0.0, 2.0, 4.0):
            put('OC_Terrace_Wall_8m', sx * 9.6, -52.0, z, sx * 90)
        put('OC_Brazier_Stone_Pedestal', sx * 7.6, -53.6, Z0)
    L.tag = ''
    put('Olympus_Stairs_Colossal_16m', 0, -65.22, 0, 0, scale=(1.125, 1, 6.0 / 5.47))
    for y in range(-72, -121, -8):
        for x in (-4, 4):
            put('OC_Paving_Street_8x8', x, y)
        for sx in (-1, 1):
            put('OC_Sidewalk_8m', sx * 10, y, 0, sx * 90)
    for y in (-74, -90, -106):
        for sx in (-1, 1):
            put('OC_Lamp_Post_Bronze', sx * 9.2, y, 0, 90)
    for y in (-82, -98, -114):
        for sx in (-1, 1):
            put('OC_Cypress_Tall_6m', sx * 12.5, y)
    for sx in (-1, 1):
        put('OC_Statue_Athena_Plinth', sx * 11.5, -68.0, 0)
        put('OC_Lamp_Post_Bronze', sx * 7.0, -58.0, Z0, 0)


def build():
    podium()
    outer_walls()
    towers()
    court_walls()
    floors()
    inner_walls()
    roofs()
    throne_room()
    great_hall()
    chapel()
    grand_stair()
    wings()
    labyrinth()
    approach()
    return L


if __name__ == '__main__':
    outdir = sys.argv[1]
    shots = sys.argv[2:] or ['complete', 'cutaway', 'throne', 'hall', 'dusk']
    os.makedirs(outdir, exist_ok=True)
    build()
    L.write(os.path.join(outdir, 'olympus_castle_layout.json'))
    print('pieces', len(L.items), flush=True)
    objs = build_scene(L, int(os.environ.get('SAMPLES', 32)))
    CUT = ('cut_roof', 'cut_front', 'cut_deep', 'cut_upper', 'terrain')
    cams = {'complete': ((-128, -150, 88), (2, 0, 8), 34, ()),
            'cutaway': ((-70, -128, 104), (2, -6, 2), 30, CUT),
            'throne': ((-30, -13.5, 9.0), (-30, 14, 10.5), 20, ('cut_roof',)),
            'hall': ((45.5, -30.5, 9.5), (47, 28, 8), 20, ('cut_roof',))}
    order = [s for s in shots if s != 'dusk'] + (['dusk'] if 'dusk' in shots else [])
    for s in order:
        if s == 'dusk':
            dusk(L)
            shoot(os.path.join(outdir, 'olympus_castle_dusk.jpg'), ((-2.5, -122, 1.7), (0, -40, 15), 30), (), objs)
            continue
        loc, tgt, lens, hide = cams[s]
        shoot(os.path.join(outdir, 'olympus_castle_%s.jpg' % s), (loc, tgt, lens), hide, objs)
