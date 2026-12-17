"""Olympus palace (the castle's royal house): fine white ashlar, Ionic pilasters, gold Greek-key friezes.

Grid: 8 m bay, two 6 m storeys (walls 12 m tall, 1.2 m thick), outside -y, pivot at the middle of the foot.
Stack: Palace_Wall_* (z 0 - 12) -> Palace_Cornice_8m (z 12 - 13.8) -> Palace_Roof_Tiled_8m (span 16 m, eave at z 13.8)
       with Palace_Pediment_16m on the gable ends. Corners: Palace_Corner_Out (true mitre, legs 4 m) + Palace_Cornice_Corner.
Palace_Propylon_16m: Ionic temple porch for the main entrance.
"""
import math
import numpy as np
from lib import *
import greek as G
import pieces_ext as E
import pieces_citadel as C

REG = []


def pp(name, group='palace'):
    def deco(fn):
        REG.append((name, group, fn))
        return fn
    return deco


T, HS, HP = 1.2, 6.0, 12.0


def pal_plinth(V):
    return np.interp(V, [0, 0.4, 0.44, 0.48, 0.86, 0.9, 0.95], [0.16, 0.16, 0.13, 0.08, 0.08, 0.06, 0.0])


def mini_pediment(P, cx, w, z, yface, h=None):
    """Small pediment hood over a window or door: raking cornice, tympanum and a gold palmette on top."""
    h = h or w * 0.22
    tri = [(cx - w / 2, z), (cx, z + h), (cx + w / 2, z)]
    path = [(x, yface, zz) for x, zz in tri]
    P.sweep([(-0.02, 0.0), (0.14, 0.0), (0.16, 0.05), (0.14, 0.12), (-0.02, 0.12)][::-1], path, 'trim', up=(0, -1, 0), miter=True)
    us = np.linspace(cx - w / 2, cx + w / 2, 30)
    vs_ = np.linspace(z, z + h, 12)
    slope = h / (w / 2)
    sd = lambda U, V: (z + h - slope * np.abs(U - cx)) - V - 0.12
    sheet(P, us, vs_, lambda U, V: np.stack([U, yface - 0.06 + 0 * U, V], -1), back=lambda U, V: np.stack([U, yface + 0.01 + 0 * U, V], -1), sdf=sd, mat='trim')
    P.box(cx - w / 2 - 0.08, yface - 0.14, z - 0.16, cx + w / 2 + 0.08, yface + 0.01, z, 'trim', bevel=0.015)
    C.palmette(P, cx, yface - 0.08, z + h + 0.08, size=0.26, thick=0.04)


ARCH_FRAME = [(0.0, 0.0), (0.0, 0.05), (0.08, 0.05), (0.08, 0.07), (0.16, 0.07), (0.16, 0.1), (0.22, 0.11), (0.25, 0.08), (0.25, 0.0)]


def window(P, cx, w, vb, vt, yface, kind='hood'):
    G.frame_rect(P, cx, w, vb, vt, yface, -1, ARCH_FRAME, ears=0.14)
    if kind == 'hood':
        P.box(cx - w / 2 - 0.42, yface - 0.26, vt + 0.25, cx + w / 2 + 0.42, yface + 0.01, vt + 0.42, 'trim', bevel=0.02)
        P.box(cx - w / 2 - 0.38, yface - 0.27, vt + 0.31, cx + w / 2 + 0.38, yface - 0.25, vt + 0.34, 'gold')
        C.palmette(P, cx, yface - 0.12, vt + 0.42, size=0.3, thick=0.05)
    elif kind == 'pediment':
        mini_pediment(P, cx, w + 0.9, vt + 0.27, yface)
    # sill
    P.box(cx - w / 2 - 0.3, yface - 0.2, vb - 0.14, cx + w / 2 + 0.3, yface + 0.05, vb, 'trim', bevel=0.015)


