"""A scabbard for each dagger, short and long sword, matched to its tier. It is fitted to the real sword mesh.
The mouth is at zero and the scabbard runs along +Z, the same way as the sword's blade; edge along X.
Run: python3 scabbard.py <dagger|curved|short|long> <1-4> [outroot]"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from lib import *
import mats as M
from mats import G
from common import TIER, GLOW, GLOW_STR, inlay_metal
import sword as S

N = 72            # points round the section
CLEAR = 0.0006    # room between the sword and the lining


def mouth_height(kind, T):
    """How far above the grip centre the scabbard's mouth sits: just clear of the guard."""
    K = S.KIND[kind]; span, w = K['span'], K['w']
    zg = K['grip'] / 2 + 0.007; hz = 0.0052 if kind in S.SMALL else 0.0062; rim = w * 1.16 + 0.006
    top = hz
    for i in range(41):
        a = rim * i / 40 / span
        if kind in S.SMALL: z = hz      # its guard is straight
        elif T == 2: z = 0.20 * span * a ** 2.2 + hz * (0.62 + 0.38 * (1 - a ** 1.3))
        elif T >= 3: z = span * ((0.34 if T == 3 else 0.5) * a * a - 0.10 * math.sin(math.pi * a)) + hz * 1.15 * max(0.06, 1 - a ** 2.2) ** 0.75
        else:        z = hz
        top = max(top, z)
    if T >= 3: top = max(top, 0.0074)      # the stone's setting on the guard
    return zg + top + 0.0008


def room(sword, zm, wmax):
    """Half width and half thickness the sword needs at each depth. Never narrower above than below, so it slides out."""
    zs = np.arange(0, 1.4, 0.004)
    dg = bpy.context.evaluated_depsgraph_get()
    co = np.array([v.co[:] for v in sword.data.vertices])
    ed = np.array([e.vertices[:] for e in sword.data.edges])
    # points along every edge, so long faces are not missed
    pts = [co]
    for q in np.linspace(0.1, 0.9, 9): pts.append(co[ed[:, 0]] * (1 - q) + co[ed[:, 1]] * q)
    p = np.concatenate(pts); d = p[:, 2] - zm
    ok = (d > -0.0005) & (abs(p[:, 0]) < wmax)          # the guard's arms stay outside
    p, d = p[ok], d[ok]
    end = d.max()
    W, H = np.zeros(len(zs)), np.zeros(len(zs))
    b = np.clip((d / 0.004).astype(int), 0, len(zs) - 1)
    np.maximum.at(W, b, abs(p[:, 0])); np.maximum.at(H, b, abs(p[:, 1]))
    W = np.maximum.accumulate(W[::-1])[::-1]; H = np.maximum.accumulate(H[::-1])[::-1]
    # a gentle funnel: wood cannot step in suddenly
    for i in range(len(zs) - 2, -1, -1):
        W[i] = max(W[i], W[i + 1]); H[i] = max(H[i], H[i + 1])
    for i in range(1, len(zs)):
        H[i] = max(H[i], H[i - 1] - 0.0006); W[i] = max(W[i], W[i - 1] - 0.0016)
    k = lambda A: (lambda z: float(np.interp(z, zs + 0.002, A)) + CLEAR)
    return k(W), k(H), end


def section(a, w, h, power, ridge=0.0):
    c, s = math.cos(a), math.sin(a); e = 2.0 / power
    x = math.copysign(abs(c) ** e, c) * w
    y = math.copysign(abs(s) ** e, s) * h
    if ridge: y += math.copysign(ridge * math.exp(-(x / 0.0022) ** 2), s)
    return x, y


