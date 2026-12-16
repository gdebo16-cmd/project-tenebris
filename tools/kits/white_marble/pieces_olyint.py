"""Olympus interiors: palace halls on an 8 m bay with 6 m storeys, multi-level galleries and four unique grand stairs.

Floors: top at z = 0. Ceilings: underside at z = 0 (put them at z = 6 or 12). Walls stand on z = 0, decorated face -y (the room).
Two-tier colonnade: lower Doric (z 0 - 5), gallery floor at z = 6, upper Ionic (z 6 - 10.6), cornice to z = 12.
Stairs all rise 6 m (one storey).
"""
import math
import numpy as np
from lib import *
from walls import sdf_arch, frame_opening, arch_path
import greek as G
import pieces_ext as E
import pieces_citadel as C
import pieces_palace as PL
import pieces_olympus as O

REG = []


def ip(name, group='olympus_int'):
    def deco(fn):
        REG.append((name, group, fn))
        return fn
    return deco


TI, HI = 0.8, 6.0


# ------------------------------------------------------------------ walls
def int_plinth(V):
    return np.interp(V, [0, 0.28, 0.3, 0.33, 1.78, 1.8, 1.84, 1.9], [0.1, 0.1, 0.08, 0.04, 0.04, 0.06, 0.06, 0.0])


def int_wall(P, holes, seed):
    legs = G.run_legs([(-4, 0), (4, 0)], False, TI)
    hl = [dict(h, cx=h['cx'] + 4) for h in holes]
    vb = [0.0, 0.3, 1.8] + list(np.linspace(1.8, 4.7, 6)[1:]) + [HI]
    C.fort_leg(P, legs[0], TI, HI, seed, holes=hl, plinth=True, top_band=1.3, course=0.58, smooth_front=True, plinth_fn=int_plinth,
               lens=(1.1, 1.9), vfine_all=C.vfine_of(holes))
    # gold-key frieze and crowning cornice
    C.key_frieze(P, -4.0, 4.0, 4.78, 0.56, -TI / 2, -1, gold=True, proud=0.06)
    P.box(-4.0, -TI / 2 - 0.1, 4.7, 4.0, -TI / 2 + 0.01, 4.78, 'trim')
    prof = [(-TI / 2, 5.34), (-TI / 2 - 0.08, 5.36), (-TI / 2 - 0.12, 5.48), (-TI / 2 - 0.26, 5.6), (-TI / 2 - 0.34, 5.74), (-TI / 2 - 0.36, 5.9),
            (-TI / 2 - 0.3, 6.0), (-TI / 2 + 0.05, 6.0), (-TI / 2 + 0.05, 5.34)]
    P.sweep(prof[::-1], [(-4.0, 0, 0), (4.0, 0, 0)], 'trim', up=(0, 0, 1))
    P.sweep([(-TI / 2 - 0.27, 5.62), (-TI / 2 - 0.27, 5.66), (-TI / 2 - 0.2, 5.66), (-TI / 2 - 0.2, 5.62)], [(-4.0, 0, 0), (4.0, 0, 0)], 'gold', up=(0, 0, 1))
    for x0, x1 in ((-4.0, -3.6), (3.6, 4.0)):
        PL.pilaster(P, x0, x1, -TI / 2, 0.3, 4.7)
    return legs


@ip('SM_WM_OlyInt_Wall_8m')
def wall8(P):
    """Hall wall 8 m x 6 m, 0.8 m thick: orthostat dado, fine ashlar, half Ionic pilasters at the ends, gold Greek-key frieze, cornice."""
    int_wall(P, [], 301)
    P.hull_box(-4, -TI / 2 - 0.36, 0, 4, TI / 2, HI)


@ip('SM_WM_OlyInt_Wall_Door_8m')
def wall_door(P):
    """Hall wall with a 3 m x 4.2 m doorway: eared architrave and a small pediment with a gold palmette."""
    int_wall(P, [dict(kind='rect', cx=0.0, w=3.0, vb=0.0, vt=4.2)], 307)
    G.frame_rect(P, 0.0, 3.0, -0.05, 4.2, -TI / 2 - 0.01, -1, PL.ARCH_FRAME, ears=0.16)
    P.box(-2.0, -TI / 2 - 0.24, 4.42, 2.0, -TI / 2 + 0.01, 4.62, 'trim', bevel=0.02)
    C.palmette(P, 0.0, -TI / 2 - 0.1, 4.62, size=0.3, thick=0.05)
    P.hull_box(-4, -TI / 2 - 0.36, 0, -1.5, TI / 2, HI)
    P.hull_box(1.5, -TI / 2 - 0.36, 0, 4, TI / 2, HI)
    P.hull_box(-1.5, -TI / 2 - 0.36, 4.2, 1.5, TI / 2, HI)


