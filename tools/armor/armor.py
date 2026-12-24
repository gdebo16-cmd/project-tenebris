"""The seven armor pieces in four tiers, fitted to Umbria (left side modelled, right side mirrored).
T: 1 Common, 2 Magical, 3 Arcane, 4 Mythical."""
import math
import numpy as np
from fit import *
from shells import shell, drape, clear_of_body, finger, dorsal, elbow_back
from lib import sweep, D

rad = np.radians
CLEAR = 0.013        # room for a shirt or trousers under the plates


def smooth01(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def flutes(U, n, u0, u1, w=0.36):
    """n crisp raised folds each side of the middle between |u| = u0 and u1; they converge where the plate narrows."""
    k = (np.abs(U) - u0) / (u1 - u0) * n; f = np.abs((k % 1.0) - 0.5)
    return np.where((k > 0) & (k < n), np.clip(1 - f / w, 0, 1) ** 1.25, 0)


def cusp(T):
    """Shape of a lame's free edge, 0..1, for u in -1..1. Each tier has its own."""
    if T == 1: return lambda u: 0.25 * (1 - u * u)
    if T == 2: return lambda u: 0.35 * (1 - u * u) + 0.65 * np.clip(1 - np.abs(u) / 0.45, 0, 1) ** 1.6
    if T == 3: return lambda u: np.clip(1 - np.abs(u), 0, 1) ** 1.5
    return lambda u: np.maximum(np.clip(1 - np.abs(u) / 0.55, 0, 1) ** 1.25, 0.62 * np.clip(1 - np.abs(np.abs(u) - 0.68) / 0.30, 0, 1) ** 1.25)


CUSP = [0.004, 0.012, 0.022, 0.020]
ROLL = [0.0024, 0.0024, 0.0022, 0.0026]


def lame(pc, S, T, a0, a1, t_free, t_hid, bones, off, cus=None, nu=36, nv=10, flare=0.0035, ridge_h=0.0, riv=(-0.88, 0.88), free='lo', rune=0, gz=1.0, uc=0.0, tuck=0.0, mat='plate', ends=0.0, riv_v=0.72):
    """A curved strip with a shaped free edge and a hidden edge that tucks under its neighbour.
    t_free / t_hid: axis positions of the two edges."""
    k = CUSP[T - 1] if cus is None else cus
    sg = 1 if t_free > t_hid else -1
    c = cusp(T)
    f = lambda u: t_free + sg * k * c(np.clip(u - uc, -1, 1)) - sg * ends * np.abs(u) ** 3
    h = lambda u: np.full_like(u, t_hid) - sg * ends * np.abs(u) ** 3 * 0.6
    def d(U, V, A, Tt):
        o = flare * (1 - V) ** 2 - tuck * V
        if ridge_h: o = o + ridge_h * ridge(U - uc, 0.45, 1.3) * (0.35 + 0.65 * (1 - V))
        return o
    pl = Plate(S, a0, a1, f, h, off, d, nu, nv)
    make_plate(pc, pl, mat, bones, edges='BLR', rune=rune, gz=gz)
    roll(pc, pl, 'LBR'[1:2], bones, r=ROLL[T - 1])
    if riv is not None:
        p, n = pl.pick(np.array(riv), np.full(len(riv), riv_v), 0.0011)
        rivet(pc, p, n, bones)
    return pl


def gem(pc, p, n, bones, r=0.013, up=(0, 0, 1), tall=1.35, claws=6):
    """A set stone: collar, faceted cabochon and claws, like the ones on the swords and shields."""
    n = np.asarray(n, float) / np.linalg.norm(n); u = np.asarray(up, float); u = norm(u - n * (u @ n)); s = np.cross(u, n); p = np.asarray(p, float)
    a = np.linspace(0, 2 * np.pi, 33)[:-1]
    def ringp(k, h): return p + s * (np.cos(a) * r * k)[:, None] + u * (np.sin(a) * r * k * tall)[:, None] + n * h
    prof = [(1.42, -0.001), (1.42, 0.0022), (1.25, 0.0042), (1.02, 0.0046), (0.98, 0.002)]
    ob = grid_mesh('setting', np.stack([ringp(k, h) for k, h in prof]), True); pc.add(ob, 'trim', bones); fix_normals(ob)
    if ob.data.polygons[40].normal @ Vector(n) < 0: ob.data.flip_normals()
    m = 10; b = np.arange(m) * 2 * np.pi / m + np.pi / m; G = []
    for k, h in [(1.0, 0.002), (0.92, 0.0052), (0.58, 0.0088)]:
        G.append(p + s * (np.cos(b) * r * k)[:, None] + u * (np.sin(b) * r * k * tall)[:, None] + n * h * r / 0.013)
    st = grid_mesh('stone', np.stack(G), True, True); st.data.polygons.foreach_set('use_smooth', [False] * len(st.data.polygons)); fix_normals(st); pc.add(st, 'gem', bones)
    for q in np.arange(claws) * 2 * np.pi / claws + np.pi / claws:
        d = s * np.cos(q) + u * np.sin(q) * tall
        tube(pc, np.array([p + d * r * 1.3 + n * 0.002, p + d * r * 1.08 + n * 0.0075, p + d * r * 0.8 + n * 0.0085]), np.repeat(n[None], 3, 0) + d * 0.3, lambda x: r * 0.13 * (1.1 - 0.7 * x), lambda x: r * 0.12 * (1.1 - 0.6 * x), 'trim', bones, k=6, step=0.002)


def rib(pc, p, n, w, h, bones, mat='trim', **kw):
    return tube(pc, p, n, w, h, mat, bones, k=8, power=1.5, step=kw.pop('step', 0.006), **kw)


def bez(*P, n=24):
    P = np.array(P, float); t = np.linspace(0, 1, n)[:, None]
    while len(P) > 1 and P.ndim == 2: P = P[:, None] if False else P; break
    Q = [np.repeat(q[None], n, 0) for q in P]
    while len(Q) > 1: Q = [Q[i] * (1 - t) + Q[i + 1] * t for i in range(len(Q) - 1)]
    return Q[0]


# ============================================================== chest
def chest(pc, T):
    S = shell('torso'); W = {'spine_04': 0.8, 'spine_03': 0.2}; c = CLEAR + 0.004
    arc = 0.0024                                       # metres per degree, near enough on the chest
    zb, zt = 1.115, [1.418, 1.424, 1.424, 1.428][T - 1]

    def half(z):                                       # half angle: waist wide, armhole cut in
        x = smooth01((z - 1.245) / 0.16)
        return 93 - 38 * x
    neck = [lambda u: 0.020 * (1 - np.abs(u)) ** 0.8, lambda u: 0.024 * (1 - np.abs(u) ** 1.4), lambda u: 0.050 * (1 - np.abs(u)) ** 1.1, lambda u: 0.046 * (1 - np.abs(u)) ** 0.9][T - 1]
    low = lambda u: zb - [0.012, 0.022, 0.030, 0.030][T - 1] * np.clip(1 - np.abs(u) * 1.5, 0, 1) ** 1.2
    H = lambda V: half(zb + (zt - zb) * V)
    def disp(U, V, A, z):
        x = np.abs(A) * arc
        o = [0.007, 0.010, 0.012, 0.011][T - 1] * ridge(x, 0.075, 1.35) * bump(z - 1.25, 0.14)     # keel down the middle
        o += 0.007 * np.clip((1.150 - z) / 0.035, 0, 1) ** 2                                       # flare over the hips
        o += 0.004 * np.clip((z - zt + 0.03) / 0.03, 0, 1) ** 2
        o += 0.005 * smooth01((z - 1.25) / 0.05) - 0.006 * bump(z - 1.165, 0.035)          # full chest, drawn-in waist
        if T == 3:      # flutes fanning up from the waist, as on Maximilian armor
            o += 0.0042 * flutes(U, 7, 0.10, 0.80) * smooth01((z - 1.192) / 0.020) * smooth01((np.hypot(x, z - 1.300) - 0.030) / 0.012) * smooth01((zt - 0.050 + 0.030 * np.abs(U) - z) / 0.014)
        return o
    pl = Plate(S, lambda v: -H(v), H, low, lambda u: zt - neck(u), c, disp, 128, 64)
    make_plate(pc, pl, 'plate', W, th=0.0026, rune=1.0 if T == 3 else 0, gz=1.0)
    roll(pc, pl, 'BRTL', W, r=[0.0036, 0.0034, 0.0032, 0.0036][T - 1])

    if T in (2, 4):                                    # lower breastplate laid over, rising to a point
        top = (lambda u: 1.165 + 0.085 * np.clip(1 - np.abs(u) * 1.25, 0, 1) ** 1.5) if T == 2 else (lambda u: 1.160 + 0.075 * cusp(4)(u))
        p2 = Plate(S, lambda v: -(H(v * 0.2) - 1.5), lambda v: H(v * 0.2) - 1.5, low, top, c + 0.0042, disp, 80, 22)
        make_plate(pc, p2, 'plate', W, edges='TBLR', gz=1.0); roll(pc, p2, 'T', W, r=0.0024)
        p, n = p2.pick(np.array([-0.8, -0.5, 0, 0.5, 0.8]), np.array([0.80, 0.82, 0.90, 0.82, 0.80]), 0.0011); rivet(pc, p, n, W, r=0.005, h=0.003)
    if T == 1:                                         # a riveted waist band and collar line
        p2 = Plate(S, lambda v: -(H(v * 0.1) - 1.5), lambda v: H(v * 0.1) - 1.5, low, lambda u: 1.152 + 0 * u, c + 0.0036, disp, 64, 6)
        make_plate(pc, p2, 'plate', W, edges='T'); p, n = p2.pick(np.linspace(-0.93, 0.93, 11), np.full(11, 0.62), 0.0011); rivet(pc, p, n, W, r=0.0048, h=0.003)
        p, n = pl.pick(np.linspace(-0.85, 0.85, 7), np.full(7, 0.945), 0.0012); rivet(pc, p, n, W, r=0.0046, h=0.003)
    else:
        p, n = pl.pick(np.r_[np.linspace(-0.88, -0.35, 3), np.linspace(0.35, 0.88, 3)], np.full(6, 0.955), 0.0012); rivet(pc, p, n, W, r=0.0042)
    if T >= 3:                                         # the stone on the breast
        z = 1.300 if T == 3 else 1.315
        p = S.at(np.array([0.0]), np.array([z]), c + 0.0115)[0]; n = norm(np.array([0, -1, 0.12]))
        gem(pc, p - n * 0.003, n, W, r=0.0135 if T == 3 else 0.017)
        ang = [32, 60, 96] if T == 3 else [28, 52, 78, 108, 140]
        for q in ang:
            for sg in (-1, 1):
                r = np.linspace(0.021, (0.078 if T == 3 else 0.074) * (1 if q < 100 else 0.8), 18); th = rad(q) + 0.25 * ((r - 0.021) / 0.06) ** 1.5 * (1 if T == 3 else 0.4)
                a = sg * r * np.sin(th) / arc; zz = z + r * np.cos(th)
                d = disp(a / 90, zz, a, zz); pp = S.at(a, zz, c + d + 0.0010); nn = norm(pp - S.mid(zz))
                rib(pc, pp, nn, lambda x: 0.0034 * (1 - 0.75 * x) + 0.0004, lambda x: 0.0026 * (1 - 0.6 * x) + 0.0004, W)

    # back plate
    hb = lambda z: 90 - 38 * smooth01((z - 1.255) / 0.14) - 6 * smooth01((z - 1.40) / 0.06)
    zt2 = 1.460
    def dback(U, V, A, z):
        x = np.abs(A - 180) * arc
        o = 0.003 * ridge(x, 0.05) + 0.006 * np.clip((1.150 - z) / 0.035, 0, 1) ** 2
        o -= 0.006 * bump(z - 1.165, 0.035)
        o -= 0.004 * bump(x, 0.02) * bump(z - 1.22, 0.10)
        if T >= 3:
            o += 0.0036 * flutes(U, 6, 0.14, 0.82) * smooth01((z - 1.170) / 0.022) * smooth01((zt2 - 0.055 - z) / 0.014) * (T == 3)
        return o
    HB = lambda V: hb(zb + (zt2 - zb) * V)
    pb = Plate(S, lambda v: 180 - HB(v), lambda v: 180 + HB(v), lambda u: zb - 0.012 * np.clip(1 - np.abs(u) * 1.5, 0, 1), lambda u: zt2 - 0.022 * (1 - np.abs(u) ** 2), c, dback, 112, 48)
    make_plate(pc, pb, 'plate', W, th=0.0026, gz=1.0); roll(pc, pb, 'BRTL', W, r=0.0032)

    # gorget: a collar that spreads onto the shoulders under the breastplate
    if T >= 2:
        N = {'spine_05': 1.0}
        nphi, nr = 72, 16
        tall = [0, 0.030, 0.040, 0.052][T - 1]
        phi = np.linspace(-np.pi, np.pi, nphi + 1)
        cy = lambda z: 0.008 - 0.10 * (z - 1.50)
        rows = []
        w = np.linspace(0, 1, 10)
        for q in w:                                    # yoke, from the shoulder in to the neck
            rx = 0.118 + (0.080 - 0.118) * q; ry = 0.098 + (0.066 - 0.098) * q + 0.012 * (1 - q) * np.clip(np.cos(phi), 0, 1)
            x, y = rx * np.sin(phi), 0.008 - ry * np.cos(phi)
            z = drape(x, y, 1.535) + 0.0085; rows.append(np.c_[x, y, gaussian_filter1d(np.clip(z, 1.36, 1.505), 2, mode='wrap')])
        base = rows[-1][:, 2]
        front = np.clip(np.cos(phi), 0, 1)
        for q in np.linspace(0.25, 1, 6):              # standing collar, lower under the chin, higher behind
            zt_ = 1.500 + tall * (0.62 + 0.38 * np.clip(-np.cos(phi), 0, 1)) * 0.9 - 0.004 * front
            z = base + (zt_ - base) * q; r = 1.0 + (0.05 + 0.10 * (T == 4)) * q ** 2
            rows.append(np.c_[0.080 * r * np.sin(phi), cy(z) - 0.066 * r * np.cos(phi), z])
        G = np.stack(rows); G = gaussian_filter1d(G, 1.1, axis=0, mode='nearest'); G = gaussian_filter1d(G[:, :-1], 1.2, axis=1, mode='wrap'); G = clear_of_body(np.concatenate([G, G[:, :1]], 1), 0.0095)
        pg = Plate(None, 0, 0, 0, 0, 0, None, nphi, len(rows) - 1, center=(0, 0.0, 1.42), pos=lambda U, V: G)
        pg.N[:, 0] = pg.N[:, -1] = norm(pg.N[:, 0] + pg.N[:, -1])      # the ring closes behind the neck without a seam
        make_plate(pc, pg, 'plate', N, edges='BT', gz=0.8)
        tube(pc, pg.P[-1][:-1], pg.N[-1][:-1], 0.0028, 0.0028, 'trim', N, closed=True)
        tube(pc, pg.P[0][:-1], pg.N[0][:-1], 0.0022, 0.0022, 'trim', N, closed=True)
        a = np.linspace(-1, 1, 9)[:-1]; p, n = pg.pick(a, np.full(8, 0.45), 0.0011); free = np.abs(np.abs(p[:, 0]) - 0.086) > 0.022; p, n = p[free], n[free]; rivet(pc, p, n, N, r=0.0036)
        q = np.arange((len(rows) - 1) * (nphi + 1)).reshape(len(rows) - 1, -1)[:, :-1].ravel(); guard = tree(G.reshape(-1, 3), np.c_[q, q + 1, q + nphi + 2, q + nphi + 1])

    # straps: two over each shoulder line, two at each side
    for sg in (-1, 1):
        x = 0.086 * sg
        yf = pl.pick(np.array([0.80 * sg]), np.array([0.95]))[0][0]; yb = pb.pick(np.array([-0.72 * sg]), np.array([0.95]))[0][0]
        ys = np.linspace(yf[1], yb[1], 22); xs = np.linspace(yf[0], yb[0], 22)
        z = drape(xs, ys) + 0.014
        if T >= 2:                                     # lie on the neck guard, across the whole width of the strap
            for w in np.linspace(-0.013, 0.013, 7):
                for i in range(22):
                    h = guard.ray_cast(Vector((xs[i] + w, ys[i], 1.60)), Vector((0, 0, -1)), 0.3)
                    if h[0] is not None: z[i] = max(z[i], h[0].z + 0.0062)
            z = maximum_filter1d(z, 3)
        z = np.maximum(z, np.interp(ys, [ys[0], ys[-1]], [yf[2], yb[2]])); z = gaussian_filter1d(z, 2.0, mode='nearest')
        P = np.c_[xs, ys, z]; P[0] = yf + (0, 0.0045, -0.012); P[-1] = yb + (0, 0.0055, -0.020); P[1, 1] -= 0.002
        P[-2] = yb + (0, 0.0085, -0.004); P[-3] = yb + (0, 0.0100, 0.010)
        P[1:-1] = gaussian_filter1d(P, 0.8, axis=0, mode='nearest')[1:-1]
        t = norm(np.gradient(P, axis=0)); nn = np.cross(np.array([1.0, 0, 0]), t); nn *= np.sign(nn[len(nn) // 2, 2])
        strap(pc, P, nn, W, w=0.0125, th=0.0021, buckle_at=0.16)
        for zz in (1.165, 1.222):
            a = np.linspace(74, 110, 14) * sg; o = c + 0.0062 + 0.0015 * bump(np.abs(a) - 91, 6)
            P = S.at(a, np.full(14, zz), o); strap(pc, P, norm(P - S.mid(np.full(14, zz))), W, w=0.0095, buckle_at=0.45)

    # fauld: hoops over the hips
    n_f = [2, 3, 3, 3][T - 1]
    fb = [{'spine_03': 0.6, 'spine_01': 0.4}, {'spine_02': 0.5, 'pelvis': 0.5}, {'spine_01': 0.25, 'pelvis': 0.75}]
    for i in range(n_f):
        t0 = 1.074 - 0.034 * i; hid = t0 + 0.050
        for ctr, wd in ((0, 93), (180, 90)):
            lame(pc, S, T, ctr - wd, ctr + wd, t0, hid, fb[i if n_f == 3 else i + 1], c + 0.0045 - 0.0022 * i, cus=CUSP[T - 1] * 0.8, nu=64, nv=8, flare=0.005, tuck=0.004, ridge_h=0.004 if ctr == 0 else 0.0, riv=(-0.93, -0.5, 0.5, 0.93), gz=0.6)
        for sg in (-1, 1):
            a = np.linspace(80, 104, 9) * sg; P = S.at(a, np.full(9, t0 + 0.017), c + 0.0085 - 0.0022 * i)
            strap(pc, P, norm(P - S.mid(np.full(9, t0 + 0.017))), fb[i if n_f == 3 else i + 1], w=0.0065, th=0.0014, buckle_at=0.5 if i == 0 else None)

    # tassets: lamed plates that hang over the thighs and climb with them
    n_t = [2, 4, 4, 5][T - 1]; hgt = [0.062, 0.038, 0.040, 0.036][T - 1]
    ztop = 1.074 - 0.034 * (n_f - 1) - 0.004
    for sg in (-1, 1):
        th_ = 'thigh_l' if sg > 0 else 'thigh_r'; first = len(pc.obs)
        for i in range(n_t):
            last = i == n_t - 1
            t0 = ztop - hgt * (i + 1) + 0.010; hid = t0 + hgt + 0.012
            taper = 30 - [0, 2.0, 2.6, 2.2][T - 1] * i
            lame(pc, S, T, 43 * sg - taper, 43 * sg + taper, t0, hid, {'pelvis': 1.0}, c - (0.0042 if i == 0 else 0.0022), cus=CUSP[T - 1] * (1.9 if last else 0.7), nu=32, nv=12, flare=0.004, tuck=0.0055, ridge_h=0.006, riv=(-0.8, 0.8), gz=1.0 if last else 0.5)
        P = S.at(np.array([24, 24, 24]) * sg, np.array([ztop + 0.030, ztop + 0.006, ztop - 0.014]), c + 0.0085); nn = norm(P - S.mid(P[:, 2])); strap(pc, P, nn, {'pelvis': 0.9, th_: 0.1}, w=0.008, buckle_at=0.5)
        P = S.at(np.array([62, 62, 62]) * sg, np.array([ztop + 0.030, ztop + 0.006, ztop - 0.014]), c + 0.0085); nn = norm(P - S.mid(P[:, 2])); strap(pc, P, nn, {'pelvis': 0.9, th_: 0.1}, w=0.008, buckle_at=0.5)
        ride_skin(pc, first, th_[-2:])


def ride_skin(pc, first, side, radius=0.045):
    """Give the parts added since `first` the softened hip weights of the body under them, so tassets ride up with the thigh."""
    from scipy.spatial import cKDTree
    keep = np.abs(bv[:, 2] - 0.95) < 0.22; pts = bv[keep]; J, W = bj[keep], bw[keep]
    thigh = np.array([b.startswith('thigh') and b.endswith(side) for b in BONES]); f = (W * thigh[J]).sum(1); kt = cKDTree(pts)
    for ob in pc.obs[first:]:
        v = np.zeros(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
        d, ix = kt.query(v, 160); k = np.exp(-((d - d[:, :1]) / radius) ** 2); w = (k * f[ix]).sum(1) / k.sum(1)
        ob.vertex_groups.clear(); gp, gt = ob.vertex_groups.new(name='pelvis'), ob.vertex_groups.new(name='thigh' + side)
        for i, x in enumerate(w): gp.add([i], float(1 - x), 'REPLACE'); gt.add([i], float(x), 'REPLACE')


# ============================================================== shoulders
def shoulders(pc, T):
    S = shell('shoulder'); c = CLEAR + 0.010
    cl = lambda w: {'clavicle_l': 1 - w, 'upperarm_l': w}
    n = [3, 4, 5, 5][T - 1]
    t_cap = 0.150; step = [0.032, 0.027, 0.024, 0.026][T - 1]
    # lower lames first (they tuck under the cap)
    for i in range(n - 1, -1, -1):
        w = 0.75 if i == 0 else 1.0
        f = t_cap + step * (i + 1); h = f - step - 0.014
        wd = 98 - 6 * i
        lame(pc, S, T, -wd, wd * 0.92, f, h, cl(w), c - 0.0020 * (i + 1) + 0.002, cus=CUSP[T - 1] * (1.5 if i == n - 1 else 0.8), nu=44, nv=9, flare=0.004, ridge_h=[0, 0.002, 0.004, 0.003][T - 1], riv=(-0.9, 0.9), gz=1.0 if i in (0, n - 1) else 0.5)
    # the cap
    a0 = lambda v: -(74 + 34 * smooth01((1 - v) / 0.8)); a1 = lambda v: 66 + 40 * smooth01((1 - v) / 0.7)
    inner = [0.036, 0.030, 0.026, 0.026][T - 1]
    def disp(U, V, A, t):
        o = 0.006 * bump(t - 0.10, 0.045) + 0.004 * (1 - V) ** 3
        o += [0.0, 0.004, 0.008, 0.005][T - 1] * ridge(A, 42, 1.3) * smooth01((0.99 - V) / 0.3)
        if T == 3:
            o += 0.0036 * flutes(U, 5, 0.20, 0.86) * smooth01((V - 0.12) / 0.08) * smooth01((0.86 - V) / 0.10)
        return o
    cap = Plate(S, a0, a1, lambda u: t_cap + CUSP[T - 1] * cusp(T)(u), lambda u: inner + 0.018 * np.abs(u) ** 2, c + 0.0025, disp, 96, 40)
    B_ = cl(0.38)
    make_plate(pc, cap, 'plate', B_, th=0.0026, gz=1.0, rune=1.0 if T == 3 else 0); roll(pc, cap, 'BRTL', B_, r=0.0030)
    p, m = cap.pick(np.array([-0.9, -0.45, 0.45, 0.9]), np.array([0.07] * 4), 0.0012); rivet(pc, p, m, B_)
    if T == 1:
        p, m = cap.pick(np.linspace(-0.85, 0.85, 7), np.full(7, 0.92), 0.0012); rivet(pc, p, m, B_, r=0.0046)
    if T == 2:      # a second plate over the point of the shoulder with a brass edge
        q = Plate(S, lambda v: -46 + 0 * v, lambda v: 40 + 0 * v, lambda u: 0.132 + 0.012 * cusp(2)(u), lambda u: 0.062 + 0.016 * np.abs(u) ** 2, c + 0.0068, disp, 40, 22)
        make_plate(pc, q, 'plate', B_, gz=1.0); roll(pc, q, 'BRTL', B_, r=0.0026)
        p, m = q.pick(np.array([-0.82, 0.82, -0.7, 0.7]), np.array([0.13, 0.13, 0.87, 0.87]), 0.0012); rivet(pc, p, m, B_)
    if T >= 3:      # upswept guard beside the neck, drawn out to points like the sword guards
        hgt = 0.040 if T == 3 else 0.046
        t_ = 0.052
        A = np.linspace(-62, 50, 41)
        p0 = S.at(A, np.full(41, t_), c + 0.004); d = norm(p0 - S.mid(np.full(41, t_)))
        k = np.interp(A, [-62, -40, -5, 28, 50], [0.05, 0.75, 1.0, 0.7, 0.05]); inward = np.array([-1.0, 0, 0])
        def pos(U, V):
            u = (U + 1) / 2 * 40; i = np.clip(u, 0, 40); f = lambda M: np.stack([np.interp(i, np.arange(41), M[:, q]) for q in range(3)], -1)
            kk = np.interp(i, np.arange(41), k)[..., None]; v = V[..., None]
            return f(p0) + f(d) * (hgt * kk * v - 0.003 * (1 - v)) + inward * (0.012 * kk * v ** 2) + np.array([0, 0.006, 0]) * kk * v
        hp = Plate(None, 0, 0, 0, 0, 0, None, 40, 12, center=(0.20, 0.02, 1.40), pos=pos)
        make_plate(pc, hp, 'plate', B_, edges='T', inner='plate', gz=1.0); roll(pc, hp, 'T', B_, r=0.0026)
    if T == 3:
        p, m = cap.pick(np.array([0.0]), np.array([0.52]), 0.0); gem(pc, p[0], m[0], B_, r=0.0095, up=(1, 0, 0.4))
    if T == 4:      # three gold feathers swept back over the shoulder, and the sun stone
        p, m = cap.pick(np.array([0.05]), np.array([0.50]), 0.0); gem(pc, p[0], m[0], B_, r=0.0120, up=(1, 0, 0.4))
        for q, (a_, L) in enumerate(((-8, 0.105), (-30, 0.092), (-52, 0.075))):
            s = np.linspace(0, 1, 18); tt = 0.092 + s * 0.010; aa = a_ - s * 26 * (1 + 0.2 * q)
            P = S.at(aa, tt, c + 0.0045 + 0.004) + np.outer(s ** 2, [0.004, 0.020, 0.006]) * (1 - 0.2 * q); nn = norm(P - S.mid(tt))
            rib(pc, P, nn, lambda x: 0.0075 * np.sin(np.pi * np.clip(0.18 + 0.82 * x, 0, 1)) ** 0.8 + 0.0006, lambda x: 0.0030 * (1 - 0.5 * x), B_)
    # strap round the arm
    a = np.linspace(75, 285, 30); tt = np.full(30, t_cap + step * (n - 0.5)); P = S.at(a, tt, c - 0.007); strap(pc, P, norm(P - S.mid(tt)), cl(1.0), w=0.009, buckle_at=0.25)


# ============================================================== forearms
def forearms(pc, T):
    S = shell('fore'); E = shell('elbow'); W = {'lowerarm_l': 1.0}; c = CLEAR - 0.003
    lo, hi = (0.215 if T == 1 else 0.196), 0.062
    def disp(U, V, A, t):
        o = 0.005 * np.clip((0.085 - t) / 0.03, 0, 1) ** 2 + (0.003 if T == 1 else 0) * np.clip((t - 0.195) / 0.02, 0, 1) ** 2
        if T >= 2: o = o + [0, 0.003, 0.005, 0.004][T - 1] * ridge(A - 20, 34, 1.3)
        if T == 3: o = o + 0.0026 * flutes(U, 4, 0.22, 0.86) * smooth01((t - hi - 0.034) / 0.012) * smooth01((lo - 0.022 - t) / 0.012)
        return o
    wd = 92 if T == 1 else 96
    top = [lambda u: hi + 0 * u, lambda u: hi - 0.010 * cusp(2)(u), lambda u: hi - 0.018 * cusp(3)(u), lambda u: hi - 0.016 * cusp(4)(u)][T - 1]
    if T == 1:      # leather bracer all round, iron splints outside
        lb = Plate(S, -178, 178, lambda u: lo + 0.008 + 0 * u, lambda u: hi - 0.004 + 0 * u, c - 0.0035, None, 56, 20)
        make_plate(pc, lb, 'leather', W, th=0.0030, inner='leather'); 
        for e in 'BT': roll(pc, lb, e, W, r=0.0026, mat='strap')
        for a_ in (-62, -30, 2, 34, 66):
            q = Plate(S, lambda v, a_=a_: a_ - 10 - 3.0 * v, lambda v, a_=a_: a_ + 10 + 3.0 * v, lambda u: lo - 0.004 + 0.003 * (1 - u * u), lambda u: hi + 0.010 - 0.003 * (1 - u * u), c + 0.0015, lambda U, V, A, t: 0.0022 * (1 - U * U), 10, 24)
            make_plate(pc, q, 'plate', W, th=0.0024); p, m = q.pick(np.zeros(3), np.array([0.05, 0.5, 0.95]), 0.0012); rivet(pc, p, m, W, r=0.0038)
        zs = (0.100, 0.175)
    else:
        pl = Plate(S, 20 - wd, 20 + wd, lambda u: lo + 0 * u, top, c, disp, 80, 36)
        make_plate(pc, pl, 'plate', W, gz=1.0, rune=1.0); roll(pc, pl, 'BRTL', W, r=0.0026)
        qi = Plate(S, 20 + 88, 20 + 272, lambda u: lo + 0 * u, lambda u: hi + 0.012 + 0 * u, c - 0.003, None, 44, 26)
        make_plate(pc, qi, 'plate', W, gz=0.4); roll(pc, qi, 'BT', W, r=0.0024)
        p, m = pl.pick(np.array([0.93, 0.93, 0.93, -0.93, -0.93, -0.93]), np.array([0.12, 0.5, 0.86] * 2), 0.0011); rivet(pc, p, m, W, r=0.0036)
        zs = (0.095, 0.180)
    for z in zs:
        a = np.linspace(100, 300, 26) if T == 1 else np.linspace(200, 288, 14) + 0; tt = np.full(len(a), z); P = S.at(a, tt, c + (0.0018 if T == 1 else 0.0035)); strap(pc, P, norm(P - S.mid(tt)), W, w=0.008, buckle_at=0.3 if T == 1 else 0.5)
    if T >= 3:
        pp, m = pl.pick(np.array([0.0]), np.array([0.80 if T == 3 else 0.78]), 0.0); gem(pc, pp[0], m[0], W, r=0.0072 if T == 3 else 0.0085, up=S.T[0], tall=1.6)

    # elbow: a cupped plate that turns with the forearm bone, as the point of the elbow does
    ce = CLEAR + 0.001
    wing = [0, 0.020, 0.030, 0.034][T - 1]; far = [66, 92, 104, 104][T - 1]
    fan = lambda u: np.clip((u - 0.30) / 0.70, 0, 1) ** 1.3
    edge = (lambda u: 1 + 0 * u) if T < 3 else (lambda u: 1 + 0.35 * cusp(4)(np.clip((u - 0.78) / 0.22, -1, 1)))
    def dcop(U, V, A, t):
        b = np.clip(1 - (t / 0.056) ** 2, 0, 1)
        o = 0.012 * b * np.cos(np.radians(np.clip(A, -90, 90))) ** 2 + [0.004, 0.007, 0.014, 0.010][T - 1] * np.exp(-np.hypot(A / 24, t / 0.020) ** 1.3)
        if T >= 2: o = o + 0.004 * ridge(t, 0.030, 1.2) * smooth01((0.98 - np.abs(U)) / 0.2)
        return o + fan(U) * (0.010 if T > 1 else 0)
    cop = Plate(E, -72, far, lambda u: 0.036 + (wing * 0.75 + 0.004) * fan(u) - 0.012 * np.clip(-u, 0, 1) ** 2, lambda u: -0.036 - wing * fan(u) + 0.012 * np.clip(-u, 0, 1) ** 2, ce, dcop, 60, 28)
    make_plate(pc, cop, 'plate', W, gz=1.0); roll(pc, cop, 'BRTL', W, r=0.0027)
    p, m = cop.pick(np.array([-0.8, -0.8, 0.45, 0.45]), np.array([0.12, 0.88, 0.10, 0.90]), 0.0011); rivet(pc, p, m, W)
    lame(pc, E, T, -66, 66, 0.054, 0.024, W, ce - 0.003, cus=CUSP[T - 1] * 0.5, nu=36, nv=8, gz=0.4)
    lame(pc, E, T, -64, 64, -0.064, -0.022, {'upperarm_l': 1.0}, ce - 0.003, cus=CUSP[T - 1] * 0.7, nu=36, nv=8, gz=0.6)
    a = np.linspace(70, 292, 26); tt = np.full(26, -0.004); P = E.at(a, tt, 0.007); strap(pc, P, norm(P - E.mid(tt)), W, w=0.0075)
    if T >= 3:
        s = np.linspace(0, 1, 20)
        for k in ((0,) if T == 3 else (-1, 0, 1)):      # gold or silver spine sweeping back from the wing
            aa = 30 + 66 * s; tt = -0.002 + k * 0.012 * s - 0.012 * s * s * (k == 0)
            P = E.at(aa, tt, 0) ; d = norm(P - E.mid(tt)); off = ce + dcop((aa + 72) / (far + 72) * 2 - 1, 0, aa, tt) + 0.0022
            rib(pc, P + d * off[:, None], d, lambda x: 0.0030 * (1 - 0.7 * x) + 0.0004, lambda x: 0.0022 * (1 - 0.5 * x), W)


# ============================================================== gloves
FING = ('index', 'middle', 'ring', 'pinky')


def skin_shell(name, keep_vert, off, tris_ok=None, iters=0):
    """A close skin (glove, boot leather): Umbria's own body surface moved out by off, with her skin weights."""
    ok = keep_vert[bt].all(1); t = bt[ok]; used = np.unique(t); mp = -np.ones(len(bv), int); mp[used] = np.arange(len(used))
    n = np.zeros_like(bv); f = np.cross(bv[bt[:, 1]] - bv[bt[:, 0]], bv[bt[:, 2]] - bv[bt[:, 0]])
    for k in range(3): np.add.at(n, bt[:, k], f)
    n = norm(n); P = bv[used] + n[used] * (off if np.isscalar(off) else off[used])[..., None] if not np.isscalar(off) else bv[used] + n[used] * off
    ob = new_obj(name, P, mp[t].tolist())
    add_weights(ob, bj[used], bw[used])
    return ob, P, n[used], mp[t]


def add_weights(ob, J, W, merge=None):
    gs = {}
    for v in range(len(J)):
        d = {}
        for j, w in zip(J[v], W[v]):
            if w > 0.004:
                b = BONES[j]; b = merge(b) if merge else b
                d[b] = d.get(b, 0) + w
        s = sum(d.values())
        for b, w in d.items():
            g = gs.get(b) or gs.setdefault(b, ob.vertex_groups.new(name=b)); g.add([v], float(w / s), 'REPLACE')


def gloves(pc, T):
    S = shell('hand'); F = shell('fore'); W = {'hand_l': 1.0}
    a, h = HEAD['lowerarm_l'], HEAD['hand_l']; d = norm(h - a); along = (bv - a) @ d
    isarm = np.array([x.endswith('_l') and x.startswith(('hand', 'lowerarm', 'wrist', 'index', 'middle', 'ring', 'pinky', 'thumb')) and 'toe' not in x for x in DOM])
    ob, P, N, t = skin_shell('glove', isarm & (along > 0.205), 0.0016)
    set_attr(ob, 'cu', (P - a) @ d); pc.add(ob, 'glove', None)
    # bell cuff on the forearm twist bone, so the wrist can bend under it
    CW = {'lowerarm_twist_01_l': 1.0}; c0 = 0.0145 if T == 1 else 0.0165
    top = 0.140 if T > 1 else 0.165
    fl = [0.008, 0.012, 0.014, 0.016][T - 1]
    cf = Plate(F, 20 - 178, 20 + 178, lambda u: 0.250 + 0 * u, lambda u: top - CUSP[T - 1] * 1.1 * cusp(T)(u), c0, lambda U, V, A, t: fl * V ** 1.6 - 0.0065 * (1 - V) ** 1.5 + (0.002 * ridge(A - 20, 30) if T > 1 else 0), 72, 24)
    make_plate(pc, cf, 'plate' if T > 1 else 'leather', CW, gz=1.0, inner='inner' if T > 1 else 'leather'); roll(pc, cf, 'BT', CW, r=0.0026, mat='trim' if T > 1 else 'strap')
    if T == 1:
        for a_ in (-52, -16, 20, 56, 92):
            q = Plate(F, lambda v, a_=a_: a_ - 13 + 0 * v, lambda v, a_=a_: a_ + 13 + 0 * v, 0.245, lambda u: top + 0.008 - 0.003 * (1 - u * u), c0 + 0.003, lambda U, V, A, t: fl * V ** 1.6 - 0.0055 * (1 - V) ** 1.5 + 0.0016 * (1 - U * U), 10, 14)
            make_plate(pc, q, 'plate', CW); p, m = q.pick(np.zeros(2), np.array([0.12, 0.88]), 0.0011); rivet(pc, p, m, CW, r=0.0034)
    else:
        p, m = cf.pick(np.linspace(-0.9, 0.9, 8), np.full(8, 0.17), 0.0011); rivet(pc, p, m, CW, r=0.0032)
    # wrist lames and the plate over the back of the hand
    oh = 0.0045; L = 0.083
    lame(pc, S, T, -84, 88, 0.012, -0.012, {'hand_l': 0.6, 'lowerarm_twist_01_l': 0.4}, oh + 0.0005, cus=0.002, nu=26, nv=6, flare=0.0015, riv=None, gz=0)
    n_m = [1, 2, 3, 3][T - 1]
    for i in range(n_m - 1, -1, -1):
        f = 0.012 + (L - 0.012) * (i + 1) / n_m; hh = 0.004 + (L - 0.012) * i / n_m
        lame(pc, S, T, -84, 92, f, hh, W, oh + 0.0022 - 0.0010 * i, cus=[0.003, 0.004, 0.006, 0.006][T - 1], nu=36, nv=10 if n_m > 1 else 18, flare=0.0014, ridge_h=0.0015 if T > 1 else 0, riv=(-0.85, 0.85), gz=0.7)
    if T >= 3:
        pp = S.at(np.array([0.0]), np.array([0.030]), oh + 0.0045); gem(pc, pp[0], dorsal(), W, r=0.0062, up=S.T[0], tall=1.5)
    # finger scales, one rigid plate per bone
    for f in FING + ('thumb',):
        for k in ((1, 2, 3) if f != 'thumb' else (2, 3)):
            G, Lf = finger(f, k); o = 0.0034; b = {f'{f}_0{k}_l': 1.0}
            r = float(G.R.mean())
            tip = k == 3
            q = Plate(G, -76, 76, lambda u: -0.0055 + 0.0040 * u * u, lambda u: Lf * (0.80 if not tip else 0.92) + (0.004 if T > 1 else 0.002) * (1 - np.abs(u)) - 0.004 * u * u, o, lambda U, V, A, t: 0.0016 * (1 - V) ** 2 + (0.0016 * ridge(U, 0.6) if T > 1 else 0) - (0.0020 * V ** 2 if tip else 0), 14, 8)
            make_plate(pc, q, 'plate', b, th=0.0014, inner=None, gz=0.0)
            if T >= 2: tube(pc, q.P[0], q.N[0], 0.0010, 0.0010, 'trim', b, k=6, step=0.003)
        if f != 'thumb':        # knuckle studs
            G, Lf = finger(f, 1); p = G.at(np.array([0.0]), np.array([-0.001]), 0.0052)[0]; n_ = G.O[0]
            r = [0.0042, 0.0046, 0.0046, 0.0050][T - 1]; rivet(pc, p, n_, {f'{f}_01_l': 1.0}, r=r, h=r * [0.7, 0.8, 1.7, 1.2][T - 1], mat='rivet' if T == 1 else 'trim')


# ============================================================== legs
def legs(pc, T):
    S, K, C = shell('thigh'), shell('knee'), shell('calf'); c = CLEAR
    TH, CA = {'thigh_l': 1.0}, {'calf_l': 1.0}
    # thigh plate
    t1, t0 = 0.400, 0.150
    def dth(U, V, A, t):
        o = [0.002, 0.005, 0.007, 0.006][T - 1] * ridge(A - 12, 38, 1.3) * smooth01((t1 - 0.015 - t) / 0.05) + 0.003 * V ** 3 - 0.003 * smooth01((t - t1 + 0.05) / 0.05)
        if T == 3: o = o + 0.0034 * flutes(U - 0.10, 5, 0.18, 0.80) * smooth01((t - t0 - 0.055) / 0.015) * smooth01((t1 - 0.075 - t) / 0.015)
        return o
    top = lambda u: t0 + 0.035 * np.clip(-u, 0, 1) ** 1.5 - CUSP[T - 1] * 1.2 * cusp(T)(np.clip(u - 0.1, -1, 1))
    pl = Plate(S, lambda v: -52 + 0 * v, lambda v: 92 + 0 * v, t1, top, c, dth, 96, 44)
    make_plate(pc, pl, 'plate', TH, gz=1.0, rune=1.0 if T == 4 else 0); roll(pc, pl, 'BRTL', TH, r=0.0029)
    p, m = pl.pick(np.array([-0.92] * 3 + [0.92] * 3), np.array([0.1, 0.5, 0.88] * 2), 0.0011); rivet(pc, p, m, TH)
    if T in (2, 4):
        q = Plate(S, lambda v: -20 + 0 * v, lambda v: 80 + 0 * v, lambda u: 0.290 + CUSP[T - 1] * 1.5 * cusp(T)(u), lambda u: 0.168 + 0.008 * u * u, c + 0.0042, dth, 44, 22)
        make_plate(pc, q, 'plate', TH, gz=1.0); roll(pc, q, 'BRTL', TH, r=0.0025); p, m = q.pick(np.array([-0.85, 0.85, -0.85, 0.85]), np.array([0.14, 0.14, 0.86, 0.86]), 0.0011); rivet(pc, p, m, TH)
    for t in (0.225, 0.335):
        a = np.linspace(84, 318, 34); tt = np.full(34, t); P = S.at(a, tt, c + 0.0030); strap(pc, P, norm(P - S.mid(tt)), TH, w=0.0110, th=0.0020, buckle_at=0.12)
    # knee
    ck = CLEAR + 0.0085; wing = [0.0, 0.020, 0.032, 0.034][T - 1]; far = [74, 96, 106, 106][T - 1]
    fan = lambda u: np.clip((u - 0.30) / 0.70, 0, 1) ** 1.3
    def dk(U, V, A, t):
        b = np.clip(1 - (t / 0.075) ** 2, 0, 1)
        o = 0.010 * b * np.cos(np.radians(np.clip(A, -90, 90))) ** 2 + [0.004, 0.007, 0.016, 0.010][T - 1] * np.exp(-np.hypot(A / 22, (t + 0.006) / 0.026) ** 1.3)
        if T >= 2: o = o + 0.005 * ridge(A, 26, 1.2) * smooth01((0.05 - np.abs(t)) / 0.03)
        return o + fan(U) * (0.010 if T > 1 else 0)
    kn = Plate(K, -74, far, lambda u: 0.046 + wing * 0.7 * fan(u) - 0.014 * np.clip(-u, 0, 1) ** 2, lambda u: -0.056 - wing * fan(u) + 0.016 * np.clip(-u, 0, 1) ** 2, ck, dk, 64, 32)
    KB = {'calf_l': 0.80, 'thigh_l': 0.20}
    make_plate(pc, kn, 'plate', KB, gz=1.0, th=0.0026); roll(pc, kn, 'BRTL', KB, r=0.0029)
    p, m = kn.pick(np.array([-0.82, -0.82, 0.48, 0.48]), np.array([0.12, 0.88, 0.10, 0.90]), 0.0012); rivet(pc, p, m, KB)
    lame(pc, K, T, -70, 72, 0.078, 0.026, {'calf_l': 0.90, 'thigh_l': 0.10}, ck - 0.0030, cus=CUSP[T - 1] * 0.6, nu=42, nv=9, ridge_h=0.003, gz=0.5)
    lame(pc, K, T, -70, 74, -0.092, -0.036, {'thigh_l': 0.90, 'calf_l': 0.10}, ck - 0.0030, cus=CUSP[T - 1] * 0.6, nu=42, nv=9, ridge_h=0.003, gz=0.5)
    if T >= 3:
        s = np.linspace(0, 1, 20)
        for k in ((0,) if T == 3 else (-1, 0, 1)):
            aa = 30 + 70 * s; tt = -0.004 + k * 0.014 * s - 0.012 * s * s * (k == 0); P = K.at(aa, tt, 0); d = norm(P - K.mid(tt)); off = ck + dk((aa + 74) / (far + 74) * 2 - 1, 0, aa, tt) + 0.0022
            rib(pc, P + d * off[:, None], d, lambda x: 0.0034 * (1 - 0.7 * x) + 0.0004, lambda x: 0.0025 * (1 - 0.5 * x), KB)
    if T == 4:
        p = K.at(np.array([0.0]), np.array([-0.006]), ck + 0.022)[0]; gem(pc, p, (0, -1, 0.05), KB, r=0.0095)
    # shin
    b1 = 0.352
    def dc(U, V, A, t):
        o = [0.003, 0.006, 0.008, 0.007][T - 1] * ridge(A, 40, 1.25) * smooth01((t - 0.075) / 0.05) - 0.002 * smooth01((0.11 - t) / 0.04) + 0.004 * np.clip((t - b1 + 0.03) / 0.03, 0, 1) ** 2 
        if T == 3: o = o + 0.0028 * flutes(U, 4, 0.26, 0.86) * smooth01((t - 0.125) / 0.014) * smooth01((b1 - 0.050 - t) / 0.014)
        return o
    cg = CLEAR - 0.001
    g = Plate(C, -94, 94, lambda u: b1 - [0.004, 0.012, 0.018, 0.018][T - 1] * cusp(T)(u) + 0.006 * u * u, lambda u: 0.066 - CUSP[T - 1] * 0.7 * cusp(T)(u) + 0.012 * u * u, cg + 0.002, dc, 80, 48)
    make_plate(pc, g, 'plate', CA, gz=1.0, rune=1.0 if T >= 3 else 0); roll(pc, g, 'BRTL', CA, r=0.0028)
    if T >= 2:
        gb = Plate(C, 90, 270, lambda u: b1 - 0.030 * np.clip(1 - np.abs(u) * 1.3, 0, 1) ** 1.4 + 0.002, lambda u: 0.092 + 0.004 * (1 - np.abs(u)), cg - 0.001, lambda U, V, A, t: 0.003 * ridge(A - 180, 30) + 0.003 * np.clip((t - b1 + 0.05) / 0.05, 0, 1) ** 2, 48, 36)
        make_plate(pc, gb, 'plate', CA, gz=0.5); roll(pc, gb, 'BT', CA, r=0.0026)
        for t in (0.150, 0.270):
            for sg in (-1, 1):
                a = np.linspace(76, 106, 10) * sg; tt = np.full(10, t); P = C.at(a, tt, cg + 0.0058); strap(pc, P, norm(P - C.mid(tt)), CA, w=0.0080, buckle_at=0.5 if sg > 0 else None)
    else:
        for t in (0.125, 0.215, 0.305):
            a = np.linspace(84, 276, 30); tt = np.full(30, t); P = C.at(a, tt, cg + 0.002); strap(pc, P, norm(P - C.mid(tt)), CA, w=0.0105, th=0.0020, buckle_at=0.14)
        p, m = g.pick(np.array([-0.92] * 3 + [0.92] * 3), np.array([0.17, 0.48, 0.80] * 2), 0.0012); rivet(pc, p, m, CA, r=0.0046)
    if T == 3:
        p = K.at(np.array([0.0]), np.array([0.079]), ck + 0.006)[0]


# ============================================================== boots
def boot_leather():
    """Boot: leg, foot and a rounded toe box merged, smoothed and set on a sole. Weights come from the nearest skin."""
    import bpy
    from lib import link, apply_mods
    h, b = HEAD['foot_l'], HEAD['ball_l']; d = b - h; d[2] = 0; d = norm(d); s = np.array([-d[1], d[0], 0]); s = s if s[0] > 0 else -s
    isf = np.array([x.endswith('_l') and x.startswith(('foot', 'ball', 'ankle', 'calf')) or ('toe' in x and x.endswith('_l')) for x in DOM]) & (bv[:, 2] < 0.300)
    toe = bv[isf & (((bv - h) @ d) > 0.055) & (bv[:, 2] < 0.12)]
    ob, P, N, t = skin_shell('boot', isf, 0.0065)
    ob.vertex_groups.clear()
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data)
    es = [e for e in bm.edges if e.is_boundary]; bmesh.ops.holes_fill(bm, edges=es, sides=0)
    # toe box: hull of the toes, widened a little
    c = toe.mean(0); vs = []
    q = toe + norm(toe - c) * 0.0085; q[:, 2] = np.maximum(q[:, 2], 0.004)
    H = ConvexHull(q); vs = [bm.verts.new(q[i]) for i in H.vertices]
    bmesh.ops.convex_hull(bm, input=vs)
    bm.to_mesh(ob.data); bm.free()
    m = ob.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = 0.0035; m.use_smooth_shade = True
    m = ob.modifiers.new('s', 'SMOOTH'); m.factor = 0.5; m.iterations = 14
    m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = 0.30
    apply_mods(ob)
    bm = bmesh.new(); bm.from_mesh(ob.data)      # open the top, flatten the bottom
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > 0.283], context='FACES')
    for v in bm.verts: v.co.z = max(v.co.z, 0.0015)
    bm.to_mesh(ob.data); bm.free()
    P = np.array([v.co[:] for v in ob.data.vertices]); fz = isf
    from scipy.spatial import cKDTree
    kt = cKDTree(bv[fz]); dist, ix = kt.query(P, k=8); w = 1 / (dist + 0.004) ** 2; w /= w.sum(1, keepdims=True)
    J = bj[fz][ix].reshape(len(P), -1); W = (bw[fz][ix] * w[..., None]).reshape(len(P), -1)
    add_weights(ob, J, W, merge=lambda b: 'ball_l' if 'toe' in b else ('foot_l' if b.startswith('ankle') else ('calf_l' if b.startswith('calf') else b)))
    # sole outline
    F = P[P[:, 2] < 0.030]; x, y = (F - h) @ d, (F - h) @ s
    ts = np.linspace(x.min(), x.max(), 40); lo = np.array([y[np.abs(x - q) < 0.008].min() for q in ts]); hi = np.array([y[np.abs(x - q) < 0.008].max() for q in ts])
    lo, hi = gaussian_filter1d(lo, 2.0, mode='nearest'), gaussian_filter1d(hi, 2.0, mode='nearest')
    e = np.sqrt(np.clip(1 - np.clip(1 - np.minimum(ts - ts[0], ts[-1] - ts) / 0.030, 0, 1) ** 2, 0.0, 1)); mid = (lo + hi) / 2; hw = (hi - lo) / 2 * np.maximum(e, 0.02) + 0.0030 * e
    right = np.c_[ts, mid + hw]; left = np.c_[ts, mid - hw][::-1]; O = np.vstack([right, left])
    loop = h * (1, 1, 0) + d * O[:, :1] + s * O[:, 1:]
    return ob, P, loop, d, s


def boot_shell(ob, P, d):
    """Distance field round the finished leather boot, so the iron follows the boot and not the bare foot."""
    h = HEAD['foot_l']; s0 = np.array([h[0], h[1], 0.026]); tip = ((P - s0) @ d).max()
    t = np.arange(-0.03, tip - 0.0005, 0.003); ob.data.calc_loop_triangles()
    tr = np.array([x.vertices[:] for x in ob.data.loop_triangles])
    x = (P - s0) @ d; low = P[:, 2] < 0.085; s_ = np.cross((0, 0, 1.0), d); ax = s0 + d * t[:, None]
    for i, q in enumerate(t):
        m = low & (np.abs(x - np.clip(q, 0.02, tip - 0.004)) < 0.006); y = (P[m] - s0) @ s_; z = P[m, 2]
        ax[i] += s_ * (y.max() + y.min()) / 2; ax[i, 2] = np.clip((z.max() + z.min()) / 2, 0.012, 0.030)
    ax = gaussian_filter1d(ax, 3, axis=0, mode='nearest'); ax = s0 + d * t[:, None] + (ax - s0) - np.outer((ax - s0) @ d, d)
    return Shell(ax, t, (0, 0, 1), tree(P, tr), clip=(0.004, 0.15), sm=(0.0035, 8), far=True, outer=(1, 0, 0)), tip


def toe_cap(ob, S, d, tip, back, wide, off, disp, nu, nv):
    """The iron toe: straight rows along the foot that turn into a rounded nose, laid over the leather by casting rays at it."""
    P = np.array([v.co[:] for v in ob.data.vertices]); ob.data.calc_loop_triangles()
    skin = tree(P, np.array([x.vertices[:] for x in ob.data.loop_triangles])); tc = tip - 0.032
    nose = norm(d - np.array([0, 0, 0.45]))                # the rows meet low at the front, just above the sole

    def pos(U, V):
        A = np.radians(wide * U); t0 = fnv(back, U); L = tc - t0; arc = 0.045; w = V * (L + arc)
        t = t0 + np.minimum(w, L); q = np.clip((w - L) / arc, 0, 1) * np.radians(88)
        i = np.interp(t, S.ts, np.arange(len(S.ts))); ip = lambda M: np.stack([np.interp(i, np.arange(len(M)), M[:, c]) for c in range(3)], -1)
        ring = norm(ip(S.O)) * np.cos(A)[..., None] + norm(ip(S.S)) * np.sin(A)[..., None]
        D_ = norm(ring * np.cos(q)[..., None] + nose * np.sin(q)[..., None]); O = ip(S.p); R = np.zeros(U.shape)
        for k in np.ndindex(U.shape):
            h = skin.ray_cast(Vector(O[k] + D_[k] * 0.12), Vector(-D_[k]), 0.12); R[k] = 0.12 - h[3] if h[0] is not None else np.nan
        for r in R:
            g = ~np.isnan(r); r[:] = np.interp(U[0], U[0][g], r[g]) if g.any() else 0.03
        G = gaussian_filter1d(gaussian_filter1d(R, 2.2, axis=0, mode='nearest'), 1.6, axis=1, mode='nearest'); G = np.maximum(G, R - 0.0008)
        G = gaussian_filter1d(gaussian_filter1d(G, 1.4, axis=0, mode="nearest"), 1.6, axis=1, mode='nearest')
        return O + D_ * (G + off + (disp(U, V, np.degrees(A), t) if disp else 0))[..., None]
    return Plate(None, 0, 0, 0, 0, 0, None, nu, nv, center=S.mid(np.array([tc]))[0], pos=pos)


def boots(pc, T):
    C = shell('calf'); W = {'foot_l': 1.0}; BL = {'ball_l': 1.0}
    ob, P, loop, d, s = boot_leather()
    S, tip = boot_shell(ob, P, d)
    pc.add(ob, 'leather', None)
    h = HEAD['foot_l']; tb = (HEAD['ball_l'] - h) @ d
    n = len(loop); cen = loop.mean(0)
    rows = []
    for z, k in ((-0.0060, 0.985), (-0.0050, 1.0), (0.0055, 1.0), (0.0065, 0.985)):
        q = cen + (loop - cen) * k; q = q.copy(); q[:, 2] = z; rows.append(q)
    so = grid_mesh('sole', np.stack(rows), True, True); fix_normals(so)
    pc.add(so, 'sole', None); co = np.array([v.co[:] for v in so.data.vertices]); wb = smooth01(((co - h) @ d - tb + 0.012) / 0.03)
    gb, gf = so.vertex_groups.new(name='ball_l'), so.vertex_groups.new(name='foot_l')
    for i, w in enumerate(wb): gb.add([i], float(w), 'REPLACE'); gf.add([i], float(1 - w), 'REPLACE')
    # stacked heel
    hx = (loop - h) @ d; back = loop[hx < 0.012]; 
    order = np.argsort(np.arctan2((back - back.mean(0)) @ s, (back - back.mean(0)) @ d)); back = back[order]
    rows = []
    for z, k in ((-0.0175, 0.94), (-0.0165, 0.965), (-0.0050, 0.99)): q = back.mean(0) + (back - back.mean(0)) * k; q[:, 2] = z; rows.append(q)
    he = grid_mesh('heel', np.stack(rows), True, True); fix_normals(he); pc.add(he, 'sole', W)
    # leather cuff at the top and straps
    ang = np.linspace(-180, 180, 60); tc = 0.415 - 0.205; 
    p = C.at(ang[:-1], np.full(59, tc), 0.008); tube(pc, p, norm(p - C.mid(np.full(59, tc))), 0.0032, 0.0032, 'strap', {'calf_l': 1.0}, closed=True)
    # foot plates, toe to ankle
    o = 0.0030
    def lm(f, hh, wd, b, off, **k): return lame(pc, S, T, -wd, wd, f, hh, b, off, riv=k.pop('riv', (-0.88, 0.88)), **k)
    tp = tip - 0.0012
    if T == 1:      # iron toe cap and one instep plate
        toe = toe_cap(ob, S, d, tip, lambda u: tb + 0.022 - 0.006 * (1 - u * u), 98, o, None, 40, 26)
        make_plate(pc, toe, 'plate', BL); roll(pc, toe, 'B', BL, r=0.0026); p, m = toe.pick(np.linspace(-0.85, 0.85, 5), np.full(5, 0.12), 0.0011); rivet(pc, p, m, BL)
        lm(0.110, 0.045, 74, W, o + 0.001, nu=36, nv=14)
        for t in (0.060, 0.095):
            a = np.linspace(-100, 100, 26); tt = np.full(26, t); P_ = S.at(a, tt, o + 0.0042); strap(pc, P_, norm(P_ - S.mid(tt)), W, w=0.0085, buckle_at=0.75)
    else:
        toe = toe_cap(ob, S, d, tip, lambda u: tb + 0.004 - [0, 0.003, 0.006, 0.006][T - 1] * cusp(T)(u), 92, o + 0.0030, lambda U, V, A, t: 0.003 * ridge(A, 30) * (1 - V) ** 0.7, 48, 32)
        n_l = [0, 4, 5, 5][T - 1]; t0, t1 = 0.039, tb + 0.010
        for i in range(n_l - 1):                      # the toe cap is the last one
            f = t0 + (t1 - t0) * i / (n_l - 1) - 0.004; hh = f + (t1 - t0) / (n_l - 1) + 0.012
            b = W if i < n_l - 2 else {'foot_l': 0.75, 'ball_l': 0.25}
            lame(pc, S, T, -88, 88, f, hh, b, o + 0.0008 + 0.0014 * i / n_l, cus=CUSP[T - 1] * 0.45, nu=40, nv=8, flare=0.0022, tuck=0.0050, ridge_h=0.003, riv=(-0.9, 0.9), gz=0.4)
        make_plate(pc, toe, 'plate', BL, gz=0.9); roll(pc, toe, 'B', BL, r=0.0024)
        a = np.linspace(-172, 172, 50); tt = np.interp(np.abs(a), [0, 60, 180], [0.354, 0.349, 0.339]); P_ = C.at(a, tt, 0.0108)      # a buckled strap covers the end of the ankle plate
        strap(pc, P_, norm(P_ - C.mid(tt)), {'calf_l': 0.5, 'foot_l': 0.5}, w=0.0125, buckle_at=0.70)
        for t in (0.050,):
            for sg in (-1, 1): 
                a = np.linspace(84, 128, 8) * sg; tt = np.full(8, t); P_ = S.at(a, tt, o + 0.001); strap(pc, P_, norm(P_ - S.mid(tt)), W, w=0.0075)


# ============================================================== helmet
def helmet(pc, T):
    S = shell('head'); W = {'head': 1.0}; c = 0.019; R = np.radians
    # the rim: brow in front, high over the ears, low behind
    brow = [15, 15, 16, 16][T - 1]
    DIP = [0, 3, 9, 9][T - 1]
    kn = np.array([0, 20, 52, 78, 100, 120, 138, 158, 180.0]); ev = np.array([brow - DIP, brow + 1, brow + 3, 21, 23, 14, -8, -17, -19.0])
    rim = lambda a: R(np.interp(np.abs((a + 180) % 360 - 180), kn, ev))
    from scipy.interpolate import PchipInterpolator
    pc_ = PchipInterpolator(kn, ev); rim = lambda a: R(pc_(np.abs((a + 180) % 360 - 180)))
    peak = [0.030, 0.006, 0.016, 0.010][T - 1]
    def disp(a, e):
        k = np.clip(np.degrees(e) / 90, 0, 1)
        o = peak * k ** (3.5 if T != 1 else 2.2)
        m = np.minimum(np.abs((a + 180) % 360 - 180), 180 - np.abs((a + 180) % 360 - 180))        # angle from the middle line
        lat = np.radians(m) * np.cos(np.clip(e, 0, 1.6)) * 0.12
        if T >= 2: o = o + [0, 0.006, 0.010, 0.008][T - 1] * ridge(lat, 0.040, 1.2) * smooth01((np.degrees(e) + 5) / 30)
        if T == 3: o = o + 0.0030 * np.clip(1 - np.abs(((np.minimum(np.abs(a), 180 - np.abs(a)) - 18) / 15) % 1 - 0.5) / 0.40, 0, 1) ** 1.2 * (np.minimum(np.abs(a), 180 - np.abs(a)) > 18) * smooth01((np.degrees(e) - 36) / 5) * smooth01((72 - np.degrees(e)) / 14)
        return o
    nb = 144 if T == 3 else 96; nv = 44
    def bowl(U, V):
        a = U * 180; e0 = rim(a); e = e0 + (R(89.5) - e0) * V ** 0.95
        return S.at(a, e, c + disp(a, e))
    b = Plate(None, 0, 0, 0, 0, 0, None, nb, nv, center=S.c, pos=bowl)
    b.v = np.linspace(0, 1, nv + 1)
    make_plate(pc, b, 'plate', W, th=0.0026, edges='B', gz=1.0)
    tube(pc, b.P[0][:-1], b.N[0][:-1], 0.0030, 0.0030, 'trim', W, closed=True)
    band = lambda a0, a1, lo, hi, off, mat='plate', nu=60, nv_=8, th=0.0022, gz=0, edges='BT', dd=None, rune=0: _hb(pc, S, W, disp, rim, a0, a1, lo, hi, c + off, mat, nu, nv_, th, gz, edges, dd, rune)
    if T == 1:      # brow band, four straps to the point, nose bar
        band(-180, 180, 0.5, 13, 0.0030, nu=96, edges='BT', gz=0)
        a = np.linspace(-172, 172, 22); e = rim(a) + R(6.7); p = S.at(a, e, c + 0.0043 + disp(a, e)); rivet(pc, p, norm(p - S.c), W, r=0.0046, h=0.0030)
        for a0 in (0, 90, 180, 270):
            e = np.linspace(R(brow + 8 if a0 == 0 else (27 if a0 in (90, 270) else -8)), R(87), 26); aa = np.full(26, a0); p = S.at(aa, e, c + disp(aa, e) + 0.0024)
            tube(pc, p, norm(p - S.c), lambda x: 0.0125 - 0.005 * x, 0.0018, 'plate', W, k=12, power=6, flat_ends=True, name='spangen')
            q = p[[7, 13, 19]]; rivet(pc, q + norm(q - S.c) * 0.0018, norm(q - S.c), W, r=0.0040)
        ptop = S.at(np.array([0.0]), np.array([R(89)]), c + peak + 0.002)[0]
        rivet(pc, ptop, (0, 0, 1), W, r=0.016, h=0.010, segs=20)
    # nose guard
    fy = lambda z: -0.024 - np.interp(z, [1.60, 1.625, 1.64, 1.655, 1.67, 1.69, 1.71, 1.73], [0.100, 0.110, 0.108, 0.098, 0.094, 0.098, 0.096, 0.090]) - 0.012
    if T == 1:
        zl = 1.632; z = np.linspace(1.712, zl, 20); yb = S.at(np.array([0.0]), np.array([R(18)]), c + 0.006)[0][1]; y = np.linspace(yb, -0.150, 20) - 0.002 * np.sin(np.linspace(0, np.pi, 20))
        w0 = 0.0095
        tube(pc, np.c_[0 * z, y, z], np.repeat([[0, -1.0, 0]], 20, 0), (lambda x: w0 * (0.75 + 0.45 * x)) if T == 1 else (lambda x: w0 * (1.1 - 0.85 * x) + 0.0006), 0.0022, 'plate' if T == 1 else 'trim', W, k=10, power=2.6 if T == 1 else 1.6, step=0.004)
    if T >= 2:      # brow plate, peaked in the middle, and a comb along the crown
        band(-86, 86, 0.0, lambda a: 9 + [0, 9, 20, 24][T - 1] * np.clip(1 - np.abs(a) / 48, 0, 1) ** 1.6, 0.0042, nu=64, nv_=12, gz=1.0, edges='BT', rune=1.0 if T == 3 else 0)
        s = np.linspace(0, 1, 60); e = np.where(s < 0.5, R(brow + 14) + (R(90) - R(brow + 14)) * s * 2, R(90) - (R(90) - R(4)) * (s - 0.5) * 2); a = np.where(s < 0.5, 0.0, 180.0)
        P = S.at(a, e, c + disp(a, e) - 0.001); P = gaussian_filter1d(P, 2.0, axis=0, mode='nearest'); nn = norm(P - S.c)
        ch = [0, 0.0075, 0.010, 0.012][T - 1]
        tube(pc, P, nn, 0.0030, lambda x: 0.003 + ch * np.sin(np.pi * x) ** 0.8, 'trim', W, k=10, power=1.7, step=0.006)
    # cheek plates, in front of the ears
    lowc = [0, -44, -50, -52][T - 1]
    for sg in (-1, 1):
        if T == 1:
            q = _cheek(S, sg, 50, 84, rim, -40, c - 0.006, lambda v: 0.0); make_plate(pc, q, 'leather', W, th=0.0036, inner='leather'); roll(pc, q, 'LBR', W, r=0.0022, mat='strap')
            q2 = _cheek(S, sg, 56, 78, rim, -31, c - 0.0025, lambda v: 0.0, up=-3); make_plate(pc, q2, 'plate', W, th=0.0020); p, m = q2.pick(np.array([0, 0, 0.0]), np.array([0.14, 0.5, 0.9]), 0.0011); rivet(pc, p, m, W, r=0.0040)
        else:
            q = _cheek(S, sg, [0, 46, 42, 40][T - 1], 90, rim, lowc, c - 0.002, lambda v: 0.004 * (1 - v) ** 2, tip=[0, 8, 16, 14][T - 1]); make_plate(pc, q, 'plate', W, gz=1.0, edges='LRB'); roll(pc, q, 'LBR', W, r=0.0026)
            p, m = q.pick(np.array([-0.55, 0.55]), np.array([0.93, 0.93]), 0.0012); rivet(pc, p, m, W, r=0.0048)
        # chin strap
        a = np.linspace(64, 0, 14) * sg; e = R(np.linspace(-41, -62, 14)); p = S.at(a, e, 0.006); 
        if T == 1: strap(pc, p, norm(p - S.c), W, w=0.0065, buckle_at=0.35 if sg > 0 else None)
    # neck guard lames
    n_n = [0, 2, 3, 3][T - 1]
    if n_n:
        for i in range(n_n):
            e1 = -14 - 9.0 * i; e0 = e1 - 14
            def pos(U, V, e0=e0, e1=e1, i=i):
                a = 180 + U * (40 + 3.0 * i); k = cusp(T)(U) * [0, 2.5, 5, 5][T - 1]; edge = np.abs(U) ** 3 * 5
                e = R(e0 - k + edge + (e1 + edge * 1.0 - e0 + k) * V); return S.at(a, e, c + 0.0005 + 0.0055 * i + (0.012 if i == n_n - 1 else 0.004) * (1 - V) ** 2)
            q = Plate(None, 0, 0, 0, 0, 0, None, 48, 9, center=S.c, pos=pos); make_plate(pc, q, 'plate', W, edges='BLR', gz=1.0 if i == n_n - 1 else 0.4); roll(pc, q, 'B', W, r=0.0026)
            p, m = q.pick(np.array([-0.9, 0.9]), np.array([0.7, 0.7]), 0.0011); rivet(pc, p, m, W)
    if T >= 3:
        p = S.at(np.array([0.0]), np.array([R(brow + 14)]), c + 0.0135 if T == 4 else c + 0.0140)[0]; gem(pc, p, norm(np.array([0, -1, 0.30])), W, r=0.0100 if T == 3 else 0.0120)
    if T >= 3:      # wings over the ears, in the curve of the sword guards
        F = [(0.112, 25, 0.0130), (0.080, 41, 0.0110)] if T == 3 else [(0.140, 25, 0.0125), (0.118, 34, 0.0115), (0.094, 43, 0.0105), (0.068, 52, 0.0095)]
        for L, el, wd in F:
            for sg in (-1, 1):
                p0 = S.at(np.array([72.0 * sg]), np.array([R(el)]), c + 0.004)[0]; n0 = norm(p0 - S.c)
                q = bez(p0, p0 + np.array([0.012 * sg, 0.040, 0.004]) * L / 0.11, p0 + np.array([0.030 * sg, 0.085, 0.030]) * L / 0.11, p0 + np.array([0.020 * sg, 0.128, 0.070 if T == 4 else 0.055]) * L / 0.11, n=30)
                out = np.repeat(n0[None], 30, 0) * 0.4 + np.array([sg, 0, 0.15])
                tube(pc, q, out, lambda x, wd=wd: wd * np.sin(np.pi * np.clip(0.22 + 0.78 * x, 0, 1)) ** 0.75 + 0.0006, lambda x: 0.0026 * (1 - 0.6 * x) + 0.0004, 'trim', W, k=10, power=1.3, step=0.005)
        for sg in (-1, 1):          # hinge boss where the feathers meet
            p0 = S.at(np.array([72.0 * sg]), np.array([R(31 if T == 3 else 36)]), c + 0.0045)[0]; rivet(pc, p0, p0 - S.c, W, r=0.013, h=0.0085, mat='trim', segs=18)


def _hb(pc, S, W, disp, rim, a0, a1, lo, hi, off, mat, nu, nv, th, gz, edges, dd, rune):
    def pos(U, V):
        a = a0 + (a1 - a0) * (U + 1) / 2; l = lo; h = hi(a) if callable(hi) else hi
        e = rim(a) + np.radians(l + (h - l) * V); return S.at(a, e, off + disp(a, e))
    q = Plate(None, 0, 0, 0, 0, 0, None, nu, nv, center=S.c, pos=pos)
    make_plate(pc, q, mat, W, th=th, gz=gz, edges=edges, rune=rune)
    for e in edges:
        if e == 'T' : roll(pc, q, e, W, r=0.0018)
    return q


def _cheek(S, sg, a0, a1, rim, low, off, dd, tip=6, up=2):
    def pos(U, V):
        w = 1 - 0.35 * (1 - V) ** 1.5; mid = (a0 + a1) / 2 - 4 * (1 - V); a = (mid + U * (a1 - a0) / 2 * w) + np.clip(-U, 0, 1) * 9 * np.sin(np.pi * np.clip(V * 1.1, 0, 1)) ** 1.5
        e1 = rim(a) + np.radians(up); e0 = np.radians(low - tip * np.clip(1 - np.abs(U + 0.2), 0, 1) ** 1.2)
        return S.at(a * sg, e0 + (e1 - e0) * V, off + dd(V) - 0.007 * (1 - V) ** 1.2 - 0.004 * np.clip(-U, 0, 1) ** 2)
    return Plate(None, 0, 0, 0, 0, 0, None, 26, 26, center=S.c, pos=pos)


PIECES = {'Helmet': (helmet, False), 'Chest': (chest, False), 'Shoulders': (shoulders, True), 'Forearms': (forearms, True),
          'Gloves': (gloves, True), 'Legs': (legs, True), 'Boots': (boots, True)}
