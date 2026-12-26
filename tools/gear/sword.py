"""Dagger, short sword, long sword and great sword, four tiers each. The two daggers of a pair are the same mesh.
Run: python3 sword.py <dagger|short|long|great> <1-4> [outroot]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from lib import *
import mats as M
from mats import G
from common import TIER, fitting_mat, grip_mat, GLOW

KIND = {
    'dagger': dict(L=0.285, w=0.0165, th=0.0034, grip=0.096, span=0.050, name='Dagger'),
    #        blade L, half w, half th, grip L, guard half span
    'short': dict(L=0.50, w=0.027, th=0.0028, grip=0.092, span=0.070, name='ShortSword'),
    'long':  dict(L=0.86, w=0.0245, th=0.0027, grip=0.150, span=0.105, name='LongSword'),
    'great': dict(L=1.18, w=0.029, th=0.0033, grip=0.300, span=0.170, name='GreatSword'),
    # its whole blade follows one circle (BEND, metres, by tier), so it slides out of a sheath with the same curve
    'curved': dict(L=0.285, w=0.0185, th=0.0036, grip=0.096, span=0.046, name='CurvedDagger'),
}
SMALL = ('dagger', 'curved')
BEND = (0.55, 0.42, 0.48, 0.38)


def curve(z0, R):
    """Lays everything above z0 along a circle of radius R toward -X: the outer edge looks to +X, the way an axe's edge does."""
    def f(p):
        x, y, z = p; a = (z - z0) / R
        return (x, y, z) if a <= 0 else (-R * (1 - math.cos(a)) + x * math.cos(a), y, z0 + R * math.sin(a) + x * math.sin(a))
    return f


def dome(T, R, fit, parts, zp):
    """The curved daggers' pommel: a low cap, wider than the fist, plain and without claws. Only its rim and top tell the tier."""
    if T == 2: parts.append(set_mat(xform(fluted('pommel', R * 1.12, 0.0175, n=14, turn=0.5, depth=0.07), (0, 0, zp), (math.pi, 0, 0)), fit))
    else:
        prof = [(0.0, -0.0140), (R * 0.34, -0.0134), (R * 0.80, -0.0098), (R * 1.06, -0.0052), (R * 1.08, -0.0028), (R * 0.84, 0.0), (0.0, 0.0010)]
        parts.append(set_mat(xform(lathe('pommel', fillet(prof, 0.0012, 3) if T != 3 else prof, 40 if T != 3 else 8, sharp_cols=() if T != 3 else range(8)), (0, 0, zp), (0, 0, math.pi / 8)), fit))
    if T == 4: parts.append(set_mat(xform(lathe('rim', fillet([(R * 0.9, -0.0016), (R * 1.16, -0.0016), (R * 1.16, 0.0016), (R * 0.9, 0.0016)], 0.0008), 40), (0, 0, zp - 0.0036)), fit))
    if T == 1: parts.append(set_mat(ball('peen', (0, 0, zp - 0.0138), 0.0040, 0.6), fit))
    if T >= 3: parts.append(set_mat(xform(crystal('gem', (0, 0, 0), 0.0050, 0.0036, 8, 0.7), (0, 0, zp - 0.0128), (math.pi, 0, 0)), M.gem('gemP', GLOW[T], 2.0)))
    return zp - 0.0175


