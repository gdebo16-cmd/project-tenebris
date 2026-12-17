"""Olympus castle and interiors, round 2: more citadel, palace and hall pieces on the same grids.

Citadel: 8 m bay, curtain wall 3 m thick, wall-walk z = 10, square towers 8 x 8 m.
Palace: 8 m bay, two 6 m storeys, walls 1.2 m, cornice z 12 - 13.8, roof span 16 m.
Interiors: 8 m bay, 6 m storeys, walls 0.8 m with the decorated face to -y, floors top at z = 0.
"""
import math
import random
import numpy as np
from lib import *
from walls import sdf_arch, frame_opening, keystone_block
import greek as G
import pieces_ext as E
import pieces_citadel as C
import pieces_palace as PL
import pieces_olyint as I

REG = []


def rp(name, group):
    def deco(fn):
        REG.append((name, group, fn))
        return fn
    return deco


ROT_X = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])      # a lathe's axis turned to face -y


def subdiv(poly, step=0.4, closed=True):
    """Add points along a polygon's edges so big faces carry vertices (keeps the AO bake even)."""
    out = []
    n = len(poly)
    for i in range(n if closed else n - 1):
        a, b = np.array(poly[i], float), np.array(poly[(i + 1) % n], float)
        k = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
        for j in range(k):
            out.append(tuple(a + (b - a) * j / k))
    if not closed:
        out.append(tuple(poly[-1]))
    return out


def tile_h(U, V, pitch_u=0.56, course=0.62):
    """Greek pan-and-cover tiles: rounded cover ridges every pitch_u across, a small step every course up the slope."""
    ph = (U / pitch_u) % 1.0
    cover = 0.11 * np.sqrt(np.clip(1 - ((ph - 0.5) / 0.17) ** 2, 0, 1))
    pan = 0.025 * np.sin(np.pi * np.clip(ph, 0, 1))
    step = 0.035 * ((V / course) % 1.0)
    return np.maximum(cover, pan) + step


def gold_disc(P, x, y, z, r=0.25, rays=0):
    """Gold boss facing -y; with rays > 0 it becomes a sun with pointed rays."""
    P.push(rot=ROT_X, move=(x, y, z))
    if rays:
        star = lambda T, Z, R, *a: R * (0.6 + 0.4 * np.abs(np.cos(T * rays / 2)) ** 6)
        P.lathe([(0.0, 0.0), (r, 0.0), (r * 0.95, 0.02), (0.0, 0.03)], 'gold', seg=rays * 8, rfn=star)
        P.lathe([(0.0, 0.0), (r * 0.45, 0.0), (r * 0.43, 0.04), (r * 0.3, 0.07), (0.0, 0.08)], 'gold', seg=32)
    else:
        P.lathe([(0.0, 0.0), (r, 0.0), (r * 1.05, 0.012), (r * 0.9, 0.05), (r * 0.4, 0.075), (0.0, 0.08)], 'gold', seg=32)
    P.pop()


def gold_urn(P, x, y, z, s=1.0):
    pr = [(0.0, 0.0), (0.16, 0.0), (0.16, 0.04), (0.08, 0.08), (0.07, 0.14), (0.2, 0.26), (0.26, 0.42), (0.22, 0.56), (0.13, 0.64),
          (0.15, 0.68), (0.2, 0.7), (0.2, 0.74), (0.0, 0.74)]
    P.lathe([(a * s, b * s + z) for a, b in pr], 'gold', seg=32, cx=x, cy=y)
    P.lathe([(0.0, 0.74 * s + z), (0.06 * s, 0.74 * s + z), (0.04 * s, 0.84 * s + z), (0.0, 0.9 * s + z)], 'gold', seg=16, cx=x, cy=y)


def flame_bowl(P, x, y, z, s=1.0):
    """A small gold tripod brazier with a flame (glass slot)."""
    for k in range(3):
        a = 2 * math.pi * k / 3
        P.tube([(x + 0.5 * s * math.cos(a), y + 0.5 * s * math.sin(a), z), (x + 0.3 * s * math.cos(a), y + 0.3 * s * math.sin(a), z + 0.45 * s),
                (x + 0.16 * s * math.cos(a), y + 0.16 * s * math.sin(a), z + 0.85 * s)], 0.04 * s, 'gold', seg=8)
    P.lathe([(0.0, z + 0.78 * s), (0.18 * s, z + 0.78 * s), (0.42 * s, z + 0.95 * s), (0.48 * s, z + 1.12 * s), (0.42 * s, z + 1.12 * s), (0.0, z + 1.0 * s)], 'gold', seg=36, cx=x, cy=y)
    P.lathe([(0.0, z + 1.04 * s), (0.3 * s, z + 1.08 * s), (0.18 * s, z + 1.4 * s), (0.06 * s, z + 1.75 * s), (0.0, z + 1.95 * s)], 'glass', seg=20, cx=x, cy=y)


def ring_sweep(P, prof, half, z, mat, closed=True):
    """Sweep a profile round a square of half-size `half` (anticlockwise, + a points inside), mitred."""
    sq = [(-half, -half, z), (half, -half, z), (half, half, z), (-half, half, z)]
    P.sweep(prof, sq, mat, up=(0, 0, 1), miter=True, closed=closed)


# =================================================================== citadel
@rp('SM_WM_Citadel_Wall_4m', 'citadel')
def wall4(P):
    """Half bay of curtain wall (4 m) to fit runs between towers and gates. Same section as Wall_8m."""
    C.fort_run(P, [(-2, 0), (2, 0)], seed=9)


POSTERN = dict(cx=4.0, w=1.8, vb=0.0, vs=2.5)


@rp('SM_WM_Citadel_Wall_Postern_8m', 'citadel')
def postern(P):
    """8 m curtain wall with a postern (side door) 1.8 m wide, 3.4 m high: drafted voussoirs both faces, a bronze leaf with gold
    studs set in the middle of the wall, a marble threshold."""
    C.fort_run(P, [(-4, 0), (4, 0)], seed=29, holes_by_leg={0: [POSTERN]})
    h = C.T_W / 2
    for sign, yf in ((-1, -h - 0.02), (1, h)):
        C.voussoirs(P, 0.0, 2.5, 0.9, 1.45, yf, sign, n=9, depth=0.35)
    P.box(-0.9, -h, -0.02, 0.9, h, 0.1, 'floor', bevel=0.01)
    sd = sdf_arch(0.0, 1.8, 0.0, 2.5)
    us = G.dense(-0.9, 0.9, 0.03, [0.0])
    vs_ = G.dense(0.0, 3.4, 0.03, [])

    def panel(U, V):
        X = np.abs(U)
        d = np.minimum.reduce([0.75 - X, V - 0.3, 2.6 - V])
        return 0.03 * smooth(0.0, 0.03, d) - 0.012 * smooth(0.07, 0.1, d)
    sheet(P, us, vs_, lambda U, V: np.stack([U, -0.08 - panel(U, V), V], -1), back=lambda U, V: np.stack([U, 0.08 + 0 * U, V], -1),
          sdf=lambda U, V: -sd(U, V), mat='bronze')
    for zz in np.arange(0.5, 2.9, 0.45):
        for xx in (-0.5, 0.0, 0.5):
            if sd(np.array(xx), np.array(zz)) > -0.15:
                continue
            P.push(rot=ROT_X, move=(xx, -0.08, zz))
            P.lathe([(0.0, 0.0), (0.045, 0.0), (0.04, 0.022), (0.022, 0.04), (0.0, 0.045)], 'gold', seg=12)
            P.pop()
    gold_disc(P, 0.45, -0.12, 1.5, r=0.1)
    P.tube([(0.45 + 0.13 * math.sin(a), -0.17, 1.33 - 0.13 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 25)[:-1]], 0.02, 'gold', seg=6, closed=True)


