"""Interior pieces of the white marble kit: floors, ceilings and vaults, panelled walls, balconies, furniture, lighting.

4 m cell, 5 m storey, same as the exterior. Floors have their top at z = 0; a ceiling's underside is at z = 0 (put it at z = 5); walls stand on z = 0.
Interior walls are 0.5 m thick and finished on both sides. Room side of the door and niche walls is -y.
"""
import math
import numpy as np
from lib import *
from walls import *
from pieces_ext import baluster, balustrade, piece, newel
import pieces_ext as _ext

REG = []


def ipiece(name, group):
    def deco(fn):
        REG.append((name, group, fn))
        return fn
    return deco


# ------------------------------------------------------------------ floors
def floor_base(P, tile=1.0, n=4, checker=False):
    for i in range(n):
        for j in range(n):
            x0, y0 = -2 + i * tile, -2 + j * tile
            dark = checker and ((i + j) % 2 == 1)
            P.box(x0, y0, -0.3, x0 + tile, y0 + tile, 0.0, 'inlay' if dark else 'floor', bevel=0.0045, segs=1)


@ipiece('SM_WM_Floor_Tile_4x4', 'floors')
def floor_tile(P):
    floor_base(P)
    P.hull_box(-2, -2, -0.3, 2, 2, 0)


@ipiece('SM_WM_Floor_Checker_4x4', 'floors')
def floor_checker(P):
    floor_base(P, checker=True)
    P.hull_box(-2, -2, -0.3, 2, 2, 0)


@ipiece('SM_WM_Floor_Medallion_4x4', 'floors')
def floor_medallion(P):
    P.box(-2, -2, -0.3, 2, 2, -0.004, 'floor', bevel=0.0)
    # white slabs round the edge, the star and rings inlaid
    for i in range(4):
        for j in range(4):
            pass
    n = 24
    for k in range(n):
        a0 = 2 * math.pi * k / n
        a1 = 2 * math.pi * (k + 1) / n
        am = (a0 + a1) / 2
        long = (k % 2 == 0)
        r_out = 1.78 if long else 1.25
        tri = [(0.42 * math.cos(a0), 0.42 * math.sin(a0), 0), (r_out * math.cos(am), r_out * math.sin(am), 0), (0.42 * math.cos(a1), 0.42 * math.sin(a1), 0)]
        V = np.array(tri + [(x, y, -0.004) for x, y, _ in tri])
        P.add_polys(V, [[0, 1, 2], [3, 5, 4], [0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]], 'inlay' if long else 'gold')
    for (r0, r1) in ((0.0, 0.34), (1.9, 1.96), (0.36, 0.4)):
        P.lathe([(r0, -0.004), (r1, -0.004), (r1, 0.006), (r0, 0.006)], 'gold', seg=96, loop=True)
    # corner quatrefoils
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k in range(4):
                a = k * math.pi / 2
                P.lathe([(0.0, -0.004), (0.14, -0.004), (0.14, 0.005), (0.0, 0.005)], 'inlay', seg=20, cx=sx * 1.78 + 0.16 * math.cos(a), cy=sy * 1.78 + 0.16 * math.sin(a))
            P.lathe([(0.0, -0.004), (0.1, -0.004), (0.1, 0.007), (0.0, 0.007)], 'gold', seg=20, cx=sx * 1.78, cy=sy * 1.78)
    P.hull_box(-2, -2, -0.3, 2, 2, 0.0)


@ipiece('SM_WM_Floor_Slab_Stair_Opening_4x4', 'floors')
def floor_opening(P):
    """Upper floor slab with a 1.8 x 3.6 m stair well. 0.4 m thick, top at z = 0, well centred."""
    hx, hy = 0.9, 1.8
    us = samples(-2, 2, 0.1, points=[-hx, hx])
    vs_ = samples(-2, 2, 0.1, points=[-hy, hy])

    def sd(U, V):
        return np.maximum(np.abs(U) - hx, np.abs(V) - hy)

    sheet(P, us, vs_, lambda U, V: np.stack([U, V, 0 * U], -1), back=lambda U, V: np.stack([U, V, -0.4 + 0 * U], -1), sdf=lambda U, V: -(-sd(U, V)) * -1 if False else sd(U, V) * -1 * -1, mat='floor', snap_iter=0)
    path = [(-hx, -hy, 0.0), (hx, -hy, 0.0), (hx, hy, 0.0), (-hx, hy, 0.0)]
    P.sweep([(-0.05, -0.06), (-0.05, 0.03), (0.0, 0.05), (0.12, 0.05), (0.15, 0.02), (0.18, 0.0), (0.18, -0.06)], path, 'trim', closed=True, up=(0, 0, 1), a_sign=-1)
    P.hull_box(-2, -2, -0.4, -hx, 2, 0)
    P.hull_box(hx, -2, -0.4, 2, 2, 0)
    P.hull_box(-hx, -2, -0.4, hx, -hy, 0)
    P.hull_box(-hx, hy, -0.4, hx, 2, 0)


