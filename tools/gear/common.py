"""What the four tiers share: names, glow colours, fittings, grips, hafts."""
import mats as M
from mats import G

TIER = {1: 'Common', 2: 'Magical', 3: 'Arcane', 4: 'Mythical'}
GLOW = {1: (0, 0, 0), 2: (0.30, 0.72, 1.0), 3: (0.62, 0.30, 1.0), 4: (1.0, 0.45, 0.08)}
GLOW_STR = {1: 0.0, 2: 1.5, 3: 5.0, 4: 7.0}


def fitting_mat(T, axis='x', name='fit'):
    g = G(name)
    if T == 1:   d = M.steel(g, tint=(0.30, 0.30, 0.30), rough=0.48, axis=axis, forge=0.75, forge_col=(0.075, 0.072, 0.07), hammer=0.5, rust=0.35)
    elif T == 2: d = M.yellow_metal(g, tint=(0.80, 0.60, 0.30), rough=0.32, tarnish=0.55, axis=axis)
    elif T == 3: d = M.yellow_metal(g, tint=(0.78, 0.79, 0.82), rough=0.26, tarnish=0.6, axis=axis)
    else:        d = M.yellow_metal(g, tint=(0.98, 0.72, 0.26), rough=0.22, tarnish=0.3, axis=axis)
    return g.finish(d['base'], d['rough'], d['metal'], d['h'], bevel=0.0009)


def grip_mat(T, name='grip'):
    g = G(name)
    tint = [(0.13, 0.068, 0.034), (0.10, 0.03, 0.022), (0.022, 0.022, 0.028), (0.03, 0.05, 0.14)][T - 1]
    d = M.leather(g, tint=tint, rough=[0.62, 0.55, 0.5, 0.48][T - 1], wear=[0.8, 0.6, 0.45, 0.35][T - 1])
    if T == 4:   # gold wire laid over blue leather: every third turn catches as metal
        e = g.edge(0.0006)
        wd = M.yellow_metal(g, tint=(0.98, 0.72, 0.26), rough=0.25, tarnish=0.2)
        d = M.layer(g, d, wd, g.step(e, 0.25, 0.6))
    return g.finish(d['base'], d['rough'], d['metal'], d['h'], bevel=0.0004)


def haft_mat(T, name='haft', axis='z'):
    g = G(name)
    tint = [(0.185, 0.112, 0.058), (0.20, 0.10, 0.05), (0.05, 0.04, 0.04), (0.42, 0.36, 0.28)][T - 1]
    d = M.wood(g, tint=tint, rough=[0.6, 0.5, 0.42, 0.4][T - 1], axis=axis, polish=0.5)
    return g.finish(d['base'], d['rough'], d['metal'], d['h'], bevel=0.0012)


def haft(name, z0, z1, rx, ry, butt=0.0, curve=0.0, n=20, power=2.3, knob=0.0):
    """A shaped wooden haft along Z. butt: flare at the bottom end; curve: gentle S toward +x."""
    import math
    from lib import sweep
    L = z1 - z0
    # the bend starts above the hand, so the grip wrap sits true on the wood
    pts = [(curve * math.sin(math.pi * max(0.0, (i / 40.0 - 0.55) / 0.45)) ** 2, 0, z0 + L * i / 40.0) for i in range(41)]
    def f(t):
        s = 1.0 + butt * max(0.0, 1 - t / 0.10) ** 2 + knob * math.exp(-((t - 0.02) / 0.02) ** 2)
        return s * (1 - 0.06 * t)
    return sweep(name, pts, lambda t: ry * f(t), lambda t: rx * f(t), n=n, power=power, round_ends=0.004)


def head_steel(g, T, grind='grind', axis='x'):
    if T == 1:   return M.steel(g, tint=(0.40, 0.40, 0.40), rough=0.42, axis=axis, forge=0.8, forge_col=(0.055, 0.053, 0.052), hammer=0.6, grind_attr=grind, rust=0.35)
    if T == 2:   return M.steel(g, tint=(0.60, 0.61, 0.62), rough=0.30, axis=axis, grind_attr=grind, rust=0.12)
    if T == 3:   return M.steel(g, tint=(0.60, 0.62, 0.68), rough=0.27, axis=axis, blued=0.92, pattern=0.4, grind_attr=grind, rust=0.0)
    return M.steel(g, tint=(0.80, 0.79, 0.74), rough=0.27, axis=axis, grind_attr=grind, rust=0.0)


def inlay_metal(g, T):
    tint = {2: (0.72, 0.44, 0.15), 3: (0.80, 0.81, 0.84), 4: (0.90, 0.56, 0.14)}[T]
    return M.yellow_metal(g, tint=tint, rough=0.25, tarnish=0.3)