def tower_shell(P, holes_by_leg, seed=70, deck_sdf=None, frieze_legs=()):
    """Tower_Base_10m shell (8 x 8 m, 1.5 m walls, 10 m tall) with any arched openings, cornice and a deck at z 9.5 - 10."""
    t = 1.5
    c = 4 - t / 2
    pts = C.square_pts(c)
    legs = G.run_legs(pts, True, t)
    allh = [hh for hl in holes_by_leg.values() for hh in hl]
    for i, leg in enumerate(legs):
        holes = holes_by_leg.get(i, ())
        C.fort_leg(P, leg, t, C.H_W, seed + 13 * i, holes=holes, parity=i, vfine_all=C.vfine_of(allh))
        with P.at(**G.leg_frame(leg)):
            for hh in holes:
                r0 = hh['w'] / 2
                C.voussoirs(P, hh['cx'], hh['vs'], r0, r0 + 0.6, -t / 2 - 0.02, -1, n=11, depth=0.3)
                C.voussoirs(P, hh['cx'], hh['vs'], r0, r0 + 0.45, t / 2, 1, n=11, depth=0.2, keystone=False)
            if i in frieze_legs:
                C.key_frieze(P, c - 2.9, c + 2.9, 6.3, 0.62, -t / 2 - 0.03, -1)
    G.sweep_run(P, [(a + 1.5 - t / 2, b - 0.004) for a, b in C.CORNICE], pts, True, 0.0, 'trim')
    G.sweep_run(P, [(a + 1.5 - t / 2, b) for a, b in C.GOLD_FILLET], pts, True, 0.0, 'gold')
    ci = c - t / 2
    if deck_sdf is None:
        P.box(-ci, -ci, C.H_W - 0.5, ci, ci, C.H_W, 'floor')
        P.hull_box(-c, -c, C.H_W - 0.5, c, c, C.H_W)
    else:
        g = np.linspace(-ci, ci, 81)
        sheet(P, g, g, lambda U, V: np.stack([U, V, C.H_W + 0 * U], -1), back=lambda U, V: np.stack([U, V, C.H_W - 0.5 + 0 * U], -1),
              sdf=deck_sdf, mat='floor', snap_iter=3)
    for i, leg in enumerate(legs):
        with P.at(**G.leg_frame(leg)):
            cuts = sorted((hh['cx'] - hh['w'] / 2, hh['cx'] + hh['w'] / 2, hh['vs'] + hh['w'] / 2) for hh in holes_by_leg.get(i, ()))
            u = 0.0
            for a, b, top in cuts:
                P.hull_box(u, -t / 2 - 0.3, 0, a, t / 2, C.H_W)
                P.hull_box(a, -t / 2 - 0.3, top, b, t / 2, C.H_W)
                u = b
            P.hull_box(u, -t / 2 - 0.3, 0, leg['L'], t / 2, C.H_W)
    return c, legs


@rp('SM_WM_Citadel_Tower_Gatehouse_10m', 'citadel')
def tower_gatehouse(P):
    """Gate tower: Tower_Base_10m with a 3.6 m arched passage straight through it (-y to +y), 5.2 m high, voussoirs on both
    faces, a carved Greek-key frieze over the outer arch, paved passage. Curtain walls meet its +x and -x faces; stack
    Tower_Chamber_6m on top. Deck at z = 10."""
    c = 4 - 1.5 / 2
    hole = dict(cx=c, w=3.6, vb=0.0, vs=3.4)
    tower_shell(P, {0: [hole], 2: [hole]}, seed=170, frieze_legs=(0,))
    P.box(-1.8, -4.0, -0.02, 1.8, 4.0, 0.1, 'floor', bevel=0.01)
    for sx in (-1, 1):                                     # bronze pivot posts and a gold-capped bollard either side outside
        P.lathe([(0.0, 0.0), (0.32, 0.0), (0.32, 0.12), (0.24, 0.2), (0.22, 0.9), (0.27, 0.96), (0.27, 1.04), (0.0, 1.04)], 'trim', seg=24, cx=sx * 2.6, cy=-4.6)
        P.lathe([(0.0, 1.04), (0.2, 1.04), (0.12, 1.2), (0.0, 1.26)], 'gold', seg=20, cx=sx * 2.6, cy=-4.6)
        P.hull_box(sx * 2.6 - 0.32, -4.92, 0, sx * 2.6 + 0.32, -4.28, 1.26)


@rp('SM_WM_Citadel_Tower_Stair_10m', 'citadel')
def tower_stair(P):
    """Stair tower: Tower_Base_10m with a square-newel stair built inside. Eight 1.8 m flights wind anticlockwise round a 1.3 m
    marble newel, each with a corner landing, two full turns from the ground to the deck (z = 10). Door on the +y face; the deck
    is open above the last turn with a balustrade round the opening. Stack Tower_Chamber_6m on top."""
    c = 4 - 1.5 / 2
    door = dict(cx=c + 0.3, w=2.0, vb=0.0, vs=2.6)
    opening = lambda U, V: -np.maximum(U - 0.65, V - 0.65)          # open where x > 0.65 or y > 0.65
    tower_shell(P, {2: [door]}, seed=230, deck_sdf=opening)
    r = 10.0 / 48
    tread = 0.26
    R0 = 1.5 * math.pi
    for k in range(8):
        zb = k * 6 * r
        with P.at(rz=R0 + k * math.pi / 2):
            with P.at(move=(-0.65, -1.55, zb), rz=-math.pi / 2):
                I.flight(P, 1.8, 5, r, tread, soffit=0.4)
                P.hull([(x, y, z) for x in (-0.9, 0.9) for y, z in ((0, zb * 0 - 0.4), (0, 0.0), (1.3, 5 * r), (1.3, 5 * r - 0.4))])
            gx = np.linspace(0.65, 2.45, 7)
            gy = np.linspace(-2.45, -0.65, 7)
            top = zb + 6 * r
            sheet(P, gx, gy, lambda U, V: np.stack([U, V, top + 0 * U], -1), back=lambda U, V: np.stack([U, V, top - 0.4 + 0 * U], -1), mat='floor')
            P.hull_box(0.65, -2.45, top - 0.4, 2.45, -0.65, top)
            P.box(0.66, -2.46, top - 0.47, 2.46, -0.64, top - 0.4, 'trim')
    # the newel: stacked drums of marble with a gold band per turn
    for k in range(8):
        z0, z1 = k * 1.25, min(9.5, (k + 1) * 1.25)
        P.box(-0.65, -0.65, z0, 0.65, 0.65, z1, 'wall')
        if k % 2 == 1:
            P.box(-0.67, -0.67, z1 - 0.12, 0.67, 0.67, z1 - 0.06, 'gold')
    P.hull_box(-0.65, -0.65, 0, 0.65, 0.65, 9.5)
    # balustrade round the deck opening
    with P.at(move=(0.45, -0.925, C.H_W), rz=math.pi / 2):
        E.balustrade(P, 3.1, y=0.0, z0=0.0)
    with P.at(move=(-0.2, 0.45, C.H_W)):
        E.balustrade(P, 0.9, y=0.0, z0=0.0)
    P.hull_box(0.25, -2.5, C.H_W, 0.65, 0.65, C.H_W + 1.0)
    P.hull_box(-0.65, 0.25, C.H_W, 0.25, 0.65, C.H_W + 1.0)


def pyramid_roof(P, hs, z0, pitch, back=0.25, finial=True):
    """Square tiled pyramid roof: four tiled facets from eaves at +-hs (z = z0) to an apex, hip rolls, gold finial."""
    for k in range(4):
        with P.at(rz=k * math.pi / 2):
            us = G.dense(-hs, hs, 0.035, [])
            vs_ = G.dense(0.0, hs, 0.04, list(np.arange(0.0, hs, 0.62)))
            f = lambda U, V: np.stack([U, -hs + V, z0 + pitch * V + tile_h(U + hs, V)], -1)
            b = lambda U, V: np.stack([U, -hs + V, z0 + pitch * V - back + 0 * U], -1)
            sheet(P, us, vs_, f, back=b, sdf=lambda U, V: (hs - V) - np.abs(U), mat='trim', snap_iter=3)
            P.tube([(hs * (1 - q), -hs * (1 - q), z0 + pitch * hs * q + 0.08) for q in np.linspace(0, 1, 12)], 0.13, 'trim', seg=10)
    zt = z0 + pitch * hs
    if finial:
        P.lathe([(0.0, zt - 0.1), (0.3, zt - 0.1), (0.34, zt + 0.05), (0.2, zt + 0.2), (0.28, zt + 0.45), (0.12, zt + 0.7), (0.05, zt + 1.3), (0.0, zt + 1.6)], 'gold', seg=24)
        P.lathe([(0.0, zt + 0.82), (0.16, zt + 0.86), (0.18, zt + 0.95), (0.16, zt + 1.04), (0.0, zt + 1.08)], 'gold', seg=24)
    return zt


