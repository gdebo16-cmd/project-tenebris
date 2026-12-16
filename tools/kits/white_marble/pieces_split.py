"""Olympus castle, round 3: pieces for a palace-fortress modelled on Diocletian's Palace at Split (c. 305 AD).

Real references used: the sea facade (an unfortified upper gallery of arched windows between engaged columns, with three projecting
loggias, over a plain substructure storey), the peristyle (Corinthian columns on pedestals carrying arches), the protyron (four
columns, the middle bay arched up into the pediment: a "Syrian arch"), the vestibule (square outside, round inside, domed, with an
oculus), the octagonal mausoleum ringed by 24 columns, and the prostyle temple of Jupiter. Same grids as the citadel/palace sets:
8 m bay, outside / front to -y.
"""
import math
import random
import numpy as np
from lib import *
from walls import sdf_arch
import greek as G
import pieces_ext as E
import pieces_citadel as C

REG = []


def rp(name, group):
    def deco(fn):
        REG.append((name, group, fn))
        return fn
    return deco


ROT_X = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])


def fbox(P, x0, y0, z0, x1, y1, z1, mat='wall', step=0.6):
    """Box whose faces carry a grid of vertices (big faces with buried corners otherwise bake black AO)."""
    import bmesh
    from mathutils import Vector
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((x1 - x0) * (v.co.x + 0.5) + x0, (y1 - y0) * (v.co.y + 0.5) + y0, (z1 - z0) * (v.co.z + 0.5) + z0))
    n = int(max(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)) / step)
    if n > 0:
        bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=min(n, 30), use_grid_fill=True)
    P.add_bm(bm, mat)
    bm.free()


def column(P, x, y, z, height=5.0, R=0.38):
    """Corinthian column (kit profile) stretched to `height`."""
    sz = height / 5.0
    P.push(rot=np.diag([1.0, 1.0, sz]), move=(x, y, z))
    E.corinthian(P, R=R)
    P.pop()


def pedestal(P, x, y, z0, h=1.4, w=1.1):
    P.box(x - w / 2 - 0.08, y - w / 2 - 0.08, z0, x + w / 2 + 0.08, y + w / 2 + 0.08, z0 + 0.25, 'trim', bevel=0.02)
    P.box(x - w / 2, y - w / 2, z0 + 0.25, x + w / 2, y + w / 2, z0 + h - 0.2, 'wall', bevel=0.015)
    P.box(x - w / 2 - 0.08, y - w / 2 - 0.08, z0 + h - 0.2, x + w / 2 + 0.08, y + w / 2 + 0.08, z0 + h, 'trim', bevel=0.02)


def entablature(P, x0, x1, y0, y1, z, h=1.4, gold=True):
    """Architrave, frieze with a gold fillet, and a moulded cornice between x0..x1 (front at y0)."""
    P.box(x0, y0, z, x1, y1, z + 0.45 * h, 'trim', bevel=0.015)
    P.box(x0 + 0.02, y0 + 0.04, z + 0.45 * h, x1 - 0.02, y1, z + 0.78 * h, 'wall', bevel=0.01)
    if gold:
        P.box(x0 + 0.04, y0 + 0.02, z + 0.74 * h, x1 - 0.04, y0 + 0.06, z + 0.78 * h, 'gold')
    P.box(x0 - 0.12, y0 - 0.14, z + 0.78 * h, x1 + 0.12, y1 + 0.05, z + 0.88 * h, 'trim', bevel=0.02)
    P.box(x0 - 0.22, y0 - 0.26, z + 0.88 * h, x1 + 0.22, y1 + 0.1, z + h, 'trim', bevel=0.025)


def pediment(P, x0, x1, y0, y1, z, rise):
    """Triangular pediment block between x0..x1 (front face y0) with raking cornices."""
    w = (x1 - x0) / 2
    xc = (x0 + x1) / 2
    P.sweep([(-w, 0.0), (w, 0.0), (0.0, rise)][::-1], [(xc, y0 + 0.08, z), (xc, y1, z)], 'wall', up=(0, 0, 1))
    for s in (-1, 1):
        a = (xc + s * (w + 0.3), z - 0.05)
        b = (xc, z + rise + 0.3)
        P.sweep([(-0.2, -0.16), (0.2, -0.16), (0.2, 0.12), (-0.2, 0.12)][::-1],
                [(a[0], y0 - 0.12, a[1]), (b[0], y0 - 0.12, b[1])], 'trim', up=(0, -1, 0))