# ------------------------------------------------------------------ ceilings
@ipiece('SM_WM_Ceiling_Coffered_4x4', 'ceilings')
def ceiling_coffered(P):
    """Flat coffered ceiling, underside at z = 0, 0.6 m of stone above. Nine deep coffers with gold rosettes and gold-beaded ribs."""
    pitch = 4.0 / 3
    us = samples(-2, 2, 0.02, points=[-2 + pitch * k for k in range(4)])
    vs_ = us

    def depth(U, V):
        cu = (U + 2) % pitch - pitch / 2
        cv = (V + 2) % pitch - pitch / 2
        dd = np.minimum(pitch / 2 - np.abs(cu), pitch / 2 - np.abs(cv))
        rim = 0.03 * smooth(0.0, 0.03, dd) * (1 - smooth(0.05, 0.08, dd))
        coffer = 0.2 * smooth(0.1, 0.16, dd)
        step = 0.06 * smooth(0.16, 0.19, dd)
        rose = 0.05 * np.clip(1 - (np.hypot(cu, cv) / 0.18) ** 2, 0, 1) ** 0.6
        pet = 0.025 * np.clip(np.cos(8 * np.arctan2(cv, cu)), 0, 1) * smooth(0.1, 0.2, np.hypot(cu, cv)) * (1 - smooth(0.2, 0.3, np.hypot(cu, cv)))
        return rim + coffer + step - rose - pet

    sheet(P, us, vs_, lambda U, V: np.stack([U, V, depth(U, V)], -1), back=lambda U, V: np.stack([U, V, 0.6 + 0 * U], -1), mat='trim')
    for i in range(3):
        for j in range(3):
            cx, cy = -2 + pitch * (i + 0.5), -2 + pitch * (j + 0.5)
            P.lathe([(0.0, 0.27), (0.12, 0.27), (0.11, 0.24), (0.07, 0.205), (0.0, 0.19)], 'gold', seg=18, cx=cx, cy=cy)
    P.hull_box(-2, -2, 0, 2, 2, 0.6)


def groin(P, closed=()):
    """Groin vault over a 4 m bay: arches on all four sides, diagonal groins meeting in a gold boss. Springs from z = 0; crown at z = 2.0; flat top z = 2.7.
    `closed` lists sides ('+y', '+x', '-y', '-x') that get a 0.3 m tympanum wall filling the arch, for bays at the edge of a hall."""
    us = samples(-2, 2, 0.04, fine=[(-2, 2, 0.025)])

    def zf(U, V):
        a = np.sqrt(np.clip(4 - U * U, 0, None))
        b = np.sqrt(np.clip(4 - V * V, 0, None))
        return np.maximum(a, b)

    def rib(U, V):
        d = np.abs(np.abs(U) - np.abs(V)) / 1.414
        return 0.07 * (1 - smooth(0.04, 0.11, d)) * smooth(0.0, 0.1, 2.9 - np.hypot(U, V))

    sheet(P, us, us, lambda U, V: np.stack([U, V, zf(U, V) - rib(U, V)], -1), back=lambda U, V: np.stack([U, V, 2.7 + 0 * U], -1), mat='trim')
    P.lathe([(0.0, 2.0), (0.26, 2.0), (0.28, 1.94), (0.2, 1.86), (0.08, 1.8), (0.0, 1.76)], 'gold', seg=24)
    ang = np.linspace(0, math.pi, 41)
    fill = [(-2.0 * math.cos(t), 2.0 * math.sin(t)) for t in ang] + [(2.0, 0.0), (-2.0, 0.0)]
    fill = [(2.0 * math.cos(t), 2.0 * math.sin(t)) for t in ang]
    for side in closed:
        rz = {'+y': 0.0, '+x': -math.pi / 2, '-y': math.pi, '-x': math.pi / 2}[side]
        with P.at(move=(0, 0, 0), rz=rz):
            P.sweep([(x, z) for x, z in fill], [(0, 1.7, 0), (0, 2.0, 0)], 'trim', up=(0, 0, 1))
    P.hull_box(-2, -2, 0, 2, 2, 2.7)


@ipiece('SM_WM_Ceiling_Groin_Vault_4x4', 'ceilings')
def ceiling_groin(P):
    groin(P)


@ipiece('SM_WM_Ceiling_Groin_Vault_Edge_4x4', 'ceilings')
def ceiling_groin_edge(P):
    """Vault bay at the edge of a hall: the +y arch is filled by a tympanum wall. Rotate to put the wall where it is needed."""
    groin(P, ('+y',))