def glazing(P, cx, w, vb, vt, y=0.0):
    P.box(cx - w / 2, y - 0.015, vb, cx + w / 2, y + 0.015, vt, 'glass')
    P.box(cx - 0.025, y - 0.04, vb, cx + 0.025, y + 0.04, vt, 'gold')
    for zz in np.linspace(vb, vt, 4)[1:-1]:
        P.box(cx - w / 2, y - 0.04, zz - 0.025, cx + w / 2, y + 0.04, zz + 0.025, 'gold')


def pilaster(P, x0, x1, yface, z0, z1, sign=-1, cap=True):
    """Ionic pilaster strip on a wall face: base, fluted-look shaft (three shallow channels), capital with a gold bead."""
    y0, y1 = (yface - 0.15, yface + 0.02) if sign < 0 else (yface - 0.02, yface + 0.15)
    P.box(x0 - 0.06, y0 - 0.06 * (sign < 0), z0, x1 + 0.06, y1 + 0.06 * (sign > 0), z0 + 0.35, 'trim', bevel=0.02)
    P.box(x0, y0, z0 + 0.35, x1, y1, z1 - 0.45, 'wall', bevel=0.012)
    wdt = x1 - x0
    n = max(1, int(round(wdt / 0.3)))
    for k in range(n):
        xc = x0 + (k + 0.5) * wdt / n
        yy = y0 - 0.002 if sign < 0 else y1 + 0.002
        P.box(xc - 0.035, yy - 0.012, z0 + 0.6, xc + 0.035, yy + 0.012, z1 - 0.7, 'trim')
    if cap:
        P.box(x0 - 0.05, y0 - 0.05 * (sign < 0), z1 - 0.45, x1 + 0.05, y1 + 0.05 * (sign > 0), z1 - 0.15, 'trim', bevel=0.02)
        P.box(x0 - 0.12, y0 - 0.1 * (sign < 0), z1 - 0.15, x1 + 0.12, y1 + 0.1 * (sign > 0), z1, 'trim', bevel=0.015)
        P.box(x0 - 0.06, y0 - 0.06 * (sign < 0) - 0.005, z1 - 0.36, x1 + 0.06, y1 + 0.06 * (sign > 0) + 0.005, z1 - 0.32, 'gold')


def palace_leg(P, leg, seed, holes=(), parity=0, vfine=()):
    C.fort_leg(P, leg, T, HP, seed, holes=holes, plinth=True, top_band=0.0, parity=parity, course=0.6, smooth_front=True,
               plinth_fn=pal_plinth, lens=(1.2, 2.0), vfine_all=vfine)


def storey_band(P, x0, x1, yface=-T / 2):
    """Projecting band between the storeys carrying a gold Greek key."""
    P.box(x0, yface - 0.12, HS - 0.38, x1, yface + 0.01, HS - 0.3, 'trim')
    C.key_frieze(P, x0, x1, HS - 0.3, 0.6, yface, -1, gold=True, proud=0.08)
    P.box(x0, yface - 0.14, HS + 0.3, x1, yface + 0.01, HS + 0.4, 'trim', bevel=0.015)


def wall_common(P, holes, seed):
    legs = G.run_legs([(-4, 0), (4, 0)], False, T)
    palace_leg(P, legs[0], seed, holes=[dict(h, cx=h['cx'] + 4) for h in holes], vfine=C.vfine_of(holes))
    storey_band(P, -3.5, 3.5)
    for sx in (-1, 1):
        x0, x1 = (3.5, 4.0) if sx > 0 else (-4.0, -3.5)
        pilaster(P, x0, x1, -T / 2, 0.9, HS - 0.38)
        pilaster(P, x0, x1, -T / 2, HS + 0.4, HP)
        P.box(x0, -T / 2 - 0.14, HS - 0.38, x1, -T / 2 + 0.01, HS + 0.4, 'trim')
    P.hull_box(-4, -T / 2 - 0.2, 0, 4, T / 2, HP)
    return legs


