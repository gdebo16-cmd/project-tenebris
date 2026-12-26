"""Shield, four tiers, each its own design. Run: python3 shield.py <1-4> [outroot]
Front faces -Y; the arm goes behind (+Y)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import mats as M
from mats import G
from common import *
from sword import crystal, ball


# Worn on the left arm: the fist closes on the strap at GRIP_X, the forearm goes through the one at ARM_X.
# Both sit a little to one side so the elbow stays clear of the curved face.
GRIP_X, ARM_X = -0.14, 0.07
# Each tier's size against its first drawing (Gabe, 2026-12-24: smaller). The straps keep their size, because her arm does.
SIZE = [0.70, 0.79, 0.67, 0.64]


def spline(pts, per=10):
    P = [np.array(p, float) for p in pts]; out = []
    Q = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    for i in range(1, len(Q) - 2):
        for k in range(per):
            t = k / per
            out.append(0.5 * ((2 * Q[i]) + (-Q[i - 1] + Q[i + 1]) * t + (2 * Q[i - 1] - 5 * Q[i] + 4 * Q[i + 1] - Q[i + 2]) * t * t
                              + (-Q[i - 1] + 3 * Q[i] - 3 * Q[i + 1] + Q[i + 2]) * t ** 3))
    out.append(P[-1]); return out


def resample(pts, n):
    P = np.array(list(pts) + [pts[0]], float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.linspace(0, d[-1], n, endpoint=False)
    return np.c_[np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])]


def outline(T, n=256):
    return shape(T, n) * SIZE[T - 1]


def shape(T, n):
    if T == 1:
        return np.array([(0.40 * math.cos(2 * math.pi * i / n), 0.40 * math.sin(2 * math.pi * i / n)) for i in range(n)])
    if T == 2:     # heater
        w, ht, zs, hb = 0.285, 0.33, 0.08, 0.42
        right = [(w * 0.5, ht - 0.006), (w, ht)] + [(w * (1 - ((zs - z) / (zs + hb)) ** 2.1), z) for z in np.linspace(zs + 0.24, -hb, 60) if z <= zs] 
        right = [(w * 0.5, ht - 0.006), (w, ht), (w, zs)] + [(w * (1 - ((zs - z) / (zs + hb)) ** 2.1), z) for z in np.linspace(zs, -hb, 60)[1:]]
    elif T == 3:   # kite
        right = [tuple(p) for p in spline([(0, 0.46), (0.14, 0.445), (0.25, 0.37), (0.29, 0.22), (0.265, 0.02), (0.19, -0.22), (0.09, -0.44), (0, -0.60)], 12)]
    else:          # winged
        a = [tuple(p) for p in spline([(0, 0.50), (0.05, 0.42), (0.14, 0.405), (0.235, 0.46), (0.33, 0.50)], 10)]
        b = [tuple(p) for p in spline([(0.33, 0.50), (0.315, 0.36), (0.285, 0.22), (0.30, 0.06), (0.25, -0.16), (0.13, -0.40), (0, -0.58)], 12)]
        right = a + b[1:]
    left = [(-x, z) for x, z in right[::-1] if x > 1e-6]
    pts = right + left
    pts = [p for i, p in enumerate(pts) if i == 0 or abs(p[0] - pts[i - 1][0]) + abs(p[1] - pts[i - 1][1]) > 1e-7]
    return resample(pts, n)


def dome(T):
    cx, cz = [(0.42, 0.42), (0.95, 0.06), (0.85, 0.10), (0.80, 0.16)][T - 1]
    return lambda x, z: cx * x * x + cz * z * z


def disc(name, O, dm, yoff, nr=44, flip=False):
    n = len(O)
    verts = [(0.0, dm(0, 0) + yoff, 0.0)]; rho = [0.0]
    for j in range(1, nr + 1):
        r = (j / nr) ** 0.85
        for i in range(n):
            x, z = O[i][0] * r, O[i][1] * r
            verts.append((x, dm(x, z) + yoff, z)); rho.append(r)
    faces = []
    for i in range(n):
        faces.append((0, 1 + i, 1 + (i + 1) % n))
    for j in range(nr - 1):
        for i in range(n):
            a = 1 + j * n + i; b = 1 + j * n + (i + 1) % n
            faces.append((a, a + n, b + n, b))
    ob = new_obj(name, verts, faces)
    set_attr(ob, 'rho', rho)
    fix_normals(ob)
    # make sure the front looks toward -Y and the back toward +Y
    nrm = ob.data.polygons[len(ob.data.polygons) // 2].normal
    if (nrm.y > 0) != flip: ob.data.flip_normals()
    return ob


def rim_strip(name, O, dm, y0, y1):
    n = len(O); verts = []; faces = []
    for i in range(n):
        x, z = O[i]; verts += [(x, dm(x, z) + y0, z), (x, dm(x, z) + y1, z)]
    for i in range(n):
        a = 2 * i; b = 2 * ((i + 1) % n); faces.append((a, b, b + 1, a + 1))
    ob = new_obj(name, verts, faces); fix_normals(ob); return ob


def face_mat(T, back=False):
    K = SIZE[T - 1]
    g = G('back' if back else 'face')
    r2 = g.m('SQRT', g.add(g.mul(g.x, g.x), g.mul(g.z, g.z)))
    glow = None
    if T == 1 or (back and T == 2):
        d = M.wood(g, tint=(0.17, 0.10, 0.052) if not back else (0.15, 0.09, 0.048), rough=0.62, axis='z', dark=0.15, rings_n=20.0, warp_n=0.8)
        pw = 0.115 * K
        px = g.m('FRACT', g.add(g.m('DIVIDE', g.x, pw), 0.5))
        gap = g.step(g.m('ABSOLUTE', g.sub(px, 0.5)), 0.455, 0.492)
        pid = g.white(g.m('FLOOR', g.add(g.m('DIVIDE', g.x, pw), 0.5)))
        d['base'] = g.col(g.mul(g.sub(pid, 0.5), 0.5), d['base'], (0.05, 0.03, 0.015))
        d['base'] = g.col(gap, d['base'], (0.012, 0.008, 0.006)); d['h'] = g.sub(d['h'], g.mul(gap, 0.9)); d['rough'] = g.add(d['rough'], g.mul(gap, 0.2))
        if not back:   # two faded paint quarters
            pt, keep = M.paint(g, (0.17, 0.022, 0.016), chips=0.50, rough=0.6)
            quarter = g.step(g.mul(g.x, g.z), -0.0006, 0.0006)
            pt['h'] = g.add(d['h'], 0.03)
            d = M.layer(g, d, pt, g.mul(g.mul(quarter, keep), g.inv(g.mul(gap, 0.8))))
    elif back:
        d = M.leather(g, tint=(0.085, 0.05, 0.03) if T == 3 else (0.035, 0.05, 0.12), rough=0.6, wear=0.15)
    elif T == 2:
        # painted leather over wood: blue field, a pale down the middle, a thin line inside the rim
        d = M.leather(g, tint=(0.16, 0.10, 0.06), rough=0.6, wear=0.2)
        blue, k1 = M.paint(g, (0.018, 0.048, 0.16), chips=0.42, rough=0.48)
        cream, k2 = M.paint(g, (0.62, 0.52, 0.34), chips=0.42, rough=0.5)
        pale = g.step(g.m('ABSOLUTE', g.x), 0.066 * K, 0.064 * K)
        rho = g.attr('rho')
        line = g.mul(g.step(rho, 0.855, 0.86), g.step(rho, 0.895, 0.89))
        pt = M.layer(g, blue, cream, g.mx(pale, line))
        d = M.layer(g, d, pt, k1)
    else:
        d = M.steel(g, tint=(0.60, 0.62, 0.68) if T == 3 else (0.80, 0.79, 0.74), rough=0.32 if T == 3 else 0.33, axis='z',
                    blued=0.92 if T == 3 else 0.0, hammer=0.25, rust=0.0)
        rho = g.attr('rho')
        border = g.mx(g.mul(g.step(rho, 0.775, 0.778), g.step(rho, 0.792, 0.789)), g.mul(g.step(rho, 0.888, 0.891), g.step(rho, 0.905, 0.902)))
        zone = g.mul(g.step(rho, 0.790, 0.793), g.step(rho, 0.889, 0.886))
        if T == 4: zone = g.mx(zone, g.mul(g.step(rho, 0.405, 0.400), g.step(r2, 0.150 * K, 0.152 * K)))
        d = M.gild(g, d, zone, inlay_metal(g, T), 42.0)
        if T == 4:
            border = g.mx(border, g.mul(g.step(rho, 0.40, 0.405), g.step(rho, 0.44, 0.435)))
        d = M.layer(g, d, inlay_metal(g, T), border)
        d['h'] = g.add(d['h'], g.mul(border, 0.5))
        R0 = (0.118 if T == 3 else 0.135) * K
        th = g.n('ShaderNodeMath', operation='ARCTAN2'); g.put(th.inputs[0], g.z); g.put(th.inputs[1], g.x)
        rune = M.ogham(g, g.sub(r2, R0), g.mul(th.outputs[0], R0), cell=0.0165, stem=0.0012, tick=0.0125, seed=T * 13.0, across=True)
        d['base'] = g.col(rune, d['base'], (0.02, 0.02, 0.025)); d['h'] = g.sub(d['h'], g.mul(rune, 0.16)); glow = rune
    return g.finish(d['base'], d['rough'], d['metal'], d['h'], glow=glow, glow_col=GLOW[T], glow_str=GLOW_STR[T], bevel=0.0015)


def build(T):
    parts = []; K = SIZE[T - 1]
    fit = fitting_mat(T, 'z'); O = outline(T); dm = dome(T)
    th = [0.011, 0.010, 0.0045, 0.0045][T - 1]
    parts.append(set_mat(disc('face', O, dm, 0.0), face_mat(T)))
    parts.append(set_mat(disc('back', O, dm, th, flip=True), face_mat(T, back=True)))
    # rim
    if T == 1:
        g = G('rim'); d = M.leather(g, tint=(0.30, 0.20, 0.11), rough=0.68, wear=0.9); rm = g.finish(d['base'], d['rough'], 0.0, d['h'], bevel=0.0012)
    else:
        g = G('rim')
        d = M.steel(g, tint=(0.60, 0.61, 0.62), rough=0.30, axis='z', rust=0.15) if T == 2 else inlay_metal(g, T)
        rm = g.finish(d['base'], d['rough'], d['metal'], d['h'], bevel=0.0012)
    Oc = O * 0.994
    path = [(x, dm(x, z) + th / 2, z) for x, z in Oc]
    rw = [0.0105, 0.0090, 0.0075, 0.0085][T - 1]
    rim = sweep('rim', path, lambda t: th / 2 + 0.0028, lambda t: rw, n=16, power=3.2, closed=True)
    parts.append(set_mat(rim, rm))
    # rim rivets / stitches
    nr = [28, 30, 0, 0][T - 1]
    if nr:
        pl = []
        for k in range(nr):
            i = int((k + 0.5) / nr * len(O)); x, z = O[i] * (0.975 if T == 2 else 0.972)
            pl.append(((x, dm(x, z) + th / 2 - (th / 2 + 0.0026), z), (0, -1, 0)))
        parts.append(set_mat(rivets('riv', pl, 0.0036 if T == 2 else 0.0030, 0.0020), fit))
    # boss
    yb = dm(0, 0)
    if T == 1:
        k = 0.80                                              # the boss stays big enough to cover a fist
        prof = fillet([(a * k, b * k) for a, b in [(0.098, 0.0), (0.098, 0.004), (0.068, 0.006), (0.060, 0.018), (0.046, 0.046), (0.020, 0.064), (0.0, 0.068)]], 0.005, 4)
        bs = lathe('boss', prof, 56); xform(bs, (0, 0, 0), (math.pi / 2, 0, 0)); xform(bs, (0, yb, 0)); parts.append(set_mat(bs, fit))
        parts.append(set_mat(rivets('bossriv', [((0.083 * k * math.cos(a), yb - 0.0045, 0.083 * k * math.sin(a)), (0, -1, 0)) for a in np.linspace(0, 2 * math.pi, 7)[:-1]], 0.0040, 0.0023), fit))
    elif T == 2:
        prof = fillet([(a * K, b * K) for a, b in [(0.060, 0.0), (0.060, 0.003), (0.044, 0.005), (0.036, 0.016), (0.020, 0.030), (0.0, 0.034)]], 0.003, 4)
        bs = lathe('boss', prof, 48); xform(bs, (0, 0, 0), (math.pi / 2, 0, 0)); xform(bs, (0, yb, 0.06 * K)); parts.append(set_mat(bs, fit))
    else:
        R = (0.070 if T == 3 else 0.082) * K
        prof = fillet([(R, 0.0), (R, 0.004), (R * 0.84, 0.007), (R * 0.72, 0.020 * K), (R * 0.56, 0.026 * K), (R * 0.50, 0.020 * K)], 0.002, 3)
        bs = lathe('boss', prof, 56); xform(bs, (0, 0, 0), (math.pi / 2, 0, 0)); xform(bs, (0, yb, 0)); parts.append(set_mat(bs, fit))
        c = crystal('gem', (0, 0, 0), R * 0.56, R * 0.40, 8 if T == 3 else 12, 0.7)
        xform(c, (0, yb - 0.016 * K, 0), (math.pi / 2, 0, 0)); parts.append(set_mat(c, M.gem('gemB', GLOW[T], 3.5)))
        # raised ribs from the boss to the rim
        ang = [90, 30, 150, 270, 215, 325] if T == 3 else [90, 52, 128, 20, 160, 270, 232, 308, 200, 340]
        n = len(O)
        for a in ang:
            ar = math.radians(a)
            dirv = np.array([math.cos(ar), math.sin(ar)])
            # where this ray meets the outline
            best = max(range(n), key=lambda i: float(np.dot(O[i], dirv)) / (np.linalg.norm(O[i]) + 1e-9))
            Rm = float(np.linalg.norm(O[best])) * 0.80
            p = [(dirv[0] * r, dm(dirv[0] * r, dirv[1] * r) - 0.001, dirv[1] * r) for r in np.linspace(R * 0.95, Rm, 16)]
            rb = sweep('rib', p, lambda t: 0.0038 * (1 - 0.55 * t), lambda t: (0.0075 if T == 3 else 0.0065) * (1 - 0.7 * t) + 0.0006, n=10, power=1.6, round_ends=0.004, up=(0, 1, 0))
            parts.append(set_mat(rb, rm))
    # the back: a centre grip for the round shield, arm straps for the others
    ybk = lambda x, z: dm(x, z) + th
    if T == 1:
        p = [(x, ybk(x, 0) + 0.010 + 0.016 * math.exp(-(x / 0.09) ** 2), 0.0) for x in np.linspace(-0.37 * K, 0.37 * K, 30)]
        g = G('bar'); d = M.wood(g, tint=(0.20, 0.12, 0.06), rough=0.5, axis='x', polish=0.8); bw = g.finish(d['base'], d['rough'], 0.0, d['h'])
        parts.append(set_mat(sweep('bar', p, lambda t: 0.019 - 0.006 * math.exp(-((t - 0.5) / 0.12) ** 2), lambda t: 0.011 + 0.004 * math.exp(-((t - 0.5) / 0.12) ** 2), n=16, power=3.0, round_ends=0.004, up=(0, 0, 1)), bw))
        parts.append(set_mat(rivets('nail', [((x, ybk(x, 0) + 0.021, 0), (0, 1, 0)) for x in (-0.33 * K, -0.2 * K, 0.2 * K, 0.33 * K)], 0.005, 0.0028), fit))
    else:
        g = G('strap'); d = M.leather(g, tint=(0.075, 0.04, 0.022), rough=0.55, wear=0.5); sm_ = g.finish(d['base'], d['rough'], 0.0, d['h'], bevel=0.0008)
        zc = 0.06 if T == 2 else 0.05
        for xs, hgt, wd, half in ((ARM_X, 0.095, 0.024, 0.088), (GRIP_X, 0.058, 0.016, 0.062)):
            p = [(xs, ybk(xs, zc + z) + 0.0015 + hgt * math.sin(math.pi * (z + half) / (2 * half)) ** 0.8, zc + z) for z in np.linspace(-half, half, 26)]
            parts.append(set_mat(sweep('strap', p, lambda t: wd, lambda t: 0.0021, n=14, power=5.0, round_ends=0.002, up=(1, 0, 0)), sm_))
            parts.append(set_mat(rivets('strapriv', [((xs + dx, ybk(xs, zc + zz) + 0.004, zc + zz), (0, 1, 0)) for zz in (-half + 0.008, half - 0.008) for dx in (-wd * 0.5, wd * 0.5)], 0.0034, 0.0019), fit))
        # pad for the forearm (left arm: elbow toward +x, fist toward -x)
        pd = sweep('pad', [(x, ybk(x, zc) + 0.004, zc) for x in np.linspace(ARM_X - 0.075, ARM_X + 0.075, 12)], lambda t: 0.055, lambda t: 0.006, n=18, power=4.0, round_ends=0.006, up=(0, 0, 1))
        parts.append(set_mat(pd, sm_))
    ob = join(parts, 'Shield')
    zc = 0.0 if T == 1 else (0.06 if T == 2 else 0.05)
    return ob, {'Grip': (GRIP_X, ybk(GRIP_X, zc) + 0.036, zc) if T > 1 else (0.0, ybk(0, 0) + 0.03, zc),
                'Arm': (ARM_X, ybk(ARM_X, zc) + 0.052, zc) if T > 1 else (0.0, ybk(0, 0) + 0.03, zc), 'Face': (0, yb - 0.03, 0)}


if __name__ == '__main__':
    T = int(sys.argv[1]); outroot = sys.argv[2] if len(sys.argv) > 2 else '/home/user/gear/out'
    reset(); ob, socks = build(T)
    finish_piece(ob, f"Shield_T{T}_{TIER[T]}", outroot, socks, res=4096, glow=GLOW_STR[T], view=(-0.5, -1.0, 0.1))