@ipiece('SM_WM_Ceiling_Groin_Vault_Corner_4x4', 'ceilings')
def ceiling_groin_corner(P):
    """Vault bay in the corner of a hall: the +y and +x arches are filled."""
    groin(P, ('+y', '+x'))


# ------------------------------------------------------------------ interior walls
def int_profile(V):
    sk = np.interp(V, [0, 0.38, 0.42, 0.5, 0.56], [0.05, 0.05, 0.06, 0.02, 0.0])
    dado = np.interp(V, [1.38, 1.42, 1.5, 1.56, 1.6], [0.0, 0.03, 0.05, 0.03, 0.0])
    crown = np.interp(V, [4.4, 4.45, 4.5, 4.6, 4.75, 4.9, 5.0], [0.0, 0.02, 0.04, 0.08, 0.13, 0.15, 0.14])
    return sk + dado + crown


def int_field(U, V, hw=2.0):
    h = int_profile(V)
    # raised wainscot panels and tall recessed panels, three across
    pitch = 4.0 / 3
    cu = (U + 2) % pitch - pitch / 2
    pdist = pitch / 2 - np.abs(cu)
    low = smooth(0.58, 0.6, V) * (1 - smooth(1.34, 1.36, V))
    dv_low = np.minimum(V - 0.6, 1.34 - V)
    d1 = np.minimum(pdist - 0.1, dv_low)
    h += 0.026 * low * smooth(0.0, 0.025, d1) * (1 - smooth(0.04, 0.05, d1) * 0.0) + 0.012 * low * smooth(0.06, 0.09, d1)
    up = smooth(1.66, 1.68, V) * (1 - smooth(4.3, 4.32, V))
    dv_up = np.minimum(V - 1.7, 4.28 - V)
    d2 = np.minimum(pdist - 0.12, dv_up)
    h += -0.022 * up * smooth(0.0, 0.025, d2) + 0.014 * up * smooth(0.03, 0.05, d2) * (1 - smooth(0.06, 0.09, d2)) + 0.008 * up * smooth(0.09, 0.14, d2)
    # pilasters on the seam (half on each side), three flutes
    dp = np.abs(np.abs(U) - 2.0)
    pil = (1 - smooth(0.2, 0.23, dp)) * smooth(0.5, 0.58, V) * (1 - smooth(4.38, 4.44, V))
    fl = np.where(dp < 0.17, np.sin(np.pi * ((dp / 0.17 * 1.5) % 1.0)) ** 0.8, 0.0) * smooth(0.85, 1.0, V) * (1 - smooth(4.0, 4.15, V))
    h += pil * (0.075 - 0.012 * fl)
    return h


def int_wall(P, hole=None, niche=None, seed=2, gold=True):
    T_ = 0.5
    us = samples(-2, 2, 0.02, points=[-2, 2, -2 + 4 / 3, 2 - 4 / 3])
    vs_ = samples(0, 5, 0.03, fine=[(0.35, 0.65, 0.01), (1.3, 1.7, 0.01), (4.35, 5.0, 0.012)])
    sd = sdf_arch(hole['cx'], hole['w'], hole['vb'], hole['vs']) if hole else None
    nsd = sdf_arch(niche['cx'], niche['w'], niche['vb'], niche['vs']) if niche else None

    def front(U, V):
        h = int_field(U, V)
        y = -T_ / 2 - h
        if nsd is not None:
            dd = -nsd(U, V)
            rec = smooth(0.0, 0.05, dd)
            phi = np.arctan2(V - niche['vs'], U - niche['cx'])
            shell = np.where(V > niche['vs'], 0.045 * np.abs(np.sin(8 * phi)) ** 0.7 * smooth(0.0, 0.12, dd), 0.0)
            clear = 1 - smooth(0.0, 0.04, dd)
            y = np.where(dd > 0, -T_ / 2 + 0.3 * rec - shell * 0, y * clear + (-T_ / 2 + 0.3) * (1 - clear))
            y = y + 0.0 * dd
            y = np.where(dd > 0, np.maximum(y, -T_ / 2 + 0.3 * rec) , y)
        return np.stack([U, y, V], -1)

    sheet(P, us, vs_, front, back=lambda U, V: np.stack([U, T_ / 2 + int_field(U, V), V], -1), sdf=sd, mat='wall')
    if hole:
        frame_opening(P, hole['cx'], hole['w'], hole['vb'], hole['vs'], -T_ / 2 + 0.002, -1, scale=0.9, gold=gold)
        frame_opening(P, hole['cx'], hole['w'], hole['vb'], hole['vs'], T_ / 2 - 0.002, 1, scale=0.9, gold=gold)
        top = hole['vs'] + hole['w'] / 2 + 0.24
        keystone_block(P, hole['cx'], top, -T_ / 2, -1, w=0.32, h=0.44)
        keystone_block(P, hole['cx'], top, T_ / 2, 1, w=0.32, h=0.44)
    if niche:
        frame_opening(P, niche['cx'], niche['w'], niche['vb'], niche['vs'], -T_ / 2 + 0.002, -1, scale=0.8, gold=gold)
        # shell half-dome ribs in gold
        for k in range(1, 8):
            a = math.pi * k / 8
            r = niche['w'] / 2 - 0.03
            P.tube([(niche['cx'] + r * math.cos(a) * t, -T_ / 2 + 0.29 - 0.01 * t, niche['vs'] + r * math.sin(a) * t) for t in np.linspace(0.08, 1.0, 14)], 0.012, 'gold', seg=6)
        # little base block
        P.box(niche['cx'] - niche['w'] / 2 + 0.02, -T_ / 2 + 0.01, niche['vb'] - 0.02, niche['cx'] + niche['w'] / 2 - 0.02, -T_ / 2 + 0.3, niche['vb'] + 0.04, 'trim', bevel=0.012)
    # gold line on the dado rail
    cut = hole or niche
    spans = [(-1.998, 1.998)] if not cut else [(-1.998, cut['cx'] - cut['w'] / 2 - 0.3), (cut['cx'] + cut['w'] / 2 + 0.3, 1.998)]
    for a, b in spans:
        if b > a:
            P.box(a, -T_ / 2 - 0.058, 1.505, b, -T_ / 2 - 0.04, 1.54, 'gold')
            P.box(a, T_ / 2 + 0.04, 1.505, b, T_ / 2 + 0.058, 1.54, 'gold')
    if not hole:
        P.hull_box(-2, -T_ / 2, 0, 2, T_ / 2, 5)
    else:
        r = hole['w'] / 2
        P.hull_box(-2, -T_ / 2, 0, hole['cx'] - r, T_ / 2, 5)
        P.hull_box(hole['cx'] + r, -T_ / 2, 0, 2, T_ / 2, 5)
        P.hull_box(hole['cx'] - r, -T_ / 2, hole['vs'] + r, hole['cx'] + r, T_ / 2, 5)


