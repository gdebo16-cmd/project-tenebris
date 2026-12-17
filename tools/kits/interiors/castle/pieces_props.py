"""Furniture, lights, hangings, weapon racks. Pieces stand on z = 0; wall-hung pieces have their back at y = 0 and face +y."""
from lib import *
from shapes import *
from stone import smooth, vnoise
from carving import carve_face


def bx(P, c, s, mat='timber', bevel=0.015, lump=0.003, wonky=0.002, res=0.3, chips=0.008, basis=None, shade=None):
    P.blk(c, s, mat, basis=basis, bevel=bevel, lump=lump, res=res, wonky=wonky, chips=chips, shade=shade)


# ------------------------------------------------------------------ seating and tables
def throne():
    P = Piece('SM_CastleI_Throne_Carved_Oak', 101)
    bx(P, (0, 0, 0.18), (1.15, 0.95, 0.36), 'stone', bevel=0.03, lump=0.004, chips=0.01)                 # stepped plinth
    bx(P, (0, 0, 0.5), (0.95, 0.78, 0.28), 'timber', bevel=0.03)                                           # seat box
    bx(P, (0, 0.03, 0.68), (0.8, 0.62, 0.1), 'fabric', bevel=0.04, lump=0.012, wonky=0.008)             # cushion
    bx(P, (0, -0.35, 1.5), (0.95, 0.12, 1.9), 'timber', bevel=0.025)                                        # back panel
    # gothic pointed head of the back: two leaning boards meeting in a point, crocketed
    for s in (-1, 1):
        P.beam((s * 0.475, -0.35, 2.4), (0, -0.35, 3.05), 0.12, 'timber', up=(0, 1, 0))
        for k in range(3):
            t = 0.2 + 0.28 * k
            p = Vector((s * 0.475 * (1 - t), -0.28, 2.4 + 0.65 * t))
            ell(P, p, (0.045, 0.04, 0.06), 'trim', n=(8, 6))
    ell(P, (0, -0.33, 3.12), (0.07, 0.07, 0.11), 'trim', n=(8, 6))
    P.blk((0, -0.33, 2.62), (0.9, 0.1, 0.5), 'timber', bevel=0.02) if False else None
    carve_face(P, 'scroll', (0, -0.285, 1.55), (0, 0, 1), (1, 0, 0), (0, 1, 0), 1.6, 0.8, seed=3)
    for s in (-1, 1):
        bx(P, (s * 0.5, 0.0, 0.62), (0.1, 0.75, 0.55), 'timber', bevel=0.02)
        bx(P, (s * 0.5, 0.12, 0.92), (0.11, 0.7, 0.07), 'timber', bevel=0.025)
        ell(P, (s * 0.5, 0.42, 0.98), (0.085, 0.14, 0.08), 'timber', n=(10, 8), amp=0.1)      # lion finial
        bx(P, (s * 0.5, -0.38, 1.9), (0.09, 0.09, 2.3), 'timber', bevel=0.02)                 # tall posts
        ell(P, (s * 0.5, -0.38, 3.1), (0.07, 0.07, 0.1), 'trim', n=(8, 6))
    P.col(-0.6, -0.5, 0, 0.6, 0.5, 1.0)
    P.col(-0.5, -0.45, 1.0, 0.5, -0.3, 3.0)
    return P


def chair_lord():
    P = Piece('SM_CastleI_Chair_Armed_Oak', 102)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx(P, (sx * 0.27, sy * 0.25, 0.28), (0.06, 0.06, 0.56), 'timber', bevel=0.015)
    bx(P, (0, 0, 0.5), (0.62, 0.58, 0.06), 'timber', bevel=0.02)
    bx(P, (0, 0.0, 0.56), (0.54, 0.5, 0.07), 'fabric', bevel=0.03, lump=0.01, wonky=0.006)
    bx(P, (0, -0.27, 0.95), (0.6, 0.05, 0.85), 'timber', bevel=0.02)
    for sx in (-1, 1):
        bx(P, (sx * 0.31, -0.27, 0.95), (0.05, 0.06, 0.95), 'timber')
        bx(P, (sx * 0.31, 0.0, 0.72), (0.05, 0.56, 0.05), 'timber')
        bx(P, (sx * 0.31, 0.2, 0.62), (0.04, 0.04, 0.2), 'timber')
    P.col(-0.35, -0.3, 0, 0.35, 0.3, 0.6)
    P.col(-0.35, -0.3, 0.6, 0.35, -0.24, 1.4)
    return P


def stool():
    P = Piece('SM_CastleI_Stool_Turned', 103)
    lathe(P, (0, 0, 0), [(0.0, 0.46), (0.19, 0.46), (0.2, 0.43), (0.2, 0.4), (0.0, 0.4)], 'timber', seg=14, wob=0.01)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        P.beam((0.15 * math.cos(a), 0.15 * math.sin(a), 0.4), (0.24 * math.cos(a), 0.24 * math.sin(a), 0.0), 0.05, 'timber')
    ring_beam(P, (0, 0), 0.2, 0.18, 0.025, 'timber', n=10)
    P.col(-0.22, -0.22, 0, 0.22, 0.22, 0.46)
    return P


