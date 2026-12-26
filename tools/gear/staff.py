"""Magic staff and monk staff, four tiers each. The grip is at zero and the staff stands along +Z.
Run: python3 staff.py <magic|monk> <1-4> [outroot]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from lib import *
import mats as M
from mats import G
from common import *
from sword import grip, crystal, ball

RUNES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'runes')
NAME = {'magic': 'MagicStaff', 'monk': 'MonkStaff'}


def sleeve(name, z0, z1, rfn, off, beads=(), end0=False, end1=False, segs=48):
    """A metal sleeve that follows the wood's own thickness, with raised rings; end0/end1 close it with a domed cap."""
    zs = np.unique(np.concatenate([np.linspace(z0, z1, max(10, int((z1 - z0) / 0.004)))] + [b + np.linspace(-0.004, 0.004, 9) for b in beads]))
    zs = zs[(zs >= z0) & (zs <= z1)]
    r = lambda z: rfn(z) + off + sum(0.0022 * math.exp(-((z - b) / 0.0020) ** 2) for b in beads)
    prof = [(r(z), z) for z in zs]
    dome = lambda z, s: [(r(z) * math.cos(a), z + s * r(z) * 0.55 * math.sin(a)) for a in np.linspace(0.15, math.pi / 2, 7)]
    lo = [(0.0 if i == 0 else p[0], p[1]) for i, p in enumerate(dome(z0, -1)[::-1])] if end0 else [(rfn(z0) - 0.001, z0), (r(z0) - 0.0005, z0)]
    hi = [(0.0 if i == 6 else p[0], p[1]) for i, p in enumerate(dome(z1, 1))] if end1 else [(r(z1) - 0.0005, z1), (rfn(z1) - 0.001, z1)]
    return lathe(name, lo + prof + hi, segs)


def straps(z0, z1, rfn, w=0.0042, n=2, rot=0.0):
    """Riveted iron straps that run from the cap along the wood, as on a halberd's shaft."""
    out, riv = [], []
    for k in range(n):
        a = 2 * math.pi * k / n + rot
        p = [(0, rfn(z) + 0.0007, z) for z in np.linspace(z0, z1, 14)]
        o = sweep('strap', p, lambda t: 0.0013, lambda t: w * (1 if t < 0.86 else math.sqrt(max(0.02, 1 - ((t - 0.86) / 0.14) ** 2))), n=16, power=3.2, round_ends=0.0006)
        xform(o, rot=(0, 0, a)); out.append(o)
        q = Matrix.Rotation(a, 3, 'Z')
        L = z1 - z0
        riv += [(q @ Vector((0, rfn(z) + 0.0018, z)), q @ Vector((0, 1, 0))) for z in (z0 + L * 0.30, z0 + L * 0.58, z0 + L * 0.86)]
    out.append(rivets('riv', riv, 0.0024, 0.0014))
    return out


