"""Olympus model town, laid out on the plan of Priene (4th c. BC Ionian city, the textbook Hippodamian grid):

* a regular street grid of equal blocks (insulae), E-W streets along the contours, N-S streets climbing in stairs;
* the town stepped up the slope in terraces held by retaining walls;
* the agora in the middle with stoas on three sides, open to the main E-W street;
* the long Sacred Stoa on the terrace above the agora's north side;
* the Temple of Athena on its own terrace north-west of the agora, the bouleuterion (council hall) north-east;
* a gymnasium (peristyle court) in the low south of town;
* courtyard houses, two-storey houses and tenement/shop blocks filling the other insulae;
* town walls with square towers and a south gate, and the acropolis (our citadel and palace) on a cliff above the town.

Scaled to the kits' 8 m grid: blocks 24 x 24 m (3 x 3 bays), streets 8 m, block pitch 32 m.

    python model_town.py <out dir> [hero avenue agora]
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from model_common import Layout, build_scene, shoot

L = Layout('Olympus model town on the plan of Priene (Olympus city set + white marble citadel)')
put = L.put

BX = (-64, -32, 0, 32, 64)          # block centres, x
BY = (-64, -32, 0, 32, 64)          # block centres, y
SX = (-80, -48, -16, 16, 48, 80)    # N-S street centre lines
SY = (-80, -48, -16, 16, 48, 80)    # E-W street centre lines
EDGE = (19.4, 51.4)                 # terrace retaining walls (y); each terrace is 2 m higher
CITY = 88.0                         # town wall line
ACRO_Y = 92.0                       # foot of the acropolis cliff


def lvl(y):
    return 2.0 * sum(1 for e in EDGE if y > e)


# ------------------------------------------------------------------ building types (block centre bx, by)
def ring_cells():
    return [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0)]


def perimeter(bx, by, z, storeys, walls, piers=True):
    """walls: function(side, k) -> wall piece for storey 0; side in S,N,W,E; k = -1,0,1 along the side."""
    for st in range(storeys):
        zz = z + 5.0 * st
        for k in (-1, 0, 1):
            for side, (x, y, r) in (('S', (bx + 8 * k, by - 12, 0)), ('N', (bx + 8 * k, by + 12, 180)),
                                    ('W', (bx - 12, by + 8 * k, -90)), ('E', (bx + 12, by + 8 * k, 90))):
                put(walls(side, k, st), x, y, zz, r)
        if piers:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    put('OC_Corner_Pier_5m', bx + sx * 12, by + sy * 12, zz)


def roof_cell(x, y, z, dx, dy, kind):
    if kind == 'terrace':
        put('OC_Roof_Terrace_8x8m', x, y, z)
    elif kind == 'hip' or (dx and dy):
        put('OC_Roof_Hip_8x8m', x, y, z)
    else:
        put('OC_Roof_Gable_8x8m', x, y, z, 0 if dy else 90)


def courtyard_house(bx, by, storeys=1, door='S', shops=(), seed=0):
    """Greek courtyard house: rooms round an open court with an impluvium and four Ionic columns."""
    z = lvl(by)

    def wall(side, k, st):
        if st == 0 and side in shops:
            return 'OC_Wall_Shopfront_8m'
        if st == 0 and side == door and k == 0:
            return 'OC_Wall_Door_8m'
        if st == 0:
            return 'OC_Wall_Window_8m' if (k + seed) % 2 else 'OC_Wall_Plain_8m'
        return 'OC_Wall_Upper_Window_8m' if k != 0 else 'OC_Wall_Wide_Window_8m'
    perimeter(bx, by, z, storeys, wall)
    zr = z + 5.0 * storeys
    for dx, dy in ring_cells():
        roof_cell(bx + 8 * dx, by + 8 * dy, zr, dx, dy, 'gable')
    put('OC_Int_Atrium_Impluvium_8x8', bx, by, z)
    for sx in (-1, 1):
        for sy in (-1, 1):
            put('OC_Peristyle_Column_Ionic_5m', bx + sx * 3.4, by + sy * 3.4, z)
    if storeys == 1:
        put('OC_Planter_Urn_Olive', bx + 2.0, by - 2.0, z)


def tenement(bx, by, storeys=2, roofs='mixed', shops=('S',), seed=0):
    """A fully built insula: two-storey row houses and shops under a mix of flat roof terraces and tiled roofs."""
    z = lvl(by)

    def wall(side, k, st):
        if st == 0 and side in shops:
            return 'OC_Wall_Shopfront_8m' if k != 0 else 'OC_Wall_Door_8m'
        if st == 0:
            return 'OC_Wall_Door_8m' if (k + seed) % 3 == 0 else 'OC_Wall_Window_8m'
        if side in ('S', 'N') and k == (seed % 3) - 1:
            return 'OC_Balcony_8m' if st == 1 else 'OC_Wall_Upper_Window_8m'
        return 'OC_Wall_Upper_Window_8m'
    perimeter(bx, by, z, storeys, wall)
    zr = z + 5.0 * storeys
    for i, (dx, dy) in enumerate([(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]):
        if roofs == 'terrace' or (roofs == 'mixed' and (i + seed) % 3 == 0):
            roof_cell(bx + 8 * dx, by + 8 * dy, zr, dx, dy, 'terrace')
        else:
            roof_cell(bx + 8 * dx, by + 8 * dy, zr, dx, dy, 'gable')


def gymnasium(bx, by):
    """Peristyle exercise court: a stoa on the north side facing south, colonnades round a sanded court, walls outside."""
    z = lvl(by)
    for k in (-1, 0, 1):
        put('OC_Wall_Plain_8m' if k else 'OC_Wall_Door_8m', bx + 8 * k, by - 12, z)
        put('OC_Wall_Relief_8m', bx - 12, by + 8 * k, z, -90)
        put('OC_Wall_Relief_8m', bx + 12, by + 8 * k, z, 90)
        put('OC_Stoa_Bay_8m', bx + 8 * k, by + 12 - 6.3, z)
        put('OC_Stoa_Roof_8m', bx + 8 * k, by + 12 - 6.3 - 0.7, z + 6.84)
    for sx in (-1, 1):
        for sy in (-1, 1):
            put('OC_Corner_Pier_5m', bx + sx * 12, by + sy * 12, z)
    for k in (-1, 0, 1):
        put('OC_Peristyle_Beam_8m', bx + 8 * k, by - 8, z + 4.86, 180)
    for x in (-12, -4, 4, 12):
        put('OC_Peristyle_Column_Ionic_5m', bx + x * 0.92, by - 8, z)
    for x in (-4, 4):
        for y in (-4, 4):
            put('OC_Paving_Agora_8x8', bx + x, by + y - 2, z)
    put('OC_Statue_Orator_Plinth', bx, by - 2, z)
    put('OC_Bench_Marble_3m', bx - 6, by - 3, z, 90)
    put('OC_Bench_Marble_3m', bx + 6, by - 3, z, -90)


def bouleuterion(bx, by):
    """Council hall: tall square hall with a prostyle porch on the street side and a flat roof terrace."""
    z = lvl(by)
    for k in (-1, 0, 1):
        put('OC_Wall_Tall_Plain_8x10m', bx + 8 * k, by - 12, z)
        put('OC_Wall_Tall_Plain_8x10m', bx + 8 * k, by + 12, z, 180)
        put('OC_Wall_Tall_Plain_8x10m', bx - 12, by + 8 * k, z, -90)
        put('OC_Wall_Tall_Plain_8x10m', bx + 12, by + 8 * k, z, 90)
    for sx in (-1, 1):
        for sy in (-1, 1):
            put('OC_Corner_Pier_5m', bx + sx * 12, by + sy * 12, z)
            put('OC_Corner_Pier_5m', bx + sx * 12, by + sy * 12, z + 5)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            roof_cell(bx + 8 * dx, by + 8 * dy, z + 10, dx, dy, 'hip' if (dx, dy) == (0, 0) else 'terrace')
    put('OC_Porch_Prostyle_8m', bx, by - 12.5, z)
    put('OC_Stele_Inscribed', bx - 6, by - 15, z)
    put('OC_Stele_Inscribed', bx + 6, by - 15, z)


def greek_temple(bx, by, z, bays=3):
    """Peripteral Doric temple on a two-step podium, front to the south: 4 columns across (24 m), `bays` x 8 m deep, cella inside,
    pediments front and back, marble-tiled roof. bays=3 is the Temple of Athena; bays=5 the Parthenon on the acropolis."""
    D = 8.0 * bays
    T = z + 2.4
    rows = [by - D / 2 + 4 + 8 * k for k in range(bays)]
    for x in (-8, 0, 8):
        for y in rows:
            put('Olympus_Terrace_8x8', bx + x, y, T)
        for y in [rows[0] - 4] + rows:
            put('Olympus_Terrace_8x8', bx + x, y, T - 1.2)
    yf, yb = by - D / 2 + 1, by + D / 2 - 1
    for x in (-12, -4, 4, 12):
        put('Olympus_Column_Doric_8m', bx + x, yf, T)
        put('Olympus_Column_Doric_8m', bx + x, yb, T)
    y = yf + 8
    while y < yb - 3:
        for sx in (-1, 1):
            put('Olympus_Column_Doric_8m', bx + sx * 12, y, T)
        y += 8
    for x in (-8, 0, 8):
        put('Olympus_Entablature_Doric_8m', bx + x, yf, T + 8)
        put('Olympus_Entablature_Doric_8m', bx + x, yb, T + 8, 180)
    segs = [min(yf + 4 + 8 * k, yb - 4) for k in range(bays)]
    for sx in (-1, 1):
        for y in segs:
            put('Olympus_Entablature_Doric_8m', bx + sx * 12, y, T + 8, sx * 90)
    put('Olympus_Pediment_24m', bx, yf, T + 10.4)
    put('Olympus_Pediment_24m', bx, yb, T + 10.4, 180)
    for k, y in enumerate(segs):
        put('Palace_Roof_Tiled_8m', bx, y, T + 10.4 + 0.012 * k, 90, scale=(1, 1.42, 1))
    for x in (-4, 4):
        put('Olympus_Wall_Cella_8m', bx + x, yf + 5.5, T)
    y = yf + 9.5
    while y < yb - 4:
        for sx in (-1, 1):
            put('Olympus_Wall_Cella_8m', bx + sx * 8, y, T, sx * 90)
        y += 7
    for sx in (-1, 1):
        put('Olympus_Brazier_Gold', bx + sx * 6, rows[0] - 10.5, z)


def temple(bx, by):
    """Temple of Athena Polias, set back 4 m so its lower step stays on the terrace."""
    greek_temple(bx, by + 4.0, lvl(by), 3)


def acropolis():
    """Greek acropolis on the cliff (after the Acropolis of Athens): a three-flight stair cut into the rock on the line of the
    avenue, the Propylaea gate in the south wall, the small Ionic-style temple on the bastion beside it (Athena Nike),
    a colossal Athena, the great Doric temple (Parthenon), a second temple (Erechtheion) and a stoa, all inside square-towered
    walls. No palace: the town's citadel is a sanctuary."""
    Z = 18.0
    for k, (y, z) in enumerate(((ACRO_Y, 4.0), (ACRO_Y + 13.5, 8.5), (ACRO_Y + 27.0, 13.0))):
        put('OC_Terrace_Stairs_Grand_16m', -16, y, z)
    put('OC_Gate_Propylaea_16m', -16, 141, Z)
    put('Palace_Temple_Prostyle', 4, 120, Z, -90)
    for x in (-40, -32):
        put('OC_Brazier_Stone_Pedestal', x, 128, Z)
    # walls with square towers
    W = 'Citadel_Wall_8m'
    for x in (-28, -36, -44):
        put(W, x, 141, Z)
    for x in range(-4, 45, 8):
        put(W, x, 141, Z)
    for sx, r in ((-1, -90), (1, 90)):
        for y in (149, 157, 165, 173, 181):
            put(W, sx * 52, y, Z, r)
    for x in range(-44, 45, 8):
        put(W, x, 189, Z, 180)
    for (x, y, r, top) in ((-52, 141, 0, 'Citadel_Tower_Top_Battlement'), (52, 141, 0, 'Citadel_Tower_Top_Battlement'),
                           (-52, 189, 180, 'Citadel_Tower_Roof_Gable'), (52, 189, 180, 'Citadel_Tower_Roof_Gable')):
        put('Citadel_Tower_Base_10m', x, y, Z, r)
        put('Citadel_Tower_Chamber_6m', x, y, Z + 10, r)
        put(top, x, y, Z + 16, r)
    # inside: Athena, the Parthenon, the Erechtheion, a stoa, the great altar, paving
    put('OC_Statue_Athena_Plinth', -16, 154, Z, 0, scale=(2.2, 2.2, 2.2))
    greek_temple(20, 166, Z, 5)
    put('Palace_Temple_Prostyle', -30, 172, Z)
    for y in (152, 160):
        put('OC_Stoa_Bay_8m', -50.45 + 6.3, y, Z, 90)
        put('OC_Stoa_Roof_8m', -50.45 + 6.3 + 0.7, y, Z + 6.84, 90)
    put('OC_Altar_Horned', -4, 180, Z)
    for x in (-24, -16, -8):
        for y in (148, 156):
            put('OC_Paving_Agora_8x8', x, y, Z)


