"""Helmets in four shapes, each made in the metal of all four tiers:
A closed, B open face, C war crown (here) and D mail hood (mail.py).
Points on the head are written as (degrees from the front, height in metres) on a smooth hull round head and jaw."""
from scipy.interpolate import PchipInterpolator, CubicSpline
from armor import *

HC = 0.019          # room between skin and steel over the hair
HEAD_W = {'head': 1.0}


def back_(a): return np.abs((np.asarray(a, float) + 180) % 360 - 180)


class Skull:
    """Bowl, ridge and trim that the closed and the open helmet share."""
    def __init__(s, pc, T, front, comb=(0.0040, 0.0060, 0.0090, 0.0105), nose=None, lift=0.0034, rivets=()):
        s.S = S = shell('hull'); s.T = T; s.W = W = HEAD_W
        zf = PchipInterpolator([0, 24, 50, 80, 92, 104, 118, 134, 156, 180.0], np.r_[front, 1.722, 1.728, 1.722, 1.690, 1.640, 1.606, 1.598])
        s.kk = np.arange(0, 181, 1.0); s.ee = S.elev(s.kk, zf(s.kk), HC + lift)
        def bowl(U, V):
            a = U * 180; e0 = s.rim(a); return s.at(a, e0 + (np.radians(89.5) - e0) * V ** 0.95, lift)
        b = Plate(None, 0, 0, 0, 0, 0, None, 144, 48, center=S.c, pos=bowl); b.v = np.linspace(0, 1, 49)
        make_plate(pc, b, 'plate', W, th=0.0026, edges='B', gz=1.0)
        tube(pc, b.P[0][:-1], b.N[0][:-1], 0.0026, 0.0026, 'trim', W, closed=True, tone=1.0)
        if len(rivets):
            a = np.r_[-np.array(rivets)[::-1], rivets].astype(float); p = s.at(a, s.rim(a) + 0.085, lift + 0.0014); rivet(pc, p, norm(p - S.c), W, r=0.0044, h=0.0028)
        # the ridge: (nose,) brow, crown, nape
        e0 = float(S.elev(np.zeros(1), nose, HC)[0]) if nose else float(s.rim(0.0)) + 0.02
        e = np.r_[np.linspace(e0, np.pi / 2, 46), np.linspace(np.radians(88), np.radians(-16), 40)]; a = np.r_[np.zeros(46), np.full(40, 180.0)]
        P = s.at(a, e, lift + 0.0006); P = gaussian_filter1d(P, 1.2, axis=0, mode='nearest'); n = norm(P - S.c)
        ht = comb[T - 1]; x0 = 0.24 if nose else 0.0
        wide = (lambda x: np.interp(x, [0, 0.10, 0.20, 0.30, 1], [0.0086, 0.0064, 0.0052, 0.0042, 0.0030])) if nose else (lambda x: np.interp(x, [0, 0.15, 1], [0.0046, 0.0042, 0.0030]))
        tall = lambda x: 0.0030 + ht * np.sin(np.pi * np.clip((x - x0) / (1 - x0), 0, 1)) ** 0.8
        tube(pc, P, n, wide, tall, 'plate', W, k=12, power=1.45, step=0.004, name='ridge')
        if T >= 3:      # the tier's stone on the brow
            q = s.at(np.array([0.0]), S.elev(np.array([0.0]), 1.728, HC), lift + 0.0050)[0]; gem(pc, q, norm(np.array([0, -1, 0.35])), W, r=0.0095 if T == 3 else 0.0115)
        if T == 4:      # rays round the stone, like the ones on the breastplate
            for th in (40, 68, 98):
                for sg in (-1, 1):
                    r = np.linspace(0.016, 0.050 if th < 90 else 0.036, 16); aa = sg * np.degrees(r * np.sin(np.radians(th)) / 0.105); zz = 1.728 + r * np.cos(np.radians(th)) * 0.9
                    p = s.at(aa, S.elev(aa, zz, HC), lift + 0.0012); rib(pc, p, norm(p - S.c), lambda x: 0.0032 * (1 - 0.8 * x) + 0.0004, lambda x: 0.0026 * (1 - 0.6 * x) + 0.0004, W)

    def rim(s, a): return np.interp(back_(a), s.kk, s.ee)

    def at(s, a, e, o=0.0):
        a, e = np.broadcast_arrays(np.asarray(a, float), np.asarray(e, float)); d = np.degrees(e); m = np.minimum(back_(a), 180 - back_(a)); lat = np.radians(m) * np.cos(np.clip(e, -1.5, 1.6)) * 0.12
        q = 0.006 * smooth01((d - 10) / 50) + 0.0030 * ridge(lat, 0.030, 1.3) * smooth01((d - 5) / 20)
        q = q + 0.011 * np.clip((-d - 14) / 22, 0, 1) ** 1.6 * smooth01((back_(a) - 112) / 30)            # the tail stands off the neck
        if s.T == 3: q = q + 0.0028 * np.clip(1 - np.abs(((m - 16) / 15) % 1 - 0.5) / 0.40, 0, 1) ** 1.2 * (m > 16) * smooth01((d - 32) / 6) * smooth01((74 - d) / 14)      # flutes
        return s.S.at(a, e, HC + o + q)


