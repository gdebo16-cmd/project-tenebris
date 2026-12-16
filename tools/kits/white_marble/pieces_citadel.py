"""Olympus citadel (acropolis castle): Greek fortification in white marble.

Grid: 8 m bay. Curtain wall 3 m thick, wall-walk at z = 10, crenellated parapet on the outside (-y), merlons with small gabled caps.
Square towers 8 x 8 m, centred on the wall line (they stand 2.5 m proud of the wall on both sides):
  Tower_Base_10m (z 0 - 10) + Tower_Chamber_6m (z 10 - 16, doors onto both wall-walks) + Tower_Roof_Gable or Tower_Top_Battlement.
Corners are true mitres (Wall_Corner_Out / Wall_Corner_In): pivot at the crossing of the two wall centre lines, legs 4 m long, so
the next 8 m wall sits 8 m from the pivot. Masonry: drafted-margin, pillow-faced isodomic courses (Greek fortification style).
"""
import math
import random
import numpy as np
from lib import *
from walls import sdf_arch, frame_opening, keystone_block
import greek as G
import pieces_ext as E

REG = []


def cp(name, group='citadel'):
    def deco(fn):
        REG.append((name, group, fn))
        return fn
    return deco


T_W, H_W = 3.0, 10.0
CORNICE = [(-1.5, 9.3), (-1.5, 9.38), (-1.58, 9.42), (-1.6, 9.55), (-1.68, 9.6), (-1.74, 9.72), (-1.84, 9.78), (-1.95, 9.86), (-1.97, 9.94),
           (-1.92, 10.0), (-1.2, 10.0), (-1.2, 9.3)]
GOLD_FILLET = [(-1.61, 9.57), (-1.69, 9.57), (-1.69, 9.62), (-1.61, 9.62)]


def plinth_h(V):
    return np.interp(V, [0, 0.56, 0.6, 0.64, 1.16, 1.2, 1.24], [0.3, 0.3, 0.27, 0.16, 0.16, 0.13, 0.0])


def fort_leg(P, leg, t, height, seed, holes=(), plinth=True, top_band=0.7, parity=0, course=0.78, back_smooth=True, vfine_all=(), smooth_front=False, plinth_fn=None, lens=(1.3, 2.3)):
    u0, u1 = -leg['fs'], leg['L'] + leg['fe']
    vb = G.course_list(height, plinth=(0.6, 1.2) if plinth else (0.75,), course=course, top_band=top_band)
    rng = random.Random(seed)
    rows = G.joint_rows(vb, u0, u1, rng, lens[0], lens[1], quoin_start=leg['ms'] and leg['ts'] > 0, quoin_end=leg['me'] and leg['te'] > 0, parity=parity)
    hm = G.drafted(vb, rows, seed, groove_ends=(not leg['ms'], not leg['me']), smooth_face=smooth_front, depth=0.01 if smooth_front else 0.016, gw=0.012 if smooth_front else 0.02)
    b0, b1 = -leg['bs'], leg['L'] + leg['be']
    rows_b = G.joint_rows(vb, b0, b1, random.Random(seed + 7), 1.2, 2.0)
    hmb = G.drafted(vb, rows_b, seed + 3, smooth_face=back_smooth, depth=0.008, gw=0.012, groove_ends=(not leg['ms'], not leg['me']))
    pl = plinth_fn if plinth_fn else (plinth_h if plinth else (lambda V: 0.0 * V))
    hf = lambda U, V: hm(U, V) + pl(V)
    sd = None
    fine_u, fine_v = [], []
    if holes:
        fns = [sdf_arch(h['cx'], h['w'], h['vb'], h['vs']) if h.get('kind', 'arch') == 'arch' else G.sdf_rect(h['cx'], h['w'], h['vb'], h['vt']) for h in holes]
        sd = lambda U, V: np.minimum.reduce([f(U, V) for f in fns])
        for h in holes:
            top = h['vs'] + h['w'] / 2 if h.get('kind', 'arch') == 'arch' else h['vt']
            fine_u.append((h['cx'] - h['w'] / 2 - 0.12, h['cx'] + h['w'] / 2 + 0.12, 0.03))
            fine_v.append((h['vb'], top + 0.12, 0.03))
    us = G.dense(u0, u1, 0.075, sorted({float(x) for r in rows for x in r}), fine=fine_u)
    vs = G.dense(0.0, height, 0.075, list(vb), fine=list(vfine_all) + ([(0.0, 1.3, 0.03)] if plinth else []))
    G.leg_sheet(P, leg, t, height, hf, hb=lambda U, V: hmb(U, V), sdf=sd, us=us, vs=vs)
    return vb


