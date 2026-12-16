"""Gehenna CITY interiors: timber floors, beamed ceilings, partitions and SIX different stairs (storey rise 4.0 m).
Cell 4 x 4 m. Floor tops at z = 0 (the next floor goes at z = 4)."""
from glib import *
import pieces_int as I
from pieces_int import lathe, newel, rail_run, stair_flight
from pieces_tower import lump
from pieces_wall import FRONT, ROOM, CORE
from city_walls import lantern, door_fill

RISE = 4.0


def plank_floor(name, hole=None, seed=501):
    P = Piece(name, seed, 'floors')
    n = 18
    wb = 4.0 / n
    for i in range(n):
        y0, y1 = -2 + i * wb + 0.004, -2 + (i + 1) * wb - 0.004
        segs = [(-2.0, 2.0)]
        if hole is not None and not (y1 <= hole.bounds[1] or y0 >= hole.bounds[3]):
            hx0, hx1 = hole.bounds[0], hole.bounds[2]
            segs = [(-2.0, hx0)] if hx1 >= 2.0 - 1e-6 else [(-2.0, hx0), (hx1, 2.0)]
        for (xa, xb) in segs:
            if xb - xa < 0.05:
                continue
            P._new_part()
            P.box(xa + 0.003, y0, -0.07, xb - 0.003, y1, 0.0 + P.r.uniform(-0.002, 0.0), 'wood', bevel=0.007)
    for x in (-1.5, -0.5, 0.5, 1.5):                               # joists
        if hole is not None and hole.bounds[0] - 0.12 <= x <= hole.bounds[2] + 0.12:
            P.box(x - 0.09, -2, -0.42, x + 0.09, hole.bounds[1] - 0.1, -0.07, 'wood', bevel=0.012)
            P.box(x - 0.09, hole.bounds[3] + 0.1, -0.42, x + 0.09, 2, -0.07, 'wood', bevel=0.012) if hole.bounds[3] < 1.9 else None
        else:
            P.box(x - 0.09, -2, -0.42, x + 0.09, 2, -0.07, 'wood', bevel=0.012)
    if hole is not None:                                           # trim round the opening
        hx0, hy0, hx1, hy1 = hole.bounds
        P.box(hx0 - 0.1, hy0, -0.12, hx0, hy1, 0.04, 'trim', bevel=0.012)
        if hy1 < 2.0:
            P.box(hx0 - 0.1, hy1, -0.12, hx1, hy1 + 0.1, 0.04, 'trim', bevel=0.012)
        P.col_box(-2, -2, -0.42, hx0 - 0.1, 2, 0)
        if hy1 < 2.0:
            P.col_box(hx0 - 0.1, hy1, -0.42, 2, 2, 0)
    else:
        P.col_box(-2, -2, -0.42, 2, 2, 0)
    return P


def floor_plank():
    return plank_floor('SM_GehC_Floor_Plank_4x4', None, 501)


def floor_stair_opening():
    """Floor with a stairwell: x from 0.05 to the east edge, y from -2 to 1.0 (the dogleg and straight stairs rise through it)."""
    return plank_floor('SM_GehC_Floor_Plank_StairOpening_4x4', sbox(0.05, -2.0, 2.0, 1.0), 502)


def ceiling_beams():
    P = Piece('SM_GehC_Ceiling_Beams_4x4', 503, 'floors')
    top = 0.0
    for x in (-2.0 + 0.12, 2.0 - 0.12):
        P.box(x - 0.12, -2, top - 0.5, x + 0.12, 2, top, 'wood', bevel=0.02)
    for y in (-1.5, -0.5, 0.5, 1.5):
        P.box(-2, y - 0.07, top - 0.3, 2, y + 0.07, top, 'wood', bevel=0.012)
    P.box(-0.16, -2, top - 0.58, 0.16, 2, top, 'trim', bevel=0.025)                                 # carved main beam
    for sy in (-1.0, 0.0, 1.0):
        for sgn in (-1, 1):
            P.spike((sgn * 0.16, sy, top - 0.58), (sgn * 0.6, sy, top - 0.1), 0.06, 'trim', 0.03, n=4)
    for y in (-1.6, 0.0, 1.6):
        lump(P, (0, y, top - 0.62), (0.12, 0.12, 0.1), mat='trim', amp=0.3, n=(8, 6))
    P.col_box(-2, -2, top - 0.58, 2, 2, top)
    return P


