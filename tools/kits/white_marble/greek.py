"""Shared Greek tools for the Olympus castle, palace and interiors.

- run_wall(): a wall along a plan polyline (straight, L corner or closed square tower). Every corner is a true mitre: each leg's
  outside face runs to the outer arris and its inside face stops at the inner one, so the legs meet on the 45 degree plane with
  no overlap, no gap and continuous coursing.
- drafted(): Greek fortification masonry (isodomic courses, drafted margins round each block, a slightly pillowed hammer-dressed
  face, tight V joints). smooth=True gives fine palace ashlar.
- key_mask(): the Greek key (meander) as a soft 0..1 mask, for carved or gilded bands.
- volute(): a real Ionic scroll (a band rolled in a log spiral, channelled faces and raised fillet, gold eye).
- frame_rect(): a mitred moulding round a rectangular opening (eared architrave).
"""
import math
import random
import numpy as np
from lib import *

# ------------------------------------------------------------------ Greek key
_KEY = np.array([          # rows bottom (y=0) to top; one period is 6 cells wide
    [1, 1, 1, 1, 1, 1],
    [1, 0, 0, 0, 0, 0],
    [1, 0, 1, 1, 1, 0],
    [1, 0, 0, 0, 1, 0],
    [1, 1, 1, 1, 1, 0],
    [0, 0, 0, 0, 0, 0],
    [1, 1, 1, 1, 1, 1]], float)


def _blur_tile(tile, up=8, passes=2):
    T = np.kron(tile, np.ones((up, up)))
    for _ in range(passes):        # box blur, wraps in x, clamps in y
        T = (np.roll(T, 1, 1) + T + np.roll(T, -1, 1)) / 3
        Tp = np.vstack([T[:1], T, T[-1:]])
        T = (Tp[:-2] + Tp[1:-1] + Tp[2:]) / 3
    return T


KEY_TILE = _blur_tile(_KEY)


def key_mask(U, V, u0, v0, cell):
    """Greek key mask (1 = raised line). Band from v0 to v0 + 7 * cell, period 6 * cell along U. Outside the band: 0."""
    T = KEY_TILE
    ny, nx = T.shape
    x = (np.asarray(U) - u0) / cell * (nx / 6.0) - 0.5
    y = (np.asarray(V) - v0) / cell * (ny / 7.0) - 0.5
    inside = (y > -0.5) & (y < ny - 0.5)
    x0 = np.floor(x).astype(int)
    y0 = np.clip(np.floor(y).astype(int), 0, ny - 1)
    fx = x - np.floor(x)
    fy = np.clip(y - np.floor(y), 0, 1)
    y1 = np.clip(y0 + 1, 0, ny - 1)
    a = T[y0, x0 % nx] * (1 - fx) + T[y0, (x0 + 1) % nx] * fx
    b = T[y1, x0 % nx] * (1 - fx) + T[y1, (x0 + 1) % nx] * fx
    m = a * (1 - fy) + b * fy
    return np.where(inside, m, 0.0)


# ------------------------------------------------------------------ masonry
def course_list(height, plinth=(0.6, 1.2), course=0.75, top_band=0.0):
    vb = [0.0] + list(plinth)
    z = vb[-1]
    top = height - top_band
    n = max(1, int(round((top - z) / course)))
    vb += list(np.linspace(z, top, n + 1)[1:])
    if top_band > 0:
        vb.append(height)
    return np.array(vb)


def joint_rows(vb, u0, u1, rng, lmin, lmax, quoin_start=False, quoin_end=False, parity=0):
    rows = []
    prev = []
    for c in range(len(vb) - 1):
        xs = [u0]
        x = u0
        if quoin_start:
            x = u0 + (1.0 if (c + parity) % 2 == 0 else 1.8)
            xs.append(x)
        end = u1 - (1.0 if (c + parity) % 2 == 1 else 1.8) if quoin_end else u1
        while True:
            for _ in range(10):
                nx = x + rng.uniform(lmin, lmax)
                if all(abs(nx - p) > 0.35 for p in prev):
                    break
            if nx > end - lmin * 0.6:
                break
            x = nx
            xs.append(x)
        if quoin_end:
            xs.append(end)
        xs.append(u1)
        rows.append(np.array(sorted(set(np.round(xs, 5)))))
        prev = xs
    return rows