# ------------------------------------------------------------------ monk staff
def monk(T):
    H = [0.86, 0.875, 0.89, 0.90][T - 1]            # half the length: about her own height
    rfn = lambda z: 0.0172 - 0.0034 * min(1.0, abs(z) / H) ** 2      # thickest in the hands
    wood = haft_mat(T); parts = []
    n = [10, 32, 8, 32][T - 1]
    zs = np.linspace(-H + 0.004, H - 0.004, 90)
    P = [[(rfn(z) * math.cos(2 * math.pi * (i + 0.5) / n), rfn(z) * math.sin(2 * math.pi * (i + 0.5) / n), z) for i in range(n)] for z in zs]
    parts.append(set_mat(grid_obj('haft', P, True, 'fan', 'fan', sharp_cols=range(n) if n < 20 else ()), wood))
    Lc = [0.10, 0.17, 0.20, 0.24][T - 1]             # end caps: heavy, but smooth, so both ends can strike
    fit = fitting_mat(T, 'z')                        # no runes: this one is for fighting, not for spells
    off = 0.0020
    rw = rfn if n >= 20 else (lambda z: rfn(z) * 1.0)
    b = {1: (0.006,), 2: (0.006, 0.016), 3: (0.006, 0.014, 0.022), 4: (0.006, 0.014, 0.022)}[T]
    for s in (1, -1):
        lo, hi = (H - Lc, H) if s > 0 else (-H, -H + Lc)
        bd = [(H - Lc + q) for q in b] + [H - 0.014] if s > 0 else [(-H + Lc - q) for q in b] + [-H + 0.014]
        parts.append(set_mat(sleeve('cap', lo, hi, rw, off, bd, end0=s < 0, end1=s > 0), fit))
        # straps along the wood
        Ls = [0.0, 0.11, 0.13, 0.16][T - 1]
        if Ls:
            z0, z1 = H - Lc + 0.002, H - Lc - Ls
            for o in straps(s * z0, s * z1, rw, n=2 if T < 4 else 4): parts.append(set_mat(o, fit))
        else:
            parts.append(set_mat(rivets('riv', [((sy * 0, sy * (rw(s * (H - Lc + 0.02)) + off), s * (H - Lc + 0.022)), (0, sy, 0)) for sy in (-1, 1)], 0.0030, 0.0018), fit))
    # the middle: one long wrap for two hands
    gl = 0.46
    gp = grip('grip', -gl / 2, gl / 2, 0.0176, 0.0176, ['strap', 'strap', 'cord', 'wire'][T - 1], [0.016, 0.012, 0.0036, 0.0024][T - 1],
              [0.0012, 0.0009, 0.0012, 0.0009][T - 1], swell=0.0, risers=[(z, 0.0012, 0.0026) for z in ((-0.075, 0.075) if T == 2 else ())], n=48, taper=0.0)
    parts.append(set_mat(gp, grip_mat(T)))
    if T == 1:      # thong turns tied off at both ends
        for z in (-gl / 2, gl / 2):
            for k in range(3): 
                t = lathe('tie', [(0.0166, -0.0014), (0.0194, -0.0010), (0.0198, 0), (0.0194, 0.0010), (0.0166, 0.0014)], 32); xform(t, (0, 0, z + (k - 1) * 0.0028)); parts.append(set_mat(t, parts[-1].data.materials[0]))
    else:
        for z in (-gl / 2, gl / 2) + ((0.0,) if T == 4 else ()):
            parts.append(set_mat(sleeve('ring', z - 0.006, z + 0.006, lambda q: 0.0180, 0.0010, (z - 0.0035, z + 0.0035) if T > 2 else (z,)), fit))
        for z in ((0.40, -0.40) if T >= 3 else ()):
            parts.append(set_mat(sleeve('ring', z - 0.010, z + 0.010, rw, 0.0012, (z - 0.007, z + 0.007)), fit))
    ob = join(parts, 'MonkStaff')
    return ob, {'Grip': (0, 0, 0), 'Base': (0, 0, H - Lc), 'Tip': (0, 0, H), 'Pommel': (0, 0, -H)}


# ------------------------------------------------------------------ magic staff
LIQ = {2: ((0.0015, 0.030, 0.065), (0.010, 0.27, 0.50)), 3: ((0.018, 0.004, 0.065), (0.23, 0.06, 0.62)), 4: ((0.085, 0.018, 0.001), (0.80, 0.27, 0.015))}
RUNE = {2: 'frost', 3: 'astral', 4: 'sun'}


def empty_glass(c, r):
    """Tier 1's ball: old bottle glass with nothing alive in it."""
    g = G('orb')
    X, Z = g.sub(g.x, c[0]), g.sub(g.z, c[2])
    rho = g.m('DIVIDE', g.m('SQRT', g.add(g.mul(X, X), g.mul(Z, Z))), r)
    n = g.noise(g.co, 40.0, 3, 0.5)
    base = g.col(g.step(rho, 0.3, 1.0), (0.012, 0.016, 0.022), (0.05, 0.07, 0.085))
    base = g.col(g.mul(g.step(n, 0.5, 0.8), 0.4), base, (0.03, 0.045, 0.05))
    return g.finish(base, g.add(0.05, g.mul(n, 0.05)), 0.0, None, bevel=0.0004)


