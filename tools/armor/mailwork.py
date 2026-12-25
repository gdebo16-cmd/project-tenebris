"""The four mail sets, one per tier: 1 plain iron over quilted linen, 2 steel with brass and red cloth, 3 black mail with steel caps,
4 pale mail with a collar of gold scales. Six pieces each, like the leather. Also helmet D, the mail hood with its steel brow."""
from wear import *
from armor_mats import _finish
from leather import (ARM_OR_NECK, HIP, TRUNK, bracer, glove, tall_boot, Skin, ring, ride_on, boot_strap, boot_lace, seam_ring, cap, fixw, cuff_turn, maker, pouch, BLUE)
from helmets import Skull, HEAD_W, HC, back_
from scipy.interpolate import PchipInterpolator
from fit import *
from lib import join

GOLD, BRASS = (0.83, 0.56, 0.20), (0.58, 0.40, 0.17)
MAIL = {1: dict(tint=(0.30, 0.29, 0.285), rough=0.44, rust=0.55), 2: dict(tint=(0.50, 0.50, 0.51), rough=0.32, rust=0.06, second=BRASS, border=0.0), 3: dict(tint=(0.105, 0.108, 0.120), rough=0.36, rust=0.0), 4: dict(tint=(0.74, 0.75, 0.77), rough=0.27, rust=0.0, second=GOLD, border=0.020)}
LEA = {1: (0.105, 0.050, 0.024), 2: (0.080, 0.042, 0.024), 3: (0.022, 0.021, 0.022), 4: (0.60, 0.555, 0.47)}


def materials(T):
    import armor_mats as am
    t = LEA[T]; m = {'trim': trim_mat(T, rope=False), 'rivet': trim_mat(T, 'rivet', rope=False), 'cord': trim_mat(T, 'cord', rope=T >= 2), 'gem': M.gem('gem', GLOW[max(T, 3)], {3: 2.0, 4: 2.2}.get(T, 0.0)), 'plate': plate_mat(T)}
    m['mail'] = mail_mat('mail', **MAIL[T]); m['leather'] = hide_mat('leather', t, scuff=[0, 0.7, 0.4, 0.25, 0.1][T], thread=(0.30, 0.22, 0.12) if T < 4 else (0.55, 0.38, 0.14)); m['strap'] = hide_mat('strap', BLUE if T == 4 else tuple(x * 0.7 for x in t), stitch=False, rough=0.5, wear=0.6 if T < 4 else 0.3)
    m['boot'] = hide_mat('boot', t, stitch=False, scuff=[0, 0.7, 0.45, 0.25, 0.12][T], rough=0.52); m['glove'] = hide_mat('glove', BLUE if T == 4 else tuple(x * 0.75 for x in t), stitch=False, rough=0.55, wear=0.5); m['inner'] = leather_mat(1, 'inner', 0.55, 0.75, 0.2); m['sole'] = leather_mat(1, 'sole', 0.45, 0.7, 0.7)
    lin = (0.50, 0.44, 0.33)
    if T == 1: m['quilt'] = cloth_mat('quilt', lin, 'linen', quilt=('v', 0.030)); m['cloth'] = cloth_mat('cloth', (0.115, 0.080, 0.045), 'wool'); m['wrap'] = cloth_mat('wrap', (0.34, 0.29, 0.21), 'wool', stitch=False)
    if T == 2: m['quilt'] = m['mail']; m['cloth'] = cloth_mat('cloth', (0.150, 0.010, 0.014), 'wool')
    if T == 3: m['quilt'] = cloth_mat('quilt', (0.036, 0.036, 0.042), 'linen', quilt=('d', 0.036)); m['cloth'] = cloth_mat('cloth', (0.045, 0.046, 0.054), 'wool')
    if T == 4: m['quilt'] = m['mail']; m['cloth'] = cloth_mat('cloth', (0.014, 0.030, 0.150), 'linen'); m['scale'] = scale_metal('scale')
    m['cord2'] = cloth_mat('cord2', (0.42, 0.32, 0.18), 'linen', stitch=False); return m


def scale_metal(name):
    g = G(name); d = inlay_metal(g, 4); ed = g.attr('ed'); d['base'] = g.col(g.mul(g.step(ed, 0.0, 0.010), 0.35), d['base'], (0.36, 0.21, 0.06)); return _finish(g, d, bevel=0.0005)


# ------------------------------------------------------------------ parts
def quilted_under(pc, T, sleeve_only=True, hem=None, mat='quilt', body=None):
    """The padded coat below the mail: sleeves, and a strip under the hem where it shows."""
    c = Cloth('shirt_full' if T == 1 else 'shirt_slim'); a, h = HEAD['lowerarm_l'], HEAD['hand_l']; d = norm(h - a); u = norm(a - HEAD['upperarm_l'])
    def keep(p): q = np.abs(p[:, [0]]) * (1, 0, 0) + p * (0, 1, 1); return (np.abs(p[:, 0]) > 0.24) & ((q - a) @ d < 0.145) & ((q - a) @ u > -0.10)
    c.cut(keep); c.tuck(0.070, 0.0060)
    if body: c.under(body, 0.004, 0.05)
    c.off_body()
    c.add(pc, mat, smooth=6, thick=0.004); return c


def mail_body(name='mail_short'): return Cloth(name).smooth_chest().lift_nape()


def hauberk(pc, T, name, mat='mail', slit=True, off=0.0, keep=None):
    c = mail_body(name)
    if slit: c.cut(lambda p: ~((np.abs(p[:, 0]) < 0.0085) & (p[:, 2] < 0.885)))      # open front and back, for riding
    if keep: c.cut(keep)
    if name == 'mail_long': a, h = HEAD['lowerarm_l'], HEAD['hand_l']; d = norm(h - a); c.cut(lambda p: (np.abs(p[:, 0]) < 0.24) | ((np.abs(p[:, [0]]) * (1, 0, 0) + p * (0, 1, 1) - a) @ d < 0.064))
    c.clear_legs(0.010); c.add(pc, mat, thick=0.0030, smooth=10); return c