def table_high(L_=3.6, name='SM_CastleI_Table_High_Carved_3m6'):
    P = Piece(name, 104)
    D = 0.95
    boards(P, -L_ / 2, L_ / 2, -D / 2, D / 2, 0.78, 0.09, 6, 'x', seed=14)
    for s_ in (-1, 1):
        bx(P, (s_ * (L_ / 2 - 0.12), 0, 0.72), (0.08, D - 0.04, 0.07), 'timber', bevel=0.015)       # breadboard cleats under the ends
    for s in (-1, 1):
        for sy in (-1, 1):
            pass
        x = s * (L_ / 2 - 0.45)
        bx(P, (x, 0, 0.38), (0.12, 0.8, 0.76), 'timber', bevel=0.02)                      # slab trestle end
        carve_face(P, 'scroll', (x + s * 0.062, 0, 0.4), (0, 0, 1), (0, 1, 0), (s, 0, 0), 0.6, 0.62, seed=5 + s)
        bx(P, (x, 0, 0.04), (0.16, 0.95, 0.08), 'timber', bevel=0.02)                      # foot
    bx(P, (0, 0, 0.3), (L_ - 0.9, 0.1, 0.1), 'timber', bevel=0.02)                          # stretcher
    for s in (-1, 1):
        bx(P, (s * (L_ / 2 - 0.9), 0, 0.3), (0.12, 0.22, 0.18), 'timber', bevel=0.02)      # tusk tenon wedges
    bx(P, (0, D / 2 - 0.02, 0.69), (L_ - 0.1, 0.03, 0.12), 'timber', bevel=0.012)
    P.col(-L_ / 2, -D / 2, 0, L_ / 2, D / 2, 0.83)
    return P


def bench_long(L_=3.6):
    P = Piece('SM_CastleI_Bench_Long_Oak_3m6', 105)
    boards(P, -L_ / 2, L_ / 2, -0.15, 0.15, 0.45, 0.06, 2, 'x', seed=15)
    for s in (-1, 1):
        x = s * (L_ / 2 - 0.5)
        bx(P, (x, 0, 0.22), (0.07, 0.26, 0.44), 'timber', bevel=0.015)
        bx(P, (x, 0, 0.03), (0.07, 0.4, 0.06), 'timber', bevel=0.015)
    bx(P, (0, 0, 0.2), (L_ - 1.0, 0.05, 0.08), 'timber', bevel=0.012)
    P.col(-L_ / 2, -0.15, 0, L_ / 2, 0.15, 0.48)
    return P


def table_round():
    P = Piece('SM_CastleI_Table_Round_1m4', 106)
    lathe(P, (0, 0, 0), [(0.0, 0.76), (0.7, 0.76), (0.72, 0.74), (0.72, 0.68), (0.62, 0.66), (0.0, 0.66)], 'timber', seg=24, wob=0.004)
    lathe(P, (0, 0, 0), [(0.28, 0.0), (0.3, 0.04), (0.15, 0.1), (0.1, 0.25), (0.12, 0.4), (0.07, 0.5), (0.12, 0.62), (0.2, 0.66)], 'timber', seg=14, wob=0.005)
    P.col(-0.72, -0.72, 0, 0.72, 0.72, 0.76)
    return P


def chest():
    P = Piece('SM_CastleI_Chest_IronBound', 107)
    boards(P, -0.5, 0.5, -0.275, 0.275, 0.0, 0.0, 1) if False else None
    for i in range(5):                                           # vertical planks on the body
        y = -0.275 + (i + 0.5) * 0.11
        bx(P, (0, y, 0.27), (1.0, 0.108, 0.5), 'timber', bevel=0.01, lump=0.003, chips=0.006)
    bx(P, (0, 0, 0.03), (1.04, 0.58, 0.06), 'timber', bevel=0.015)
    # arched lid: staves around a half-circle, each a separate board
    n = 12
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        am = (a0 + a1) / 2
        r = 0.3
        P.blk((0, math.cos(am) * 0.0 + (-math.cos(am)) * r * 0.9, 0.52 + math.sin(am) * 0.17), (1.0, 2 * 0.27 * math.sin(math.pi / n / 1.0) * 0.9 + 0.05, 0.035), 'timber',
              basis=((1, 0, 0), (0, math.sin(am), math.cos(am)), (0, -math.cos(am), math.sin(am))), bevel=0.008, lump=0.002, res=0.3, wonky=0.001) if False else None
    from math import pi
    for i in range(n):
        a = pi * (i + 0.5) / n
        ay = Vector((0, math.sin(a), math.cos(a)))
        az = Vector((0, -math.cos(a), math.sin(a)))
        c = Vector((0, -math.cos(a) * 0.275, 0.52 + math.sin(a) * 0.17))
        k = P.r.uniform(0.75, 1.0)
        P.blk(c, (1.0, 0.275 * 2 * pi / n * 0.55, 0.04), 'timber', basis=((1, 0, 0), (0, az.y * 0 + 1, 0) if False else (0, ay.y, ay.z), (0, az.y, az.z)), bevel=0.008, lump=0.002, res=0.3, wonky=0.001, chips=0.004, shade=(k, k, k))
    for x in (-0.38, 0.38):                                      # iron straps over body and lid, with rivets
        bx(P, (x, 0, 0.27), (0.07, 0.6, 0.52), 'iron', bevel=0.008, lump=0.001) if False else None
        bx(P, (x, 0.285, 0.27), (0.07, 0.015, 0.5), 'iron', bevel=0.006, lump=0.001)
        bx(P, (x, -0.285, 0.27), (0.07, 0.015, 0.5), 'iron', bevel=0.006, lump=0.001)
        pts = [(x, 0.2 * math.cos(a) * 0 + (-math.cos(a)) * 0.292, 0.52 + math.sin(a) * 0.178) for a in np.linspace(0.05, pi - 0.05, 10)]
        for p, q in zip(pts, pts[1:]):
            P.beam(p, q, 0.07, 'iron', up=(1, 0, 0), j=0.0)
        rivets(P, [(x + dx, 0.296, z) for dx in (-0.025, 0.025) for z in (0.08, 0.2, 0.34, 0.46)])
    bx(P, (0, 0.295, 0.5), (0.12, 0.02, 0.17), 'iron', bevel=0.006)                              # lock plate and keyhole boss
    ell(P, (0, 0.31, 0.5), (0.02, 0.012, 0.03), 'trim', n=(6, 5))
    for x, z in ((-0.5, 0.05), (0.5, 0.05), (-0.5, 0.5), (0.5, 0.5)):
        bx(P, (x, 0.0, z), (0.03, 0.6, 0.1), 'iron', bevel=0.006)                                # corner irons
    P.col(-0.5, -0.28, 0, 0.5, 0.28, 0.7)
    return P


