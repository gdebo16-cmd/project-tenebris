"""War hammer, four tiers. Run: python3 hammer.py <1-4> [outroot]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import mats as M
from mats import G
from common import *
from sword import grip, crystal, ball

Z0, Z1, RX, RY = -0.17, 0.50, 0.0170, 0.0135


def body(name, zh, prof, n=28, power=7.0, sharp=(), rot=0.0):
    """prof: [(x, half y, half z), ...] along X."""
    xs = [p[0] for p in prof]
    L = xs[-1] - xs[0]
    path = [(xs[0] + L * i / 60.0, 0, zh) for i in range(61)]
    X = lambda t: xs[0] + L * t
    return sweep(name, path, lambda t: float(np.interp(X(t), xs, [p[1] for p in prof])),
                 lambda t: float(np.interp(X(t), xs, [p[2] for p in prof])), n=n, power=power,
                 round_ends=0.0022, sharp_cols=sharp, rot=rot)


def build(T):
    parts = []
    fit = fitting_mat(T, 'x'); wood = haft_mat(T)
    zh = Z1 - 0.040
    g = G('head'); d = head_steel(g, T, grind=None)
    glow = None
    if T >= 2:
        rune = M.ogham(g, g.sub(g.z, zh), g.x, cell=0.0085, stem=0.0007, tick=0.0075, seed=T * 5.0, across=True)
        rune = g.mul(rune, g.mul(g.step(g.x, 0.020, 0.023), g.step(g.x, 0.060, 0.057)))
        d['base'] = g.col(rune, d['base'], (0.02, 0.02, 0.025)); d['h'] = g.sub(d['h'], g.mul(rune, 0.14)); glow = rune
    hm = g.finish(d['base'], d['rough'], d['metal'], d['h'], glow=glow, glow_col=GLOW[T], glow_str=GLOW_STR[T], bevel=0.0014)
    if T == 1:      # square head, cross peen behind
        prof = [(-0.062, 0.0030, 0.0185), (-0.030, 0.0150, 0.0180), (-0.020, 0.0170, 0.0180), (0.022, 0.0170, 0.0180),
                (0.030, 0.0195, 0.0205), (0.052, 0.0195, 0.0205)]
        parts.append(set_mat(body('head', zh, prof), hm))
        bands = []
    elif T == 2:    # eight-sided head, pick behind
        prof = [(-0.085, 0.0012, 0.0012), (-0.030, 0.0100, 0.0110), (-0.022, 0.0165, 0.0175), (0.022, 0.0165, 0.0175),
                (0.030, 0.0140, 0.0150), (0.044, 0.0140, 0.0150), (0.050, 0.0200, 0.0210), (0.068, 0.0200, 0.0210)]
        parts.append(set_mat(body('head', zh, prof, n=8, power=2.0, sharp=range(8), rot=math.pi / 8), hm))
        bands = [(-0.022, 0.022, 0.0180, 0.0190)]
    elif T == 3:    # waisted head with a hooked beak
        prof = [(-0.030, 0.0105, 0.0115), (-0.022, 0.0170, 0.0180), (0.022, 0.0170, 0.0180), (0.030, 0.0125, 0.0135),
                (0.046, 0.0125, 0.0135), (0.054, 0.0215, 0.0225), (0.074, 0.0225, 0.0235)]
        parts.append(set_mat(body('head', zh, prof, n=8, power=2.0, sharp=range(8), rot=math.pi / 8), hm))
        p = [(-0.026 - 0.085 * a, 0, zh - 0.030 * a ** 2.2) for a in np.linspace(0, 1, 16)]
        parts.append(set_mat(sweep('beak', p, lambda t: 0.0100 * (1 - t) ** 0.8 + 0.0004, lambda t: 0.0115 * (1 - t) ** 0.8 + 0.0004, n=8,
                                   round_ends=0.0008, sharp_cols=(0, 2, 4, 6)), hm))
        bands = [(-0.022, 0.022, 0.0188, 0.0198), (0.050, 0.056, 0.0232, 0.0242)]
    else:           # two flared faces, crowned
        prof = [(-0.078, 0.0230, 0.0240), (-0.058, 0.0220, 0.0230), (-0.050, 0.0125, 0.0135), (-0.030, 0.0125, 0.0135),
                (-0.022, 0.0175, 0.0185), (0.022, 0.0175, 0.0185), (0.030, 0.0125, 0.0135), (0.050, 0.0125, 0.0135),
                (0.058, 0.0220, 0.0230), (0.078, 0.0230, 0.0240)]
        parts.append(set_mat(body('head', zh, prof, n=8, power=2.0, sharp=range(8), rot=math.pi / 8), hm))
        bands = [(-0.022, 0.022, 0.0192, 0.0202), (0.054, 0.060, 0.0238, 0.0248), (-0.060, -0.054, 0.0238, 0.0248)]
    for x0, x1, wy, hz in bands:
        for xa, xb_ in ((x0, x0 + 0.006), (x1 - 0.006, x1)) if x1 - x0 > 0.02 else ((x0, x1),):
            b = body('band', zh, [(xa, wy, hz), (xb_, wy, hz)], n=8, power=2.0, sharp=range(8), rot=math.pi / 8)
            parts.append(set_mat(b, fit))
    if T >= 2:      # four studs on the striking face
        xf = 0.068 if T == 2 else 0.074 if T == 3 else 0.078
        for sx in ((1,) if T < 4 else (1, -1)):
            for a, b_ in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                st = flat(lathe('stud', [(0.0052, 0.0), (0.0, 0.0050)], 4)); xform(st, (0, 0, 0), (0, sx * math.pi / 2, 0))
                xform(st, (sx * (xf + 0.0015), a * 0.0085, zh + b_ * 0.0090)); parts.append(set_mat(st, hm))
    if T >= 3:      # top spike, and stones in the cheeks
        tp = lathe('topspike', fillet([(0.0115, 0.0), (0.0125, 0.006), (0.0070, 0.014), (0.0045, 0.040), (0.0, 0.075 if T == 3 else 0.095)], 0.002, 3), 8, sharp_cols=range(8))
        xform(tp, (0, 0, Z1 - 0.004)); parts.append(set_mat(tp, fit if T == 4 else hm))
        for sy in (-1, 1):
            c = crystal('gem', (0, 0, 0), 0.0085 if T == 3 else 0.0105, 0.006, 8, 0.6)
            xform(c, (0, sy * 0.0185, zh), (sy * -math.pi / 2, 0, 0)); parts.append(set_mat(c, M.gem('gem%d' % sy, GLOW[T], 3.2)))
            r0 = 0.0082 if T == 3 else 0.0102
            bz = lathe('bezel', fillet([(r0, -0.001), (r0 + 0.003, -0.001), (r0 + 0.003, 0.0016), (r0 + 0.0008, 0.0022)], 0.0005), 24)
            xform(bz, (0, sy * 0.0180, zh), (sy * -math.pi / 2, 0, 0)); parts.append(set_mat(bz, fit))
    # haft and its furniture
    parts.append(set_mat(haft('haft', Z0, Z1 - (0.0 if T == 1 else 0.012), RX, RY, butt=[0.22, 0.16, 0.10, 0.10][T - 1], n=8 if T >= 3 else 20,
                              power=2.0 if T >= 3 else 2.3), wood))
    for sy in (-1, 1):
        Ll = [0.10, 0.16, 0.20, 0.22][T - 1]
        p = [(0, sy * (RY * 1.0 + 0.0012), zh - 0.024 - Ll * a) for a in np.linspace(0, 1, 12)]
        parts.append(set_mat(sweep('langet', p, lambda t: RX * 0.6 * (1 - 0.5 * t), lambda t: 0.0015, n=12, power=4, round_ends=0.004, up=(1, 0, 0)), fit))
        parts.append(set_mat(rivets('riv', [((0, sy * (RY + 0.0027), zh - 0.036 - Ll * a), (0, sy, 0)) for a in (0.05, 0.4, 0.78)], 0.0030, 0.0017), fit))
    if T >= 2:
        c = lathe('collar', fillet([(RX * 0.9, -0.007), (RX * 1.32, -0.007), (RX * 1.4, 0), (RX * 1.32, 0.007), (RX * 0.9, 0.007)], 0.0015), 40, squash=(1, RY / RX * 1.05))
        xform(c, (0, 0, zh - 0.026)); parts.append(set_mat(c, fit))
        bc = lathe('buttcap', fillet([(0.0, -0.014), (RX * 0.7, -0.013), (RX * 1.34, -0.004), (RX * 1.34, 0.008), (RX * 1.15, 0.012)], 0.002), 32, squash=(1, RY / RX))
        xform(bc, (0, 0, Z0 + 0.004)); parts.append(set_mat(bc, fit))
        cap = lathe('cap', fillet([(RX * 1.12, -0.006), (RX * 1.12, 0.005), (RX * 0.7, 0.011), (0.0, 0.012)], 0.002), 32, squash=(1, RY / RX * 1.05))
        xform(cap, (0, 0, Z1 - 0.010)); parts.append(set_mat(cap, fit))
    gl = 0.14
    gp = grip('grip', -gl / 2, gl / 2, RX * 1.10, RY * 1.13, ['strap', 'strap', 'cord', 'wire'][T - 1], [0.013, 0.010, 0.0032, 0.0021][T - 1],
              [0.0010, 0.0008, 0.0011, 0.0008][T - 1], swell=0.03)
    parts.append(set_mat(gp, grip_mat(T)))
    if T >= 2:
        for zz in (-gl / 2 - 0.002, gl / 2 + 0.002):
            fr = lathe('ferrule', fillet([(RX * 0.9, -0.004), (RX * 1.2, -0.004), (RX * 1.25, 0.0), (RX * 1.2, 0.004), (RX * 0.9, 0.004)], 0.0012), 40, squash=(1, RY / RX * 1.04))
            xform(fr, (0, 0, zz)); parts.append(set_mat(fr, fit))
    ob = join(parts, 'Hammer')
    return ob, {'Grip': (0, 0, 0), 'Base': (0, 0, zh), 'Tip': (0.07, 0, zh), 'Pommel': (0, 0, Z0)}


if __name__ == '__main__':
    T = int(sys.argv[1]); outroot = sys.argv[2] if len(sys.argv) > 2 else '/home/user/gear/out'
    reset(); ob, socks = build(T)
    finish_piece(ob, f"Hammer_T{T}_{TIER[T]}", outroot, socks, res=2048, glow=GLOW_STR[T], low_mats=('haft',))