@ip('SM_WM_OlyInt_Wall_Niche_8m')
def wall_niche(P):
    """Hall wall with a statue niche (2.4 m wide, 4.6 m high, 0.55 m deep) crowned by a fluted shell half-dome with a gold rim."""
    hole = dict(cx=0.0, w=2.4, vb=0.9, vs=3.5)
    int_wall(P, [hole], 311)
    P.box(-1.2, 0.15, 0.9, 1.2, TI / 2, 3.5, 'wall')
    # shell half-dome: a quarter ellipsoid springing at z = 3.5, fluted, its back against the niche back
    rot = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
    P.push(rot=rot, move=(0.0, 0.15, 3.5))
    prof = [(1.2 * math.cos(a), 0.55 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 16)]
    prof = [(r, z) for r, z in prof]
    fl = lambda T, Z, R, *a: R * (1 - 0.06 * np.abs(np.sin(T * 7)) ** 0.7 * (Z < 0.5))
    P.lathe([(0.0, 0.0)] + prof + [(0.0, 0.55)], 'trim', seg=96, theta0=0.0, theta1=math.pi, rfn=fl)
    P.pop()
    # back slab above the springing, filling behind the shell
    P.box(-1.2, 0.12, 3.5, 1.2, TI / 2, 4.7, 'wall')
    frame_opening(P, 0.0, 2.4, 0.9, 3.5, -TI / 2 - 0.01, -1, scale=0.8, gold=True)
    P.box(-1.5, -TI / 2 - 0.25, 0.75, 1.5, -TI / 2 + 0.01, 0.9, 'trim', bevel=0.015)
    P.hull_box(-4, -TI / 2 - 0.36, 0, 4, TI / 2, 0.9)
    P.hull_box(-4, 0.15, 0, 4, TI / 2, HI)
    P.hull_box(-4, -TI / 2 - 0.36, 0, -1.2, 0.15, HI)
    P.hull_box(1.2, -TI / 2 - 0.36, 0, 4, 0.15, HI)
    P.hull_box(-1.2, -TI / 2 - 0.36, 4.7, 1.2, 0.15, HI)


# ------------------------------------------------------------------ floors and ceilings
def slab_floor(P, size=8.0, slab=2.0, thick=0.4, inlay_border=False, sunburst=False):
    hs = size / 2
    joints = [-hs + slab * k for k in range(int(size / slab) + 1)]
    us = G.dense(-hs, hs, 0.08, joints)

    def h(U, V):
        du = np.min(np.abs(U[..., None] - np.array(joints)), -1)
        dv = np.min(np.abs(V[..., None] - np.array(joints)), -1)
        d = np.minimum(du, dv)
        return -0.006 * np.clip(1 - d / 0.01, 0, 1)
    sheet(P, us, us, lambda U, V: np.stack([U, V, h(U, V)], -1), back=lambda U, V: np.stack([U, V, -thick + 0 * U], -1), mat='floor')
    if inlay_border:
        cell = 0.45 / 7
        for k in range(4):
            with P.at(rz=k * math.pi / 2):
                x0, x1 = -hs + 0.75, hs - 0.75
                us_ = G.dense(x0, x1, cell / 4, [])
                vs_ = G.dense(-hs + 0.3, -hs + 0.75, cell / 4, [])
                kx = x0 + ((x1 - x0) % (6 * cell)) / 2
                sheet(P, us_, vs_, lambda U, V: np.stack([U, V, 0.003 + 0 * U], -1), back=lambda U, V: np.stack([U, V, -0.01 + 0 * U], -1),
                      sdf=lambda U, V: G.key_mask(U, V, kx, -hs + 0.3 + 0.0, cell) - 0.5, mat='inlay')
                P.box(-hs + 0.3, -hs + 0.3, -0.01, -hs + 0.75, -hs + 0.75, 0.003, 'inlay')
                P.box(-hs + 0.4, -hs + 0.4, -0.01, -hs + 0.65, -hs + 0.65, 0.005, 'gold')
    if sunburst:
        rr = hs - 0.6

        def ray(U, V, gold):
            r = np.hypot(U, V)
            th = np.arctan2(V, U)
            ph = (th * 16 / (2 * math.pi)) % 1.0
            half = np.abs(ph - 0.5) * 2
            idx = np.floor(th * 16 / (2 * math.pi)) % 2
            sel = (idx == (0 if gold else 1))
            reach = np.where(idx == 0, rr, rr * 0.7)
            inside = (1 - half) * reach - r * (1 - half) * 0 - r * 0.0
            return np.where(sel & (r > 0.7), (1 - half) - r / reach, -1.0)
        g = np.linspace(-rr, rr, 260)
        sheet(P, g, g, lambda U, V: np.stack([U, V, 0.003 + 0 * U], -1), back=lambda U, V: np.stack([U, V, -0.01 + 0 * U], -1), sdf=lambda U, V: ray(U, V, True), mat='gold')
        sheet(P, g, g, lambda U, V: np.stack([U, V, 0.002 + 0 * U], -1), back=lambda U, V: np.stack([U, V, -0.01 + 0 * U], -1), sdf=lambda U, V: ray(U, V, False), mat='inlay')
        P.lathe([(0.0, -0.01), (0.7, -0.01), (0.7, 0.004), (0.0, 0.004)], 'inlay', seg=64)
        P.lathe([(0.0, -0.01), (0.45, -0.01), (0.45, 0.006), (0.0, 0.006)], 'gold', seg=64)
        P.lathe([(rr + 0.05, -0.01), (rr + 0.14, -0.01), (rr + 0.14, 0.004), (rr + 0.05, 0.004)], 'gold', seg=128, loop=True)
    P.hull_box(-hs, -hs, -thick, hs, hs, 0)


@ip('SM_WM_OlyInt_Floor_8x8')
def floor8(P):
    """8 x 8 m floor of 2 m marble slabs with tight joints, 0.4 m thick, top at z = 0."""
    slab_floor(P)


@ip('SM_WM_OlyInt_Floor_8x8_KeyBorder')
def floor_key(P):
    """8 x 8 m floor with a dark Greek-key inlay border and gold corner squares (tile it to frame a hall, or use alone under a dais)."""
    slab_floor(P, inlay_border=True)


@ip('SM_WM_OlyInt_Floor_8x8_Sunburst')
def floor_sun(P):
    """8 x 8 m floor with a 16-ray sunburst medallion in gold and dark inlay, gold ring. A centre piece for a throne hall."""
    slab_floor(P, sunburst=True)