@ipiece('SM_WM_Wall_Int_Panelled_4m', 'interior_walls')
def int_panelled(P):
    int_wall(P)


@ipiece('SM_WM_Wall_Int_Door_4m', 'interior_walls')
def int_door(P):
    int_wall(P, hole=dict(cx=0.0, w=1.9, vb=-0.2, vs=2.9))


@ipiece('SM_WM_Wall_Int_Niche_4m', 'interior_walls')
def int_niche(P):
    int_wall(P, niche=dict(cx=0.0, w=1.4, vb=0.62, vs=3.0))


# ------------------------------------------------------------------ balcony / gallery
@ipiece('SM_WM_Gallery_Balcony_4m', 'interior_walls')
def gallery(P):
    """A gallery balcony hung on a wall (wall at y = 0, balcony towards -y), 4 m long, 1.6 m deep, top at z = 0, with scroll corbels and a balustrade."""
    prof = [(0.0, -0.35), (0.0, 0.0), (-1.6, 0.0), (-1.6, -0.08), (-1.66, -0.1), (-1.66, -0.2), (-1.6, -0.24), (-1.6, -0.3), (-1.5, -0.33), (-1.45, -0.4), (-1.3, -0.4), (-1.3, -0.35)]
    P.sweep([(y, z) for y, z in prof], [(-2.0, 0, 0), (2.0, 0, 0)], 'wall', up=(0, 0, 1))
    P.box(-2, -1.62, -0.07, 2, -1.56, -0.02, 'gold') if False else None
    for x in (-1.4, 0.0, 1.4):
        cor = [(0.0, -0.35), (0.0, -1.7), (-0.12, -1.6), (-0.3, -1.35), (-0.55, -0.95), (-0.9, -0.7), (-1.2, -0.52), (-1.25, -0.4), (-1.0, -0.4), (-0.3, -0.4), (-0.3, -0.35)]
        P.sweep(cor, [(x - 0.16, 0, 0), (x + 0.16, 0, 0)], 'trim', up=(0, 0, 1))
        P.lathe([(0.0, 0.0), (0.12, 0.0), (0.12, 0.02), (0.06, 0.06), (0.0, 0.07)], 'gold', seg=14, cx=x, cy=-1.1, ) if False else None
    with P.at(move=(0, -1.4, 0.0)):
        balustrade(P, 3.9, y=0.0, z0=0.0, post_ends=True)
    for sx in (-1, 1):
        with P.at(move=(sx * 1.88, -0.7, 0.0), rz=math.pi / 2):
            balustrade(P, 1.4, y=0.0, z0=0.0, post_ends=False)
    P.hull_box(-2, -1.66, -0.4, 2, 0, 0)


