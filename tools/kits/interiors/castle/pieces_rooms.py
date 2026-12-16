"""Round 2: chapel, dungeon, kitchen, armoury and library sets. Props stand on z = 0; wall pieces follow the 4 m / room +y rules."""
from lib import *
from stone import *
from shapes import *
from carving import carve_face
from pieces_props import bx, spike
import pieces_walls as W

T = WT


# ------------------------------------------------------------------ chapel
def chapel_altar():
    P = Piece('SM_CastleI_Chapel_Altar_Stone', 301)
    bx(P, (0, 0, 0.1), (2.3, 0.9, 0.2), 'stone', bevel=0.03, chips=0.01)
    bx(P, (0, 0, 0.62), (2.1, 0.7, 0.85), 'stone', bevel=0.03, chips=0.01)
    carve_face(P, 'scroll', (0, 0.355, 0.62), (1, 0, 0), (0, 0, 1), (0, 1, 0), 1.8, 0.6, seed=41, mat='stone')
    bx(P, (0, 0, 1.08), (2.3, 0.85, 0.07), 'stone', bevel=0.02)
    bx(P, (0, 0.02, 1.13), (2.2, 0.8, 0.02), 'fabric', bevel=0.005, lump=0.004)
    bx(P, (0, 0.46, 0.9), (2.1, 0.02, 0.5), 'fabric', bevel=0.005, lump=0.01, wonky=0.006)
    bx(P, (0, -0.15, 1.5), (0.07, 0.07, 0.75), 'trim', bevel=0.01)
    bx(P, (0, -0.15, 1.72), (0.4, 0.07, 0.07), 'trim', bevel=0.01)
    for x in (-0.7, 0.7):
        lathe(P, (x, 0.0, 1.14), [(0.0, 0.0), (0.07, 0.0), (0.03, 0.1), (0.04, 0.35), (0.07, 0.38), (0.0, 0.38)], 'trim', seg=10)
        lathe(P, (x, 0.0, 1.5), [(0.025, 0.0), (0.027, 0.3), (0.0, 0.3)], 'bone' if False else 'pottery', seg=8)
        ell(P, (x, 0, 1.84), (0.02, 0.02, 0.045), 'glow', n=(6, 5))
    P.col(-1.15, -0.45, 0, 1.15, 0.45, 1.12)
    return P


def pew():
    P = Piece('SM_CastleI_Chapel_Pew_Oak_2m', 302)
    bx(P, (0, 0, 0.45), (2.0, 0.42, 0.05), 'timber', bevel=0.012)
    bx(P, (0, -0.2, 0.85), (2.0, 0.05, 0.8), 'timber', bevel=0.012)
    bx(P, (0, -0.2, 1.27), (2.0, 0.08, 0.06), 'timber', bevel=0.02)
    for s in (-1, 1):
        x = s * 1.0
        bx(P, (x, 0.0, 0.62), (0.07, 0.62, 1.24), 'timber', bevel=0.02)
        carve_face(P, 'scroll', (x + s * 0.036, 0.0, 0.7), (0, 0, 1), (0, 1, 0), (s, 0, 0), 0.8, 0.5, seed=50 + s)
        ell(P, (x, 0.0, 1.3), (0.05, 0.05, 0.07), 'timber', n=(8, 6))
    bx(P, (0, 0.18, 0.12), (1.96, 0.05, 0.2), 'timber', bevel=0.01)
    P.col(-1.05, -0.25, 0, 1.05, 0.3, 1.3)
    return P