def bookshelf():
    P = Piece('SM_CastleI_Bookshelf_Tall_Oak', 108)
    W_, D, Hh = 1.3, 0.38, 2.3
    for s in (-1, 1):
        bx(P, (s * (W_ / 2 - 0.03), 0, Hh / 2), (0.06, D, Hh), 'timber', bevel=0.012)
    bx(P, (0, -D / 2 + 0.01, Hh / 2), (W_ - 0.06, 0.02, Hh), 'timber', bevel=0.004)
    zs = [0.12, 0.56, 1.0, 1.44, 1.88, Hh - 0.04]
    for z in zs:
        bx(P, (0, 0, z), (W_, D, 0.045), 'timber', bevel=0.012)
    bx(P, (0, 0.02, Hh + 0.04), (W_ + 0.1, D + 0.06, 0.08), 'timber', bevel=0.02)
    for z0, z1 in zip(zs, zs[1:]):
        x = -W_ / 2 + 0.07
        while x < W_ / 2 - 0.1:
            w = P.r.uniform(0.03, 0.075)
            h = (z1 - z0 - 0.05) * P.r.uniform(0.72, 0.97)
            if x + w > W_ / 2 - 0.06:
                break
            sh = P.r.uniform(0.6, 1.0)
            bx(P, (x + w / 2, 0.0, z0 + 0.0225 + h / 2), (w - 0.003, D - 0.1, h), 'pottery' if P.r.random() > 0.35 else 'fabric', bevel=0.006, lump=0.001, shade=(sh, sh, sh))
            x += w + 0.004
            if P.r.random() < 0.06:
                x += 0.12
    P.col(-W_ / 2, -D / 2, 0, W_ / 2, D / 2, Hh + 0.08)
    return P


def lectern():
    P = Piece('SM_CastleI_Lectern_Book', 109)
    lathe(P, (0, 0, 0), [(0.22, 0.0), (0.24, 0.04), (0.1, 0.12), (0.06, 0.4), (0.09, 0.7), (0.07, 0.95), (0.12, 1.05)], 'timber', seg=12, wob=0.006)
    ax = Vector((1, 0, 0))
    ay = Vector((0, math.cos(0.5), math.sin(0.5)))
    az = ax.cross(ay)
    bx(P, (0, 0, 1.12), (0.62, 0.5, 0.05), 'timber', basis=(ax, ay, az), bevel=0.012)
    bx(P, (0, 0.04, 1.17), (0.5, 0.36, 0.06), 'pottery', basis=(ax, ay, az), bevel=0.01, lump=0.002)
    bx(P, (0, 0.04, 1.2), (0.46, 0.33, 0.04), 'straw', basis=(ax, ay, az), bevel=0.005, lump=0.002)
    P.col(-0.3, -0.25, 0, 0.3, 0.25, 1.3)
    return P


