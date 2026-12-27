"""Hip quiver, four tiers, to go with the four bows. Its mouth is at zero and it runs along +Z, like the scabbards; +Y is the side on her hip.
Run: python3 quiver.py <1-4> [outroot]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import mats as M
from mats import G
from common import *
from scabbard import section, body_mat, thread_mat, lining_mat
from sword import crystal

LEN = 0.47; N = 72
ang = [2 * math.pi * i / N for i in range(N)]
A = lambda z: 0.052 - 0.016 * (z / LEN) ** 0.9            # half width, front to back
B = lambda z: 0.032 - 0.006 * (z / LEN)                   # half depth, her side to the outside


def build(T):
    parts = []; fit = fitting_mat(T, 'z'); lea = body_mat(T)
    slant = lambda a: -0.020 * (0.5 + 0.5 * math.cos(a)) + 0.0   # the mouth rises towards +X, her front
    def shell(name, z0, z1, off, rows, top=None, wave=None, inner=False):
        P = []
        for u in np.linspace(0, 1, rows):
            row = []
            for a in ang:
                t0 = z0 + (top(a) if top else 0); t1 = z1 + (wave(a) if wave else 0)
                z = t0 + (t1 - t0) * u; o = off(u) if callable(off) else off
                x, y = section(a, A(max(z, 0)) + o, B(max(z, 0)) + o, 2.5); row.append((x, y, z))
            P.append(row)
        return P
    stamp = [0.0, 0.0008, 0.0010, 0.0011][T - 1]
    body = shell('body', 0.0, LEN, 0.0, 110, top=slant)
    if stamp:                                              # two raised ribs down the outside
        for r in body:
            for i, a in enumerate(ang):
                q = sum(math.exp(-((math.degrees(a) - c) / 3.2) ** 2) for c in (238, 302)); x, y, z = r[i]
                if 0.06 < z < LEN - 0.07: r[i] = (x * (1 + stamp / 0.05 * q), y - stamp * 1.4 * q, z)
    parts.append(set_mat(grid_obj('body', body, True, None, 'fan'), lea))
    lin = shell('lining', 0.0, 0.30, -0.0035, 20, top=slant); lo = grid_obj('lining', lin, True, None, 'fan'); lo.data.flip_normals(); parts.append(set_mat(lo, lining_mat()))
    # rim: a rolled edge that follows the slanted mouth
    for off, r, mat in ((-0.0015, 0.0042, fit if T > 1 else grip_mat(T, 'rim')),):
        path = [(lambda q: (q[0], q[1], slant(a)))(section(a, A(0) + off, B(0) + off, 2.5)) for a in ang]
        parts.append(set_mat(sweep('rim', path, lambda t: r, lambda t: r * 0.95, n=14, closed=True, up=(0, 0, 1)), mat))
    # collar under the mouth, bands, and the shoe at the bottom
    def sleeve(z0, z1, off, top=None, wave=None, mat=fit, rows=18):
        P = shell('s', z0, z1, lambda u: off * (1 if 0.0 < u < 1.0 else 0.0), rows, top, wave)
        edge = lambda k, o: [(lambda q: (q[0], q[1], P[k][i][2]))(section(a, A(max(P[k][i][2], 0)) + o, B(max(P[k][i][2], 0)) + o, 2.5)) for i, a in enumerate(ang)]
        P = [edge(0, -0.001), edge(0, off * 0.75)] + P[1:-1] + [edge(-1, off * 0.75), edge(-1, -0.001)]
        parts.append(set_mat(grid_obj('sleeve', P, True, None, None), mat))
    scallop = {1: lambda a: 0.0, 2: lambda a: 0.012 * abs(math.sin(a)) ** 1.5, 3: lambda a: 0.020 * abs(math.sin(a)) ** 2.5, 4: lambda a: 0.024 * abs(math.sin(a)) ** 2 * (0.75 + 0.25 * math.cos(6 * a))}[T]
    strap = grip_mat(T, 'strapmat')
    sleeve(0.004, 0.040, 0.0016, slant, scallop, fit if T > 1 else strap)
    sleeve(LEN - [0.045, 0.060, 0.070, 0.085][T - 1], LEN - 0.001, 0.0016, (lambda a: -scallop(a)) if T > 1 else None, None, fit)
    foot = [[(lambda q: (q[0] * s, q[1] * s, LEN + dz))(section(a, A(LEN) + 0.0016, B(LEN) + 0.0016, 2.5)) for a in ang] for s, dz in ((1.0, -0.004), (0.99, 0.0015), (0.93, 0.0050), (0.75, 0.0075), (0.4, 0.0088))]
    parts.append(set_mat(grid_obj('foot', foot, True, None, 'fan'), fit))
    for z in ([0.17, 0.30], [0.16, 0.31], [0.15, 0.24, 0.33], [0.14, 0.22, 0.30])[T - 1]:
        sleeve(z, z + 0.017, 0.0022, None, None, strap, 8)
        # a small buckle on the outside of each strap
        y = -(B(z) + 0.0040); w = 0.0125
        bk = sweep('buckle', [(w * c, y, z + 0.0085 + 0.0118 * s) for c, s in ((-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0))], lambda t: 0.0014, lambda t: 0.0014, n=10, closed=True, up=(0, 1, 0))
        parts.append(set_mat(bk, fit))
        parts.append(set_mat(sweep('tongue', [(0.0 + w * q, y - 0.0012, z + 0.0085) for q in np.linspace(-1, 1, 6)], lambda t: 0.0011, lambda t: 0.0013, n=8, round_ends=0.0008), fit))
    # two hangers on her side, up to the belt
    for x in (-0.030, 0.030):
        p = [(x, B(0.07) + 0.0030, 0.085), (x, B(0.03) + 0.0040, 0.030), (x, B(0) + 0.0060, -0.015), (x * 0.92, B(0) + 0.0085, -0.055), (x * 0.86, B(0) + 0.0115, -0.082)]
        q = [Vector(a).lerp(Vector(b), t) for a, b in zip(p, p[1:]) for t in np.linspace(0, 1, 7)[:-1]] + [Vector(p[-1])]
        hs = sweep('hanger', [tuple(v) for v in q], lambda t: 0.0015, lambda t: 0.0095, n=16, power=5.0, round_ends=0.002); parts.append(set_mat(hs, strap))
        parts.append(set_mat(rivets('rivets', [((x, B(0.07) + 0.0044, z), (0, 1, 0)) for z in (0.040, 0.078)], 0.0036, 0.0016), fit))
        for s in (0,):
            lp = sweep('loop', [(x * 0.86 + 0.0135 * c, B(0) + 0.0125, -0.088 + 0.0075 * sn) for c, sn in ((-1, -1), (0, -1.05), (1, -1), (1.05, 0), (1, 1), (0, 1.05), (-1, 1), (-1.05, 0))], lambda t: 0.0019, lambda t: 0.0019, n=10, closed=True, up=(0, 1, 0)); parts.append(set_mat(lp, fit))
    if T >= 3:
        c = crystal('gem', (0, 0, 0), 0.0085, 0.0052, 8, 0.6); xform(c, (0, -(B(0.03) + 0.0022), 0.022), (math.pi / 2, 0, 0)); parts.append(set_mat(c, M.gem('gem', GLOW[T], 3.0)))
        bz = lathe('bezel', fillet([(0.0080, -0.001), (0.0112, -0.001), (0.0112, 0.0018), (0.0088, 0.0026)], 0.0006), 24); xform(bz, (0, -(B(0.03) + 0.0014), 0.022), (math.pi / 2, 0, 0)); parts.append(set_mat(bz, fit))
    return join(parts, 'Quiver'), {'Mouth': (0, 0, 0), 'Belt': (0, B(0) + 0.0125, -0.088)}


if __name__ == '__main__':
    T = int(sys.argv[1]); outroot = sys.argv[2] if len(sys.argv) > 2 else 'out'
    reset(); ob, socks = build(T)
    finish_piece(ob, f"Quiver_T{T}_{TIER[T]}", outroot, socks, res=2048, glow=GLOW_STR[T] or 1.0)