@rp('SM_WM_Citadel_Tower_Top_Pavilion', 'citadel')
def tower_pavilion(P):
    """Open lookout pavilion for the top of an 8 x 8 m tower (instead of the gable roof): eight Ionic columns with real volutes on a
    stepped ring, a balustrade between them, a gold-key entablature mitred round all four sides, a tiled pyramid roof with hip
    rolls, gold palmette acroteria at the corners and a gold finial. Sits on Tower_Chamber_6m (z = 16)."""
    ring_sweep(P, G.rect_prof(-0.12, 0.95, 0.0, 0.3), 4.0, 0.0, 'wall')
    ring_sweep(P, [(-0.16, 0.3), (0.95, 0.3), (0.95, 0.4), (-0.16, 0.4)][::-1], 4.0, 0.0, 'trim')
    P.box(-3.06, -3.06, -0.02, 3.06, 3.06, 0.4, 'floor')
    cp = 3.5
    H = 4.2
    cols = [(sx * cp, sy * cp) for sx in (-1, 0, 1) for sy in (-1, 0, 1) if (sx, sy) != (0, 0)]
    for x, y in cols:
        with P.at(move=(x, y, 0.4)):
            G.ionic_column(P, R=0.27, H=H)
        P.hull([(x + 0.32 * math.cos(a), y + 0.32 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0.4, 0.4 + H)])
    for k in range(4):
        with P.at(rz=k * math.pi / 2):
            for xa, xb in ((-cp + 0.38, -0.38), (0.38, cp - 0.38)):
                with P.at(move=((xa + xb) / 2, -cp, 0.4)):
                    E.balustrade(P, xb - xa, y=0.0, z0=0.0, post_ends=False)
            P.hull_box(-cp, -cp - 0.2, 0.4, cp, -cp + 0.2, 1.4)
    z = 0.4 + H
    a0 = 0.42
    ring_sweep(P, G.rect_prof(-a0, a0, z, z + 0.42), cp, 0.0, 'trim')
    ring_sweep(P, G.rect_prof(-a0 + 0.04, a0 - 0.04, z + 0.42, z + 0.95), cp, 0.0, 'wall')
    ring_sweep(P, G.rect_prof(-a0 - 0.012, -a0 + 0.06, z + 0.6, z + 0.66), cp, 0.0, 'gold')
    ring_sweep(P, [(-0.62, z + 0.95), (0.5, z + 0.95), (0.5, z + 1.3), (-0.74, z + 1.3), (-0.74, z + 1.2), (-0.68, z + 1.1)][::-1], cp, 0.0, 'trim')
    P.box(-cp + a0, -cp + a0, z + 0.4, cp - a0, cp - a0, z + 1.3, 'trim')
    for i in range(3):
        for j in range(3):
            x0, y0 = -2.6 + i * 1.8, -2.6 + j * 1.8
            P.box(x0 + 0.15, y0 + 0.15, z + 0.37, x0 + 1.45, y0 + 1.45, z + 0.4, 'gold')
    zt = pyramid_roof(P, cp + 0.88, z + 1.3, 0.42, back=0.12)
    for sx in (-1, 1):
        for sy in (-1, 1):
            ang = math.atan2(sy, sx) + math.pi / 2
            C.palmette(P, sx * (cp + 0.8), sy * (cp + 0.8), z + 1.36, size=0.42, rz=ang)
    P.hull_box(-cp - 0.6, -cp - 0.6, z, cp + 0.6, cp + 0.6, z + 1.3)
    P.hull([(sx * (cp + 0.88), sy * (cp + 0.88), z + 1.3) for sx in (-1, 1) for sy in (-1, 1)] + [(0, 0, zt)])
    P.hull_box(-4.1, -4.1, 0.0, 4.1, 4.1, 0.4)


@rp('SM_WM_Citadel_Bridge_Arch_16m', 'citadel')
def bridge(P):
    """Arched approach bridge, 16 m long, 6 m wide, deck at z = 0 (level with a gate threshold), one 14 m round arch springing at
    z = -8 between half-piers that run down to z = -14 (two bridges end to end make a full 2 m pier). Drafted masonry, voussoirs,
    a moulded string course, gold roundels, balustrades with a gold lamp on a post at mid-span."""
    hw = 3.0
    vb14 = G.course_list(14.0, plinth=(0.75,), course=0.78, top_band=0.0)
    vb = [float(v) - 14.0 for v in vb14]
    rows = G.joint_rows(vb14, -8.0, 8.0, random.Random(41), 1.3, 2.3)
    hm = G.drafted(vb14, rows, 41)
    rows_b = G.joint_rows(vb14, -8.0, 8.0, random.Random(43), 1.3, 2.3)
    hmb = G.drafted(vb14, rows_b, 43)
    arch = sdf_arch(0.0, 14.0, -15.0, -8.0)
    us = G.dense(-8.0, 8.0, 0.07, sorted({float(x) for r in rows for x in r}), fine=[(-7.3, 7.3, 0.05)])
    vs_ = G.dense(-14.0, 0.0, 0.07, list(vb), fine=[(-8.5, -0.9, 0.05)])
    sheet(P, us, vs_, lambda U, V: np.stack([U, -hw - hm(U, V + 14), V], -1), back=lambda U, V: np.stack([U, hw + hmb(U, V + 14), V], -1),
          sdf=arch, mat='wall', snap_iter=3)
    for sign, yf in ((-1, -hw - 0.02), (1, hw + 0.02)):
        C.voussoirs(P, 0.0, -8.0, 7.0, 7.7, yf, sign, n=25, depth=0.4, keystone=False)
        keystone_block(P, 0.0, -0.32, yf, sign, w=0.6, h=0.3)
    # string course under the deck edge, both sides
    prof = [(-hw + 0.05, -0.36), (-hw - 0.22, -0.36), (-hw - 0.26, -0.3), (-hw - 0.32, -0.18), (-hw - 0.32, -0.06), (-hw + 0.05, 0.0)]
    path = [(x, 0, 0) for x in np.linspace(-8, 8, 21)]
    P.sweep(prof, path, 'trim', up=(0, 0, 1))
    P.sweep([(-a, b) for a, b in prof][::-1], path, 'trim', up=(0, 0, 1))
    for x in (-6.6, 6.6):
        gold_disc(P, x, -hw - 0.06, -2.2, r=0.42, rays=16)
        with P.at(rz=math.pi):
            gold_disc(P, x, -hw - 0.06, -2.2, r=0.42, rays=16)
    for s in (-1, 1):
        for xa, xb in ((-8.0, -0.25), (0.25, 8.0)):
            with P.at(move=((xa + xb) / 2, s * (hw - 0.3), 0.0)):
                E.balustrade(P, xb - xa, y=0.0, z0=0.0, post_ends=False)
        P.box(-0.25, s * (hw - 0.3) - 0.25, 0.0, 0.25, s * (hw - 0.3) + 0.25, 1.15, 'wall', bevel=0.015)
        P.box(-0.3, s * (hw - 0.3) - 0.3, 1.15, 0.3, s * (hw - 0.3) + 0.3, 1.27, 'trim', bevel=0.015)
        flame_bowl(P, 0.0, s * (hw - 0.3), 1.27, s=0.55)
        P.hull_box(-8.0, s * (hw - 0.3) - 0.2, 0.0, 8.0, s * (hw - 0.3) + 0.2, 1.0)
    for sx in (-1, 1):
        P.hull_box(sx * 7.0, -hw, -14.0, sx * 8.0, hw, 0.0)
    P.hull_box(-8.0, -hw, -0.9, 8.0, hw, 0.0)
    seg = np.linspace(0.0, math.pi, 9)
    for a0, a1 in zip(seg[:-1], seg[1:]):
        pts = [(7.0 * math.cos(a), y, -8.0 + 7.0 * math.sin(a)) for a in (a0, a1) for y in (-hw, hw)]
        pts += [(7.0 * math.cos(a), y, 0.0) for a in (a0, a1) for y in (-hw, hw)]
        P.hull(pts)