def vfine_of(holes):
    out = []
    for h in holes:
        top = h['vs'] + h['w'] / 2 if h.get('kind', 'arch') == 'arch' else h['vt']
        out.append((h['vb'], top + 0.12, 0.03))
    return out


def merlons(P, leg, t, z0, zh=1.55, width=1.3, depth=0.65, side=-1, corner_block=True):
    """Merlons along one leg on the outside (side = -1) edge, each with a small gabled cap."""
    L = leg['L']
    lo = -leg['fs'] if side < 0 else -leg['bs']
    hi = L + (leg['fe'] if side < 0 else leg['be'])
    conv_end = (leg['te'] > 0) if side < 0 else (leg['te'] < 0)
    y0, y1 = (-t / 2, -t / 2 + depth) if side < 0 else (t / 2 - depth, t / 2)
    blk_lo = hi - 1.3 if conv_end else hi
    conv_start = (leg['ts'] > 0) if side < 0 else (leg['ts'] < 0)
    lo = lo + 1.3 if conv_start else lo
    with P.at(**G.leg_frame(leg)):
        cs = [1.0 + 2 * k for k in range(int(L / 2) + 2)]
        for c in cs:
            a, b = c - width / 2, c + width / 2
            if a < lo + 0.3 or b > blk_lo - 0.3:
                continue
            merlon_box(P, a, b, y0, y1, z0, zh)
        if conv_end and corner_block:
            merlon_box(P, hi - 1.3, hi, y0, y0 + 1.3 if side < 0 else y1, z0, zh, square=True)


def merlon_box(P, a, b, y0, y1, z0, zh, square=False):
    P.box(a, y0, z0, b, y1, z0 + zh, 'wall', bevel=0.02)
    # gabled cap: a low triangular prism along the merlon, its ridge running along the wall
    yc = (y0 + y1) / 2
    hw = (y1 - y0) / 2 + 0.05
    prof = [(-hw, 0.0), (hw, 0.0), (hw, 0.06), (0.0, 0.3), (-hw, 0.06)]
    if square:
        P.box(a - 0.04, y0 - 0.04, z0 + zh, b + 0.04, y1 + 0.04, z0 + zh + 0.08, 'trim', bevel=0.015)
        P.lathe([(0.0, z0 + zh + 0.08), ((b - a) * 0.72, z0 + zh + 0.08), (0.0, z0 + zh + 0.5)], 'trim', seg=4, cx=(a + b) / 2, cy=yc, theta0=math.pi / 4)
        return
    P.sweep([(p[0], p[1]) for p in prof][::-1], [(a - 0.04, yc, z0 + zh), (b + 0.04, yc, z0 + zh)], 'trim', up=(0, 0, 1))


def fort_top(P, pts, closed, legs, t=T_W, z=H_W, inner=True, outer=True):
    """Cornice, gold fillet, outer parapet with merlons and an inner low parapet along a run (all mitred)."""
    h = t / 2
    G.sweep_run(P, [(a + 1.5 - h, b - z + H_W - 0.0) if False else (a + 1.5 - h, b - H_W + z) for a, b in CORNICE], pts, closed, 0.0, 'trim')
    G.sweep_run(P, [(a + 1.5 - h, b - H_W + z) for a, b in GOLD_FILLET], pts, closed, 0.0, 'gold')
    if outer:
        G.sweep_run(P, G.rect_prof(-h - 0.04, -h + 0.68, 0.0, 1.35), pts, closed, z, 'wall')
        G.sweep_run(P, [(-h - 0.12, 1.35), (-h + 0.76, 1.35), (-h + 0.76, 1.43), (-h + 0.7, 1.5), (-h - 0.06, 1.5), (-h - 0.12, 1.43)][::-1], pts, closed, z, 'trim')
        for leg in legs:
            merlons(P, leg, t, z + 1.5)
    if inner:
        G.sweep_run(P, G.rect_prof(h - 0.4, h, 0.0, 1.0), pts, closed, z, 'wall')
        G.sweep_run(P, [(h - 0.46, 1.0), (h + 0.05, 1.0), (h + 0.05, 1.07), (h - 0.0, 1.12), (h - 0.42, 1.12), (h - 0.46, 1.07)][::-1], pts, closed, z, 'trim')


