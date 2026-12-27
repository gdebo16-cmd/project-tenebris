"""Arrow, four tiers, to go with the four bows. Built along Z with its nock at zero, saved along X (the way it flies).
Run: python3 arrow.py <1-4> [outroot]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from lib import *
import mats as M
from mats import G
from common import *
from sword import crystal

L = 0.74                       # nock to tip
HEAD = [0.052, 0.062, 0.066, 0.074]
R = 0.0040


def feather_mat(T, dark=False):
    g = G('feather%d' % dark)
    a, b = [((0.20, 0.17, 0.14), (0.42, 0.38, 0.32)), ((0.55, 0.55, 0.53), (0.80, 0.79, 0.75)),
            ((0.020, 0.018, 0.028), (0.055, 0.045, 0.085)), ((0.62, 0.52, 0.34), (0.88, 0.82, 0.68))][T - 1]
    if dark: a, b = [((0.05, 0.04, 0.035), (0.12, 0.09, 0.07)), ((0.03, 0.06, 0.16), (0.06, 0.13, 0.32)),
                     ((0.10, 0.03, 0.22), (0.22, 0.08, 0.42)), ((0.30, 0.10, 0.03), (0.55, 0.22, 0.06))][T - 1]
    r = g.m('SQRT', g.add(g.mul(g.x, g.x), g.mul(g.y, g.y)))
    barb = g.m('SINE', g.mul(g.sub(g.z, g.mul(r, -0.9)), 5200.0))
    big = g.noise(g.co, 90.0, 3, 0.6)
    base = g.col(g.sat(g.add(g.mul(big, 0.8), g.mul(barb, 0.18))), a, b)
    return g.finish(base, 0.78, 0.0, g.mul(barb, 0.05), bevel=0.0002)


def feather(ang, z0, z1, h, T):
    """A trimmed vane: low at the front, full behind, cut slanting at the nock end."""
    n, m = 26, 7; V, F = [], []
    top = lambda t: h * (math.sin(math.pi * min(1.0, 0.5 * (1 - t) / 0.62)) ** 0.75 if t > 0.38 else 1.0) * min(1.0, 0.35 + t / 0.13)
    if T == 1: top = lambda t: h * max(0.10, (1 - t) ** 0.55) * min(1.0, 0.5 + t / 0.10)
    if T == 4: top = lambda t: h * max(0.06, math.sin(math.pi * (1 - t) ** 0.62) ** 0.6) * (1 + 0.05 * math.sin(26 * t))
    for side in (1, -1):
        for i in range(n):
            t = i / (n - 1); a = ang + 0.10 * t                      # a slight turn makes an arrow spin
            for j in range(m):
                s = j / (m - 1); r = R * 0.85 + top(t) * s
                z = z0 + (z1 - z0) * t - 0.35 * top(t) * s           # the barbs lean back
                th = side * 0.00042 * (1 - 0.6 * s)
                V.append((r * math.cos(a) - th * math.sin(a), r * math.sin(a) + th * math.cos(a), z))
    k = n * m
    for i in range(n - 1):
        for j in range(m - 1):
            q = [i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j]
            F.append(q[::-1]); F.append([k + v for v in q])
    rim = [j for j in range(m)] + [i * m + m - 1 for i in range(1, n)] + [(n - 1) * m + j for j in range(m - 2, -1, -1)]
    for a, b in zip(rim, rim[1:]): F.append([a, b, k + b, k + a])
    ob = new_obj('feather', V, F); fix_normals(ob); return ob


def build(T):
    parts = []; hl = HEAD[T - 1]; zs = L - hl
    shaft = sweep('shaft', [(0, 0, z) for z in np.linspace(0.006, zs + 0.012, 60)], lambda t: R * (1 - 0.12 * abs(2 * t - 1) ** 3), lambda t: R * (1 - 0.12 * abs(2 * t - 1) ** 3), n=20, round_ends=0.001)
    parts.append(set_mat(shaft, haft_mat(T, 'shaft')))
    fit = fitting_mat(T, 'z')
    # nock: a collar and two prongs that take the string
    g = G('horn'); d = M.wood(g, tint=[(0.10, 0.085, 0.07), (0.62, 0.56, 0.44), (0.03, 0.03, 0.035), (0.70, 0.62, 0.48)][T - 1], rough=0.35, polish=0.8); horn = g.finish(d['base'], d['rough'], 0.0, d['h'], bevel=0.0003)
    parts.append(set_mat(lathe('nock', fillet([(0.0, 0.0062), (R * 1.10, 0.0062), (R * 1.18, 0.010), (R * 1.12, 0.020), (R * 0.9, 0.0215)], 0.0004), 20), horn))
    for s in (1, -1):
        pr = sweep('prong', [(s * (0.0030 + 0.0002 * math.sin(math.pi * q)), 0, 0.0085 - 0.0095 * q) for q in np.linspace(0, 1, 8)], lambda t: 0.0030 * (1 - 0.35 * t), lambda t: 0.00115 * (1 - 0.3 * t), n=12, round_ends=0.0008)
        parts.append(set_mat(pr, horn))
    # feathers, tied down at both ends
    z0, z1, h = 0.034, [0.128, 0.134, 0.138, 0.150][T - 1], [0.0125, 0.0135, 0.0145, 0.0160][T - 1]
    fm = [feather_mat(T), feather_mat(T, True)]
    for i in range(3):
        parts.append(set_mat(feather(math.pi / 2 + i * 2 * math.pi / 3, z0, z1, h, T), fm[1 if i == 0 else 0]))
    g = G('thread'); tw = g.m('SINE', g.mul(g.z, 9000.0))
    col = [(0.30, 0.22, 0.12), (0.10, 0.16, 0.34), (0.16, 0.07, 0.30), (0.62, 0.42, 0.12)][T - 1]
    thread = g.finish(g.col(g.step(tw, -0.4, 0.7), tuple(c * 0.45 for c in col), col), 0.65, 0.0, g.mul(tw, 0.12), bevel=0.0002)
    for a, b in ((z0 - 0.009, z0 + 0.003), (z1 - 0.004, z1 + 0.009), (zs - 0.016, zs - 0.002)):
        n = 14; prof = [(R * 0.9, a)] + [(R * 1.0 + 0.00055 + 0.00018 * math.sin(2 * math.pi * q * (n / 2)), a + (b - a) * q) for q in np.linspace(0, 1, n * 2)] + [(R * 0.9, b)]
        parts.append(set_mat(lathe('thread', prof, 20), thread))
    if T >= 2:
        for z in ([0.165], [0.170, 0.178], [0.180, 0.189, 0.198])[T - 2]:
            parts.append(set_mat(lathe('band', fillet([(R * 0.9, z), (R * 1.16, z), (R * 1.16, z + 0.0035), (R * 0.9, z + 0.0035)], 0.0005), 20), fit))
    # head: a socket and a leaf-shaped blade with a ridge; the higher tiers get barbs
    g = G('head'); d = head_steel(g, T, axis='z'); steel = g.finish(d['base'], d['rough'], d['metal'], d['h'], bevel=0.0003)
    parts.append(set_mat(lathe('socket', fillet([(R * 0.9, zs - 0.004), (R * 1.32, zs - 0.004), (R * 1.32, zs - 0.0015), (R * 1.12, zs + 0.002), (R * 0.95, zs + 0.016), (0.0008, zs + 0.028)], 0.0005), 20), fit if T > 1 else steel))
    W = [0.0085, 0.0100, 0.0105, 0.0120][T - 1]
    def w(t):
        up = min(1.0, t / 0.28)
        return W * (0.30 + 0.70 * math.sin(math.pi / 2 * up)) * (1 - max(0.0, (t - 0.28) / 0.72) ** [1.5, 1.35, 1.2, 1.1][T - 1]) + 0.00015
    bl = sweep('blade', [(0, 0, z) for z in np.linspace(zs + 0.006, L, 34)], lambda t: 0.0021 * (1 - 0.85 * t) + 0.0001, w, n=16, power=1.05, sharp_cols=(0, 4, 8, 12))
    parts.append(set_mat(bl, steel))
    if T >= 3:
        for s in (1, -1):
            p = [(s * (W * 0.55 + 0.0075 * q ** 1.2), 0, zs + 0.024 - 0.021 * q) for q in np.linspace(0, 1, 12)]
            parts.append(set_mat(sweep('barb', p, lambda t: 0.0011 * (1 - t) + 0.00015, lambda t: 0.0036 * (1 - t) ** 0.8 + 0.00015, n=10, power=1.2), steel))
        for s in (1, -1):
            c = crystal('gem', (0, 0, 0), 0.0021, 0.0018, 8, 0.6); xform(c, (0, s * R * 1.22, zs + 0.0005), (s * -math.pi / 2, 0, 0)); parts.append(set_mat(c, M.gem('gem%d' % s, GLOW[T], 3.0)))
    return join(parts, 'Arrow'), {'Nock': (0, 0, 0), 'Tip': (0, 0, L)}


if __name__ == '__main__':
    T = int(sys.argv[1]); outroot = sys.argv[2] if len(sys.argv) > 2 else 'out'
    reset(); ob, socks = build(T)
    lib.BEND = lambda v: Vector((v[2], v[1], -v[0]))        # stands up while it is baked, then lies along X
    finish_piece(ob, f"Arrow_T{T}_{TIER[T]}", outroot, socks, res=1024, glow=GLOW_STR[T] or 1.0)