@rp('SM_WM_Citadel_Banner_Gold', 'citadel')
def banner(P):
    """Standard for the walls and gates: an 8 m gold-capped pole on a marble foot, a crossbar and a 1.6 x 5 m swallow-tailed
    banner (fabric slot) stirring in the wind, a gold Greek-key border and a gold sun."""
    P.box(-0.35, -0.35, 0.0, 0.35, 0.35, 0.45, 'trim', bevel=0.02)
    P.lathe([(0.0, 0.45), (0.2, 0.45), (0.16, 0.6), (0.08, 0.7), (0.065, 8.0), (0.0, 8.0)], 'gold', seg=20)
    P.lathe([(0.0, 7.98), (0.14, 8.0), (0.16, 8.12), (0.1, 8.25), (0.03, 8.7), (0.0, 8.85)], 'gold', seg=20)
    P.tube([(-0.95, 0.0, 7.62), (0.95, 0.0, 7.62)], 0.045, 'gold', seg=10)
    for sx in (-1, 1):
        P.lathe([(0.0, 7.52), (0.06, 7.55), (0.08, 7.62), (0.06, 7.69), (0.0, 7.72)], 'gold', seg=14, cx=sx * 0.98, cy=0.0)
    wv = lambda U, V: 0.07 * np.sin(U * 3.2 + V * 1.4) * (0.3 + V / 5) + 0.04 * np.sin(V * 2.3)
    bottom = lambda U: 5.0 - 0.7 * (1 - np.abs(U) / 0.8)
    us = np.linspace(-0.8, 0.8, 48)
    vs_ = np.linspace(0.0, 5.0, 150)
    sd = lambda U, V: bottom(U) - V
    sheet(P, us, vs_, lambda U, V: np.stack([U, wv(U, V) - 0.012, 7.55 - V], -1), back=lambda U, V: np.stack([U, wv(U, V) + 0.012, 7.55 - V], -1), sdf=sd, mat='fabric')

    def border(U, V):
        e = np.minimum.reduce([0.8 - np.abs(U), V, bottom(U) - V])
        return np.minimum(0.12 - e, np.minimum(e - 0.04, bottom(U) - V))
    sheet(P, np.linspace(-0.8, 0.8, 96), np.linspace(0.0, 5.0, 300), lambda U, V: np.stack([U, wv(U, V) - 0.018, 7.55 - V], -1),
          back=lambda U, V: np.stack([U, wv(U, V) - 0.011, 7.55 - V], -1), sdf=border, mat='gold')
    vz = 2.0
    gold_disc(P, 0.0, float(wv(np.array(0.0), np.array(vz))) - 0.02, 7.55 - vz, r=0.42, rays=16)
    P.hull_box(-0.35, -0.35, 0.0, 0.35, 0.35, 8.0)
    P.hull_box(-0.85, -0.2, 2.5, 0.85, 0.2, 7.7)


# =================================================================== palace
@rp('SM_WM_Palace_Corner_In', 'palace')
def palace_corner_in(P):
    """Inner (re-entrant) corner of the palace, true mitre. Pivot = crossing of the wall centre lines; legs 4 m along -y and +x;
    outside faces +x and -y (a courtyard corner). Storey bands run into the corner; half pilasters at the free ends."""
    pts = [(0, -4), (0, 0), (4, 0)]
    legs = G.run_legs(pts, False, PL.T)
    for i, leg in enumerate(legs):
        PL.palace_leg(P, leg, 241 + 7 * i, parity=i)
    spans = [(0.5, 4.0 - PL.T / 2, (0.0, 0.5)), (PL.T / 2, 3.5, (3.5, 4.0))]
    for leg, (b0, b1, (p0, p1)) in zip(legs, spans):
        with P.at(**G.leg_frame(leg)):
            PL.storey_band(P, b0, b1)
            PL.pilaster(P, p0, p1, -PL.T / 2, 0.9, PL.HS - 0.38)
            PL.pilaster(P, p0, p1, -PL.T / 2, PL.HS + 0.4, PL.HP)
            P.box(p0, -PL.T / 2 - 0.14, PL.HS - 0.38, p1, -PL.T / 2 + 0.01, PL.HS + 0.4, 'trim')
            P.hull_box(0, -PL.T / 2 - 0.2, 0, leg['L'], PL.T / 2, PL.HP)


@rp('SM_WM_Palace_Cornice_Corner_In', 'palace')
def palace_cornice_in(P):
    """Mitred inner corner of the palace cornice; same pivot and legs as Palace_Corner_In."""
    pts = [(0, -4), (0, 0), (4, 0)]
    legs = G.run_legs(pts, False, PL.T)
    PL.cornice_run(P, pts, legs)
    P.hull_box(PL.T / 2 - 0.0, -PL.T / 2 - 0.76, 0, 4, PL.T / 2, 1.8)
    P.hull_box(-PL.T / 2, -4, 0, PL.T / 2 + 0.76, PL.T / 2, 1.8)


def console(P, x, y_wall, z_top, depth=1.3, drop=1.9, w=0.3):
    """Scrolled marble console (bracket) on a wall face at y_wall, projecting to -y, top at z_top. Gold eyes on its scrolls."""
    prof = [(0.0, 0.0), (-depth, 0.0), (-depth - 0.05, -0.15), (-depth + 0.08, -0.32), (-depth + 0.3, -0.5), (-depth * 0.55, -0.85),
            (-depth * 0.35, -1.25), (-0.18, -drop + 0.2), (0.0, -drop)]
    prof = [(y_wall + a, z_top + b) for a, b in prof]
    P.sweep([(-a, b) for a, b in subdiv(prof, 0.12)], [(xx, 0, 0) for xx in (x + w / 2, x - w / 2)], 'trim', up=(0, 0, 1))
    for sx in (-1, 1):
        for (yy, zz, rr) in ((y_wall - depth + 0.25, z_top - 0.32, 0.11), (y_wall - 0.25, z_top - drop + 0.35, 0.08)):
            P.push(rot=np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]]) if sx > 0 else np.array([[0, 0, -1], [-1, 0, 0], [0, 1, 0]]), move=(x + sx * w / 2, yy, zz))
            P.lathe([(0.0, 0.0), (rr, 0.0), (rr * 0.9, 0.025), (0.0, 0.035)], 'gold', seg=20)
            P.pop()


@rp('SM_WM_Palace_Wall_Balcony_8m', 'palace')
def palace_balcony(P):
    """Palace wall whose upper storey has a glazed door onto a balcony: a 3.6 x 1.4 m slab on two scrolled consoles, a
    balustrade round three sides, a pediment hood over the door; the ground floor keeps its hooded window."""
    holes = [dict(kind='rect', cx=0.0, w=1.8, vb=1.6, vt=4.4), dict(kind='rect', cx=0.0, w=2.0, vb=6.4, vt=10.4)]
    PL.wall_common(P, holes, 251)
    PL.window(P, 0.0, 1.8, 1.6, 4.4, -PL.T / 2 - 0.01, 'hood')
    PL.glazing(P, 0.0, 1.8, 1.6, 4.4)
    G.frame_rect(P, 0.0, 2.0, 6.4, 10.4, -PL.T / 2 - 0.01, -1, PL.ARCH_FRAME, ears=0.14)
    PL.mini_pediment(P, 0.0, 2.9, 10.67, -PL.T / 2 - 0.01)
    PL.glazing(P, 0.0, 2.0, 6.4, 10.4)
    y0 = -PL.T / 2
    P.box(-1.8, y0 - 1.4, 6.12, 1.8, y0 + 0.01, 6.4, 'floor', bevel=0.012)
    P.box(-1.86, y0 - 1.46, 5.96, 1.86, y0 + 0.01, 6.12, 'trim', bevel=0.02, segs=3)
    P.box(-1.865, y0 - 1.465, 6.02, 1.865, y0 - 1.0, 6.06, 'gold')
    for x in (-1.55, 1.55):
        console(P, x, y0, 5.96, depth=1.3, drop=1.6)
    with P.at(move=(0.0, y0 - 1.22, 6.4)):
        E.balustrade(P, 3.6, y=0.0, z0=0.0, post_ends=True)
    for sx in (-1, 1):
        with P.at(move=(sx * 1.63, y0 - 0.55, 6.4), rz=math.pi / 2):
            E.balustrade(P, 1.0, y=0.0, z0=0.0, post_ends=False)
    P.hull_box(-1.86, y0 - 1.46, 5.96, 1.86, y0, 6.4)
    P.hull_box(-1.86, y0 - 1.46, 6.4, 1.86, y0 - 1.0, 7.4)
    for sx in (-1, 1):
        P.hull_box(sx * 1.83 - 0.2, y0 - 1.46, 6.4, sx * 1.83 + 0.2, y0, 7.4)