# ------------------------------------------------------------------ door leaves, urn, pedestal ...
@ipiece('SM_WM_Door_Gilded_Pair', 'furnishings')
def door_pair(P):
    """Double leaf door and fanlight for the 2.2 m arched door opening (vs 3.0). Leaves are 1.08 m wide, 3.0 m tall, 0.1 m thick, centred in the wall."""
    for sx in (-1, 1):
        x0, x1 = (0.01, 1.09) if sx > 0 else (-1.09, -0.01)
        P.box(x0, -0.05, 0.0, x1, 0.05, 3.0, 'bronze', bevel=0.014)
        for (z0, z1) in ((0.2, 1.5), (1.6, 2.8)):
            P.box(x0 + 0.13, -0.065, z0, x1 - 0.13, 0.065, z1, 'gold', bevel=0.02, segs=3)
            P.box(x0 + 0.2, -0.075, z0 + 0.07, x1 - 0.2, 0.075, z1 - 0.07, 'bronze', bevel=0.02, segs=3)
        P.lathe([(0.0, 0.0), (0.045, 0.0), (0.045, 0.02), (0.03, 0.045), (0.0, 0.05)], 'gold', seg=14, cx=(0.12 if sx < 0 else -0.12) + (x0 if sx < 0 else x1) * 1.0, cy=-0.075) if False else None
        # handle: gold ring
        hx = x1 - 0.14 if sx < 0 else x0 + 0.14
        P.tube([(hx + 0.06 * math.cos(t), -0.1, 1.3 + 0.06 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 18)[:-1]], 0.012, 'gold', seg=6, closed=True)
    # fanlight
    r = 1.1
    gsd = sdf_arch(0.0, 2.0, 3.0, 3.0)
    ug = samples(-1.1, 1.1, 0.05)
    vg = samples(3.0, 4.1, 0.05)
    sheet(P, ug, vg, lambda U, V: np.stack([U, -0.01 + 0 * U, V], -1), back=lambda U, V: np.stack([U, 0.01 + 0 * U, V], -1),
          sdf=lambda U, V: np.where(V < 3.0, -1, -(np.hypot(U, V - 3.0) - 1.04)), mat='glass')
    for k in range(1, 8):
        a = math.pi * k / 8
        P.tube([(0.1 * math.cos(a), 0.0, 3.0 + 0.1 * math.sin(a)), (1.06 * math.cos(a), 0.0, 3.0 + 1.06 * math.sin(a))], 0.014, 'gold', seg=6)
    P.tube([(1.04 * math.cos(a), 0.0, 3.0 + 1.04 * math.sin(a)) for a in np.linspace(0, math.pi, 40)], 0.025, 'gold', seg=8)
    P.tube([(0.4 * math.cos(a), 0.0, 3.0 + 0.4 * math.sin(a)) for a in np.linspace(0, math.pi, 24)], 0.014, 'gold', seg=6)
    P.box(-1.1, -0.04, 2.98, 1.1, 0.04, 3.03, 'gold')
    P.hull_box(-1.1, -0.05, 0, 1.1, 0.05, 3.0)


@ipiece('SM_WM_Pedestal_Statue_1m', 'furnishings')
def pedestal(P):
    """Moulded statue pedestal, 1.0 m square, 1.3 m tall. Gold plaque on the front (-y)."""
    P.box(-0.55, -0.55, 0, 0.55, 0.55, 0.2, 'wall', bevel=0.02)
    P.box(-0.5, -0.5, 0.2, 0.5, 0.5, 0.3, 'trim', bevel=0.02)
    P.box(-0.42, -0.42, 0.3, 0.42, 0.42, 1.0, 'wall', bevel=0.012)
    P.box(-0.38, -0.425, 0.45, 0.38, -0.4, 0.85, 'gold', bevel=0.006)
    P.box(-0.5, -0.5, 1.0, 0.5, 0.5, 1.12, 'trim', bevel=0.02)
    P.box(-0.56, -0.56, 1.12, 0.56, 0.56, 1.3, 'trim', bevel=0.03, segs=3)
    P.hull_box(-0.56, -0.56, 0, 0.56, 0.56, 1.3)