# ================================================================ sea facade
SEA_H = 19.6     # top of the gallery storey; cornice and parapet above


def sea_wall(P, holes, seed, cornice=True):
    legs = G.run_legs([(-4, 0), (4, 0)], False, C.T_W)
    C.fort_leg(P, legs[0], C.T_W, SEA_H, seed, holes=holes, vfine_all=C.vfine_of(holes), top_band=0.9)
    if cornice:
        C.fort_top(P, [(-4, 0), (4, 0)], False, legs, C.T_W, SEA_H, inner=True, outer=False)
        # low balustraded parapet along the sea edge
        G.sweep_run(P, G.rect_prof(-C.T_W / 2 + 0.05, -C.T_W / 2 + 0.45, 0.0, 1.05), [(-4, 0), (4, 0)], False, SEA_H, 'wall')
    # string course at the gallery floor (z 10)
    P.box(-4, -C.T_W / 2 - 0.22, 9.75, 4, -C.T_W / 2, 10.15, 'trim', bevel=0.03)
    P.box(-4, -C.T_W / 2 - 0.25, 10.15, 4, -C.T_W / 2 + 0.01, 10.2, 'gold')
    return legs


@rp('SM_WM_Citadel_Wall_Sea_Gallery_8m', 'citadel')
def sea_gallery(P):
    """Sea facade, 8 m bay, 3 m thick: plain substructure storey (z 0 - 10) with two small windows, then the arcaded gallery
    (cryptoporticus) storey with two arched windows between engaged Corinthian half-columns, cornice and parapet at z 19.6."""
    holes = [dict(kind='rect', cx=2.0, w=0.8, vb=4.2, vt=5.4), dict(kind='rect', cx=6.0, w=0.8, vb=4.2, vt=5.4),
             dict(cx=2.0, w=2.5, vb=11.4, vs=15.2), dict(cx=6.0, w=2.5, vb=11.4, vs=15.2)]
    sea_wall(P, holes, seed=81)
    h = C.T_W / 2
    for cx in (-2.0, 2.0):
        C.voussoirs(P, cx, 15.2, 1.25, 1.75, -h - 0.02, -1, n=11, depth=0.3, gold_key=False)
        P.box(cx - 1.45, -h - 0.25, 11.15, cx + 1.45, -h, 11.4, 'trim', bevel=0.02)     # window sill
    for x in (-4.0, 0.0, 4.0):
        column(P, x, -h - 0.05, 10.2, height=7.2, R=0.36)
    P.box(-4, -h - 0.4, 17.4, 4, -h, 18.0, 'trim', bevel=0.02)                          # entablature over the columns
    P.box(-4, -h - 0.42, 17.9, 4, -h - 0.38, 17.95, 'gold')
    C.fort_hulls(P, G.run_legs([(-4, 0), (4, 0)], False, C.T_W), C.T_W, SEA_H, extra_top=1.1)


@rp('SM_WM_Citadel_Wall_Sea_Loggia_8m', 'citadel')
def sea_loggia(P):
    """Projecting loggia for the sea facade (the three balconies of the real palace): one great arched opening framed by two
    free-standing columns on pedestals, an entablature and a pediment, standing 1.6 m proud of the gallery wall."""
    holes = [dict(kind='rect', cx=4.0, w=1.0, vb=4.0, vt=5.6), dict(cx=4.0, w=4.2, vb=10.4, vs=15.0)]
    sea_wall(P, holes, seed=83)
    h = C.T_W / 2
    C.voussoirs(P, 0.0, 15.0, 2.1, 2.75, -h - 0.02, -1, n=15, depth=0.35)
    # balcony slab with a balustrade in the arch
    P.box(-3.6, -h - 1.7, 9.9, 3.6, -h, 10.4, 'trim', bevel=0.03)
    for i in range(15):
        x = -3.3 + i * 6.6 / 14
        P.lathe([(0.0, 10.4), (0.1, 10.4), (0.08, 10.5), (0.13, 10.75), (0.06, 11.05), (0.09, 11.25), (0.0, 11.25)], 'trim', seg=12, cx=x, cy=-h - 1.5)
    P.box(-3.6, -h - 1.65, 11.25, 3.6, -h - 1.35, 11.4, 'trim', bevel=0.02)
    for x in (-3.0, 3.0):
        pedestal(P, x, -h - 0.9, 10.4, h=1.2, w=0.95)
        column(P, x, -h - 0.9, 11.6, height=6.4, R=0.36)
    entablature(P, -3.7, 3.7, -h - 1.5, -h, 18.0, h=1.4)
    pediment(P, -3.9, 3.9, -h - 1.6, -h, 19.4, 2.0)
    C.fort_hulls(P, G.run_legs([(-4, 0), (4, 0)], False, C.T_W), C.T_W, SEA_H, extra_top=1.1)
    P.hull_box(-3.7, -h - 1.8, 9.9, 3.7, -h, 21.4)