@rp('SM_WM_Palace_Stoa_8m', 'palace')
def palace_stoa(P):
    """One 8 m bay of a courtyard stoa (peristyle walk): an Ionic column with real volutes on a two-step stylobate, a gold-key
    entablature, a coffered ceiling and a tiled lean-to roof falling from the wall (y = 5) to the eave over the column. Column on
    the pivot; repeat every 8 m along x with the back edge against a wall face."""
    st = [(-1.1, 0.22), (-0.7, 0.44)]
    prof = [(-1.1, 0.0)]
    zp = 0.0
    for yf, zt in st:
        prof += [(yf, zp), (yf, zt)]
        zp = zt
    prof += [(5.0, 0.44), (5.0, 0.0)]
    P.sweep([(-a, b) for a, b in subdiv(prof, 0.5)][::-1], [(x, 0, 0) for x in np.linspace(-4, 4, 9)], 'wall', up=(0, 0, 1))
    with P.at(move=(0, 0, 0.44)):
        G.ionic_column(P, R=0.4, H=6.0)
    z = 6.44
    PL.ionic_entablature(P, -4, 4, 0.0, z, depth=1.0)
    P.box(-4, 0.5, z + 0.66, 4, 5.0, z + 1.0, 'trim')
    for i in range(4):
        for j in range(2):
            x0, y0 = -4 + i * 2.0, 0.6 + j * 2.2
            P.box(x0 + 0.15, y0 + 0.15, z + 0.62, x0 + 1.85, y0 + 2.0, z + 0.66, 'gold')
    pitch = 0.3
    z_eave = z + 1.8
    us = G.dense(-4.0, 4.0, 0.035, [])
    vs_ = G.dense(0.0, 6.2, 0.04, list(np.arange(0.0, 6.2, 0.62)))
    sheet(P, us, vs_, lambda U, V: np.stack([U, -1.2 + V, z_eave + pitch * V + tile_h(U + 4, V)], -1),
          back=lambda U, V: np.stack([U, -1.2 + V, z_eave + pitch * V - 0.2 + 0 * U], -1), mat='trim')
    # back filler from ceiling to roof against the wall line
    gy = np.linspace(-0.6, 5.0, 12)
    gx = np.linspace(-4, 4, 9)
    sheet(P, gx, gy, lambda U, V: np.stack([U, V, z + 1.8 + pitch * (V + 1.2) - 0.21 + 0 * U], -1),
          back=lambda U, V: np.stack([U, V, z + 1.0 + 0 * U], -1), mat='wall')
    for k in range(14):
        x = -4 + (k + 0.5) * 8 / 14
        C.palmette(P, x, -1.23, z_eave + 0.05, size=0.17, thick=0.03)
    P.hull_box(-4, -1.1, 0, 4, 5.0, 0.44)
    P.hull([(0.42 * math.cos(a), 0.42 * math.sin(a), zz) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for zz in (0.44, z)])
    P.hull_box(-4.2, -0.9, z, 4.2, 5.0, z + 1.8)
    P.hull([(x, y, z + 1.8 + pitch * (y + 1.2)) for x in (-4, 4) for y in (-1.2, 5.0)] + [(x, y, z + 1.8) for x in (-4, 4) for y in (-1.2, 5.0)])


@rp('SM_WM_Palace_Roof_Terrace_8m', 'palace')
def palace_roof_terrace(P):
    """Flat roof terrace instead of the tiled roof: 8 m of paving across the full 16 m span (top at z = 0, sits on the cornices at
    z = 13.8), balustrades along both eaves on the cornice tops and a pedestal with a gold urn at mid-length on each side."""
    gx = G.dense(-4.0, 4.0, 0.1, [-4.0, -2.0, 0.0, 2.0, 4.0])
    gy = G.dense(-7.4, 7.4, 0.1, list(np.arange(-7.4, 7.41, 1.85)))
    joints_x = np.array([-2.0, 0.0, 2.0])
    joints_y = np.arange(-7.4, 7.41, 1.85)

    def h(U, V):
        du = np.min(np.abs(U[..., None] - joints_x), -1)
        dv = np.min(np.abs(V[..., None] - joints_y), -1)
        return -0.006 * np.clip(1 - np.minimum(du, dv) / 0.012, 0, 1)
    sheet(P, gx, gy, lambda U, V: np.stack([U, V, h(U, V)], -1), back=lambda U, V: np.stack([U, V, -0.6 + 0 * U], -1), mat='floor')
    for s in (-1, 1):
        for xa, xb in ((-4.0, -0.3), (0.3, 4.0)):
            with P.at(move=((xa + xb) / 2, s * 8.0, 0.0)):
                E.balustrade(P, xb - xa, y=0.0, z0=0.0, post_ends=False)
        P.box(-0.3, s * 8.0 - 0.3, 0.0, 0.3, s * 8.0 + 0.3, 1.1, 'wall', bevel=0.015)
        P.box(-0.36, s * 8.0 - 0.36, 1.1, 0.36, s * 8.0 + 0.36, 1.22, 'trim', bevel=0.015)
        P.box(-0.365, s * 8.0 - 0.365, 0.9, 0.365, s * 8.0 + 0.365, 0.94, 'gold')
        gold_urn(P, 0.0, s * 8.0, 1.22, s=1.1)
        P.hull_box(-4.0, s * 8.0 - 0.3, 0.0, 4.0, s * 8.0 + 0.3, 1.1)
    P.hull_box(-4.0, -7.4, -0.6, 4.0, 7.4, 0.0)


@rp('SM_WM_Palace_Approach_Stair_16m', 'palace')
def palace_approach(P):
    """Grand approach stair, 10 m wide, 12 steps rising 2.4 m (two stacked Olympus terraces) over 5.4 m, climbing +y to y = 0.
    Sloping cheek walls with a coping, great pedestals at the foot with gold Greek-key bands and gold fire bowls."""
    E.step_solid(P, 10.04, 12, 0.2, 0.45, y0=-5.4)
    for i in range(0, 12, 3):
        P.hull_box(-5.0, -5.4 + i * 0.45, 0, 5.0, -5.4 + (i + 3) * 0.45, (i + 3) * 0.2)
    sl = 2.4 / 5.4
    for sx in (-1, 1):
        x0, x1 = sx * 5.0, sx * 6.6
        body = [(-6.4, 0.0), (0.0, 0.0), (0.0, 3.0), (-6.4, 3.0 - sl * 6.4)]
        path = [(x, 0, 0) for x in np.linspace(min(x0, x1), max(x0, x1), 5)]
        P.sweep([(-a, b) for a, b in subdiv(body, 0.5)][::-1], path, 'wall', up=(0, 0, 1))
        cop = [(-6.5, 3.0 - sl * 6.5 - 0.05), (0.06, 3.0 + 0.03 - 0.05), (0.06, 3.22), (-6.5, 3.22 - sl * 6.56)]
        P.sweep([(-a, b) for a, b in subdiv(cop, 0.5)][::-1], [(x, 0, 0) for x in np.linspace(min(x0, x1) - 0.06, max(x0, x1) + 0.06, 5)], 'trim', up=(0, 0, 1))
        P.hull([(x, y, z) for x in (x0, x1) for y, z in ((-6.4, 0.0), (0.0, 0.0), (0.0, 3.2), (-6.4, 3.2 - sl * 6.4))])
        # pedestal at the foot
        cx, cy = sx * 5.8, -7.4
        loop = [(cx - 1.0, cy - 1.0, 0), (cx + 1.0, cy - 1.0, 0), (cx + 1.0, cy + 1.0, 0), (cx - 1.0, cy + 1.0, 0)]
        base = [(0.3, 0.0), (-0.2, 0.0), (-0.2, 0.25), (-0.14, 0.3), (-0.14, 0.4), (-0.05, 0.48), (0.0, 0.5), (0.3, 0.5)]
        crown = [(0.3, 1.9), (0.0, 1.9), (-0.06, 1.96), (-0.14, 2.08), (-0.22, 2.16), (-0.24, 2.3), (0.3, 2.3)]
        P.sweep(base, loop, 'trim', up=(0, 0, 1), miter=True, closed=True)
        P.sweep(crown, loop, 'trim', up=(0, 0, 1), miter=True, closed=True)
        for zz in np.linspace(0.45, 1.95, 4)[:-1]:
            P.box(cx - 0.92, cy - 0.92, zz, cx + 0.92, cy + 0.92, zz + 0.5, 'wall')
        for k in range(4):
            with P.at(move=(cx, cy, 0), rz=k * math.pi / 2):
                C.key_frieze(P, -0.92, 0.92, 1.42, 0.4, -0.92, -1, gold=True, proud=0.05)
        flame_bowl(P, cx, cy, 2.3, s=1.0)
        P.hull_box(cx - 1.25, cy - 1.25, 0, cx + 1.25, cy + 1.25, 2.3)


