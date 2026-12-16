"""Ashlar walls, openings, mouldings and carved relief for the white marble kit.

Grid: 1 BU = 1 m. A wall bay is 4 m wide, 5 m high (one storey), 0.6 m thick, pivot at the middle of its foot.
The outside is -y, the room side +y. Walls run along x. Next bay: move 4 m along x; next storey: 5 m up.
"""
import math
import numpy as np
from lib import *
from hmap import scroll_panel, plait, HMap

W, H, T = 4.0, 5.0, 0.6

# --- the horizontal profile of the wall, as projection (m) out of the face against height (m). Plinth at the foot, string course on top.
PROFILE = [(0.0, 0.07), (0.30, 0.07), (0.36, 0.075), (0.45, 0.06), (0.52, 0.02), (0.55, 0.0),
           (4.42, 0.0), (4.46, 0.018), (4.50, 0.03), (4.54, 0.02),             # fillet and cove
           (4.58, 0.052), (4.605, 0.058), (4.68, 0.058), (4.70, 0.065),          # dentil band at 4.605 - 4.68
           (4.74, 0.12), (4.80, 0.15), (4.86, 0.16), (4.93, 0.165), (4.97, 0.16), (5.0, 0.15)]
PV = np.array([p[0] for p in PROFILE])
PH = np.array([p[1] for p in PROFILE])


def vmod(V):
    return V - H * np.floor((np.asarray(V) - 1e-9) / H)


def profile_h(V, scale=1.0):
    return np.interp(vmod(V), PV, PH) * scale


def dentils(U, V, scale=1.0):
    V = vmod(V)
    band = smooth(4.597, 4.61, V) * (1 - smooth(4.675, 4.69, V))
    ph = (U / 0.09) % 1.0
    sq = smooth(0.12, 0.2, ph) * (1 - smooth(0.62, 0.7, ph))
    return 0.032 * scale * band * sq


def course_bounds(storeys=1, bottom=0.55, top=4.45, n=7):
    out = [0.0]
    for k in range(storeys):
        body = np.linspace(bottom, top, n + 1) + k * H
        out += list(body) + [(k + 1) * H]
    return np.array(out)


def make_joints(rng, hw, vb, lmin=0.95, lmax=1.75):
    out = []
    prev = []
    for i in range(len(vb) - 1):
        xs = [-hw]
        x = -hw
        while True:
            for _ in range(8):
                nx = x + rng.uniform(lmin, lmax)
                if all(abs(nx - p) > 0.3 for p in prev):
                    break
            x = nx
            if x > hw - lmin * 0.55:
                break
            xs.append(x)
        xs.append(hw)
        out.append(xs)
        prev = xs
    return out


def groove_field(joints, vb, hw, rng, depth=0.011, gw=0.014):
    """Returns f(U, V) -> (groove height <= 0, block offset). V-shaped joint grooves round every block and a tiny offset per block."""
    ncourse = len(vb) - 1
    offs = [[rng.uniform(-0.0012, 0.0012) for _ in range(len(j))] for j in joints]
    L = max(len(j) for j in joints)
    J = np.full((ncourse, L), 1e9)
    O = np.zeros((ncourse, L))
    for i, j in enumerate(joints):
        J[i, :len(j)] = j
        O[i, :len(j)] = offs[i]

    def f(U, V):
        c = np.clip(np.searchsorted(vb, V, side='right') - 1, 0, ncourse - 1)
        dist = np.abs(U[..., None] - J[c]).min(-1)
        dv = np.minimum(V - vb[c], vb[c + 1] - V)
        d = np.minimum(dist, dv)
        g = -depth * np.clip(1 - d / gw, 0, 1) ** 1.4
        k = (U[..., None] >= J[c] - 1e-9).sum(-1) - 1
        k = np.clip(k, 0, L - 1)
        off = np.take_along_axis(O[c], k[..., None], -1)[..., 0] if O.ndim == 2 else 0
        return g, off
    return f


def hm_at(hm, X, Y, scale):
    """Height map value (cm) at metres X, Y from its corner, times scale."""
    j = np.clip((X * 100 / 0.5).astype(int), 0, hm.w - 1)
    i = np.clip((Y * 100 / 0.5).astype(int), 0, hm.h - 1)
    return hm.H[i, j] * scale