# ================================================================ peristyle
ARC_SPRING = 6.8


def arcade_piers(P, xs):
    for x in xs:
        pedestal(P, x, 0.0, 0.0, h=1.4, w=1.05)
        column(P, x, 0.0, 1.4, height=5.0, R=0.4)
        P.box(x - 0.6, -0.5, 6.4, x + 0.6, 0.5, ARC_SPRING, 'trim', bevel=0.02)     # impost block


@rp('SM_WM_Palace_Arcade_Corinthian_8m', 'palace')
def arcade(P):
    """Peristyle arcade, 8 m bay: Corinthian columns on pedestals at x = -4 and 0 carrying two arches (spring z 6.8), a masonry
    spandrel wall 0.9 m thick and a cornice at z 9.6. Repeat every 8 m; close a run with Palace_Arcade_Column_End."""
    t = 0.9
    legs = G.run_legs([(-4, 0), (4, 0)], False, t)
    holes = [dict(kind='rect', cx=4.0, w=8.6, vb=0.0, vt=ARC_SPRING), dict(cx=2.0, w=3.2, vb=6.0, vs=ARC_SPRING),
             dict(cx=6.0, w=3.2, vb=6.0, vs=ARC_SPRING)]
    C.fort_leg(P, legs[0], t, 9.6, 91, holes=holes, plinth=False, vfine_all=C.vfine_of(holes), top_band=0.0, course=0.6, lens=(0.9, 1.6))
    for cx in (-2.0, 2.0):
        for sign, yf in ((-1, -t / 2 - 0.02), (1, t / 2)):
            C.voussoirs(P, cx, ARC_SPRING, 1.6, 2.05, yf, sign, n=13, depth=0.12, proud=0.06, keystone=(sign < 0))
    arcade_piers(P, (-4.0, 0.0))
    P.box(-4, -t / 2 - 0.2, 9.6, 4, t / 2 + 0.2, 9.85, 'trim', bevel=0.02)
    P.box(-4, -t / 2 - 0.32, 9.85, 4, t / 2 + 0.32, 10.2, 'trim', bevel=0.03)
    P.box(-4, -t / 2 - 0.21, 9.56, 4, -t / 2 - 0.17, 9.6, 'gold')
    P.hull_box(-4.6, -0.6, 0, -3.4, 0.6, ARC_SPRING)
    P.hull_box(-0.6, -0.6, 0, 0.6, 0.6, ARC_SPRING)
    P.hull_box(-4, -t / 2, 8.1, 4, t / 2, 10.2)


@rp('SM_WM_Palace_Arcade_Column_End', 'palace')
def arcade_end(P):
    """The last column of an arcade run (pedestal, Corinthian column, impost) with a stub of spandrel and cornice to x = +0.6."""
    arcade_piers(P, (0.0,))
    P.box(-0.6, -0.45, ARC_SPRING, 0.6, 0.45, 9.6, 'wall', bevel=0.02)
    P.box(-0.6, -0.65, 9.6, 0.6, 0.65, 9.85, 'trim', bevel=0.02)
    P.box(-0.72, -0.77, 9.85, 0.72, 0.77, 10.2, 'trim', bevel=0.03)
    P.hull_box(-0.65, -0.65, 0, 0.65, 0.65, 10.2)