def agora():
    """Agora: stoas west, south and east round a paved square, open to the main street on the north."""
    z = 0.0
    for y in (-8, 0, 8):                                     # west stoa, facing east
        put('OC_Stoa_Bay_8m', -12 + 6.3, y, z, 90)
        put('OC_Stoa_Roof_8m', -12 + 6.3 + 0.7, y, z + 6.84, 90)
        put('OC_Stoa_Bay_8m', 44 - 6.3, y, z, -90)           # east stoa, facing west
        put('OC_Stoa_Roof_8m', 44 - 6.3 - 0.7, y, z + 6.84, -90)
    for x in (4, 12, 20, 28):                                 # south stoa, facing north
        put('OC_Stoa_Bay_8m', x, -12 + 6.3, z, 180)
        put('OC_Stoa_Roof_8m', x, -12 + 6.3 + 0.7, z + 6.84, 180)
    for x in (4, 12, 20, 28):
        for y in (0, 8):
            put('OC_Paving_Sun_8x8' if (x, y) == (12, 0) else 'OC_Paving_Agora_8x8', x, y, z)
    put('OC_Fountain_Basin_8m', 24, 4, z)
    put('OC_Altar_Horned', 12, 0, z)
    put('OC_Statue_Athena_Plinth', 4, 6, z)
    put('OC_Statue_Orator_Plinth', 30, 9, z)
    put('OC_Bench_Exedra_Curved', 4, -2, z)
    for x in (18, 30):
        put('OC_Market_Stall_4m', x, -2, z, 180)
    put('OC_Plinth_Tall_2m', 20, 11, z)
    # Sacred Stoa on the terrace above, facing the agora across the main street
    zz = lvl(24)
    for x in (-8, 0, 8, 16, 24, 32, 40):
        put('OC_Stoa_Bay_8m', x, 21.6, zz)
        put('OC_Stoa_Roof_8m', x, 21.6 - 0.7, zz + 6.84)
    put('OC_Stoa_Corner_Column_5m', -12.6, 20.4, zz)
    put('OC_Stoa_Corner_Column_5m', 44.6, 20.4, zz)
    # behind the Sacred Stoa: a quiet precinct with cypresses
    for x in (-4, 12, 28):
        put('OC_Cypress_Tall_6m', x, 36, zz)
        put('OC_Cypress_Tall_6m', x + 8, 40, zz)
    put('OC_Altar_Horned', 20, 36, zz)