def drafted(vb, rows, seed=1, smooth_face=False, depth=0.016, gw=0.02, margin=0.07, pillow=(0.02, 0.045), groove_ends=(True, True)):
    """Masonry height field (m, out of the face) for given course bounds and joints per course."""
    rng = random.Random(seed)
    nc = len(vb) - 1
    L = max(len(r) for r in rows)
    J = np.full((nc, L), 1e9)
    PH = np.zeros((nc, L))
    for i, r in enumerate(rows):
        J[i, :len(r)] = r
        PH[i, :len(r)] = [rng.uniform(*pillow) for _ in r]
    u_lo = min(r[0] for r in rows)
    u_hi = max(r[-1] for r in rows)
    fq = [(rng.uniform(5, 9), rng.uniform(5, 9), rng.uniform(0, 6.3)) for _ in range(3)]

    def h(U, V):
        U = np.asarray(U, float)
        V = np.asarray(V, float)
        c = np.clip(np.searchsorted(vb, V, side='right') - 1, 0, nc - 1)
        Jc = J[c]
        k = np.clip((U[..., None] >= Jc - 1e-9).sum(-1) - 1, 0, L - 2)
        jl = np.take_along_axis(Jc, k[..., None], -1)[..., 0]
        jr = np.take_along_axis(Jc, (k + 1)[..., None], -1)[..., 0]
        jr = np.where(jr > 1e8, u_hi, jr)
        du = np.minimum(U - jl, jr - U)
        dv = np.minimum(V - vb[c], vb[c + 1] - V)
        d = np.minimum(du, dv)
        # joints: no groove on a mitred end (the block wraps the corner there)
        dg_u = du.copy()
        if not groove_ends[0]:
            dg_u = np.where(np.abs(jl - u_lo) < 1e-6, np.maximum(dg_u, jr - U), dg_u)
        if not groove_ends[1]:
            dg_u = np.where(np.abs(jr - u_hi) < 1e-6, np.maximum(dg_u, U - jl), dg_u)
        dg = np.minimum(dg_u, dv)
        if not groove_ends[0] or not groove_ends[1]:
            dg = np.where(np.isclose(U, u_lo) | np.isclose(U, u_hi), dv, dg)
        g = -depth * np.clip(1 - dg / gw, 0, 1) ** 1.4
        if smooth_face:
            return g
        ph = np.take_along_axis(PH[c], k[..., None], -1)[..., 0]
        lw = np.maximum(jr - jl, 0.1)
        lh = np.maximum(vb[c + 1] - vb[c], 0.1)
        nu = (U - (jl + jr) / 2) / (lw / 2)
        nv = (V - (vb[c] + vb[c + 1]) / 2) / (lh / 2)
        dome = 1 - 0.35 * (nu * nu) ** 2 - 0.35 * (nv * nv) ** 2
        tex = sum(np.sin(U * a + p) * np.sin(V * b - p * 0.7) for a, b, p in fq) / 3
        tex2 = np.sin(U * 31 + V * 7) * np.sin(V * 27 - U * 11)
        mask = smooth(margin, margin + 0.07, d)
        return g + mask * (ph * dome + 0.004 * tex + 0.0015 * tex2)
    return h


def pts_for(rows, vb):
    us = sorted({float(x) for r in rows for x in r})
    return us, list(vb)


def dense(lo, hi, step, points, offs=(-0.026, -0.011, 0.0, 0.011, 0.026), fine=()):
    a = [np.arange(lo, hi + 1e-9, step), np.array([lo, hi])]
    for p in points:
        a.append(np.clip(p + np.array(offs), lo, hi))
    for (x0, x1, fs) in fine:
        x0, x1 = max(x0, lo), min(x1, hi)
        if x1 > x0:
            a.append(np.arange(x0, x1 + 1e-9, fs))
    x = np.unique(np.round(np.concatenate(a), 6))
    keep = [x[0]]
    for v in x[1:]:
        if v - keep[-1] > 0.0025:
            keep.append(v)
    keep[-1] = hi
    return np.array(keep)


# ------------------------------------------------------------------ mitred wall runs
def _turn(din, dout):
    cz = din[0] * dout[1] - din[1] * dout[0]
    return 1 if cz > 1e-6 else (-1 if cz < -1e-6 else 0)