@ip('SM_WM_OlyInt_Ceiling_Coffered_8x8')
def ceiling8(P):
    """Deep Greek coffered ceiling 8 x 8 m (16 coffers of 2 m, three stepped recesses, gold star rosettes), underside at z = 0, 0.8 m thick."""
    pitch = 2.0
    pts = [-4 + pitch * k for k in range(5)]
    us = G.dense(-4, 4, 0.03, pts)

    def depth(U, V):
        cu = (U + 4) % pitch - pitch / 2
        cv = (V + 4) % pitch - pitch / 2
        dd = np.minimum(pitch / 2 - np.abs(cu), pitch / 2 - np.abs(cv))
        beam = 0.025 * smooth(0.0, 0.03, dd) * (1 - smooth(0.06, 0.09, dd))
        s1 = 0.16 * smooth(0.16, 0.2, dd)
        s2 = 0.12 * smooth(0.3, 0.34, dd)
        s3 = 0.1 * smooth(0.44, 0.48, dd)
        return beam + s1 + s2 + s3
    sheet(P, us, us, lambda U, V: np.stack([U, V, depth(U, V)], -1), back=lambda U, V: np.stack([U, V, 0.8 + 0 * U], -1), mat='trim')
    for i in range(4):
        for j in range(4):
            cx, cy = -4 + pitch * (i + 0.5), -4 + pitch * (j + 0.5)
            star = lambda T, Z, R, *a: R * (0.55 + 0.45 * np.abs(np.cos(T * 4)) ** 3)
            P.lathe([(0.0, 0.38), (0.36, 0.38), (0.3, 0.36), (0.0, 0.33)], 'gold', seg=64, cx=cx, cy=cy, rfn=star)
    for k in pts[1:-1]:
        P.box(k - 0.012, -4, -0.005, k + 0.012, 4, 0.002, 'gold')
        P.box(-4, k - 0.012, -0.005, 4, k + 0.012, 0.002, 'gold')
    P.hull_box(-4, -4, 0, 4, 4, 0.8)