def font():
    P = Piece('SM_CastleI_Chapel_Font_Baptismal', 303)
    n = 8
    lathe(P, (0, 0, 0), [(0.0, 0.0), (0.46, 0.0), (0.46, 0.08), (0.4, 0.12), (0.36, 0.2)], 'stone', seg=24, wob=0.004)
    lathe(P, (0, 0, 0), [(0.36, 0.2), (0.2, 0.26), (0.19, 0.3), (0.2, 0.34), (0.19, 0.4), (0.2, 0.62), (0.26, 0.68), (0.36, 0.74)], 'stone', seg=24, wob=0.004)
    for k in range(n):                                    # eight panels with little pointed arches round the bowl
        a = 2 * math.pi * k / n
        ax = Vector((-math.sin(a), math.cos(a), 0)); az = Vector((math.cos(a), math.sin(a), 0))
        P.blk((az.x * 0.5, az.y * 0.5, 0.88), (0.36, 0.1, 0.26), 'stone', basis=(ax, az, (0, 0, 1)), bevel=0.03, lump=0.004, res=0.3, wonky=0.003, chips=0.01)
        P.blk((az.x * 0.545, az.y * 0.545, 0.88), (0.24, 0.03, 0.18), 'stone', basis=(ax, az, (0, 0, 1)), bevel=0.012, res=0.4)
    lathe(P, (0, 0, 0), [(0.36, 0.74), (0.55, 0.78), (0.58, 0.84), (0.58, 1.0), (0.54, 1.02), (0.0, 1.02)], 'stone', seg=24, wob=0.004)
    lathe(P, (0, 0, 0.99), [(0.0, 0.0), (0.46, 0.0), (0.46, 0.02), (0.0, 0.02)], 'wall', seg=24)
    P.col(-0.58, -0.58, 0, 0.58, 0.58, 1.04)
    return P


def pulpit():
    P = Piece('SM_CastleI_Chapel_Pulpit_Stone', 304)
    lathe(P, (0, 0, 0), [(0.0, 0.0), (0.34, 0.0), (0.34, 0.08), (0.2, 0.18), (0.16, 0.3), (0.16, 1.0), (0.3, 1.2), (0.5, 1.45), (0.62, 1.6)], 'stone', seg=24, wob=0.004)
    for k in range(8):
        a = 2 * math.pi * k / 8
        ax = Vector((-math.sin(a), math.cos(a), 0)); az = Vector((math.cos(a), math.sin(a), 0))
        P.blk((az.x * 0.6, az.y * 0.6, 1.9), (0.5, 0.12, 0.62), 'stone', basis=(ax, az, (0, 0, 1)), bevel=0.04, lump=0.004, res=0.3, wonky=0.003, chips=0.01)
        carve_face(P, 'scroll', (az.x * 0.667, az.y * 0.667, 1.9), (0, 0, 1), (-math.sin(a), math.cos(a), 0), (math.cos(a), math.sin(a), 0), 0.5, 0.38, seed=60 + k, mat='stone')
    lathe(P, (0, 0, 0), [(0.0, 1.58), (0.72, 1.6), (0.74, 1.66), (0.0, 1.66)], 'stone', seg=24, wob=0.004)
    lathe(P, (0, 0, 0), [(0.0, 2.2), (0.72, 2.2), (0.74, 2.26), (0.0, 2.26)], 'stone', seg=24, wob=0.004)
    P.col(-0.7, -0.7, 0, 0.7, 0.7, 2.3)
    return P


def tomb():
    P = Piece('SM_CastleI_Chapel_Tomb_Effigy', 305)
    bx(P, (0, 0, 0.35), (2.2, 1.0, 0.7), 'stone', bevel=0.04, chips=0.012)
    bx(P, (0, 0, 0.76), (2.3, 1.1, 0.1), 'stone', bevel=0.04)
    ell(P, (0, -0.0, 0.93), (0.95, 0.24, 0.1), 'stone', n=(16, 8), amp=0.05)      # the recumbent figure: body
    ell(P, (-0.85, 0, 0.96), (0.15, 0.13, 0.11), 'stone', n=(10, 8))              # head
    for s in (-1, 1):
        P.beam((0.0, s * 0.1, 0.95), (0.2, s * 0.15, 0.95), 0.06, 'stone')
    bx(P, (0.6, 0, 0.95), (0.9, 0.04, 0.04), 'iron', bevel=0.01)                   # sword at the side
    P.col(-1.15, -0.55, 0, 1.15, 0.55, 1.05)
    return P