def blade(name, L, w0, th0, z0, taper=0.35, leaf=0.0, waist=0.0, tip=0.18, s=0.45,
          fuller=(0.02, 0.62, 0.24, 0.0011), ricasso=0.0, rows=64):
    f0, f1, fwf, fd = fuller
    P, Ag, Af = [], [], []
    for j in range(rows + 1):
        u = j / rows; t = 1 - (1 - u) ** 1.5
        w = w0 * (1 - taper * t + leaf * math.sin(math.pi * t ** 1.5) - waist * math.sin(math.pi * min(1.0, t / 0.55)))
        th = th0 * (1 - 0.5 * t)
        ss = s
        if t > 1 - tip:
            q = (t - (1 - tip)) / tip
            w *= max(1 - q ** 2.2, 0.0) ** 0.8
            th *= max(1 - q ** 3, 0.0) ** 0.5
        if ricasso > 0 and t < ricasso + 0.03:
            k = min(1.0, max(0.0, (t - ricasso) / 0.03)); k = k * k * (3 - 2 * k)
            w = (w0 * 0.74) * (1 - k) + w * k
            ss = 0.88 * (1 - k) + s * k
            th = th0 * 1.25 * (1 - k) + th * k
        w = max(w, 0.00025); th = max(th, 0.00018)
        k = max(0.0, min(1.0, (t - f0) / 0.03, (f1 - t) / 0.09)) if fd > 0 else 0.0
        fde = fd * k * k * (3 - 2 * k)
        fn = min(fwf, ss - 0.06) if fd > 0 else ss * 0.5
        xs = [1.0, ss, fn, fn * 0.5, 0.0, -fn * 0.5, -fn, -ss, -1.0]
        def yy(xn):
            a = abs(xn)
            y = th * min(1.0, (1 - a) / (1 - ss))
            if fde > 0 and a < fn: y -= fde * (1 - (a / fn) ** 2)
            return y
        row = [(x * w, yy(x), z0 + L * t) for x in xs] + [(x * w, -yy(x), z0 + L * t) for x in xs[-2:0:-1]]
        gr = [max(0.0, (abs(x) - ss) / (1 - ss)) for x in xs]; gr = gr + gr[-2:0:-1]
        fu = [(1.0 if abs(x) < fn * 0.99 else 0.45 if abs(x) <= fn * 1.01 else 0.0) * (1 if fde > 0 else 0) for x in xs]
        fu = fu + fu[-2:0:-1]
        P.append(row); Ag.append(gr); Af.append(fu)
    return grid_obj(name, P, True, 'fan', 'fan', sharp_cols=(0, 8, 1, 7, 9, 15, 2, 6, 10, 14),
                    attrs={'grind': Ag, 'ful': Af})


def grip(name, z0, z1, rx, ry, style='strap', pitch=0.011, h=0.0009, swell=0.1, risers=(), n=72, taper=0.10):
    L = z1 - z0
    per = {'strap': 10, 'cord': 8, 'wire': 6, 'plain': 2}[style]
    nv = max(24, int(L / pitch * per))
    P = []
    for j in range(nv + 1):
        z = z0 + L * j / nv; t = j / nv
        sw = 1 + swell * math.sin(math.pi * t) - taper * (1 - t)
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n
            ph = ((z - z0) / pitch + i / n) % 1.0
            if style == 'strap': d = h * (1 - ph) ** 0.6
            elif style in ('cord', 'wire'): d = h * math.sqrt(max(0.0, 1 - (2 * ph - 1) ** 2))
            else: d = 0.0
            for zr, rh, rw in risers:
                d += rh * math.exp(-((z - zr) / rw) ** 2)
            ends = min(1.0, (z - z0) / 0.003, (z1 - z) / 0.003)
            d *= max(0.0, ends)
            c, s_ = math.cos(a), math.sin(a)
            row.append(((rx * sw + d) * c, (ry * sw + d) * s_, z))
        P.append(row)
    return grid_obj(name, P, True, 'fan', 'fan')


def ball(name, c, r, squash=1.0, segs=20):
    prof = [(r * math.sin(a), -r * squash * math.cos(a)) for a in np.linspace(0, math.pi, 11)]
    prof[0] = (0.0, prof[0][1]); prof[-1] = (0.0, prof[-1][1])
    o = lathe(name, prof, segs); xform(o, c); return o


def crystal(name, c, r, h, segs=6, up=1.0):
    prof = [(0.0, -h * 0.55), (r, 0.0), (r * 0.72, h * 0.45 * up), (0.0, h * up)]
    o = flat(lathe(name, prof, segs)); xform(o, c); return o