# ------------------------------------------------------------------ multi-level: colonnade and galleries
@ip('SM_WM_OlyInt_Colonnade_TwoTier_8m')
def two_tier(P):
    """One 8 m bay of a two-storey interior colonnade (like the great temple halls): a Doric column (z 0 - 5) and architrave, the
    gallery floor behind it (y 0 - 4, top z = 6, coffered underside), a balustrade, an Ionic column above (z 6 - 10.6) and a
    gold-key entablature to z = 12. Column on the pivot; repeat every 8 m along x; the gallery's back edge meets a wall at y = 4.4."""
    O.doric(P, R=0.48, H=5.0, n=20)
    P.box(-4, -0.6, 5.0, 4, 0.6, 5.6, 'trim', bevel=0.012)
    P.box(-4, -0.62, 5.42, 4, -0.6, 5.47, 'gold')
    P.box(-4, -0.6, 5.6, 4, 4.4, 6.0, 'floor')
    for i in range(4):
        for j in range(2):
            x0, y0 = -4 + i * 2.0, 0.6 + j * 1.9
            P.box(x0 + 0.2, y0 + 0.2, 5.55, x0 + 1.8, y0 + 1.7, 5.6, 'gold')
    for xa, xb in ((-4.0, -0.5), (0.5, 4.0)):
        with P.at(move=((xa + xb) / 2, -0.35, 6.0)):
            E.balustrade(P, xb - xa, y=0.0, z0=0.0, post_ends=False)
    with P.at(move=(0, 0, 6.0)):
        G.ionic_column(P, R=0.3, H=4.6)
    PL.ionic_entablature(P, -4, 4, 0.0, 10.6, depth=1.0)
    P.hull([(0.5 * math.cos(a), 0.5 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0, 5)])
    P.hull_box(-4, -0.6, 5.0, 4, 4.4, 6.0)
    P.hull_box(-4, -0.55, 6.0, 4, -0.15, 7.0)
    P.hull([(0.35 * math.cos(a), 0.35 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (6, 10.6)])
    P.hull_box(-4.2, -0.9, 10.6, 4.2, 0.6, 12.4)


@ip('SM_WM_OlyInt_Gallery_Deck_8x4')
def gallery(P):
    """Gallery floor 8 m long, 4 m deep (y 0 - 4), top at z = 0, 0.6 m deep: coffered underside, a gold-key fascia on its front edge,
    balustrade along the front. Hang it at z = 6 against a wall at y = 4."""
    P.box(-4, 0, -0.6, 4, 4, 0.0, 'floor')
    for i in range(4):
        for j in range(2):
            x0, y0 = -4 + i * 2.0, 0.15 + j * 1.9
            P.box(x0 + 0.15, y0 + 0.1, -0.68, x0 + 1.85, y0 + 1.75, -0.6, 'trim')
            P.box(x0 + 0.35, y0 + 0.3, -0.69, x0 + 1.65, y0 + 1.55, -0.68, 'gold')
    C.key_frieze(P, -4.0, 4.0, -0.58, 0.5, 0.0, -1, gold=True, proud=0.04)
    with P.at(move=(0, 0.25, 0.0)):
        E.balustrade(P, 8.0, y=0.0, z0=0.0, post_ends=True)
    P.hull_box(-4, 0, -0.7, 4, 4, 0)
    P.hull_box(-4, 0.05, 0, 4, 0.45, 1.0)


@ip('SM_WM_OlyInt_Floor_Opening_Round_8x8')
def floor_round(P):
    """Upper floor 8 x 8 m (top z = 0, 0.6 m thick) with a 7.1 m round stairwell for Stairs_Helix_Open_6m: moulded edge, gold ring,
    a round balustrade with an opening where the stair arrives (+x side)."""
    R = 3.55
    sq = 4.0
    us = np.linspace(-sq, sq, 161)
    sd = lambda U, V: np.hypot(U, V) - R
    sheet(P, us, us, lambda U, V: np.stack([U, V, 0 * U], -1), back=lambda U, V: np.stack([U, V, -0.6 + 0 * U], -1), sdf=sd, mat='floor', snap_iter=3)
    P.lathe([(R - 0.0, -0.75), (R + 0.15, -0.75), (R + 0.15, -0.62), (R + 0.0, -0.6)], 'trim', seg=128, loop=True)
    P.lathe([(R - 0.005, -0.42), (R + 0.0, -0.42), (R + 0.0, -0.38), (R - 0.005, -0.38)], 'gold', seg=128, loop=True)
    rb = R + 0.22
    a0, a1 = math.radians(40), math.radians(360)
    n = int((a1 - a0) * rb / 0.24)
    for k in range(n):
        a = a0 + (k + 0.5) * (a1 - a0) / n
        E.baluster(P, rb * math.cos(a), rb * math.sin(a), 0.18, height=0.64)
    P.lathe([(rb - 0.17, 0.0), (rb + 0.17, 0.0), (rb + 0.17, 0.18), (rb - 0.17, 0.18)], 'wall', seg=128, theta0=a0, theta1=a1, loop=True)
    P.lathe([(rb - 0.2, 0.82), (rb + 0.2, 0.82), (rb + 0.2, 1.0), (rb - 0.2, 1.0)], 'trim', seg=128, theta0=a0, theta1=a1, loop=True)
    for a in (a0, a1):
        E.newel(P, rb * math.cos(a), rb * math.sin(a), 0.0, 1.2)
    for k in range(8):
        a = 2 * math.pi * k / 8
        P.hull([(r * math.cos(b), r * math.sin(b), z) for r in (R, 5.7) for b in (a, a + math.pi / 4) for z in (-0.6, 0)])


# ------------------------------------------------------------------ stairs (each rises 6 m)
def flight(P, w, n, rise, tread, soffit=0.45, mat='wall'):
    """A flight along +y from y = 0, width w centred on x = 0, rounded nosings, a smooth sloping soffit (not solid to the floor)."""
    prof = [(0.0, 0.0)]
    for i in range(n):
        yf = i * tread
        z = (i + 1) * rise
        prof.append((yf, z - 0.035))
        for a in np.linspace(math.pi, math.pi / 2, 5)[1:]:
            prof.append((yf + 0.035 + 0.035 * math.cos(a), z - 0.035 + 0.035 * math.sin(a)))
        prof.append((yf + tread, z))
    L = n * tread
    prof.append((L, n * rise - soffit))
    prof.append((min(soffit / max(rise / tread, 1e-3) * 1.2, L * 0.3), 0.0))
    clean = [prof[0]]
    for p in prof[1:]:
        if abs(p[0] - clean[-1][0]) > 1e-6 or abs(p[1] - clean[-1][1]) > 1e-6:
            clean.append(p)
    nx = int(math.ceil(w / 0.4)) + 1
    P.sweep(clean, [(x, 0, 0) for x in np.linspace(-w / 2, w / 2, nx)], mat, up=(0, 0, 1))


def flight_rail(P, x, n, rise, tread, h=1.0, z0=0.0, newels=True, plinth=True):
    """Balustrade on a flight edge at x: plinth string, a baluster per step, a sloping rail, newels at both ends."""
    L = n * tread
    if plinth:
        P.sweep([(0.0, z0 + 0.0), (0.0, z0 + 0.25), (L, z0 + n * rise + 0.25), (L, z0 + n * rise - 0.3), (0.3, z0 - 0.0)][::-1], [(x - 0.16, 0, 0), (x + 0.16, 0, 0)], 'wall', up=(0, 0, 1))
    for i in range(n):
        y = (i + 0.5) * tread
        E.baluster(P, x, y, z0 + (i + 0.5) * rise + 0.25, height=h - 0.38, r=0.06)
    P.sweep(E.RAIL, [(x, 0.0, z0 + h), (x, L, z0 + n * rise + h)], 'trim', up=(0, 0, 1))
    if newels:
        E.newel(P, x, 0.0, z0, h + 0.3)
        E.newel(P, x, L, z0 + n * rise, h + 0.3)


def flight_hulls(P, w, n, rise, tread, k=5):
    for i in range(0, n, k):
        P.hull_box(-w / 2, i * tread, 0, w / 2, (i + k) * tread, (i + k) * rise)


@ip('SM_WM_OlyInt_Stairs_Imperial_6m')
def imperial(P):
    """Imperial stair: one 3 m flight climbs +y to a half landing (z = 3, y 6 - 8.4), then two 2.2 m flights turn back on either side
    to a top landing at z = 6 (y -1.2 - 0, x -4 - 4). 8 m wide. Balustrades on every open edge; you enter under the top landing."""
    n, rise, tread = 15, 0.2, 0.4
    flight(P, 3.0, n, rise, tread)
    flight_hulls(P, 3.0, n, rise, tread)
    for sx in (-1, 1):
        flight_rail(P, sx * 1.67, n, rise, tread)
    # half landing on a panelled podium
    P.box(-4.0, 6.006, 0.0, 4.0, 8.4, 2.75, 'wall', bevel=0.01)
    gx, gy = np.linspace(-4.05, 4.05, 28), np.linspace(6.01, 8.45, 10)
    sheet(P, gx, gy, lambda U, V: np.stack([U, V, 2.996 + 0 * U], -1), back=lambda U, V: np.stack([U, V, 2.75 + 0 * U], -1), mat='trim')
    for x in (-3.0, 3.0):
        P.box(x - 0.6, 5.94, 0.4, x + 0.6, 5.97, 2.4, 'trim')
    with P.at(move=(0, 8.25, 3.0)):
        E.balustrade(P, 8.0, y=0.0, z0=0.0)
    P.hull_box(-4, 6.0, 0, 4, 8.4, 3.0)
    P.hull_box(-4, 8.1, 3.0, 4, 8.4, 4.0)
    # two return flights on the landing, climbing towards -y
    for sx in (-1, 1):
        with P.at(move=(sx * 2.9, 6.0, 3.0), rz=math.pi):
            flight(P, 2.2, n, rise, tread)
            flight_hulls(P, 2.2, n, rise, tread)
            for xr in (-1.27, 1.27):
                flight_rail(P, xr, n, rise, tread)
    # top landing bridging over the entrance
    gx, gy = np.linspace(-4.0, 4.0, 28), np.linspace(-1.2, -0.006, 5)
    sheet(P, gx, gy, lambda U, V: np.stack([U, V, 5.997 + 0 * U], -1), back=lambda U, V: np.stack([U, V, 5.55 + 0 * U], -1), mat='floor')
    P.box(-4.02, -1.22, 5.45, 4.02, -0.004, 5.55, 'trim', bevel=0.012)
    with P.at(move=(0, -0.15, 6.0)):
        E.balustrade(P, 3.3, y=0.0, z0=0.0)
    with P.at(move=(0, 0.05, 6.0), rz=math.pi):
        E.balustrade(P, 3.3, y=0.0, z0=0.0)
    P.hull_box(-4, -1.2, 5.45, 4, 0.0, 6.0)


def wedge_flight(P, cx, cy, r0, r1, a0, a1, n, rise, z0=0.0, thick=0.45, slab=0.3):
    """Curved flight: n wedge steps from angle a0 to a1 (either direction) round (cx, cy), plus a smooth helicoid soffit slab."""
    da = (a1 - a0) / n
    for i in range(n):
        b0, b1 = a0 + i * da, a0 + (i + 1.04) * da
        lo, hi = min(b0, b1), max(b0, b1)
        z = z0 + (i + 1) * rise
        P.lathe([(r0, z - thick), (r1, z - thick), (r1, z - 0.03), (r1 - 0.03, z), (r0, z)], 'wall', seg=4, cx=cx, cy=cy, theta0=lo, theta1=hi, loop=True)
    # helicoid slab under the steps
    m = max(12, n * 3)
    th = np.linspace(a0, a1, m + 1)
    rs = np.linspace(r0, r1, 6)
    TH, RR = np.meshgrid(th, rs, indexing='ij')
    zl = lambda T: z0 + (T - a0) / (a1 - a0) * n * rise - 0.22
    top = lambda T, R_: np.stack([cx + R_ * np.cos(T), cy + R_ * np.sin(T), zl(T)], -1)
    bot = lambda T, R_: np.stack([cx + R_ * np.cos(T), cy + R_ * np.sin(T), zl(T) - slab], -1)
    sheet(P, th, rs, top, back=bot, mat='wall')


def helix_rail(P, cx, cy, r, a0, a1, n, rise, z0=0.0, h=1.0, mat_rail='gold', every=1):
    da = (a1 - a0) / n
    for i in range(0, n, every):
        a = a0 + (i + 0.5) * da
        E.baluster(P, cx + r * math.cos(a), cy + r * math.sin(a), z0 + (i + 0.5) * rise, height=h - 0.12, r=0.055)
    m = n * 4
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * k / m), cy + r * math.sin(a0 + (a1 - a0) * k / m), z0 + n * rise * k / m + h - 0.05) for k in range(m + 1)]
    P.tube(pts, 0.05, mat_rail, seg=10)