def build(kind, T):
    sw, _ = S.build(kind, T)
    zm = mouth_height(kind, T)
    cw, ch, end = room(sw, zm, S.KIND[kind]['w'] * 1.16 * 1.09)
    D.objects.remove(sw, do_unlink=True)
    LOC = {'dagger': 0.055, 'curved': 0.055, 'short': 0.075, 'long': 0.105}[kind]
    CH = {'dagger': (0.036, 0.052, 0.060, 0.070), 'curved': (0.036, 0.052, 0.060, 0.070), 'short': (0.055, 0.085, 0.095, 0.115), 'long': (0.075, 0.115, 0.130, 0.160)}[kind][T - 1]
    zend = end + 0.008
    wall = 0.0030
    power = lambda z: 2.4 + 1.6 * math.exp(-(z / 0.02) ** 2)      # squarer at the mouth, where the guard block sits
    def ow(z):
        nose = max(0.0, (z - (zend - 0.028)) / 0.028)
        return max(cw(z) + wall, 0.0075) * max(0.0, 1 - nose ** 2.6) ** 0.5
    def oh(z):
        nose = max(0.0, (z - (zend - 0.012)) / 0.012)
        return max(ch(z) + wall, 0.0058) * max(0.0, 1 - 0.75 * nose ** 2)
    ang = [2 * math.pi * i / N for i in range(N)]
    parts = []

    # ---- body: leather over a wooden core
    ridge = [0.0, 0.0009, 0.0011, 0.0012][T - 1]
    rows = np.concatenate([np.linspace(0.002, 0.03, 10), np.linspace(0.036, zend - 0.03, 60), np.linspace(zend - 0.027, zend - 0.0006, 14)])
    wrap = lambda z, a: 0.0
    if T == 1:       # crossed thongs pressed into the leather
        def wrap(z, a):
            q = 0.0
            for s in (1, -1):
                f = (z / 0.055 + s * a / (2 * math.pi)) % 1.0
                q = max(q, math.exp(-((f - 0.5) * 0.055 / 0.0021) ** 2))
            return 0.0009 * q * (1 if LOC < z < zend - CH else 0)
    dense = rows if T > 1 else np.concatenate([rows[:14], np.arange(LOC, zend - CH, 0.0016), rows[-20:]])
    dense = np.unique(np.round(dense, 5))
    P = []
    for z in dense:
        P.append([(lambda q: (q[0], q[1], z))(section(a, ow(z) + wrap(z, a), oh(z) + wrap(z, a), power(z), ridge)) for a in ang])
    parts.append(set_mat(grid_obj('body', P, True, None, 'fan'), body_mat(T)))

    # ---- lining and the mouth's rim
    lin = []
    for z in np.linspace(0.0004, 0.07, 14):
        lin.append([(lambda q: (q[0], q[1], z))(section(a, cw(z), ch(z), power(z) + 0.6)) for a in ang])
    lo = grid_obj('lining', lin, True, None, 'fan')
    for p in lo.data.polygons: pass
    lo.data.flip_normals(); parts.append(set_mat(lo, lining_mat()))

    # ---- metal: locket at the mouth, bands, chape at the point
    def sleeve(name, z0, z1, off, shape0=None, shape1=None, rows_=26, lip0=0.0, lip1=0.0, close=False, bead=0.0008):
        """A fitted metal sleeve; shape0/shape1(angle) move its two ends, so an end can be a point or a scallop."""
        PP, U = [], []
        us = np.concatenate([[0.0, 0.0], np.linspace(0.0, 1.0, rows_), [1.0, 1.0]])
        n = len(us)
        for k, u in enumerate(us):
            row = []; ur = []
            for a in ang:
                a0 = z0 + (shape0(a) if shape0 else 0.0); a1 = z1 + (shape1(a) if shape1 else 0.0)
                z = a0 + (a1 - a0) * u
                d0, d1 = (z - a0), (a1 - z)
                o = off
                o += bead * (math.exp(-((d0 - 0.0016) / 0.0011) ** 2) if lip0 else 0) + (bead * math.exp(-((d1 - 0.0016) / 0.0011) ** 2) if lip1 else 0)
                if k == 0: o = -wall + 0.0002 if lip0 == 2 else -0.0004
                if k == 1: o = off * 0.7
                if k == n - 2: o = off * 0.7
                if k == n - 1: o = -0.0004
                zz = z
                x, y = section(a, ow(zz) + o, oh(zz) + o, power(zz), ridge * 0.6)
                row.append((x, y, zz)); ur.append(min(1.0, min(d0, d1) / 0.0045))
            PP.append(row); U.append(ur)
        return grid_obj(name, PP, True, None, 'fan' if close else None, attrs={'fx': U})

    fit = metal_mat(T, LOC, zend)
    front = lambda a: abs(math.sin(a))                      # 1 in the middle of each flat side, 0 at the edges
    if T == 1:
        lk1 = lambda a: 0.0
        ch0 = lambda a: 0.0
    elif T == 2:
        lk1 = lambda a: 0.020 * front(a) ** 5 - 0.004 * front(a) ** 1.5
        ch0 = lambda a: -(0.022 * front(a) ** 5 - 0.004 * front(a) ** 1.5)
    elif T == 3:
        lk1 = lambda a: 0.030 * front(a) ** 9 + 0.008 * (1 - front(a)) ** 1.2
        ch0 = lambda a: -(0.036 * front(a) ** 9 + 0.010 * (1 - front(a)) ** 1.2)
    else:
        sc = lambda a: 0.5 - 0.5 * math.cos(6 * math.asin(min(1.0, front(a))))
        lk1 = lambda a: 0.034 * front(a) ** 10 + 0.012 * (1 - front(a)) ** 1.0 + 0.004 * sc(a)
        ch0 = lambda a: -(0.046 * front(a) ** 10 + 0.018 * (1 - front(a)) ** 1.0 + 0.005 * sc(a))
    LL = LOC * [0.55, 0.62, 0.66, 0.70][T - 1]
    off = 0.0013
    parts.append(set_mat(sleeve('locket', 0.0, LL, off, None, lk1, 34, lip0=2, lip1=1), fit))
    parts.append(set_mat(sleeve('chape', zend - CH, zend - 0.0004, off, ch0, None, 44, lip0=1, close=True), fit))
    bands = [LL + (0.030 if T == 1 else 0.052), LL + (0.13 if kind == 'long' else 0.09)] if T < 4 else [LL + 0.065, LL + (0.15 if kind == 'long' else 0.11)]
    if kind in S.SMALL: bands = [LL + 0.036, LL + 0.066]
    for z in bands:
        bw = 0.006 if T > 1 else 0.008
        parts.append(set_mat(sleeve('band', z - bw, z + bw, off * 1.1, rows_=14, lip0=1, lip1=1, bead=0.0007), fit))
        # a small staple on the edge for the belt's strap
        for sx in (-1,):
            x0 = sx * (ow(z) + 0.0012)
            pth = [(x0 + sx * 0.0055 * math.sin(math.pi * q), 0, z + 0.0068 * math.cos(math.pi * q)) for q in np.linspace(0, 1, 15)]
            parts.append(set_mat(sweep('staple', pth, lambda t: 0.0014, lambda t: 0.0014, n=10), fit))

    # ---- stitched seam down one edge (tiers 1 and 2 show it, the finer ones hide it under a cord)
    zs0, zs1 = LL + 0.008, zend - CH - 0.012
    if T <= 2:
        for k in range(int((zs1 - zs0) / 0.0085)):
            z = zs0 + 0.0085 * k
            if any(abs(z - b) < 0.011 for b in bands): continue
            pth = [(ow(z + 0.0024 * q) + 0.0004 + 0.0005 * (1 - q * q), 0.0013 * q, z + 0.0024 * q) for q in np.linspace(-1, 1, 5)]
            parts.append(set_mat(sweep('st', pth, lambda t: 0.00055, lambda t: 0.00055, n=6), thread_mat(T)))
    else:
        for sx in (-1, 1):
            zz = np.linspace(zs0 - 0.01, zs1 + 0.014, 60)
            parts.append(set_mat(sweep('cord', [(sx * (ow(z) + 0.0003), 0, z) for z in zz], lambda t: 0.0011, lambda t: 0.0011, n=8), fit))

    # ---- finial and stones
    if T == 1:
        o = S.ball('finial', (0, 0, zend + 0.0015), 0.0052, 0.8); parts.append(set_mat(o, fit)); zlow = zend + 0.006
    elif T == 2:
        o = lathe('finial', fillet([(0.0, -0.004), (0.0048, -0.003), (0.0036, 0.001), (0.0062, 0.005), (0.0046, 0.0095), (0.0, 0.0115)], 0.0012, 3), 24)
        xform(o, (0, 0, zend)); parts.append(set_mat(o, fit)); zlow = zend + 0.0115
    else:
        cup = lathe('cup', fillet([(0.0, -0.004), (0.0052, -0.002), (0.0040, 0.002), (0.0066, 0.007), (0.0052, 0.0082), (0.0, 0.0080)], 0.001, 3), 28)
        xform(cup, (0, 0, zend)); parts.append(set_mat(cup, fit))
        gh = 0.012 if T == 3 else 0.016
        c = S.crystal('gem', (0, 0, zend + 0.0095), 0.0050, gh, 6 if T == 3 else 8); parts.append(set_mat(c, M.gem('gemF', GLOW[T], 3.5)))
        zlow = zend + 0.0095 + gh
        zq = LL * 0.36
        for sy in (-1, 1):
            y = oh(zq) + 0.0016
            c = S.crystal('gem', (0, 0, 0), 0.0062, 0.0040, 8, 0.7); xform(c, (0, sy * y, zq), (sy * -math.pi / 2, 0, 0))
            parts.append(set_mat(c, M.gem('gem%d' % sy, GLOW[T], 3.0)))
            bz = lathe('bezel', fillet([(0.0056, -0.003), (0.0086, -0.003), (0.0084, 0.0008), (0.0064, 0.0016)], 0.0006), 28)
            xform(bz, (0, sy * y, zq), (sy * -math.pi / 2, 0, 0)); parts.append(set_mat(bz, fit))
    ob = join(parts, 'scab')
    socks = {'Mouth': (0, 0, 0), 'Tip': (0, 0, zlow)}
    return ob, socks, zm


