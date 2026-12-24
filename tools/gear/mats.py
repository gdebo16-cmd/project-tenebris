"""Procedural gear materials. They are only the SOURCE: every piece is baked to
plain texture maps (lib.bake), and Unreal only ever sees those maps."""
import bpy, math

D = bpy.data
Sock = bpy.types.NodeSocket


class G:
    def __init__(s, name):
        s.mat = D.materials.new(name)
        if not s.mat.node_tree: s.mat.use_nodes = True
        s.nt = s.mat.node_tree
        for n in list(s.nt.nodes): s.nt.nodes.remove(n)
        s.N, s.L = s.nt.nodes, s.nt.links
        tc = s.N.new('ShaderNodeTexCoord')
        s.co = tc.outputs['Object']
        sx = s.N.new('ShaderNodeSeparateXYZ'); s.L.new(s.co, sx.inputs[0])
        s.x, s.y, s.z = sx.outputs[0], sx.outputs[1], sx.outputs[2]
        s._edge = s._cav = None

    def put(s, inp, v):
        if isinstance(v, Sock): s.L.new(v, inp)
        elif v is not None:
            try: inp.default_value = v
            except Exception: inp.default_value = (v, v, v, 1) if len(inp.default_value) == 4 else (v, v, v)

    def n(s, typ, ins=None, **props):
        nd = s.N.new(typ)
        for k, v in props.items(): setattr(nd, k, v)
        for k, v in (ins or {}).items(): s.put(nd.inputs[k], v)
        return nd

    def m(s, op, a, b=None, c=None, clamp=False):
        nd = s.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        s.put(nd.inputs[0], a)
        if b is not None: s.put(nd.inputs[1], b)
        if c is not None: s.put(nd.inputs[2], c)
        return nd.outputs[0]

    def add(s, a, b): return s.m('ADD', a, b)
    def sub(s, a, b): return s.m('SUBTRACT', a, b)
    def mul(s, a, b): return s.m('MULTIPLY', a, b)
    def sat(s, a): return s.m('MULTIPLY', a, 1.0, clamp=True)
    def inv(s, a): return s.m('SUBTRACT', 1.0, a, clamp=True)
    def mx(s, a, b): return s.m('MAXIMUM', a, b)

    def step(s, x, lo, hi):
        nd = s.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        s.put(nd.inputs[0], x); s.put(nd.inputs[1], lo); s.put(nd.inputs[2], hi)
        return nd.outputs[0]

    def lerp(s, f, a, b):
        nd = s.n('ShaderNodeMix', data_type='FLOAT')
        s.put(nd.inputs[0], f); s.put(nd.inputs[2], a); s.put(nd.inputs[3], b)
        return nd.outputs[0]

    def col(s, f, a, b, blend='MIX'):
        nd = s.n('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        s.put(nd.inputs[0], f)
        for i, v in ((6, a), (7, b)):
            if isinstance(v, Sock): s.L.new(v, nd.inputs[i])
            else: nd.inputs[i].default_value = (*v[:3], 1)
        return nd.outputs[2]

    def vec(s, x, y, z):
        nd = s.n('ShaderNodeCombineXYZ')
        for i, v in enumerate((x, y, z)): s.put(nd.inputs[i], v)
        return nd.outputs[0]

    def scale(s, v, sc):
        nd = s.n('ShaderNodeVectorMath', operation='MULTIPLY')
        s.L.new(v, nd.inputs[0]); nd.inputs[1].default_value = sc
        return nd.outputs[0]

    def noise(s, v, scale=1.0, detail=3.0, rough=0.5, dist=0.0, col=False):
        nd = s.n('ShaderNodeTexNoise')
        s.L.new(v, nd.inputs['Vector']); nd.inputs['Scale'].default_value = scale
        nd.inputs['Detail'].default_value = detail; nd.inputs['Roughness'].default_value = rough
        nd.inputs['Distortion'].default_value = dist
        return nd.outputs[1] if col else nd.outputs[0]

    def voro(s, v, scale=1.0, feature='F1', rand=1.0, out=0):
        nd = s.n('ShaderNodeTexVoronoi', feature=feature)
        s.L.new(v, nd.inputs['Vector']); nd.inputs['Scale'].default_value = scale
        nd.inputs['Randomness'].default_value = rand
        return nd.outputs[out]

    def attr(s, name):
        return s.n('ShaderNodeAttribute', attribute_name=name).outputs['Fac']

    def white(s, w):
        nd = s.n('ShaderNodeTexWhiteNoise', noise_dimensions='1D'); s.put(nd.inputs['W'], w)
        return nd.outputs['Value']

    # --- masks that read the real shape
    def edge(s, radius=0.0012):
        """1 on convex edges (where hands and knocks polish and chip)."""
        if s._edge is None:
            bv = s.n('ShaderNodeBevel', samples=6); bv.inputs['Radius'].default_value = radius
            geo = s.n('ShaderNodeNewGeometry')
            d = s.n('ShaderNodeVectorMath', operation='DOT_PRODUCT')
            s.L.new(bv.outputs[0], d.inputs[0]); s.L.new(geo.outputs['Normal'], d.inputs[1])
            pt = geo.outputs['Pointiness']
            e1 = s.step(s.m('SUBTRACT', 1.0, d.outputs['Value']), 0.004, 0.09)
            e2 = s.step(pt, 0.52, 0.62)
            hub = s.n('ShaderNodeMath', operation='MULTIPLY'); hub.label = 'EDGE_HUB'; hub.inputs[1].default_value = 1.0
            s.L.new(s.mx(e1, e2), hub.inputs[0])
            s._edge = hub.outputs[0]; s._bevel = bv.outputs[0]
        return s._edge

    def cavity(s, dist=0.012):
        if s._cav is None:
            ao = s.n('ShaderNodeAmbientOcclusion', samples=8, only_local=True)
            ao.inputs['Distance'].default_value = dist
            hub = s.n('ShaderNodeMath', operation='MULTIPLY'); hub.label = 'CAV_HUB'; hub.inputs[1].default_value = 1.0
            s.L.new(s.step(ao.outputs['AO'], 0.92, 0.45), hub.inputs[0])
            s._cav = hub.outputs[0]
        return s._cav

    def finish(s, base, rough, metal, h=None, glow=None, glow_col=(0.3, 0.6, 1.0), glow_str=6.0,
               bevel=0.0008, extra_mask=None):
        s.edge()
        bs = s.n('ShaderNodeBsdfPrincipled')
        out = s.n('ShaderNodeOutputMaterial'); s.L.new(bs.outputs[0], out.inputs[0])
        bv = s.n('ShaderNodeBevel', samples=6); bv.inputs['Radius'].default_value = bevel
        nrm = bv.outputs[0]
        if h is not None:
            bp = s.n('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.0
            bp.inputs['Distance'].default_value = 0.001
            s.L.new(h, bp.inputs['Height']); s.L.new(nrm, bp.inputs['Normal']); nrm = bp.outputs[0]
        s.L.new(nrm, bs.inputs['Normal'])
        s.put(bs.inputs['Base Color'], base); s.put(bs.inputs['Roughness'], s.sat(rough) if isinstance(rough, Sock) else rough)
        s.put(bs.inputs['Metallic'], metal)
        g0 = glow if glow is not None else 0.0
        if glow is not None:
            ec = s.col(glow, (0, 0, 0), glow_col)
            s.L.new(ec, bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = glow_str
        else:
            bs.inputs['Emission Color'].default_value = (0, 0, 0, 1)
        mk = s.n('ShaderNodeCombineColor'); mk.label = 'BAKE_MASK'
        s.put(mk.inputs[0], s.edge()); s.put(mk.inputs[1], s.cavity()); s.put(mk.inputs[2], g0)
        return s.mat


def ogham(g, x, z, cell=0.006, stem=0.0004, tick=0.0022, seed=0.0, across=False):
    """Our own rune line: separate angular signs, each a stave with one or two slanted arms.
    x across the line, z along it (metres). `across`: the signs stand upright across the line (axe, shield ring)."""
    zc = g.m('DIVIDE', z, cell)
    cid = g.m('FLOOR', zc)
    v = g.mul(g.sub(g.m('FRACT', zc), 0.5), cell)          # along the line, zero in the middle of a sign
    rnd = lambda k: g.white(g.add(cid, seed + k))
    if across: up, side, hh, hw = x, v, tick, cell * 0.32
    else:      up, side, hh, hw = v, x, cell * 0.39, tick
    ab = lambda q: g.m('ABSOLUTE', q)
    inside = g.mul(g.step(ab(up), hh, hh * 0.94), g.step(ab(side), hw, hw * 0.9))
    pos = g.mul(g.m('FLOOR', g.mul(rnd(0.0), 3.0)), 0.5)   # stave left, middle or right
    s0 = g.mul(g.sub(pos, 0.5), hw * 1.6)
    ds = g.sub(side, s0)
    stave = g.step(ab(ds), stem * 1.3, stem * 0.7)
    out = stave
    for k in (1.0, 2.0):                                   # arms: slanted strokes that meet the stave at different heights
        at = g.mul(g.sub(g.white(g.add(cid, seed + k * 13.7)), 0.5), hh * 1.5)
        sl = g.sub(g.mul(g.step(rnd(k * 29.3), 0.49, 0.51), 1.7), 0.85)
        arm = g.step(ab(g.sub(g.sub(up, at), g.mul(ds, sl))), stem * 1.7, stem * 0.9)
        out = g.mx(out, g.mul(arm, 1.0 if k < 1.5 else g.step(rnd(91.0), 0.34, 0.36)))
    return g.sat(g.mul(out, inside))


def scroll(g, scale=45.0):
    """Etched vine scrollwork: curling thin lines with small leaves. 1 on the raised, gilded part."""
    n = g.noise(g.co, scale, 1.0, 0.4, dist=1.6)
    line = g.step(g.m('ABSOLUTE', g.m('SINE', g.mul(n, 34.0))), 0.42, 0.22)
    leaf = g.step(g.voro(g.co, scale * 5.0), 0.30, 0.22)
    return g.sat(g.mx(line, g.mul(leaf, 0.9)))


def gild(g, d, zone, inlay, scale):
    """Fill `zone` with gilded scrollwork over darkened, etched ground."""
    sc = g.mul(scroll(g, scale), zone)
    d['base'] = g.col(g.mul(zone, 0.8), d['base'], (0.03, 0.03, 0.035))
    d['rough'] = g.add(d['rough'], g.mul(zone, 0.18))
    d['h'] = g.sub(d['h'], g.mul(zone, 0.12))
    out = layer(g, d, inlay, sc)
    out['h'] = g.add(d['h'], g.mul(sc, 0.12))
    return out


def steel(g, tint=(0.56, 0.57, 0.58), rough=0.32, axis='z', forge=0.0, blued=0.0, hammer=0.0,
          rust=0.15, grind_attr=None, fuller_attr=None, pattern=0.0, forge_col=(0.028, 0.026, 0.026), edge_r=0.0012):
    """Returns base, rough, metal, height sockets. forge: share of black forge scale left on.
    grind_attr: vertex attribute that is 1 at the cutting edge (a bright ground band)."""
    co = g.co
    g.edge(edge_r)
    an = {'z': (260, 260, 9), 'x': (9, 260, 260), 'y': (260, 9, 260)}[axis]
    brush = g.noise(g.scale(co, an), 1.0, 4, 0.6)
    big = g.noise(co, 14.0, 4, 0.55)
    mid = g.noise(co, 70.0, 3, 0.5)
    scr = g.noise(g.scale(co, tuple(a * 2.2 for a in an)), 1.0, 2, 0.5, dist=0.6)
    scr_m = g.step(scr, 0.66, 0.74)
    pit = g.voro(co, 1400.0)
    pit_m = g.mul(g.step(pit, 0.32, 0.12), g.step(big, 0.52, 0.66))
    e, c = g.edge(), g.cavity()
    base = g.col(g.step(big, 0.3, 0.75), tuple(t * 0.86 for t in tint), tint)
    r = g.add(rough, g.mul(g.sub(brush, 0.5), 0.14))
    r = g.add(r, g.mul(g.sub(mid, 0.5), 0.16))
    h = g.mul(g.sub(brush, 0.5), 0.004)
    if pattern > 0:      # folded, watered steel
        wv = g.noise(g.scale(co, (40, 40, 9)), 1.0, 2, 0.5, dist=2.5)
        band = g.m('SINE', g.mul(wv, 90.0))
        pm = g.mul(g.step(band, -0.2, 0.6), pattern)
        base = g.col(pm, base, tuple(t * 0.55 for t in tint))
        r = g.add(r, g.mul(pm, 0.08))
    if hammer > 0:
        hv = g.voro(co, 95.0, 'SMOOTH_F1')
        h = g.add(h, g.mul(g.step(hv, 0.0, 0.5), 0.35 * hammer))
        r = g.add(r, g.mul(g.sub(hv, 0.3), 0.15 * hammer))
    if blued > 0:
        bl = g.mul(g.add(0.90, g.mul(g.step(big, 0.25, 0.7), 0.10)), blued)
        bl = g.mul(bl, g.inv(g.mul(e, 0.9)))
        base = g.col(bl, base, (0.035, 0.045, 0.075))
        r = g.add(r, g.mul(bl, 0.08))
    if forge > 0:
        fn = g.noise(co, 38.0, 5, 0.62)
        fm = g.mul(g.step(fn, 0.42 - 0.5 * forge, 0.80 - 0.5 * forge), min(1.0, 0.35 + forge))
        if grind_attr:
            fm = g.mul(fm, g.step(g.attr(grind_attr), 0.62, 0.42))
        fm = g.mul(fm, g.inv(g.mul(e, 0.85)))
        sc_h = g.noise(co, 420.0, 3, 0.7)
        base = g.col(fm, base, forge_col)
        r = g.lerp(fm, r, g.add(0.5, g.mul(sc_h, 0.3)))
        h = g.add(h, g.mul(fm, g.add(0.05, g.mul(sc_h, 0.09))))
    if grind_attr:
        ga = g.attr(grind_attr)
        gm = g.step(ga, 0.80, 0.86)
        gb = g.noise(g.scale(co, (30, 600, 600) if axis == 'z' else (600, 600, 30)), 1.0, 2, 0.5)
        base = g.col(gm, base, tuple(min(1.0, t * 1.18) for t in tint))
        r = g.lerp(gm, r, g.add(0.16, g.mul(gb, 0.14)))
    if fuller_attr:
        fa = g.attr(fuller_attr)
        base = g.col(g.mul(fa, 0.45), base, (0.07, 0.065, 0.06))
        r = g.add(r, g.mul(fa, 0.16))
    # life: scratches, pits, polished edges, grime in the hollows
    base = g.col(g.mul(scr_m, 0.35), base, tuple(min(1, t * 1.25) for t in tint))
    r = g.add(r, g.mul(scr_m, 0.12)); h = g.sub(h, g.mul(scr_m, 0.02))
    base = g.col(pit_m, base, (0.06, 0.045, 0.035)); r = g.add(r, g.mul(pit_m, 0.3))
    h = g.sub(h, g.mul(pit_m, 0.06))
    ew = g.mul(e, g.step(mid, 0.25, 0.6))
    base = g.col(g.mul(ew, 0.8), base, tuple(min(1, t * 1.3) for t in tint))
    r = g.lerp(g.mul(ew, 0.85), r, 0.17)
    gr = g.mul(c, g.step(big, 0.2, 0.7))
    rusty = g.col(g.step(mid, 0.4, 0.7), (0.035, 0.028, 0.022), (0.16, 0.07, 0.03))
    base = g.col(g.mul(gr, 0.55 + rust), base, rusty)
    r = g.lerp(gr, r, 0.78)
    metal = g.lerp(g.mx(g.mul(gr, 0.7), g.mul(pit_m, 0.5)), 1.0, 0.25)
    return dict(base=base, rough=r, metal=metal, h=h)


def yellow_metal(g, tint=(0.83, 0.62, 0.28), rough=0.3, tarnish=0.5, axis='z'):
    d = steel(g, tint=tint, rough=rough, axis=axis, rust=0.0)
    co = g.co
    big = g.noise(co, 22.0, 4, 0.6)
    t = g.mul(g.step(big, 0.42, 0.72), tarnish)
    t = g.sat(g.add(g.mul(t, g.inv(g.edge())), g.mul(g.cavity(), tarnish)))
    d['base'] = g.col(t, d['base'], tuple(c * 0.22 for c in (tint[0], tint[1] * 0.9, tint[2] * 0.6)))
    d['rough'] = g.add(d['rough'], g.mul(t, 0.22))
    return d


def leather(g, tint=(0.115, 0.06, 0.032), rough=0.58, axis='z', wear=0.6):
    co = g.co
    wr = g.voro(co, 520.0, 'DISTANCE_TO_EDGE')
    grain = g.step(wr, 0.0, 0.12)
    big = g.noise(co, 30.0, 4, 0.6)
    fine = g.noise(co, 900.0, 2, 0.5)
    e, c = g.edge(0.0012), g.cavity()
    base = g.col(g.step(big, 0.2, 0.8), tuple(t * 0.78 for t in tint), tint)
    worn = g.sat(g.mul(g.add(g.mul(e, 1.2), g.mul(g.step(big, 0.55, 0.9), 0.3)), wear))
    base = g.col(worn, base, tuple(min(1, t * 2.4 + 0.03) for t in tint))
    base = g.col(g.mul(c, 0.7), base, (0.012, 0.008, 0.006))
    r = g.add(rough, g.mul(g.sub(fine, 0.5), 0.18))
    r = g.lerp(worn, r, rough - 0.22)
    r = g.add(r, g.mul(c, 0.2))
    h = g.add(g.mul(grain, 0.05), g.mul(fine, 0.02))
    return dict(base=base, rough=r, metal=0.0, h=h)


def wood(g, tint=(0.23, 0.13, 0.065), rough=0.55, axis='z', dark=0.0, polish=0.4, rings_n=46.0, warp_n=3.0):
    co = g.co
    st = {'z': (60, 60, 2.2), 'x': (2.2, 60, 60), 'y': (60, 2.2, 60)}[axis]
    warp = g.noise(g.scale(co, tuple(s * 0.2 for s in st)), 1.0, 2, 0.5)
    v2 = g.n('ShaderNodeVectorMath', operation='ADD')
    g.L.new(g.scale(co, st), v2.inputs[0]); g.put(v2.inputs[1], g.vec(g.mul(warp, warp_n), g.mul(warp, warp_n * 0.66), 0.0))
    rings = g.noise(v2.outputs[0], 1.0, 4, 0.62, dist=0.27 * warp_n)
    fib = g.noise(g.scale(co, tuple(s * 9 for s in st)), 1.0, 2, 0.5)
    grain = g.m('SINE', g.mul(rings, rings_n))
    fine = g.noise(g.scale(co, tuple(s * 3.5 for s in st)), 1.0, 3, 0.6)
    gm = g.add(g.mul(g.step(grain, -1.0, 1.0), 0.45), g.mul(g.step(fine, 0.3, 0.7), 0.55))
    pore = g.step(fib, 0.58, 0.72)
    e, c = g.edge(0.0015), g.cavity()
    base = g.col(gm, tuple(t * 0.58 for t in tint), tint)
    base = g.col(g.mul(pore, 0.55), base, tuple(t * 0.35 for t in tint))
    big = g.noise(co, 9.0, 3, 0.5)
    base = g.col(g.mul(g.step(big, 0.35, 0.8), 0.35 + dark), base, tuple(t * 0.4 for t in tint))
    base = g.col(g.mul(e, 0.5), base, tuple(min(1, t * 1.9) for t in tint))
    base = g.col(g.mul(c, 0.75), base, (0.015, 0.01, 0.007))
    r = g.add(rough, g.mul(g.sub(gm, 0.5), 0.12))
    r = g.sub(r, g.mul(g.step(big, 0.5, 0.2), polish * 0.25))
    r = g.add(r, g.mul(c, 0.2))
    h = g.add(g.mul(gm, 0.035), g.mul(pore, -0.05))
    return dict(base=base, rough=r, metal=0.0, h=h)


def layer(g, under, over, mask):
    out = {}
    out['base'] = g.col(mask, under['base'], over['base'])
    out['rough'] = g.lerp(mask, under['rough'], over['rough'])
    out['metal'] = g.lerp(mask, under['metal'], over['metal'])
    hu = under['h'] if under.get('h') is not None else 0.0
    ho = over['h'] if over.get('h') is not None else 0.0
    out['h'] = g.lerp(mask, hu, ho)
    return out


def paint(g, color, chips=0.45, rough=0.5):
    """Thin old paint; returns the layer and a mask that is 0 where it has chipped off."""
    co = g.co
    n1 = g.noise(co, 55.0, 5, 0.65); n2 = g.noise(co, 9.0, 3, 0.5)
    e = g.edge()
    lost = g.sat(g.add(g.mul(e, 1.3), g.step(g.add(g.mul(n1, 0.7), g.mul(n2, 0.3)), 0.78 - chips * 0.45, 0.83 - chips * 0.45)))
    fade = g.noise(co, 18.0, 4, 0.6)
    base = g.col(g.step(fade, 0.3, 0.8), tuple(c * 0.72 for c in color), color)
    base = g.col(g.mul(g.cavity(), 0.6), base, (0.02, 0.015, 0.012))
    return dict(base=base, rough=g.add(rough, g.mul(g.sub(fade, 0.5), 0.2)), metal=0.0,
                h=g.add(0.06, g.mul(n1, 0.01))), g.inv(lost)


def gem(name, color=(0.1, 0.35, 1.0), glow=2.5):
    g = G(name)
    co = g.co
    n = g.noise(co, 160.0, 3, 0.6)
    base = g.col(n, tuple(c * 0.25 for c in color), color)
    gl = g.add(0.12, g.mul(g.step(n, 0.35, 0.72), 0.88))
    return g.finish(base, 0.06, 0.0, None, glow=gl, glow_col=color, glow_str=glow, bevel=0.0004)


def make(name, d, **kw):
    """Close a material built from a dict of sockets."""
    return d['g'].finish(d['base'], d['rough'], d['metal'], d.get('h'), **kw)