# ------------------------------------------------------------------ openings
def sdf_arch(cx, w, vb, vs):
    """Hole: a rectangle up to the spring line `vs`, a half circle on top. Negative inside."""
    r = w / 2

    def f(U, V):
        x = np.abs(U - cx)
        dr = np.maximum(x - r, np.maximum(vb - V, V - vs))
        dc = np.hypot(x, V - vs) - r
        return np.minimum(dr, dc)
    return f


def arch_path(cx, w, vb, vs, n=40, extra=0.0):
    r = w / 2 + extra
    pts = [(cx - r, vb)]
    pts += [(cx - r, vs)]
    for k in range(1, n):
        a = math.pi - math.pi * k / n
        pts.append((cx + r * math.cos(a), vs + r * math.sin(a)))
    pts += [(cx + r, vs), (cx + r, vb)]
    return pts


ARCHITRAVE = [(-0.03, -0.03), (-0.03, 0.03), (0.07, 0.03), (0.07, 0.05), (0.145, 0.05), (0.145, 0.066), (0.19, 0.078),
              (0.225, 0.062), (0.245, 0.03), (0.26, 0.0), (0.26, -0.03)]
GOLD_BEAD = [(0.087, 0.045), (0.123, 0.045), (0.123, 0.0585), (0.087, 0.0585)]


def frame_opening(P, cx, w, vb, vs, yface, sign, scale=1.0, gold=True):
    """Architrave (and a gold bead) round an arched opening. yface = y of the face, sign = -1 outside (towards -y), +1 inside."""
    pts = arch_path(cx, w, vb, vs)
    path = [(x, yface, z) for x, z in pts]
    up = (0, sign, 0)       # profile b axis points away from the wall
    prof = [(a * scale, b * scale) for a, b in ARCHITRAVE]
    P.sweep(prof, path, 'trim', up=up, a_sign=1.0 if True else -1.0)
    if gold:
        P.sweep([(a * scale, b * scale) for a, b in GOLD_BEAD], path, 'gold', up=up)