@pp('SM_WM_Palace_Wall_8m')
def wall8(P):
    """Palace wall, 8 m x 12 m (two storeys): glazed windows with eared frames, a hood on the ground floor and a pediment above,
    a gold Greek-key band between the storeys, half Ionic pilasters at both ends (two pieces side by side make a full pilaster)."""
    holes = [dict(kind='rect', cx=0.0, w=1.8, vb=1.6, vt=4.4), dict(kind='rect', cx=0.0, w=1.8, vb=7.6, vt=10.2)]
    wall_common(P, holes, 201)
    window(P, 0.0, 1.8, 1.6, 4.4, -T / 2 - 0.01, 'hood')
    window(P, 0.0, 1.8, 7.6, 10.2, -T / 2 - 0.01, 'pediment')
    glazing(P, 0.0, 1.8, 1.6, 4.4)
    glazing(P, 0.0, 1.8, 7.6, 10.2)


@pp('SM_WM_Palace_Wall_Door_8m')
def wall_door(P):
    """Palace wall with the main door (3 m x 5 m, bronze leaves with gold bosses) under a pediment, a window above."""
    holes = [dict(kind='rect', cx=0.0, w=3.0, vb=0.0, vt=5.0), dict(kind='rect', cx=0.0, w=1.8, vb=7.6, vt=10.2)]
    wall_common(P, holes, 207)
    G.frame_rect(P, 0.0, 3.0, -0.05, 5.0, -T / 2 - 0.01, -1, ARCH_FRAME, ears=0.18)
    mini_pediment(P, 0.0, 4.2, 5.28, -T / 2 - 0.01)
    window(P, 0.0, 1.8, 7.6, 10.2, -T / 2 - 0.01, 'hood')
    glazing(P, 0.0, 1.8, 7.6, 10.2)
    # bronze leaves, recessed to the middle of the wall
    for sx in (-1, 1):
        x0, x1 = (0.0, 1.5) if sx > 0 else (-1.5, 0.0)
        P.box(x0, -0.06, 0.0, x1, 0.06, 5.0, 'bronze')
        for v0, v1 in ((0.35, 2.3), (2.6, 4.7)):
            P.box(x0 + 0.18, -0.09, v0, x1 - 0.18, -0.06, v1, 'bronze', bevel=0.01)
            P.box(x0 + 0.24, -0.1, v0 + 0.06, x1 - 0.24, -0.09, v1 - 0.06, 'gold')
        P.push(rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), move=(sx * 0.3, -0.1, 2.45))
        P.lathe([(0.0, 0.0), (0.09, 0.0), (0.07, 0.04), (0.0, 0.05)], 'gold', seg=16)
        P.pop()
    P.col = P.col[:0]
    P.hull_box(-4, -T / 2 - 0.2, 0, -1.5, T / 2, HP)
    P.hull_box(1.5, -T / 2 - 0.2, 0, 4, T / 2, HP)
    P.hull_box(-1.5, -T / 2 - 0.2, 5.0, 1.5, T / 2, HP)
    P.hull_box(-1.5, -0.06, 0, 1.5, 0.06, 5.0)