# =================================================================== interiors
@rp('SM_WM_OlyInt_Wall_Window_8m', 'olympus_int')
def int_window(P):
    """Hall wall with a tall window (2.4 m x 3 m) in an eared architrave with a hood and a gold-glazed grille."""
    hole = dict(kind='rect', cx=0.0, w=2.4, vb=1.3, vt=4.3)
    I.int_wall(P, [hole], 317)
    G.frame_rect(P, 0.0, 2.4, 1.3, 4.3, -I.TI / 2 - 0.01, -1, PL.ARCH_FRAME, ears=0.14)
    P.box(-1.9, -I.TI / 2 - 0.22, 4.42, 1.9, -I.TI / 2 + 0.01, 4.6, 'trim', bevel=0.02)
    P.box(-1.6, -I.TI / 2 - 0.2, 1.16, 1.6, -I.TI / 2 + 0.01, 1.3, 'trim', bevel=0.015)
    PL.glazing(P, 0.0, 2.4, 1.3, 4.3)
    for x in (-0.6, 0.6):
        P.box(x - 0.02, -0.04, 1.3, x + 0.02, 0.04, 4.3, 'gold')
    P.hull_box(-4, -I.TI / 2 - 0.36, 0, 4, I.TI / 2, I.HI)


@rp('SM_WM_OlyInt_Archway_8m', 'olympus_int')
def int_archway(P):
    """Hall wall opened by a 4 m wide round arch (4.6 m high) between two rooms: moulded archivolt with a gold bead on both faces,
    a keystone, plain jambs. Walk-through collision."""
    hole = dict(cx=0.0, w=4.0, vb=0.0, vs=2.6)
    I.int_wall(P, [hole], 331)
    for sign, yf in ((-1, -I.TI / 2 - 0.01), (1, I.TI / 2 + 0.005)):
        frame_opening(P, 0.0, 4.0, 0.0, 2.6, yf, sign, scale=0.8, gold=True)
    keystone_block(P, 0.0, 4.62, -I.TI / 2 - 0.01, -1, w=0.4, h=0.5)
    P.hull_box(-4, -I.TI / 2 - 0.36, 0, -2.0, I.TI / 2, I.HI)
    P.hull_box(2.0, -I.TI / 2 - 0.36, 0, 4, I.TI / 2, I.HI)
    P.hull_box(-2.0, -I.TI / 2 - 0.36, 4.6, 2.0, I.TI / 2, I.HI)
    for sx in (-1, 1):
        P.hull([(sx * 2.0, y, z) for y in (-I.TI / 2, I.TI / 2) for z in (2.6, I.HI)] + [(sx * 2.0 * math.cos(math.radians(50)), y, 2.6 + 2.0 * math.sin(math.radians(50))) for y in (-I.TI / 2, I.TI / 2)] + [(sx * 1.2, y, I.HI) for y in (-I.TI / 2, I.TI / 2)])


@rp('SM_WM_OlyInt_Ceiling_Oculus_8x8', 'olympus_int')
def ceiling_oculus(P):
    """Coffered ceiling 8 x 8 m (as Ceiling_Coffered_8x8) with a 4 m round oculus open to the sky in its middle: a moulded ring
    with a gold bead, gold stars round the rim. Underside at z = 0, 0.8 m thick."""
    pitch = 2.0
    pts = [-4 + pitch * k for k in range(5)]
    R = 2.0
    us = G.dense(-4, 4, 0.03, pts)

    def depth(U, V):
        cu = (U + 4) % pitch - pitch / 2
        cv = (V + 4) % pitch - pitch / 2
        dd = np.minimum(pitch / 2 - np.abs(cu), pitch / 2 - np.abs(cv))
        cut = smooth(R + 0.3, R + 0.5, np.hypot(U, V))
        s = 0.16 * smooth(0.16, 0.2, dd) + 0.12 * smooth(0.3, 0.34, dd) + 0.1 * smooth(0.44, 0.48, dd)
        return 0.025 * smooth(0.0, 0.03, dd) * (1 - smooth(0.06, 0.09, dd)) + s * cut
    sheet(P, us, us, lambda U, V: np.stack([U, V, depth(U, V)], -1), back=lambda U, V: np.stack([U, V, 0.8 + 0 * U], -1),
          sdf=lambda U, V: np.hypot(U, V) - R, mat='trim', snap_iter=3)
    for i in range(4):
        for j in range(4):
            cx, cy = -4 + pitch * (i + 0.5), -4 + pitch * (j + 0.5)
            if math.hypot(cx, cy) < R + 1.0:
                continue
            star = lambda T, Z, Rr, *a: Rr * (0.55 + 0.45 * np.abs(np.cos(T * 4)) ** 3)
            P.lathe([(0.0, 0.38), (0.36, 0.38), (0.3, 0.36), (0.0, 0.33)], 'gold', seg=64, cx=cx, cy=cy, rfn=star)
    P.lathe([(R - 0.01, -0.12), (R + 0.42, -0.12), (R + 0.46, -0.06), (R + 0.42, 0.0), (R - 0.01, 0.02)], 'trim', seg=128, loop=True)
    P.lathe([(R + 0.18, -0.13), (R + 0.26, -0.13), (R + 0.26, -0.11), (R + 0.18, -0.11)], 'gold', seg=128, loop=True)
    for k in range(16):
        a = 2 * math.pi * k / 16
        star = lambda T, Z, Rr, *a_: Rr * (0.5 + 0.5 * np.abs(np.cos(T * 2.5)) ** 4)
        P.lathe([(0.0, -0.005), (0.16, -0.005), (0.13, 0.0), (0.0, 0.0)], 'gold', seg=40, cx=(R + 0.75) * math.cos(a), cy=(R + 0.75) * math.sin(a), rfn=star)
    for k in range(8):
        a = 2 * math.pi * k / 8
        P.hull([(r * math.cos(b), r * math.sin(b), z) for r in (R, 5.6) for b in (a, a + math.pi / 4) for z in (0, 0.8)])


@rp('SM_WM_OlyInt_Pool_8x8', 'olympus_int')
def pool(P):
    """Sunken pool (impluvium) in an 8 x 8 m floor: a 5 x 5 m basin 0.9 m deep with water (glass slot) at z = -0.2, a moulded
    coping mitred round the rim with a gold fillet, two steps down on the -y side, a dark Greek-key border on the basin floor and a
    gold fountain jet in the middle. Floor top at z = 0."""
    hs, ph, dz = 4.0, 2.5, 0.9
    joints = [-4.0, -2.0, 0.0, 2.0, 4.0]
    us = G.dense(-hs, hs, 0.08, joints)

    def h(U, V):
        du = np.min(np.abs(U[..., None] - np.array(joints)), -1)
        dv = np.min(np.abs(V[..., None] - np.array(joints)), -1)
        return -0.006 * np.clip(1 - np.minimum(du, dv) / 0.01, 0, 1)
    sheet(P, us, us, lambda U, V: np.stack([U, V, h(U, V)], -1), back=lambda U, V: np.stack([U, V, -dz - 0.3 + 0 * U], -1),
          sdf=lambda U, V: np.maximum(np.abs(U) - ph, np.abs(V) - ph), mat='floor', snap_iter=3)
    g = np.linspace(-ph + 0.002, ph - 0.002, 41)
    sheet(P, g, g, lambda U, V: np.stack([U, V, -dz + 0 * U], -1), back=lambda U, V: np.stack([U, V, -dz - 0.25 + 0 * U], -1), mat='floor')
    cell = 0.4 / 7
    for k in range(4):
        with P.at(rz=k * math.pi / 2):
            x0, x1 = -ph + 0.5, ph - 0.5
            us_ = G.dense(x0, x1, cell / 4, [])
            vs_ = G.dense(-ph + 0.15, -ph + 0.55, cell / 4, [])
            kx = x0 + ((x1 - x0) % (6 * cell)) / 2
            sheet(P, us_, vs_, lambda U, V: np.stack([U, V, -dz + 0.003 + 0 * U], -1), back=lambda U, V: np.stack([U, V, -dz - 0.01 + 0 * U], -1),
                  sdf=lambda U, V: G.key_mask(U, V, kx, -ph + 0.15, cell) - 0.5, mat='inlay')
    cop = [(0.06, 0.0), (0.06, 0.1), (0.02, 0.14), (-0.36, 0.14), (-0.4, 0.1), (-0.4, 0.0)]
    ring_sweep(P, cop, ph, 0.0, 'trim')
    ring_sweep(P, [(-0.41, 0.06), (-0.41, 0.09), (-0.39, 0.09), (-0.39, 0.06)], ph, 0.0, 'gold')
    for i, (y1, z1) in enumerate(((-1.7, -0.6), (-2.1, -0.3))):
        gx = np.linspace(-1.2, 1.2, 9)
        gy = np.linspace(-ph + 0.001, y1, 4)
        sheet(P, gx, gy, lambda U, V: np.stack([U, V, z1 + 0 * U], -1), back=lambda U, V: np.stack([U, V, -dz - 0.001 + 0 * U], -1), mat='wall')
    P.box(-ph + 0.003, -ph + 0.003, -0.215, ph - 0.003, ph - 0.003, -0.2, 'glass')
    P.lathe([(0.0, -dz), (0.4, -dz), (0.4, -dz + 0.12), (0.28, -dz + 0.2), (0.22, -0.3), (0.3, -0.12), (0.55, 0.05), (0.58, 0.12),
             (0.5, 0.12), (0.0, 0.05)], 'trim', seg=48)
    P.lathe([(0.55, 0.06), (0.6, 0.06), (0.6, 0.12), (0.55, 0.12)], 'gold', seg=48, loop=True)
    P.lathe([(0.0, 0.05), (0.08, 0.05), (0.06, 0.3), (0.0, 0.36)], 'gold', seg=16)
    P.lathe([(0.0, 0.3), (0.06, 0.4), (0.03, 0.9), (0.0, 1.1)], 'glass', seg=12)
    for x0, y0, x1, y1 in ((-hs, -hs, hs, -ph), (-hs, ph, hs, hs), (-hs, -ph, -ph, ph), (ph, -ph, hs, ph)):
        P.hull_box(x0, y0, -0.4, x1, y1, 0.0)
    P.hull_box(-ph, -ph, -dz - 0.25, ph, ph, -dz)
    P.hull_box(-1.2, -ph, -dz, 1.2, -1.7, -0.6)