def wedge_hulls(P, cx, cy, r0, r1, a0, a1, n, rise, z0=0.0, k=3):
    da = (a1 - a0) / n
    for i in range(0, n, k):
        b0, b1 = a0 + i * da, a0 + min(n, i + k) * da
        z = z0 + min(n, i + k) * rise
        P.hull([(cx + r * math.cos(b), cy + r * math.sin(b), zz) for r in (r0, r1) for b in (b0, (b0 + b1) / 2, b1) for zz in (z0 + i * rise - 0.5, z)])


@ip('SM_WM_OlyInt_Stairs_Horseshoe_6m')
def horseshoe(P):
    """Horseshoe stair: two curved 2 m flights start at the front left and front right and sweep round to meet on a landing at the
    back (z = 6). Centre of the curves at (0, 5); outer radius 5.4 m. Room for a fountain inside the horseshoe; the landing's
    back edge (y = 10.6) meets a gallery or wall."""
    cx, cy, r0, r1 = 0.0, 5.0, 3.4, 5.4
    n, rise = 30, 0.2
    for a0, a1 in ((math.radians(200), math.radians(100)), (math.radians(-20), math.radians(80))):
        wedge_flight(P, cx, cy, r0, r1, a0, a1, n, rise)
        helix_rail(P, cx, cy, r1 - 0.12, a0, a1, n, rise, every=1)
        helix_rail(P, cx, cy, r0 + 0.12, a0, a1, n, rise, every=2)
        wedge_hulls(P, cx, cy, r0, r1, a0, a1, n, rise)
        for a, z in ((a0, 0.0),):
            E.newel(P, cx + (r1 - 0.12) * math.cos(a), cy + (r1 - 0.12) * math.sin(a), z, 1.3)
            E.newel(P, cx + (r0 + 0.12) * math.cos(a), cy + (r0 + 0.12) * math.sin(a), z, 1.3)
    # top landing: the arc between the flights plus a deck to the back
    P.lathe([(r0, 5.55), (r1, 5.55), (r1, 5.997), (r0, 5.997)], 'floor', seg=8, cx=cx, cy=cy, theta0=math.radians(80), theta1=math.radians(100), loop=True)
    P.box(-2.4, cy + r0 * 0.95, 5.55, 2.4, cy + r1 + 0.2, 5.997, 'floor')
    P.box(-2.42, cy + r0 * 0.95 - 0.02, 5.4, 2.42, cy + r1 + 0.2, 5.55, 'trim')
    # the landing's balustrade looks down into the horseshoe
    with P.at(move=(0, cy + r0 * 0.95 + 0.2, 6.0), rz=math.pi):
        E.balustrade(P, 3.0, y=0.0, z0=0.0)
    P.hull_box(-2.4, cy + r0 * 0.95, 5.4, 2.4, cy + r1 + 0.2, 6.0)