@pp('SM_WM_Palace_Wall_Loggia_8m')
def wall_loggia(P):
    """Palace wall whose upper storey is an open loggia: two Ionic columns, a balustrade between them and an architrave, the ground
    floor with a hooded window. The loggia opens through the wall (6.6 m x 5 m) onto the room behind."""
    holes = [dict(kind='rect', cx=0.0, w=1.8, vb=1.6, vt=4.4), dict(kind='rect', cx=0.0, w=6.6, vb=HS + 0.4, vt=11.4)]
    wall_common(P, holes, 213)
    window(P, 0.0, 1.8, 1.6, 4.4, -T / 2 - 0.01, 'hood')
    glazing(P, 0.0, 1.8, 1.6, 4.4)
    z0 = HS + 0.4
    for x in (-1.1, 1.1):
        with P.at(move=(x, -0.1, z0)):
            G.ionic_column(P, R=0.24, H=11.4 - 0.45 - z0)
    P.box(-3.3, -0.55, 11.4 - 0.45, 3.3, 0.35, 11.4, 'trim', bevel=0.012)
    P.box(-3.3, -0.56, 11.4 - 0.3, 3.3, -0.54, 11.4 - 0.26, 'gold')
    for xa, xb in ((-3.3, -1.4), (-0.8, 0.8), (1.4, 3.3)):
        with P.at(move=((xa + xb) / 2, -0.35, z0)):
            E.balustrade(P, xb - xa, y=0.0, z0=0.0, post_ends=False)
    P.box(-3.3, -T / 2, z0 - 0.02, 3.3, T / 2, z0, 'floor')
    P.col = []
    P.hull_box(-4, -T / 2 - 0.2, 0, -3.3, T / 2, HP)
    P.hull_box(3.3, -T / 2 - 0.2, 0, 4, T / 2, HP)
    P.hull_box(-3.3, -T / 2 - 0.2, 0, 3.3, T / 2, z0)
    P.hull_box(-3.3, -T / 2 - 0.2, 11.4 - 0.45, 3.3, T / 2, HP)
    P.hull_box(-3.3, -0.55, z0, 3.3, -0.15, z0 + 1.0)


@pp('SM_WM_Palace_Corner_Out')
def corner_out(P):
    """Outer corner of the palace, true mitre. Pivot = crossing of the wall centre lines; legs 4 m along +x and +y; outside faces
    -x and -y. A full Ionic pilaster wraps the corner; the gold key band runs into it."""
    pts = [(0, 4), (0, 0), (4, 0)]
    legs = G.run_legs(pts, False, T)
    for i, leg in enumerate(legs):
        palace_leg(P, leg, 221 + 7 * i, parity=i)
    h = T / 2
    with P.at(move=(0, 0, 0)):
        storey_band(P, 0.4, 3.5)
    with P.at(move=(0, 0, 0), rz=-math.pi / 2):
        storey_band(P, -3.5, -0.4)
    for z0, z1 in ((0.9, HS - 0.38), (HS + 0.4, HP)):
        pilaster(P, -h - 0.02, 0.4, -h, z0, z1)
        with P.at(rz=-math.pi / 2):
            pilaster(P, -0.4, h + 0.02, -h, z0, z1)
    P.box(-h - 0.16, -h - 0.16, HS - 0.38, 0.4, 0.4, HS + 0.4, 'trim')
    # end half pilasters at the free ends
    pilaster(P, 3.5, 4.0, -h, 0.9, HS - 0.38)
    pilaster(P, 3.5, 4.0, -h, HS + 0.4, HP)
    with P.at(rz=-math.pi / 2):
        pilaster(P, -4.0, -3.5, -h, 0.9, HS - 0.38)
        pilaster(P, -4.0, -3.5, -h, HS + 0.4, HP)
    P.hull_box(-h - 0.2, -h - 0.2, 0, 4, h, HP)
    P.hull_box(-h - 0.2, h, 0, h, 4, HP)


CORNICE_P = [(-0.0, 0.0), (-0.06, 0.0), (-0.06, 0.18), (-0.1, 0.2), (-0.1, 0.38), (-0.14, 0.4), (-0.14, 0.58), (-0.2, 0.62), (-0.2, 0.64),
             (-0.16, 0.64), (-0.16, 1.22), (-0.24, 1.26), (-0.3, 1.32), (-0.62, 1.4), (-0.66, 1.44), (-0.66, 1.58), (-0.72, 1.62), (-0.76, 1.7),
             (-0.74, 1.8), (1.2, 1.8), (1.2, 0.0)]