# ------------------------------------------------------------------ the wall
def ashlar_wall(P, width=W, storeys=1, thick=T, hole=None, panels=None, window_glass=False, seed=3, back_scale=0.4,
                dent=True, glass=False, frame=True, quoin=False, sill=None, res_fine=0.02):
    """One wall bay. hole = dict(cx, w, vb, vs). panel = (u0, u1, v0, v1) carved relief rectangle (single slab, no joints)."""
    rng = random.Random(seed)
    hw = width / 2
    height = H * storeys
    vb = course_bounds(storeys)
    joints = make_joints(rng, hw, vb)
    gf = groove_field(joints, vb, hw, rng)
    gfb = groove_field(make_joints(random.Random(seed + 1), hw, vb), vb, hw, random.Random(seed + 5), depth=0.005, gw=0.009)
    panels = panels or []
    for p in panels:
        if p['kind'] in ('scroll_h', 'scroll_v'):
            u0, u1, v0, v1 = p['rect']
            ln, wd = ((u1 - u0), (v1 - v0)) if p['kind'] == 'scroll_h' else ((v1 - v0), (u1 - u0))
            p['hm'] = scroll_panel(ln * 100 - 14, wd * 100 - 14, seed=seed + len(str(p['rect'])))

    def panel_terms(U, V, p):
        """(mask, height added inside the mask)."""
        if p['kind'] == 'roundel':
            cx, cz, R = p['c'][0], p['c'][1], p['r']
            dx, dz = U - cx, V - cz
            r = np.hypot(dx, dz)
            th = np.arctan2(dz, dx)
            dd = R - r
            m = smooth(-0.004, 0.004, dd)
            frame_h = 0.05 * smooth(-0.01, 0.0, dd) * (1 - smooth(0.0, 0.04, dd)) + 0.022 * smooth(0.04, 0.06, dd) * (1 - smooth(0.06, 0.09, dd))
            field = -0.035 * smooth(0.09, 0.11, dd)
            lobe1 = np.abs(np.cos(8 * th)) ** 0.6
            rmax1 = (R - 0.16) * (0.74 + 0.26 * lobe1)
            petals1 = 0.06 * smooth(rmax1, rmax1 - 0.09, r) * smooth(0.36, 0.48, r) * (0.7 + 0.3 * np.cos(16 * th) ** 2)
            lobe2 = np.abs(np.cos(4 * th + math.pi / 4)) ** 0.6
            rmax2 = 0.44 * (0.72 + 0.28 * lobe2)
            petals2 = 0.05 * smooth(rmax2, rmax2 - 0.07, r) * smooth(0.14, 0.22, r)
            boss = 0.09 * np.clip(1 - (r / 0.19) ** 2, 0, 1) ** 0.5
            pins = 0.012 * np.clip(np.cos(32 * th), 0, 1) * smooth(R - 0.2, R - 0.16, r) * (1 - smooth(R - 0.14, R - 0.1, r))
            return m, frame_h + field + (petals1 + petals2 + boss + pins) * smooth(0.09, 0.14, dd)
        u0, u1, v0, v1 = p['rect']
        m = smooth(u0 - 0.004, u0 + 0.004, U) * (1 - smooth(u1 - 0.004, u1 + 0.004, U)) * smooth(v0 - 0.004, v0 + 0.004, V) * (1 - smooth(v1 - 0.004, v1 + 0.004, V))
        du = np.minimum(U - u0, u1 - U)
        dv = np.minimum(V - v0, v1 - V)
        dd = np.minimum(du, dv)
        frame_h = 0.04 * smooth(-0.01, 0.0, dd) * (1 - smooth(0.0, 0.04, dd)) + 0.018 * smooth(0.04, 0.06, dd) * (1 - smooth(0.06, 0.08, dd))
        field = -0.03 * smooth(0.08, 0.1, dd)
        if p['kind'] == 'scroll_h':
            X, Y = U - u0 - 0.07, V - v0 - 0.07
        else:
            X, Y = V - v0 - 0.07, U - u0 - 0.07
        inner = hm_at(p['hm'], np.clip(X, 0, 1e3), np.clip(Y, 0, 1e3), 0.032) * smooth(0.1, 0.14, dd)
        return m, frame_h + field + inner

    def front_h(U, V):
        g, off = gf(U, V)
        h = profile_h(V) + dentils(U, V) * (1 if dent else 0)
        pm = np.zeros_like(U)
        add = np.zeros_like(U)
        for p in panels:
            m, hh = panel_terms(U, V, p)
            pm = np.maximum(pm, m)
            add = add + m * hh
        return h + (g + off) * (1 - pm) + add

    def back_h(U, V):
        g, off = gfb(U, V)
        return profile_h(V, back_scale) + g + off * 0.5

    def fpos(U, V):
        return np.stack([U, -thick / 2 - front_h(U, V), V], -1)

    def bpos(U, V):
        return np.stack([U, thick / 2 + back_h(U, V), V], -1)

    # sample lists
    ufine = [(-hw, hw, res_fine)] if (hole or panels or dent) else []
    pts_u = sorted({x for j in joints for x in j})
    us = samples(-hw, hw, 0.04, fine=ufine, points=pts_u)
    vfine = []
    for k in range(storeys):
        vfine += [(4.4 + k * H, 5.0 + k * H, 0.012), (k * H, k * H + 0.6, 0.012)]
    if hole:
        vfine.append((hole['vb'] - 0.2 if hole['vb'] > 0 else 0, hole['vs'] + hole['w'] / 2 + 0.3, 0.028))
    for p in panels or []:
        if p['kind'] == 'roundel':
            c, R = p['c'], p['r']
            rect = (c[0] - R, c[0] + R, c[1] - R, c[1] + R)
        else:
            rect = p['rect']
        vfine.append((rect[2] - 0.03, rect[3] + 0.03, 0.012))
        ufine = ufine + [(rect[0] - 0.03, rect[1] + 0.03, 0.012)]
        us = samples(-hw, hw, 0.04, fine=ufine, points=pts_u)
    vs_ = samples(0.0, height, 0.05, fine=vfine, points=list(vb[1:-1]))
    sd = sdf_arch(hole['cx'], hole['w'], hole['vb'], hole['vs']) if hole else None
    sheet(P, us, vs_, fpos, back=bpos, sdf=sd, mat='wall')
    if hole and frame:
        frame_opening(P, hole['cx'], hole['w'], hole['vb'], hole['vs'], -thick / 2 + 0.002, -1)
        frame_opening(P, hole['cx'], hole['w'], hole['vb'], hole['vs'], thick / 2 - 0.002, 1, scale=0.55, gold=False)
        top = hole['vs'] + hole['w'] / 2 + 0.26
        keystone_block(P, hole['cx'], top, -thick / 2, -1)
    for p in panels or []:
        if p['kind'] == 'roundel':
            Rr = p['r']
            P.push(rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), move=(p['c'][0], -thick / 2 - 0.018, p['c'][1]))
            P.lathe([(Rr - 0.082, 0.0), (Rr - 0.052, 0.0), (Rr - 0.052, 0.016), (Rr - 0.082, 0.016)], 'gold', seg=96, loop=True)
            P.pop()
    # gold stripe on the cornice
    hh = float(profile_h(4.76))
    for k in range(storeys):
        P.box(-hw + 0.004, -thick / 2 - hh - 0.012, 4.74 + k * H, hw - 0.004, -thick / 2 - hh + 0.002, 4.775 + k * H, 'gold')
    if glass and hole:
        gsd = sdf_arch(hole['cx'], hole['w'] - 0.04, hole['vb'] + 0.02, hole['vs'])
        ug = samples(hole['cx'] - hole['w'] / 2, hole['cx'] + hole['w'] / 2, 0.05)
        vg = samples(hole['vb'], hole['vs'] + hole['w'] / 2, 0.05)
        sheet(P, ug, vg, lambda U, V: np.stack([U, -0.02 * np.ones_like(U), V], -1),
              back=lambda U, V: np.stack([U, 0.02 * np.ones_like(U), V], -1), sdf=lambda U, V: -gsd(U, V) + 0.0, mat='glass')
        # gold glazing bars: one upright and two cross bars
        cx, w_, vb_, vs_h = hole['cx'], hole['w'], hole['vb'], hole['vs']
        P.box(cx - 0.018, -0.03, vb_, cx + 0.018, 0.03, vs_h + w_ / 2 - 0.02, 'gold')
        for zz in (vb_ + (vs_h - vb_) * 0.35, vs_h):
            P.box(cx - w_ / 2 + 0.01, -0.03, zz - 0.018, cx + w_ / 2 - 0.01, 0.03, zz + 0.018, 'gold')
    if sill:
        P.box(hole['cx'] - hole['w'] / 2 - 0.2, -thick / 2 - 0.16, hole['vb'] - 0.12, hole['cx'] + hole['w'] / 2 + 0.2, thick / 2 * 0.2, hole['vb'], 'trim', bevel=0.014)
    return P