def niche_saint():
    P = Piece('SM_CastleI_Wall_Niche_Saint', 306)
    o = Opening(-0.4, 0.4, 0.9, 1.9, rise=0.55)
    ashlar_slab(P, -1.2, 1.2, 0, 3.0, T, [], seed=31, res=0.025)
    bx(P, (0, T / 2 + 0.05, 1.4), (0.9, 0.12, 1.4), 'stone', bevel=0.04)
    arch_ring(P, Opening(-0.38, 0.38, 0.9, 1.7, rise=0.5), 0.3, t=0.1, depth=0.28, label=False)
    lathe(P, (0, T / 2 + 0.1, 0.9), [(0.0, 0.0), (0.22, 0.0), (0.2, 0.08), (0.12, 0.2), (0.14, 0.8), (0.1, 0.95), (0.0, 0.98)], 'stone', seg=12, wob=0.01)
    ell(P, (0, T / 2 + 0.1, 1.95), (0.09, 0.09, 0.11), 'stone', n=(10, 8))
    P.col(-1.2, -T / 2, 0, 1.2, T / 2, 3.0)
    return P


# ------------------------------------------------------------------ dungeon
def dungeon_wall():
    """Rough dark masonry: bigger blocks, deeper and more wandering joints, for cells and undercrofts."""
    P = Piece('SM_CastleI_Wall_Dungeon_Rough_4m', 311)
    ashlar_slab(P, -2, 2, 0, H, T, [], seed=33, res=0.02, hr=(0.3, 0.6), lr=(0.5, 1.3), joint=0.03, wob=2.2, dome=0.014, ew=(0.03, 0.06))
    W.col_wall(P, -2, 2, H, [])
    return P


def barred_opening(P, o, bars=7, thick=0.03):
    for k in range(bars):
        x = o.x0 + (k + 0.5) * o.W / bars
        bx(P, (x, 0, (o.z0 + o.top) / 2), (thick, thick, o.top - o.z0 + 0.1), 'iron', bevel=0.006, lump=0.001, res=0.6)
    for z in (o.z0 + 0.25, (o.z0 + o.top) / 2, o.top - 0.25):
        bx(P, (o.cx, 0.0, z), (o.W + 0.1, 0.04, 0.05), 'iron', bevel=0.008, lump=0.0, res=0.6)


def dungeon_cell_door():
    P = Piece('SM_CastleI_Wall_Dungeon_CellDoor_4m', 312)
    o = Opening(-0.5, 0.5, 0.0, 1.95, kind='rect', ztop=1.95)
    ashlar_slab(P, -2, 2, 0, H, T, [o], seed=34, res=0.02, hr=(0.3, 0.6), lr=(0.5, 1.3), joint=0.03, wob=2.2, dome=0.014, ew=(0.03, 0.06))
    arch_ring(P, o, T, t=0.3, label=False)
    quoins(P, o, T)
    barred_opening(P, o)
    bx(P, (0.35, T / 2 + 0.03, 1.0), (0.12, 0.04, 0.16), 'iron', bevel=0.01)                   # lock plate
    W.col_wall(P, -2, 2, H, [o])
    return P


def window_slit_dungeon():
    P = Piece('SM_CastleI_Wall_Dungeon_BarredSlit_4m', 313)
    o = Opening(-0.18, 0.18, 1.9, 2.5, kind='rect', ztop=2.5)
    ashlar_slab(P, -2, 2, 0, H, T, [o], seed=35, res=0.02, hr=(0.3, 0.6), lr=(0.5, 1.3), joint=0.03, wob=2.2, dome=0.014, ew=(0.03, 0.06))
    arch_ring(P, o, T, t=0.28, label=False)
    quoins(P, o, T)
    barred_opening(P, o, bars=4, thick=0.025)
    W.col_wall(P, -2, 2, H, [o])
    return P


def portcullis():
    P = Piece('SM_CastleI_Portcullis_Iron_2m5', 314)
    w, h = 2.5, 3.0
    for k in range(11):
        x = -w / 2 + 0.1 + k * (w - 0.2) / 10
        bx(P, (x, 0, h / 2), (0.07, 0.07, h), 'iron', bevel=0.012, lump=0.002, res=0.5)
        spike(P, (x, 0, 0.02), (x, 0, -0.18), 0.07, 'iron') if False else None
    for z in (0.4, 1.0, 1.6, 2.2, 2.8):
        bx(P, (0, 0.06, z), (w, 0.06, 0.08), 'iron', bevel=0.012, lump=0.002, res=0.5)
    for x in (-w / 2 + 0.05, w / 2 - 0.05):
        bx(P, (x, 0.03, h / 2), (0.1, 0.1, h), 'timber', bevel=0.02)
    P.col(-w / 2, -0.1, 0, w / 2, 0.1, h)
    return P


