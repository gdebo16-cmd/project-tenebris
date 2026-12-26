"""Hand axe and battle axe, four tiers each. Run: python3 axe.py <hand|battle> <1-4> [outroot]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import mats as M
from mats import G
from common import *
from sword import grip, crystal, ball

KIND = {'hand':   dict(name='HandAxe', z0=-0.13, z1=0.33, rx=0.0165, ry=0.0120, s=1.0, grip=0.13),
        'battle': dict(name='BattleAxe', z0=-0.30, z1=0.62, rx=0.0185, ry=0.0140, s=1.42, grip=0.26)}


def sm(x, a, b):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def head(name, zh, s, T, kind):
    #                 poll x, bit x, eye h, top rise, beard drop, hook, bulge
    shp = {('hand', 1): (-0.030, 0.105, 0.050, 0.012, 0.030, 0.000, 0.010),
           ('hand', 2): (-0.030, 0.115, 0.046, 0.018, 0.052, 0.012, 0.012),
           ('hand', 3): (-0.028, 0.120, 0.042, 0.030, 0.070, 0.026, 0.014),
           ('hand', 4): (-0.026, 0.125, 0.040, 0.050, 0.078, 0.020, 0.020),
           ('battle', 1): (-0.024, 0.100, 0.040, 0.022, 0.040, 0.004, 0.010),
           ('battle', 2): (-0.024, 0.108, 0.038, 0.030, 0.062, 0.016, 0.012),
           ('battle', 3): (-0.022, 0.112, 0.036, 0.046, 0.082, 0.030, 0.014),
           ('battle', 4): (-0.020, 0.116, 0.034, 0.072, 0.090, 0.022, 0.020)}[(kind, T)]
    xp, xb, he, top, beard, hook, bulge = [v * s for v in shp]
    ue = (0 - xp) / (xb - xp)
    th_eye, th_mid, th_b = 0.0150 * s ** 0.5 + 0.004, 0.0048 * s ** 0.5, 0.0021
    def fn(u, v):
        e = sm(u, ue + 0.10, 1.0)
        zt = he / 2 + top * e ** 1.7
        zb_ = -he / 2 - beard * e ** 1.35
        x = xp + (xb - xp) * u + bulge * (4 * v * (1 - v)) * u ** 3 - hook * (1 - v) ** 2 * e
        if T >= 3: x += hook * 0.5 * v ** 3 * e          # upper horn leans forward
        z = zb_ + (zt - zb_) * v
        thu = th_mid + (th_eye - th_mid) * math.exp(-((u - ue) / 0.17) ** 2)
        k = sm(u, 0.42, 0.86); thu = thu * (1 - k) + th_b * k
        if u > 0.86: thu = th_b * (1 - u) / 0.14
        rnd = min(1.0, (1 - abs(2 * v - 1)) / 0.07) ** 0.5
        return (x, 0, zh + z), (0, 1, 0), max(thu * rnd, 0.00008)
    def at(u, v):
        return dict(grind=max(0.0, (u - 0.86) / 0.14), bv=abs(2 * v - 1), bu=u)
    return plate(name, fn, nu=56, nv=36, attrs_fn=at), (xp, xb, he, ue)


def head_mat(T, zh, xp, xb):
    g = G('head')
    d = head_steel(g, T)
    glow = None
    if T >= 2:
        bv, bu = g.attr('bv'), g.attr('bu')
        line = g.mul(g.mul(g.step(bv, 0.715, 0.728), g.step(bv, 0.825, 0.812)), g.mul(g.step(bu, 0.315, 0.325), g.step(bu, 0.825, 0.815)))
        line = g.mx(line, g.mul(g.mul(g.step(bu, 0.772, 0.780), g.step(bu, 0.825, 0.815)), g.step(bv, 0.812, 0.80)))
        if T >= 3:
            zone = g.mul(g.mul(g.step(bv, 0.34, 0.37), g.step(bv, 0.71, 0.69)), g.mul(g.step(bu, 0.36, 0.40), g.step(bu, 0.77, 0.75)))
            d = M.gild(g, d, zone, inlay_metal(g, T), 95.0)
        d = M.layer(g, d, inlay_metal(g, T), line)
        rune = M.ogham(g, g.sub(g.z, zh), g.x, cell=0.0085, stem=0.0007, tick=0.0072, seed=T * 3.0, across=True)
        rune = g.mul(rune, g.mul(g.step(g.x, xp + (xb - xp) * 0.36, xp + (xb - xp) * 0.39), g.step(g.x, xp + (xb - xp) * 0.74, xp + (xb - xp) * 0.71)))
        d['base'] = g.col(rune, d['base'], (0.02, 0.02, 0.025)); d['h'] = g.sub(d['h'], g.mul(rune, 0.14))
        glow = rune
    return g.finish(d['base'], d['rough'], d['metal'], d['h'], glow=glow, glow_col=GLOW[T], glow_str=GLOW_STR[T])


def build(kind, T):
    K = KIND[kind]; s = K['s']
    z0, z1, rx, ry = K['z0'], K['z1'], K['rx'], K['ry']
    parts = []
    fit = fitting_mat(T, 'z'); wood = haft_mat(T)
    zh = z1 - 0.045 * s
    h, (xp, xb, he, ue) = head('head', zh, s, T, kind)
    hm = head_mat(T, zh, xp, xb); parts.append(set_mat(h, hm))
    hf = haft('haft', z0, z1, rx, ry, butt=[0.30, 0.22, 0.12, 0.10][T - 1], curve=0.004 * s if T <= 2 else 0.0)
    parts.append(set_mat(hf, wood))
    if T == 1:   # the iron wedge that locks the head on
        w = sweep('wedge', [(-rx * 0.6, 0, z1 + 0.0015), (rx * 0.6, 0, z1 + 0.0015)], lambda t: 0.0016, lambda t: 0.002, n=8, round_ends=0.0006)
        parts.append(set_mat(w, fit))
    else:        # collar under the head and a cap on top
        for zz, k in ((zh - he / 2 - 0.006, 1.0), (zh + he / 2 + 0.004, 0.9)):
            c = lathe('collar', fillet([(rx * 0.9, -0.006 * k), (rx * 1.30, -0.006 * k), (rx * 1.36, 0), (rx * 1.30, 0.006 * k), (rx * 0.9, 0.006 * k)], 0.0015), 40, squash=(1, ry / rx * 1.05))
            xform(c, (0, 0, zz)); parts.append(set_mat(c, fit))
        cap = lathe('cap', fillet([(rx * 1.05, 0), (rx * 1.05, 0.006), (rx * 0.6, 0.012), (0.0, 0.0135)], 0.002), 32, squash=(1, ry / rx))
        xform(cap, (0, 0, z1 - 0.004)); parts.append(set_mat(cap, fit))
        # langets down the haft, riveted
        Ll = 0.11 * s
        for sy in (-1, 1):
            p = [(0, sy * (ry * 1.02 + 0.0012), zh - he / 2 - 0.008 - Ll * a) for a in np.linspace(0, 1, 12)]
            lg = sweep('langet', p, lambda t: rx * 0.55 * (1 - 0.5 * t), lambda t: 0.0014, n=12, power=4, round_ends=0.004, up=(1, 0, 0))
            parts.append(set_mat(lg, fit))
            rv = rivets('riv', [((0, sy * (ry * 1.02 + 0.0026), zh - he / 2 - 0.02 - Ll * a), (0, sy, 0)) for a in (0.1, 0.45, 0.8)], 0.0028, 0.0016)
            parts.append(set_mat(rv, fit))
    if T >= 3:   # back spike and a stone in the cheek
        p = [(xp + 0.004 - 0.060 * s * a, 0, zh + 0.012 * s * a * a) for a in np.linspace(0, 1, 12)]
        sp = sweep('spike', p, lambda t: 0.0075 * (1 - t) ** 0.8 + 0.0004, lambda t: 0.012 * s * (1 - t) ** 0.9 + 0.0004, n=8, round_ends=0.0008, sharp_cols=(0, 2, 4, 6))
        parts.append(set_mat(sp, hm))
        for sy in (-1, 1):
            yy = 0.0150 * s ** 0.5 + 0.004
            c = crystal('gem', (0, 0, 0), 0.0075 * s ** 0.5, 0.005, 8, 0.6)
            xform(c, (0, sy * (yy - 0.0005), zh), (sy * -math.pi / 2, 0, 0)); parts.append(set_mat(c, M.gem('gem%d' % sy, GLOW[T], 3.0)))
            bz = lathe('bezel', fillet([(0.0072, -0.001), (0.0100, -0.001), (0.0100, 0.0014), (0.0080, 0.0020)], 0.0005), 20)
            xform(bz, (0, sy * (yy - 0.0012), zh), (sy * -math.pi / 2, 0, 0))
            parts.append(set_mat(bz, fit))
    # grip
    gl = K['grip']
    style = ['strap', 'strap', 'cord', 'wire'][T - 1]
    gp = grip('grip', -gl / 2, gl / 2, rx * 1.10, ry * 1.13, style, [0.013, 0.010, 0.0032, 0.0021][T - 1], [0.0010, 0.0008, 0.0011, 0.0008][T - 1], swell=0.02)
    parts.append(set_mat(gp, grip_mat(T)))
    if T >= 2:
        for zz in (-gl / 2 - 0.002, gl / 2 + 0.002):
            fr = lathe('ferrule', fillet([(rx * 0.9, -0.004), (rx * 1.2, -0.004), (rx * 1.25, 0.0), (rx * 1.2, 0.004), (rx * 0.9, 0.004)], 0.0012), 40, squash=(1, ry / rx * 1.04))
            xform(fr, (0, 0, zz)); parts.append(set_mat(fr, fit))
        bc = lathe('buttcap', fillet([(0.0, -0.012), (rx * 0.8, -0.011), (rx * 1.38, -0.004), (rx * 1.38, 0.006), (rx * 1.2, 0.010)], 0.002), 32, squash=(1, ry / rx))
        xform(bc, (0, 0, z0 + 0.004)); parts.append(set_mat(bc, fit))
    ob = join(parts, K['name'])
    socks = {'Grip': (0, 0, 0), 'Base': (xb * 0.8, 0, zh - he * 0.8), 'Tip': (xb, 0, zh + he * 0.4), 'Pommel': (0, 0, z0)}
    return ob, socks


if __name__ == '__main__':
    kind, T = sys.argv[1], int(sys.argv[2])
    outroot = sys.argv[3] if len(sys.argv) > 3 else '/home/user/gear/out'
    reset()
    ob, socks = build(kind, T)
    finish_piece(ob, f"{KIND[kind]['name']}_T{T}_{TIER[T]}", outroot, socks, res=2048, glow=GLOW_STR[T], low_mats=('haft',))
