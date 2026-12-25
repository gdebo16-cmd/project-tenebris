"""Materials of the four armor tiers. Same recipes as the weapons (mats.py), plus what armor needs:
etched and gilded borders that follow a plate's own edge, roped rolled edges, stitched leather."""
import math
import mats as M
from mats import G
from common import GLOW, GLOW_STR, inlay_metal


def _finish(g, d, **kw):
    return g.finish(d['base'], d['rough'], d['metal'], d['h'], **kw)


def band(g, x, a, b, soft=0.0004):
    return g.mul(g.step(x, a - soft, a + soft), g.step(x, b + soft, b - soft))


def plate_mat(T):
    g = G('plate')
    if T == 1:   d = M.steel(g, tint=(0.25, 0.25, 0.255), rough=0.40, axis='z', forge=0.72, hammer=0.75, rust=0.35, edge_r=0.0010, forge_col=(0.078, 0.076, 0.077))
    elif T == 2: d = M.steel(g, tint=(0.60, 0.61, 0.62), rough=0.29, axis='z', hammer=0.12, rust=0.12, edge_r=0.0010, pits=0.3)
    elif T == 3: d = M.steel(g, tint=(0.60, 0.62, 0.68), rough=0.29, axis='z', blued=0.92, hammer=0.10, edge_r=0.0010, pits=0.0)
    else:        d = M.steel(g, tint=(0.80, 0.79, 0.74), rough=0.27, axis='z', hammer=0.08, edge_r=0.0010, pits=0.0)
    if T == 3: d['base'] = g.col(g.mul(g.inv(g.mul(g.edge(), 0.8)), 0.45), d['base'], (0.045, 0.065, 0.155))
    ed, gz = g.attr('ed'), g.attr('gz'); glow = None
    on = g.step(gz, 0.10, 0.15); wide = g.step(gz, 0.75, 0.85)
    if T == 1:      # a plain punched line
        ln = g.mul(band(g, ed, 0.0085, 0.0095), on)
        d['h'] = g.sub(d['h'], g.mul(ln, 0.35)); d['base'] = g.col(g.mul(ln, 0.7), d['base'], (0.03, 0.025, 0.02))
    else:
        hi = g.lerp(wide, 0.0115, [0, 0, 0.0125, 0.0185, 0.0200][T])
        l1 = band(g, ed, 0.0062, 0.0074)
        l2 = g.mul(g.step(ed, g.sub(hi, 0.0004), g.add(hi, 0.0002)), g.step(ed, g.add(hi, 0.0016), g.add(hi, 0.0010)))
        lines = g.mul(g.mx(l1, l2), on)
        if T >= 3:
            zone = g.mul(g.mul(g.step(ed, 0.0074, 0.0078), g.step(ed, hi, g.sub(hi, 0.0004))), on)
            d = M.gild(g, d, zone, inlay_metal(g, T), 62.0)
        d = M.layer(g, d, inlay_metal(g, T), lines)
        d['h'] = g.add(d['h'], g.mul(lines, 0.35))
        ru = M.ogham(g, g.attr('cu'), g.attr('cv'), cell=0.0105, stem=0.0006, tick=0.0062, seed=T * 7.0)
        ru = g.mul(g.mul(ru, g.step(g.attr('rune'), 0.4, 0.6)), g.step(ed, 0.026, 0.030))
        d['base'] = g.col(ru, d['base'], (0.02, 0.02, 0.025)); d['h'] = g.sub(d['h'], g.mul(ru, 0.16)); glow = ru
    return _finish(g, d, glow=glow, glow_col=GLOW[T], glow_str=GLOW_STR[T], bevel=0.0009)


def trim_mat(T, name='trim', rope=True):
    g = G(name)
    if T == 1:   d = M.steel(g, tint=(0.36, 0.36, 0.36), rough=0.40, forge=0.30, hammer=0.4, rust=0.3, edge_r=0.0008)
    elif T == 2: d = M.yellow_metal(g, tint=(0.80, 0.60, 0.30), rough=0.31, tarnish=0.55, pits=0.3)
    elif T == 3: d = M.yellow_metal(g, tint=(0.78, 0.79, 0.82), rough=0.26, tarnish=0.55, pits=0.0)
    else:        d = M.yellow_metal(g, tint=(0.98, 0.72, 0.26), rough=0.23, tarnish=0.32, pits=0.0)
    if rope and T >= 2:       # rolled edges are filed like twisted rope, as on 16th century armor
        s = g.m('SINE', g.add(g.mul(g.attr('cu'), 2 * math.pi / 0.0080), g.attr('cv')))
        gr = g.mul(g.step(s, -0.45, -0.95), g.attr('tone'))
        d['h'] = g.sub(d['h'], g.mul(gr, 0.45)); d['base'] = g.col(g.mul(gr, 0.55), d['base'], (0.06, 0.042, 0.025)); d['rough'] = g.add(d['rough'], g.mul(gr, 0.25))
    return _finish(g, d, bevel=0.0006)


TINT = {1: (0.135, 0.070, 0.036), 2: (0.115, 0.032, 0.024), 3: (0.030, 0.029, 0.036), 4: (0.030, 0.048, 0.135)}


def leather_mat(T, name, k=1.0, rough=0.56, wear=0.6, stitch=False, fine=False):
    g = G(name)
    d = M.leather(g, tint=tuple(c * k for c in TINT[T]), rough=rough, wear=wear)
    if stitch:
        ed = g.attr('ed'); along = g.add(g.attr('cu'), g.attr('cv'))
        groove = band(g, ed, 0.0068, 0.0088, 0.0006); dash = g.step(g.m('ABSOLUTE', g.sub(g.m('FRACT', g.m('DIVIDE', along, 0.0052)), 0.5)), 0.36, 0.30)
        th = g.mul(band(g, ed, 0.0072, 0.0084), dash)
        d['h'] = g.add(g.sub(d['h'], g.mul(groove, 0.5)), g.mul(th, 0.8))
        d['base'] = g.col(g.mul(groove, 0.5), d['base'], (0.01, 0.007, 0.005)); d['base'] = g.col(th, d['base'], (0.30, 0.23, 0.14))
    return _finish(g, d, bevel=0.0006)


def materials(T):
    gem = M.gem('gem', GLOW[T] if T > 1 else (0.5, 0.5, 0.5), {1: 0.0, 2: 1.5, 3: 2.0, 4: 2.2}[T])
    return dict(plate=plate_mat(T), trim=trim_mat(T), rivet=trim_mat(T, 'rivet', rope=False), gem=gem,
                leather=leather_mat(T, 'leather', stitch=True), strap=leather_mat(T, 'strap', 1.15, wear=0.8), glove=leather_mat(T, 'glove', 0.85, 0.6, 0.45),
                inner=leather_mat(1, 'inner', 0.55, 0.75, 0.2), sole=leather_mat(1, 'sole', 0.45, 0.7, 0.7))