def fort_hulls(P, legs, t, height, extra_top=3.0):
    for leg in legs:
        with P.at(**G.leg_frame(leg)):
            u0, u1 = min(-leg['fs'], -leg['bs']), leg['L'] + max(leg['fe'], leg['be'])
            P.hull_box(max(u0, 0) if leg['ms'] else u0, -t / 2 - 0.3, 0, u1 if not leg['me'] else leg['L'], t / 2, height)
            P.hull_box(max(u0, 0) if leg['ms'] else u0, -t / 2, height, u1 if not leg['me'] else leg['L'], -t / 2 + 0.7, height + extra_top)
    for leg in legs:
        if leg['me']:
            b = leg['b']
            P.hull_box(b[0] - t / 2, b[1] - t / 2, 0, b[0] + t / 2, b[1] + t / 2, height)


def fort_run(P, pts, closed=False, seed=5, holes_by_leg=None, height=H_W, t=T_W, top=True, inner=True):
    legs = G.run_legs(pts, closed, t)
    vf = vfine_of([h for hl in (holes_by_leg or {}).values() for h in hl])
    for i, leg in enumerate(legs):
        hl = (holes_by_leg or {}).get(i, ())
        fort_leg(P, leg, t, height, seed + 11 * i, holes=hl, parity=i, vfine_all=vf)
    if top:
        fort_top(P, pts, closed, legs, t, height, inner=inner)
    fort_hulls(P, legs, t, height)
    return legs


# ------------------------------------------------------------------ curtain walls
@cp('SM_WM_Citadel_Wall_8m')
def wall8(P):
    """Curtain wall 8 m long, 10 m to the wall-walk, 3 m thick. Merlons on the outside (-y), low parapet inside. Pivot: middle of its foot."""
    fort_run(P, [(-4, 0), (4, 0)], seed=5)


@cp('SM_WM_Citadel_Wall_Corner_Out')
def wall_corner_out(P):
    """Outer corner, true mitre. Pivot = crossing of the wall centre lines; legs run 4 m along +x and +y; outside faces -x and -y."""
    fort_run(P, [(0, 4), (0, 0), (4, 0)], seed=17)


@cp('SM_WM_Citadel_Wall_Corner_In')
def wall_corner_in(P):
    """Inner (re-entrant) corner, true mitre. Pivot = crossing of the centre lines; legs 4 m along -y and +x; outside faces +x and -y."""
    fort_run(P, [(0, -4), (0, 0), (4, 0)], seed=23)


@cp('SM_WM_Citadel_Wall_Stair_16m')
def wall_stair(P):
    """16 m curtain wall with a stair up its inside face: 40 steps of 0.25 m rise, 2.2 m wide, climbing +x from the ground at x = -8 to a
    landing on the wall-walk at x = +7..8 (gap in the inner parapet there). Balustrade on the open side."""
    legs = G.run_legs([(-8, 0), (8, 0)], False, T_W)
    fort_leg(P, legs[0], T_W, H_W, 41)
    h = T_W / 2
    G.sweep_run(P, [(a + 1.5 - h, b) for a, b in CORNICE], [(-8, 0), (8, 0)], False, 0.0, 'trim')
    G.sweep_run(P, [(a + 1.5 - h, b) for a, b in GOLD_FILLET], [(-8, 0), (8, 0)], False, 0.0, 'gold')
    pts = [(-8, 0), (8, 0)]
    G.sweep_run(P, G.rect_prof(-h - 0.04, -h + 0.68, 0.0, 1.35), pts, False, H_W, 'wall')
    G.sweep_run(P, [(-h - 0.12, 1.35), (-h + 0.76, 1.35), (-h + 0.76, 1.43), (-h + 0.7, 1.5), (-h - 0.06, 1.5), (-h - 0.12, 1.43)][::-1], pts, False, H_W, 'trim')
    merlons(P, legs[0], T_W, H_W + 1.5)
    # inner parapet stops where the stair lands
    G.sweep_run(P, G.rect_prof(h - 0.4, h, 0.0, 1.0), [(-8, 0), (5.4, 0)], False, H_W, 'wall')
    G.sweep_run(P, [(h - 0.46, 1.0), (h + 0.05, 1.0), (h + 0.05, 1.07), (h - 0.0, 1.12), (h - 0.42, 1.12), (h - 0.46, 1.07)][::-1], [(-8, 0), (5.4, 0)], False, H_W, 'trim')
    # the stair: solid flight against the wall, climbing +x
    n, rise, tread, w = 40, 0.25, 0.375, 2.2
    yc = h + w / 2
    with P.at(move=(-8, yc, 0), rz=-math.pi / 2):
        E.step_solid(P, w, n, rise, tread)
    P.box(7.0, h, 0.0, 8.0, h + w, H_W, 'wall', bevel=0.01)              # landing block at the top
    # balustrade on the open side: a baluster per step, a sloping hand rail, newels at foot and head
    yb = h + w - 0.12
    for i in range(n):
        x = -8 + (i + 0.5) * tread
        E.baluster(P, x, yb, (i + 1) * rise, height=0.85, r=0.065)
    P.sweep(E.RAIL, [(-8.0, yb, rise + 0.92), (-8 + n * tread, yb, n * rise + 0.92), (8.0, yb, n * rise + 0.92)], 'trim', up=(0, 0, 1))
    E.newel(P, -8.0 + 0.1, yb, rise, 1.2)
    E.newel(P, 8.0 - 0.25, yb, H_W, 1.2)
    fort_hulls(P, legs, T_W, H_W)
    for i in range(0, n, 4):
        x0 = -8 + i * tread
        P.hull_box(x0, h, 0, x0 + 4 * tread, h + w, (i + 4) * rise)