def chains_wall():
    P = Piece('SM_CastleI_Wall_Shackles_Chains', 315)
    bx(P, (0, 0.02, 1.9), (0.9, 0.04, 0.08), 'iron', bevel=0.01)
    for x in (-0.3, 0.3):
        pts = [(x, 0.04, 1.9)]
        for k in range(1, 9):
            pts.append((x + 0.02 * math.sin(k), 0.06 + 0.02 * k, 1.9 - 0.11 * k))
        for a, b in zip(pts, pts[1:]):
            P.beam(a, b, 0.035, 'iron', up=(1, 0, 0), j=0.0)
        lathe(P, (pts[-1][0], pts[-1][1], pts[-1][2] - 0.03), [(0.0, 0.0), (0.07, 0.0), (0.075, 0.05), (0.07, 0.1), (0.0, 0.1)], 'iron', seg=10) if False else None
        ring_beam(P, (pts[-1][0], pts[-1][1]), 0.065, pts[-1][2] - 0.05, 0.025, 'iron', n=10)
    return P


def stocks():
    P = Piece('SM_CastleI_Stocks_Oak', 316)
    for s in (-1, 1):
        bx(P, (s * 0.65, 0, 0.7), (0.12, 0.2, 1.4), 'timber', bevel=0.02)
    bx(P, (0, 0, 0.55), (1.4, 0.1, 0.1), 'timber', bevel=0.02)
    bx(P, (0, 0, 0.95), (1.3, 0.1, 0.1), 'timber', bevel=0.02)
    bx(P, (0, 0, 1.42), (1.5, 0.22, 0.08), 'timber', bevel=0.02)
    for x in (-0.3, 0.3):
        bx(P, (x, 0.07, 0.75), (0.01, 0.03, 0.4), 'iron') if False else None
    bx(P, (0, 0, 0.0 + 0.02), (1.6, 0.6, 0.04), 'timber', bevel=0.02)
    P.col(-0.75, -0.3, 0, 0.75, 0.3, 1.45)
    return P


def cot_stone():
    P = Piece('SM_CastleI_Dungeon_Cot_Stone_Straw', 317)
    bx(P, (0, 0, 0.2), (1.9, 0.85, 0.4), 'stone', bevel=0.04, chips=0.015, wonky=0.006)
    bx(P, (0, 0, 0.45), (1.7, 0.7, 0.12), 'straw', bevel=0.05, lump=0.02, wonky=0.015)
    bx(P, (0.2, 0.0, 0.55), (1.1, 0.55, 0.05), 'fabric', bevel=0.03, lump=0.015, wonky=0.01)
    P.col(-0.95, -0.43, 0, 0.95, 0.43, 0.55)
    return P


def floor_grate():
    P = Piece('SM_CastleI_Floor_DrainGrate_1m', 318)
    bx(P, (0, 0, -0.02), (1.0, 1.0, 0.04), 'stone', bevel=0.02)
    for k in range(9):
        bx(P, (-0.4 + 0.1 * k, 0, 0.0), (0.03, 0.9, 0.04), 'iron', bevel=0.006, lump=0.0, res=0.6)
    for y in (-0.44, 0.44):
        bx(P, (0, y, 0.0), (0.96, 0.05, 0.05), 'iron', bevel=0.008)
    P.col(-0.5, -0.5, -0.04, 0.5, 0.5, 0.02)
    return P


def bucket():
    P = Piece('SM_CastleI_Bucket_Wood_Hooped', 319)
    lathe(P, (0, 0, 0), [(0.0, 0.0), (0.16, 0.0), (0.21, 0.3), (0.19, 0.3), (0.145, 0.03), (0.0, 0.03)], 'timber', seg=14, wob=0.004)
    ring_beam(P, (0, 0), 0.19, 0.08, 0.02, 'iron', n=14, hh=0.025)
    ring_beam(P, (0, 0), 0.205, 0.24, 0.02, 'iron', n=14, hh=0.025)
    return P