@ip('SM_WM_OlyInt_Stairs_Helix_Open_6m')
def helix(P):
    """Open helical stair with no centre post: 36 steps make one full turn round an open well (radius 1.6 - 3.4 m), climbing
    anticlockwise from +x, on a smooth floating soffit; gold hand rails inside and out. A landing at the top (z = 6) on the +x side
    meets Floor_Opening_Round_8x8."""
    n, rise = 36, 6.0 / 36
    a0, a1 = 0.0, 2 * math.pi * 35 / 36
    wedge_flight(P, 0, 0, 1.6, 3.4, a0, a1, 35, rise, thick=0.32, slab=0.26)
    helix_rail(P, 0, 0, 3.28, a0, a1, 35, rise, mat_rail='gold')
    helix_rail(P, 0, 0, 1.72, a0, a1, 35, rise, mat_rail='gold', every=2)
    E.newel(P, 3.28, 0.15, 0.0, 1.25)
    E.newel(P, 1.72, 0.15, 0.0, 1.25)
    # top landing: a wedge from the last step round to the floor opening's gap
    P.lathe([(1.6, 5.7), (3.62, 5.7), (3.62, 5.997), (1.6, 5.997)], 'floor', seg=8, theta0=a1 - 0.02, theta1=2 * math.pi + math.radians(40), loop=True)
    P.lathe([(1.6, 5.6), (3.62, 5.6), (3.62, 5.7), (1.6, 5.7)], 'gold', seg=8, theta0=a1 - 0.02, theta1=2 * math.pi + math.radians(40), loop=True)
    wedge_hulls(P, 0, 0, 1.6, 3.4, a0, a1, 35, rise)
    P.hull([(r * math.cos(b), r * math.sin(b), z) for r in (1.6, 3.62) for b in (a1, 2 * math.pi, 2 * math.pi + math.radians(40)) for z in (5.6, 6.0)])


@ip('SM_WM_OlyInt_Stairs_Arched_Flight_6m')
def arched(P):
    """Grand straight flight 3.6 m wide, 30 steps (rise 6 m, run 10.5 m) carried on a marble bridge with two arched passages under
    it, gold archivolts, balustrades both sides. Climbs +y from y = 0 to a gallery at y = 10.5, z = 6."""
    n, rise, tread, w = 30, 0.2, 0.35, 3.6
    L = n * tread
    step_prof = [(0.0, 0.0)]
    for i in range(n):
        yf = i * tread
        z = (i + 1) * rise
        step_prof += [(yf, z - 0.03), (yf + 0.03, z), (yf + tread, z)]
    step_prof += [(L, 0.0)]
    # bridge body: a solid with the steps on top and two arches through it (a sheet across the width)
    us = G.dense(0.0, L, 0.04, [], fine=[(2.5, 5.4, 0.02), (5.6, 9.6, 0.02)])
    vs_ = G.dense(0.0, n * rise, 0.04, [], fine=[(0.0, 4.2, 0.02)])
    zs = lambda U: np.clip(np.floor(U / tread + 1e-9) + 1, 1, n) * rise
    a1 = sdf_arch(4.0, 2.0, 0.0, 1.0)
    a2 = sdf_arch(7.6, 3.0, 0.0, 2.0)
    top = lambda U, V: zs(U) - V
    sd = lambda U, V: np.minimum(np.minimum(a1(U, V), a2(U, V)), top(U, V))
    sheet(P, us, vs_, lambda U, V: np.stack([-w / 2 + 0 * U, U, V], -1), back=lambda U, V: np.stack([w / 2 + 0 * U, U, V], -1), sdf=sd, mat='wall', snap_iter=3)
    # tread slabs with nosings on top
    for i in range(n):
        z = (i + 1) * rise
        P.box(-w / 2 - 0.02, i * tread - 0.03, z - 0.04, w / 2 + 0.02, (i + 1) * tread, z + 0.02, 'floor', bevel=0.012)
    for sx in (-1, 1):
        for cxa, wa, vsa in ((4.0, 2.0, 1.0), (7.6, 3.0, 2.0)):
            pts = arch_path(cxa, wa, 0.0, vsa)
            path = [(sx * (w / 2 + 0.002), y, z) for y, z in pts]
            P.sweep([(a, b) for a, b in [(-0.02, 0.0), (0.2, 0.0), (0.2, 0.06), (0.12, 0.08), (-0.02, 0.08)]], path, 'trim', up=(sx, 0, 0))
            P.sweep([(0.06, 0.08), (0.12, 0.08), (0.12, 0.1), (0.06, 0.1)], path, 'gold', up=(sx, 0, 0))
        with P.at(move=(sx * (w / 2 - 0.16), 0, 0)):
            flight_rail(P, 0.0, n, rise, tread, plinth=False, z0=0.02)
    for i in range(0, n, 5):
        P.hull_box(-w / 2, i * tread, 1.0 if 2.5 < i * tread < 9.6 else 0.0, w / 2, (i + 5) * tread, (i + 5) * rise)