# ------------------------------------------------------------------ gate
GATE_HOLE = dict(cx=8.0, w=5.0, vb=0.0, vs=5.0)


def voussoirs(P, cx, vs, r0, r1, yface, sign, n=15, proud=0.07, depth=0.5, gold_key=True, keystone=True):
    rot = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]) if sign < 0 else np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]])
    P.push(rot=rot, move=(cx, yface - sign * depth, vs))
    gap = 0.012 / r1
    for k in range(n):
        if k == n // 2:
            continue
        a0 = math.pi * k / n + gap
        a1 = math.pi * (k + 1) / n - gap
        P.lathe([(r0, 0.0), (r1, 0.0), (r1, depth + proud), (r0, depth + proud)], 'trim', seg=6, theta0=a0, theta1=a1, loop=True)
    P.pop()
    if not keystone:
        return
    # keystone, standing proud and taller, with a gold rosette
    keystone_block(P, cx, vs + r1 - 0.05, yface, sign, w=0.62, h=1.15)


def key_frieze(P, x0, x1, z0, hgt, yface, sign, gold=False, proud=0.1):
    """Applied frieze slab carrying a Greek key: marble keys carved proud of the band, or gold keys inlaid on it (gold=True)."""
    cell = hgt * 0.8 / 7
    vb0 = z0 + hgt * 0.1
    us = G.dense(x0, x1, cell / 4.5, [])
    vs_ = G.dense(z0, z0 + hgt, cell / 4.5, [vb0, vb0 + 7 * cell])
    kx0 = x0 + ((x1 - x0) % (6 * cell)) / 2
    m = lambda U, V: G.key_mask(U, V, kx0, vb0, cell)
    rim = lambda U, V: 0.02 * (1 - smooth(z0 + 0.02, z0 + 0.035, V) * (1 - smooth(z0 + hgt - 0.035, z0 + hgt - 0.02, V)))
    if not gold:
        f = lambda U, V: np.stack([U, yface + sign * (proud + rim(U, V) + 0.022 * m(U, V)), V], -1)
        P.box(x0, min(yface, yface + sign * 0.01), z0, x1, max(yface, yface + sign * 0.01), z0 + hgt, 'wall')
        sheet(P, us, vs_, f, back=lambda U, V: np.stack([U, yface + 0 * U, V], -1), mat='trim')
    else:
        sheet(P, us, vs_, lambda U, V: np.stack([U, yface + sign * (proud + rim(U, V)), V], -1), back=lambda U, V: np.stack([U, yface + 0 * U, V], -1), mat='trim')
        sheet(P, us, vs_, lambda U, V: np.stack([U, yface + sign * (proud + 0.012) + 0 * U, V], -1), back=lambda U, V: np.stack([U, yface + sign * (proud - 0.01) + 0 * U, V], -1),
              sdf=lambda U, V: m(U, V) - 0.5, mat='gold')


@cp('SM_WM_Citadel_Gate_16m')
def gate(P):
    """Main gate: 16 m of curtain wall with a 5 m wide, 7.5 m high arched passage through its 3 m thickness. Drafted voussoirs, a
    great keystone with a gold rosette, a carved Greek-key frieze over the arch. Fit Gate_Doors_Bronze in the passage."""
    legs = fort_run(P, [(-8, 0), (8, 0)], seed=61, holes_by_leg={0: [GATE_HOLE]})
    h = T_W / 2
    for sign, yf in ((-1, -h - 0.02), (1, h + 0.0)):
        voussoirs(P, 0.0, 5.0, 2.5, 3.45, yf, sign)
    key_frieze(P, -5.2, 5.2, 8.62, 0.6, -h - 0.03, -1)
    # passage floor threshold
    P.box(-2.5, -h, -0.02, 2.5, h, 0.12, 'floor', bevel=0.01)
    P.col = [c for c in P.col]
    # replace the solid leg hull with jambs and lintel hulls
    P.col = P.col[2:]
    for x0, x1 in ((-8, -2.5), (2.5, 8)):
        P.hull_box(x0, -h - 0.3, 0, x1, h, H_W)
    P.hull_box(-2.5, -h, 7.5, 2.5, h, H_W)
    P.hull_box(-8, -h, H_W, 8, -h + 0.7, H_W + 3)