def helmet_open(pc, T):
    """B: the face guard reads as one piece with the skull and closes under the chin."""
    sk = Skull(pc, T, [1.705, 1.706, 1.709], nose=1.640, rivets=(14, 27, 40, 53, 66) if T == 1 else (57, 72)); S = sk.S; W = HEAD_W
    IN = np.array([(4.0, 1.641), (4.4, 1.656), (5.4, 1.673), (12, 1.6835), (26, 1.687), (39, 1.684), (46, 1.674), (43.5, 1.660), (35, 1.638), (26, 1.614), (17.5, 1.594), (8, 1.580), (0, 1.576)])
    OUT = np.array([(0, 1.641), (0, 1.664), (0, 1.690), (0, 1.709), (24, 1.711), (50, 1.714), (82, 1.722), (85, 1.690), (83, 1.655), (71, 1.622), (50, 1.590), (24, 1.567), (0, 1.560)])
    k = np.arange(len(IN)); fi = PchipInterpolator(k, IN); fo = PchipInterpolator(k, OUT)
    for sg in (-1, 1):
        def pos(U, V):
            x = (U + 1) / 2 * k[-1]; w = V[..., None]; q = fi(x) * (1 - w) + fo(x) * w; a, z = q[..., 0], q[..., 1]
            o = HC - 0.0085 * smooth01((1.69 - z) / 0.08) - 0.003 * smooth01((1.60 - z) / 0.03); return S.at(a * sg, S.elev(a, z, o), o)
        q = Plate(None, 0, 0, 0, 0, 0, None, 120, 16, center=S.c, pos=pos)
        make_plate(pc, q, 'plate', W, th=0.0028, edges='BT', gz=1.0)
        roll(pc, q, 'B', W, r=0.0025)
        n0 = np.searchsorted(q.u, 6.0 / k[-1] * 2 - 1); tube(pc, q.P[-1][n0:], q.N[-1][n0:], 0.0025, 0.0025, 'trim', W, tone=1.0, name='roll')
    z = np.linspace(1.5775, 1.5585, 5); o = HC - 0.0115; p = S.at(np.zeros(5), S.elev(np.zeros(5), z, o), o + 0.0016)         # clasp over the joint under the chin
    tube(pc, p, norm(p - S.c), 0.0050, 0.0016, 'trim', W, k=10, power=4, step=0.003, flat_ends=True, name='clasp')