@ipiece('SM_WM_Urn_Grand', 'furnishings')
def urn(P):
    """Large decorative urn on a square foot, 1.25 m tall, gadrooned belly, gold handles and rim."""
    P.box(-0.3, -0.3, 0, 0.3, 0.3, 0.1, 'wall', bevel=0.012)
    prof = [(0.0, 0.1), (0.2, 0.1), (0.2, 0.15), (0.12, 0.2), (0.1, 0.3), (0.2, 0.42), (0.34, 0.6), (0.36, 0.75), (0.3, 0.9), (0.2, 1.0), (0.2, 1.05), (0.3, 1.1), (0.31, 1.15), (0.0, 1.15)]

    def gad(T, Z, R, *a):
        g = 0.014 * np.abs(np.sin(T * 12)) ** 0.8 * smooth(0.4, 0.55, Z) * (1 - smooth(0.85, 0.95, Z))
        return R + g
    P.lathe(prof, 'column', seg=96, rfn=gad)
    P.lathe([(0.0, 1.15), (0.3, 1.15), (0.3, 1.2), (0.0, 1.25)], 'gold', seg=64)
    for s in (-1, 1):
        path = [(s * (0.31 + 0.22 * math.sin(t * math.pi)), 0.0, 0.62 + 0.45 * t) for t in np.linspace(0, 1, 30)]
        path = [(s * (0.34 + 0.2 * math.sin(t * math.pi * 1.0) ** 0.8), 0.0, 0.5 + 0.55 * t) for t in np.linspace(0, 1, 30)]
        P.tube(path, 0.03, 'gold', seg=8)
    P.hull([(0.35 * math.cos(a), 0.35 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0, 1.25)])


@ipiece('SM_WM_Candelabra_Gold_Tall', 'furnishings')
def candelabra(P):
    """Tall gold candelabra, 2.3 m, seven candles. Marble foot."""
    P.lathe([(0.0, 0.0), (0.3, 0.0), (0.3, 0.1), (0.2, 0.16), (0.0, 0.16)], 'column', seg=32)
    stem = [(0.0, 0.16), (0.1, 0.16), (0.07, 0.3), (0.045, 0.45), (0.07, 0.6), (0.035, 0.75), (0.035, 1.2), (0.07, 1.32), (0.04, 1.42), (0.0, 1.42)]
    P.lathe(stem, 'gold', seg=24)
    for k in range(7):
        a = (k - 3) / 3.0
        top = 1.45 + 0.28 * (1 - abs(a)) + 0.45
        path = [(a * 0.95 * t ** 0.8, 0.0, 1.32 + (top - 1.32 - 0.12) * (t ** 1.8) + 0.0) for t in np.linspace(0, 1, 26)]
        if k == 3:
            path = [(0, 0, z) for z in np.linspace(1.4, 2.0, 6)]
        P.tube(path, 0.016, 'gold', seg=8)
        ex, ez = path[-1][0], path[-1][2]
        P.lathe([(0.0, ez), (0.05, ez), (0.05, ez + 0.025), (0.03, ez + 0.04), (0.0, ez + 0.04)], 'gold', seg=14, cx=ex)
        P.lathe([(0.0, ez + 0.04), (0.017, ez + 0.04), (0.017, ez + 0.2), (0.0, ez + 0.21)], 'wall', seg=10, cx=ex)
    P.hull([(0.3 * math.cos(a), 0.3 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0, 0.16)] + [(0.0, 0.0, 2.3)])


