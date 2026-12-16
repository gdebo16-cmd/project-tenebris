"""Hearths, furniture, trophies, clutter for the orc interior kit. Pivot at the middle of the footprint on the floor (wall pieces: at the wall)."""
from lib import *


# ---------------------------------------------------------------- fire
def cauldron_on(P, x, y, z_top, ctx=None):
    lathe(P, (x, y, z_top - 0.55), [(0.0, 0.0), (0.25, 0.01), (0.36, 0.15), (0.42, 0.32), (0.4, 0.46), (0.37, 0.5), (0.33, 0.5), (0.35, 0.45), (0.38, 0.32),
                                    (0.34, 0.15), (0.2, 0.03), (0.0, 0.03)][:-1] + [(0.0, 0.03)], 'iron', seg=18, wob=0.01)
    ring_beam(P, (x, y), 0.4, z_top - 0.08, 0.05, 'iron', n=14)


def war_hearth():
    """Stone hearth against a wall (wall at y = 0, room on +y). 3 m wide, chimney breast to the 3 m ceiling, firebox with fire dogs and logs,
    skull mantel, tusk pair, hide hangings. Place against Wall_Plank_* or Wall_Stone_*."""
    P = Piece('SM_OrcI_War_Hearth_Wall_3m')
    Q = Piece('h', seed=7)
    # stone breast: three stacked zones, boulders in the orc cyclopean style
    Q.stone_wall(-1.5, 1.5, 0, 1.0, 1.2, holes=[(-0.75, 0.75, 0.0, 0.95)])
    Q.stone_wall(-1.3, 1.3, 1.0, 1.35, 1.1)
    Q.stone_wall(-1.0, 1.0, 1.35, H, 0.95)
    for part_ in (Q,):
        # rotate so the stone's thickness runs along y, offset so the back is on the wall
        P.absorb(part_, 0, 0.6, 0)
    # hearth slab and fire dogs
    P.blk((0, 0.75, 0.04), (3.4, 1.5, 0.12), 'stone', bevel=0.05, lump=0.01, res=0.5, wonky=0.02, chips=0.05)
    P.blk((0, 0.28, 0.1), (1.5, 0.5, 0.1), 'stone', bevel=0.04, lump=0.01, res=0.5, wonky=0.02)    # ash bed
    for sx in (-1, 1):
        P.blk((sx * 0.5, 0.55, 0.28), (0.08, 0.08, 0.5), 'iron', bevel=0.02, res=0.5)
        P.blk((sx * 0.5, 0.3, 0.17), (0.08, 0.6, 0.06), 'iron', bevel=0.02, res=0.5)
        sweep(P, [(sx * 0.5, 0.55, 0.5), (sx * 0.5, 0.6, 0.58), (sx * 0.5, 0.52, 0.66)], 0.08, 0.05, 'iron')
    ell(P, (0, 0.3, 0.17), (0.55, 0.22, 0.03), 'glow', amp=0.2, n=(12, 6))
    for k in range(5):                                       # burnt logs
        P.beam((-0.45 + k * 0.05, 0.1, 0.19 + k * 0.1 * (k % 2)), (0.45 - k * 0.04, 0.48 + 0.02 * k, 0.3 + 0.07 * k), 0.15, 'timber')
    # crane arm with cauldron
    P.blk((-0.62, 0.52, 0.8), (0.1, 0.1, 1.55), 'iron', bevel=0.02, res=0.5, wonky=0.003)
    sweep(P, [(-0.62, 0.52, 1.5), (-0.3, 0.5, 1.55), (0.1, 0.45, 1.52)], 0.08, 0.06, 'iron')
    P.blk((0.1, 0.45, 1.3), (0.03, 0.03, 0.4), 'iron', bevel=0.01, res=0.5)
    cauldron_on(P, 0.1, 0.45, 1.15)
    # timber mantel, skull and tusks
    P.blk((0, 0.82, 1.38), (2.9, 0.4, 0.2), 'timber', bevel=0.05, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
    for sx in (-1, 1):
        P.blk((sx * 1.2, 0.8, 1.2), (0.3, 0.3, 0.3), 'timber', bevel=0.05, res=0.5, wonky=0.006)    # corbels
        tusk(P, (sx * 1.35, 0.9, 1.45), (sx * 0.3, 0.3, 1), (sx, 0.3, 0.3), 0.8, 0.12)
    x = -1.3
    while x < 1.4:
        spike(P, (x, 1.02, 1.28), (x, 1.02, 0.98), 0.24, 'hide')
        x += 0.34
    skull(P, (0, 0.88, 1.58), 1.0, scale=1.3)
    # stone shelf on the chimney breast with bone cups
    for z, sx_ in ((2.2, 1), (2.2, -1)):
        hide_sheet(P, (sx_ * 0.62, 0.95, z), 0.4, 0.8, mat='fabric', basis=((1, 0, 0), (0, 1, 0), (0, 0, 1)), amp=0.025, edge=0.1)
    # chimney hood: sloped timber plank hood where the breast meets the ceiling
    return P


def skull(P, c, s=1.0, scale=1.0, face=(0, 1, 0), tusks=True):
    """Boar/beast skull, ~0.4 m: lumpy cranium, long snout, eye sockets, two curving tusks."""
    fx, fy, fz = Vector(face).normalized()
    ax = Vector((fy, -fx, 0)).normalized() if abs(fz) < 0.9 else Vector((1, 0, 0))
    az = Vector((0, 0, 1))
    ay = Vector((fx, fy, fz))
    sc = s * scale
    basis = (ax, ay, az)
    cc = Vector(c)
    ell(P, cc, (0.15 * sc, 0.17 * sc, 0.13 * sc), 'bone', basis=basis, amp=0.1)
    ell(P, cc + ay * 0.2 * sc - az * 0.03 * sc, (0.09 * sc, 0.16 * sc, 0.075 * sc), 'bone', basis=basis, amp=0.07)
    for sx in (-1, 1):
        ell(P, cc + ay * 0.1 * sc + ax * sx * 0.075 * sc + az * 0.03 * sc, (0.045 * sc, 0.04 * sc, 0.045 * sc), 'iron', basis=basis, n=(8, 6))     # sockets
        if tusks:
            base = cc + ay * 0.3 * sc + ax * sx * 0.07 * sc - az * 0.05 * sc
            tusk(P, base, ay * 0.3 + ax * sx * 0.5 - az * 0.3, ay * 0.1 + az * 1.0 + ax * sx * 0.3, 0.3 * sc, 0.045 * sc)


def hall_fire_pit():
    """Central longhouse fire: stone ring, raked embers bed, log tripod with cauldron, two bone-and-timber spit forks. 2.6 m across."""
    P = Piece('SM_OrcI_Hall_Fire_Pit')
    n = 14
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s_ = math.cos(a), math.sin(a)
        P.blk((1.1 * c, 1.1 * s_, 0.16), (0.5, 0.36, 0.34), 'stone', basis=((-s_, c, 0), (c, s_, 0), (0, 0, 1)), bevel=0.06, lump=0.02, res=0.4,
              wonky=0.04, chips=0.08)
    lathe(P, (0, 0, 0.0), [(0.0, 0.0), (0.95, 0.0), (0.95, 0.12), (0.7, 0.14), (0.3, 0.16), (0.0, 0.16)], 'stone', seg=24, wob=0.04)
    lathe(P, (0, 0, 0.1), [(0.0, 0.0), (0.6, 0.0), (0.55, 0.05), (0.0, 0.07)], 'glow', seg=16, wob=0.08)
    for k in range(7):
        a = k * 0.9
        P.beam((0.45 * math.cos(a), 0.45 * math.sin(a), 0.22), (0.1 * math.cos(a + 1), 0.1 * math.sin(a + 1), 0.34), 0.13, 'timber')
    for k in range(3):                                           # tripod
        a = k * 2 * math.pi / 3 + 0.3
        P.beam((1.2 * math.cos(a), 1.2 * math.sin(a), 0.0), (0.05 * math.cos(a), 0.05 * math.sin(a), 2.3), 0.12, 'timber')
    P.blk((0, 0, 2.2), (0.3, 0.3, 0.18), 'hide', bevel=0.04, lump=0.01, res=0.5)
    P.blk((0, 0, 1.55), (0.025, 0.025, 1.4), 'iron', bevel=0.01, res=0.5)
    cauldron_on(P, 0, 0, 1.0)
    for sx in (-1, 1):
        P.blk((sx * 1.3, 0, 0.55), (0.16, 0.16, 1.1), 'timber', bevel=0.03, lump=0.005, res=0.5, wonky=0.008, chips=0.02)
        tusk(P, (sx * 1.3, 0, 1.05), (0, 0, 1), (-sx * 0.2, 0, 0.5), 0.4, 0.08)
    return P


def brazier():
    P = Piece('SM_OrcI_Brazier_Standing')
    for k in range(3):
        a = k * 2 * math.pi / 3
        sweep(P, [(0.38 * math.cos(a), 0.38 * math.sin(a), 0.0), (0.2 * math.cos(a), 0.2 * math.sin(a), 0.55), (0.1 * math.cos(a), 0.1 * math.sin(a), 0.95)], 0.07, 0.05, 'iron')
    lathe(P, (0, 0, 0.9), [(0.0, 0.0), (0.2, 0.02), (0.36, 0.14), (0.42, 0.22), (0.4, 0.22), (0.34, 0.14), (0.0, 0.1)], 'iron', seg=16, wob=0.015)
    ring_beam(P, (0, 0), 0.4, 1.12, 0.04, 'iron', n=14)
    for k in range(4):
        P.beam((0.1 * math.cos(k * 1.6), 0.1 * math.sin(k * 1.6), 1.02), (0.0, 0.0, 1.14), 0.11, 'timber')
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.5
        tusk(P, (0.36 * math.cos(a), 0.36 * math.sin(a), 1.1), (math.cos(a) * 0.3, math.sin(a) * 0.3, 1), (math.cos(a), math.sin(a), 0.4), 0.3, 0.05)
    return P


def torch_sconce():
    P = Piece('SM_OrcI_Sconce_Torch_Wall')
    P.blk((0, 0.03, 1.8), (0.3, 0.06, 0.4), 'timber', bevel=0.02, lump=0.004, res=0.5, wonky=0.005)
    sweep(P, [(0, 0.06, 1.7), (0, 0.22, 1.75), (0, 0.32, 1.95)], 0.07, 0.06, 'iron')
    ell(P, (0, 0.32, 2.05), (0.075, 0.075, 0.16), 'hide', amp=0.15)
    spike(P, (0, 0.32, 2.15), (0, 0.32, 2.3), 0.11, 'iron')
    ring_beam(P, (0, 0.32), 0.09, 1.93, 0.03, 'iron', n=8)
    return P


def chandelier():
    """Hanging bone-and-timber wheel with seven candle cups and tusks, on three chains. Hung from z = 3 (pivot at its top)."""
    P = Piece('SM_OrcI_Chandelier_Bone_Wheel')
    z = -0.9
    ring_beam(P, (0, 0), 0.7, z, 0.1, 'timber', n=20, hh=0.12)
    for k in range(3):
        a = k * 2 * math.pi / 3
        P.beam((0, 0, 0), (0.7 * math.cos(a), 0.7 * math.sin(a), z), 0.025, 'iron')
        P.beam((0, 0, z + 0.0), (0.7 * math.cos(a), 0.7 * math.sin(a), z), 0.07, 'timber')
    for k in range(7):
        a = 2 * math.pi * k / 7
        x, y = 0.7 * math.cos(a), 0.7 * math.sin(a)
        lathe(P, (x, y, z + 0.05), [(0.0, 0.0), (0.06, 0.0), (0.07, 0.04), (0.05, 0.05), (0.0, 0.05)], 'iron', seg=8)
        P.blk((x, y, z + 0.17), (0.05, 0.05, 0.22), 'bone', bevel=0.015, res=0.5, wonky=0.004)
        tusk(P, (x, y, z - 0.05), (math.cos(a) * 0.4, math.sin(a) * 0.4, -0.7), (math.cos(a) * 0.6, math.sin(a) * 0.6, -0.5), 0.22, 0.05)
    P.blk((0, 0, 0.0), (0.18, 0.18, 0.14), 'iron', bevel=0.03, res=0.5)
    for k in range(6):
        P.blk((0, 0, -0.1 - k * 0.1), (0.05 if k % 2 else 0.04, 0.03 if k % 2 else 0.05, 0.1), 'iron', bevel=0.01, res=0.6)
    return P


# ---------------------------------------------------------------- furniture
def table_long():
    P = Piece('SM_OrcI_Table_Long_3m')
    P.blk((0, 0, 0.86), (3.0, 0.9, 0.12), 'timber', bevel=0.04, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
    for y in (-0.15, 0.15, 0.4):
        P.blk((0, y * 0.9, 0.925), (2.98, 0.012, 0.02), 'iron', bevel=0.004, res=0.9)
    for sx in (-1, 1):
        x = sx * 1.2
        for sy in (-1, 1):
            P.blk((x, sy * 0.32, 0.4), (0.14, 0.14, 0.8), 'timber', bevel=0.03, lump=0.005, res=0.5, wonky=0.006, chips=0.02)
        P.blk((x, 0, 0.78), (0.14, 0.78, 0.1), 'timber', bevel=0.03, res=0.5, wonky=0.005)
        P.blk((x, 0, 0.22), (0.1, 0.7, 0.08), 'timber', bevel=0.02, res=0.5)
    P.beam((-1.2, 0, 0.3), (1.2, 0, 0.3), 0.1, 'timber')
    return P


def bench_long():
    P = Piece('SM_OrcI_Bench_Long_3m')
    P.blk((0, 0, 0.45), (3.0, 0.34, 0.09), 'timber', bevel=0.035, lump=0.006, res=0.4, wonky=0.008, chips=0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.beam((sx * 1.2 + sx * 0.06, sy * 0.1, 0.0), (sx * 1.2, sy * 0.13, 0.42), 0.09, 'timber')
    P.beam((-1.2, 0, 0.2), (1.2, 0, 0.2), 0.06, 'timber')
    return P


def stool():
    P = Piece('SM_OrcI_Stool_Round')
    lathe(P, (0, 0, 0.38), [(0, 0), (0.22, 0), (0.23, 0.06), (0.2, 0.08), (0, 0.08)], 'timber', seg=14, wob=0.03)
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.4
        P.beam((0.17 * math.cos(a), 0.17 * math.sin(a), 0.4), (0.24 * math.cos(a), 0.24 * math.sin(a), 0.0), 0.06, 'timber')
    hide_sheet(P, (0, 0, 0.465), 0.36, 0.36, basis=((1, 0, 0), (0, 0, 1), (0, 1, 0)), amp=0.01, thick=0.015, nx=4, ny=4)
    return P


def throne():
    """Chieftain's high seat: tall carved back with a skull crown, tusk arms, hide cushion, raised on a stone-and-timber dais step."""
    P = Piece('SM_OrcI_Chair_Chieftain')
    P.blk((0, 0, 0.1), (1.5, 1.4, 0.2), 'stone', bevel=0.05, lump=0.01, res=0.4, wonky=0.02, chips=0.06)
    P.blk((0, 0.0, 0.5), (0.9, 0.8, 0.14), 'timber', bevel=0.04, lump=0.006, res=0.5, wonky=0.008)
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.blk((sx * 0.4, sy * 0.35, 0.34), (0.12, 0.12, 0.3), 'timber', bevel=0.03, res=0.5, wonky=0.005)
        P.blk((sx * 0.46, -0.3, 1.55), (0.18, 0.3, 2.3), 'timber', bevel=0.05, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
        P.blk((sx * 0.46, 0.0, 0.85), (0.1, 0.7, 0.1), 'timber', bevel=0.03, res=0.5)           # arm
        tusk(P, (sx * 0.46, 0.34, 0.85), (0, 1, 0.1), (sx * 0.15, 0.6, 0.5), 0.36, 0.08)
        tusk(P, (sx * 0.46, -0.3, 2.65), (sx * 0.2, 0, 1), (sx, 0, 0.3), 0.9, 0.14)
    P.blk((0, -0.34, 1.3), (0.8, 0.1, 1.5), 'timber', bevel=0.04, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
    for k in range(5):                                          # carved vertical ribs
        P.blk((-0.32 + k * 0.16, -0.27, 1.3), (0.05, 0.05, 1.3), 'timber', bevel=0.015, res=0.6, wonky=0.003)
    P.blk((0, -0.3, 2.1), (0.84, 0.14, 0.14), 'timber', bevel=0.04, res=0.5)
    skull(P, (0, -0.3, 2.3), 1.0, scale=1.5, face=(0, 1, 0))
    hide_sheet(P, (0, -0.2, 1.5), 0.7, 1.0, mat='fur', basis=((1, 0, 0), (0, 1, 0), (0, 0, 1)), amp=0.03, edge=0.1)
    ell(P, (0, 0.05, 0.62), (0.4, 0.34, 0.07), 'fur', amp=0.1)
    fur_surface(P, 0, 0.05, 0.64, 0.4, 0.34, h=0.07, rings=12, segs=44)
    return P


def bed_platform():
    """Plank bed on a timber frame: straw tick, a thick fur pile with a draped wool blanket and a rolled fur bolster, tusk bedposts."""
    P = Piece('SM_OrcI_Bed_Fur_Platform')
    P.blk((0, 0, 0.3), (2.1, 1.2, 0.12), 'timber', bevel=0.04, lump=0.006, res=0.5, wonky=0.01, chips=0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.blk((sx * 0.95, sy * 0.52, 0.14), (0.14, 0.14, 0.3), 'timber', bevel=0.03, res=0.5, wonky=0.006)
        P.blk((sx * 1.03, 0, 0.55), (0.1, 1.2, 0.45), 'timber', bevel=0.04, lump=0.006, res=0.5, wonky=0.01)
    for sy in (-1, 1):
        P.blk((0, sy * 0.6, 0.42), (2.0, 0.08, 0.14), 'timber', bevel=0.03, res=0.5, wonky=0.006)
    # straw tick, stuffed and lumpy, with loose straws poking out
    ell(P, (0.0, 0, 0.45), (0.95, 0.52, 0.09), 'straw', amp=0.15, n=(18, 8))
    for k in range(60):
        x, y = P.r.uniform(-0.9, 0.9), P.r.uniform(-0.5, 0.5)
        spike(P, (x, y, 0.5), (x + P.r.uniform(-0.15, 0.15), y + P.r.uniform(-0.15, 0.15), 0.52 + P.r.uniform(0, 0.02)), 0.015, 'straw')
    # fur pile (two pelts) and a wool blanket folded over the foot
    ell(P, (0.15, 0, 0.55), (0.8, 0.46, 0.05), 'fur', amp=0.15, n=(18, 8))
    fur_surface(P, 0.15, 0, 0.57, 0.8, 0.46, h=0.11, rings=22, segs=80, droop=0.06)
    hide_sheet(P, (0.62, 0, 0.7), 0.7, 1.0, mat='fabric', basis=((1, 0, 0), (0, 0, 1), (0, 1, 0)), amp=0.05, thick=0.025, nx=10, ny=10)
    P.blk((0.62, 0, 0.62), (0.7, 1.0, 0.03), 'fabric', bevel=0.01, lump=0.02, res=0.3, wonky=0.02)
    # rolled fur bolster at the head
    lathe(P, (-0.75, -0.3, 0.7), [(0, 0), (0.0, 0)], 'fur', seg=3) if False else None
    ell(P, (-0.78, 0, 0.66), (0.2, 0.42, 0.13), 'fur', amp=0.12, n=(14, 8))
    fur_surface(P, -0.78, 0, 0.74, 0.19, 0.4, h=0.05, rings=8, segs=30)
    for sy in (-1, 1):
        tusk(P, (1.03, sy * 0.55, 0.78), (0, 0, 1), (0.6, 0, 0.2), 0.35, 0.06)
    return P

def bunk():
    P = Piece('SM_OrcI_Bunk_Fur_Double')
    for z in (0.35, 1.45):
        P.blk((0, 0, z), (2.0, 0.95, 0.1), 'timber', bevel=0.035, lump=0.006, res=0.5, wonky=0.008, chips=0.02)
        ell(P, (0.0, 0, z + 0.1), (0.9, 0.4, 0.07), 'straw', amp=0.15, n=(14, 7))
        ell(P, (0.05, 0, z + 0.17), (0.82, 0.38, 0.04), 'fur', amp=0.12, n=(14, 7))
        fur_surface(P, 0.05, 0, z + 0.18, 0.82, 0.38, h=0.09, rings=16, segs=60, droop=0.04)
        ell(P, (-0.75, 0, z + 0.22), (0.17, 0.32, 0.09), 'fur', amp=0.1, n=(12, 7))
        hide_sheet(P, (0.5, 0, z + 0.27), 0.7, 0.8, mat='fabric', basis=((1, 0, 0), (0, 0, 1), (0, 1, 0)), amp=0.04, thick=0.02, nx=8, ny=8)
        for sy in (-1, 1):
            P.blk((0, sy * 0.48, z + 0.12), (2.0, 0.06, 0.2), 'timber', bevel=0.02, res=0.5, wonky=0.005)
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.blk((sx * 0.98, sy * 0.46, 1.0), (0.14, 0.14, 2.0), 'timber', bevel=0.035, lump=0.005, res=0.5, wonky=0.007, chips=0.02)
    for k in range(4):
        P.blk((-1.0, 0.5, 0.45 + k * 0.28), (0.07, 0.09, 0.06), 'timber', bevel=0.015, res=0.6)
    return P

def chest():
    P = Piece('SM_OrcI_Chest_Iron_Bound')
    P.blk((0, 0, 0.27), (1.0, 0.55, 0.5), 'timber', bevel=0.035, lump=0.006, res=0.4, wonky=0.008, chips=0.02)
    # domed lid
    for k in range(7):
        a0, a1 = math.pi * k / 7, math.pi * (k + 1) / 7
        P.shade = (P.r.uniform(0.8, 1),) * 3
        P.quad([(-0.5, 0.27 * math.cos(a0), 0.52 + 0.17 * math.sin(a0)), (0.5, 0.27 * math.cos(a0), 0.52 + 0.17 * math.sin(a0)),
                (0.5, 0.27 * math.cos(a1), 0.52 + 0.17 * math.sin(a1)), (-0.5, 0.27 * math.cos(a1), 0.52 + 0.17 * math.sin(a1))][::-1], 'timber')
    P.quad([(-0.5, -0.27, 0.52), (-0.5, 0.27, 0.52), (-0.5, 0.0, 0.69)], 'timber')
    P.quad([(0.5, 0.27, 0.52), (0.5, -0.27, 0.52), (0.5, 0.0, 0.69)], 'timber')
    for x in (-0.38, 0.38):
        P.blk((x, 0, 0.27), (0.07, 0.6, 0.52), 'iron', bevel=0.02, res=0.4, wonky=0.003)
        P.blk((x, -0.285, 0.54), (0.07, 0.03, 0.22), 'iron', bevel=0.01, res=0.5)
    P.blk((0, -0.29, 0.45), (0.14, 0.04, 0.16), 'iron', bevel=0.02, res=0.5)
    return P


def shelf_wall():
    """A 2 m wall shelf (two boards on carved brackets) with pots, a skull and a candle stub. Back against the wall at y = 0."""
    P = Piece('SM_OrcI_Shelf_Wall_2m')
    for z in (1.4, 1.95):
        P.blk((0, 0.16, z), (2.0, 0.3, 0.06), 'timber', bevel=0.02, lump=0.004, res=0.5, wonky=0.006, chips=0.01)
        for sx in (-0.8, 0.8):
            sweep(P, [(sx, 0.02, z - 0.34), (sx, 0.08, z - 0.12), (sx, 0.26, z - 0.03)], 0.08, 0.06, 'timber', up=(1, 0, 0))
    for x, z, r_ in ((-0.7, 1.43, 0.11), (-0.35, 1.43, 0.08)):
        lathe(P, (x, 0.16, z), [(0, 0), (r_ * 0.7, 0), (r_, r_ * 1.0), (r_ * 0.7, r_ * 1.9), (r_ * 0.8, r_ * 2.2), (0, r_ * 2.0)], 'pottery', seg=12, wob=0.03)
    skull(P, (0.4, 0.17, 1.55), 1.0, scale=0.6, face=(0, 1, 0), tusks=False)
    lathe(P, (-0.1, 0.16, 1.98), [(0, 0), (0.05, 0), (0.05, 0.12), (0.03, 0.14), (0, 0.13)], 'bone', seg=8, wob=0.05)
    for x in (0.0, 0.55):
        lathe(P, (x - 0.3, 0.16, 1.98), [(0, 0), (0.09, 0), (0.1, 0.12), (0.08, 0.22), (0, 0.22)], 'pottery', seg=10, wob=0.04)
    return P


def barrel_open():
    P = Piece('SM_OrcI_Barrel_Water')
    prof = [(0.0, 0.0), (0.33, 0.0), (0.38, 0.2), (0.41, 0.45), (0.38, 0.7), (0.33, 0.9), (0.31, 0.9), (0.31, 0.88), (0.0, 0.88)]
    lathe(P, (0, 0, 0), prof, 'timber', seg=16, wob=0.012)
    for z, rr in ((0.12, 0.35), (0.35, 0.41), (0.68, 0.39)):
        ring_beam(P, (0, 0), rr + 0.01, z, 0.04, 'iron', n=14, hh=0.05)
    lathe(P, (0, 0, 0.84), [(0, 0), (0.3, 0.0), (0.3, 0.02), (0, 0.02)], 'iron', seg=12)   # water surface stand-in
    return P


def rug():
    """Bear-skin rug, 2 x 3 m: a lumpy pelt outline of thick fur tufts (several thousand), longer fur in the middle, a combed fringe, paws, a head with a skull face."""
    P = Piece('SM_OrcI_Rug_Fur_Bear_2x3')
    # underside skin (lumpy, slightly thick) and the pelt on top
    ell(P, (0, 0, 0.012), (1.0, 1.45, 0.02), 'fur', amp=0.08, n=(24, 8))
    fur_surface(P, 0, -0.1, 0.02, 0.97, 1.32, h=0.1, rings=44, segs=150)
    fur_patch(P, 0, -0.1, 0.02, 0.9, 1.25, h=0.07, density=700)
    for sx, sy in ((-1, 1), (1, 1), (-1, -1), (1, -1)):            # paws splayed out of the pelt
        ang = math.atan2(sy * 1.0, sx * 0.6)
        ell(P, (sx * 0.9, sy * 1.0 - 0.1, 0.03), (0.22, 0.28, 0.035), 'fur', amp=0.1, n=(12, 6))
        fur_surface(P, sx * 0.9, sy * 1.0 - 0.1, 0.05, 0.22, 0.28, h=0.05, rings=10, segs=36)
        for k in (-1, 0, 1):                                         # claws
            spike(P, (sx * 0.9 + k * 0.07, sy * 1.0 - 0.1 + sy * 0.25, 0.04), (sx * 0.9 + k * 0.08, sy * 1.0 - 0.1 + sy * 0.4, 0.035), 0.045, 'bone')
    # head at the +y end: skull, ears, tusk-like canines, fur ruff
    ell(P, (0, 1.38, 0.1), (0.28, 0.3, 0.1), 'fur', amp=0.08)
    fur_surface(P, 0, 1.38, 0.17, 0.28, 0.3, h=0.06, rings=12, segs=40)
    ell(P, (0, 1.64, 0.07), (0.13, 0.2, 0.065), 'fur', amp=0.08)
    ell(P, (0, 1.82, 0.075), (0.05, 0.04, 0.04), 'iron', n=(8, 6))
    for sx in (-1, 1):
        ell(P, (sx * 0.2, 1.28, 0.2), (0.07, 0.05, 0.06), 'fur', amp=0.1, n=(8, 6))
        ell(P, (sx * 0.1, 1.55, 0.15), (0.03, 0.03, 0.025), 'iron', n=(6, 5))
        tusk(P, (sx * 0.07, 1.78, 0.04), (0, 1, 0.3), (sx * 0.3, 0.3, 1.0), 0.16, 0.025)
    return P

def sacks():
    P = Piece('SM_OrcI_Sacks_Pile')
    for i, (x, y, r_, h) in enumerate(((0, 0, 0.32, 0.55), (0.55, 0.15, 0.3, 0.5), (0.25, -0.5, 0.28, 0.45), (0.28, 0.1, 0.27, 0.5))):
        z = 0.0 if i < 3 else 0.5
        ell(P, (x, y, z + h / 2), (r_, r_ * 0.85, h / 2 + 0.02), 'straw', amp=0.22, n=(12, 8))
        ring_beam(P, (x, y), r_ * 0.35, z + h * 0.92, 0.03, 'fabric', n=8)
    return P


def crate_stack():
    P = Piece('SM_OrcI_Crates_Stack')
    for (x, y, z, s_) in ((0, 0, 0, 0.8), (0.82, 0.05, 0, 0.7), (0.2, 0.0, 0.8, 0.6)):
        P.blk((x, y, z + s_ / 2), (s_, s_, s_), 'timber', bevel=0.03, lump=0.006, res=0.3, wonky=0.008, chips=0.02)
        for dz in (-0.34, 0.34):
            P.blk((x, y, z + s_ / 2 + dz * s_ / 0.8), (s_ + 0.03, s_ + 0.03, 0.06), 'iron', bevel=0.012, res=0.5)
        P.blk((x, y - s_ / 2 - 0.01, z + s_ / 2), (s_ * 0.9, 0.03, 0.05), 'timber', basis=((1, 0, 0), (0, 1, 0), (0, 0, 1)), bevel=0.01, res=0.5)
    return P


# ---------------------------------------------------------------- trophies (all hang on a wall at y = 0, front towards +y)
def trophy_boar():
    P = Piece('SM_OrcI_Trophy_Boar_Skull_Wall')
    P.blk((0, 0.04, 1.8), (0.6, 0.08, 0.7), 'timber', bevel=0.03, lump=0.006, res=0.4, wonky=0.01, chips=0.02)
    skull(P, (0, 0.2, 1.82), 1.0, scale=1.7, face=(0, 1, 0))
    for sx in (-1, 1):
        P.blk((sx * 0.22, 0.08, 1.55), (0.06, 0.04, 0.3), 'fur', bevel=0.01, res=0.5)
    return P


def trophy_horns():
    P = Piece('SM_OrcI_Trophy_Horns_Rack_Wall')
    P.blk((0, 0.05, 1.9), (0.8, 0.1, 0.5), 'timber', bevel=0.04, lump=0.006, res=0.4, wonky=0.01, chips=0.02)
    for sx in (-1, 1):
        tusk(P, (sx * 0.1, 0.12, 1.95), (sx * 0.5, 0.6, 0.4), (sx * 0.6, 0.3, 1.0), 1.3, 0.12, 'bone', n=9)
        tusk(P, (sx * 0.25, 0.1, 1.85), (sx * 0.7, 0.4, -0.1), (sx * 0.6, 0.5, 0.7), 0.7, 0.08, 'bone', n=7)
    P.blk((0, 0.12, 1.75), (0.5, 0.05, 0.3), 'hide', bevel=0.02, lump=0.01, res=0.5, wonky=0.01)
    return P


def shield_wall():
    P = Piece('SM_OrcI_Shield_Round_Wall')
    lathe(P, (0, 0.05, 1.75), [(0, 0), (0.5, 0)], 'timber', seg=3) if False else None
    n = 24
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        for r0, r1, y0, y1, mat in ((0.0, 0.1, 0.17, 0.17, 'iron'), (0.1, 0.18, 0.17, 0.09, 'iron'), (0.18, 0.5, 0.09, 0.05, 'hide' if k % 6 < 3 else 'timber'),
                                    (0.5, 0.54, 0.05, 0.05, 'iron')):
            P.quad([(r0 * math.cos(a0), y0, 1.75 + r0 * math.sin(a0)), (r1 * math.cos(a0), y1, 1.75 + r1 * math.sin(a0)),
                    (r1 * math.cos(a1), y1, 1.75 + r1 * math.sin(a1)), (r0 * math.cos(a1), y0, 1.75 + r0 * math.sin(a1))] if r0 > 0 else
                   [(0, y0, 1.75), (r1 * math.cos(a0), y1, 1.75 + r1 * math.sin(a0)), (r1 * math.cos(a1), y1, 1.75 + r1 * math.sin(a1))], mat)
    for a in range(8):
        aa = a * math.pi / 4
        P.blk((0.52 * math.cos(aa), 0.07, 1.75 + 0.52 * math.sin(aa)), (0.06, 0.05, 0.06), 'iron', bevel=0.015, res=0.5)
    spike(P, (0, 0.17, 1.75), (0, 0.32, 1.75), 0.1, 'iron')
    P.blk((0, 0.02, 1.75), (1.1, 0.03, 1.1), 'timber', bevel=0.01, res=0.6) if False else None
    return P


def axes_crossed():
    P = Piece('SM_OrcI_Axes_Crossed_Wall')
    P.blk((0, 0.04, 1.85), (0.2, 0.08, 0.2), 'iron', bevel=0.02, res=0.5)
    for sx in (-1, 1):
        a = (sx * 0.55, 0.07, 1.4)
        b = (-sx * 0.55, 0.07, 2.35)
        P.beam(a, b, 0.07, 'timber', up=(0, 1, 0))
        hx, hz = -sx * 0.5, 2.3
        P.blk((hx, 0.08, hz), (0.3, 0.05, 0.4), 'iron', basis=((1, 0, 0), (0, 1, 0), (0, 0, 1)), bevel=0.02, lump=0.004, res=0.4, wonky=0.01)
        P.blk((hx - sx * 0.16, 0.08, hz + 0.05), (0.14, 0.04, 0.55), 'iron', bevel=0.015, res=0.5)
    return P


def banner_wall():
    P = Piece('SM_OrcI_Banner_Wall_Long')
    P.beam((-0.55, 0.07, 2.75), (0.55, 0.07, 2.75), 0.07, 'timber', sag=0.0)
    for sx in (-1, 1):
        tusk(P, (sx * 0.55, 0.07, 2.78), (sx * 0.5, 0.0, 0.3), (sx * 0.2, 0, 1), 0.3, 0.06)
    hide_sheet(P, (0, 0.06, 1.95), 0.95, 1.7, mat='fabric', basis=((1, 0, 0), (0, 1, 0), (0, 0, 1)), amp=0.04, thick=0.012, edge=0.0, nx=10, ny=12)
    x = -0.4
    while x < 0.45:
        spike(P, (x, 0.07, 1.12), (x, 0.07, 0.8 - P.r.uniform(0, 0.12)), 0.2, 'hide')
        x += 0.22
    P.blk((0, 0.085, 1.95), (0.5, 0.012, 0.5), 'bone', bevel=0.005, res=0.6, wonky=0.01) 
    return P


def hide_hanging():
    P = Piece('SM_OrcI_Hide_Stretched_Wall')
    for sx in (-1, 1):
        for z in (1.2, 2.4):
            pass
    P.blk((0, 0.06, 2.45), (1.3, 0.05, 0.06), 'timber', bevel=0.015, res=0.5, wonky=0.003)
    P.blk((0, 0.06, 1.25), (1.3, 0.05, 0.06), 'timber', bevel=0.015, res=0.5, wonky=0.003)
    hide_sheet(P, (0, 0.04, 1.85), 1.1, 1.2, mat='fur', basis=((1, 0, 0), (0, 1, 0), (0, 0, 1)), amp=0.025, thick=0.012, edge=0.08)
    for k in range(5):
        for z, sgn in ((1.25, 1), (2.45, -1)):
            P.beam((-0.55 + k * 0.275, 0.06, z + sgn * 0.02), (-0.55 + k * 0.275 + P.r.uniform(-0.04, 0.04), 0.05, 1.85 + (0.6 if z < 2 else -0.6) * 0.55 * 0 + (z - 1.85) * 0.9), 0.012, 'hide')
    return P


def skull_pile():
    P = Piece('SM_OrcI_Skulls_Pile')
    pos = ((0, 0, 0.1), (0.25, 0.1, 0.1), (-0.2, 0.15, 0.1), (0.08, 0.1, 0.28), (-0.1, -0.2, 0.1), (0.3, -0.15, 0.09))
    for i, (x, y, z) in enumerate(pos):
        a = P.r.uniform(0, 6.28)
        skull(P, (x, y, z + 0.05), 1.0, scale=P.r.uniform(0.85, 1.15), face=(math.cos(a), math.sin(a), P.r.uniform(-0.1, 0.4)), tusks=(i % 3 == 0))
    for k in range(4):
        a = P.r.uniform(0, 6.28)
        P.beam((0.3 * math.cos(a), 0.3 * math.sin(a), 0.05), (0.5 * math.cos(a + 0.6), 0.5 * math.sin(a + 0.6), 0.07), 0.05, 'bone')
    return P


def tusk_arch_wall():
    """Pair of big curved tusks framing a doorway lintel; hang over a door (pivot above the opening, wall at y = 0)."""
    P = Piece('SM_OrcI_Tusk_Pair_Wall')
    P.blk((0, 0.05, 2.65), (0.5, 0.1, 0.2), 'timber', bevel=0.03, lump=0.006, res=0.5, wonky=0.008, chips=0.02)
    for sx in (-1, 1):
        tusk(P, (sx * 0.15, 0.1, 2.62), (sx * 1.0, 0.3, 0.3), (sx * 0.2, 0.2, -1.0), 1.0, 0.13, 'bone', n=10)
        for k in range(3):
            P.blk((sx * (0.28 + k * 0.1), 0.11, 2.65 - k * 0.04), (0.05, 0.05, 0.05), 'iron', bevel=0.01, res=0.6)
    return P


def herbs_hanging():
    """Drying herb bundles and a braided onion string hung from a timber peg rail (wall at y = 0)."""
    P = Piece('SM_OrcI_Herbs_Hanging_Wall')
    P.blk((0, 0.07, 2.2), (1.2, 0.06, 0.06), 'timber', bevel=0.015, res=0.5, wonky=0.004)
    for i, x in enumerate((-0.4, 0.0, 0.4)):
        P.blk((x, 0.1, 2.12), (0.02, 0.02, 0.12), 'fabric', bevel=0.005, res=0.8)
        for k in range(38):
            a = P.r.uniform(0, 6.28)
            rr = P.r.uniform(0.0, 0.06) * (1 + 0.4 * (k % 3))
            spike(P, (x + 0.02 * math.cos(a), 0.1 + 0.02 * math.sin(a), 2.08), (x + rr * math.cos(a) * 2.4, 0.1 + rr * math.sin(a) * 2.4, 1.72 + P.r.uniform(-0.1, 0.05)), 0.04, 'foliage')
    for k in range(7):
        ell(P, (0.0 + (0.04 if k % 2 else -0.04), 0.12, 2.0 - k * 0.1), (0.055, 0.055, 0.06), 'straw', amp=0.15, n=(8, 6)) if False else None
    return P


def table_barrel():
    """Round tavern table on a stave barrel: 1.15 m plank top, iron hoops, a few tankards and a candle stub."""
    P = Piece('SM_OrcI_Table_Barrel_Round')
    prof = [(0.0, 0.0), (0.36, 0.0), (0.42, 0.18), (0.46, 0.5), (0.43, 0.8), (0.4, 0.92), (0.0, 0.92)]
    lathe(P, (0, 0, 0), prof, 'timber', seg=20, wob=0.012)
    for k in range(20):                                       # stave lines
        a = 2 * math.pi * k / 20
        P.blk((0.455 * math.cos(a), 0.455 * math.sin(a), 0.5), (0.012, 0.04, 0.8), 'wall', basis=((-math.sin(a), math.cos(a), 0), (math.cos(a), math.sin(a), 0), (0, 0, 1)), bevel=0.004, res=0.9)
    for z, rr in ((0.12, 0.38), (0.4, 0.45), (0.72, 0.45), (0.86, 0.41)):
        ring_beam(P, (0, 0), rr + 0.015, z, 0.045, 'iron', n=16, hh=0.06)
    n = 12
    for k in range(n):
        a0 = 2 * math.pi * k / n
        c, s_ = math.cos(a0), math.sin(a0)
        P.blk((0.3 * c, 0.3 * s_, 0.97), (0.62, 0.2, 0.07), 'timber', basis=((-s_, c, 0), (c, s_, 0), (0, 0, 1)), bevel=0.012, lump=0.003, res=0.5, wonky=0.004)
    ring_beam(P, (0, 0), 0.6, 0.97, 0.05, 'timber', n=20, hh=0.08)
    for ang, rr in ((0.4, 0.35), (2.5, 0.3), (4.2, 0.38)):
        x, y = rr * math.cos(ang), rr * math.sin(ang)
        lathe(P, (x, y, 1.005), [(0, 0), (0.06, 0), (0.065, 0.06), (0.07, 0.12), (0.062, 0.12), (0.0, 0.01)], 'wall', seg=10, wob=0.02)
        ring_beam(P, (x, y), 0.067, 1.03, 0.012, 'iron', n=8, hh=0.015)
    lathe(P, (0.0, 0.0, 1.005), [(0, 0), (0.035, 0), (0.035, 0.1), (0.0, 0.11)], 'bone', seg=8, wob=0.04)
    ell(P, (0.0, 0.0, 1.12), (0.012, 0.012, 0.02), 'glow', n=(6, 5))
    return P


def stool_high():
    P = Piece('SM_OrcI_Stool_High')
    lathe(P, (0, 0, 0.7), [(0, 0), (0.2, 0), (0.22, 0.05), (0.2, 0.08), (0, 0.08)], 'timber', seg=14, wob=0.04)
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.3
        P.beam((0.14 * math.cos(a), 0.14 * math.sin(a), 0.72), (0.26 * math.cos(a), 0.26 * math.sin(a), 0.0), 0.06, 'timber')
    ring_beam(P, (0, 0), 0.2, 0.32, 0.03, 'timber', n=10, hh=0.04)
    return P


def table_setting():
    """Clutter for a table top: wooden bowls with food, a jug, horn cups, a loaf, bones and a candle in a skull. About 0.8 x 0.5 m."""
    P = Piece('SM_OrcI_Table_Setting_Clutter')
    for x, y, r_ in ((-0.25, -0.1, 0.12), (0.2, 0.1, 0.1)):
        lathe(P, (x, y, 0), [(0, 0), (r_ * 0.6, 0), (r_, r_ * 0.45), (r_ * 0.9, r_ * 0.5), (r_ * 0.55, r_ * 0.1), (0, r_ * 0.1)], 'timber', seg=14, wob=0.03)
        for k in range(7):
            ell(P, (x + P.r.uniform(-r_, r_) * 0.5, y + P.r.uniform(-r_, r_) * 0.5, r_ * 0.4), (0.03, 0.03, 0.03), 'straw' if k % 2 else 'fur', amp=0.3, n=(6, 5))
    lathe(P, (0.0, 0.2, 0.0), [(0, 0), (0.07, 0), (0.09, 0.1), (0.07, 0.2), (0.04, 0.26), (0.05, 0.3), (0.0, 0.3)], 'pottery', seg=12, wob=0.03)
    for a in (0.3, 2.4):
        tusk(P, (0.34 * math.cos(a), 0.2 + 0.1 * math.sin(a), 0.0), (0, 0, 1), (0.3, 0, 0.8), 0.18, 0.045)
    ell(P, (-0.3, 0.2, 0.07), (0.12, 0.08, 0.07), 'straw', amp=0.2)
    skull(P, (0.32, -0.15, 0.08), 1.0, scale=0.45, face=(-1, 0.2, 0.2), tusks=False)
    ell(P, (0.32, -0.15, 0.2), (0.012, 0.012, 0.025), 'glow', n=(6, 5))
    P.beam((-0.1, -0.2, 0.012), (0.1, -0.16, 0.02), 0.03, 'bone')
    return P