@cp('SM_WM_Citadel_Gate_Doors_Bronze')
def gate_doors(P):
    """Pair of bronze gate leaves for Gate_16m (5 m x 7.5 m arch), closed, centred at the pivot. Gold bosses, lion-ring knockers."""
    sd = sdf_arch(0.0, 4.96, 0.0, 5.0)
    us = G.dense(-2.48, 2.48, 0.03, [0.0])
    vs_ = G.dense(0.0, 7.48, 0.03, [])

    def panel(U, V):
        X = np.abs(U)
        rows = [(0.4, 2.3), (2.6, 4.6), (4.9, 7.2)]
        hh = np.zeros_like(U)
        for v0, v1 in rows:
            d = np.minimum.reduce([X - 0.25, 2.25 - X, V - v0, v1 - V])
            hh = np.maximum(hh, 0.04 * smooth(0.0, 0.04, d) - 0.015 * smooth(0.08, 0.12, d))
        return hh + 0.02 * (1 - smooth(0.0, 0.02, X))   # meeting stile
    for sgn in (-1, 1):
        pass
    sheet(P, us, vs_, lambda U, V: np.stack([U, -0.12 - panel(U, V), V], -1), back=lambda U, V: np.stack([U, 0.12 + 0 * U, V], -1),
          sdf=lambda U, V: -sd(U, V) - 0.0, mat='bronze')
    for sx in (-1, 1):
        for zz in np.arange(0.55, 7.0, 0.55):
            for xx in (0.45, 0.95, 1.45, 1.95):
                if sd(np.array(sx * xx), np.array(zz)) > -0.2:
                    continue
                P.push(rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), move=(sx * xx, -0.12, zz))
                P.lathe([(0.0, 0.0), (0.05, 0.0), (0.045, 0.025), (0.025, 0.045), (0.0, 0.05)], 'gold', seg=12)
                P.pop()
        # lion-ring knocker: boss and ring
        P.push(rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), move=(sx * 0.7, -0.17, 3.6))
        P.lathe([(0.0, 0.0), (0.2, 0.0), (0.18, 0.06), (0.1, 0.11), (0.0, 0.13)], 'gold', seg=24)
        P.pop()
        ring = [(sx * 0.7 + 0.22 * math.sin(a), -0.24, 3.36 - 0.22 * math.cos(a) + 0.0) for a in np.linspace(0, 2 * math.pi, 33)[:-1]]
        P.tube(ring, 0.03, 'gold', seg=8, closed=True)
    P.hull_box(-2.5, -0.15, 0, 2.5, 0.12, 5.0)
    P.hull([(2.5 * math.cos(a), y, 5.0 + 2.5 * math.sin(a)) for a in np.linspace(0, math.pi, 9) for y in (-0.15, 0.12)])


# ------------------------------------------------------------------ towers (square, 8 x 8 m)
def square_pts(c):
    return [(-c, -c), (c, -c), (c, c), (-c, c)]


@cp('SM_WM_Citadel_Tower_Base_10m')
def tower_base(P):
    """Square tower, lower part: 8 x 8 m outside, 10 m tall, 1.5 m walls, arched door on the inside face (+y), floor deck at z = 10.
    Centre it on the wall line between two curtain walls (its centre 8 m from the next wall's centre)."""
    t = 1.5
    c = 4 - t / 2
    pts = square_pts(c)
    legs = G.run_legs(pts, True, t)
    for i, leg in enumerate(legs):
        holes = [dict(cx=c, w=2.4, vb=0.0, vs=3.0)] if i == 2 else ()
        fort_leg(P, leg, t, H_W, 70 + 13 * i, holes=holes, parity=i, vfine_all=vfine_of([dict(cx=c, w=2.4, vb=0.0, vs=3.0)]))
        if holes:
            with P.at(**G.leg_frame(leg)):
                voussoirs(P, c, 3.0, 1.2, 1.75, -t / 2 - 0.02, -1, n=11, depth=0.3)
    G.sweep_run(P, [(a + 1.5 - t / 2, b) for a, b in CORNICE], pts, True, 0.0, 'trim')
    G.sweep_run(P, [(a + 1.5 - t / 2, b) for a, b in GOLD_FILLET], pts, True, 0.0, 'gold')
    P.box(-c + t / 2, -c + t / 2, H_W - 0.5, c - t / 2, c - t / 2, H_W, 'floor')
    for leg in legs:
        with P.at(**G.leg_frame(leg)):
            P.hull_box(0, -t / 2 - 0.3, 0, leg['L'], t / 2, H_W)
    P.hull_box(-c, -c, H_W - 0.5, c, c, H_W)