@ipiece('SM_WM_Chandelier_Gold_Grand', 'furnishings')
def chandelier(P):
    """Grand chandelier hung from z = 0 (the ceiling): chain, three gold rings, 24 candles, crystal drops. Hangs down to z = -2.2. Radius 1.3."""
    P.tube([(0, 0, 0.0), (0, 0, -0.9)], 0.02, 'gold', seg=8)
    P.lathe([(0.0, 0.0), (0.2, 0.0), (0.2, -0.06), (0.1, -0.1), (0.0, -0.1)], 'gold', seg=24)
    P.lathe([(0.0, -0.85), (0.14, -0.9), (0.1, -1.05), (0.2, -1.2), (0.09, -1.45), (0.0, -1.7)], 'gold', seg=24)
    rings = [(1.3, -1.35, 12), (0.85, -1.08, 8), (0.45, -0.88, 4)]
    for R, z, n in rings:
        ring = [(R * math.cos(a), R * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 64)[:-1]]
        P.tube(ring, 0.04, 'gold', seg=10, closed=True)
        for k in range(n):
            a = 2 * math.pi * k / n
            x, y = R * math.cos(a), R * math.sin(a)
            P.lathe([(0.0, z + 0.03), (0.06, z + 0.03), (0.05, z + 0.08), (0.0, z + 0.08)], 'gold', seg=10, cx=x, cy=y)
            P.lathe([(0.0, z + 0.08), (0.018, z + 0.08), (0.018, z + 0.28), (0.0, z + 0.3)], 'wall', seg=8, cx=x, cy=y)
            P.lathe([(0.0, z + 0.3), (0.012, z + 0.3), (0.0, z + 0.34)], 'gold', seg=6, cx=x, cy=y)
        # arms from the stem
        for k in range(8):
            a = 2 * math.pi * k / 8
            P.tube([(0.1 * math.cos(a), 0.1 * math.sin(a), -1.2 + 0.0), (R * 0.55 * math.cos(a), R * 0.55 * math.sin(a), z + 0.38), (R * math.cos(a), R * math.sin(a), z)], 0.02, 'gold', seg=6) if R > 0.5 and k % 2 == 0 else None
        for k in range(n * 2):
            a = 2 * math.pi * (k + 0.5) / (n * 2)
            x, y = R * math.cos(a), R * math.sin(a)
            for j in range(3):
                L = 0.14 + 0.05 * ((k + j) % 3)
                P.lathe([(0.0, z), (0.014, z - 0.02), (0.02, z - 0.02 - L * 0.5), (0.0, z - L - 0.02)], 'glass', seg=6, cx=x, cy=y)
    P.hull([(1.3 * math.cos(a), 1.3 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (-1.6, 0)])


@ipiece('SM_WM_Bench_Marble_2m', 'furnishings')
def bench(P):
    """Marble bench 2.0 m x 0.55 m, seat height 0.48. Scrolled end supports, gold rosette on each."""
    end = [(-0.27, 0.0), (-0.27, 0.05), (-0.2, 0.1), (-0.14, 0.2), (-0.12, 0.32), (-0.2, 0.4), (-0.27, 0.42), (-0.27, 0.48), (0.27, 0.48), (0.27, 0.42), (0.2, 0.4), (0.12, 0.32), (0.14, 0.2), (0.2, 0.1), (0.27, 0.05), (0.27, 0.0)]
    for sx in (-1, 1):
        P.sweep(end, [(sx * 0.9 - 0.09, 0, 0), (sx * 0.9 + 0.09, 0, 0)], 'wall', up=(0, 0, 1))
    P.box(-1.0, -0.28, 0.4, 1.0, 0.28, 0.48, 'trim', bevel=0.02, segs=3)
    P.box(-0.84, -0.22, 0.34, 0.84, 0.22, 0.4, 'wall', bevel=0.01)
    for sx in (-1, 1):
        P.lathe([(0.0, 0.0), (0.04, 0.0), (0.045, 0.006), (0.0, 0.015)], 'gold', seg=12, cx=0, cy=0) if False else None
    P.hull_box(-1.0, -0.28, 0, 1.0, 0.28, 0.48)


@ipiece('SM_WM_Throne_Marble', 'furnishings')
def throne(P):
    """Marble throne on a three-step dais (3.2 m wide, 0.6 m high). Tall arched back with a gold sunburst, scrolled arms. Seat faces -y."""
    for i, (hw, hd, z) in enumerate([(1.6, 1.6, 0.2), (1.35, 1.35, 0.4), (1.1, 1.1, 0.6)]):
        P.box(-hw, -hd, 0, hw, hd, z, 'wall', bevel=0.02)
    P.box(-0.55, -0.4, 0.6, 0.55, 0.45, 1.05, 'trim', bevel=0.02)
    P.box(-0.5, -0.45, 1.05, 0.5, 0.4, 1.12, 'trim', bevel=0.03)
    P.box(-0.45, -0.38, 1.12, 0.45, 0.3, 1.16, 'fabric', bevel=0.03, segs=3)
    # arms: scroll profile
    arm = [(-0.4, 1.05), (-0.4, 1.5), (-0.34, 1.58), (-0.22, 1.6), (-0.12, 1.55), (-0.1, 1.45), (-0.17, 1.4), (-0.22, 1.45), (-0.2, 1.5), (-0.12, 1.46), (-0.1, 1.2), (0.3, 1.05)]
    for sx in (-1, 1):
        P.sweep([(y - 0.0, z) for y, z in [(-0.4, 1.0), (-0.4, 1.5), (-0.33, 1.6), (-0.2, 1.62), (-0.08, 1.56), (-0.05, 1.46), (-0.12, 1.4), (-0.18, 1.45), (-0.15, 1.5), (-0.1, 1.5), (0.05, 1.3), (0.05, 1.0)]], [(sx * 0.5 - 0.07, 0, 0), (sx * 0.5 + 0.07, 0, 0)], 'wall', up=(0, 0, 1))
    # back: arched slab with relief
    hm = scroll_panel(70, 150, seed=7)
    bsd = sdf_arch(0.0, 1.2, 1.1, 2.9)
    us = samples(-0.6, 0.6, 0.02)
    vs_ = samples(1.1, 3.5, 0.02)

    def relief(U, V):
        rel = hm_at(hm, np.clip(V - 1.2, 0, 1e3), np.clip(U + 0.6 - 0.05, 0, 1e3), 0.03) * smooth(0.0, 0.1, -bsd(U, V) - 0.1)
        return 0.08 + rel * 0.35

    sheet(P, us, vs_, lambda U, V: np.stack([U, 0.42 - relief(U, V) * 0 - 0.0 - relief(U, V), V], -1), back=lambda U, V: np.stack([U, 0.62 + 0 * U, V], -1), sdf=lambda U, V: -bsd(U, V), mat='wall', snap_iter=3)
    P.push(rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), move=(0, 0.32, 3.3))
    P.lathe([(0.0, 0.0), (0.2, 0.0), (0.22, 0.01), (0.2, 0.04), (0.0, 0.05)], 'gold', seg=40)
    for k in range(18):
        a = math.pi * 2 * k / 18
        P.sweep([(-0.02, 0.0), (0.0, 0.025), (0.02, 0.0)], [(0.24 * math.cos(a), 0.0, 0.24 * math.sin(a)), (0.44 * math.cos(a), 0.0, 0.44 * math.sin(a))], 'gold', up=(0, 1, 0))
    P.pop()
    P.hull_box(-1.6, -1.6, 0, 1.6, 1.6, 0.2)
    P.hull_box(-1.1, -1.1, 0.2, 1.1, 1.1, 0.6)
    P.hull_box(-0.6, -0.4, 0.6, 0.6, 0.62, 3.6)