def fluted(name, r, h, n=9, turn=1.1, depth=0.10, segs=72, rows=30):
    """An egg-shaped knob cut with spiral flutes, along +Z from 0 to h."""
    P = []
    for j in range(rows + 1):
        t = j / rows
        q = r * (0.42 + 0.58 * math.sin(math.pi * min(1.0, t * 1.06) ** 1.25) ** 0.8) if t < 0.94 else r * 0.42 * max(0.02, (1 - t) / 0.06) ** 0.5
        k = depth * min(1.0, t / 0.12, (1 - t) / 0.12)
        P.append([(lambda a, e: (e * math.cos(a), e * math.sin(a), h * t))(2 * math.pi * i / segs, q * (1 - k * (1 - abs(math.sin(n / 2 * (2 * math.pi * i / segs + turn * t))) ** 0.7)))
                  for i in range(segs)])
    return grid_obj(name, P, True, 'fan', 'fan')


def guard(style, span, zg, hy, hz, tier):
    parts = []
    if style == 'straight':      # daggers: one straight bar, square to the blade; only its ends tell the tier
        x1 = span - 0.0055
        slim = {1: 0.30, 2: 0.36, 3: 0.44, 4: 0.40}[tier]
        f = lambda t: 1 - slim * min(1.0, abs(2 * t - 1) * 1.05) ** 0.9
        ridged = dict(n=12, power=1.3, sharp_cols=(0, 3, 6, 9)) if tier == 3 else dict(n=20, power=2.4)
        parts.append(sweep('guard', [(x, 0, zg) for x in np.linspace(-x1, x1, 33)], lambda t: hy * f(t), lambda t: hz * f(t),
                           round_ends=0.001, **ridged))
        for sgn in (-1, 1):
            lay = lambda o, x: (xform(o, (sgn * x, 0, zg), (0, sgn * math.pi / 2, 0)), parts.append(o))      # +Z of the part points outward
            r = hz * (1 - slim)
            if tier == 1:
                lay(lathe('knob', fillet([(0.0, -0.002), (r * 1.25, -0.002), (r * 1.55, 0.0015), (r * 1.45, 0.0050), (0.0, 0.0062)], 0.0012, 3), 24), x1)
                continue
            lay(lathe('collar', fillet([(r * 0.6, -0.0016), (r * 1.42, -0.0016), (r * 1.42, 0.0016), (r * 0.6, 0.0016)], 0.0007), 24), x1 - 0.0005)
            if tier == 2: lay(fluted('finial', 0.0052, 0.0125, n=7), x1 + 0.0006)                              # like the pommel
            if tier == 3: lay(flat(lathe('finial', [(0.0, 0.0), (r * 0.95, 0.0005), (r * 1.55, 0.0052), (0.0, 0.0150)], 6)), x1 + 0.0004)
            if tier == 4:
                lay(lathe('finial', fillet([(0.0, 0.0), (r * 0.85, 0.0005), (r * 1.65, 0.0050), (r * 1.10, 0.0088), (r * 0.62, 0.0100), (r * 0.80, 0.0122), (0.0, 0.0145)], 0.0008, 3), 28), x1 + 0.0004)
                lay(lathe('collar', fillet([(r * 0.6, -0.0012), (r * 1.30, -0.0012), (r * 1.30, 0.0012), (r * 0.6, 0.0012)], 0.0005), 24), x1 * 0.62)
        return parts
    npt = 33
    xs = [span * (2 * i / (npt - 1) - 1) for i in range(npt)]
    if style == 'bar':
        path = [(x, 0, zg) for x in xs]
        f = lambda t: 0.72 + 0.28 * (1 - abs(2 * t - 1) ** 1.6) + 0.22 * max(0, abs(2 * t - 1) - 0.86) / 0.14
        parts.append(sweep('guard', path, lambda t: hy * f(t), lambda t: hz * f(t), n=8,
                           round_ends=0.002, sharp_cols=range(8), rot=math.pi / 8))
    elif style == 'down':
        path = [(x, 0, zg + 0.20 * span * (abs(x) / span) ** 2.2) for x in xs]
        f = lambda t: 0.62 + 0.38 * (1 - abs(2 * t - 1) ** 1.3)
        parts.append(sweep('guard', path, lambda t: hy * f(t), lambda t: hz * f(t), n=20,
                           power=2.6, round_ends=0.002))
        for sgn in (-1, 1):
            parts.append(ball('finial', (sgn * (span + 0.003), 0, zg + 0.20 * span), hz * 1.05, 0.9))
            parts.append(lathe('collar', fillet([(hz * 0.5, -0.0025), (hz * 0.95, -0.0025), (hz * 0.95, 0.0025), (hz * 0.5, 0.0025)], 0.001), 16))
            xform(parts[-1], (sgn * (span - 0.006), 0, zg + 0.20 * span * 0.88), (0, math.pi / 2 - sgn * 0.33, 0))
    else:   # wing: swept, pointed quillons that rise toward the blade
        rise = 0.34 if style == 'wing' else 0.5
        def zc(x):
            a = abs(x) / span
            return zg + span * (rise * a ** 2.0 - 0.10 * math.sin(math.pi * a))
        path = [(x, 0, zc(x)) for x in xs]
        f = lambda t: max(0.06, (1 - abs(2 * t - 1) ** 2.2)) ** 0.75
        parts.append(sweep('guard', path, lambda t: hy * (0.35 + 0.65 * f(t)), lambda t: hz * 1.15 * f(t), n=12,
                           power=1.25, round_ends=0.0015, sharp_cols=(0, 3, 6, 9)))
        if style == 'crown':   # a second, smaller pair sweeping back over the hand
            for sgn in (-1, 1):
                p2 = [(sgn * span * a * 0.62, 0, zg - span * (0.05 + 0.42 * a ** 1.7)) for a in np.linspace(0.12, 1, 14)]
                parts.append(sweep('guard2', p2, lambda t: hy * 0.7 * (1 - t) ** 0.6 + 0.0006,
                                   lambda t: hz * 0.8 * (1 - t) ** 0.6 + 0.0006, n=12, power=1.25,
                                   round_ends=0.001, sharp_cols=(0, 3, 6, 9)))
    return parts