@cp('SM_WM_Citadel_Tower_Chamber_6m')
def tower_chamber(P):
    """Square tower, fighting chamber: 8 x 8 m, 6 m tall, 1 m walls. Doors on +x and -x open onto the wall-walks; two arched windows
    each on the -y and +y faces. Place it on Tower_Base_10m (z = 10). Floor deck on top at z = 6."""
    t = 1.0
    c = 4 - t / 2
    pts = square_pts(c)
    legs = G.run_legs(pts, True, t)
    for i, leg in enumerate(legs):
        if i in (1, 3):
            holes = [dict(cx=c, w=2.0, vb=0.0, vs=2.4)]
        else:
            holes = [dict(cx=c - 1.8, w=1.0, vb=1.9, vs=3.6), dict(cx=c + 1.8, w=1.0, vb=1.9, vs=3.6)]
        fort_leg(P, leg, t, 6.0, 90 + 13 * i, holes=holes, plinth=False, top_band=0.7, parity=i,
                 vfine_all=vfine_of([dict(cx=c, w=2.0, vb=0.0, vs=2.4), dict(cx=0, w=1.0, vb=1.9, vs=3.6)]))
        with P.at(**G.leg_frame(leg)):
            for hh in holes:
                frame_opening(P, hh['cx'], hh['w'], hh['vb'], hh['vs'], -t / 2 - 0.02, -1, scale=0.8, gold=True)
    corn = [(a + 1.5 - t / 2, b - H_W + 6.0) for a, b in CORNICE]
    G.sweep_run(P, corn, pts, True, 0.0, 'trim')
    G.sweep_run(P, [(a + 1.5 - t / 2, b - H_W + 6.0) for a, b in GOLD_FILLET], pts, True, 0.0, 'gold')
    P.box(-c + t / 2, -c + t / 2, 5.6, c - t / 2, c - t / 2, 6.0, 'floor')
    for i, leg in enumerate(legs):
        with P.at(**G.leg_frame(leg)):
            if i in (1, 3):
                P.hull_box(0, -t / 2, 0, c - 1.0, t / 2, 6)
                P.hull_box(c + 1.0, -t / 2, 0, leg['L'], t / 2, 6)
                P.hull_box(c - 1.0, -t / 2, 3.4, c + 1.0, t / 2, 6)
            else:
                P.hull_box(0, -t / 2, 0, leg['L'], t / 2, 6)
    P.hull_box(-c, -c, 5.6, c, c, 6.0)


def palmette(P, x, y, z, size=0.6, rz=0.0, mat='gold', thick=0.06):
    """Flat anthemion (palmette) acroterion standing upright in the plane facing -y (rotated by rz)."""
    n_lobes = 9

    def sd(U, V):
        r = np.hypot(U, V)
        th = np.arctan2(V, U)
        lobe = np.abs(np.cos((th - math.pi / 2) * n_lobes / 2.2)) ** 0.6
        R = size * (0.55 + 0.45 * lobe) * smooth(-0.1, 0.25, np.sin(th))
        return R - r
    us = np.linspace(-size, size, 50)
    vs_ = np.linspace(0.0, size, 26)
    with P.at(move=(x, y, z), rz=rz):
        sheet(P, us, vs_, lambda U, V: np.stack([U, -thick / 2 - 0.015 * np.clip(sd(U, V) / size * 4, 0, 1), V], -1),
              back=lambda U, V: np.stack([U, thick / 2 + 0 * U, V], -1), sdf=sd, mat=mat)
        P.lathe([(0.0, -0.08), (0.1, -0.08), (0.12, 0.0), (0.0, 0.06)], mat, seg=16)