@rp('SM_WM_OlyInt_Throne_Canopy', 'olympus_int')
def canopy(P):
    """Baldachin for the throne dais: four 5 m Ionic columns at the corners of a 5.4 m square (outside Throne_Olympian's dais), a
    gold-key entablature mitred round all sides, a sagging purple cloth ceiling, scalloped valances with gold fringe, a stepped
    marble crown with gold palmettes and a gold sun finial."""
    cp = 2.7
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * cp, sy * cp
            P.box(x - 0.38, y - 0.38, 0.0, x + 0.38, y + 0.38, 0.3, 'trim', bevel=0.02)
            with P.at(move=(x, y, 0.3)):
                G.ionic_column(P, R=0.26, H=5.0)
            P.hull([(x + 0.38 * math.cos(a), y + 0.38 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0, 5.3)])
    z = 5.3
    ring_sweep(P, G.rect_prof(-0.38, 0.38, z, z + 0.4), cp, 0.0, 'trim')
    ring_sweep(P, G.rect_prof(-0.34, 0.34, z + 0.4, z + 0.9), cp, 0.0, 'wall')
    for k in range(4):
        with P.at(rz=k * math.pi / 2):
            C.key_frieze(P, -cp + 0.1, cp - 0.1, z + 0.44, 0.42, -cp - 0.34, -1, gold=True, proud=0.03)
    ring_sweep(P, [(-0.55, z + 0.9), (0.45, z + 0.9), (0.45, z + 1.08), (-0.62, z + 1.14), (-0.64, z + 1.22), (-0.55, z + 1.22)][::-1], cp, 0.0, 'trim')
    # stepped crown
    for i, (r, z0, z1) in enumerate(((cp + 0.2, z + 1.22, z + 1.5), (cp - 0.3, z + 1.5, z + 1.78), (cp - 0.8, z + 1.78, z + 2.06))):
        P.box(-r, -r, z0, r, r, z1, 'wall' if i % 2 == 0 else 'trim', bevel=0.02)
        P.box(-r - 0.005, -r - 0.005, z1 - 0.08, r + 0.005, r + 0.005, z1 - 0.05, 'gold')
    P.lathe([(0.0, z + 2.06), (0.5, z + 2.06), (0.42, z + 2.2), (0.2, z + 2.3), (0.12, z + 2.6), (0.0, z + 2.65)], 'gold', seg=32)
    gold_disc(P, 0.0, -0.03, z + 3.05, r=0.45, rays=16)
    with P.at(rz=math.pi):
        gold_disc(P, 0.0, -0.03, z + 3.05, r=0.45, rays=16)
    for sx in (-1, 1):
        for sy in (-1, 1):
            C.palmette(P, sx * (cp + 0.05), sy * (cp + 0.05), z + 1.5, size=0.38, rz=math.atan2(sy, sx) + math.pi / 2)
    # cloth ceiling sagging inside the ring
    ci = cp - 0.36
    g = np.linspace(-ci, ci, 50)
    sag = lambda U, V: 0.45 * (1 - (U / ci) ** 2) * (1 - (V / ci) ** 2) + 0.03 * np.sin(np.hypot(U, V) * 6) * (1 - (U / ci) ** 2) * (1 - (V / ci) ** 2)
    sheet(P, g, g, lambda U, V: np.stack([U, V, z - 0.02 + 0.0 * U + (0.0 - sag(U, V)) + 0.4], -1), back=lambda U, V: np.stack([U, V, z + 0.4 + 0.0 * U - sag(U, V) + 0.02], -1), mat='fabric')
    # scalloped valances hanging outside the entablature
    for k in range(4):
        with P.at(rz=k * math.pi / 2):
            L = cp + 0.42
            us = np.linspace(-L, L, 160)
            vs_ = np.linspace(0.0, 0.75, 30)
            edge = lambda U: 0.48 + 0.22 * np.abs(np.cos(np.pi * U / (2 * L / 7)))
            fold = lambda U, V: 0.025 * np.sin(U * 9.0) * V
            sheet(P, us, vs_, lambda U, V: np.stack([U, -cp - 0.4 - fold(U, V), z + 0.4 - V], -1),
                  back=lambda U, V: np.stack([U, -cp - 0.385 - fold(U, V), z + 0.4 - V], -1), sdf=lambda U, V: edge(U) - V, mat='fabric')
            fr = [(u, -cp - 0.41 - float(fold(np.array(u), np.array(edge(np.array(u))))), z + 0.4 - float(edge(np.array(u))) + 0.01) for u in np.linspace(-L + 0.02, L - 0.02, 120)]
            P.tube(fr, 0.018, 'gold', seg=6)
    P.hull_box(-cp - 0.6, -cp - 0.6, z, cp + 0.6, cp + 0.6, z + 2.1)


@rp('SM_WM_OlyInt_Balcony_Overlook', 'olympus_int')
def overlook(P):
    """Half-round balcony that juts 2 m out from a gallery front (Gallery_Deck_8x4 or the two-tier colonnade) at deck level:
    top at z = 0, attach its straight back edge (y = 0) to the gallery edge. A moulded corbel tapering to a gold pendant carries it;
    a curved balustrade with newels at the ends."""
    R = 2.0
    a0, a1 = math.pi, 2 * math.pi
    P.lathe([(0.0, -0.4), (R - 0.05, -0.4), (R + 0.06, -0.34), (R + 0.08, -0.22), (R + 0.02, -0.12), (R, 0.0), (0.0, 0.0)], 'floor', seg=64, theta0=a0, theta1=a1)
    P.lathe([(R + 0.075, -0.3), (R + 0.09, -0.3), (R + 0.09, -0.25), (R + 0.075, -0.25)], 'gold', seg=64, theta0=a0, theta1=a1, loop=True)
    corb = [(0.0, -2.6), (0.05, -2.6), (0.14, -2.45), (0.3, -2.25), (0.5, -2.1), (0.7, -1.9), (1.0, -1.55), (1.35, -1.2), (1.7, -0.8), (1.9, -0.55),
            (1.95, -0.4), (0.0, -0.4)]
    P.lathe(corb, 'trim', seg=64, theta0=a0, theta1=a1)
    for zz, rr in ((-0.8, 1.7), (-1.55, 1.0)):
        P.lathe([(rr + 0.0, zz - 0.03), (rr + 0.02, zz - 0.03), (rr + 0.02, zz + 0.03), (rr + 0.0, zz + 0.03)], 'gold', seg=64, theta0=a0, theta1=a1, loop=True)
    P.lathe([(0.0, -3.1), (0.06, -3.05), (0.13, -2.85), (0.1, -2.68), (0.04, -2.6), (0.0, -2.6)], 'gold', seg=24, cx=0.0, cy=-0.0)
    rb = R - 0.2
    n = int((a1 - a0) * rb / 0.23)
    for k in range(n):
        a = a0 + (k + 0.5) * (a1 - a0) / n
        E.baluster(P, rb * math.cos(a), rb * math.sin(a), 0.18, height=0.64)
    P.lathe([(rb - 0.17, 0.0), (rb + 0.17, 0.0), (rb + 0.17, 0.18), (rb - 0.17, 0.18)], 'wall', seg=64, theta0=a0, theta1=a1, loop=True)
    P.lathe([(rb - 0.2, 0.82), (rb + 0.2, 0.82), (rb + 0.2, 1.0), (rb - 0.2, 1.0)], 'trim', seg=64, theta0=a0, theta1=a1, loop=True)
    for sx in (-1, 1):
        E.newel(P, sx * rb, -0.02, 0.0, 1.2)
    P.hull([(R * math.cos(a), R * math.sin(a), z) for a in np.linspace(a0, a1, 9) for z in (-0.4, 0.0)])
    P.hull([(1.9 * math.cos(a), 1.9 * math.sin(a), -0.4) for a in np.linspace(a0, a1, 7)] + [(0, -0.05, -2.6)])
    for b0, b1 in ((a0, a0 + math.pi / 3), (a0 + math.pi / 3, a0 + 2 * math.pi / 3), (a0 + 2 * math.pi / 3, a1)):
        P.hull([(r * math.cos(b), r * math.sin(b), z) for r in (rb - 0.2, rb + 0.2) for b in (b0, b1) for z in (0.0, 1.0)])