# ------------------------------------------------------------------ kitchen
def kitchen_hearth():
    P = Piece('SM_CastleI_Kitchen_Hearth_Spit_3m', 321)
    bx(P, (-1.35, 0.5, 1.0), (0.5, 1.0, 2.0), 'stone', bevel=0.04, chips=0.012)
    bx(P, (1.35, 0.5, 1.0), (0.5, 1.0, 2.0), 'stone', bevel=0.04, chips=0.012)
    bx(P, (0, 0.5, 2.1), (3.2, 1.0, 0.3), 'stone', bevel=0.04, chips=0.012)
    bx(P, (0, 0.3, 2.9), (2.6, 0.6, 1.5), 'stone', bevel=0.04, chips=0.012)
    bx(P, (0, 0.05, 1.0), (2.2, 0.1, 2.0), 'iron', bevel=0.01, lump=0.004)
    bx(P, (0, 0.55, 0.05), (2.2, 0.9, 0.1), 'stone', bevel=0.02)
    for s in (-1, 1):
        bx(P, (s * 0.95, 0.55, 0.55), (0.06, 0.06, 1.1), 'iron', bevel=0.01)
        bx(P, (s * 0.95, 0.55, 1.1), (0.1, 0.1, 0.06), 'iron', bevel=0.01)
    tube(P, [(-0.95, 0.55, 1.1), (0.0, 0.55, 1.1), (0.95, 0.55, 1.1)], 0.04, 0.04, 'iron', up=(0, 1, 0), sides=6)
    ell(P, (0.0, 0.55, 1.1), (0.55, 0.12, 0.12), 'pottery', n=(14, 8), amp=0.06)           # a roast on the spit
    for k in range(6):
        P.blk((0.1 * k - 0.3, 0.55, 0.17 + 0.08 * (k % 2)), (0.5, 0.1, 0.1), 'timber', bevel=0.03, lump=0.01, res=0.3, wonky=0.01)
    ell(P, (0, 0.55, 0.28), (0.5, 0.2, 0.12), 'glow', n=(12, 8), amp=0.2)
    P.col(-1.6, 0, 0, 1.6, 1.0, 3.6)
    return P


def cauldron_hanging():
    P = Piece('SM_CastleI_Cauldron_Hanging_Iron', 322)
    lathe(P, (0, 0, 0), [(0.0, 0.0), (0.25, 0.02), (0.38, 0.2), (0.4, 0.4), (0.37, 0.42), (0.35, 0.4), (0.34, 0.22), (0.22, 0.06), (0.0, 0.05)], 'iron', seg=20, wob=0.005)
    tube(P, [(-0.38, 0, 0.4), (-0.2, 0, 0.75), (0, 0, 0.82), (0.2, 0, 0.75), (0.38, 0, 0.4)], 0.03, 0.03, 'iron', sides=6)
    lathe(P, (0, 0, 0.36), [(0.0, 0.0), (0.33, 0.0), (0.33, 0.01), (0.0, 0.01)], 'glow', seg=16, wob=0.02) if False else None
    P.col(-0.4, -0.4, 0, 0.4, 0.4, 0.8)
    return P


def table_butcher():
    P = Piece('SM_CastleI_Kitchen_Table_Butcher', 323)
    bx(P, (0, 0, 0.88), (2.0, 0.9, 0.14), 'timber', bevel=0.02, wonky=0.003)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx(P, (sx * 0.85, sy * 0.35, 0.4), (0.12, 0.12, 0.8), 'timber', bevel=0.02)
    bx(P, (0, 0, 0.3), (1.8, 0.7, 0.05), 'timber', bevel=0.01)
    bx(P, (-0.4, 0.1, 0.99), (0.45, 0.28, 0.06), 'timber', bevel=0.01)
    bx(P, (0.3, 0.0, 0.99), (0.3, 0.05, 0.02), 'iron', bevel=0.004, lump=0, res=0.8)
    ell(P, (0.6, 0.2, 1.02), (0.1, 0.07, 0.05), 'pottery', n=(8, 6), amp=0.1)
    P.col(-1.0, -0.45, 0, 1.0, 0.45, 0.96)
    return P