def run_legs(pts, closed, t):
    """For each leg: (a, b, L, angle, front_ext_start, front_ext_end, back_ext_start, back_ext_end). Outside = right of travel."""
    pts = [np.array(p, float) for p in pts]
    n = len(pts)
    m = n if closed else n - 1
    legs = []
    dirs = []
    for i in range(m):
        a, b = pts[i], pts[(i + 1) % n]
        d = (b - a) / np.linalg.norm(b - a)
        dirs.append(d)
    for i in range(m):
        a, b = pts[i], pts[(i + 1) % n]
        L = float(np.linalg.norm(b - a))
        ang = math.atan2(dirs[i][1], dirs[i][0])
        ts = _turn(dirs[i - 1], dirs[i]) if (closed or i > 0) else 0
        te = _turn(dirs[i], dirs[(i + 1) % m]) if (closed or i < m - 1) else 0
        h = t / 2
        legs.append(dict(a=a, b=b, L=L, ang=ang, fs=h * ts, fe=h * te, bs=-h * ts, be=-h * te, ms=ts != 0, me=te != 0, ts=ts, te=te))
    return legs


def leg_sheet(P, leg, t, height, hf, hb=None, sdf=None, us=None, vs=None, z0=0.0, mat='wall'):
    """One leg of a run, in its local frame (x along the leg from its start, outside towards -y)."""
    L, fs, fe, bs, be = leg['L'], leg['fs'], leg['fe'], leg['bs'], leg['be']
    k = min(t, 0.45 * L)
    kf = [-fs, k, L - k, L + fe]
    kb = [-bs, k, L - k, L + be]
    hb = hb or (lambda U, V: 0.0 * U)

    ts, te = leg['ts'], leg['te']
    ramp = 0.3

    def wts(U, lo, hi):
        w0 = np.clip(1 - (U - lo) / ramp, 0, 1) * ts
        w1 = np.clip(1 - (hi - U) / ramp, 0, 1) * te
        return w0, w1

    def fpos(U, V):
        h = hf(U, V)
        w0, w1 = wts(U, -fs, L + fe)
        # keep the mitre plane exact whatever the relief: points on a mitred end slide along the leg by their own height
        return np.stack([U - w0 * h + w1 * h, -t / 2 - h, V], -1)

    def bpos(U, V):
        Ub = np.interp(U, kf, kb)
        h = hb(Ub, V)
        w0, w1 = wts(Ub, -bs, L + be)
        return np.stack([Ub + w0 * h - w1 * h, t / 2 + h, V], -1)
    with P.at(move=(leg['a'][0], leg['a'][1], z0), rz=leg['ang']):
        sheet(P, us, vs, fpos, back=bpos, sdf=sdf, mat=mat)


def path3(pts, closed, z):
    p = [(x, y, z) for x, y in pts]
    return p


def sweep_run(P, prof, pts, closed, z, mat='trim'):
    """Sweep a profile (a = sideways, + is inside / left of travel; b = up) along the run's centre line, mitred at every corner."""
    path = path3(pts, closed, z)
    if not closed:
        P.sweep(prof, path, mat, up=(0, 0, 1), miter=True)
    else:
        P.sweep(prof, path, mat, up=(0, 0, 1), miter=True, closed=True)


def rect_prof(a0, a1, b0, b1):
    return [(a0, b0), (a1, b0), (a1, b1), (a0, b1)][::-1]


def leg_frame(leg):
    """Local -> world helper for placing boxes along a leg."""
    return dict(move=(leg['a'][0], leg['a'][1], 0.0), rz=leg['ang'])


# ------------------------------------------------------------------ openings
def sdf_rect(cx, w, vb, vt):
    def f(U, V):
        return np.maximum(np.abs(U - cx) - w / 2, np.maximum(vb - V, V - vt))
    return f