def tiled_roof(P, half_span, length, z_eave, pitch, y_mid=0.0, ridge_along='y'):
    """Greek marble tiled gable roof: pan tiles with rounded cover-tile ridges down the slope and stepped courses. Ridge along y."""
    hl = length / 2
    for s in (-1, 1):
        us = G.dense(-hl, hl, 0.035, [])
        vs_ = G.dense(0.0, half_span, 0.04, list(np.arange(0.0, half_span, 0.62)))

        def tile(U, V):
            ph = ((U + hl) / 0.56) % 1.0
            cover = 0.11 * np.sqrt(np.clip(1 - ((ph - 0.5) / 0.17) ** 2, 0, 1))
            pan = 0.025 * np.sin(np.pi * np.clip(ph, 0, 1))
            cph = (V / 0.62) % 1.0
            step = 0.035 * cph
            return np.maximum(cover, pan) + step

        def f(U, V):
            return np.stack([s * (half_span - V), y_mid + U, z_eave + pitch * V + tile(U, V)], -1)

        def b(U, V):
            return np.stack([s * (half_span - V), y_mid + U, z_eave + pitch * V - 0.28 + 0 * U], -1)
        sheet(P, us, vs_, f, back=b, mat='trim')
        # antefixes along the eave at every cover tile
        for k in range(int(length / 0.56)):
            yy = y_mid - hl + (k + 0.5) * 0.56
            with P.at(move=(s * (half_span + 0.02), yy, z_eave - 0.05), rz=(math.pi / 2 if s > 0 else -math.pi / 2)):
                P.box(-0.1, -0.03, 0.0, 0.1, 0.03, 0.12, 'trim')
            palmette(P, s * (half_span + 0.04), yy, z_eave + 0.07, size=0.16, rz=(math.pi / 2 if s > 0 else -math.pi / 2), mat='gold', thick=0.03)
    # ridge: a rounded cap with small palmette crests
    zr = z_eave + pitch * half_span
    P.sweep([(0.16 * math.cos(a), 0.16 * math.sin(a) * 0.8 + 0.05) for a in np.linspace(0, math.pi, 10)] + [(-0.16, -0.08), (0.16, -0.08)],
            [(0, y_mid - hl, zr), (0, y_mid + hl, zr)], 'trim', up=(0, 0, 1))


@cp('SM_WM_Citadel_Tower_Roof_Gable')
def tower_roof(P):
    """Greek gable roof for an 8 x 8 m tower: marble tiles, gold antefixes along the eaves, pediments facing -y and +y with gold
    sunbursts, gold palmette acroteria. Sits on Tower_Chamber_6m (z = 16)."""
    loop = square_pts(4.0)
    P.sweep(G.rect_prof(-0.1, 0.3, 0.0, 0.42)[::1], [(x, y, 0) for x, y in loop], 'trim', up=(0, 0, 1), miter=True, closed=True)
    P.box(-3.7, -3.7, 0.0, 3.7, 3.7, 0.42, 'wall')
    Hp = 1.65
    for s in (-1, 1):
        with P.at(move=(0, s * 3.66, 0.42), rz=0 if s < 0 else math.pi):
            E.pediment(P, 8.0, Hp)
    tiled_roof(P, 4.0, 7.3, 0.42 + 0.36, Hp / 4.0)
    for s in (-1, 1):
        palmette(P, 0.0, s * 4.02, 0.42 + Hp + 0.34, size=0.75, rz=0 if s < 0 else math.pi)
        for sx in (-1, 1):
            palmette(P, sx * 3.85, s * 4.02, 0.42 + 0.4, size=0.42, rz=0 if s < 0 else math.pi)
    P.hull_box(-4.1, -4.1, 0, 4.1, 4.1, 0.42)
    P.hull([(-4.1, -4.1, 0.42), (4.1, -4.1, 0.42), (-4.1, 4.1, 0.42), (4.1, 4.1, 0.42), (0, -4.1, 0.42 + Hp + 0.5), (0, 4.1, 0.42 + Hp + 0.5)])


@cp('SM_WM_Citadel_Tower_Top_Battlement')
def tower_top(P):
    """Flat crenellated top for an 8 x 8 m tower (instead of the gable roof): cornice, parapet and merlons with gabled caps, square
    corner merlons. Sits on Tower_Chamber_6m (z = 16)."""
    t = 1.0
    c = 4 - t / 2
    pts = square_pts(c)
    legs = G.run_legs(pts, True, t)
    P.box(-c + t / 2 - 0.01, -c + t / 2 - 0.01, -0.4, c - t / 2 + 0.01, c - t / 2 + 0.01, 0.0, 'floor')
    G.sweep_run(P, G.rect_prof(-t / 2 - 0.04, -t / 2 + 0.68, 0.0, 1.2), pts, True, 0.0, 'wall')
    G.sweep_run(P, [(-t / 2 - 0.12, 1.2), (-t / 2 + 0.76, 1.2), (-t / 2 + 0.76, 1.28), (-t / 2 + 0.7, 1.35), (-t / 2 - 0.06, 1.35), (-t / 2 - 0.12, 1.28)][::-1], pts, True, 0.0, 'trim')
    G.sweep_run(P, G.rect_prof(-t / 2 + 0.68, t / 2, -0.4, 0.0), pts, True, 0.0, 'floor')
    for leg in legs:
        merlons(P, leg, t, 1.35)
    for leg in legs:
        with P.at(**G.leg_frame(leg)):
            P.hull_box(0, -t / 2, 0, leg['L'], -t / 2 + 0.7, 3.0)
    P.hull_box(-c, -c, -0.4, c, c, 0.0)