# ------------------------------------------------------------------ furniture
@ip('SM_WM_OlyInt_Throne_Olympian')
def throne(P):
    """The king's throne on a three-step dais (4.4 m square, 0.9 m high): lion-paw legs with gold claws, scrolled arm rests with gold
    eyes, a tall arched back carved with a sunburst and a gold halo, palmette crest, purple cushion. Faces -y."""
    for i, (hw, z) in enumerate([(2.2, 0.3), (1.85, 0.6), (1.5, 0.9)]):
        P.box(-hw, -hw, z - 0.3, hw, hw, z, 'wall' if i % 2 == 0 else 'trim', bevel=0.02)
        P.box(-hw - 0.004, -hw - 0.004, z - 0.06, hw + 0.004, hw + 0.004, z - 0.04, 'gold')
    z0 = 0.9
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.62, sy * 0.4
            P.lathe([(0.0, z0), (0.13, z0), (0.11, z0 + 0.12), (0.09, z0 + 0.3), (0.1, z0 + 0.45), (0.08, z0 + 0.55), (0.0, z0 + 0.55)], 'trim', seg=20, cx=x, cy=y)
            P.lathe([(0.0, z0), (0.16, z0), (0.15, z0 + 0.06), (0.1, z0 + 0.1), (0.0, z0 + 0.11)], 'gold', seg=16, cx=x, cy=y - 0.04 * sy)
    P.box(-0.78, -0.55, z0 + 0.55, 0.78, 0.55, z0 + 0.7, 'trim', bevel=0.02)
    P.box(-0.7, -0.5, z0 + 0.7, 0.7, 0.42, z0 + 0.82, 'fabric', bevel=0.04, segs=3)
    # arm rests ending in scrolls
    for sx in (-1, 1):
        P.box(sx * 0.7 - 0.08, -0.35, z0 + 0.7, sx * 0.7 + 0.08, 0.5, z0 + 1.15, 'trim', bevel=0.02)
        with P.at(move=(sx * 0.7, -0.38, z0 + 1.03), rz=math.pi / 2):
            G.volute(P, 0.0, 0.0, 1, 0.2, R0=0.14)
    # back: arched slab with a sunburst relief and a gold halo
    sd = sdf_arch(0.0, 1.6, z0 + 0.7, z0 + 2.3)
    us = np.linspace(-0.8, 0.8, 120)
    vs_ = np.linspace(z0 + 0.7, z0 + 3.1, 180)

    def relief(U, V):
        dz = V - (z0 + 2.3)
        r = np.hypot(U, dz)
        th = np.arctan2(dz, U)
        rays = np.abs(np.cos(th * 9)) ** 4 * smooth(0.3, 0.45, r) * (1 - smooth(0.7, 0.78, r))
        edge = -sd(U, V)
        rim = 0.03 * smooth(0.0, 0.02, edge) * (1 - smooth(0.06, 0.08, edge))
        return 0.03 * rays + rim
    sheet(P, us, vs_, lambda U, V: np.stack([U, 0.45 - relief(U, V), V], -1), back=lambda U, V: np.stack([U, 0.62 + 0 * U, V], -1), sdf=lambda U, V: -sd(U, V), mat='trim')
    P.push(rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), move=(0.0, 0.44, z0 + 2.3))
    P.lathe([(0.27, 0.0), (0.33, 0.0), (0.33, 0.03), (0.27, 0.03)], 'gold', seg=48, loop=True)
    P.lathe([(0.0, 0.0), (0.16, 0.0), (0.14, 0.03), (0.0, 0.045)], 'gold', seg=32)
    P.pop()
    C.palmette(P, 0.0, 0.53, z0 + 3.08, size=0.42, thick=0.05)
    P.hull_box(-2.2, -2.2, 0, 2.2, 2.2, 0.9)
    P.hull_box(-0.8, -0.55, z0, 0.8, 0.62, z0 + 3.1)


@ip('SM_WM_OlyInt_Pedestal_Colossal_3m')
def pedestal(P):
    """Square statue pedestal, 2.4 m wide, 3 m high: mitred base and crown mouldings, a gold Greek-key band round the die."""
    loop = [(-1.2, -1.2, 0), (1.2, -1.2, 0), (1.2, 1.2, 0), (-1.2, 1.2, 0)]
    base = [(0.3, 0.0), (-0.22, 0.0), (-0.22, 0.25), (-0.16, 0.3), (-0.16, 0.42), (-0.06, 0.52), (0.0, 0.56), (0.3, 0.56)]
    crown = [(0.3, 2.4), (0.0, 2.4), (-0.06, 2.46), (-0.14, 2.6), (-0.2, 2.72), (-0.26, 2.78), (-0.26, 3.0), (0.3, 3.0)]
    P.sweep(base, loop, 'trim', up=(0, 0, 1), miter=True, closed=True)
    P.sweep(crown, loop, 'trim', up=(0, 0, 1), miter=True, closed=True)
    P.box(-1.1, -1.1, 0.5, 1.1, 1.1, 2.45, 'wall')
    for k in range(4):
        with P.at(rz=k * math.pi / 2):
            C.key_frieze(P, -1.1, 1.1, 1.9, 0.42, -1.1, -1, gold=True, proud=0.06)
            P.box(-0.85, -1.13, 0.75, 0.85, -1.1, 1.7, 'trim')
    P.hull_box(-1.5, -1.5, 0, 1.5, 1.5, 3.0)