def body_mat(T):
    g = G('leather')
    tint = [(0.105, 0.056, 0.029), (0.095, 0.026, 0.020), (0.024, 0.024, 0.030), (0.026, 0.045, 0.130)][T - 1]
    d = M.leather(g, tint=tint, rough=[0.60, 0.50, 0.46, 0.44][T - 1], wear=[0.8, 0.5, 0.35, 0.3][T - 1])
    return g.finish(d['base'], d['rough'], d['metal'], d['h'], bevel=0.0004)


def thread_mat(T):
    g = G('thread')
    d = M.leather(g, tint=[(0.36, 0.28, 0.17), (0.42, 0.30, 0.16)][T - 1], rough=0.7, wear=0.2)
    return g.finish(d['base'], d['rough'], d['metal'], d['h'], bevel=0.0002)


def lining_mat():
    g = G('lining')
    d = M.wood(g, tint=(0.07, 0.045, 0.028), rough=0.8)
    return g.finish(d['base'], d['rough'], d['metal'], d['h'], bevel=0.0004)


def metal_mat(T, loc, zend):
    from common import fitting_mat
    if T == 1: return fitting_mat(1, axis='z')
    g = G('fit')
    tint = {2: (0.80, 0.60, 0.30), 3: (0.78, 0.79, 0.82), 4: (0.98, 0.72, 0.26)}[T]
    d = M.yellow_metal(g, tint=tint, rough=[0.32, 0.26, 0.22][T - 2], tarnish=[0.55, 0.6, 0.3][T - 2])
    zone = g.step(g.attr('fx'), 0.90, 0.99)
    if T >= 3: d = M.gild(g, d, zone, d if T == 3 else inlay_metal(g, 4), 62.0)
    rune = None
    if T == 2:      # one line of runes down the middle of the locket
        rune = M.ogham(g, g.x, g.z, cell=0.0088, stem=0.0005, tick=0.0028, seed=31.0)
        rune = g.mul(rune, g.mul(g.step(g.z, 0.0075, 0.0085), g.step(g.z, loc * 0.62 - 0.001, loc * 0.62 - 0.002)))
        d['base'] = g.col(rune, d['base'], (0.02, 0.02, 0.025)); d['h'] = g.sub(d['h'], g.mul(rune, 0.14))
    return g.finish(d['base'], d['rough'], d['metal'], d['h'], bevel=0.0007, glow=rune, glow_col=GLOW[T], glow_str=GLOW_STR[T])


if __name__ == '__main__':
    kind, tier = sys.argv[1], int(sys.argv[2])
    outroot = sys.argv[3] if len(sys.argv) > 3 else '/home/user/gear/out'
    reset()
    ob, socks, zm = build(kind, tier)
    if kind == 'curved': lib.BEND = S.curve(S.KIND[kind]['grip'] / 2 + 0.012 - zm, S.BEND[tier - 1])      # the blade's own circle
    name = f"Scabbard_{S.KIND[kind]['name']}_T{tier}_{TIER[tier]}"
    os.makedirs(os.path.join(outroot, name), exist_ok=True)
    json.dump({'sword': f"{S.KIND[kind]['name']}_T{tier}_{TIER[tier]}", 'sheathed_z_cm': round(-zm * 100, 3)},
              open(os.path.join(outroot, name, 'fit.json'), 'w'))
    finish_piece(ob, name, outroot, socks, res=2048, glow=GLOW_STR[tier])