@ipiece('SM_WM_Fountain_Tiered_4m', 'furnishings')
def fountain(P):
    """Tiered fountain: 4 m basin, a pedestal, two bowls and a gold finial. Water level at z = 0.62 (glass slot)."""
    P.lathe([(0.0, 0.0), (2.1, 0.0), (2.1, 0.5), (2.18, 0.58), (2.18, 0.7), (2.0, 0.72), (1.92, 0.62), (0.0, 0.62)], 'wall', seg=96)
    P.lathe([(0.0, 0.62), (1.93, 0.62), (1.93, 0.64), (0.0, 0.64)], 'glass', seg=96)
    P.lathe([(0.0, 0.6), (0.5, 0.6), (0.42, 0.75), (0.3, 0.9), (0.26, 1.4), (0.34, 1.5), (0.7, 1.6), (0.95, 1.8), (1.0, 1.95), (0.9, 1.9), (0.7, 1.8), (0.0, 1.72)], 'column', seg=64)
    P.lathe([(0.0, 1.72), (0.7, 1.8), (0.0, 1.8)], 'glass', seg=64)
    P.lathe([(0.0, 1.7), (0.18, 1.7), (0.14, 2.1), (0.2, 2.2), (0.45, 2.3), (0.55, 2.42), (0.5, 2.38), (0.4, 2.34), (0.0, 2.3)], 'column', seg=48)
    P.lathe([(0.0, 2.3), (0.1, 2.3), (0.06, 2.6), (0.12, 2.72), (0.07, 2.84), (0.0, 3.0)], 'gold', seg=24)
    P.hull([(2.18 * math.cos(a), 2.18 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 17)[:-1] for z in (0, 0.7)])
    P.hull([(0.5 * math.cos(a), 0.5 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0.6, 3.0)])


@ipiece('SM_WM_Dais_Round_6m', 'furnishings')
def dais(P):
    """Three-tier round dais, 6 m across, 0.6 m high, gold ring inlay on each step."""
    for i, (r, z) in enumerate([(3.0, 0.2), (2.55, 0.4), (2.1, 0.6)]):
        P.lathe([(0.0, 0.0), (r, 0.0), (r, z - 0.02), (r - 0.03, z), (0.0, z)], 'wall' if i % 2 == 0 else 'trim', seg=96)
        P.lathe([(r - 0.2, z - 0.001), (r - 0.15, z - 0.001), (r - 0.15, z + 0.006), (r - 0.2, z + 0.006)], 'gold', seg=96, loop=True)
    P.hull([(3.0 * math.cos(a), 3.0 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 17)[:-1] for z in (0, 0.2)])
    P.hull([(2.1 * math.cos(a), 2.1 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 17)[:-1] for z in (0, 0.6)])


@ipiece('SM_WM_Obelisk_Gilded', 'furnishings')
def obelisk(P):
    """Gilded-tip obelisk on a stepped base, 6.2 m tall, 1.4 m footprint."""
    P.box(-0.9, -0.9, 0, 0.9, 0.9, 0.3, 'wall', bevel=0.02)
    P.box(-0.75, -0.75, 0.3, 0.75, 0.75, 0.6, 'trim', bevel=0.02)
    zs = np.linspace(0, 1, 40)
    sh = [(0.5 * 1.4142 * (1 - 0.34 * t), 0.6 + 5.0 * t) for t in zs]
    P.lathe([(0.0, 0.6)] + sh + [(0.0, sh[-1][1])], 'column', seg=4, theta0=math.pi / 4)
    top = sh[-1][1]
    P.lathe([(0.0, top), (0.33 * 1.4142, top), (0.0, top + 0.55)], 'gold', seg=4, theta0=math.pi / 4)
    P.hull_box(-0.9, -0.9, 0, 0.9, 0.9, 0.6)
    P.hull_box(-0.5, -0.5, 0.6, 0.5, 0.5, 6.1)