def bed_fourposter():
    P = Piece('SM_CastleI_Bed_FourPoster', 110)
    Wb, Lb = 1.6, 2.1
    bx(P, (0, 0, 0.3), (Wb + 0.1, Lb + 0.1, 0.12), 'timber', bevel=0.02)
    bx(P, (0, 0, 0.5), (Wb - 0.04, Lb - 0.04, 0.28), 'straw', bevel=0.06, lump=0.012, wonky=0.01)       # straw palliasse
    bx(P, (0, 0, 0.7), (Wb - 0.1, Lb - 0.12, 0.14), 'fabric', bevel=0.06, lump=0.014, wonky=0.01)        # blanket
    bx(P, (0, -Lb / 2 + 0.38, 0.84), (Wb - 0.3, 0.45, 0.16), 'wall', bevel=0.07, lump=0.015, wonky=0.01)  # pillow
    bx(P, (0, 0.35, 0.8), (Wb - 0.12, 1.1, 0.06), 'fur', bevel=0.03, lump=0.02, wonky=0.015)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (Wb / 2 + 0.04), sy * (Lb / 2 + 0.04)
            lathe(P, (x, y, 0), [(0.07, 0.0), (0.07, 0.3), (0.045, 0.45), (0.05, 0.9), (0.065, 1.0), (0.045, 1.2), (0.045, 2.2), (0.06, 2.28)], 'timber', seg=10, wob=0.006)
            ell(P, (x, y, 2.34), (0.06, 0.06, 0.08), 'trim', n=(8, 6))
    for s in (-1, 1):
        bx(P, (s * (Wb / 2 + 0.04), 0, 2.2), (0.06, Lb + 0.14, 0.1), 'timber')
        bx(P, (0, s * (Lb / 2 + 0.04), 2.2), (Wb + 0.14, 0.06, 0.1), 'timber')
    bx(P, (0, -Lb / 2 - 0.04, 1.3), (Wb, 0.07, 1.1), 'timber', bevel=0.02)                              # headboard
    carve_face(P, 'scroll', (0, -Lb / 2 - 0.0, 1.35), (0, 0, 1), (1, 0, 0), (0, 1, 0), 0.9, Wb - 0.2, seed=9)
    bx(P, (0, 0, 2.28), (Wb + 0.1, Lb + 0.1, 0.03), 'fabric', bevel=0.01, lump=0.01, wonky=0.008)       # canopy
    for sx in (-1, 1):
        cloth(P, (sx * (Wb / 2 + 0.05), Lb / 2 + 0.04, 1.35), 0.55, 1.8, 'fabric', amp=0.05, nx=6, ny=14)  # tied-back curtains
    P.col(-Wb / 2, -Lb / 2, 0, Wb / 2, Lb / 2, 0.85)
    return P