def build(kind, tier):
    K = KIND[kind]; T = tier
    L, w, th, gl, span = K['L'], K['w'], K['th'], K['grip'], K['span']
    zg = gl / 2 + 0.007            # middle of the guard
    zb = gl / 2 + 0.012            # blade starts
    fit = fitting_mat(T); gm = grip_mat(T)
    parts = []

    # ---- blade shape per kind and tier
    bp = dict(taper=0.30, tip=0.16, s=0.46, fuller=(0.015, 0.60, 0.26, 0.0011))
    if kind == 'dagger':     # slim and stiff, for the thrust
        bp = [dict(taper=0.30, tip=0.24, s=0.10, fuller=(0.02, 0.30, 0.0, 0.0)),
              dict(taper=0.38, tip=0.20, s=0.42, fuller=(0.03, 0.66, 0.30, 0.0012)),
              dict(taper=0.26, leaf=0.12, waist=0.14, tip=0.30, s=0.38, fuller=(0.03, 0.70, 0.27, 0.0012)),
              dict(taper=0.20, leaf=0.26, waist=0.22, tip=0.34, s=0.34, fuller=(0.03, 0.76, 0.25, 0.0012))][T - 1]
    elif kind == 'curved':   # broad at the guard, running out to a long point
        bp = [dict(taper=0.40, tip=0.42, s=0.12, fuller=(0.02, 0.30, 0.0, 0.0)),
              dict(taper=0.44, leaf=0.06, tip=0.40, s=0.40, fuller=(0.03, 0.66, 0.26, 0.0012)),
              dict(taper=0.36, waist=0.10, leaf=0.10, tip=0.46, s=0.36, fuller=(0.03, 0.66, 0.24, 0.0012)),
              dict(taper=0.30, waist=0.18, leaf=0.26, tip=0.44, s=0.34, fuller=(0.03, 0.70, 0.23, 0.0012))][T - 1]
    elif kind == 'short':
        bp = [dict(taper=0.22, leaf=0.10, tip=0.26, s=0.30, fuller=(0.02, 0.55, 0.20, 0.0009)),
              dict(taper=0.25, leaf=0.16, waist=0.05, tip=0.26, s=0.40, fuller=(0.02, 0.62, 0.22, 0.0011)),
              dict(taper=0.20, leaf=0.20, waist=0.10, tip=0.30, s=0.34, fuller=(0.02, 0.70, 0.18, 0.0012)),
              dict(taper=0.18, leaf=0.26, waist=0.14, tip=0.34, s=0.30, fuller=(0.02, 0.78, 0.16, 0.0012))][T - 1]
    elif kind == 'long':
        bp = [dict(taper=0.38, tip=0.14, s=0.50, fuller=(0.015, 0.58, 0.30, 0.0011)),
              dict(taper=0.42, tip=0.16, s=0.46, fuller=(0.015, 0.66, 0.26, 0.0012)),
              dict(taper=0.40, leaf=0.05, waist=0.05, tip=0.20, s=0.36, fuller=(0.015, 0.74, 0.20, 0.0012)),
              dict(taper=0.36, leaf=0.10, waist=0.09, tip=0.24, s=0.32, fuller=(0.015, 0.82, 0.17, 0.0012))][T - 1]
    else:
        bp = [dict(taper=0.30, tip=0.13, s=0.50, ricasso=0.13, fuller=(0.16, 0.50, 0.30, 0.0012)),
              dict(taper=0.34, tip=0.14, s=0.46, ricasso=0.14, fuller=(0.17, 0.62, 0.26, 0.0013)),
              dict(taper=0.32, leaf=0.05, tip=0.18, s=0.38, ricasso=0.14, fuller=(0.17, 0.72, 0.20, 0.0013)),
              dict(taper=0.30, leaf=0.09, waist=0.03, tip=0.22, s=0.34, ricasso=0.15, fuller=(0.18, 0.80, 0.17, 0.0013))][T - 1]
    b = blade('blade', L, w, th, zb, **bp)
    f0, f1 = bp['fuller'][0], bp['fuller'][1]
    set_mat(b, blade_mat(T, zb + L * (1 - (1 - (f0 + 0.03)) ** (1 / 1.0)), zb + L * (f1 - 0.07), w * bp["fuller"][2], 1.8 if kind in SMALL else 1.0))
    parts.append(b)

    # ---- guard
    style = 'straight' if kind in SMALL else ['bar', 'down', 'wing', 'crown'][T - 1]
    hy, hz = {'great': (0.0095, 0.0078), 'dagger': (0.0070, 0.0052), 'curved': (0.0070, 0.0052)}.get(kind, (0.0075, 0.0062))
    for o in guard(style, span, zg, hy, hz, T): parts.append(set_mat(o, fit))
    # centre block that seats the blade
    cz = [zg - hz * 1.5, zg - hz * 1.2, zg, zg + hz * 1.3, zg + hz * (2.6 if T > 1 else 1.6)]
    prof = [0.86, 1.0, 1.08, 1.0, 0.80]
    blk = sweep('block', [(0, 0, z) for z in np.interp(np.linspace(0, 1, 13), np.linspace(0, 1, 5), cz)],
                lambda t: hy * 1.25 * np.interp(t, np.linspace(0, 1, 5), prof),
                lambda t: w * (1.16 if kind not in SMALL else 1.10) * np.interp(t, np.linspace(0, 1, 5), prof) * (1 - (0.28 * t if T > 1 else 0)),
                n=24, power=4.0 if T < 3 else 2.4, round_ends=0.0012)
    parts.append(set_mat(blk, fit))
    if T >= 3:
        gcol = GLOW[T]
        for sy in (-1, 1):
            c = crystal('gem', (0, 0, 0), 0.0052 if kind != 'great' else 0.0065, 0.004, 8, 0.6)
            xform(c, (0, sy * hy * 1.22, zg), (sy * -math.pi / 2, 0, 0))
            parts.append(set_mat(c, M.gem('gem%d' % sy, gcol, 3.0)))
            bz = lathe('bezel', fillet([(0.0050, -0.001), (0.0072, -0.001), (0.0072, 0.0012), (0.0056, 0.0018)], 0.0005), 20)
            xform(bz, (0, sy * hy * 1.18, zg), (sy * -math.pi / 2, 0, 0)); parts.append(set_mat(bz, fit))
    if kind == 'great':   # parrying lugs above the ricasso
        zr = zb + L * (1 - (1 - (bp['ricasso'] - 0.01)) ** (1 / 1.0)) * 0.72
        for sgn in (-1, 1):
            p = [(sgn * (w * 0.6 + w * 1.25 * a), 0, zr + 0.022 * a ** 2 * (1 if T < 3 else 2.2)) for a in np.linspace(0, 1, 9)]
            lg = sweep('lug', p, lambda t: th * 1.5 * (1 - t) + 0.0005, lambda t: 0.011 * (1 - t) ** 0.8 + 0.0006,
                       n=8, round_ends=0.0008, sharp_cols=(0, 2, 4, 6))
            parts.append(set_mat(lg, b.data.materials[0]))

    # ---- grip
    rx, ry = {'great': (0.0155, 0.0125), 'dagger': (0.0122, 0.0100), 'curved': (0.0124, 0.0102)}.get(kind, (0.0135, 0.0105))
    z0, z1 = -gl / 2, gl / 2
    sw = {'swell': -0.10, 'taper': 0.0} if kind == 'curved' else {}      # waisted, to sit between the cap and the guard
    if T == 1:
        gp = grip('grip', z0, z1, rx, ry, 'strap', 0.012, 0.0010, **sw)
    elif T == 2:
        ris = [(z0 + gl * f, 0.0011, 0.0022) for f in ((0.5,) if kind == 'short' or kind in SMALL else (0.33, 0.66) if kind == 'long' else (0.25, 0.5, 0.75))]
        gp = grip('grip', z0, z1, rx, ry, 'strap', 0.009, 0.0007, risers=ris, **sw)
    elif T == 3:
        gp = grip('grip', z0, z1, rx * 0.97, ry * 0.97, 'cord', 0.0032, 0.0011, **(sw or dict(swell=0.14)))
    else:
        gp = grip('grip', z0, z1, rx * 0.95, ry * 0.95, 'wire', 0.0021, 0.0008, **(sw or dict(swell=0.16)))
    parts.append(set_mat(gp, gm))
    # ferrules at both ends of the grip (and a middle band on long grips)
    bands = [z0 + 0.003, z1 - 0.003] + ([0.0] if kind == 'great' or (T == 4 and kind == 'long') else [])
    if T > 1 or kind == 'great':
        for zz in bands:
            fr = lathe('ferrule', fillet([(rx * 0.9, -0.004), (rx * 1.16, -0.004), (rx * 1.2, 0.0), (rx * 1.16, 0.004), (rx * 0.9, 0.004)], 0.0012), 40,
                       squash=(1, ry / rx))
            xform(fr, (0, 0, zz)); parts.append(set_mat(fr, fit))

    # ---- pommel
    zp = z0 - 0.002
    R = 0.0165 if kind == 'dagger' else 0.021 if kind == 'short' else 0.024 if kind == 'long' else 0.027
    if kind == 'curved': zend = dome(T, 0.0165, fit, parts, zp)
    elif kind == 'dagger' and T == 1:      # a flat forged disc that locks the fist
        pm = lathe('pommel', fillet([(0.0, -0.0115), (0.0045, -0.0110), (0.0060, -0.0082), (0.0190, -0.0070), (0.0200, -0.0045), (0.0190, -0.0020), (0.0100, 0.0), (0.0, 0.0)], 0.0012, 3), 40)
        xform(pm, (0, 0, zp + 0.001)); parts.append(set_mat(pm, fit)); zend = zp - 0.0105
    elif kind == 'dagger' and T == 2:    # spiral-fluted egg, like its guard's ends
        nk = lathe('neck', fillet([(0.0, -0.007), (0.0085, -0.007), (0.0075, -0.004), (0.0125, -0.0015), (0.0125, 0.001), (0.0, 0.001)], 0.0010, 3), 40)
        xform(nk, (0, 0, zp)); parts.append(set_mat(nk, fit))
        pm = fluted('pommel', 0.0150, 0.031, n=11, turn=1.3); xform(pm, (0, 0, zp - 0.006), (math.pi, 0, 0)); parts.append(set_mat(pm, fit))
        pb = ball('peen', (0, 0, zp - 0.0378), 0.0034, 0.8); parts.append(set_mat(pb, fit)); zend = zp - 0.040
    elif T == 1:     # plain forged wheel
        Tk = R * 0.42
        prof = fillet([(0.0, -Tk * 1.2), (R * 0.42, -Tk * 1.2), (R * 0.52, -Tk), (R * 0.86, -Tk * 0.9), (R, -Tk * 0.4),
                       (R, Tk * 0.4), (R * 0.86, Tk * 0.9), (R * 0.52, Tk), (R * 0.42, Tk * 1.2), (0.0, Tk * 1.2)], 0.002, 3)
        pm = lathe('pommel', prof, 40); xform(pm, (0, 0, zp - R * 0.86), (math.pi / 2, 0, 0))
        parts.append(set_mat(pm, fit)); zend = zp - R * 1.86
    elif T == 2:   # faceted scent-stopper
        Lp = R * 1.9
        prof = [(rx * 0.95, 0.0), (rx * 1.05, -Lp * 0.08), (R * 0.72, -Lp * 0.32), (R, -Lp * 0.62), (R * 0.82, -Lp * 0.86), (R * 0.36, -Lp), (0.0, -Lp * 1.02)]
        pm = lathe('pommel', fillet(prof, 0.0025, 3)[::-1], 8, sharp_cols=range(8)); xform(pm, (0, 0, zp), (0, 0, math.pi / 8))
        parts.append(set_mat(pm, fit))
        pb = ball('peen', (0, 0, zp - Lp * 1.03), 0.0042, 0.7); parts.append(set_mat(pb, fit)); zend = zp - Lp * 1.06
    else:          # crystal held in a cup with claws
        Lp = R * 1.25
        prof = fillet([(rx * 0.95, 0.0), (rx * 1.12, -Lp * 0.12), (R * 0.80, -Lp * 0.5), (R * 0.92, -Lp * 0.9), (R * 0.80, -Lp * 1.0), (R * 0.62, -Lp * 0.96)], 0.002, 3)
        pm = lathe('pommel', prof[::-1], 40); xform(pm, (0, 0, zp)); parts.append(set_mat(pm, fit))
        gr_ = R * (0.70 if T == 3 else 0.80); gh = R * (1.5 if T == 3 else 2.0)
        cz_ = zp - Lp * 0.96 - gh * 0.42
        c = crystal('gem', (0, 0, 0), gr_, gh, 6 if T == 3 else 8, 1.0)
        xform(c, (0, 0, cz_), (math.pi, 0, 0)); parts.append(set_mat(c, M.gem('gemP', GLOW[T], 3.5)))
        ncl = 3 if T == 3 else 4
        for i in range(ncl):
            a = 2 * math.pi * i / ncl + 0.4
            pth = [(math.cos(a) * rr, math.sin(a) * rr, zz) for rr, zz in
                   ((R * 0.84, zp - Lp * 0.7), (R * 0.9, zp - Lp * 1.0), (gr_ * 1.06, cz_ + gh * 0.02), (gr_ * 0.80, cz_ - gh * 0.42), (gr_ * 0.42, cz_ - gh * 0.72))]
            pp = [Vector(p) for p in pth]
            sm = []
            for k in range(len(pp) - 1):
                for q in np.linspace(0, 1, 5, endpoint=False): sm.append(pp[k].lerp(pp[k + 1], q))
            sm.append(pp[-1])
            cl = sweep('claw', sm, lambda t: 0.0030 * (1 - 0.7 * t), lambda t: 0.0020 * (1 - 0.6 * t), n=10, round_ends=0.001,
                       up=(math.cos(a), math.sin(a), 0))
            parts.append(set_mat(cl, fit))
        zend = cz_ - gh * 0.55
    ob = join(parts, K['name'])
    socks = {'Grip': (0, 0, 0), 'Base': (0, 0, zb), 'Tip': (0, 0, zb + L), 'Pommel': (0, 0, zend)}
    return ob, socks


