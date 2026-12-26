"""Spear, four tiers. Run: python3 spear.py <1-4> [outroot]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import mats as M
from mats import G
from common import *
from sword import grip, crystal, ball, blade

Z0, Z1, R = -0.95, 0.80, 0.0135


def build(T):
    parts = []
    fit = fitting_mat(T, 'z'); wood = haft_mat(T)
    Ls = [0.085, 0.10, 0.11, 0.12][T - 1]                # socket length
    Lb = [0.24, 0.30, 0.36, 0.42][T - 1]
    zs = Z1 - 0.03; zb = zs + Ls
    bp = [dict(w0=0.0085, taper=0.3, leaf=1.75, tip=0.50, s=0.10),
          dict(w0=0.0090, taper=0.3, leaf=1.95, tip=0.50, s=0.10),
          dict(w0=0.0085, taper=0.2, leaf=1.70, tip=0.62, s=0.10, waist=-0.5),
          dict(w0=0.0090, taper=0.1, leaf=2.30, tip=0.55, s=0.10, waist=-0.9)][T - 1]
    w0 = bp.pop('w0')
    b = blade('blade', Lb, w0, 0.0052, zb, fuller=(0, 0, 0.2, 0.0), rows=72, **bp)
    g = G('blade')
    d = head_steel(g, T, axis='z')
    glow = None
    if T >= 2:
        rune = M.ogham(g, g.x, g.z, cell=0.0110, stem=0.0005, tick=0.0036, seed=T * 11.0)
        rune = g.mul(rune, g.mul(g.step(g.z, zb + Lb * 0.10, zb + Lb * 0.13), g.step(g.z, zb + Lb * 0.62, zb + Lb * 0.58)))
        if T == 4:
            band = g.mul(g.step(g.m('ABSOLUTE', g.x), 0.0062, 0.0056), g.mul(g.step(g.z, zb + Lb * 0.06, zb + Lb * 0.08), g.step(g.z, zb + Lb * 0.68, zb + Lb * 0.64)))
            d = M.layer(g, d, inlay_metal(g, 4), band)
        d['base'] = g.col(rune, d['base'], (0.02, 0.02, 0.025)); d['h'] = g.sub(d['h'], g.mul(rune, 0.14)); glow = rune
    bm = g.finish(d['base'], d['rough'], d['metal'], d['h'], glow=glow, glow_col=GLOW[T], glow_str=GLOW_STR[T])
    parts.append(set_mat(b, bm))
    # socket
    sm_ = fit if T >= 2 else bm
    prof = [(R * 1.02, 0.0), (R * 1.22, 0.0), (R * 1.25, 0.004), (R * 1.18, 0.009), (R * 1.10, 0.012), (R * 0.95, Ls * 0.55),
            (w0 * 1.10, Ls * 0.86), (w0 * 1.30, Ls * 0.92), (w0 * 1.30, Ls * 0.98), (w0 * 0.9, Ls * 1.04), (0.0048, Ls * 1.22), (0.0, Ls * 1.24)]
    so = lathe('socket', fillet(prof, 0.0016, 3), 40 if T != 1 else 8, sharp_cols=() if T != 1 else range(8))
    xform(so, (0, 0, zs)); parts.append(set_mat(so, sm_))
    parts.append(set_mat(rivets('riv', [((sx * R * 1.1, 0, zs + 0.022), (sx, 0, 0)) for sx in (-1, 1)], 0.0028, 0.0016), sm_))
    if T >= 2:   # wings under the blade
        k = [0, 0.045, 0.060, 0.075][T - 1]
        for sx in (-1, 1):
            if T == 2: p = [(sx * (R * 0.8 + k * a), 0, zs + Ls * 0.50 + 0.004 * a) for a in np.linspace(0, 1, 10)]
            else:      p = [(sx * (R * 0.8 + k * a), 0, zs + Ls * 0.50 + (0.055 if T == 3 else -0.03) * a ** 2 + (0.0 if T == 3 else 0.07 * a)) for a in np.linspace(0, 1, 14)]
            wg = sweep('wing', p, lambda t: 0.0040 * (1 - t) ** 0.7 + 0.0005, lambda t: 0.0105 * (1 - t) ** 0.8 + 0.0006, n=8, round_ends=0.0008, sharp_cols=(0, 2, 4, 6))
            parts.append(set_mat(wg, bm))
    if T >= 3:
        for sy in (-1, 1):
            c = crystal('gem', (0, 0, 0), 0.0060, 0.0045, 8, 0.6)
            xform(c, (0, sy * R * 1.08, zs + Ls * 0.30), (sy * -math.pi / 2, 0, 0)); parts.append(set_mat(c, M.gem('gem%d' % sy, GLOW[T], 3.0)))
            bz = lathe('bezel', fillet([(0.0058, -0.001), (0.0082, -0.001), (0.0082, 0.0014), (0.0064, 0.0020)], 0.0005), 20)
            xform(bz, (0, sy * R * 1.04, zs + Ls * 0.30), (sy * -math.pi / 2, 0, 0)); parts.append(set_mat(bz, fit))
    # shaft
    parts.append(set_mat(haft('haft', Z0, zs + 0.03, R, R, n=24 if T < 3 else 8, power=2.0), wood))
    gl = 0.26
    gp = grip('grip', -gl / 2, gl / 2, R * 1.04, R * 1.04, ['strap', 'strap', 'cord', 'wire'][T - 1], [0.014, 0.011, 0.0034, 0.0022][T - 1],
              [0.0010, 0.0008, 0.0011, 0.0008][T - 1], swell=0.0)
    parts.append(set_mat(gp, grip_mat(T)))
    if T >= 2:
        zz = [-gl / 2 - 0.003, gl / 2 + 0.003] + ([zs - 0.06, zs - 0.12] if T >= 3 else [])
        for z in zz:
            fr = lathe('ferrule', fillet([(R * 0.9, -0.004), (R * 1.2, -0.004), (R * 1.26, 0.0), (R * 1.2, 0.004), (R * 0.9, 0.004)], 0.0012), 40)
            xform(fr, (0, 0, z)); parts.append(set_mat(fr, fit))
    # butt: plain cap, then a spike on the better ones
    if T == 1:
        prof = [(0.0, -0.010), (R * 0.9, -0.008), (R * 1.15, 0.0), (R * 1.15, 0.03), (R * 1.0, 0.034)]
    else:
        ln = [0, 0.07, 0.10, 0.13][T - 1]
        prof = [(0.0, -ln), (0.004, -ln * 0.9), (R * 0.75, -0.012), (R * 1.25, -0.004), (R * 1.25, 0.004), (R * 1.12, 0.010), (R * 1.12, 0.05), (R * 1.0, 0.055)]
    bc = lathe('butt', fillet(prof, 0.0016, 3), 32); xform(bc, (0, 0, Z0 + 0.005)); parts.append(set_mat(bc, fit))
    ob = join(parts, 'Spear')
    return ob, {'Grip': (0, 0, 0), 'Base': (0, 0, zb), 'Tip': (0, 0, zb + Lb), 'Pommel': (0, 0, Z0)}


if __name__ == '__main__':
    T = int(sys.argv[1]); outroot = sys.argv[2] if len(sys.argv) > 2 else '/home/user/gear/out'
    reset(); ob, socks = build(T)
    finish_piece(ob, f"Spear_T{T}_{TIER[T]}", outroot, socks, res=2048, glow=GLOW_STR[T], low_mats=('haft',))