def frame_rect(P, cx, w, vb, vt, yface, sign, prof, mat='trim', ears=0.0):
    """Mitred moulding round a rectangle on a wall face. prof = [(a, b)]: a across the band (0 at the opening edge, + away from it),
    b out of the wall. sign = -1 for the outside (-y) face. ears: the top corners step out (Greek eared architrave)."""
    x0, x1 = cx - w / 2, cx + w / 2
    if ears > 0:
        loop = [(x0, vb), (x0, vt - 0.5), (x0 - ears, vt - 0.5), (x0 - ears, vt), (x1 + ears, vt), (x1 + ears, vt - 0.5), (x1, vt - 0.5), (x1, vb)]
    else:
        loop = [(x0, vb), (x0, vt), (x1, vt), (x1, vb)]
    # run anticlockwise as seen from outside so the profile's +a points away from the opening
    if sign < 0:
        path = [(x, yface, z) for x, z in loop]
        up = (0, -1, 0)
    else:
        path = [(x, yface, z) for x, z in loop[::-1]]
        up = (0, 1, 0)
    # open at the sill: extend both foot ends a little into the floor / sill
    P.sweep([(-a, b) for a, b in prof], path, mat, up=up, miter=True)


# ------------------------------------------------------------------ Ionic volute
def volute(P, cx, cz, side, depth, R0=0.3, turns=2.5, mat='column', eye_mat='gold', n=220, y0=None):
    """A rolled Ionic scroll in the xz plane centred on (cx, cz), spanning y from -depth/2 to +depth/2.
    side = +1 for the right-hand volute (seen from -y), -1 for the left. It starts at the top (where the channel runs on to the
    other volute), rolls outwards and down, and winds in to a gold eye."""
    phi_end = turns * 2 * math.pi
    k = math.log(R0 / (0.16 * R0)) / phi_end
    phi = np.linspace(0, phi_end, n)
    r_out = R0 * np.exp(-k * phi)
    r_in = R0 * np.exp(-k * (phi + 2 * math.pi))
    rc = (r_out + r_in) / 2
    hw = (r_out - r_in) / 2 * 0.985
    # profile round the band: (a across the band, -1 inner .. +1 outer; b along y, -1 .. +1), channelled faces with raised fillets
    prof = []
    na = 9
    for i in range(na):                     # front face (b = -1), a from +1 to -1
        a = 1 - 2 * i / (na - 1)
        dip = 0.0 if abs(a) > 0.7 else 0.13 * (1 - (a / 0.7) ** 2) ** 0.6
        prof.append((a, -1 + dip))
    prof.append((-1.0, 0.0))
    for i in range(na):                     # back face (b = +1), a from -1 to +1
        a = -1 + 2 * i / (na - 1)
        dip = 0.0 if abs(a) > 0.7 else 0.13 * (1 - (a / 0.7) ** 2) ** 0.6
        prof.append((a, 1 - dip))
    prof.append((1.0, 0.0))
    # the pulvinus (side bolster) bulges slightly in the middle of its depth: outer edge points get a bump
    prof = np.array(prof)
    m = len(prof)
    V = np.zeros((n, m, 3))
    for i in range(n):
        dr = np.array([side * math.sin(phi[i]), 0.0, math.cos(phi[i])])
        rr = rc[i] + prof[:, 0] * hw[i]
        bulge = 1.0 + 0.0 * prof[:, 0]
        V[i, :, 0] = cx + dr[0] * rr
        V[i, :, 2] = cz + dr[2] * rr
        V[i, :, 1] = prof[:, 1] * depth / 2 * bulge
    idx = np.arange(n * m).reshape(n, m)
    polys = []
    for i in range(n - 1):
        for j in range(m):
            j2 = (j + 1) % m
            q = [idx[i, j], idx[i + 1, j], idx[i + 1, j2], idx[i, j2]]
            polys.append(q if side > 0 else q[::-1])
    c0 = list(idx[0][::-1])
    c1 = list(idx[-1])
    polys += [c0, c1] if side > 0 else [c0[::-1], c1[::-1]]
    P.add_polys(V.reshape(-1, 3), polys, mat)
    # gold eye on both faces and a gold binding belt round the bolster
    re = r_out[-1] * 1.05
    for sy in (-1, 1):
        rot = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]) if sy < 0 else np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
        P.push(rot=rot, move=(cx, sy * (depth / 2 - 0.005), cz))
        P.lathe([(0.0, 0.0), (re, 0.0), (re * 0.9, 0.02), (0.0, 0.03)], eye_mat, seg=20)
        P.pop()


