"""Bow, four tiers (a still, strung bow). Run: python3 bow.py <1-4> [outroot]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import mats as M
from mats import G
from common import *
from sword import grip, crystal, ball


def limb_path(T, n=121):
    H = [0.80, 0.72, 0.74, 0.78][T - 1]           # half height
    bend = [0.13, 0.17, 0.19, 0.20][T - 1]
    rec = [0.0, 0.085, 0.12, 0.15][T - 1]         # recurve at the tips
    pts = []
    for i in range(n):
        s = 2 * i / (n - 1) - 1; a = abs(s)
        x = -bend * a ** 1.9
        if rec:
            q = max(0.0, (a - 0.66) / 0.34)
            x += rec * q ** 2.0
        if T == 4:
            x += 0.022 * math.sin(math.pi * min(1.0, max(0.0, a - 0.11) / 0.36)) ** 2   # straight behind the grip
        z = H * s * (1 - 0.06 * a ** 3)
        pts.append((x, 0.0, z))
    return pts, H


def build(T):
    parts = []
    fit = fitting_mat(T, 'z'); wood = haft_mat(T, 'limb')
    pts, H = limb_path(T)
    wy = lambda t: (0.0165 if T == 1 else 0.019) * (1 - 0.62 * abs(2 * t - 1) ** 1.3) * (1 - 0.30 * math.exp(-((t - 0.5) / 0.07) ** 2))
    hx = lambda t: (0.0125 if T == 1 else 0.0105) * (1 - 0.55 * abs(2 * t - 1) ** 1.2) * (1 + 0.75 * math.exp(-((t - 0.5) / 0.075) ** 2))
    limb = sweep('limb', pts, wy, hx, n=20, power=2.6, round_ends=0.004)
    parts.append(set_mat(limb, wood))
    P = [Vector(p) for p in pts]; n = len(P)
    def sub(i0, i1): return [tuple(p) for p in P[i0:i1 + 1]]
    def tt(i): return i / (n - 1)
    # nocks / tips
    tipm = fit
    if T == 1:
        g = G('horn'); d = M.wood(g, tint=(0.10, 0.085, 0.07), rough=0.35, polish=0.8); tipm = g.finish(d['base'], d['rough'], 0.0, d['h'])
    k = [5, 9, 13, 16][T - 1]
    for i0, i1 in ((0, k), (n - 1 - k, n - 1)):
        sp = sub(i0, i1)
        f = lambda t, i0=i0, i1=i1: tt(i0) + (tt(i1) - tt(i0)) * t
        tp = sweep('tip', sp, lambda t: wy(f(t)) * 1.14 + 0.0008, lambda t: hx(f(t)) * 1.16 + 0.0008, n=20, power=2.6, round_ends=0.005)
        parts.append(set_mat(tp, tipm))
    # bands along the limbs
    if T >= 2:
        for a in ([0.30, 0.70] if T == 2 else [0.22, 0.34, 0.66, 0.78] if T == 3 else [0.18, 0.28, 0.38, 0.62, 0.72, 0.82]):
            i = int(a * (n - 1))
            f = lambda t, i=i: tt(i - 1) + (tt(i + 1) - tt(i - 1)) * t
            bd = sweep('band', sub(i - 1, i + 1), lambda t: wy(f(t)) * 1.10 + 0.0007, lambda t: hx(f(t)) * 1.12 + 0.0007, n=20, power=2.6, round_ends=0.0012)
            parts.append(set_mat(bd, fit))
    # blades / feathers on the back of the limbs for the top tiers
    if T >= 3:
        g = G('edge'); d = head_steel(g, T, axis='z'); em = g.finish(d['base'], d['rough'], d['metal'], d['h'])
        for sgn in (-1, 1):
            for j, a0 in enumerate([0.16] if T == 3 else [0.14, 0.30]):
                i0 = int((0.5 + sgn * a0 / 2 * 1.0) * (n - 1)); L = 0.16 if j == 0 else 0.11
                base = P[i0]
                p = [(base.x + 0.008 + (0.035 if T == 3 else 0.055) * q ** 1.4, 0, base.z + sgn * L * q) for q in np.linspace(0, 1, 14)]
                fl = sweep('flare', p, lambda t: 0.0030 * (1 - t) ** 0.7 + 0.0004, lambda t: 0.012 * (1 - t) ** 0.8 + 0.0005, n=8, round_ends=0.0008, sharp_cols=(0, 2, 4, 6))
                parts.append(set_mat(fl, em if T == 3 else fit))
        for sy in (-1, 1):
            c = crystal('gem', (0, 0, 0), 0.0065, 0.0045, 8, 0.6)
            xform(c, (0.0, sy * 0.0152, 0.085), (sy * -math.pi / 2, 0, 0)); parts.append(set_mat(c, M.gem('gem%d' % sy, GLOW[T], 3.0)))
            bz = lathe('bezel', fillet([(0.0062, -0.001), (0.0088, -0.001), (0.0088, 0.0014), (0.0070, 0.0020)], 0.0005), 20)
            xform(bz, (0.0, sy * 0.0146, 0.085), (sy * -math.pi / 2, 0, 0)); parts.append(set_mat(bz, fit))
    # grip
    gl = 0.13
    gp = grip('grip', -gl / 2, gl / 2, 0.0236 * (1 if T > 1 else 1.12), 0.0180 * (1 if T > 1 else 0.90), ['strap', 'strap', 'cord', 'wire'][T - 1],
              [0.012, 0.010, 0.0032, 0.0021][T - 1], [0.0010, 0.0008, 0.0011, 0.0008][T - 1], swell=0.02)
    parts.append(set_mat(gp, grip_mat(T)))
    # string: nock to nock, with the loops round the tips
    a, b = P[2], P[n - 3]
    g = G('string')
    co = g.co
    tw = g.m('SINE', g.mul(g.add(g.mul(g.z, 2600.0), g.mul(g.y, 2200.0)), 1.0))
    col = [(0.42, 0.36, 0.25), (0.50, 0.45, 0.36), (0.10, 0.08, 0.14), (0.75, 0.62, 0.35)][T - 1]
    base = g.col(g.step(tw, -0.3, 0.6), tuple(c * 0.6 for c in col), col)
    sm_ = g.finish(base, 0.7, 0.0, g.mul(tw, 0.05), glow=(g.add(0.6, g.mul(tw, 0.4)) if T >= 3 else None), glow_col=GLOW[T], glow_str=GLOW_STR[T] * 0.5, bevel=0.0002)
    # on a recurve the string lies along the belly of the limb until it can run free, so it never cuts the wood
    belly = [Vector((P[i].x - hx(tt(i)) - 0.0022, 0, P[i].z)) for i in range(n)]
    half = n // 2
    lo = min(range(2, half), key=lambda i: belly[i].x); hi = n - 1 - lo
    if T == 1: run = [a.lerp(b, q) for q in np.linspace(0, 1, 30)]
    else: run = [a] + belly[4:lo] + [belly[lo].lerp(belly[hi], q) for q in np.linspace(0, 1, 30)] + belly[hi + 1:n - 4] + [b]
    sx = run[len(run) // 2].x
    st = sweep('string', [tuple(p) for p in run], lambda t: 0.0013, lambda t: 0.0013, n=8, round_ends=0.001)
    parts.append(set_mat(st, sm_))
    sv = sweep('serving', [(sx, 0, z) for z in np.linspace(-0.06, 0.07, 10)], lambda t: 0.0019, lambda t: 0.0019, n=10, round_ends=0.001)
    parts.append(set_mat(sv, sm_))
    for e in (a, b):
        lp = lathe('loop', [(0.0, -0.003)] + [(0.0026 * math.sin(q), -0.003 * math.cos(q)) for q in np.linspace(0.3, math.pi - 0.3, 6)] + [(0.0, 0.003)], 12)
        xform(lp, tuple(e), scale=(1.0, 2.6, 1.6)); parts.append(set_mat(lp, sm_))
    ob = join(parts, 'Bow')
    return ob, {'Grip': (0, 0, 0), 'StringTop': tuple(b), 'StringBottom': tuple(a), 'Nock': (sx, 0, 0.02), 'ArrowRest': (0.0, 0.0, gl / 2 + 0.008)}


if __name__ == '__main__':
    T = int(sys.argv[1]); outroot = sys.argv[2] if len(sys.argv) > 2 else '/home/user/gear/out'
    reset(); ob, socks = build(T)
    finish_piece(ob, f"Bow_T{T}_{TIER[T]}", outroot, socks, res=2048, glow=GLOW_STR[T])