def dags(pc, c, zmax, L, w, mat='mail', tip=None, step=None, trim=None, slit=False):
    """Teeth along the hem."""
    for lp in c.loops:
        P, N, W = c.line(lp)
        if P[:, 2].mean() > zmax: continue
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1))]; n = int(round(s[-1] / (step or w))); at = (np.arange(n) + 0.5) * s[-1] / n; f = lambda x, X: np.stack([np.interp(x % s[-1], s, np.r_[X[:, k], X[:1, k]]) for k in range(3)], -1)
        for x in at:
            if (f(np.array([x]), P)[0][2] > zmax) or abs(f(np.array([x]), P)[0][0]) < 0.030 and slit: continue
            def pos(U, V, x=x):
                k = V; q = f(x + U * w / 2 * (0.06 + 0.94 * k), P); m = f(np.full_like(U, x), N); return q + np.array([0, 0, 1.0]) * (0.006 - L * (1 - k))[..., None] + m * 0.0008
            pl = Plate(None, 0, 0, 0, 0, 0, None, 6, 8, center=(0, -0.024, P[0][2]), pos=pos); pl_ob = panel(pc, pl, mat, None, th=0.0026, inner=mat, edges='BLR', keep=HIP); ride(pl_ob, cloth=c)
            if trim: pl.W = weights(pl.P.reshape(-1, 3), None, 0, HIP, k=8); e = np.vstack([pl.P[::-1, 0], pl.P[1:, -1]]); m = np.vstack([pl.N[::-1, 0], pl.N[1:, -1]]); r = tube(pc, e + m * 0.0006, m, 0.0022, 0.0020, trim, None, k=6, step=0.006, name='edge'); ride(r, cloth=c)
            if tip: q = pl.P[0].mean(0); t = np.linspace(0, 1, 7)[:, None]; m = pl.N[0].mean(0); r = tube(pc, q + (0, 0, 0.006) - np.array([0, 0, tip]) * t, np.repeat(m[None], 7, 0), lambda x: 0.0048 * (1 - x) ** 0.7 * (0.55 + 1.6 * x * (1 - x)) + 0.0005, lambda x: 0.0032 * (1 - x) + 0.0005, 'trim', None, k=8, step=0.004, name='tip'); ride(r, cloth=c)