@ip('SM_WM_OlyInt_Altar_Hearth_Round')
def hearth(P):
    """Sacred round hearth-altar (2.8 m across, 1.1 m high): fluted drum, gold bands, a gold-rimmed fire bowl with flames (glass slot)."""
    P.lathe([(0.0, 0.0), (1.4, 0.0), (1.4, 0.14), (1.32, 0.2), (1.3, 0.26), (0.0, 0.26)], 'trim', seg=96)
    fl = E.flutes(36, 0.04, 0.3, 0.86, arris=0.2)
    P.lathe([(0.0, 0.26), (1.18, 0.26), (1.18, 0.9), (0.0, 0.9)], 'wall', seg=216, rfn=lambda T, Z, R, *a: np.where(R < 1e-6, R, fl(T, Z, R)))
    P.lathe([(0.0, 0.9), (1.24, 0.9), (1.36, 0.98), (1.38, 1.1), (1.2, 1.1), (0.9, 1.0), (0.0, 0.98)], 'trim', seg=96)
    for z in (0.3, 0.88):
        P.lathe([(1.18, z - 0.02), (1.205, z - 0.02), (1.205, z + 0.02), (1.18, z + 0.02)], 'gold', seg=96, loop=True)
    P.lathe([(1.34, 1.06), (1.4, 1.06), (1.4, 1.12), (1.34, 1.12)], 'gold', seg=96, loop=True)
    for k in range(7):
        a = 2 * math.pi * k / 7
        r = 0.45 if k else 0.0
        P.lathe([(0.0, 0.98), (0.32, 1.0), (0.18, 1.6), (0.06, 2.1), (0.0, 2.3)] if k == 0 else [(0.0, 0.98), (0.2, 1.0), (0.1, 1.4), (0.0, 1.65)],
                'glass', seg=16, cx=r * math.cos(a), cy=r * math.sin(a))
    P.hull([(1.4 * math.cos(a), 1.4 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 13)[:-1] for z in (0, 1.1)])


@ip('SM_WM_OlyInt_Kline_Gold')
def kline(P):
    """Banqueting couch (kline) 2.4 m x 1 m: marble frame, turned gold legs, a curled head rest, purple mattress and bolster."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 1.08, sy * 0.38
            P.lathe([(0.0, 0.0), (0.07, 0.0), (0.05, 0.08), (0.08, 0.16), (0.04, 0.26), (0.06, 0.34), (0.035, 0.42), (0.07, 0.48), (0.0, 0.5)], 'gold', seg=18, cx=x, cy=y)
    P.box(-1.2, -0.5, 0.48, 1.2, 0.5, 0.6, 'trim', bevel=0.02)
    P.box(-1.16, -0.46, 0.6, 1.16, 0.46, 0.76, 'fabric', bevel=0.06, segs=3)
    prof = [(0.0, 0.0), (0.06, 0.0), (0.06, 0.4), (0.0, 0.46)]
    path = [(-1.2 + 0.0 * a, -0.5 + 1.0 * k, 0.6) for k, a in ((0, 0), (1, 0))]
    curl = [(-1.18 - 0.12 * math.sin(a), y, 0.6 + 0.42 * (1 - math.cos(a)) * 0.7) for y in (0,) for a in np.linspace(0, math.pi * 0.9, 12)]
    P.sweep([(-0.5, -0.03), (0.5, -0.03), (0.5, 0.03), (-0.5, 0.03)], [(c[0], 0.0, c[2]) for c in curl], 'trim', up=(0, 1, 0))
    P.sweep([(0.13 * math.cos(a), 0.13 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)[:-1]], [(-1.0, -0.42, 0.88), (-1.0, 0.42, 0.88)], 'fabric', up=(0, 0, 1))
    P.hull_box(-1.3, -0.5, 0, 1.2, 0.5, 0.95)


@ip('SM_WM_OlyInt_Lampstand_Gold')
def lampstand(P):
    """Tall gold candelabrum (2.8 m): three lion-paw feet, fluted shaft with collars, a wide oil bowl and a flame (glass slot)."""
    for k in range(3):
        a = 2 * math.pi * k / 3
        P.tube([(0.42 * math.cos(a), 0.42 * math.sin(a), 0.06), (0.26 * math.cos(a), 0.26 * math.sin(a), 0.22), (0.08 * math.cos(a), 0.08 * math.sin(a), 0.4)], 0.045, 'gold', seg=8)
        P.lathe([(0.0, 0.0), (0.09, 0.0), (0.08, 0.06), (0.0, 0.1)], 'gold', seg=12, cx=0.44 * math.cos(a), cy=0.44 * math.sin(a))
    fl = E.flutes(12, 0.008, 0.5, 2.3, arris=0.25)
    P.lathe([(0.0, 0.36), (0.1, 0.36), (0.1, 0.46), (0.05, 0.5), (0.045, 2.3), (0.08, 2.34), (0.0, 2.34)], 'gold', seg=48, rfn=lambda T, Z, R, *a: np.where(R < 1e-6, R, fl(T, Z, R)))
    for z in (1.0, 1.7):
        P.lathe([(0.0, z), (0.09, z), (0.1, z + 0.04), (0.0, z + 0.08)], 'gold', seg=24)
    P.lathe([(0.0, 2.34), (0.12, 2.36), (0.42, 2.5), (0.46, 2.6), (0.4, 2.6), (0.0, 2.52)], 'gold', seg=48)
    P.lathe([(0.0, 2.5), (0.3, 2.56), (0.16, 2.95), (0.05, 3.25), (0.0, 3.4)], 'glass', seg=20)
    P.hull_box(-0.5, -0.5, 0, 0.5, 0.5, 2.6)