def helmet_closed(pc, T):
    """A: one narrow sight, a keeled visor below it, a chin plate, and two lames round the neck."""
    sk = Skull(pc, T, [1.6765, 1.6775, 1.684]); S = sk.S; W = HEAD_W
    def part(z0, z1, off, a1=84, nu=80, nv=18):
        def pos(U, V):
            a = U * a1; b = np.abs(a); zb, zt = z0(b), z1(b); z = zb + (zt - zb) * V; o = off(b, z, V); return S.at(a, S.elev(a, z, o), o)
        q = Plate(None, 0, 0, 0, 0, 0, None, nu, nv, center=S.c, pos=pos); make_plate(pc, q, 'plate', W, th=0.0026, edges='BT', gz=1.0)
        roll(pc, q, 'BRTL', W, r=0.0024)
        return q
    keel = lambda a, w=46, p=1.25: np.clip(1 - a / w, 0, 1) ** p
    part(lambda a: np.interp(a, [0, 25, 50, 84], [1.545, 1.549, 1.566, 1.600]), lambda a: np.interp(a, [0, 40, 84], [1.612, 1.625, 1.655]), lambda a, z, V: 0.0135 + 0.012 * keel(a, 50, 1.0) * smooth01((z - 1.55) / 0.04), nv=12)      # chin
    low = PchipInterpolator([0, 14, 40, 66, 84], [1.584, 1.590, 1.615, 1.645, 1.672]); top = PchipInterpolator([0, 24, 50, 70, 84], [1.6635, 1.6645, 1.669, 1.681, 1.700])
    v = part(low, top, lambda a, z, V: HC + 0.0010 + 0.021 * keel(a) * np.sin(np.pi * np.clip(0.16 + 0.80 * V, 0, 1)) ** 0.9 + 0.0040 * V ** 6 - 0.0015 * smooth01((a - 60) / 20), nv=24)
    p, n = v.pick(np.zeros(12), np.linspace(0.05, 0.93, 12), 0.0006); tube(pc, p, n, lambda x: 0.0030 + 0.0012 * x, 0.0024, 'plate', W, k=10, power=1.5, step=0.004, name='keel')
    for j in range(4):      # breathing slots on her left side only, away from the sword
        p, n = v.pick(np.full(8, 0.17 + 0.085 * j), np.linspace(0.30 + 0.05 * j, 0.56 + 0.035 * j, 8), 0.0009); tube(pc, p, n, 0.0014, 0.0008, 'inner', W, k=6, step=0.004, name='slot')
    for sg in (-1, 1):
        q = S.at(np.array([75.0 * sg]), S.elev(np.array([75.0]), 1.6845, HC), HC + 0.0045)[0]; rivet(pc, q, q - S.c, W, r=0.0105, h=0.0065, mat='trim', segs=20); rivet(pc, q + norm(q - S.c) * 0.0045, q - S.c, W, r=0.0048, h=0.0040)
    N = shell('neck')       # leather at the throat so no skin shows, two lames over it; these ride on the neck
    for i, (z0, z1, o, w) in enumerate([(1.500, 1.562, 0.0075, {'neck_01': 0.45, 'neck_02': 0.55}), (1.524, 1.550, 0.0120, {'neck_01': 0.3, 'neck_02': 0.7}), (1.502, 1.528, 0.0155, {'neck_01': 0.75, 'neck_02': 0.25})]):
        pos = lambda U, V: N.at(U * 180, z0 + (z1 - z0) * V, o + (0.0030 * (1 - V) ** 2 if i else 0))
        q = Plate(None, 0, 0, 0, 0, 0, None, 72, 6, center=(0, -0.03, 1.53), pos=pos); make_plate(pc, q, 'plate' if i else 'leather', w, th=0.0022, edges='BT', gz=0.3 if i else 0)
        if i:
            tube(pc, q.P[0][:-1], q.N[0][:-1], 0.0023, 0.0023, 'trim', w, closed=True, tone=1.0); p, n = q.pick(np.array([-0.055, 0.055]), np.array([0.5, 0.5]), 0.0012); rivet(pc, p, n, w, r=0.0040)