@rp('SM_WM_Palace_Protyron_16m', 'palace')
def protyron(P):
    """Protyron (state porch before the vestibule): four Corinthian columns on tall pedestals, straight entablatures over the side
    bays and the middle bay arched up into the pediment (Syrian arch), on a stepped platform. Faces -y; 16 m wide, 4 m deep."""
    fbox(P, -8, -2.0, 0.0, 8, 2.0, 0.8, 'floor')
    for k in range(4):
        P.box(-8, -2.0 - 0.45 * (k + 1), 0.0, 8, -2.0 - 0.45 * k, 0.8 - 0.2 * (k + 1) + 0.2 * 0, 'floor', bevel=0.015) if k < 3 else None
    xs = (-6.0, -2.2, 2.2, 6.0)
    for x in xs:
        pedestal(P, x, 0.0, 0.8, h=1.6, w=1.15)
        column(P, x, 0.0, 2.4, height=6.4, R=0.46)
    zt = 8.8
    entablature(P, -6.7, -1.6, -0.7, 0.7, zt, h=1.5)
    entablature(P, 1.6, 6.7, -0.7, 0.7, zt, h=1.5)
    # the Syrian arch: the entablature bent up as an archivolt over the middle bay
    P.push(rot=ROT_X, move=(0.0, 0.7, zt))
    P.lathe([(1.6, 0.0), (2.6, 0.0), (2.6, 1.4), (1.6, 1.4)], 'trim', seg=48, theta0=0.0, theta1=math.pi, loop=True)
    P.lathe([(2.6, -0.05), (2.9, -0.05), (2.9, 1.6), (2.6, 1.6)], 'trim', seg=48, theta0=0.0, theta1=math.pi, loop=True)
    P.pop()
    P.box(-1.0, -0.78, zt + 2.0, 1.0, -0.7, zt + 2.5, 'gold')
    pediment(P, -7.0, 7.0, -0.85, 0.7, zt + 1.5, 3.2)
    for x in xs:
        P.hull_box(x - 0.7, -0.7, 0, x + 0.7, 0.7, zt)
    P.hull_box(-8, -3.8, 0, 8, 2.0, 0.8)
    P.hull_box(-7, -0.9, zt, 7, 0.7, zt + 4.7)


# ================================================================ vestibule
@rp('SM_WM_Palace_Vestibule_Rotunda_16m', 'palace')
def vestibule(P):
    """Vestibule: square outside (16 x 16 m, 13 m to the cornice), round inside (12 m across) with four niches, arched doors on the
    +y and -y axes (4 m wide, 8 m high), under a Greek tiled pyramid roof. Floor top at z 0."""
    R, S, H = 6.0, 8.0, 13.0
    us = np.linspace(-math.pi, math.pi, 481)
    vs_ = G.dense(0.0, H, 0.06, list(np.arange(0.0, H, 0.75)))

    def course(V):
        ph = (V / 0.75) % 1.0
        return 0.012 * (smooth(0.0, 0.03, ph) * (1 - smooth(0.97, 1.0, ph)))

    def door(U, V):
        d = []
        for a0 in (math.pi / 2, -math.pi / 2):
            arc = (((U - a0 + math.pi) % (2 * math.pi)) - math.pi) * R
            d.append(sdf_arch(0.0, 4.0, -0.1, 6.0)(arc, V))
        return np.minimum(d[0], d[1])

    def niche(U):
        out = 0 * U
        for a0 in (math.pi / 4, 3 * math.pi / 4, -math.pi / 4, -3 * math.pi / 4):
            arc = (((U - a0 + math.pi) % (2 * math.pi)) - math.pi) * R
            out = out + 0.9 * np.sqrt(np.clip(1 - (arc / 1.6) ** 2, 0, 1))
        return out

    def inner(U, V):
        r = R + course(V) + niche(U) * smooth(0.6, 0.7, V) * (1 - smooth(5.4, 6.4, V))
        return np.stack([r * np.cos(U), r * np.sin(U), V], -1)

    def outer(U, V):
        c, s = np.cos(U), np.sin(U)
        k = S / np.maximum(np.abs(c), np.abs(s))
        k = k + course(V) * 1.5
        return np.stack([k * c, k * s, V], -1)
    sheet(P, us, vs_, inner, back=outer, sdf=door, mat='wall', wrap=True)
    for a0 in (math.pi / 2, -math.pi / 2):
        s = 1 if a0 > 0 else -1
        C.voussoirs(P, 0.0, 6.0, 2.0, 2.6, s * (S + 0.02), s, n=13, depth=0.3)
        P.box(-2.0, s * R - 0.2 * s if s > 0 else -S, -0.02, 2.0, S if s > 0 else -R + 0.2, 0.1, 'floor')
    # plinth and cornice round the square
    for z0, z1, d, mat in ((0.0, 0.6, 0.18, 'trim'), (12.2, 12.6, 0.2, 'trim'), (12.6, 13.0, 0.38, 'trim')):
        G.sweep_run(P, G.rect_prof(-d, 0.02, z0, z1), [(-S, -S), (S, -S), (S, S), (-S, S)], True, 0.0, mat)
    # Greek tiled pyramid roof over the square (no dome), eaves just past the cornice
    from pieces_round2 import pyramid_roof
    pyramid_roof(P, S + 0.5, H, 0.42, back=0.3, finial=False)
    P.lathe([(0.0, H + 0.42 * (S + 0.5) - 0.2), (0.45, H + 0.42 * (S + 0.5) - 0.2), (0.38, H + 0.42 * (S + 0.5) + 0.3),
             (0.18, H + 0.42 * (S + 0.5) + 0.7), (0.0, H + 0.42 * (S + 0.5) + 0.9)], 'trim', seg=24)
    # floor with a gold ring
    P.lathe([(0.0, -0.1), (R + 0.3, -0.1), (R + 0.3, 0.0), (0.0, 0.0)], 'floor', seg=96)
    P.lathe([(R - 1.4, 0.0), (R - 1.2, 0.0), (R - 1.2, 0.012), (R - 1.4, 0.012)], 'gold', seg=96, loop=True)
    for s in (-1, 1):
        P.hull_box(-S, s * R if s > 0 else -S, 0, -2.0, S if s > 0 else -R, H)
        P.hull_box(2.0, s * R if s > 0 else -S, 0, S, S if s > 0 else -R, H)
        P.hull_box(s * R if s > 0 else -S, -R, 0, S if s > 0 else -R, R, H)
    P.hull([(x, y, H) for x in (-S - 0.5, S + 0.5) for y in (-S - 0.5, S + 0.5)] + [(0, 0, H + 0.42 * (S + 0.5))])