def _partition(name, seed, opening=None, door=False):
    P = Piece(name, seed, 'walls_int')
    Wd, Ht, th = 4.0, 4.0, 0.2
    reg = sbox(-Wd / 2, 0, Wd / 2, Ht)
    if opening is not None:
        reg = reg.difference(opening)
    for side in (1, -1):
        fr = Frame((0, side * th / 2 * 0.0, 0), (side, 0, 0), (0, 0, 1), (0, side, 0))
        P.masonry(reg, fr, 0, th / 2, 'trim', courses=(0.8, 1.25), widths=(0.9, 1.6), joint=0.02, bevel=0.02, tilt=0.004)
    P.box(-Wd / 2, -0.12, 0, Wd / 2, 0.12, 0.12, 'wood', bevel=0.02)
    P.box(-Wd / 2, -0.12, Ht - 0.14, Wd / 2, 0.12, Ht, 'wood', bevel=0.02)
    if opening is not None:
        for q in polys_of(opening.buffer(0.1).difference(opening).intersection(sbox(-2, 0, 2, Ht - 0.1)), 1e-4):
            P._new_part(); P.prism(rings(q.simplify(0.003)), Frame((0, -0.12, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 0.24, 'wood', bevel=0.012)
    if door:
        door_fill(P, opening, inset=0.02)
    if opening is None:
        P.col_box(-2, -0.12, 0, 2, 0.12, Ht)
    else:
        x0, z0, x1, z1 = opening.bounds
        P.col_box(-2, -0.12, 0, x0, 0.12, Ht); P.col_box(x1, -0.12, 0, 2, 0.12, Ht); P.col_box(x0, -0.12, z1 - 0.3, x1, 0.12, Ht)
    return P


def wall_int_plain():
    return _partition('SM_GehC_WallInt_Plain_4m', 511)


def wall_int_door():
    return _partition('SM_GehC_WallInt_Door_4m', 512, pointed(-0.5, 0.5, 0, 1.5, r=1.0), door=True)


def wall_int_arch():
    return _partition('SM_GehC_WallInt_Arch_4m', 513, pointed(-1.0, 1.0, 0, 1.9, r=1.5))


# ---------------------------------------------------------------- stairs
def timber_flight(P, x0, x1, y0, z0, n, run, rise, dirn=1):
    """Open-riser timber flight: treads, risers, two side strings."""
    for i in range(n):
        ya = y0 + dirn * run * i
        yb = y0 + dirn * run * (i + 1)
        lo, hi = min(ya, yb), max(ya, yb)
        zt = z0 + rise * (i + 1)
        P._new_part()
        P.box(x0, lo - 0.03 * (dirn == 1), zt - 0.05, x1, hi + 0.03 * (dirn == -1), zt, 'wood', bevel=0.008)
        P.box(x0 + 0.02, (lo if dirn == 1 else hi - 0.02), zt - rise, x1 - 0.02, (lo + 0.02 if dirn == 1 else hi), zt - 0.05, 'wood')
    ye = y0 + dirn * run * n
    ze = z0 + rise * n
    for xs in (x0, x1 - 0.06):
        poly = Polygon([(y0, z0 - 0.28), (ye, ze - 0.28), (ye, ze + 0.06), (y0, z0 + 0.06)])
        P._new_part()
        P.prism(rings(poly), Frame((xs, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 0.06, 'wood', bevel=0.01)


def stairs_dogleg():
    """Timber dogleg with a landing and carved newels: footprint 4 x 4. Lower flight on x < 0 climbs along +y to the landing at y ~ 0.9 (z = 2);
    upper flight on x > 0 comes back to the floor edge at y = -2 (z = 4). Pair with Floor_Plank_StairOpening."""
    P = Piece('SM_GehC_Stairs_Dogleg_Timber_4m', 521, 'stairs')
    n, run = 11, 0.26
    rise = (RISE / 2) / n
    L = n * run
    timber_flight(P, -1.9, -0.1, -2.0, 0.0, n, run, rise, 1)
    timber_flight(P, 0.1, 1.9, -2.0 + L, RISE / 2, n, run, rise, -1)
    ly0 = -2.0 + L
    P._new_part(); P.box(-1.95, ly0, RISE / 2 - 0.08, 1.95, 1.95, RISE / 2, 'wood', bevel=0.012)
    for i in range(4):
        P.box(-1.95, ly0 + i * 0.28, RISE / 2 - 0.3, 1.95, ly0 + i * 0.28 + 0.1, RISE / 2 - 0.08, 'wood', bevel=0.01)
    for xx in (-1.96, 1.96):
        P.box(xx - 0.07, 1.8, 0, xx + 0.07, 1.95, RISE / 2, 'wood', bevel=0.01)
    for (x, y, z) in ((-1.96, -2.0 + 0.1, 0.0), (-0.0, -2.0 + 0.1, 0.0), (-1.96, 1.9, RISE / 2), (1.96, 1.9, RISE / 2), (1.96, -2.0 + 0.1, RISE)):
        P.box(x - 0.1, y - 0.1, z, x + 0.1, y + 0.1, z + 1.25, 'wood', bevel=0.015)
        P.spike((x, y, z + 1.25), (x, y, z + 1.6), 0.09, 'trim', 0.0, n=4)
        lump(P, (x, y, z + 1.3), (0.1, 0.1, 0.1), mat='trim', amp=0.25, n=(8, 6))
    for (a, b) in (((-1.96, -2.0, 0), (-1.96, ly0, RISE / 2)), ((1.96, ly0, RISE / 2), (1.96, -2.0, RISE)),
                   ((-0.04, -2.0, 0), (-0.04, ly0, RISE / 2)), ((0.04, ly0, RISE / 2), (0.04, -2.0, RISE)), ((-1.96, 1.9, RISE / 2), (1.96, 1.9, RISE / 2))):
        rail_run(P, a, b, h=0.92, mat='wood')
    P.col_box(-1.9, -2, 0, -0.1, ly0, 1.0); P.col_box(-1.9, ly0 - 0.2, 0, 1.9, 2.0, RISE / 2); P.col_box(0.1, -2, 0.1, 1.9, ly0, RISE)
    return P


def stairs_spiral_stone():
    """Spiral stone stair around a carved newel, one turn up 4 m (18 steps). Wall side is left to the turret walls. Radius 1.6 m."""
    P = Piece('SM_GehC_Stairs_Spiral_Stone_4m', 522, 'stairs')
    n = 18
    ri, ro = 0.42, 1.6
    da = 2 * math.pi / n
    rise = RISE / n
    for i in range(n):
        a0, a1 = i * da - 0.012, (i + 1) * da + 0.012
        zt = rise * (i + 1)
        ring = [(math.cos(a0) * ri, math.sin(a0) * ri), (math.cos(a1) * ri, math.sin(a1) * ri), (math.cos(a1) * ro, math.sin(a1) * ro), (math.cos(a0) * ro, math.sin(a0) * ro)]
        P._new_part()
        P.prism([ring], Frame((0, 0, zt - 0.22), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, 0.22, 'trim', bevel=0.02, bevel_back=True)
    P.cyl((0, 0), ri, -0.1, RISE + 0.9, 'marble', n=16)
    for k in range(6):
        P.cyl((0, 0), ri + 0.06, 0.5 + k * 0.7, 0.62 + k * 0.7, 'trim', n=16)
    P.cyl((0, 0), ri + 0.16, -0.1, 0.3, 'trim', n=16)
    P.cyl((0, 0), ri + 0.1, RISE + 0.8, RISE + 0.9, 'trim', n=16)
    pts = [Vector((math.cos(a) * (ro - 0.1), math.sin(a) * (ro - 0.1), 0.95 + RISE * a / (2 * math.pi) + rise)) for a in np.linspace(0, 2 * math.pi, 90)]
    P.sweep(pts, [(0.04 * math.cos(2 * math.pi * k / 6), 0.04 * math.sin(2 * math.pi * k / 6)) for k in range(6)], 'trim')
    for i in range(n * 2):
        a = i * da / 2 + 0.05
        z0 = rise * (a / da + 1)
        P.spike((math.cos(a) * (ro - 0.1), math.sin(a) * (ro - 0.1), z0), (math.cos(a) * (ro - 0.1), math.sin(a) * (ro - 0.1), z0 + 0.92), 0.02, 'metal', 0.014, n=5)
    P.col_box(-ro, -ro, -0.1, ro, ro, 0.5)
    P.col_box(-ri, -ri, 0, ri, ri, RISE + 0.9)
    return P


def stairs_steep_stone():
    """Narrow steep stone flight between carved walls, 20 steps, 4 m rise over 4.4 m. Starts at y = 0 (z = 0), arrives at y = 4.4 (z = 4)."""
    P = Piece('SM_GehC_Stairs_Steep_Stone_4m', 523, 'stairs')
    n, run = 20, 0.22
    old = I.STEP_R
    I.STEP_R = RISE / n
    stair_flight(P, -0.6, 0.6, 0.0, 0.0, n, run)
    I.STEP_R = old
    L = n * run
    for s in (-1, 1):
        x = s * 0.77
        P._new_part()
        P.prism(rings(Polygon([(0, -0.5), (L, RISE - 0.5), (L, RISE + 0.9), (0, 0.9)])), Frame((x - 0.17, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 0.34, 'marble', bevel=0.025, shade=0.8)
        P._new_part()
        P.prism(rings(Polygon([(0, 0.9), (L, RISE + 0.9), (L, RISE + 1.02), (0, 1.02)])), Frame((x - 0.22, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 0.44, 'trim', bevel=0.02)
        newel(P, x, 0.15, 0.0, 1.0)
        newel(P, x, L - 0.15, RISE, 1.0)
    for k in range(3):                                              # a hanging iron rope-rail
        pass
    P.col_box(-0.95, 0, 0, 0.95, L, 0.3)
    P.col_box(-0.6, 0, 0.2, 0.6, L, RISE)
    return P


def stairs_curved():
    """Sweeping quarter-turn stair: 18 wide steps round a corner (centre at x = -2, y = -2), up 4 m. Foot at the east edge (x = +0.9, y = -2),
    top at the north edge (x = -2, y = +0.9): it rises into the neighbour cell. Solid carved flank below, pierced balustrade on the outside."""
    P = Piece('SM_GehC_Stairs_Curved_Quarter_4m', 524, 'stairs')
    n = 18
    ri, ro = 1.3, 2.9
    cx, cy = -2.0, -2.0
    da = (math.pi / 2) / n
    rise = RISE / n
    for i in range(n):
        a0, a1 = i * da - 0.004, (i + 1) * da + 0.004
        zt = rise * (i + 1)
        ring = [(cx + math.cos(a0) * ri, cy + math.sin(a0) * ri), (cx + math.cos(a1) * ri, cy + math.sin(a1) * ri),
                (cx + math.cos(a1) * ro, cy + math.sin(a1) * ro), (cx + math.cos(a0) * ro, cy + math.sin(a0) * ro)]
        P._new_part()
        P.prism([ring], Frame((0, 0, zt - 0.2), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, 0.2, 'trim', bevel=0.018, bevel_back=True)
        P._new_part()
        P.prism([ring], Frame((0, 0, zt - 0.2 - rise * 1.6), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, rise * 1.6, 'marble', shade=0.65)
    outer = [Vector((cx + math.cos(a) * (ro - 0.07), cy + math.sin(a) * (ro - 0.07), 0.95 + rise + RISE * a / (math.pi / 2))) for a in np.linspace(0, math.pi / 2, 60)]
    P.sweep(outer, [(-0.07, -0.04), (0.07, -0.04), (0.07, 0.04), (-0.07, 0.04)], 'trim')
    inner = [Vector((cx + math.cos(a) * (ri + 0.07), cy + math.sin(a) * (ri + 0.07), 0.95 + rise + RISE * a / (math.pi / 2))) for a in np.linspace(0, math.pi / 2, 60)]
    P.sweep(inner, [(-0.05, -0.04), (0.05, -0.04), (0.05, 0.04), (-0.05, 0.04)], 'trim')
    for i in range(n * 2 + 1):
        a = i * da / 2
        z0 = rise * (a / da + 1)
        for rr in (ro - 0.07, ri + 0.07):
            p = Vector((cx + math.cos(a) * rr, cy + math.sin(a) * rr, z0))
            P.spike(p, p + Vector((0, 0, 0.92)), 0.02, 'metal', 0.014, n=5)
    for a, z in ((0.0, 0.0), (math.pi / 2, RISE)):
        for rr in (ro - 0.07, ri + 0.07):
            newel(P, cx + math.cos(a) * rr, cy + math.sin(a) * rr, z, 1.0)
    P.col_box(cx + ri, cy, 0, cx + ro, cy + 0.9, 1.4)
    P.col_box(cx + 0.3, cy + 0.3, 1.2, cx + ro, cy + ro, RISE)
    return P


def stairs_ladder():
    """Iron-and-oak ladder to an upper floor hatch with a hinged trapdoor, 4.0 m. Foot at y = 0, rises at 78 degrees against the +y side."""
    P = Piece('SM_GehC_Stairs_Ladder_Hatch_4m', 525, 'stairs')
    th = 78 * DEG
    dz = RISE + 0.9
    dy = dz / math.tan(th)
    for s in (-1, 1):
        P.sweep([Vector((s * 0.28, 0.0, 0.0)), Vector((s * 0.28, dy, dz))], [(-0.04, -0.03), (0.04, -0.03), (0.04, 0.03), (-0.04, 0.03)], 'wood')
    n = int(dz / 0.3)
    for i in range(n):
        t = (i + 0.7) / (n + 0.4)
        y, z = dy * t, dz * t
        P.spike((-0.28, y, z), (0.28, y, z), 0.022, 'metal', 0.022, n=6)
    for t in (0.35, 0.8):
        for s in (-1, 1):
            P.box(s * 0.28 - 0.03, dy * t + 0.0, dz * t - 0.05, s * 0.28 + 0.03, dy * t + 0.3, dz * t + 0.05, 'metal', bevel=0.008)
    for s in (-1, 1):
        P.spike((s * 0.28, dy, RISE + 0.02), (s * 0.28, dy + 0.02, RISE + 0.95), 0.03, 'metal', 0.03, n=5)
    P.box(-0.55, dy - 0.05, RISE - 0.05, 0.55, dy + 0.9, RISE, 'wood', bevel=0.012) if False else None
    P.col_box(-0.35, 0, 0, 0.35, dy + 0.15, dz)
    return P


def stairs_stoop():
    """Outside entry steps for a raised ground floor: six risers up 0.9 m with swept cheek walls, newels and an iron rail.
    The door sill sits at z = 0.9. Foot at y = -2.4, top at the wall face y = -0.4."""
    P = Piece('SM_GehC_Stairs_Stoop_Door_4m', 526, 'stairs')
    n, run = 6, 0.34
    rise = 0.9 / n
    I.STEP_R = old = I.STEP_R
    I.STEP_R = rise
    stair_flight(P, -1.0, 1.0, -0.4 - run * n, 0.0, n, run)
    I.STEP_R = old
    L = run * n
    for s in (-1, 1):
        x = s * 1.17
        P._new_part()
        P.prism(rings(Polygon([(-0.4 - L, 0.0), (-0.4, 0.0), (-0.4, 1.9), (-0.4 - L * 0.5, 1.15), (-0.4 - L, 0.5)])),
                Frame((x - 0.17, 0, -0.35), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 0.34, 'marble', bevel=0.02, shade=0.8) if False else None
        P._new_part()
        poly = Polygon([(-0.4 - L - 0.2, -0.4), (-0.4, -0.4), (-0.4, 1.8), (-0.4 - L * 0.55, 1.05), (-0.4 - L - 0.2, 0.55)]).buffer(0)
        P.prism(rings(poly), Frame((x - 0.17, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 0.34, 'marble', bevel=0.02, shade=0.8)
        newel(P, x, -0.4 - L - 0.1, 0.0, 1.0)
        rail_run(P, (s * 1.0, -0.4 - L, 0.0), (s * 1.0, -0.4, 0.9), h=0.95, mat='metal') if False else None
    P.box(-1.4, -0.55, 0.0, 1.4, -0.4, 0.9, 'trim', bevel=0.02) if False else None
    P.col_box(-1.34, -0.4 - L - 0.2, -0.4, 1.34, -0.4, 0.9)
    return P