def marble_mat(T, c, r, name='orb', signs=3):
    """Real depth in one surface: for every view ray the shader looks into the ball, bends the ray as glass does, and
    adds up the light of a slow whirl at twelve depths. The runes sit on the outside, `signs` of them round the ball.
    (Unreal: the same sum in one Custom node.)"""
    g = G(name); L = g.L; ab = lambda q: g.m('ABSOLUTE', q)
    def vm(op, a, b=None, sc=None):
        n = g.n('ShaderNodeVectorMath', operation=op); L.new(a, n.inputs[0])
        if b is not None:
            if isinstance(b, tuple): n.inputs[1].default_value = b
            else: L.new(b, n.inputs[1])
        if sc is not None:
            if isinstance(sc, (int, float)): n.inputs['Scale'].default_value = sc
            else: L.new(sc, n.inputs['Scale'])
        return n.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH') else n.outputs['Vector']
    P = vm('SCALE', vm('SUBTRACT', g.co, tuple(c)), sc=1 / r)                       # on the ball: length 1
    geo = g.n('ShaderNodeNewGeometry')
    tr = g.n('ShaderNodeVectorTransform', vector_type='VECTOR', convert_from='WORLD', convert_to='OBJECT'); L.new(geo.outputs['Incoming'], tr.inputs[0])
    I = vm('NORMALIZE', vm('SCALE', tr.outputs[0], sc=-1.0)); N = vm('NORMALIZE', P)
    R = vm('NORMALIZE', vm('REFRACT', I, N, sc=1 / 1.25))
    chord = g.mul(-2.0, vm('DOT_PRODUCT', R, N))
    deep, lit = LIQ[T]; K = 12
    col, thru = None, 1.0
    for i in range(K):
        p = vm('ADD', N, vm('SCALE', R, sc=g.mul(chord, (i + 0.35) / K)))
        rad = vm('LENGTH', p)
        ro = g.n('ShaderNodeVectorRotate', rotation_type='Z_AXIS'); L.new(p, ro.inputs['Vector']); L.new(g.mul(g.sub(1.15, rad), 4.6), ro.inputs['Angle'])
        q = vm('MULTIPLY', ro.outputs[0], (1.0, 1.0, 1.9))
        n = g.noise(q, 0.95, 1.0, 0.45, dist=0.7)
        fold = g.step(ab(g.sub(n, 0.5)), 0.031, 0.0)                               # thin sheets of light
        haze = g.step(n, 0.50, 0.78)
        spark = g.step(g.voro(p, 4.2), 0.085, 0.03)
        core = g.step(rad, 0.42, 0.0)
        inside = g.step(rad, 0.97, 0.80)
        e = g.mul(g.add(g.add(g.mul(g.mul(fold, fold), 0.80), g.mul(haze, 0.13)), g.add(g.mul(spark, 1.1), g.mul(g.mul(core, core), 0.85))), inside)
        s_ = g.mul(e, thru)
        col = s_ if col is None else g.add(col, s_)
        thru = g.mul(thru, g.sub(0.90, g.mul(g.sat(e), 0.22)))
    A = g.sat(g.mul(col, 0.50)); hot = g.step(A, 0.42, 1.0)
    em = g.col(g.step(A, 0.0, 0.62), tuple(0.35 * q for q in deep), lit)
    em = g.col(g.mul(hot, 0.85), em, tuple(0.35 + 0.75 * q for q in lit))
    # etched signs: a thin frosted line with its own shadow, thrown a little way into the glass
    sp = g.n('ShaderNodeSeparateXYZ'); L.new(P, sp.inputs[0]); x, y, z = sp.outputs
    third = 2 * math.pi / signs
    da = g.mul(g.sub(g.m('FRACT', g.add(g.m('DIVIDE', g.m('ARCTAN2', x, g.mul(y, -1.0)), third), 0.5)), 0.5), third)
    eq = g.m('SQRT', g.add(g.mul(x, x), g.mul(y, y)))
    X = g.mul(eq, g.m('SINE', da)); img = D.images.load(f'{RUNES}/{RUNE[T]}_thin.png'); img.colorspace_settings.name = 'Non-Color'
    def cuts(dx, dz, soft=0.0):
        x_, z_ = g.add(X, dx), g.add(z, dz); k = 0.74
        t = g.n('ShaderNodeTexImage', extension='CLIP'); t.image = img
        L.new(g.vec(g.add(g.m('DIVIDE', x_, 2 * k), 0.5), g.add(g.m('DIVIDE', z_, 2 * k), 0.5), 0.0), t.inputs[0])
        q = g.m('SQRT', g.add(g.mul(x_, x_), g.mul(z_, z_)))
        line = lambda c_, wd: g.step(ab(g.sub(q, c_)), wd + soft, wd * 0.5)
        tick = g.step(g.m('FRACT', g.mul(g.m('ARCTAN2', x_, z_), 26 / (2 * math.pi))), 0.10, 0.06)
        rg = g.mx(g.mx(line(0.585, 0.0075), line(0.655, 0.0075)), g.mul(tick, g.mul(g.step(q, 0.585, 0.59), g.step(q, 0.655, 0.65))))
        return g.sat(g.mx(g.step(t.outputs[0], 0.35 - soft, 0.65), rg))
    cut = cuts(0, 0); low = g.mul(cuts(-0.018, 0.024), g.inv(cut)); hi = g.mul(cut, g.inv(cuts(0.010, -0.012)))
    em = g.col(g.mul(low, 0.65), em, (0, 0, 0))
    em = g.col(g.mul(cut, 0.42), em, tuple(0.16 + 0.50 * q for q in lit)); em = g.col(g.mul(hi, 0.8), em, tuple(0.45 + 0.5 * q for q in lit))
    base = g.col(cut, (0.002, 0.003, 0.004), (0.11, 0.12, 0.13))
    m = g.finish(base, g.add(0.03, g.mul(cut, 0.40)), 0.0, g.mul(cut, -0.25), glow=1.0, glow_col=lit, glow_str=1.0, bevel=0.0004)
    b = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED')
    L.new(em, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0
    for l in list(b.inputs['Emission Strength'].links): L.remove(l)
    return m


def glass_ball(c, r, segs=56):
    prof = [(r * math.sin(a), -r * math.cos(a)) for a in np.linspace(0, math.pi, 33)]
    prof[0] = (0.0, -r); prof[-1] = (0.0, r)
    o = lathe('orb', prof, segs); xform(o, c); return o


def spiral_wood(z0, z1, rfn, amp, lobes, turn, segs=64):
    """Turned wood whose upper part is carved into a slow twist."""
    zs = np.linspace(z0, z1, int((z1 - z0) / 0.006))
    P = [[(rfn(z) * (1 + amp(z) * (abs(math.sin(lobes / 2 * (a + turn * z))) ** 0.7 - 0.6)) * math.cos(a),
           rfn(z) * (1 + amp(z) * (abs(math.sin(lobes / 2 * (a + turn * z))) ** 0.7 - 0.6)) * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, segs, endpoint=False)] for z in zs]
    return grid_obj('haft', P, True, 'fan', 'fan')


def claw(c, r, an, fit, parts, ZN):
    """Broad and close at the cup, along the ball, then free, outward and up to a point."""
    zc = c[2]; p = []
    for t in np.linspace(0, 1, 64):
        free = max(0.0, t - 0.50) / 0.50
        q = r + 0.0040 + 0.0035 * math.sin(math.pi * min(1.0, t / 0.5))
        e = math.radians(-66 + 118 * min(t, 0.62))
        rr = q * math.cos(e) + 0.052 * free ** 2.4
        z = zc + q * math.sin(e) + (max(0.0, t - 0.62) / 0.38) ** 0.85 * 0.078
        a = an + 0.30 * (t - 0.4)
        p.append((rr * math.cos(a), rr * math.sin(a), z))
    p = clear(p, c, r + 0.0052)
    full = lambda t: 0.0030 + 0.0082 * math.sin(math.pi * min(1.0, 0.16 + t * 0.95)) ** 1.1
    fat = lambda t: full(t) if t < 0.88 else full(0.88) * max(0.12, (1 - t) / 0.12)
    parts.append(set_mat(sweep('claw', p, lambda t: 0.0046 * (1 - 0.72 * t), fat, n=18, power=1.6, up=(math.cos(an), math.sin(an), 0), round_ends=0.001), fit))
    parts.append(set_mat(ball('stud', tuple(0.5 * (np.array(p[1]) + np.array(p[2]))), 0.0062, 1.0), fit))


def clear(p, c, d, rounds=14):
    """Smooth a path and keep it at least d away from the middle of the ball. d may be one number or one per point."""
    p = np.array(p, float); c = np.array(c)
    for _ in range(rounds): p[1:-1] = 0.25 * p[:-2] + 0.5 * p[1:-1] + 0.25 * p[2:]
    far = np.linalg.norm(p - c, axis=1)
    return [tuple(q) for q in c + (p - c) * np.maximum(1.0, d / far)[:, None]]


def moon(c, r, fit, parts):
    """Tier 3: a new moon cradles the ball. It runs through the cup, thick below and needle thin above; two short horns under the signs."""
    for an, e1, grow, fat0 in ((0, 78, 0.036, 0.0135), (math.pi, 78, 0.036, 0.0135), (math.pi / 2, -46, 0.0, 0.0085), (-math.pi / 2, -46, 0.0, 0.0085)):
        fat = lambda t: fat0 * max(0.0, 1 - t ** 1.35) ** 0.85 + 0.0009
        p = []
        for t in np.linspace(0, 1, 80 if grow else 34):
            e = math.radians(-90 + (e1 + 90) * t); q = r + 0.0015 + fat(t) + grow * t ** 1.8
            p.append((q * math.cos(e) * math.cos(an), q * math.cos(e) * math.sin(an), c[2] + q * math.sin(e)))
        parts.append(set_mat(sweep('horn', p, fat, lambda t: 0.60 * fat(t) + 0.0004, n=20, power=1.45, up=(0, 0, -1), round_ends=0.001), fit))


def sun(c, r, fit, parts):
    """Tier 4: a rising sun. Three broad straps hold the ball and carry a ring; twelve rays stand on it all round, straight and waved by turns."""
    zc = c[2]; el = math.radians(47); q = r + 0.0050
    R_, zr = q * math.cos(el), zc + q * math.sin(el)
    for k in range(3):
        an = math.radians(90 + 120 * k); rad = (math.cos(an), math.sin(an), 0)
        p = [(q * math.cos(e) * rad[0], q * math.cos(e) * rad[1], zc + q * math.sin(e)) for e in np.linspace(math.radians(-68), el, 48)]
        parts.append(set_mat(sweep('strap', p, lambda t: 0.0040 - 0.0008 * t, lambda t: 0.0062 + 0.0050 * math.sin(math.pi * t) ** 1.3, n=18, power=1.6, up=rad, round_ends=0.001), fit))
        s = crystal('gem', (0, 0, 0), 0.0070, 0.0060, 8, 0.7); g_ = r + 0.0088
        xform(s, (g_ * rad[0], g_ * rad[1], zc), (0, math.pi / 2, an)); parts.append(set_mat(s, M.gem('gem%d' % k, GLOW[4], 3.0)))
        bz = lathe('bezel', fillet([(0.0060, -0.004), (0.0092, -0.004), (0.0090, 0.0006), (0.0070, 0.0014)], 0.0006), 28); xform(bz, (g_ * rad[0], g_ * rad[1], zc), (0, math.pi / 2, an)); parts.append(set_mat(bz, fit))
    circle = [(R_ * math.cos(a), R_ * math.sin(a), zr) for a in np.linspace(0, 2 * math.pi, 96, endpoint=False)]
    parts.append(set_mat(sweep('halo', circle, lambda t: 0.0042, lambda t: 0.0042, n=16, up=(0, 0, 1), closed=True), fit))
    for i in range(12):
        an = math.radians(90 + 30 * i); long_ = i % 2 == 0; L = 0.082 if long_ else 0.056; lean = math.radians(52)      # up and outward
        rad = np.array([math.cos(an), math.sin(an), 0]); tan = np.array([-math.sin(an), math.cos(an), 0])
        p = [np.array([0, 0, zr]) + rad * (R_ + L * t * math.cos(lean + 0.35 * (1 - t))) + np.array([0, 0, L * t * math.sin(lean + 0.35 * (1 - t))])
             + tan * (0 if long_ else 0.0048 * math.sin(2 * math.pi * 1.2 * t) * t ** 0.5) for t in np.linspace(0, 1, 34)]
        w0 = 0.0078 if long_ else 0.0066
        fat = lambda t: w0 * (0.55 + 0.45 * math.sin(math.pi * min(1.0, 0.1 + 1.4 * t))) * max(0.0, 1 - t) ** 0.75 + 0.0007
        parts.append(set_mat(sweep('ray', [tuple(v) for v in p], lambda t: 0.42 * fat(t) + 0.0003, fat, n=12, power=1.35, up=tuple(rad), round_ends=0.0008), fit))


def fingers(c, r, ZN, wood, parts):
    """Tier 1: the branch itself splits and closes round the ball."""
    zc = c[2]
    for i in range(5):
        a0 = 2 * math.pi * i / 5 + 0.5; reach = [1.0, 0.74, 0.92, 0.66, 0.84][i]; p = []; d = []
        fat = lambda t: 0.0098 * (1 - t) ** 0.6 + 0.0020
        for t in np.linspace(0, 1, 70):
            if t < 0.22:
                q = t / 0.22; rr = 0.0060 + (r * 0.66 - 0.0060) * q ** 1.4; z = ZN - 0.050 + (zc - r * 0.80 - ZN + 0.050) * q
            else:
                q = (t - 0.22) / 0.78; e = math.radians(-50 + (50 + 62 * reach) * q); o = r + fat(t) * 0.8 + 0.0025 * math.sin(6 * q + 2 * i) + 0.024 * max(0.0, q - 0.80) / 0.2
                rr = o * math.cos(e); z = zc + o * math.sin(e)
            an = a0 + 0.55 * t + 0.13 * math.sin(6 * t + 1.7 * i)
            p.append((rr * math.cos(an), rr * math.sin(an), z)); d.append(r + fat(t) * 0.72)
        p = clear(p, c, np.array(d), 3)
        knot = lambda t: fat(t) * (1 + 0.13 * math.sin(23 * t + 3 * i))
        parts.append(set_mat(sweep('finger', p, knot, lambda t: knot(t) * 0.92, n=16, power=2.0, round_ends=0.002), wood))
        k = 30 + 5 * i; b0 = Vector(p[k]); out = (b0 - Vector(c)).normalized()      # one short broken twig on every finger
        tw = [tuple(b0 + out * (0.020 * s) + Vector((0, 0, 0.012 * s * s))) for s in np.linspace(0, 1, 8)]
        parts.append(set_mat(sweep('twig', tw, lambda t: 0.0036 * (1 - 0.45 * t), lambda t: 0.0036 * (1 - 0.45 * t), n=10, power=2.0, round_ends=0.0008), wood))


def magic(T):
    """A shaft in the hand, twined wood above it, and a big glass ball at the top. The holder of the ball tells the tier."""
    Z0 = -1.00; r = [0.062, 0.072, 0.074, 0.076][T - 1]
    ZN = 0.455; zc = ZN + [0.052, 0.040, 0.046, 0.046][T - 1] + r; c = (0, 0, zc)
    parts = []; fit = fitting_mat(T, 'z'); wood = haft_mat(T)
    # below: one shaft, thickest under the collar, with a slow carved twist that dies out before the hand and the foot
    rl = lambda z: 0.0140 + 0.0030 * math.exp(-((z + 0.16) / 0.10) ** 2) - 0.0022 * max(0.0, -z - 0.3) / 0.7
    if T == 1:      # a grown branch, as it was cut: a little crooked, with two old knots
        off = lambda z: min(1.0, max(0.0, (abs(z) - 0.12) / 0.15)) * min(1.0, max(0.0, (z + 1.0) / 0.12))
        wx = lambda z: 0.0060 * math.sin(7.0 * z + 0.6) * off(z) * min(1.0, max(0.0, (ZN - z) / 0.12)); wy = lambda z: 0.0040 * math.sin(9.0 * z + 2.0) * off(z) * min(1.0, max(0.0, (ZN - z) / 0.12))
        rough = lambda z: min(1.0, max(0.0, (abs(z) - 0.115) / 0.05)) * min(1.0, max(0.0, (z + 0.94) / 0.05))
        knots = ((0.27, 0.7), (-0.33, 3.6), (-0.62, 1.9))
        rb = lambda z: rl(z) + 0.0050 * max(0.0, (z - 0.2) / (ZN - 0.2)) ** 1.6
        lump = lambda a, z: 1 + (0.07 * math.sin(2 * a + 7 * z) + 0.05 * math.sin(3 * a - 11 * z + 1)) * rough(z) + sum(0.30 * math.exp(-((z - k) / 0.014) ** 2) * max(0.0, math.cos(a - b)) ** 2 for k, b in knots)
        P = [[(wx(z) + rb(z) * lump(q, z) * math.cos(q), wy(z) + rb(z) * lump(q, z) * math.sin(q), z) for q in np.linspace(0, 2 * math.pi, 36, endpoint=False)] for z in np.linspace(Z0, ZN + 0.004, 260)]
        parts.append(set_mat(grid_obj('haft', P, True, 'fan', 'fan'), wood))
        fingers(c, r, ZN, wood, parts)
        R = rb(ZN - 0.05)
        parts.append(set_mat(grip('bind', ZN - 0.076, ZN - 0.034, R + 0.0050, R + 0.0050, 'cord', 0.0046, 0.0016, swell=0.0, n=40, taper=0.0), grip_mat(T)))
        # empty dark glass, a little cloudy: nothing lives in it yet
        parts.append(set_mat(glass_ball(c, r, 72), empty_glass(c, r)))
    else:
        tw = lambda z: 0.26 * max(0.0, min(1.0, (-0.125 - z) / 0.05, (z + 0.88) / 0.25))
        parts.append(set_mat(spiral_wood(Z0, 0.150, rl, tw, {2: 3, 3: 4, 4: 5}[T], {2: 17.0, 3: 22.0, 4: 17.0}[T]), wood))
        # above: the twined strands, open between them, wider toward the head
        z0, z1 = 0.135, ZN + 0.004; ns = {2: 2, 3: 3, 4: 3}[T]; turns = {2: 1.6, 3: 1.25, 4: 1.1}[T]
        for s in range(ns):
            p = []; gold = T == 4 and s == 2                    # tier 4: the third strand is gold
            for t in np.linspace(0, 1, 120):
                a = 2 * math.pi * s / ns + 2 * math.pi * turns * t
                o = (0.0058 if ns == 2 else 0.0078) + (0.0139 if ns == 2 else 0.0125) * math.sin(math.pi * t ** 1.15) ** 0.9
                p.append((o * math.cos(a), o * math.sin(a), z0 + (z1 - z0) * t))
            k = 1.0 if ns == 2 else 0.60 if gold else 0.82
            w = lambda t: k * (0.0104 + 0.0016 * math.sin(9 * t + 2 * s) * (not gold) - 0.0010 * t)
            parts.append(set_mat(sweep('strand', p, w, lambda t: w(t) * 0.94, n=20, power=2.0, round_ends=0.002), fit if gold else wood))
        parts.append(set_mat(sleeve('collar', 0.118, 0.156, lambda q: 0.0172, 0.0016, (0.123, 0.137, 0.151)), fit))
        # cup: a turned socket that opens like a flower under the ball
        k = zc - r * 0.86 - ZN
        prof = [(0.0186, -0.030), (0.0226, -0.030), (0.0236, -0.025), (0.0208, -0.020), (0.0202, -0.008), (0.0226, -0.002), (0.0230, 0.003), (0.0172, 0.009), (0.0150, 0.016), (0.0170, 0.024), (r * 0.40, k - 0.010), (r * 0.56, k + 0.002), (r * 0.575, k + 0.006), (r * 0.54, k + 0.006), (r * 0.30, k - 0.004), (0.0, k - 0.004)]
        nk = lathe('cup', fillet(prof, 0.0024, 3), 64); xform(nk, (0, 0, ZN)); parts.append(set_mat(nk, fit))
        lib.LIVE = set_mat(glass_ball(c, r, 72), marble_mat(T, c, r, signs=2 if T == 3 else 3))      # keeps its own see-into material, everything else is baked
        if T == 2:
            for i in range(3): claw(c, r, math.radians(90 + 120 * i), fit, parts, ZN)
        elif T == 3: moon(c, r, fit, parts)
        else: sun(c, r, fit, parts)
    gl = 0.21
    parts.append(set_mat(grip('grip', -gl / 2, gl / 2, 0.0164, 0.0164, ['strap', 'strap', 'cord', 'wire'][T - 1], [0.014, 0.010, 0.0036, 0.0024][T - 1], [0.0011, 0.0009, 0.0012, 0.0009][T - 1], swell=0.03, taper=0.0), grip_mat(T)))
    for z in (-gl / 2 - 0.002, gl / 2 + 0.003): parts.append(set_mat(sleeve('ring', z - 0.006, z + 0.006, lambda q: 0.0168, 0.0012, (z,) if T < 3 else (z - 0.003, z + 0.003)), fit))
    # foot: a long shoe that ends in a blunt spike
    Lf = [0.055, 0.10, 0.115, 0.135][T - 1]
    parts.append(set_mat(sleeve('foot', Z0, Z0 + Lf, rl, 0.0018, (Z0 + 0.010, Z0 + Lf - 0.018, Z0 + Lf - 0.007) if T > 1 else (Z0 + 0.010, Z0 + Lf - 0.007), end0=True), fit))
    ob = join(parts, 'MagicStaff')
    return ob, {'Grip': (0, 0, 0), 'Base': (0, 0, ZN), 'Tip': (0, 0, zc + r + [0.0, 0.05, 0.045, 0.06][T - 1]), 'Pommel': (0, 0, Z0), 'Cast': c}


if __name__ == '__main__':
    kind, T = sys.argv[1], int(sys.argv[2]); outroot = sys.argv[3] if len(sys.argv) > 3 else '/home/user/gear/out'
    reset(); ob, socks = {'magic': magic, 'monk': monk}[kind](T)
    lib.SMOOTH = kind != 'magic'                  # keep the rune in the glass sharp
    finish_piece(ob, f"{NAME[kind]}_T{T}_{TIER[T]}", outroot, socks, res=2048, glow=GLOW_STR[T], low_mats=('haft',))