# ================================================================ mausoleum
def octagon(r_flat):
    rc = r_flat / math.cos(math.pi / 8)
    return [(rc * math.cos(math.pi / 8 + k * math.pi / 4), rc * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]


@rp('SM_WM_Palace_Mausoleum_Octagon', 'palace')
def mausoleum(P):
    """Octagonal mausoleum: a podium 22 m across the flats with a stair on the -y side, a ring of 24 Corinthian columns carrying an
    entablature and a lean-to roof, the octagonal cella (round dome inside, bronze doors on -y), and a tiled octagonal pyramid roof
    with a gold finial. Real reference: the Mausoleum of Diocletian (now Split cathedral)."""
    rot8 = math.pi / 8
    ZP = 3.2
    # podium (octagonal prism) with base and crown mouldings
    P.lathe([(0.0, 0.0), (11.0, 0.0), (11.0, 0.4), (10.85, 0.5), (10.85, ZP - 0.4), (11.05, ZP - 0.25), (11.05, ZP), (0.0, ZP)], 'wall', seg=8, theta0=rot8)
    # stair on -y: 16 steps, 8 m wide
    for k in range(16):
        y0 = -10.85 - 6.4 + 0.4 * k
        P.box(-3.98, y0, 0.0, 3.98, -10.6, 0.2 * (k + 1), 'floor', bevel=0.01)
    for x0, x1 in ((-4.9, -4.0), (4.0, 4.9)):
        P.box(x0, -17.3, 0.0, x1, -10.6, 1.0, 'wall', bevel=0.02)
    # peristyle: 24 columns, three per side of an octagon 9.6 m across the flats
    pts = octagon(9.6)
    for i in range(8):
        a, b = np.array(pts[i]), np.array(pts[(i + 1) % 8])
        for t_ in (0.0, 1 / 3, 2 / 3):
            p = a + (b - a) * t_
            column(P, p[0], p[1], ZP, height=7.0, R=0.42)
    zE = ZP + 7.0
    ring = octagon(9.6)
    G.sweep_run(P, G.rect_prof(-0.65, 0.65, 0.0, 0.7), ring, True, zE, 'trim')
    G.sweep_run(P, G.rect_prof(-0.6, 0.6, 0.7, 1.25), ring, True, zE, 'wall')
    G.sweep_run(P, G.rect_prof(-0.62, 0.62, 1.19, 1.23), ring, True, zE, 'gold')
    G.sweep_run(P, G.rect_prof(-0.85, 0.85, 1.25, 1.6), ring, True, zE, 'trim')
    # lean-to roof between the colonnade and the cella
    P.lathe([(10.75, zE + 1.6), (10.75, zE + 1.75), (7.2, zE + 3.1), (7.2, zE + 2.95)], 'trim', seg=8, theta0=rot8, loop=True)
    # cella: octagon 7.2 across flats outside, round inside R 5.6, walls to z 17.6
    zc = 17.6
    P.lathe([(5.6, ZP), (7.2 / math.cos(rot8), ZP), (7.2 / math.cos(rot8), zc), (5.6, zc)], 'wall', seg=8, theta0=rot8, loop=True)
    G.sweep_run(P, G.rect_prof(-0.3, 0.05, 0.0, 0.6), octagon(7.2), True, zc - 0.6, 'trim')
    # bronze doors in a marble frame on the -y face
    yf = -7.2
    P.box(-1.9, yf - 0.25, ZP, 1.9, yf + 0.1, ZP + 5.6, 'trim', bevel=0.03)
    P.box(-1.5, yf - 0.3, ZP, 1.5, yf - 0.2, ZP + 5.0, 'bronze', bevel=0.02)
    P.box(-0.03, yf - 0.33, ZP, 0.03, yf - 0.28, ZP + 5.0, 'gold')
    P.box(-2.3, yf - 0.5, ZP + 5.6, 2.3, yf + 0.1, ZP + 6.2, 'trim', bevel=0.03)
    # inner floor and dome
    P.lathe([(0.0, ZP - 0.05), (5.7, ZP - 0.05), (5.7, ZP + 0.02), (0.0, ZP + 0.02)], 'floor', seg=64)
    ph = np.linspace(0.0, math.pi / 2, 30)
    z0 = zc - 0.6
    P.lathe([(5.6 * math.cos(p), z0 + 5.0 * math.sin(p), 0) for p in ph] + [(5.2 * math.cos(p), z0 + 4.6 * math.sin(p), 1) for p in ph[::-1]],
            'wall', seg=64, loop=True)
    # tiled octagonal pyramid roof
    rr = 7.2 / math.cos(rot8) + 0.5
    zr = zc + 0.0
    prof = [(rr, zr), (rr, zr + 0.25)]
    n = 16
    for k in range(1, n + 1):
        f = k / n
        r = rr * (1 - f)
        z = zr + 0.25 + 5.6 * f
        prof.append((r + 0.07 if k < n else 0.0, z - 0.05))
        prof.append((r, z))
    P.lathe([(0.0, zr)] + prof, 'trim', seg=8, theta0=rot8)
    zt = zr + 5.85
    P.lathe([(0.0, zt - 0.05), (0.32, zt - 0.05), (0.28, zt + 0.2), (0.15, zt + 0.5), (0.24, zt + 0.75), (0.08, zt + 1.4), (0.0, zt + 1.8)], 'trim', seg=24)
    P.hull([(11 * math.cos(a), 11 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0, ZP)])
    P.hull([(7.8 * math.cos(a), 7.8 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (ZP, zc)] + [(0, 0, zc + 5.8)])
    P.hull_box(-4, -17.3, 0, 4, -10.6, ZP)


# ================================================================ temple
@rp('SM_WM_Palace_Temple_Prostyle', 'palace')
def temple(P):
    """Prostyle temple (Temple of Jupiter type): podium 11 x 19 m, 2.6 m high, front stair; porch of four Corinthian columns; cella
    with a carved door frame; frieze with gold fillet; pediments front and back; marble tiled gable roof. Faces -y."""
    ZP = 2.6
    hw, y0, y1 = 5.5, -9.5, 9.5
    fbox(P, -hw, y0 + 4.5, 0, hw, y1, ZP - 0.25, 'wall')
    P.box(-hw - 0.15, y0 + 4.35, ZP - 0.25, hw + 0.15, y1 + 0.15, ZP, 'trim', bevel=0.03)
    P.box(-hw - 0.12, y0 + 4.38, 0, hw + 0.12, y1 + 0.12, 0.45, 'trim', bevel=0.03)
    for k in range(13):
        P.box(-3.6, y0 + 0.35 * k - 0.0, 0.0, 3.6, y0 + 4.6, 0.2 * (k + 1), 'floor', bevel=0.01)
    for s in (-1, 1):
        fbox(P, s * 3.6 - (0.9 if s < 0 else 0.0), y0, 0.0, s * 3.6 + (0.9 if s > 0 else 0.0), y0 + 4.6, ZP, 'wall')
        P.box(-hw, y0 + 4.5, ZP, -3.6, y0 + 4.6, ZP + 0.01, 'trim') if False else None
    # porch floor between the cheek walls
    fbox(P, -hw + 0.02, y0 + 4.37, ZP - 0.01, hw - 0.02, y0 + 8.6, ZP + 0.006, 'floor')
    # porch columns
    ycol = y0 + 5.3
    for x in (-4.5, -1.5, 1.5, 4.5):
        column(P, x, ycol, ZP, height=8.0, R=0.42)
    zt = ZP + 8.0
    # cella
    yc0 = y0 + 8.6
    for s in (-1, 1):
        fbox(P, min(s * hw, s * (hw - 0.9)), yc0, ZP, max(s * hw, s * (hw - 0.9)), y1, zt, 'wall')
    fbox(P, -hw + 0.9, y1 - 0.9, ZP, hw - 0.9, y1 - 0.01, zt, 'wall')
    fbox(P, -hw + 0.9, yc0 + 0.01, ZP + 6.2, hw - 0.9, yc0 + 0.9, zt, 'wall')
    for s in (-1, 1):
        P.box(s * 1.6 if s > 0 else -hw + 0.9, yc0, ZP, hw - 0.9 if s > 0 else -1.6, yc0 + 0.9, ZP + 6.2, 'wall', bevel=0.02)
    # carved door frame and bronze doors
    P.box(-2.0, yc0 - 0.12, ZP, -1.6, yc0 + 0.9, ZP + 6.2, 'trim', bevel=0.02)
    P.box(1.6, yc0 - 0.12, ZP, 2.0, yc0 + 0.9, ZP + 6.2, 'trim', bevel=0.02)
    P.box(-2.0, yc0 - 0.12, ZP + 5.8, 2.0, yc0 + 0.9, ZP + 6.4, 'trim', bevel=0.02)
    P.box(-1.6, yc0 + 0.35, ZP, 1.6, yc0 + 0.5, ZP + 5.8, 'bronze', bevel=0.02)
    # entablature all round
    entablature(P, -hw - 0.1, hw + 0.1, ycol - 0.6, ycol + 0.6, zt, h=1.6)
    entablature(P, -hw - 0.1, hw + 0.1, y1 - 0.9, y1, zt, h=1.6)
    for s in (-1, 1):
        x0, x1 = (-hw - 0.1, -hw + 0.8) if s < 0 else (hw - 0.8, hw + 0.1)
        with P.at(move=(0, 0, 0)):
            P.box(x0 - 0.2, ycol - 0.6, zt, x1 + 0.2, y1, zt + 1.6, 'trim', bevel=0.02)
    fbox(P, -hw + 0.03, ycol + 0.02, zt + 0.01, hw - 0.03, y1 - 0.02, zt + 1.4, 'wall')
    pediment(P, -hw - 0.3, hw + 0.3, ycol - 0.7, ycol + 0.5, zt + 1.6, 2.4)
    pediment(P, -hw - 0.3, hw + 0.3, y1 - 0.6, y1 + 0.15, zt + 1.6, 2.4) if False else None
    C.tiled_roof(P, hw + 0.4, y1 - ycol + 1.3, zt + 1.6, 2.4 / (hw + 0.4), y_mid=(ycol - 0.7 + y1 + 0.6) / 2)
    # back pediment block (solid gable end)
    P.sweep([(-(hw + 0.3), 0.0), (hw + 0.3, 0.0), (0.0, 2.4)][::-1], [(0, y1 - 0.9, zt + 1.6), (0, y1 + 0.1, zt + 1.6)], 'wall', up=(0, 0, 1))
    P.hull_box(-hw, y0 + 4.4, 0, hw, y1, ZP)
    P.hull_box(-3.6, y0, 0, 3.6, y0 + 4.6, ZP)
    P.hull_box(-hw, yc0, ZP, hw, y1, zt + 1.6)
    P.hull([(x, y, zt) for x in (-hw, hw) for y in (ycol - 0.7, y1)] + [(0, y, zt + 4.0) for y in (ycol - 0.7, y1)])


# ================================================================ Greek tholos
@rp('SM_WM_Olympus_Tholos_Doric', 'olympus')
def tholos_doric(P):
    """Greek round temple (after the Tholos at Delphi): three-step base 7.2 m radius, 20 Doric columns, round cella with a door
    on -y, plain entablature with triglyph blocks, and a conical marble-tiled roof with a carved acroterion. No gold dome."""
    from pieces_olympus import doric
    P.lathe([(0.0, 0.0), (7.2, 0.0), (7.2, 0.35), (6.85, 0.35), (6.85, 0.7), (6.5, 0.7), (6.5, 1.05), (0.0, 1.05)], 'wall', seg=120)
    Rc, Hc = 5.9, 6.0
    for i in range(20):
        a = 2 * math.pi * (i + 0.5) / 20
        with P.at(move=(Rc * math.cos(a), Rc * math.sin(a), 1.05)):
            doric(P, R=0.42, H=Hc, n=20)
    z = 1.05 + Hc
    P.lathe([(5.2, z), (6.45, z), (6.45, z + 0.7), (5.2, z + 0.7)], 'trim', seg=120, loop=True)          # architrave
    P.lathe([(5.2, z + 0.7), (6.4, z + 0.7), (6.4, z + 1.45), (5.2, z + 1.45)], 'wall', seg=120, loop=True)  # frieze
    for k in range(40):                                                                                    # triglyphs
        a = 2 * math.pi * k / 40
        with P.at(move=(6.42 * math.cos(a), 6.42 * math.sin(a), z + 0.7), rz=a + math.pi / 2):
            P.box(-0.22, -0.08, 0.0, 0.22, 0.02, 0.75, 'trim', bevel=0.01)
            for g in (-0.11, 0.0, 0.11):
                P.box(g - 0.025, -0.1, 0.06, g + 0.025, -0.07, 0.7, 'trim')
    P.lathe([(5.2, z + 1.45), (6.65, z + 1.45), (6.75, z + 1.55), (6.8, z + 1.75), (5.2, z + 1.75)], 'trim', seg=120, loop=True)
    # cella
    P.lathe([(3.7, 1.05), (4.3, 1.05), (4.3, z), (3.7, z)], 'wall', seg=96, loop=True)
    P.box(-1.0, -4.45, 1.05, 1.0, -4.2, 4.6, 'bronze', bevel=0.02)
    P.box(-1.3, -4.5, 4.6, 1.3, -4.1, 4.95, 'trim', bevel=0.02)
    # conical tiled roof: stepped tile courses, cover-tile ridges
    zr = z + 1.75
    prof = [(6.95, zr - 0.05)]
    n = 14
    for k in range(n + 1):
        f = k / n
        r = 6.95 * (1 - f) + 0.4 * f
        zz = zr + 3.2 * f
        prof += [(r, zz), (r - 0.06, zz + 0.05)] if k < n else [(r, zz)]
    P.lathe([(0.0, zr - 0.05)] + prof + [(0.0, zr + 3.2)], 'trim', seg=120,
            rfn=lambda T, Z, Rr, *a: np.where(Rr < 0.5, Rr, Rr + 0.05 * np.clip(np.cos(T * 48), 0, 1) ** 3))
    zt = zr + 3.2
    P.lathe([(0.0, zt - 0.1), (0.45, zt - 0.1), (0.4, zt + 0.25), (0.22, zt + 0.45), (0.36, zt + 0.7), (0.18, zt + 1.1), (0.0, zt + 1.3)], 'trim', seg=32)
    for k in range(8):
        a = 2 * math.pi * k / 8
        E_ = 0.28
        with P.at(move=(0.0, 0.0, zt + 0.7), rz=a):
            P.sweep([(-0.04, 0.0), (0.04, 0.0), (0.04, 0.35), (-0.04, 0.35)][::-1], [(0.15, 0.0, 0.0), (0.15 + E_, 0.0, 0.25)], 'trim', up=(0, 1, 0))
    P.hull([(7.2 * math.cos(a), 7.2 * math.sin(a), zz) for a in np.linspace(0, 2 * math.pi, 17)[:-1] for zz in (0, 1.05)])
    P.hull([(4.3 * math.cos(a), 4.3 * math.sin(a), zz) for a in np.linspace(0, 2 * math.pi, 13)[:-1] for zz in (1.05, z)])
    P.hull([(7.0 * math.cos(a), 7.0 * math.sin(a), zr) for a in np.linspace(0, 2 * math.pi, 13)[:-1]] + [(0, 0, zt)])