@rp('SM_WM_OlyInt_Stairs_Cantilever_6m', 'olympus_int')
def cantilever(P):
    """Floating stair: 30 marble treads (1.8 m wide) that cantilever out of a wall with nothing beneath them, rising 6 m along the
    wall (+x) over 10.5 m, gold rods from each tread to a gold hand rail on the open side. The wall plane is y = 0 (the treads run
    0.3 m into it); set it against a hall wall's room face."""
    n, rise, tread, w = 30, 0.2, 0.35, 1.8
    for i in range(n):
        z = (i + 1) * rise
        x0, x1 = i * tread - 0.02, (i + 1) * tread
        P.box(x0, -w, z - 0.16, x1, 0.3, z, 'floor', bevel=0.012)
        P.box(x0 - 0.002, -w - 0.003, z - 0.12, x1 + 0.002, -w + 0.06, z - 0.1, 'gold')
        xr = x0 + tread / 2
        P.tube([(xr, -w + 0.1, z), (xr, -w + 0.1, z + 0.95)], 0.016, 'gold', seg=8)
        P.lathe([(0.0, z), (0.04, z), (0.03, z + 0.03), (0.0, z + 0.04)], 'gold', seg=12, cx=xr, cy=-w + 0.1)
    rail = [(-0.1, -w + 0.1, 0.95 + 0.0), (n * tread, -w + 0.1, n * rise + 0.95), (n * tread + 0.6, -w + 0.1, n * rise + 0.95)]
    P.tube(rail, 0.04, 'gold', seg=12)
    P.lathe([(0.0, 0.0), (0.2, 0.0), (0.2, 0.15), (0.12, 0.25), (0.1, 1.0), (0.16, 1.08), (0.0, 1.14)], 'trim', seg=24, cx=-0.15, cy=-w + 0.1)
    P.lathe([(0.0, 1.1), (0.1, 1.12), (0.12, 1.2), (0.0, 1.32)], 'gold', seg=20, cx=-0.15, cy=-w + 0.1)
    for i in range(0, n, 5):
        P.hull([(x, y, z) for x in (i * tread, (i + 5) * tread) for y in (-w, 0.0) for z in ((i + 1) * rise - 0.16, (i + 5) * rise)])


@rp('SM_WM_OlyInt_Table_Banquet_6m', 'olympus_int')
def banquet(P):
    """Banquet table 6 x 1.4 m, top at 0.82 m: a moulded marble slab with a gold edge band on three carved trestles (waisted
    slabs with a palmette relief and gold lion-paw feet)."""
    P.box(-3.0, -0.7, 0.74, 3.0, 0.7, 0.82, 'trim', bevel=0.02, segs=3)
    P.box(-2.95, -0.65, 0.66, 2.95, 0.65, 0.74, 'wall', bevel=0.01)
    for sy in (-1, 1):
        P.box(-2.955, sy * 0.655 - 0.004, 0.69, 2.955, sy * 0.655 + 0.004, 0.71, 'gold')
    for sx in (-1, 1):
        P.box(sx * 2.955 - 0.004, -0.655, 0.69, sx * 2.955 + 0.004, 0.655, 0.71, 'gold')
    for x in (-2.2, 0.0, 2.2):
        us = np.linspace(-0.6, 0.6, 60)
        vs_ = np.linspace(0.1, 0.66, 40)
        half = lambda V: 0.3 + 0.28 * ((V - 0.38) / 0.28) ** 2

        def relief(U, V):
            r = np.hypot(U, (V - 0.3) * 1.2)
            th = np.arctan2(V - 0.3, U)
            return 0.012 * np.abs(np.cos(th * 4.5)) ** 2 * (1 - smooth(0.12, 0.2, r)) * (V > 0.28)
        with P.at(move=(x, 0, 0), rz=math.pi / 2):
            sheet(P, us, vs_, lambda U, V: np.stack([U, -0.07 - relief(U, V), V], -1), back=lambda U, V: np.stack([U, 0.07 + relief(U, V), V], -1),
                  sdf=lambda U, V: half(V) - np.abs(U), mat='trim', snap_iter=3)
        P.box(x - 0.12, -0.55, 0.0, x + 0.12, 0.55, 0.1, 'trim', bevel=0.02)
        for sy in (-1, 1):
            P.lathe([(0.0, 0.0), (0.1, 0.0), (0.11, 0.03), (0.08, 0.08), (0.05, 0.1), (0.0, 0.11)], 'gold', seg=20, cx=x, cy=sy * 0.5)
        P.hull_box(x - 0.12, -0.55, 0.0, x + 0.12, 0.55, 0.66)
    P.hull_box(-3.0, -0.7, 0.66, 3.0, 0.7, 0.82)


@rp('SM_WM_OlyInt_Drape_Swag_8m', 'olympus_int')
def drape(P):
    """Purple drape for one 8 m bay, hung from a gold rod at z = 5: a looped swag sagging 1.3 m in the middle with soft pleats,
    two tails falling to z = 1.4 at the ends, gold tassels. Hang it between two columns (or the colonnade) 8 m apart."""
    zt = 5.0
    P.tube([(-4.0, 0.0, zt + 0.06), (4.0, 0.0, zt + 0.06)], 0.035, 'gold', seg=10)
    L = 3.55
    us = np.linspace(-L, L, 180)
    vs_ = np.linspace(0.0, 1.0, 40)
    drop = lambda U: 0.25 + 1.05 * (1 - (U / L) ** 2)
    belly = lambda U, V: -0.22 * np.sin(np.pi * V) * (1 - (U / L) ** 2) - 0.04
    pleat = lambda U, V: 0.035 * np.sin(V * drop(U) * 11 + 0.0) * (1 - (U / L) ** 2)
    pos = lambda U, V, off: np.stack([U, belly(U, V) + off, zt - V * drop(U) + pleat(U, V)], -1)
    sheet(P, us, vs_, lambda U, V: pos(U, V, -0.012), back=lambda U, V: pos(U, V, 0.012), mat='fabric')
    for sx in (-1, 1):
        ut = np.linspace(-0.35, 0.35, 40)
        vt = np.linspace(0.0, 3.6, 120)
        cut = lambda U, V: (3.6 - 0.5 * (U * sx + 0.35) / 0.7) - V
        fold = lambda U, V: 0.06 * np.sin(U * 26) * (0.35 + V / 3.6)
        tp = lambda U, V, off: np.stack([sx * 3.75 + U, fold(U, V) + off - 0.02, zt - V], -1)
        sheet(P, ut, vt, lambda U, V: tp(U, V, -0.012), back=lambda U, V: tp(U, V, 0.012), sdf=cut, mat='fabric', snap_iter=3)
        bx = sx * 3.75 + (-0.33 if sx > 0 else 0.33)
        P.lathe([(0.0, zt - 3.55), (0.05, zt - 3.58), (0.06, zt - 3.65), (0.1, zt - 3.95), (0.0, zt - 3.97)], 'gold', seg=16, cx=bx, cy=-0.02)
        P.lathe([(0.0, zt - 0.05), (0.09, zt - 0.02), (0.11, zt + 0.06), (0.09, zt + 0.14), (0.0, zt + 0.17)], 'gold', seg=20, cx=sx * 3.98, cy=0.0)
    P.lathe([(0.0, zt - 1.3), (0.05, zt - 1.33), (0.06, zt - 1.4), (0.1, zt - 1.7), (0.0, zt - 1.72)], 'gold', seg=16, cx=0.0, cy=-0.04)
    P.hull_box(-4.0, -0.1, zt - 0.05, 4.0, 0.1, zt + 0.15)