def helmet_crown(pc, T):
    """C: a war crown. Browband, blades and cheek guards; hair and face stay free."""
    S = shell('hull'); W = HEAD_W; c = HC
    zl = lambda a: np.interp(back_(a), [0, 7, 16, 30, 60, 85, 110, 180], [1.683, 1.692, 1.703, 1.707, 1.711, 1.722, 1.722, 1.716])
    zh = lambda a: np.interp(back_(a), [0, 10, 30, 62, 85, 110, 180], [1.744, 1.741, 1.738, 1.746, 1.745, 1.741, 1.736])
    f = lambda a, z, o: S.at(a, S.elev(a, z, o), o)
    for a0, a1, nu in ((-104, 104, 96), (100, 260, 60)):        # front half and back half, riveted together behind the ears
        def pos(U, V):
            a = a0 + (a1 - a0) * (U + 1) / 2; z = zl(a) + (zh(a) - zl(a)) * V; o = c + 0.0020 + (0.0032 if a0 < 0 else 0) + 0.0028 * ridge(back_(a), 9, 1.0) + 0.0016 * np.sin(np.pi * V); return f(a, z, o)
        q = Plate(None, 0, 0, 0, 0, 0, None, nu, 10, center=S.c, pos=pos); make_plate(pc, q, 'plate', W, th=0.0026, edges='BT', gz=1.0); roll(pc, q, 'B', W, r=0.0022); roll(pc, q, 'T', W, r=0.0022)
        if a0 < 0: p, n = q.pick(np.array([-0.94, -0.66, 0.66, 0.94]), np.full(4, 0.5), 0.0012); rivet(pc, p, n, W, r=0.0048, mat='trim')
    grow = [0.72, 1.0, 1.0, 1.12][T - 1]
    def blade(a, z, lean, L, w, out):       # a ridged leaf shape, widest a third of the way up
        p0 = f(np.array([a]), np.array([z]), np.array([c + 0.0040]))[0]; o = norm(np.array([p0[0], p0[1] + 0.024, 0.0])); x = np.linspace(0, 1, 26); d = norm(np.asarray(lean, float))
        p = p0 + d * (x * L)[:, None] + o * (out * np.sin(np.pi * x * 0.9))[:, None]; g = lambda x: w * np.interp(x, [0, 0.12, 0.34, 0.72, 1], [0.72, 0.80, 1.0, 0.52, 0.02]); n = norm(o - d * (o @ d))
        t_ = norm(np.cross(n, d)); h = 0.0046 * (1 - 0.72 * x) + 0.0003; ww = g(x)
        sec = [(1, 0.10), (0.30, 0.62), (0, 1.0), (-0.30, 0.62), (-1, 0.10), (-1, -0.10), (0, -0.55), (1, -0.10)]        # hollow ground, like a real blade
        ob = grid_mesh('blade', np.stack([p + t_ * (ww * a_)[:, None] + n * (h * b_)[:, None] for a_, b_ in sec], 1), True, True); pc.add(ob, 'plate', W, ed=1.0); fix_normals(ob)
        tube(pc, p[1:-3] + n * 0.0040 * (1 - 0.72 * x[1:-3])[:, None], np.repeat(n[None], 22, 0), lambda x: 0.0016 * (1 - 0.6 * x), 0.0012, 'trim', W, k=6, step=0.005, name='fuller')
    blade(0.0, 1.722, (0, 0.10, 1), 0.108 * grow, 0.0165, 0.004)
    # cheek guard: down the temple, forward along the cheekbone, hooked at the end
    x = np.linspace(0, 1, 7); m = CubicSpline(x, [(68, 1.722), (69, 1.700), (68, 1.676), (63, 1.650), (54, 1.627), (43, 1.611), (33, 1.607)]); wf = CubicSpline(x, [15, 13.5, 11, 11, 14, 14.5, 1.5])
    for sg in (-1, 1):
        blade(58.0 * sg, 1.724, (0.34 * sg, 0.42, 1), 0.130 * grow, 0.0175, 0.002)
        if T >= 3: blade(36.0 * sg, 1.724, (0.20 * sg, 0.26, 1), 0.070 * grow, 0.0115, 0.002)
        if T == 4: blade(80.0 * sg, 1.728, (0.36 * sg, 0.80, 1), 0.098 * grow, 0.0135, 0.002)
        def pos(U, V):
            t = 1 - V; q = m(t); d = m(t, 1); dx, dz = d[..., 0] * 0.0019, d[..., 1]; l = np.hypot(dx, dz) + 1e-9; w = wf(t) * 0.0011
            a = q[..., 0] - U * w * (dz / l) / 0.0019; z = q[..., 1] + U * w * (dx / l); o = 0.0125 + 0.006 * smooth01((z - 1.66) / 0.04) + 0.0016 * (1 - U ** 2); return f(a * sg, z, o)
        q = Plate(None, 0, 0, 0, 0, 0, None, 12, 44, center=S.c, pos=pos); make_plate(pc, q, 'plate', W, th=0.0026, edges='LRB', gz=0.4); roll(pc, q, 'LBR', W, r=0.0020)
    if T >= 3: gem(pc, f(np.array([0.0]), np.array([1.7150]), np.array([c + 0.0100]))[0], (0, -1, 0.15), W, r=0.0088 if T == 3 else 0.0105)


PIECES.update({'HelmetClosed': (helmet_closed, False), 'HelmetOpen': (helmet_open, False), 'HelmetCrown': (helmet_crown, False)})