def hanging_hams():
    P = Piece('SM_CastleI_Kitchen_Hanging_Hams_Rack', 324)
    bx(P, (0, 0, 2.4), (2.0, 0.08, 0.06), 'timber', bevel=0.012)
    for k, x in enumerate((-0.8, -0.4, 0.0, 0.4, 0.8)):
        tube(P, [(x, 0, 2.4), (x, 0, 2.2)], 0.012, 0.012, 'fabric', sides=4)
        ell(P, (x, 0, 1.98), (0.1, 0.1, 0.24 if k % 2 == 0 else 0.18), 'pottery', n=(10, 8), amp=0.06)
    for x in (-0.6, 0.6):
        bx(P, (x, 0, 2.25), (0.01, 0.01, 0.3), 'fabric', bevel=0.002) if False else None
    for k in range(6):
        ell(P, (-0.9 + 0.36 * k, 0.0, 2.3), (0.05, 0.03, 0.06), 'foliage', n=(6, 5), amp=0.2)
    return P


def sack_pile():
    P = Piece('SM_CastleI_Sacks_Grain_Pile', 325)
    for x, y, z, r in ((0, 0, 0.2, 0.34), (0.55, 0.1, 0.18, 0.3), (0.28, -0.4, 0.2, 0.32), (0.25, -0.05, 0.52, 0.3)):
        ell(P, (x, y, z), (r * 0.8, r, r * 0.85), 'straw', n=(12, 8), amp=0.08)
        ell(P, (x, y, z + r * 0.78), (r * 0.25, r * 0.25, r * 0.12), 'straw', n=(8, 6))
    P.col(-0.4, -0.7, 0, 0.9, 0.4, 0.8)
    return P


def shelf_pots():
    P = Piece('SM_CastleI_Kitchen_Shelf_Pots', 326)
    for z in (0.5, 1.1, 1.7):
        bx(P, (0, 0.18, z), (1.8, 0.34, 0.05), 'timber', bevel=0.012)
    for x in (-0.85, 0.85):
        bx(P, (x, 0.17, 1.1), (0.06, 0.3, 1.4), 'timber', bevel=0.012)
    for z in (0.5, 1.1, 1.7):
        x = -0.75
        while x < 0.75:
            h = P.r.uniform(0.12, 0.26)
            r = P.r.uniform(0.05, 0.1)
            lathe(P, (x, 0.18, z + 0.025), [(0.0, 0.0), (r * 0.7, 0.0), (r, h * 0.4), (r * 0.9, h * 0.85), (r * 0.6, h), (0.0, h)], 'pottery', seg=10, wob=0.01)
            x += r * 2 + P.r.uniform(0.04, 0.12)
    return P


# ------------------------------------------------------------------ armoury and forge
def anvil():
    P = Piece('SM_CastleI_Smithy_Anvil_Stump', 331)
    lathe(P, (0, 0, 0), [(0.0, 0.0), (0.3, 0.0), (0.32, 0.1), (0.3, 0.6), (0.0, 0.62)], 'timber', seg=12, wob=0.01)
    bx(P, (0, 0, 0.7), (0.2, 0.5, 0.16), 'iron', bevel=0.02, lump=0.003)
    bx(P, (0, 0, 0.84), (0.14, 0.78, 0.12), 'iron', bevel=0.015, lump=0.002)
    spike(P, (0, 0.38, 0.84), (0, 0.65, 0.82), 0.1, 'iron')
    P.col(-0.3, -0.45, 0, 0.3, 0.55, 0.92)
    return P


def forge():
    P = Piece('SM_CastleI_Smithy_Forge_Stone', 332)
    bx(P, (0, 0, 0.45), (1.6, 1.2, 0.9), 'stone', bevel=0.04, chips=0.012)
    bx(P, (0, 0.0, 0.95), (1.3, 0.9, 0.1), 'iron', bevel=0.02)
    ell(P, (0, 0.0, 1.0), (0.45, 0.35, 0.1), 'glow', n=(12, 8), amp=0.25)
    bx(P, (0, -0.45, 1.9), (1.2, 0.3, 1.9), 'stone', bevel=0.04, chips=0.012)
    bx(P, (0, -0.1, 2.2), (1.4, 0.9, 0.12), 'stone', bevel=0.03)
    # bellows
    ax = Vector((1, 0, 0))
    bx(P, (1.1, 0.0, 0.75), (0.7, 0.45, 0.35), 'fabric', bevel=0.06, lump=0.01)
    bx(P, (1.55, 0.0, 0.75), (0.5, 0.06, 0.06), 'timber', bevel=0.01)
    P.col(-0.8, -0.6, 0, 0.8, 0.6, 1.0)
    return P