def barrel():
    """Oak barrel of 20 separate staves, each with its own bow and a dark joint, hooped in iron with rivets, flat lid."""
    P = Piece('SM_CastleI_Barrel_Oak_Hooped', 111)
    ns, nz = 20, 10
    prof = lambda z: 0.27 + 0.11 * math.sin(math.pi * z) ** 0.9 * 1.0
    for i in range(ns):
        a0, a1 = 2 * math.pi * i / ns, 2 * math.pi * (i + 1) / ns
        gap = 0.012
        k = P.r.uniform(0.7, 1.0)
        P.shade = (k, k, k)
        rings = []
        for j in range(nz + 1):
            z = j / nz
            r_ = prof(z)
            row = []
            for a in (a0 + gap, (a0 + a1) / 2, a1 - gap):
                bow = 0.012 * (1 - abs(a - (a0 + a1) / 2) / ((a1 - a0) / 2)) if False else 0.0
                row.append((r_ * math.cos(a), r_ * math.sin(a), z * 1.0))
            rings.append(row)
        for j in range(nz):
            for t in range(2):
                P.quad([rings[j][t], rings[j][t + 1], rings[j + 1][t + 1], rings[j + 1][t]], 'timber')
        # inner face, ends and edge faces so each stave is closed
        irr = lambda p: (p[0] * 0.93, p[1] * 0.93, p[2])
        for j in range(nz):
            for t in range(2):
                P.quad([irr(rings[j][t]), irr(rings[j + 1][t]), irr(rings[j + 1][t + 1]), irr(rings[j][t + 1])], 'timber')
        for j in range(nz):
            P.quad([rings[j][0], rings[j + 1][0], irr(rings[j + 1][0]), irr(rings[j][0])], 'timber')
            P.quad([rings[j][2], irr(rings[j][2]), irr(rings[j + 1][2]), rings[j + 1][2]], 'timber')
        for t in range(2):
            P.quad([rings[0][t], irr(rings[0][t]), irr(rings[0][t + 1]), rings[0][t + 1]], 'timber')
            P.quad([rings[nz][t], rings[nz][t + 1], irr(rings[nz][t + 1]), irr(rings[nz][t])], 'timber')
    lathe(P, (0, 0, 0), [(0.0, 0.95), (0.27, 0.96), (0.27, 1.0), (0.0, 1.0)], 'timber', seg=24, wob=0.004)         # lid
    for z, h in ((0.1, 0.045), (0.27, 0.04), (0.73, 0.04), (0.9, 0.045)):
        r_ = prof(z) + 0.008
        ring_beam(P, (0, 0), r_, z, 0.022, 'iron', n=28, hh=h)
        rivets(P, [(r_ * 1.02 * math.cos(a), r_ * 1.02 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], r=0.011)
    P.col(-0.38, -0.38, 0, 0.38, 0.38, 1.0)
    return P


# ------------------------------------------------------------------ light
def chandelier():
    """An iron ring chandelier hung on three chains: 12 candles. Origin at the hanging point (the ring is 1.8 m below)."""
    P = Piece('SM_CastleI_Chandelier_Iron_Ring', 120)
    R = 0.95
    zr = -1.8
    ring_beam(P, (0, 0), R, zr, 0.06, 'iron', n=28, hh=0.07)
    ring_beam(P, (0, 0), R - 0.14, zr - 0.03, 0.035, 'iron', n=24, hh=0.035)
    for k in range(3):
        a = 2 * math.pi * k / 3
        tube(P, [(R * math.cos(a), R * math.sin(a), zr), (R * 0.5 * math.cos(a), R * 0.5 * math.sin(a), zr * 0.55), (0, 0, 0)], 0.04, 0.035, 'iron', sides=6)
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        x, y = R * math.cos(a), R * math.sin(a)
        P.blk((x, y, zr + 0.06), (0.09, 0.09, 0.05), 'iron', bevel=0.01, res=0.5)
        lathe(P, (x, y, zr + 0.08), [(0.026, 0.0), (0.028, 0.16), (0.014, 0.17), (0.0, 0.17)], 'bone' if False else 'trim', seg=8)
        ell(P, (x, y, zr + 0.28), (0.018, 0.018, 0.04), 'glow', n=(6, 5))
    lathe(P, (0, 0, 0), [(0.0, -0.45), (0.05, -0.42), (0.1, -0.3), (0.05, -0.15), (0.0, 0.0)], 'iron', seg=8)
    return P


def candelabra():
    P = Piece('SM_CastleI_Candelabra_Standing_Iron', 121)
    lathe(P, (0, 0, 0), [(0.0, 0.0), (0.24, 0.0), (0.26, 0.03), (0.12, 0.12), (0.04, 0.3), (0.06, 0.6), (0.035, 0.9), (0.05, 1.3), (0.03, 1.5)], 'iron', seg=12, wob=0.005)
    for k in range(5):
        a = math.pi * k / 4
        x = -0.4 + 0.2 * k
        ytip = 0.0
        pts = [(0, 0, 1.3 + (0.0)), (x * 0.5, 0, 1.2 + 0.05), (x, 0, 1.5 + 0.1 * (k % 2))]
        tube(P, pts, 0.025, 0.02, 'iron', sides=6)
        zc = pts[-1][2]
        P.blk((x, 0, zc + 0.01), (0.07, 0.07, 0.025), 'iron', bevel=0.008, res=0.5)
        lathe(P, (x, 0, zc + 0.02), [(0.026, 0.0), (0.028, 0.22), (0.014, 0.23), (0.0, 0.23)], 'trim', seg=8)
        ell(P, (x, 0, zc + 0.28), (0.02, 0.02, 0.045), 'glow', n=(6, 5))
    P.col(-0.45, -0.25, 0, 0.45, 0.25, 1.7)
    return P


def sconce():
    P = Piece('SM_CastleI_Sconce_Torch_Wall', 122)
    bx(P, (0, 0.02, 1.9), (0.16, 0.04, 0.28), 'iron', bevel=0.01, lump=0.001)
    tube(P, [(0, 0.04, 1.85), (0, 0.22, 1.82), (0, 0.3, 1.78)], 0.045, 0.045, 'iron', sides=6)
    lathe(P, (0, 0.32, 1.7), [(0.0, 0.0), (0.06, 0.04), (0.08, 0.1), (0.07, 0.14), (0.0, 0.14)], 'iron', seg=10)
    lathe(P, (0, 0.32, 1.72), [(0.04, 0.0), (0.045, 0.45), (0.03, 0.46), (0.0, 0.46)], 'timber', seg=8, wob=0.01)
    ell(P, (0, 0.32, 2.3), (0.08, 0.08, 0.17), 'glow', n=(10, 8), amp=0.1)
    return P


def brazier():
    P = Piece('SM_CastleI_Brazier_Iron_Standing', 123)
    for k in range(3):
        a = 2 * math.pi * k / 3
        tube(P, [(0.2 * math.cos(a), 0.2 * math.sin(a), 0.85), (0.3 * math.cos(a), 0.3 * math.sin(a), 0.4), (0.33 * math.cos(a), 0.33 * math.sin(a), 0.0)], 0.05, 0.045, 'iron', sides=6)
    lathe(P, (0, 0, 0), [(0.0, 0.78), (0.3, 0.8), (0.46, 0.95), (0.5, 1.02), (0.47, 1.03), (0.42, 0.97), (0.26, 0.86), (0.0, 0.84)], 'iron', seg=20, wob=0.005)
    ring_beam(P, (0, 0), 0.31, 0.4, 0.03, 'iron', n=14, hh=0.03)
    lathe(P, (0, 0, 0), [(0.0, 0.9), (0.38, 0.95), (0.4, 1.0), (0.0, 1.05)], 'glow', seg=14, wob=0.02)
    for k in range(6):
        a = 2 * math.pi * k / 6
        ell(P, (0.15 * math.cos(a), 0.15 * math.sin(a), 1.15), (0.06, 0.06, 0.16), 'glow', n=(8, 6), amp=0.2)
    P.col(-0.5, -0.5, 0, 0.5, 0.5, 1.1)
    return P


# ------------------------------------------------------------------ hangings
def hanging_surface(P, w, h, y, matfn, amp=0.025, nx=36, ny=54, rod=True, swallow=0.0, thick=0.012):
    """A cloth with folds and a woven pattern: matfn(u, v) -> material key for the cell. Top at z = h, hangs down to 0. Back at y."""
    us = np.linspace(0, 1, nx + 1)
    vs = np.linspace(0, 1, ny + 1)
    seed = P.r.uniform(0, 30)
    def pt(i, j, side):
        u, v = us[i], vs[j]
        x = (u - 0.5) * w
        z = v * h
        fold = (math.sin(u * 6.28 * 3.5 + seed) * amp + noise.noise(Vector((u * 3, v * 2, seed))) * amp * 0.9) * (0.25 + 0.75 * (1 - v))
        zz = z
        return (x, y + 0.03 + fold + side * thick, zz)
    for j in range(ny):
        for i in range(nx):
            um, vm = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
            if swallow and vm < swallow * (1 - abs(um - 0.5) * 2):
                continue
            m = matfn(um, vm)
            k = 0.82 + 0.18 * math.sin(um * 40 + vm * 33)
            P.shade = (k, k, k)
            P.quad([pt(i, j, 1), pt(i + 1, j, 1), pt(i + 1, j + 1, 1), pt(i, j + 1, 1)][::-1], m)
            P.quad([pt(i, j, -1), pt(i + 1, j, -1), pt(i + 1, j + 1, -1), pt(i, j + 1, -1)], m)
    # close the edges with thin strips
    P.shade = (0.5, 0.5, 0.5)
    for i in range(nx):
        for j, edge in ((ny - 1, ny), (0, 0)):
            if edge == 0 and swallow:
                continue
            P.quad([pt(i, edge, 1), pt(i + 1, edge, 1), pt(i + 1, edge, -1), pt(i, edge, -1)], 'fabric')
    for j in range(ny):
        P.quad([pt(0, j, -1), pt(0, j + 1, -1), pt(0, j + 1, 1), pt(0, j, 1)], 'fabric')
        P.quad([pt(nx, j, 1), pt(nx, j + 1, 1), pt(nx, j + 1, -1), pt(nx, j, -1)], 'fabric')
    if rod:
        P.blk((0, y + 0.02, h + 0.03), (w + 0.28, 0.045, 0.045), 'timber', bevel=0.012, lump=0.001, res=0.5)
        for s in (-1, 1):
            ell(P, (s * (w / 2 + 0.16), y + 0.02, h + 0.03), (0.04, 0.04, 0.04), 'trim', n=(8, 6))


def pat_tapestry(u, v):
    """Border, lattice and a central lozenge; red field, gold lines, cream grounds."""
    if min(u, 1 - u) < 0.06 or min(v, 1 - v) < 0.035:
        return 'trim'
    if min(u, 1 - u) < 0.095 or min(v, 1 - v) < 0.06:
        return 'wall'
    du, dv = abs(u - 0.5) * 2, abs(v - 0.5) * 2
    if du * 0.55 + dv * 0.55 < 0.52:
        if du * 0.55 + dv * 0.55 > 0.46:
            return 'trim'
        if du * 0.55 + dv * 0.55 < 0.12:
            return 'trim'
        return 'wall' if (int(u * 10) + int(v * 14)) % 2 == 0 else 'fabric'
    lat = (abs(((u * 8) % 1) - 0.5) + abs(((v * 11) % 1) - 0.5))
    return 'trim' if abs(lat - 0.5) < 0.05 else 'fabric'


def tapestry():
    P = Piece('SM_CastleI_Tapestry_Wall_2x3', 130)
    hanging_surface(P, 2.0, 2.8, 0.0, pat_tapestry)
    return P


def banner():
    P = Piece('SM_CastleI_Banner_Heraldic_Long', 131)
    def pat(u, v):
        if min(u, 1 - u) < 0.07 or v > 0.93:
            return 'trim'
        if abs(u - 0.5) < 0.13 and 0.18 < v < 0.9:
            return 'trim'
        if abs(v - 0.55) < 0.06 and 0.2 < u < 0.8:
            return 'trim'
        return 'fabric'
    hanging_surface(P, 0.9, 3.0, 0.0, pat, swallow=0.12, nx=22, ny=64)
    return P


def shield_wall():
    P = Piece('SM_CastleI_Shield_Heater_Wall', 132)
    nx, nz = 24, 30
    pts = {}
    for j in range(nz + 1):
        for i in range(nx + 1):
            v = j / nz
            u = i / nx
            half = 0.26 * (1.0 if v > 0.45 else max(0.0, (v / 0.45)) ** 0.75)
            x = (u - 0.5) * 2 * half
            z = 1.1 + (v - 0.5) * 0.68
            dome = 0.028 * (1 - (x / 0.3) ** 2) * (1 - ((v - 0.55) * 1.6) ** 2) if abs(x) < 0.3 else 0.0
            pts[(i, j)] = (x, 0.045 + max(dome, 0.0), z)
    for j in range(nz):
        for i in range(nx):
            u = (i + 0.5) / nx
            v = (j + 0.5) / nz
            m = 'trim' if (abs(u - 0.5) < 0.09 or abs(v - 0.7) < 0.05) else 'fabric'
            q = [pts[(i, j)], pts[(i + 1, j)], pts[(i + 1, j + 1)], pts[(i, j + 1)]]
            P.shade = (0.9, 0.9, 0.9)
            tip = q[0][0] == q[1][0] and q[0][2] == q[1][2]
            fq = [q[0], q[2], q[3]] if tip else q
            bq = [(x, 0.012, z) for x, _, z in fq]
            P.quad(fq[::-1], m)
            P.quad(bq, m)
    # close the sheet into a solid: strips between the front and the flat back along the sides and the top
    def back(p):
        return (p[0], 0.012, p[2])
    P.shade = (0.5, 0.5, 0.5)
    for j in range(nz):
        for i0 in (0, nx - 1):
            a, b = pts[(i0 + (1 if i0 else 0), j)], pts[(i0 + (1 if i0 else 0), j + 1)]
            if a[0] == b[0] and a[2] == b[2]:
                continue
            q = [a, b, back(b), back(a)]
            P.quad(q if i0 == 0 else q[::-1], 'iron')
    for i in range(nx):
        a, b = pts[(i, nz)], pts[(i + 1, nz)]
        P.quad([a, b, back(b), back(a)][::-1], 'iron')
    # rim and boss
    for i in range(nx):
        a, b = pts[(i, nz)], pts[(i + 1, nz)]
        P.beam((a[0], 0.05, a[2]), (b[0], 0.05, b[2]), 0.03, 'iron', j=0.0)
    for j in range(nz):
        for s in (0, nx):
            a, b = pts[(s, j)], pts[(s, j + 1)]
            P.beam((a[0], 0.05, a[2]), (b[0], 0.05, b[2]), 0.03, 'iron', j=0.0)
    ell(P, (0, 0.08, 1.2), (0.07, 0.04, 0.07), 'iron', n=(12, 8))
    return P


def rug_long():
    P = Piece('SM_CastleI_Rug_Long_Woven_1x3', 133)
    W_, L_ = 1.4, 3.6
    nx, ny = 50, 120
    xs = np.linspace(-W_ / 2, W_ / 2, nx + 1)
    ys = np.linspace(-L_ / 2, L_ / 2, ny + 1)
    X, Y = np.meshgrid(xs, ys)
    d = 0.008 + 0.003 * np.sin(X * 90) * np.sin(Y * 110) + vnoise(X, Y, 4, scales=((5, 0.004),))
    edge = np.minimum(np.minimum(xs[None, :] + W_ / 2, W_ / 2 - xs[None, :]), np.minimum(ys[:, None] + L_ / 2, L_ / 2 - ys[:, None]))
    d = d * smooth(edge / 0.05)
    for j in range(ny):
        for i in range(nx):
            u, v = (i + 0.5) / nx, (j + 0.5) / ny
            e = min(u, 1 - u) * W_
            f = min(v, 1 - v) * L_
            if min(e, f) < 0.05:
                m = 'trim'
            elif min(e, f) < 0.2:
                m = 'wall'
            elif min(e, f) < 0.27:
                m = 'fabric'
            else:
                du = abs(u - 0.5) * W_
                dv = ((v * L_) % 0.9) - 0.45
                m = 'trim' if (du + abs(dv) * 0.7) < 0.22 and (du + abs(dv) * 0.7) > 0.17 else ('wall' if du + abs(dv) * 0.7 < 0.12 else 'fabric')
            q = [(X[j, i], Y[j, i], d[j, i]), (X[j, i + 1], Y[j, i + 1], d[j, i + 1]), (X[j + 1, i + 1], Y[j + 1, i + 1], d[j + 1, i + 1]), (X[j + 1, i], Y[j + 1, i], d[j + 1, i])]
            k = 0.85 + 0.15 * math.sin(i * 0.8 + j * 0.6)
            P.shade = (k, k, k)
            P.quad(q, m)
            P.quad([(x, y, -0.002) for x, y, z in q][::-1], m)
    # edge strips so the rug is a closed thin solid
    P.shade = (0.5, 0.5, 0.5)
    for i in range(nx):
        for j in (0, ny):
            a, b = (j, i), (j, i + 1)
            P.quad([(X[a], Y[a], d[a]), (X[b], Y[b], d[b]), (X[b], Y[b], -0.002), (X[a], Y[a], -0.002)][::(1 if j == 0 else -1)], 'trim')
    for j in range(ny):
        for i in (0, nx):
            a, b = (j, i), (j + 1, i)
            P.quad([(X[a], Y[a], d[a]), (X[b], Y[b], d[b]), (X[b], Y[b], -0.002), (X[a], Y[a], -0.002)][::(-1 if i == 0 else 1)], 'trim')
    return P


# ------------------------------------------------------------------ arms
def sword(P, x, y, z0, length=1.0, mat='iron', wall=True):
    """A hanging arming sword: tapered blade with fuller, cross guard, wrapped grip, wheel pommel. Point down, hung on the wall at (x, y)."""
    bl = length * 0.78
    pts = [(x, y, z0 - bl * t) for t in (0, 0.5, 1.0)]
    # blade: two flat boxes tapering
    bx(P, (x, y, z0 - bl * 0.25 - 0.02), (0.045, 0.012, bl * 0.5), mat, bevel=0.004, lump=0.0, res=0.8, wonky=0.0, chips=0.0)
    bx(P, (x, y, z0 - bl * 0.75 - 0.02), (0.032, 0.012, bl * 0.5), mat, bevel=0.004, lump=0.0, res=0.8, wonky=0.0, chips=0.0)
    spike(P, (x, y, z0 - bl - 0.02), (x, y, z0 - bl - 0.11), 0.032, mat)
    bx(P, (x, y, z0 + 0.0), (0.24, 0.03, 0.028), 'iron', bevel=0.008, lump=0.0, res=0.8, wonky=0.0, chips=0.0)
    lathe(P, (x, y, z0), [(0.016, 0.01), (0.017, 0.2), (0.012, 0.2), (0.0, 0.2)], 'fabric', seg=8)
    lathe(P, (x, y, z0 + 0.2), [(0.0, 0.0), (0.035, 0.0), (0.04, 0.02), (0.035, 0.04), (0.0, 0.04)], 'trim', seg=10)


def spike(P, base, tip, w, mat):
    base, tip = Vector(base), Vector(tip)
    d = tip - base
    ax = d.normalized()
    ay = ax.cross(Vector((0, 1, 0)))
    if ay.length < 1e-4:
        ay = ax.cross(Vector((1, 0, 0)))
    ay.normalize()
    az = ax.cross(ay)
    hw = w / 2
    pts = [base + ay * hw + az * 0.006, base - ay * hw + az * 0.006, base - ay * hw - az * 0.006, base + ay * hw - az * 0.006]
    for a, b in zip(range(4), (1, 2, 3, 0)):
        P.quad([pts[a], pts[b], tip], mat)
    P.quad(pts[::-1], mat)


def weapon_rack():
    P = Piece('SM_CastleI_WeaponRack_Wall_Swords_Spears', 140)
    bx(P, (0, 0.05, 1.45), (2.2, 0.1, 0.12), 'timber', bevel=0.02)
    bx(P, (0, 0.05, 0.75), (2.2, 0.1, 0.1), 'timber', bevel=0.02)
    for x in (-1.0, 1.0):
        bx(P, (x, 0.04, 1.1), (0.11, 0.08, 1.0), 'timber', bevel=0.02)
    for k, x in enumerate((-0.8, -0.4, 0.0, 0.4, 0.8)):
        sword(P, x, 0.12, 1.45 - 0.01, 1.0 + 0.05 * (k % 2))
        bx(P, (x, 0.1, 0.78), (0.07, 0.07, 0.05), 'timber', bevel=0.01) if False else None
    # spears on the lower rack
    for x in (-0.85, -0.5, 0.5, 0.85):
        P.beam((x, 0.14, 0.2), (x, 0.14, 2.35), 0.03, 'timber', j=0.001)
        spike(P, (x, 0.14, 2.35), (x, 0.14, 2.62), 0.07, 'iron')
        P.blk((x, 0.14, 2.35), (0.05, 0.05, 0.1), 'iron', bevel=0.01, res=0.5)
    # battle axe in the middle
    P.beam((0.0, 0.14, 0.15), (0.0, 0.14, 2.1), 0.035, 'timber', j=0.001)
    bx(P, (0.0, 0.14, 2.0), (0.28, 0.012, 0.24), 'iron', bevel=0.006, lump=0.0, res=0.6, wonky=0.0, chips=0.0)
    return P


def table_setting():
    P = Piece('SM_CastleI_Table_Setting_Feast', 141)
    for k, (x, y) in enumerate(((-0.8, 0.15), (-0.2, -0.15), (0.35, 0.18), (0.9, -0.1))):
        lathe(P, (x, y, 0), [(0.0, 0.0), (0.07, 0.0), (0.13, 0.025), (0.14, 0.03), (0.07, 0.015), (0.0, 0.01)], 'pottery', seg=14)
        lathe(P, (x + 0.12, y - 0.19, 0), [(0.0, 0.0), (0.03, 0.0), (0.012, 0.03), (0.012, 0.08), (0.04, 0.14), (0.045, 0.16), (0.0, 0.15)], 'trim', seg=10)
    ell(P, (-0.2, -0.1, 0.05), (0.15, 0.09, 0.055), 'straw', n=(12, 8), amp=0.06)
    lathe(P, (0.0, 0.0, 0), [(0.0, 0.0), (0.08, 0.0), (0.095, 0.06), (0.06, 0.16), (0.03, 0.2), (0.04, 0.26), (0.0, 0.26)], 'pottery', seg=12, wob=0.01)
    lathe(P, (0.55, -0.2, 0), [(0.0, 0.0), (0.035, 0.0), (0.035, 0.12), (0.0, 0.12)], 'trim', seg=8)
    ell(P, (0.55, -0.2, 0.16), (0.014, 0.014, 0.03), 'glow', n=(6, 5))
    ell(P, (0.35, 0.18, 0.05), (0.06, 0.06, 0.04), 'foliage', n=(8, 6), amp=0.15)
    return P