@cp('SM_WM_Citadel_Gate_Portico_16m')
def gate_portico(P):
    """Temple front for the gate: four fluted Doric columns (7 m) on three steps in front of Gate_16m, entablature with gold-disc
    metopes, a 16 m pediment with gold sunburst and palmette acroteria, coffered porch ceiling back to the wall. Place it at the
    gate's pivot: the columns stand 4.5 m out (y = -4.5), the back edge meets the wall face (y = -1.5)."""
    import pieces_olympus as O
    # steps (mitred round three sides) and platform
    st = [(-1.1, 0.25), (-0.65, 0.5), (-0.2, 0.75)]
    prof = [(st[0][0], 0.0)]
    zp = 0.0
    for yf, zt in st:
        prof += [(yf, zp), (yf, zt)]
        zp = zt
    prof += [(0.4, 0.75), (0.4, 0.0)]
    P.sweep(prof, [(-8.0, -1.5, 0), (-8.0, -5.6, 0), (8.0, -5.6, 0), (8.0, -1.5, 0)], 'wall', up=(0, 0, 1), miter=True)
    P.box(-7.6, -5.2, 0.0, 7.6, -1.5, 0.75, 'floor')
    for x in (-6.0, -2.4, 2.4, 6.0):
        with P.at(move=(x, -4.0, 0.75)):
            O.doric(P, R=0.55, H=7.0, n=20)
    z = 7.75
    # architrave, frieze with gold discs, cornice: swept round the front and both returns
    path = [(-7.0, -1.5, 0), (-7.0, -4.0, 0), (7.0, -4.0, 0), (7.0, -1.5, 0)][::-1]
    P.sweep([(-0.62, z), (0.62, z), (0.62, z + 0.9), (-0.62, z + 0.9)], [(x, y, 0) for x, y, _ in path], 'trim', up=(0, 0, 1), miter=True)
    P.sweep([(-0.56, z + 0.9), (0.56, z + 0.9), (0.56, z + 1.65), (-0.56, z + 1.65)], [(x, y, 0) for x, y, _ in path], 'wall', up=(0, 0, 1), miter=True)
    P.sweep([(-0.75, z + 1.65), (0.75, z + 1.65), (0.82, z + 1.75), (0.85, z + 1.95), (-0.85, z + 1.95), (-0.82, z + 1.75)][::-1], [(x, y, 0) for x, y, _ in path], 'trim', up=(0, 0, 1), miter=True)
    for k in range(14):
        x = -6.5 + k
        P.push(rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), move=(x, -4.57, z + 1.27))
        P.lathe([(0.0, 0.0), (0.24, 0.0), (0.26, 0.012), (0.22, 0.045), (0.1, 0.07), (0.0, 0.08)], 'gold', seg=24)
        P.pop()
        P.box(x + 0.38, -4.6, z + 0.92, x + 0.62, -4.5, z + 1.62, 'trim', bevel=0.01)       # triglyph
    # coffered ceiling slab between entablature and wall
    P.box(-6.4, -3.4, z + 0.9, 6.4, -1.5, z + 1.95, 'trim')
    for i in range(6):
        for j in range(2):
            x0, y0 = -6.0 + i * 2.0, -3.2 + j * 0.85
            P.box(x0 + 0.15, y0 + 0.1, z + 0.86, x0 + 1.85, y0 + 0.75, z + 0.9, 'gold')
    with P.at(move=(0, -4.25, z + 1.95)):
        E.pediment(P, 14.6, 2.2)
    P.box(-7.3, -4.95, z + 1.95, 7.3, -1.5, z + 2.0, 'trim')
    P.hull([(x, y, z + 1.95) for x in (-7.3, 7.3) for y in (-4.95, -1.5)] + [(0, y, z + 4.15) for y in (-4.95, -1.5)])
    from pieces_citadel import palmette as pal
    pal(P, 0.0, -4.7, z + 1.95 + 2.25, size=0.85)
    for sx in (-1, 1):
        pal(P, sx * 7.05, -4.7, z + 2.0, size=0.5)
    P.hull_box(-8.0, -5.6, 0, 8.0, -1.5, 0.75)
    for x in (-6.0, -2.4, 2.4, 6.0):
        P.hull([(x + 0.55 * math.cos(a), -4.0 + 0.55 * math.sin(a), zz) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for zz in (0.75, z)])
    P.hull_box(-7.6, -4.7, z, 7.6, -1.5, z + 1.95)