def cornice_run(P, pts, legs):
    G.sweep_run(P, [(a - T / 2, b) for a, b in CORNICE_P], pts, False, 0.0, 'trim')
    G.sweep_run(P, [(-0.665 - T / 2, 1.5), (-0.62 - T / 2, 1.5), (-0.62 - T / 2, 1.54), (-0.665 - T / 2, 1.54)], pts, False, 0.0, 'gold')
    for leg in legs:
        L = leg['L']
        lo, hi = -leg['fs'], L + leg['fe']
        with P.at(**G.leg_frame(leg)):
            C.key_frieze(P, max(lo, 0.0) + (0.2 if leg['ms'] else 0.0), min(hi, L) - (0.2 if leg['me'] else 0.0), 0.67, 0.52, -T / 2 - 0.16, -1, gold=True, proud=0.04)
            n = int((hi - lo) / 0.22)
            for k in range(n):
                x = lo + (k + 0.5) * (hi - lo) / n
                P.box(x - 0.06, -T / 2 - 0.36, 1.32, x + 0.06, -T / 2 - 0.2, 1.42, 'trim')
            for k in range(int(L / 1.0)):
                x = (k + 0.5) * L / int(L / 1.0)
                P.push(rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), move=(x, -T / 2 - 0.74, 1.66))
                P.lathe([(0.0, 0.0), (0.09, 0.0), (0.08, 0.05), (0.04, 0.09), (0.0, 0.1)], 'gold', seg=14)      # lion-head spout boss
                P.pop()


@pp('SM_WM_Palace_Cornice_8m')
def cornice8(P):
    """Ionic entablature crowning the palace wall: three-fascia architrave, a gold Greek-key frieze, dentils, corona, gold spout
    bosses. 8 m, 1.8 m tall; sits on the wall top (z = 12). Its back is flush with the wall's room face."""
    pts = [(-4, 0), (4, 0)]
    legs = G.run_legs(pts, False, T)
    cornice_run(P, pts, legs)
    P.hull_box(-4, -T / 2 - 0.76, 0, 4, T / 2, 1.8)


@pp('SM_WM_Palace_Cornice_Corner')
def cornice_corner(P):
    """Mitred outer corner of the palace cornice; same pivot and legs as Palace_Corner_Out."""
    pts = [(0, 4), (0, 0), (4, 0)]
    legs = G.run_legs(pts, False, T)
    cornice_run(P, pts, legs)
    P.hull_box(-T / 2 - 0.76, -T / 2 - 0.76, 0, 4, T / 2, 1.8)
    P.hull_box(-T / 2 - 0.76, T / 2, 0, T / 2, 4, 1.8)


@pp('SM_WM_Palace_Roof_Tiled_8m')
def roof8(P):
    """8 m length of the palace's Greek tiled roof, ridge along x, 16 m span (eaves at y = +-8), pitch 0.3, eave at z = 0.
    Gold palmette antefixes along both eaves. Close the ends with Palace_Pediment_16m."""
    with P.at(rz=math.pi / 2):
        C.tiled_roof(P, 8.4, 8.0, 0.0, 0.3)
    P.box(-4, -7.6, -0.3, 4, 7.6, 0.0, 'trim')
    P.hull([(x, y, 0) for x in (-4, 4) for y in (-8.4, 8.4)] + [(x, 0, 2.6) for x in (-4, 4)])


@pp('SM_WM_Palace_Pediment_16m')
def pediment16(P):
    """Gable end for the palace roof: 16 m pediment, 2.4 m high (pitch 0.3), gold sunburst, palmette acroteria. Faces -y; stand it on
    the cornice at a gable end (rotate to suit)."""
    E.pediment(P, 16.0, 2.4)
    C.palmette(P, 0.0, -0.4, 2.62, size=0.9)
    for sx in (-1, 1):
        C.palmette(P, sx * 7.7, -0.4, 0.05, size=0.55)