def armour_stand():
    P = Piece('SM_CastleI_Armour_Stand_Plate', 333)
    bx(P, (0, 0, 0.05), (0.6, 0.6, 0.1), 'timber', bevel=0.02)
    bx(P, (0, 0, 0.9), (0.08, 0.08, 1.7), 'timber', bevel=0.012)
    ell(P, (0, 0, 1.5), (0.22, 0.14, 0.28), 'iron', n=(14, 10), amp=0.03)                  # breastplate
    for s in (-1, 1):
        ell(P, (s * 0.27, 0, 1.68), (0.1, 0.1, 0.07), 'iron', n=(8, 6))
        P.beam((s * 0.28, 0, 1.6), (s * 0.34, 0.0, 1.2), 0.08, 'iron', j=0.0)
        P.beam((s * 0.12, 0, 0.94), (s * 0.13, 0.0, 0.45), 0.09, 'iron', j=0.0)
    lathe(P, (0, 0, 1.75), [(0.0, 0.0), (0.11, 0.0), (0.12, 0.1), (0.1, 0.2), (0.0, 0.24)], 'iron', seg=12, wob=0.005)
    bx(P, (0, 0.11, 1.9), (0.02, 0.01, 0.1), 'iron', bevel=0.003) if False else None
    ell(P, (0, 0, 1.12), (0.2, 0.12, 0.13), 'iron', n=(12, 8))
    P.col(-0.3, -0.3, 0, 0.3, 0.3, 2.0)
    return P


def shield_rack():
    P = Piece('SM_CastleI_Armoury_Shield_Rack', 334)
    bx(P, (0, 0.1, 0.05), (1.8, 0.3, 0.1), 'timber', bevel=0.02)
    bx(P, (0, 0.1, 1.2), (1.8, 0.06, 0.08), 'timber', bevel=0.02)
    for x in (-0.85, 0.85):
        bx(P, (x, 0.1, 0.6), (0.08, 0.1, 1.2), 'timber', bevel=0.02)
    for k, x in enumerate((-0.5, 0.0, 0.5)):
        lathe(P, (x, 0.12, 0.5), [(0.0, 0.0), (0.28, 0.0), (0.3, 0.03), (0.28, 0.06), (0.0, 0.06)], 'timber', seg=16) if False else None
        ell(P, (x, 0.16, 0.7), (0.3, 0.05, 0.3), 'fabric' if k != 1 else 'timber', n=(14, 8))
        ell(P, (x, 0.2, 0.7), (0.07, 0.04, 0.07), 'iron', n=(8, 6))
    P.col(-0.9, -0.05, 0, 0.9, 0.3, 1.3)
    return P


# ------------------------------------------------------------------ library
def bookshelf_wall_long():
    P = Piece('SM_CastleI_Library_Bookcase_Wall_4m', 341)
    Wd, D, Hh = 3.9, 0.4, 2.8
    bx(P, (0, D / 2, Hh / 2), (Wd, 0.04, Hh), 'timber', bevel=0.006)
    for x in [-Wd / 2 + 0.03 + k * (Wd - 0.06) / 4 for k in range(5)]:
        bx(P, (x, D / 2, Hh / 2), (0.05, D, Hh), 'timber', bevel=0.01)
    zs = [0.1, 0.55, 1.0, 1.45, 1.9, 2.35, Hh - 0.03]
    for z in zs:
        bx(P, (0, D / 2, z), (Wd, D, 0.04), 'timber', bevel=0.01)
    bx(P, (0, D / 2, Hh + 0.05), (Wd + 0.1, D + 0.08, 0.1), 'timber', bevel=0.02)
    for z0, z1 in zip(zs, zs[1:]):
        x = -Wd / 2 + 0.07
        while x < Wd / 2 - 0.1:
            w = P.r.uniform(0.03, 0.08)
            h = (z1 - z0 - 0.05) * P.r.uniform(0.7, 0.96)
            if x + w > Wd / 2 - 0.06:
                break
            if abs(((x + Wd / 2) % ((Wd - 0.06) / 4))) < 0.06 and False:
                x += 0.06
            sh = P.r.uniform(0.6, 1.0)
            bx(P, (x + w / 2, D / 2, z0 + 0.02 + h / 2), (w - 0.003, D - 0.12, h), 'pottery' if P.r.random() > 0.4 else 'fabric', bevel=0.006, lump=0.001, shade=(sh, sh, sh))
            x += w + 0.004
    P.col(-Wd / 2, 0, 0, Wd / 2, D, Hh)
    return P