def blade_mat(T, za, zb_, fw, bold=1.0):
    g = G('blade')
    if T == 1:
        d = M.steel(g, tint=(0.50, 0.50, 0.50), rough=0.40, forge=0.30, forge_col=(0.20, 0.195, 0.19), edge_r=0.0004, grind_attr='grind', fuller_attr='ful', rust=0.3)
    elif T == 2:
        d = M.steel(g, tint=(0.62, 0.63, 0.64), rough=0.27, edge_r=0.0004, grind_attr='grind', fuller_attr='ful', rust=0.1)
    elif T == 3:
        d = M.steel(g, tint=(0.60, 0.62, 0.68), rough=0.26, edge_r=0.0004, blued=0.92, pattern=0.5, grind_attr='grind', rust=0.0)
    else:
        d = M.steel(g, tint=(0.80, 0.79, 0.74), rough=0.24, edge_r=0.0004, grind_attr='grind', rust=0.0)
    glow = None
    if T >= 2:
        rune = M.ogham(g, g.x, g.z, cell=fw * 2.3, stem=fw * 0.10 * bold, tick=fw * 0.62, seed=T * 7.0)
        rng = g.mul(g.step(g.z, za, za + 0.012), g.step(g.z, zb_, zb_ - 0.03))
        inside = g.step(g.attr('ful'), 0.55, 0.8)
        if T == 4:     # the whole fuller is laid with gold, the runes cut through it
            gd = M.yellow_metal(g, tint=(0.95, 0.70, 0.28), rough=0.24, tarnish=0.25)
            gm_ = g.mul(inside, g.step(g.z, za - 0.02, za - 0.01))
            d = M.layer(g, d, gd, gm_)
        rune = g.mul(g.mul(rune, rng), inside)
        d['base'] = g.col(rune, d['base'], (0.02, 0.02, 0.025))
        d['h'] = g.sub(d['h'], g.mul(rune, 0.14 * bold))
        d['rough'] = g.add(d['rough'], g.mul(rune, 0.3))
        glow = rune
    return g.finish(d['base'], d['rough'], d['metal'], d['h'], glow=glow, glow_col=GLOW[T],
                    glow_str=[0, 1.5, 5.0, 7.0][T - 1])


if __name__ == '__main__':
    kind, tier = sys.argv[1], int(sys.argv[2])
    outroot = sys.argv[3] if len(sys.argv) > 3 else '/home/user/gear/out'
    reset()
    ob, socks = build(kind, tier)
    if kind == 'curved': lib.BEND = curve(socks['Base'][2], BEND[tier - 1])      # after the bake, so the runes stay on the blade
    name = f"{KIND[kind]['name']}_T{tier}_{TIER[tier]}"
    finish_piece(ob, name, outroot, socks, res=2048, glow=[0, 1.5, 5.0, 7.0][tier - 1])