def ionic_entablature(P, x0, x1, y, z, depth=1.2):
    hd = depth / 2
    P.box(x0, y - hd, z, x1, y + hd, z + 0.22, 'trim')
    P.box(x0 - 0.02, y - hd - 0.03, z + 0.22, x1 + 0.02, y + hd + 0.03, z + 0.44, 'trim')
    P.box(x0 - 0.04, y - hd - 0.06, z + 0.44, x1 + 0.04, y + hd + 0.06, z + 0.66, 'trim')
    P.box(x0, y - hd, z + 0.66, x1, y + hd, z + 1.3, 'wall')
    C.key_frieze(P, x0, x1, z + 0.7, 0.56, y - hd, -1, gold=True, proud=0.03)
    n = int((x1 - x0) / 0.22)
    for k in range(n):
        x = x0 + (k + 0.5) * (x1 - x0) / n
        P.box(x - 0.06, y - hd - 0.18, z + 1.32, x + 0.06, y - hd + 0.02, z + 1.44, 'trim')
    P.box(x0 - 0.2, y - hd - 0.4, z + 1.44, x1 + 0.2, y + hd + 0.1, z + 1.8, 'trim', bevel=0.03, segs=3)
    P.box(x0 - 0.21, y - hd - 0.41, z + 1.56, x1 + 0.21, y - hd - 0.38, z + 1.6, 'gold')


@pp('SM_WM_Palace_Propylon_16m')
def propylon(P):
    """Ionic porch for the palace entrance: four 8 m Ionic columns with real volutes on a three-step crepis, a gold-key entablature,
    coffered porch ceiling and a 16 m pediment with gold acroteria. Back edge at y = 0 (the wall face); columns at y = -4."""
    st = [(-1.0, 0.3), (-0.6, 0.6), (-0.2, 0.9)]
    prof = [(st[0][0], 0.0)]
    zp = 0.0
    for yf, zt in st:
        prof += [(yf, zp), (yf, zt)]
        zp = zt
    prof += [(0.4, 0.9), (0.4, 0.0)]
    P.sweep(prof, [(-8.0, 0.0, 0), (-8.0, -5.4, 0), (8.0, -5.4, 0), (8.0, 0.0, 0)], 'wall', up=(0, 0, 1), miter=True)
    P.box(-7.6, -5.0, 0.0, 7.6, 0.0, 0.9, 'floor')
    for x in (-6.0, -2.0, 2.0, 6.0):
        with P.at(move=(x, -4.0, 0.9)):
            G.ionic_column(P, R=0.45, H=8.0)
    z = 8.9
    ionic_entablature(P, -6.8, 6.8, -4.0, z)
    P.box(-6.8, -3.4, z + 0.66, 6.8, 0.0, z + 1.44, 'trim')
    for i in range(6):
        for j in range(2):
            x0, y0 = -6.4 + i * 2.15, -3.2 + j * 1.5
            P.box(x0 + 0.2, y0 + 0.15, z + 0.62, x0 + 1.9, y0 + 1.3, z + 0.66, 'gold')
    P.box(-7.0, -4.95, z + 1.8, 7.0, 0.0, z + 1.85, 'trim')
    with P.at(move=(0, -4.25, z + 1.85)):
        E.pediment(P, 14.0, 2.1)
    C.palmette(P, 0.0, -4.7, z + 1.85 + 2.2, size=0.85)
    for sx in (-1, 1):
        C.palmette(P, sx * 6.75, -4.7, z + 1.9, size=0.5)
    P.hull_box(-8.0, -5.4, 0, 8.0, 0.0, 0.9)
    for x in (-6.0, -2.0, 2.0, 6.0):
        P.hull([(x + 0.5 * math.cos(a), -4.0 + 0.5 * math.sin(a), zz) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for zz in (0.9, z)])
    P.hull_box(-7.0, -4.95, z, 7.0, 0.0, z + 1.85)
    P.hull([(x, y, z + 1.85) for x in (-7, 7) for y in (-4.95, -3.6)] + [(0, y, z + 3.95) for y in (-4.95, -3.6)])