def desk_scholar():
    P = Piece('SM_CastleI_Library_Desk_Scholar', 342)
    bx(P, (0, 0, 0.78), (1.6, 0.8, 0.07), 'timber', bevel=0.02)
    for sx in (-1, 1):
        bx(P, (sx * 0.7, 0, 0.38), (0.12, 0.7, 0.76), 'timber', bevel=0.02)
    bx(P, (0, 0.0, 0.35), (1.3, 0.05, 0.08), 'timber', bevel=0.01)
    bx(P, (-0.4, 0.05, 0.84), (0.4, 0.28, 0.05), 'pottery', bevel=0.01, lump=0.002)
    bx(P, (0.35, -0.1, 0.83), (0.4, 0.28, 0.03), 'straw', bevel=0.005, lump=0.002)
    lathe(P, (0.62, 0.2, 0.815), [(0.0, 0.0), (0.04, 0.0), (0.045, 0.07), (0.02, 0.1), (0.0, 0.1)], 'pottery', seg=8)
    lathe(P, (-0.7, -0.25, 0.815), [(0.0, 0.0), (0.03, 0.0), (0.03, 0.22), (0.0, 0.22)], 'trim', seg=8)
    ell(P, (-0.7, -0.25, 1.06), (0.018, 0.018, 0.04), 'glow', n=(6, 5))
    P.col(-0.8, -0.4, 0, 0.8, 0.4, 0.82)
    return P


def globe():
    P = Piece('SM_CastleI_Library_Globe_Stand', 343)
    lathe(P, (0, 0, 0), [(0.0, 0.0), (0.22, 0.0), (0.24, 0.04), (0.06, 0.12), (0.04, 0.6), (0.0, 0.62)], 'timber', seg=10)
    ell(P, (0, 0, 0.95), (0.3, 0.3, 0.3), 'pottery', n=(18, 12), amp=0.02)
    ring_beam(P, (0, 0), 0.33, 0.95, 0.03, 'trim', n=16, hh=0.03)
    P.col(-0.3, -0.3, 0, 0.3, 0.3, 1.3)
    return P


def scroll_rack():
    P = Piece('SM_CastleI_Library_Scroll_Rack', 344)
    for sx in (-1, 1):
        bx(P, (sx * 0.4, 0, 0.7), (0.06, 0.3, 1.4), 'timber', bevel=0.01)
    for z in (0.3, 0.7, 1.1):
        bx(P, (0, 0, z), (0.8, 0.3, 0.03), 'timber', bevel=0.008)
        for k in range(6):
            tube(P, [(-0.32 + k * 0.128, -0.1, z + 0.06), (-0.32 + k * 0.128, 0.1, z + 0.06)], 0.07, 0.07, 'straw', up=(0, 0, 1), sides=8)
    P.col(-0.45, -0.17, 0, 0.45, 0.17, 1.42)
    return P


ROOM_PIECES = [
    ('chapel', chapel_altar), ('chapel', pew), ('chapel', font), ('chapel', pulpit), ('chapel', tomb), ('chapel', niche_saint),
    ('dungeon', dungeon_wall), ('dungeon', dungeon_cell_door), ('dungeon', window_slit_dungeon), ('dungeon', portcullis), ('dungeon', chains_wall),
    ('dungeon', stocks), ('dungeon', cot_stone), ('dungeon', floor_grate), ('dungeon', bucket),
    ('kitchen', kitchen_hearth), ('kitchen', cauldron_hanging), ('kitchen', table_butcher), ('kitchen', hanging_hams), ('kitchen', sack_pile), ('kitchen', shelf_pots),
    ('armoury', anvil), ('armoury', forge), ('armoury', armour_stand), ('armoury', shield_rack),
    ('library', bookshelf_wall_long), ('library', desk_scholar), ('library', globe), ('library', scroll_rack),
]