def keystone_block(P, cx, vtop, yface, sign, w=0.36, h=0.46):
    P.push(move=(0, 0, 0))
    y0, y1 = (yface - 0.14, yface + 0.03) if sign < 0 else (yface - 0.03, yface + 0.1)
    P.box(cx - w / 2, y0, vtop - h * 0.55, cx + w / 2, y1, vtop + h * 0.45, 'trim', bevel=0.012)
    # gold rosette on its face
    yr = y0 if sign < 0 else y1
    P.push(rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]) if sign < 0 else np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]), move=(cx, yr, vtop - h * 0.05))
    P.lathe([(0.0, 0.0), (0.075, 0.0), (0.08, 0.008), (0.07, 0.018), (0.04, 0.03), (0.0, 0.036)], 'gold', seg=16)
    P.pop()
    P.pop()


def wall_collision(P, hole=None, width=W, thick=T, height=H, storeys=1):
    height = height * storeys
    hw = width / 2
    t = thick / 2
    if not hole:
        P.hull_box(-hw, -t, 0, hw, t, height)
        return
    r = hole['w'] / 2
    cx = hole['cx']
    P.hull_box(-hw, -t, 0, cx - r, t, height)
    P.hull_box(cx + r, -t, 0, hw, t, height)
    top = hole['vs'] + r
    P.hull_box(cx - r, -t, top, cx + r, t, height)
    if hole['vb'] > 0:
        P.hull_box(cx - r, -t, 0, cx + r, t, hole['vb'])
    P.hull_box(cx - r, -t, hole['vs'] + r * 0.7, cx + r, t, top)