def streets():
    seen = set()

    def tile(x, y):
        if (x, y) in seen:
            return
        seen.add((x, y))
        put('OC_Paving_Street_8x8', x, y, lvl(y))
    for x in SX:
        for y in range(-84 + 4, 84, 8):
            tile(x, y)
    for y in SY:
        for x in range(-84 + 4, 84, 8):
            if y == 16 and -12 < x < 44:
                continue          # the main street in front of the agora is the agora's own paving
            tile(x, y)
    for x in (-8, 0, 8, 16, 24, 32, 40):
        put('OC_Paving_Agora_8x8', x, 16, 0)
    # terraces: retaining walls with a stair at every N-S street
    for e in EDGE:
        z = lvl(e - 1)
        for x in range(-84 + 4, 84, 8):
            if x in SX:
                put('OC_Terrace_Stairs_8m', x, e - 4, z)
            else:
                put('OC_Terrace_Wall_8m', x, e, z)
    # street lamps and fountains at crossings
    for x in SX[1:-1]:
        for y in SY[1:-1]:
            if (x, y) in ((16, 16),):
                continue
            put('OC_Lamp_Post_Bronze', x + 3.4, y - 3.4, lvl(y - 3.4))
    for (x, y) in ((-48, -48), (48, -16), (-48, 48), (16, -48)):
        put('OC_Well_Head_Round', x, y, lvl(y))
    put('OC_Fountain_Nymphaeum_8m', -48, -60.5, 0, 0)
    for y in range(-76, 77, 16):                       # the avenue up to the acropolis stair is lamp-lit
        if (y + 16) % 32:
            put('OC_Lamp_Post_Bronze', -16 + 3.2 * (1 if (y // 16) % 2 else -1), y, lvl(y), 90)


def terrain():
    for i, e in enumerate(EDGE):
        top = 2.0 * (i + 1) - 0.06
        y1 = EDGE[i + 1] if i + 1 < len(EDGE) else ACRO_Y
        L.block(-CITY - 2, e, -0.1, CITY + 2, y1, top, 'fill')
    # acropolis cliff, with the stair notch on the line of the avenue (x = -16)
    L.block(-54, ACRO_Y, -0.1, -24.3, 196, 18.0, 'rock')
    L.block(-7.7, ACRO_Y, -0.1, 54, 196, 18.0, 'rock')
    L.block(-24.3, ACRO_Y + 40.5, -0.1, -7.7, 196, 18.0, 'rock')
    for y0, y1, top in ((ACRO_Y, ACRO_Y + 13.5, 3.94), (ACRO_Y + 13.5, ACRO_Y + 27, 8.5), (ACRO_Y + 27, ACRO_Y + 40.5, 13.0)):
        L.block(-24.3, y0, -0.1, -7.7, y1, top, 'rock')
    L.block(-54, ACRO_Y - 6, -0.1, -34, ACRO_Y, 9.0, 'rock')
    L.block(30, ACRO_Y - 4, -0.1, 50, ACRO_Y, 12.0, 'rock')


def town_walls():
    W = 'Citadel_Wall_8m'
    for x in range(-80, 81, 8):                        # south wall with the main gate on the avenue
        if x == -16:
            put('Citadel_Tower_Gatehouse_10m', x, -CITY, 0)
            put('Citadel_Tower_Chamber_6m', x, -CITY, 10)
            put('Citadel_Tower_Top_Battlement', x, -CITY, 16)
        else:
            put(W, x, -CITY, 0)
    for sx, r in ((-1, -90), (1, 90)):
        for y in range(-80, 81, 8):
            if y == 16:
                put('Citadel_Tower_Base_10m', sx * CITY, y, lvl(y), r)
                put('Citadel_Tower_Chamber_6m', sx * CITY, y, lvl(y) + 10, r)
                put('Citadel_Tower_Roof_Gable', sx * CITY, y, lvl(y) + 16, r)
            else:
                put(W, sx * CITY, y, lvl(y), r)
    for x in (-80, -72, -64, 64, 72, 80):            # north wall to the foot of the cliff
        put(W, x, CITY, lvl(CITY), 180)
    for (x, y) in ((-CITY, -CITY), (CITY, -CITY), (-CITY, CITY), (CITY, CITY)):
        put('Citadel_Tower_Base_10m', x, y, lvl(y))
        put('Citadel_Tower_Chamber_6m', x, y, lvl(y) + 10)
        put('Citadel_Tower_Top_Battlement', x, y, lvl(y) + 16)
    put('OC_Cypress_Tall_6m', -26, -96)
    put('OC_Cypress_Tall_6m', -6, -96)


# ------------------------------------------------------------------ the plan
def town():
    plan = {
        (-64, -64): lambda: courtyard_house(-64, -64, 1, 'N', seed=1),
        (-32, -64): lambda: courtyard_house(-32, -64, 2, 'E', shops=('E',), seed=0),
        (0, -64): lambda: tenement(0, -64, 2, 'mixed', shops=('W', 'N'), seed=2),
        (32, -64): lambda: courtyard_house(32, -64, 1, 'N', seed=2),
        (64, -64): lambda: gymnasium(64, -64),
        (-64, -32): lambda: tenement(-64, -32, 2, 'gable', shops=('E',), seed=1),
        (-32, -32): lambda: courtyard_house(-32, -32, 1, 'E', shops=('E',), seed=1),
        (0, -32): lambda: tenement(0, -32, 2, 'terrace', shops=('W', 'N'), seed=0),
        (32, -32): lambda: courtyard_house(32, -32, 2, 'N', shops=('N',), seed=1),
        (64, -32): lambda: tenement(64, -32, 2, 'mixed', shops=('N',), seed=1),
        (-64, 0): lambda: courtyard_house(-64, 0, 1, 'N', seed=0),
        (-32, 0): lambda: tenement(-32, 0, 2, 'mixed', shops=('E', 'N'), seed=0),
        (64, 0): lambda: courtyard_house(64, 0, 2, 'W', shops=('W',), seed=2),
        (-64, 32): lambda: courtyard_house(-64, 32, 1, 'S', seed=1),
        (-32, 32): lambda: temple(-32, 32),
        (64, 32): lambda: bouleuterion(64, 32),
        (-64, 64): lambda: tenement(-64, 64, 2, 'gable', shops=(), seed=2),
        (-32, 64): lambda: courtyard_house(-32, 64, 2, 'S', seed=0),
        (0, 64): lambda: courtyard_house(0, 64, 1, 'S', seed=2),
        (32, 64): lambda: tenement(32, 64, 2, 'mixed', shops=('S',), seed=1),
        (64, 64): lambda: courtyard_house(64, 64, 1, 'S', seed=1),
    }
    for f in plan.values():
        f()
    agora()
    streets()
    town_walls()
    terrain()
    acropolis()


if __name__ == '__main__':
    town()
    outdir = sys.argv[1]
    shots = sys.argv[2:] or ['aerial', 'agora', 'hero']
    os.makedirs(outdir, exist_ok=True)
    L.write(os.path.join(outdir, 'olympus_town_layout.json'))
    objs = build_scene(L, int(os.environ.get('SAMPLES', 48)), sun=(-50, 0, 36))
    cams = {'aerial': ((-150, -205, 125), (2, 22, 8), 34),
            'agora': ((24, -3.5, 1.9), (-22, 32, 9), 22),
            'hero': ((-16, -30, 1.7), (-16, 140, 20), 32)}
    for s_ in [x for x in shots if x != 'hero']:
        shoot(os.path.join(outdir, 'olympus_town_%s.jpg' % s_), cams[s_], (), objs)
    if 'hero' in shots:                       # the hero shot: dusk, eye level up the lamp-lit avenue to the acropolis
        from model_common import dusk
        dusk(L)
        shoot(os.path.join(outdir, 'olympus_town_hero.jpg'), cams['hero'], (), objs)