def hem_band(pc, c, pick, w=0.010, mat='trim', rivets=0, rr=0.0034):
    out = edging(pc, c, pick, 'band', w=w, th=0.0020, mat=mat)
    for ob, P, N in out:
        if rivets:
            v = np.zeros(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(int(s[-1] / rivets), 3); x = np.linspace(0, s[-1], n, endpoint=False); q = np.stack([np.interp(x, s, P[:, k]) for k in range(3)], -1); m = norm(np.stack([np.interp(x, s, N[:, k]) for k in range(3)], -1)); inn = cKDTree(v).query(q, k=60)[1]; cen = v[inn].mean(1); q = cen + m * 0.0014; o = rivet(pc, q, m, None, r=rr, h=0.0024, mat='rivet'); ride(o, cloth=c)
    return out


def steel_cap(pc, T, layers, trim='trim', r=0.0020, disp=None, mat='plate'):
    for q, B_ in cap(pc, T, layers, mat=mat, trim=trim, r=r, disp=disp): yield q, B_


def vambrace(pc, T, lo=0.212, hi=0.066, mat='plate', off=0.0115):
    """A steel plate over the back of the forearm on a leather sleeve."""
    q, S, W, d = bracer(pc, 2 if T != 4 else 1, lo=lo, hi=hi, mat='leather', off=off - 0.003, trim='strap', lace_=False)
    p = Plate(S, 20 - 88, 20 + 88, lambda u: lo - 0.006 + 0 * u, lambda u: hi + 0.004 - 0.016 * np.clip(1 - np.abs(u) * 1.5, 0, 1), off + 0.0012, lambda U, V, A, t: d(U, V, A, t) + 0.0016 * ridge(A - 20, 9, 1.2), 56, 20); make_plate(pc, p, mat, W, th=0.0020, edges='BRTL'); set_fab(pc.obs[-1]); roll(pc, p, 'BRTL', W, r=0.0021, mat='trim' if T != 3 else 'plate')
    for t in (hi + 0.026, lo - 0.024): a = np.linspace(-150, 190, 40); tt = np.full(40, t); P = S.at(a, tt, off + 0.0035 + d(0, 0, 20, t)); strap(pc, P, norm(P - S.mid(tt)), W, w=0.0062, buckle_at=0.10)
    return p, W


def knee(pc, T, mat='plate', wing=True):
    """Knee plate: a pointed cap with a ridge, held by a strap."""
    S = shell('leg') if 'leg' in SHELL_NAMES else None; k = HEAD['calf_l']; b = _leg_tree(); c0 = np.array([k[0], k[1] - 0.004, k[2] + 0.004])
    def pos(U, V):
        a = U * np.radians(64); z = c0[2] - 0.060 + 0.128 * V + 0.020 * (1 - np.abs(U)) * (2 * V - 1); sh = a.shape; P = np.zeros(sh + (3,))
        for i in np.ndindex(sh):
            d = np.array([np.sin(a[i]), -np.cos(a[i]), 0]); o = np.array([c0[0], c0[1], z[i]]); h = b.ray_cast(Vector(o + d * 0.16), Vector(-d), 0.16); r = 0.16 - h[3] if h[0] is not None else 0.055; P[i] = (r, 0, 0)
        R = gaussian_filter1d(gaussian_filter1d(P[..., 0], 2.5, axis=0, mode='nearest'), 2.5, axis=1, mode='nearest'); e = 0.0225 - 0.011 * np.abs(U) ** 3 + 0.012 * np.exp(-((V - 0.5) / 0.26) ** 2) * np.cos(a) ** 2 + 0.0045 * np.clip(1 - np.abs(U) / 0.16, 0, 1) ** 1.2; R = R + e; return np.stack([c0[0] + np.sin(a) * R, c0[1] - np.cos(a) * R, z], -1)
    p = Plate(None, 0, 0, 0, 0, 0, None, 36, 26, center=c0, pos=pos); W = {'thigh_l': 0.5, 'calf_l': 0.5}; make_plate(pc, p, mat, W, th=0.0024, edges='BRTL'); set_fab(pc.obs[-1]); roll(pc, p, 'BRTL', W, r=0.0022, mat='trim'); q, m = p.pick(np.array([-0.84, 0.84]), np.array([0.5, 0.5]), 0.0014); rivet(pc, q, m, W, r=0.0046, h=0.003, mat='rivet'); return p


SHELL_NAMES = ()
def _leg_tree():
    c = Cloth('trousers_slim'); return tree(c.P, c.tris())


def legs_cloth(pc, T, mat, name='trousers_slim', top=0.405):
    c = Cloth(name); c.cut(lambda p: p[:, 2] > top); c.add(pc, mat, smooth=5, keep=lambda d: d.startswith(('pelvis', 'thigh', 'calf', 'spine_01', 'spine_02')), inside=lambda P: P[:, 2] < 0); return c


def legs_with_knees(pc, T, mat):
    legs_cloth(pc, T, mat); i = len(pc.obs); knee(pc, T); pc.obs += [mirror(o) for o in pc.obs[i:]]


_hf = {}
def shoulder_height(x, y):
    """Smoothed height of mail shirt and nape from above, so that capes lie on it without creases."""
    from scipy.ndimage import gaussian_filter, map_coordinates
    from shells import drape as skin_z
    if not _hf:
        g = np.arange(-0.26, 0.2601, 0.005); X, Y = np.meshgrid(g, g, indexing='ij'); c = mail_body(); b = tree(c.P, c.tris()); Z = np.full(X.shape, np.nan)
        for i in np.ndindex(X.shape):
            h = b.ray_cast(Vector((X[i], Y[i], 1.75)), Vector((0, 0, -1)), 0.75)
            if h[0] is not None: Z[i] = h[0].z
        r = np.hypot(X, Y - 0.004); back = Y > 0; Z = np.where(back & (r < 0.13), np.fmax(Z, skin_z(X, Y, 1.555) + 0.010), Z); rim = 1.455 + 0.45 * np.clip(Y, -0.07, 0.07); Z = np.where(back & (r < 0.12), np.fmax(Z, rim - 0.30 * np.maximum(r - 0.07, 0)), Z); Z = np.where(r < 0.066, rim, Z); Z = np.where(np.isnan(Z), 1.20, Z); Z = np.maximum(Z, 1.20)
        R = Z.copy(); 
        for _ in range(4): Z = gaussian_filter(Z, 2.2); Z = np.maximum(Z, R - 0.004)
        _hf['Z'] = gaussian_filter(Z, 1.5)
    return map_coordinates(_hf['Z'], [(np.asarray(x) + 0.26) / 0.005, (np.asarray(y) + 0.26) / 0.005], order=1, mode='nearest')


def ring_rows(P):
    """Ring layout for a sheet of mail P (rows, columns): true lengths in both directions. Like real mail it gains rings in steps as it widens,
    so rows are gathered in bands and each band has its own count across. Returns lengths across per band, band of each row, lengths down."""
    across = np.linalg.norm(np.diff(P, axis=1), axis=2); X = np.concatenate([np.zeros((len(P), 1)), np.cumsum(across, 1)], 1); X -= X[:, [P.shape[1] // 2]]; wide = across.sum(1)
    band = np.zeros(len(P), int); ref = [0]
    for i in range(1, len(P)):
        if abs(wide[i] / max(wide[ref[-1]], 1e-4) - 1) > 0.13: ref.append(min(i + 1, len(P) - 1))
        band[i] = len(ref) - 1
    down = np.concatenate([np.zeros((1, P.shape[1])), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)]); return X[ref], band, down


def ring_uv(ob, P):
    """Lays the rings on a finished panel made from the grid P."""
    X, band, down = ring_rows(P); me = ob.data; v = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', v); n = P.shape[1]; j = cKDTree(P.reshape(-1, 3)).query(v.reshape(-1, 3))[1]; l = me.uv_layers.get('FAB') or me.uv_layers.new(name='FAB')
    for p in me.polygons:
        r, c = np.divmod(j[list(p.vertices)], n)
        if np.ptp(c) > n // 2: c = np.where(c < n // 2, c + n - 1, c)      # the seam, where first and last column meet
        b = band[r.min()]
        for k, r_, c_ in zip(p.loop_indices, r, c): l.data[k].uv = (X[b][c_] if c_ < n else X[b][-1] + X[b][c_ - n + 1] - X[b][0], -down[r_][c_ % n])


def cowl(pc, T, z0, h, spread=0.046, mat='mail', folds=0.0, point=0.0, th=0.0030):
    """A short cape of mail round neck and shoulders, on the body below it."""
    c = mail_body(); ap = np.array([0, 0.004])
    def pos(U, V):
        a = np.pi * U; e = 1 - V; e1 = a[0, :-1]; f = np.cos(e1); low = 1.352 - 0.004 * f - (spread - 0.07) * 0.6 - 0.75 * point * np.clip(f, 0, 1) ** 8 - 0.040 * np.abs(np.sin(e1)) ** 2      # how low the hem hangs, all round
        rr = np.arange(0.075, 0.215, 0.001)[:, None]; H = shoulder_height(np.sin(e1) * rr, ap[1] - np.cos(e1) * rr); R1 = 0.075 + 0.001 * (H > low).cumprod(0).sum(0); R1 = np.minimum(R1, 0.150 + 0.060 * np.abs(np.sin(e1))); R1 = gaussian_filter1d(R1, 2.5, mode='wrap'); reach = 0.072 + (np.r_[R1, R1[:1]] - 0.072)[None] * e
        x, y = np.sin(a) * reach, ap[1] - np.cos(a) * reach; X = np.stack([x, y, shoulder_height(x, y) + 0.0070], -1)[:, :-1]; wr = lambda Q: np.concatenate([Q, Q[:, :1]], 1)
        n = norm(np.cross(np.roll(X, -1, 1) - np.roll(X, 1, 1), np.gradient(X, axis=0))); n = np.where(n[..., 2:] < 0, -n, n); n = wr(norm(gaussian_filter1d(n, 2.0, axis=1, mode='wrap')))
        roll_ = folds * np.sin(e * 15 + 1.2 * np.sin(2 * a)) * np.exp(-((e - 0.12) / 0.20) ** 2); return wr(X) + n * (0.004 + np.abs(roll_))[..., None]
    p = Plate(None, 0, 0, 0, 0, 0, None, 120, 30, center=(0, 0.004, 1.2), pos=pos); p.N[:, 0] = p.N[:, -1] = norm(p.N[:, 0] + p.N[:, -1]); panel(pc, p, mat, None, th=th, inner=mat, edges='BT', smooth=40, keep=lambda d: d.startswith(('clavicle', 'neck', 'spine', 'upperarm')))
    if mat == 'mail': ring_uv(pc.obs[-1], p.P)
    return p, c


def scales(pc, p, w=0.019, L=0.027, mat='scale', v0=0.02, v1=0.98):
    """Overlapping scales on a panel p, laid from the bottom row up."""
    rows = int(np.ceil(np.linalg.norm(np.diff(p.P, axis=0), axis=2).sum(0).max() * (v1 - v0) / (L * 0.52))) + 1
    for r in range(rows):
        v = v0 + (v1 - v0) * r / (rows - 1); rowp = p.pick(np.linspace(-1, 1, 240), np.full(240, v), 0.0); ln = np.linalg.norm(np.diff(rowp[0], axis=0), axis=1).sum(); n = max(int(round(ln / w)), 6); u = -1 + 2 * (np.arange(n) + 0.5 * (r % 2)) / n
        q, m = p.pick(u, np.full(n, v), 0.0); q2, _ = p.pick(u, np.full(n, min(v + 0.04, 1)), 0.0); q1, _ = p.pick(u, np.full(n, max(v - 0.04, 0)), 0.0); d = norm(q1 - q2); s = np.cross(d, m); wd = ln / n * 0.56
        U, V = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(0, 1, 8)); y = V * L; hw = wd * np.where(V < 0.45, 1.0, np.sqrt(np.clip(1 - ((V - 0.45) / 0.56) ** 2.2, 0, 1))); X = U * hw; Z = 0.0012 + 0.0052 * V + 0.0030 * (1 - U ** 2) * (0.4 + V)
        P = q[:, None, None] + d[:, None, None] * (y - L * 0.35)[None, ..., None] + s[:, None, None] * X[None, ..., None] + m[:, None, None] * Z[None, ..., None]
        obs = []
        for k in range(n):
            pl = Plate(None, 0, 0, 0, 0, 0, None, 6, 7, center=q[k] - m[k], pos=lambda UU, VV, k=k: P[k][::-1]); make_plate(pc, pl, mat, None, th=0.0013, inner=mat, edges='BLR'); obs.append(pc.obs.pop())
        ob = join(obs, 'scales'); pc.obs.append(ob); set_fab(ob); follow(ob, p)


# ------------------------------------------------------------------ 1 plain iron over quilted linen
def chest1(pc, T):
    c = hauberk(pc, 1, 'mail_short'); quilted_under(pc, 1, body=c)
    # the quilted coat shows at neck, sleeves and below the mail
    q = Cloth('mail_long'); q.P = q.P - normals_of(q.P, q.F) * 0.0045; q.clear_legs(0.0055); q.cut(lambda p: (p[:, 2] < 0.81) & (np.abs(p[:, 0]) < 0.24) & ~((np.abs(p[:, 0]) < 0.007) & (p[:, 2] < 0.885))); q.under(c, 0.0045); q.add(pc, 'quilt', thick=0.0050, smooth=10); edging(pc, q, lambda P: P[:, 2].mean() < 0.78, 'roll', r=0.0036, mat='quilt')
    collar(pc, c, 'quilt', h=0.040, gap=12, neck_off=0.010, r=0.0030, th=0.0050)
    belt(pc, 0.995, 0.0275, w=0.017); pouch(pc, -62, 0.950, 0.030, w=0.036, h=0.065)


def shoulders1(pc, T):
    """A second layer of mail over the shoulders, with a leather yoke."""
    for i, (q, B_) in enumerate(cap(pc, 1, [(0.036, 0.170, 100, 0.0265, 0.012)], mat='mail', trim='strap', r=0.0022)): pass
    for q, B_ in cap(pc, 1, [(0.034, 0.082, 84, 0.0300, 0.006)], mat='leather', trim='strap', r=0.0018): on_panel(pc, q, np.linspace(-0.85, 0.85, 7), np.full(7, 0.18), r=0.0038)


def fore1(pc, T):
    q, S, W, d = bracer(pc, 1, hi=0.078); 
    for a in (-22, 6, 34, 62): t = np.linspace(0.202, 0.092, 14); P = S.at(np.full(14, a), t, 0.0135 + d(0, 0, 20, t)); tube(pc, P, norm(P - S.mid(t)), 0.0062, 0.0018, 'plate', W, k=8, power=3, step=0.007, flat_ends=True, name='splint'); rivet(pc, P[[1, 12]] + norm(P - S.mid(t))[[1, 12]] * 0.0018, norm(P - S.mid(t))[[1, 12]], W, r=0.0030, h=0.002)


def legs1(pc, T): legs_cloth(pc, 1, 'cloth', 'trousers_full', 0.405); i = len(pc.obs); leg_wraps(pc); pc.obs += [mirror(o) for o in pc.obs[i:]]


def leg_wraps(pc, z0=0.145, z1=0.425, n=11, mat='wrap'):
    """Strips of wool wound round the shin, each turn lapping over the one below."""
    C = shell('calf'); z = HEAD['calf_l'][2]; h = (z1 - z0) / n
    for i in range(n):
        a, b = z0 + i * h - 0.006, z0 + (i + 1) * h + 0.004; tl = lambda u, k=i: 0.007 * np.sin(np.pi * u + 0.6 * k)
        q = Plate(C, -180, 180, lambda u, a=a: z - a + tl(u), lambda u, b=b: z - b + tl(u), lambda U, V: 0.0115 + 0.0050 * (1 - V) + 0.0008 * np.sin(U * 13 + V * 6), None, 64, 6); panel(pc, q, mat, {'calf_l': 1.0}, th=0.0022, inner=mat, edges='BT')


def boots1(pc, T):
    ob, P, d, s, sk = tall_boot(pc, 1, 0.170, bell=0.0); boot_strap(pc, sk, 0.150, w=0.008); boot_strap(pc, sk, 0.098, tilt=-0.020, w=0.008); seam_ring(pc, sk)


# ------------------------------------------------------------------ 2 steel, brass and red
def chest2(pc, T):
    c = hauberk(pc, 2, 'mail_long', slit=False); hem_band(pc, c, lambda P: P[:, 2].mean() < 0.70, w=0.0095, rivets=0.045); hem_band(pc, c, lambda P: abs(P[:, 0].mean()) > 0.30, w=0.008, rivets=0.03)
    for sg in (-1, 1):         # red wool at the sides, bound in leather
        q = onbody(sg * 32, sg * 128, 0.780, 0.985, 0.0325, 44, 24, flare=0.040, disp=lambda U, V, A, Z: 0.0045 * np.sin(np.radians(A) * 8) * (1 - V)); panel(pc, q, 'cloth', None, th=0.0036, inner='cloth', smooth=30, keep=HIP); e = roll(pc, q, 'BRL', None, r=0.0034, mat='strap'); follow(e, q); on_panel(pc, q, [-0.94, 0.94], [0.05, 0.05], r=0.0050, mat='trim')
        q = onbody(sg * 58, sg * 118, 1.005, lambda u: 1.285 - 0.05 * np.abs(u), 0.0250, 30, 26); panel(pc, q, 'cloth', None, th=0.0032, inner='cloth', smooth=16, keep=TRUNK); e = roll(pc, q, 'BRTL', None, r=0.0030, mat='strap'); follow(e, q)
    belt(pc, 0.996, 0.0345, w=0.023, big=1.15)


def shoulders2(pc, T): return
def cowl2(pc, T):
    p, c = cowl(pc, 2, 0, 0, spread=0.070, folds=0.011, point=0.055); e = p.P[0][:-1]; m = p.N[0][:-1]; r = tube(pc, e + m * 0.0014, m, 0.0085, 0.0026, 'trim', None, k=10, power=5, closed=True, step=0.007, name='band'); follow(r, p); on_panel(pc, p, np.linspace(-1, 1, 25)[:-1], np.full(24, 0.012), r=0.0036, h=0.0050)


def fore2(pc, T): vambrace(pc, 2)
def legs2(pc, T): legs_with_knees(pc, 2, 'quilt')
def boots2(pc, T):
    ob, P, d, s, sk = tall_boot(pc, 2, 0.435); seam_ring(pc, sk); boot_strap(pc, sk, 0.415, w=0.008); boot_strap(pc, sk, 0.100, tilt=-0.022, w=0.009)


# ------------------------------------------------------------------ 3 black
def chest3(pc, T):
    c = hauberk(pc, 3, 'mail_short'); quilted_under(pc, 3, mat='cloth', body=c); dags(pc, c, 0.78, 0.022, 0.034, tip=0.026, slit=True); edging(pc, c, lambda P: abs(P[:, 0].mean()) > 0.25, 'roll', r=0.0018, mat='mail')
    for sg in (-1, 1):       # the coat's tails, longer at the back
        q = onbody(sg * 62, sg * 178, lambda u: 0.680 - 0.085 * smooth01((sg * u + 1) / 2 if sg > 0 else (1 + u) / 2), 0.950, 0.0150, 44, 26, flare=0.006, disp=lambda U, V, A, Z: 0.0025 * np.sin(np.radians(A) * 7) * (1 - V)); panel(pc, q, 'cloth', None, th=0.0036, inner='cloth', edge='BRL', r=0.0026, trim='strap', smooth=40, keep=HIP)
    collar(pc, c, 'mail', h=0.040, gap=10, neck_off=0.011, r=0.0022, trim='strap'); belt(pc, 0.995, 0.0300, w=0.019)
    cross_strap(pc, c)


def cross_strap(pc, c, w=0.0140, mat='strap'):
    from scipy.ndimage import maximum_filter1d as mx
    b = tree(c.P, c.tris()); al = np.radians(np.linspace(0, 360, 81)[:-1]); nrm = norm(np.array([0.62, 0.0, 0.78])); e1 = norm(np.cross(nrm, (0, 1.0, 0))); cen = np.array([0.010, -0.018, 1.250]); D_ = e1 * np.cos(al)[:, None] + np.array([0, 1.0, 0]) * np.sin(al)[:, None]; r = []
    for d in D_: h = b.ray_cast(Vector(cen + d * 0.19), Vector(-d), 0.19); r.append(0.19 - h[3] if h[0] is not None else np.nan)
    r = np.array(r); g = ~np.isnan(r); i = np.arange(80); r = np.interp(i, np.r_[i[g] - 80, i[g], i[g] + 80], np.tile(r[g], 3)); r = gaussian_filter1d(mx(r, 3, mode='wrap'), 1.5, mode='wrap') + 0.0040; P = cen + D_ * r[:, None]; ob = tube(pc, P, D_, w, 0.0021, mat, None, k=12, power=6, closed=True, step=0.008, name='strap'); ride(ob, cloth=c)
    k = int(np.argmin(np.abs(P[:, 2] - 1.285) + 9 * (P[:, 1] > -0.05) + 5 * (P[:, 0] > 0.03))); i0 = len(pc.obs); buckle(pc, P[k] + D_[k] * 0.002, D_[k], P[(k + 1) % 80] - P[k - 1], None, w=w + 0.005, l=w + 0.002, r=0.0026); [ride(o, cloth=c) for o in pc.obs[i0:]]


def shoulders3(pc, T):
    for q, B_ in steel_cap(pc, 3, [(0.130, 0.190, 84, 0.0300, 0.008), (0.040, 0.150, 94, 0.0330, 0.010)], disp=lambda U, V, A, t: 0.0045 * ridge(A, 26, 1.2)): on_panel(pc, q, [-0.86, 0.86], [0.18, 0.18], r=0.0046)


def fore3(pc, T): vambrace(pc, 3)


def legs3(pc, T): legs_cloth(pc, 3, 'quilt', 'trousers_full')


def boots3(pc, T):
    ob, P, d, s, sk = tall_boot(pc, 3, 0.440); seam_ring(pc, sk); C = shell('calf'); z = HEAD['calf_l'][2]
    for i, (a, b) in enumerate(((0.372, 0.412), (0.402, 0.448))):
        q = Plate(C, -96, 96, lambda u, a=a: z - a + 0.030 * (1 - np.abs(u)) - 0.012, lambda u, b=b: z - b + 0.018 * (1 - np.abs(u)), 0.0225 + 0.003 * i, lambda U, V, A, t: 0.004 * ridge(A, 9), 40, 10); make_plate(pc, q, 'plate', {'calf_l': 1.0}, th=0.0020, edges='BRTL'); set_fab(pc.obs[-1]); roll(pc, q, 'BRTL', {'calf_l': 1.0}, r=0.0018, mat='trim')
    boot_strap(pc, sk, 0.100, tilt=-0.022, w=0.009)


# ------------------------------------------------------------------ 4 pale mail and gold
def chest4(pc, T):
    c = hauberk(pc, 4, 'mail_long', slit=False); dags(pc, c, 0.70, 0.045, 0.060, trim='trim'); hem_band(pc, c, lambda P: abs(P[:, 0].mean()) > 0.30, w=0.007)
    for sg in (-1, 1):       # gold line down the skirt
        t = np.linspace(0, 1, 40); z = 0.975 - 0.325 * t; a = sg * (22 + 50 * t ** 1.3); P = torso_at(a, z, 0.045, 0.030); b = tree(c.P, c.tris()); q = np.array([np.array(b.find_nearest(Vector(x))[0]) for x in P]); q = gaussian_filter1d(q, 1.5, axis=0, mode='nearest'); n = norm((q - (0, -0.024, 0)) * (1, 1, 0)); o = tube(pc, q + n * 0.0014, n, 0.0060, 0.0026, 'trim', None, k=10, power=3, step=0.008, name='line'); ride(o, cloth=c); o = rivet(pc, (q + n * 0.0040)[3:-1:4], n[3:-1:4], None, r=0.0032, h=0.0024); ride(o, cloth=c)
    belt(pc, 0.996, 0.0330, w=0.021, big=1.1, tongue=False)
    q = onbody(lambda v: 7 - 2 * v, lambda v: 23 - 6 * v, lambda u: 0.625 + 0.014 * np.abs(u), 0.985, 0.0370, 12, 44, flare=0.036, disp=lambda U, V, A, Z: 0.0045 * np.sin(U * 4.2 + 2 * V) * (1 - 0.7 * V)); panel(pc, q, 'cloth', None, th=0.0026, inner='cloth', smooth=40, keep=HIP); o = tube(pc, q.P[2] + q.N[2] * 0.001, q.N[2], 0.0052, 0.0016, 'trim', None, k=8, power=4, step=0.006); follow(o, q)
    for i in np.linspace(1, 11, 7).astype(int): e = q.P[0, i]; t = np.linspace(0, 1, 5)[:, None]; o = tube(pc, e + (0, 0, 0.003) - np.array([0, 0, 0.030]) * t, np.repeat(q.N[0, i][None], 5, 0), 0.0030, 0.0026, 'trim', None, k=6, step=0.008, name='fringe'); follow(o, q)


def yoke4(pc, T):
    p, c = cowl(pc, 4, 0, 0, spread=0.078, folds=0.0, point=0.060, mat='scale', th=0.0024); scales(pc, p, v0=0.06, v1=0.97); e = p.P[0][:-1]; m = p.N[0][:-1]; r = tube(pc, e + m * 0.0024, m, 0.0062, 0.0046, 'trim', None, k=10, power=2.6, closed=True, step=0.007, name='edge'); follow(r, p)
    c2 = Cloth('mail_short'); c2.loops = loops_of(c2.F); q = collar(pc, c2, 'mail', h=0.050, gap=12, neck_off=0.012, r=0.0030, trim='trim'); g = p.pick(np.zeros(1), np.array([0.62]), 0.004)
    f = p.pick(np.zeros(1), np.array([0.72]), 0.013); i0 = len(pc.obs); gem(pc, f[0][0], norm(f[1][0] + np.array([0, -0.8, 0])), {'spine_05': 1.0}, r=0.0125, tall=1.35)


def shoulders4(pc, T):
    S = shell('shoulder'); q, B_ = next(iter(cap(pc, 4, [(0.070, 0.185, 96, 0.0275, 0.018)], mat='scale', trim='trim', r=0.0030))); scales(pc, q, v0=0.05, v1=0.95)


def fore4(pc, T): vambrace(pc, 4)
def legs4(pc, T): legs_with_knees(pc, 4, 'quilt')
def boots4(pc, T):
    ob, P, d, s, sk = tall_boot(pc, 4, 0.430, edge=False, heel=0.024); seam_ring(pc, sk); P_, u = ring(sk, 0.428); tube(pc, P_, u, 0.0040, 0.0030, 'trim', None, closed=True, step=0.007); ride_on(pc.obs[-1], sk); P_, u = ring(sk, 0.130); z = np.abs(np.arctan2(u[:, 0], -u[:, 1])); q = np.array([ring(sk, 0.120 + 0.060 * max(0, 1 - k / 1.0) ** 1.2)[0][i] for i, k in enumerate(z)]); tube(pc, q, u, 0.0024, 0.0020, 'trim', None, closed=True, step=0.006); ride_on(pc.obs[-1], sk)


# the cowl of set 2 and the scale collar of set 4 belong to the shoulders, but cover the middle, so those two pieces are built whole
def whole(half, middle):
    def f(pc, T): half(pc, T); pc.obs += [mirror(o) for o in list(pc.obs)]; middle(pc, T)
    return f
def both(half):
    def f(pc, T): half(pc, T); pc.obs += [mirror(o) for o in list(pc.obs)]
    return f


# ------------------------------------------------------------------ helmet D: hood of mail with a steel brow
def wrap_(q):
    """A face that closes the seam under the chin: keep its fabric coordinates on one side."""
    if np.ptp(q[:, 0]) > 0.15: q = q.copy(); q[q[:, 0] < 0, 0] = q[q[:, 0] > 0, 0].max() + 0.006
    return q


def hood_cape(S, NK, P, k, sg, au, face):
    """The long hood: from the middle of the head down over the shoulders, on top of the mail shirt."""
    m, n = P.shape[:2]
    zs = np.linspace(P[k - 1][n // 4][2] - 0.008, 1.500, 22); c = mail_body(); b = tree(c.P, c.tris()); ap = np.array([0, 0.004])
    for z in zs:
        a0 = float(face(np.clip(z, 1.5, 1.752))); a = sg * (a0 + (180 - a0) * au); t = smooth01((1.640 - z) / 0.13); e = S.elev(a, np.maximum(z, 1.575), HC); H = S.at(a, e, HC - 0.003 + 0.004 * t); N = NK.at(a, np.full(n, np.clip(z, 1.475, 1.56)), 0.031); w = smooth01((1.612 - z) / 0.085)[..., None] if np.ndim(z) else smooth01((1.612 - z) / 0.085)
        q = H * (1 - w) + N * w; q[:, 2] = z; fold = 0.0035 * t * np.sin(np.radians(a) * 7) * (au > 0.1); d = np.c_[np.sin(np.radians(a)), -np.cos(np.radians(a)), 0 * a]; P[k] = q + d * fold[:, None]; k += 1
    a = sg * 180 * au; d = np.c_[np.sin(np.radians(a)), -np.cos(np.radians(a)), 0 * a]; r0 = np.linalg.norm((P[k - 1] - (0, 0.004, 0))[:, :2], axis=1)
    for s_ in np.linspace(0, 1, m - k + 1)[1:]:
        r = r0 + s_ * (0.046 + 0.055 * np.abs(np.sin(np.radians(a))) ** 1.3); q = np.c_[d[:, 0] * r, 0.004 + d[:, 1] * r, np.zeros(n)]
        for i in range(n): h = b.ray_cast(Vector((q[i, 0], q[i, 1], 1.75)), Vector((0, 0, -1)), 0.6); q[i, 2] = h[0].z if h[0] is not None else 1.36
        w = smooth01(s_ / 0.45); q[:, 2] = gaussian_filter1d(q[:, 2], 2, mode='wrap') + 0.0145 + 0.0025 * np.sin(np.radians(a) * 7); q[:, 2] = (1.500 - 0.030 * s_ / 0.45) * (1 - w) + q[:, 2] * w; P[k] = q; k += 1


def hood_neck(S, NK, P, k, sg, au, face):
    """The short hood: draws in below the jaw and ends inside the collar, so that plate or a standing collar goes over it."""
    m, n = P.shape[:2]; z0 = P[k - 1][:, 2].copy(); b = 180 * au
    hem = PchipInterpolator([0, 30, 65, 90, 120, 150, 180], [1.469, 1.471, 1.494, 1.512, 1.514, 1.505, 1.500])(b)
    high = np.interp(b, [0, 30, 60, 180], [1.580, 1.590, 1.612, 1.612]); low = np.interp(b, [0, 30, 60, 180], [1.512, 1.525, 1.562, 1.562])      # draws in between these heights
    close = np.interp(b, [0, 60, 120, 150, 180], [0.0050, 0.0042, 0.0045, 0.0085, 0.0085])
    for s_ in np.linspace(0, 1, m - k + 1)[1:]:
        z = z0 + (hem - z0) * s_; a0 = np.where(z < 1.752, face(np.clip(z, 1.5, 1.752)), 0); a = sg * (a0 + (180 - a0) * au); d = np.c_[np.sin(np.radians(a)), -np.cos(np.radians(a)), 0 * a]
        H = S.at(a, S.elev(a, np.maximum(z, 1.575), HC), HC - 0.003); t = smooth01((high - z) / (high - low)); N = NK.at(a, np.clip(z, 1.475, 1.58), 0.031 * (1 - t) + close * t); w = smooth01((1.632 - z) / 0.060)[:, None]
        q = H * (1 - w) + N * w; q[:, 2] = z; fold = 0.0022 * np.sin(np.pi * t) * np.sin(np.radians(a) * 9) * (au > 0.1); P[k] = q + d * fold[:, None]; k += 1


def helmet_mail(pc, T, tuck=False):
    """One sheet of mail over crown, sides and throat that spreads on the shoulders, open for the face and the ears; a pointed steel band holds it at the brow."""
    S, NK = shell('hull'), shell('neck'); ear = (102.0, 1.672)
    n, m = 181, 74; U = np.linspace(-1, 1, n); au = 1 - np.abs(U); sg = np.where(U < 0, -1.0, 1.0)      # au: 0 at the front edge, 1 at the nape
    # rows by height of the middle back: crown, then down the head, then neck and shoulders
    zf = np.r_[np.full(1, 1.0), np.zeros(m - 1)]; V = np.linspace(0, 1, m); P = np.zeros((m, n, 3))
    face = PchipInterpolator([1.500, 1.548, 1.562, 1.585, 1.625, 1.680, 1.722, 1.745, 1.752], [0.0, 0.0, 22, 47, 56, 57, 48, 20, 0.0])      # half opening in degrees at each height
    top = S.at(np.zeros(1), np.radians([90.0]), HC - 0.004)[0]; zz = np.r_[np.linspace(0, 1, 26)[:-1], np.zeros(0)]
    el = np.radians(np.linspace(89.5, -2, 34)); k = 0
    for e in el:
        a0 = 0.0
        for _ in range(4): z = S.at(np.array([a0]), np.array([e]), HC)[0][2]; a0 = 0.5 * a0 + 0.5 * float(np.where(z < 1.752, face(np.clip(z, 1.5, 1.752)), 0))
        a = sg * (a0 + (180 - a0) * au); P[k] = S.at(a, np.full(n, e), HC - 0.003); k += 1
    # below the middle of the head: heights run on, the sheet leaves the skull and hangs
    if tuck: hood_neck(S, NK, P, k, sg, au, face)
    else: hood_cape(S, NK, P, k, sg, au, face)
    Q = P.copy()          # hang smoothly: soften everything but the crown and the face edge
    for _ in range(10): R = Q.copy(); R[1:-1] = (Q[:-2] + Q[2:]) / 2; R[:, 1:-1] = 0.5 * R[:, 1:-1] + 0.25 * (Q[:, :-2] + Q[:, 2:]); w = np.zeros((m, 1, 1)); w[24:] = 0.5; Q = Q * (1 - w) + R * w
    P = Q
    # weights: head above the jaw, sliding over neck to the shoulders
    pts = P.reshape(-1, 3); idx = np.arange(m * n).reshape(m, n); 
    for i in range(m):
        if np.linalg.norm(P[i, 0] - P[i, -1]) < 0.0015: idx[i, -1] = idx[i, 0]
    F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    cen = pts[F].mean(1); ang = np.degrees(np.arctan2(np.abs(cen[:, 0]), -(cen[:, 1] - S.c[1])))
    keep = ~((np.abs(cen[:, 2] - ear[1]) < 0.034) & (np.abs(ang - ear[0]) < 15) & (((cen[:, 2] - ear[1]) / 0.034) ** 2 + ((ang - ear[0]) / 15) ** 2 < 1))          # slits for the ears
    F = F[keep]
    for lp in loops_of(list(F)):      # an even rim round each ear
        q = pts[lp]
        if abs(q[:, 0].mean()) > 0.04 and len(lp) < 160: pts[lp] = gaussian_filter1d(q, 5.0, axis=0, mode='wrap'); hold = np.zeros(len(pts), bool); hold[lp] = True; near = np.linalg.norm(pts - q.mean(0), axis=1) < 0.060; pts = np.where(near[:, None], soft(pts, list(F), 4, 0.5, hold), pts)
    uv_a = np.tile(U * 0.30, (m, 1)); L_ = np.vstack([np.zeros((1, n)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)]); wd = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1); uv_a = U[None] * np.maximum(wd, 0.05)[:, None] / 2; FAB_ = np.stack([uv_a, -np.repeat(L_.mean(1)[:, None], n, 1)], -1).reshape(-1, 2)
    c = Cloth(P=pts, F=list(F), uv=lambda PP, FF: [wrap_(FAB_[f]) for f in FF]); Wt = weights(pts, list(F), 14, lambda x: x.startswith(('head', 'neck', 'clavicle', 'spine_05', 'spine_04', 'upperarm'))); hd = smooth01((pts[:, 2] - 1.545) / 0.05)[:, None]; one = np.zeros(len(BONES)); one[BONES.index('head')] = 1; nk = smooth01((pts[:, 2] - 1.470) / 0.05)[:, None] * (1 - hd); two = np.zeros(len(BONES)); two[BONES.index('neck_02')] = 0.5; two[BONES.index('neck_01')] = 0.5; Wt = Wt * (1 - hd - nk) + one * hd + two * nk
    c.add(pc, 'mail', thick=0.0032, W=Wt, inside=lambda P: P[:, 2] < 9, hem=9)
    fix = c.ob; ring_uv(c.ob, P)
    # leather binding round the face and the ears
    for lp in c.loops:
        q = c.P[lp]
        if q[:, 2].mean() < (1.55 if tuck else 1.45) or len(lp) < 12: continue
        r = tube(pc, gaussian_filter1d(q, 1.2, axis=0, mode='wrap'), c.N[lp], 0.0032, 0.0028, 'leather', None, k=8, closed=True, step=0.005, name='bind'); ride(r, cloth=c)
    # the brow band with its point, and the bowl's cross straps
    bz = PchipInterpolator([0, 14, 40, 70, 100, 140, 180], [1.708, 1.712, 1.722, 1.726, 1.724, 1.716, 1.712]); tz = PchipInterpolator([0, 10, 26, 50, 90, 140, 180], [1.772, 1.766, 1.752, 1.747, 1.744, 1.738, 1.735])
    q = Plate(None, 0, 0, 0, 0, 0, None, 144, 14, center=S.c, pos=lambda U, V: S.at(U * 180, S.elev(U * 180, bz(back_(U * 180)) * (1 - V) + tz(back_(U * 180)) * V, HC + 0.004), HC + 0.0040 + 0.0050 * np.clip(1 - np.abs(U * 180) / 9, 0, 1) ** 1.2)); make_plate(pc, q, 'plate', HEAD_W, th=0.0022, edges='BT'); set_fab(pc.obs[-1]); roll(pc, q, 'BT', HEAD_W, r=0.0024, mat='trim'); p, k_ = q.pick(np.array([-34, 34, -72, 72, 128, -128.0]) / 180, np.full(6, 0.5), 0.0012); rivet(pc, p, k_, HEAD_W, r=0.0046, h=0.003)
    cl = Plate(None, 0, 0, 0, 0, 0, None, 10, 8, center=S.c, pos=lambda U, V: S.at(180 + U * 9, S.elev(180 + U * 9, 1.706 + 0.035 * V, HC + 0.006), HC + 0.0066)); make_plate(pc, cl, 'plate', HEAD_W, th=0.0020, edges='BRTL'); set_fab(pc.obs[-1]); p, k_ = cl.pick(np.array([-0.6, 0.6]), np.full(2, 0.5), 0.0012); rivet(pc, p, k_, HEAD_W, r=0.004, h=0.0026)      # joins the band at the back
    if T >= 3: p, k_ = q.pick(np.zeros(1), np.array([0.52]), 0.003); gem(pc, p[0], k_[0], HEAD_W, r=0.0095 if T == 3 else 0.0115)


SET = {'Chest': (chest1, chest2, chest3, chest4), 'Shoulders': (both(shoulders1), cowl2, both(shoulders3), whole(shoulders4, yoke4)), 'Forearms': (fore1, fore2, fore3, fore4), 'Gloves': (glove,) * 4, 'Legs': (legs1, legs2, legs3, legs4), 'Boots': (boots1, boots2, boots3, boots4)}
TWO = ('Forearms', 'Gloves', 'Boots')
PIECES.update({'Mail' + k: (maker(k, SET), k in TWO) for k in SET})
PIECES['HelmetMail'] = (helmet_mail, False)
PIECES['HelmetHood'] = (lambda pc, T: helmet_mail(pc, T, tuck=True), False)