def ionic_column(P, R=0.45, H=8.0, gilded=True):
    """Ionic column with Attic base, 24 flutes, egg-and-dart echinus, two rolled volutes joined by a channel, thin abacus."""
    import pieces_ext as E
    P.box(-R * 1.45, -R * 1.45, 0, R * 1.45, R * 1.45, R * 0.4, 'column', bevel=0.02)
    b0 = R * 0.4
    base = [(0.0, b0), (R * 1.35, b0), (R * 1.37, b0 + R * 0.2), (R * 1.28, b0 + R * 0.38), (R * 1.13, b0 + R * 0.44), (R * 1.18, b0 + R * 0.56),
            (R * 1.2, b0 + R * 0.72), (R * 1.07, b0 + R * 0.82), (R * 1.02, b0 + R * 0.9), (0.0, b0 + R * 0.9)]
    P.lathe(base, 'column', seg=72)
    zb = b0 + R * 0.9
    zt = H - R * 1.04            # top of the shaft (the abacus top lands at H)
    zs = np.unique(np.round(np.concatenate([np.linspace(zb, zb + 0.3, 8), np.linspace(zb + 0.3, zt - 0.3, 150), np.linspace(zt - 0.3, zt, 10)]), 4))
    tt = (zs - zb) / (zt - zb)
    rs = R * (1 - 0.14 * tt) + 0.012 * R * np.sin(math.pi * tt)
    prof = [(0.0, zs[0])] + list(zip(rs, zs)) + [(0.0, zs[-1])]
    fl = E.flutes(24, 0.08 * R, zb + 0.15, zt - 0.12, arris=0.14)
    P.lathe(prof, 'column', seg=192, rfn=lambda T, Z, Rr, *a: np.where(Rr < 1e-6, Rr, fl(T, Z, Rr)))
    top = rs[-1]
    P.lathe([(0.0, zt), (top * 1.08, zt), (top * 1.1, zt + R * 0.06), (top * 1.08, zt + R * 0.12), (0.0, zt + R * 0.12)], 'gold' if gilded else 'column', seg=64)
    ze = zt + R * 0.12
    egg = lambda T, Z, Rr, *a: Rr + R * 0.05 * np.abs(np.sin(T * 12)) ** 0.8 * ((Z > ze + 0.01) & (Z < ze + R * 0.32))
    P.lathe([(0.0, ze), (top * 1.04, ze), (top * 1.2, ze + R * 0.18), (top * 1.24, ze + R * 0.34), (0.0, ze + R * 0.34)], 'column', seg=96, rfn=egg)
    # volutes: centres sit level with the top of the echinus, out beyond the shaft
    R0 = R * 0.52
    cz = H - R * 0.16 - R0
    cx = top * 1.22
    dep = top * 2.15
    zc_top = cz + R0       # top of the scroll band = top of the channel
    for side in (-1, 1):
        volute(P, side * cx, cz, side, dep, R0=R0)
    # the channel (canalis) joining the two scrolls across the front and back, slightly hollow
    band_lo = ze + R * 0.22
    us = np.linspace(-cx, cx, 40)
    vs_ = np.linspace(band_lo, zc_top, 10)
    hollow = lambda U, V: 0.05 * R0 * np.sin(np.pi * np.clip((V - band_lo) / (zc_top - band_lo), 0, 1))
    sheet(P, us, vs_, lambda U, V: np.stack([U, -dep / 2 + hollow(U, V), V], -1), back=lambda U, V: np.stack([U, dep / 2 - hollow(U, V), V], -1), mat='column')
    # abacus
    P.box(-cx - R0 * 0.55, -dep / 2 - 0.03, zc_top, cx + R0 * 0.55, dep / 2 + 0.03, zc_top + R * 0.16, 'column', bevel=0.012)
    if gilded:
        P.box(-cx - R0 * 0.56, -dep / 2 - 0.035, zc_top + R * 0.05, cx + R0 * 0.56, dep / 2 + 0.035, zc_top + R * 0.08, 'gold')
    return zc_top + R * 0.16


def ionic_top(R, H):
    """Height of the top of an ionic_column's abacus (so entablatures can sit on it)."""
    return H


def doric_like_hull(P, R, H):
    P.hull([(math.cos(a) * R, math.sin(a) * R, z) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0, H)])
