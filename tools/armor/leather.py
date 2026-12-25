"""The four leather sets, one per tier: 1 the scout's studded jerkin, 2 layered oxblood, 3 the tooled long coat, 4 white feathers.
Six pieces each: Chest (with shirt sleeves, belt and skirts), Shoulders, Forearms, Gloves, Legs, Boots."""
from wear import *
from armor_mats import _finish

HIP = lambda d: d.startswith(('pelvis', 'thigh', 'spine_01', 'spine_02', 'calf'))
ARM_OR_NECK = lambda d: d.startswith(('upperarm', 'lowerarm', 'clavicle', 'neck', 'hand', 'spine_05'))
TRUNK = lambda d: d.startswith(('spine', 'pelvis', 'clavicle', 'neck'))
TAN, OX, DARK, WHITE = (0.175, 0.084, 0.038), (0.120, 0.034, 0.022), (0.040, 0.026, 0.019), (0.60, 0.555, 0.47)
LEA = {1: TAN, 2: OX, 3: DARK, 4: WHITE}; BLUE = (0.016, 0.030, 0.105)


def feather_mat(T, name='feather'):
    """White leather cut and scored like a feather, gold along the rim."""
    g = G(name); d = M.leather(g, tint=LEA[4], rough=0.50, wear=0.25); u, v = split(g, fab(g)); x = g.m('ABSOLUTE', u); s = g.m('ABSOLUTE', g.sub(g.m('FRACT', g.m('DIVIDE', g.add(v, g.mul(x, 1.5)), 0.0030)), 0.5)); cut = g.step(s, 0.16, 0.02); sh = g.step(x, 0.0016, 0.0024)
    split_ = g.mul(g.step(g.noise(fab(g, 0.01, 60), 1.0, 1, 0.5), 0.66, 0.70), sh); d['h'] = g.sub(d['h'], g.mul(g.mul(cut, sh), 0.32)); d['base'] = g.col(g.mul(g.mul(cut, sh), 0.42), d['base'], (0.20, 0.16, 0.11)); tip = g.step(v, 0.02, 0.16); d['base'] = g.col(g.mul(g.inv(tip), 0.16), d['base'], (0.33, 0.27, 0.19))
    rim = g.step(g.attr('ed'), 0.0022, 0.0018); d = M.layer(g, d, inlay_metal(g, 4), rim); d['h'] = g.add(d['h'], g.mul(rim, 0.25)); return _finish(g, d, bevel=0.0005)


def materials(T):
    from armor_mats import materials as base
    t = LEA[T]; m = {'trim': trim_mat(T, rope=False), 'rivet': trim_mat(T, 'rivet', rope=False), 'cord': trim_mat(T, 'cord', rope=T >= 2), 'gem': M.gem('gem', GLOW[4], 2.2 if T == 4 else 0.0)}
    m['leather'] = hide_mat('leather', t, scuff=[0, 0.42, 0.40, 0.35, 0.10][T], rough=[0, 0.62, 0.46, 0.50, 0.50][T], thread={1: (0.36, 0.28, 0.17), 2: (0.36, 0.20, 0.10), 3: (0.20, 0.12, 0.07), 4: (0.55, 0.38, 0.14)}[T], wear=[0, 0.8, 0.6, 0.6, 0.2][T])
    m['tooled'] = tooled_mat('tooled', t) if T == 3 else m['leather']
    st = {1: tuple(x * 0.6 for x in TAN), 2: tuple(x * 0.6 for x in OX), 3: (0.060, 0.034, 0.022), 4: BLUE}[T]; m['strap'] = hide_mat('strap', st, stitch=False, rough=0.5, wear=0.8 if T < 4 else 0.3); m['boot'] = hide_mat('boot', {1: (0.105, 0.046, 0.022), 2: OX, 3: tuple(x * 1.1 for x in DARK), 4: WHITE}[T], stitch=False, scuff=[0, 0.7, 0.45, 0.4, 0.12][T], rough=0.52)
    m['glove'] = hide_mat('glove', {1: (0.085, 0.040, 0.021), 2: (0.060, 0.020, 0.014), 3: (0.036, 0.022, 0.016), 4: BLUE}[T], stitch=False, rough=0.55, wear=0.5)
    m['shirt'] = {1: lambda: cloth_mat('shirt', (0.55, 0.49, 0.37), 'linen'), 2: lambda: cloth_mat('shirt', (0.040, 0.045, 0.055), 'wool'), 3: lambda: cloth_mat('shirt', (0.085, 0.085, 0.090), 'linen'), 4: lambda: cloth_mat('shirt', (0.020, 0.034, 0.115), 'linen')}[T]()
    m['cloth'] = {1: lambda: cloth_mat('cloth', (0.085, 0.055, 0.028), 'wool'), 2: lambda: cloth_mat('cloth', (0.034, 0.036, 0.042), 'wool'), 3: lambda: cloth_mat('cloth', (0.070, 0.070, 0.076), 'linen'), 4: lambda: cloth_mat('cloth', (0.015, 0.026, 0.088), 'wool')}[T]()
    m['cord2'] = cloth_mat('cord2', (0.42, 0.32, 0.18), 'linen', stitch=False); m['inner'] = leather_mat(1, 'inner', 0.55, 0.75, 0.2); m['sole'] = leather_mat(1, 'sole', 0.45, 0.7, 0.7); m['feather'] = feather_mat(T) if T == 4 else m['leather']
    return m


# ------------------------------------------------------------------ parts
def feather(pc, p, d, n, L, w, W=None, mat='feather', curl=0.10, bend=0.0, nu=8, nv=14, th=0.0018, keep=None, notch=True):
    """One feather from its root p along d, lying on the surface with normal n."""
    p, d, n = np.asarray(p, float), norm(np.asarray(d, float)), np.asarray(n, float); n = norm(n - d * (n @ d)); s = np.cross(d, n)
    def pos(U, V):
        t = 1 - V; wd = w * np.interp(t, [0, 0.10, 0.45, 0.80, 0.93, 1.0], [0.45, 0.72, 1.0, 0.74, 0.34, 0.03]); c = p + d * (t * L)[..., None] + s * (bend * L * t ** 2)[..., None] + n * (curl * L * (t ** 2 * 0.6 - 0.25 * np.sin(np.pi * t)))[..., None]
        return c + s * (U * wd)[..., None] + n * (0.16 * wd * (1 - np.abs(U) ** 1.5))[..., None]
    q = Plate(None, 0, 0, 0, 0, 0, None, nu, nv, center=p - n * 0.2, pos=pos)
    panel(pc, q, mat, W, th=th, inner=mat, edges='BLR', smooth=0, keep=keep)
    c, m = q.pick(np.zeros(10), np.linspace(0.12, 0.99, 10), th / 2); r = tube(pc, c, m, lambda x: 0.0008 + 0.0013 * x, 0.0011, mat, W, k=5, step=0.012, name='shaft')
    if W is None: follow(r, q)
    return q


def trousers(pc, T, top):
    c = Cloth('trousers_slim' if T == 4 else 'trousers_full'); c.cut(lambda p: p[:, 2] > top); c.add(pc, 'cloth', smooth=5, keep=lambda d: d.startswith(('pelvis', 'thigh', 'calf', 'spine_01', 'spine_02')), inside=lambda P: P[:, 2] < 0); return c


def bracer(pc, T, lo=0.215, hi=0.070, mat='leather', off=0.0105, flare=0.007, lace_=True, W=None, trim='strap'):
    S = shell('fore'); W = W or {'lowerarm_l': 0.55, 'lowerarm_twist_01_l': 0.45}
    d = lambda U, V, A, t: flare * smooth01((0.115 - t) / 0.05) ** 1.5 + 0.0015 * ridge(np.minimum(np.abs(A - 20), 360 - np.abs(A - 20)), 40)
    top = {1: lambda u: hi + 0 * u, 2: lambda u: hi + 0 * u, 3: lambda u: hi - 0.012 * np.clip(1 - np.abs(u) * 1.6, 0, 1) ** 0.8, 4: lambda u: hi - 0.030 * np.clip(1 - np.abs(u) * 1.7, 0, 1) ** 1.1}[T]
    q = Plate(S, 20 - 170, 20 + 170, lambda u: lo + 0 * u, top, off, d, 72, 22); panel(pc, q, mat, W, th=0.0034, inner='leather', edge='BRTL', r=0.0018 if T < 4 else 0.0024, trim=trim)
    if lace_:
        tt = np.linspace(lo - 0.014, hi + 0.016, 8); off_ = off + d(0, 0, 200, tt) + 0.002; L, R = S.at(np.full(8, 20 + 160), tt, off_), S.at(np.full(8, 20 - 160), tt, off_); lace(pc, L, R, norm(L + R - 2 * S.mid(tt)), mat='cord2' if T == 1 else 'strap', W=W, tail=0)
    return q, S, W, d


def glove(pc, T, cuff=0.235):
    """A sewn leather glove: skin tight, seams down the back of the hand, a short cuff under the bracer."""
    S = shell('hand'); a, h = HEAD['lowerarm_l'], HEAD['hand_l']; d = norm(h - a); along = (bv - a) @ d
    arm = np.array([x.endswith('_l') and x.startswith(('hand', 'lowerarm', 'wrist', 'index', 'middle', 'ring', 'pinky', 'thumb')) and 'toe' not in x for x in DOM])
    ob, P, N, t = skin_shell('glove', arm & (along > cuff - 0.03), 0.0019); pc.add(ob, 'glove', None)
    for k, x in enumerate(('index', 'middle', 'ring')):      # three points on the back
        j = HEAD[f'{x}_01_l']; n = dorsal(); w = HEAD['hand_l']; q = w + (j - w) * np.linspace(0.32, 0.90, 14)[:, None]; tr = _bvh(); r = []
        for p in q: hit = tr.ray_cast(Vector(p + n * 0.05), Vector(-n), 0.08); r.append(np.array(hit[0]) + np.array(hit[1]) * 0.0024 if hit[0] is not None else p + n * 0.012)
        r = gaussian_filter1d(np.array(r), 1.2, axis=0, mode='nearest'); tube(pc, r, np.repeat(n[None], 14, 0), lambda x: 0.0016 * np.sin(np.pi * np.clip(0.1 + 0.9 * x, 0, 1)) ** 0.5, 0.0012, 'glove', {'hand_l': 1.0}, k=6, step=0.005, name='point')
    F = shell('fore'); an = np.linspace(-180, 180, 41)[:-1]; tt = np.full(40, cuff - 0.022); p = F.at(an, tt, 0.0030); tube(pc, p, norm(p - F.mid(tt)), 0.0022, 0.0018, 'glove', {'lowerarm_twist_01_l': 1.0}, closed=True)


_t = {}
def _bvh():
    if 'b' not in _t: _t['b'] = tree(bv, bt)
    return _t['b']


def tall_boot(pc, T, top, mat='boot', heel=0.0175, bell=0.012, edge=True):
    ob, P, loop, d, s = boot_leather(top, 0.0065, bell); h = HEAD['foot_l']; tb = (HEAD['ball_l'] - h) @ d
    v = np.array([q.co[:] for q in ob.data.vertices]); set_attr(ob, 'ed', np.maximum(top - v[:, 2], 0)); pc.add(ob, mat, None); W = {'foot_l': 1.0}
    cen = loop.mean(0); rows = []
    for z, k in ((-0.0060, 0.985), (-0.0050, 1.0), (0.0055, 1.0), (0.0065, 0.985)): q = cen + (loop - cen) * k; q[:, 2] = z; rows.append(q)
    so = grid_mesh('sole', np.stack(rows), True, True); fix_normals(so); pc.add(so, 'sole', None); co = np.array([q.co[:] for q in so.data.vertices]); wb = smooth01(((co - h) @ d - tb + 0.012) / 0.03); gb, gf = so.vertex_groups.new(name='ball_l'), so.vertex_groups.new(name='foot_l')
    for i, w in enumerate(wb): gb.add([i], float(w), 'REPLACE'); gf.add([i], float(1 - w), 'REPLACE')
    hx = (loop - h) @ d; back = loop[hx < 0.012]; back = back[np.argsort(np.arctan2((back - back.mean(0)) @ s, (back - back.mean(0)) @ d))]; rows = []
    for z, k in ((-heel, 0.94), (-heel + 0.001, 0.965), (-0.0050, 0.99)): q = back.mean(0) + (back - back.mean(0)) * k; q[:, 2] = z; rows.append(q)
    he = grid_mesh('heel', np.stack(rows), True, True); fix_normals(he); pc.add(he, 'sole', W)
    sk = Skin(ob)
    w = cen + (loop - cen) * 0.992; w[:, 2] = 0.0085; w = sk.snap(w, norm((w - cen) * (1, 1, 0)), 0.0004); tube(pc, w, norm((w - cen) * (1, 1, 0)), 0.0017, 0.0017, mat, None, closed=True, step=0.006, name='welt'); ride_on(pc.obs[-1], sk)       # the welt the sole is sewn to
    if edge:
        a = np.linspace(-np.pi, np.pi, 57)[:-1]; c = P[P[:, 2] > top - 0.02].mean(0); u = np.c_[np.sin(a), -np.cos(a), 0 * a]; q = sk.snap(np.c_[c[0] + 0 * a, c[1] + 0 * a, np.full(56, top - 0.004)] + u * 0.05, u, 0.0006); tube(pc, q, u, 0.0024, 0.0024, 'strap' if T < 4 else 'trim', None, closed=True, step=0.007); ride_on(pc.obs[-1], sk)
    return ob, P, d, s, sk


class Skin:
    """The finished leather of a boot, to lay straps, seams and laces on."""
    def __init__(s, ob):
        v = np.zeros(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', v); s.P = v.reshape(-1, 3); ob.data.calc_loop_triangles(); s.t = tree(s.P, [x.vertices[:] for x in ob.data.loop_triangles]); s.k = cKDTree(s.P); s.ob = ob
        s.names = [g.name for g in ob.vertex_groups]; s.w = [[(g.group, g.weight) for g in x.groups] for x in ob.data.vertices]

    def snap(s, Q, n, up):
        """Move points onto the leather, looking in from outside along n."""
        out = []
        for q, m in zip(Q, np.broadcast_to(n, Q.shape)):
            h = s.t.ray_cast(Vector(q + m * 0.06), Vector(-m), 0.14)
            if h[0] is None: h = s.t.find_nearest(Vector(q))
            out.append(np.array(h[0]) + m * up)
        return np.array(out)


def ride_on(ob, sk):
    v = np.zeros(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', v); i = sk.k.query(v.reshape(-1, 3))[1]; ob.vertex_groups.clear(); gs = {}
    for a, b in enumerate(i):
        for g, w in sk.w[b]: q = gs.get(g) or gs.setdefault(g, ob.vertex_groups.new(name=sk.names[g])); q.add([a], w, 'REPLACE')


def ring(sk, z, tilt=0.0, n=48):
    """A level (or tilted) ring round the leg on the leather, with outward directions."""
    a = np.linspace(-np.pi, np.pi, n + 1)[:-1]; u = np.c_[np.sin(a), -np.cos(a), 0 * a]; m = np.abs(sk.P[:, 2] - z) < 0.012; c = (sk.P[m].min(0) + sk.P[m].max(0)) / 2; Q = np.c_[c[0] + 0.05 * u[:, 0], c[1] + 0.05 * u[:, 1], z + tilt * np.cos(a)]; P = sk.snap(Q, u, 0.0008); return gaussian_filter1d(P, 1.2, axis=0, mode='wrap'), u


def boot_strap(pc, sk, z, tilt=0.0, w=0.009, buckle_side=1, mat='strap', off=0.0008, metal='trim'):
    P, u = ring(sk, z, tilt); P = P + u * off; i = len(pc.obs); tube(pc, P, u, w, 0.0019, mat, None, k=12, power=6, closed=True, step=0.007, name='strap')
    if buckle_side: j = 24 + 11 * buckle_side; buckle(pc, P[j] + u[j] * 0.0019, u[j], P[j + 1] - P[j - 1], None, w=w + 0.0035, l=w, mat=metal)
    for ob in pc.obs[i:]: ride_on(ob, sk)


def boot_lace(pc, sk, z0, z1, n, half=0.016, mat='strap'):
    z = np.linspace(z0, z1, n); L, R, N = [], [], []
    for q in z:
        m = np.abs(sk.P[:, 2] - q) < 0.010; f = sk.P[m]; c = (f.min(0) + f.max(0)) / 2; x = c[0]; nn = norm(np.array([0, -1.0, 0.25 if q < 0.13 else 0.0])); pts = sk.snap(np.array([[x - half, c[1] - 0.05, q], [x + half, c[1] - 0.05, q]]), nn, 0.0012); L.append(pts[0]); R.append(pts[1]); N.append(nn)
    i = len(pc.obs); lace(pc, np.array(L), np.array(R), np.array(N), mat=mat, r=0.0017, follow_=lambda o: None, tail=0.035)
    for ob in pc.obs[i:]: ride_on(ob, sk)


def shirt_part(pc, T, hem=1.28, neck=True, body=None):
    """Only what shows of the shirt: sleeves, armholes and the neck."""
    a, h = HEAD['lowerarm_l'], HEAD['hand_l']; d = norm(h - a); m = np.array([1, 1, 1])
    c = Cloth('shirt_full' if T != 4 else 'shirt_slim')
    def keep(p):
        q = p * np.c_[np.sign(p[:, 0]), np.ones(len(p)), np.ones(len(p))]; arm = ((np.abs(p[:, 0]) - 0.132) * 0.85 + (p[:, 2] - 1.36) * 0.22 > 0) & (np.abs(p[:, 0]) > 0.10); fore = (q - a) @ d; return (arm & (fore < 0.100)) | ((p[:, 2] > (1.295 if T == 3 else 1.375)) & (np.abs(p[:, 0]) < 0.24) & neck)
    c.cut(keep); c.tuck([0, .070, .062, .066, .078][T], 0.0060)
    if body: c.under(body)
    c.add(pc, 'shirt', smooth=6, inside=lambda P: P[:, 2] < 0); return c


def vest(pc, T, name='vest', mat='leather', cut=None, thick=0.0042):
    c = Cloth(name)
    if cut: c.cut(cut)
    if T != 3: c.lift_nape(1.500 if T == 1 else 1.492)
    c.clear_legs(); c.add(pc, mat, thick=thick, lining='inner', smooth=14, keep=lambda d: not d.startswith(('upperarm', 'lowerarm'))); return c


# ------------------------------------------------------------------ 1 scout
def chest1(pc, T):
    half = 0.0065
    c = vest(pc, 1, 'jerkin', cut=lambda p: ~((np.abs(p[:, 0]) < half) & (p[:, 1] < -0.02) & ((p[:, 2] > 1.10) | (p[:, 2] < 0.915))))
    edging(pc, c, lambda P: True, 'roll', r=0.0022, mat='leather'); shirt_part(pc, 1, body=c)
    f = c.P[(np.abs(c.P[:, 0]) < 0.03) & (c.P[:, 1] < 0)]; y = lambda z: np.array([f[np.argsort(np.abs(f[:, 2] - q))[:6], 1].mean() for q in z])
    for zs in (np.linspace(1.395, 1.13, 7), np.linspace(0.905, 0.835, 3)):
        L = np.c_[np.full(len(zs), -0.018), y(zs) - 0.002, zs]; R = L * (-1, 1, 1); lace(pc, L, R, np.tile([0, -1.0, 0.0], (len(zs), 1)), mat='cord2', r=0.0021, follow_=lambda o: ride(o, cloth=c), tail=0.05 if zs[0] < 1 else 0.0)
    # iron studs in rows along hem, front edges and armholes
    pts = []; t = cKDTree(c.P)
    for z in (0.792,):
        a = np.linspace(-172, 172, 34); pts += list(torso_at(a, np.full(34, z), 0.04, 0.03))
    for z in np.linspace(0.83, 1.36, 13): pts += [np.array([s * (0.040 + 0.02 * smooth01((z - 1.1) / 0.2)), -0.2, z]) for s in (-1, 1)]
    for x in np.linspace(0.05, 0.14, 4): pts += [np.array([s * x, -0.2, 1.405 - 0.25 * x]) for s in (-1, 1)]
    b = tree(c.P, c.tris()); p_, n_ = [], []
    for q in pts:
        o = np.array([0, -0.024, q[2]]); d = norm(o - q) if abs(q[1] + 0.2) > 1e-6 else np.array([0, 1.0, 0]); h = b.ray_cast(Vector(q - d * 0.05), Vector(d), 0.4)
        if h[0] is not None: p_.append(np.array(h[0])); n_.append(-d)
    ob = rivet(pc, np.array(p_), np.array(n_), None, r=0.0042, h=0.0026); ride(ob, cloth=c)
    collar(pc, c, 'leather', h=0.022, gap=14, neck_off=0.012)
    belt(pc, 1.015, 0.0225, w=0.017, cloth=c); pouch(pc, 58, 0.965, 0.024)


def pouch(pc, a, z, off, w=0.040, h=0.075, deep=0.024, mat='leather'):
    P = torso_at(np.array([a]), np.array([z]), off)[0]; n = norm((P - (0, -0.024, 0)) * (1, 1, 0)); s = np.cross((0, 0, 1.0), n); up = np.array([0, 0, 1.0]); i = len(pc.obs)
    def body(U, V): e = (1 - np.abs(U) ** 5) * (1 - np.abs(2 * V - 1) ** 6); return P + s * (U * w * (1 - 0.06 * V))[..., None] + up * ((V - 1) * h)[..., None] + n * (deep * np.maximum(e, 0) ** 0.35 * (1 - 0.15 * V))[..., None]
    q = Plate(None, 0, 0, 0, 0, 0, None, 20, 16, center=P - n, pos=body); make_plate(pc, q, mat, None, edges='', gz=0)
    def flap(U, V): t = 1 - V; e = (1 - np.abs(U) ** 5); return P + s * (U * w * 1.05)[..., None] + up * (0.004 - t * h * (0.52 + 0.16 * (1 - U ** 2)))[..., None] + n * (deep * np.clip(np.minimum(1, t * 5 + 0.05) * e + 0.02, 0, 1) ** 0.4 + 0.004)[..., None]
    q = Plate(None, 0, 0, 0, 0, 0, None, 20, 12, center=P - n, pos=flap); make_plate(pc, q, mat, None, edges='BLR', gz=0); p, m = q.pick(np.zeros(1), np.array([0.13]), 0.001); rivet(pc, p, m, None, r=0.0060, h=0.0040, mat='trim', segs=16)
    for u in (-0.55, 0.55):      # two loops up over the belt
        t = np.linspace(-0.014, 1.014 - z, 14); ang = np.full(14, a + np.degrees(u * w / 0.155)); p = torso_at(ang, z + t, np.where(t < 0.004, off + 0.0165, 0.0395)); p[-1] = torso_at(ang[:1], np.array([1.016]), 0.024)[0]; p = np.vstack([p[:-1], gaussian_filter1d(p, 0.8, axis=0, mode='nearest')[-1:]]); n_ = norm((p - (0, -0.024, 0)) * (1, 1, 0)); tube(pc, p, n_, 0.0066, 0.0016, 'strap', None, k=10, power=6, step=0.006, name='strap')
    for ob in pc.obs[i:]: ride(ob, keep=lambda d: d.startswith(('pelvis', 'spine_01', 'spine_02')))


_sk = {}
def shoulder_share(P):
    """How much of the upper arm's movement a point on the shoulder takes: a steady rise from collar to arm, so overlapping layers stay together."""
    if not _sk: S = shell('shoulder'); A, t = np.meshgrid(np.linspace(-120, 120, 49), np.linspace(0.0, 0.26, 66)); _sk['t'] = t.ravel(); _sk['k'] = cKDTree(S.at(A.ravel(), t.ravel(), 0.026))
    d, i = _sk['k'].query(P, k=4); return smooth01((_sk['t'][i].mean(-1) - 0.020) / 0.175)


def shoulder_weights(P):
    w = shoulder_share(P); W = np.zeros((len(P), len(BONES)), np.float32); W[:, BONES.index('clavicle_l')] = 1 - w; W[:, BONES.index('upperarm_l')] = w; return W


def cap(pc, T, layers, mat='leather', trim='strap', disp=None, r=0.0022):
    """Leather shoulder made of overlapping layers: (inner edge, outer edge, half width, offset, point) along the shoulder."""
    S = shell('shoulder')
    for i, (t0, t1, wd, o, pt) in enumerate(layers):
        w = np.clip((t1 - 0.10) / 0.10, 0.30, 1.0); B_ = {'clavicle_l': 1 - w, 'upperarm_l': w}
        q = Plate(S, lambda v, wd=wd: -wd * (0.72 + 0.28 * smooth01((1 - v) / 0.7)), lambda v, wd=wd: wd * 0.95 * (0.72 + 0.28 * smooth01((1 - v) / 0.7)), lambda u: t1 + pt * (1 - np.abs(u) ** 1.5) - 0.012 * np.abs(u) ** 4, lambda u: t0 + 0.012 * np.abs(u) ** 3, o, lambda U, V, A, t: 0.0050 * (1 - V) ** 2 + 0.003 * bump(t - 0.10, 0.05) + (disp(U, V, A, t) if disp else 0), 56, 18)
        i0 = len(pc.obs); panel(pc, q, mat, B_, th=0.0040, inner='inner', edge='BRTL', r=r, trim=trim); q.W = shoulder_weights(q.P.reshape(-1, 3)); [follow(o, q) for o in pc.obs[i0:]]; yield q, B_


def shoulders1(pc, T):
    for i, (q, B_) in enumerate(cap(pc, 1, [(0.115, 0.196, 84, 0.0235, 0.004), (0.046, 0.138, 92, 0.0275, 0.004)], r=0.0018, trim='leather')): on_panel(pc, q, np.linspace(-0.82, 0.82, 6), np.full(6, 0.17), r=0.0040)


def fixw(ob, W):
    ob.vertex_groups.clear()
    for b, w in W.items(): ob.vertex_groups.new(name=b).add(range(len(ob.data.vertices)), float(w), 'REPLACE')


def fore1(pc, T):
    q, S, W, d = bracer(pc, 1); on_panel(pc, q, np.r_[np.linspace(-0.42, 0.42, 6), np.linspace(-0.42, 0.42, 6)], np.r_[np.full(6, 0.08), np.full(6, 0.92)], r=0.0034); fixw(pc.obs[-1], W)


def legs1(pc, T): c = trousers(pc, 1, 0.418); i = len(pc.obs); cuff_turn(pc, c, 0.422, 0.062, 'cloth'); pc.obs += [mirror(o) for o in pc.obs[i:]]


def cuff_turn(pc, c, z, h, mat):
    """The trouser leg turned up over the boot."""
    K = shell('calf'); t = HEAD['calf_l'][2] - z
    pl = Plate(K, -180, 180, lambda u: t + h + 0 * u, lambda u: t + 0 * u, lambda U, V: 0.0215 + 0.0035 * np.sin(np.pi * V) + 0.0016 * np.sin(U * 17 + 2 * np.sin(5 * V)) , None, 72, 10); panel(pc, pl, mat, {'calf_l': 1.0}, th=0.0050, inner=mat, edge='BT', r=0.0034, trim=mat)


def boots1(pc, T):
    ob, P, d, s, sk = tall_boot(pc, 1, 0.385, bell=0.006); boot_lace(pc, sk, 0.355, 0.115, 8, mat='cord2'); seam_ring(pc, sk)


def seam_ring(pc, sk, z=0.088, tilt=-0.030):
    """The seam where shaft and foot meet."""
    P, u = ring(sk, z, tilt); tube(pc, P, u, 0.0026, 0.0010, 'boot', None, k=8, closed=True, step=0.007, name='seam'); ride_on(pc.obs[-1], sk)


# ------------------------------------------------------------------ 2 oxblood
def chest2(pc, T):
    c = vest(pc, 2, 'vest'); shirt_part(pc, 2, neck=False, body=c); edging(pc, c, lambda P: P[:, 2].mean() > 1.0, 'roll', r=0.0028, mat='strap')
    collar(pc, c, 'leather', h=0.044, gap=16, neck_off=0.012, r=0.0026)
    # three wide bands across chest and waist, each lapping over the next
    low = lambda z, k: (lambda u: z - k * np.clip(1 - np.abs(u) * 1.1, 0, 1) ** 1.3)
    for i, (z0, z1, o, k, wd) in enumerate(((1.018, 1.110, 0.0215, 0.010, 118), (1.085, 1.195, 0.0250, 0.018, 116), (1.165, 1.335, 0.0285, 0.030, 98))):
        q = onbody(lambda v, wd=wd, i=i: -(wd - (34 * smooth01(v) if i == 2 else 0)), lambda v, wd=wd, i=i: wd - (34 * smooth01(v) if i == 2 else 0), low(z0, k), (lambda u: z1 - 0.030 * (1 - np.abs(u) ** 1.6)) if i == 2 else (lambda u: z1 + 0 * u), o, 96, 20, disp=lambda U, V, A, Z: 0.0035 * (1 - V) ** 2 - 0.0030 * V)
        panel(pc, q, 'leather', None, th=0.0042, edge='BRL' if i < 2 else 'BRTL', r=0.0022, trim='strap', smooth=20, keep=TRUNK); on_panel(pc, q, np.r_[-0.93, 0.93], np.full(2, 0.30), r=0.0052, mat='trim')
    # back: one plate and side laces
    q = onbody(126, 234, lambda u: 1.018 + 0 * u, lambda u: 1.36 - 0.02 * (1 - u * u), 0.0215, 60, 26); panel(pc, q, 'leather', None, th=0.0040, edge='BRTL', r=0.0022, trim='strap', smooth=20, keep=TRUNK)
    for sg in (-1, 1):
        zs = np.linspace(1.185, 1.035, 6); L, R = torso_at(np.full(6, 114.0 * sg), zs, 0.030), torso_at(np.full(6, 130.0 * sg), zs, 0.0265); lace(pc, L, R, norm((L + R) / 2 * (1, 1, 0) - (0, -0.024, 0)), mat='strap', follow_=lambda o: ride(o, keep=TRUNK), tail=0.04)
    belt(pc, 0.992, 0.0300, w=0.022, big=1.25)
    # skirts: long front and back panels, layered hip plates between them
    for a0, a1, z0, o in ((-33, 33, 0.690, 0.0270), (142, 218, 0.560, 0.0255)):
        q = onbody(lambda v, a=a0, m=(a0 + a1) / 2: m + (a - m) * (1 + 0.12 * (1 - v)), lambda v, a=a1, m=(a0 + a1) / 2: m + (a - m) * (1 + 0.12 * (1 - v)), z0, 0.990, o, 36, 34, flare=0.020, disp=lambda U, V, A, Z: 0.003 * np.sin(U * 5.0) * (1 - V)); panel(pc, q, 'leather', None, th=0.0040, edge='BRL', r=0.0024, trim='strap', smooth=40, keep=HIP); on_panel(pc, q, [-0.86, 0.86], [0.045, 0.045], r=0.0062, mat='trim')
    for sg in (-1, 1):
        for i, (z0, z1) in enumerate(((0.760, 0.880), (0.820, 0.940), (0.880, 0.990))):
            q = onbody(sg * 30, sg * 142, lambda u: z0 + 0.012 * np.abs(u) ** 2, z1, 0.0215 + 0.0040 * i, 48, 12, flare=0.026, disp=lambda U, V, A, Z: 0.004 * (1 - V) ** 2); panel(pc, q, 'leather', None, th=0.0040, edge='BRL', r=0.0022, trim='strap', smooth=26, keep=HIP); on_panel(pc, q, np.linspace(-0.88, 0.88, 5), np.full(5, 0.14), r=0.0042, mat='trim')


def shoulders2(pc, T):
    for q, B_ in cap(pc, 2, [(0.170, 0.232, 80, 0.0200, 0.006), (0.140, 0.202, 86, 0.0225, 0.006), (0.108, 0.172, 92, 0.0250, 0.006), (0.036, 0.140, 100, 0.0285, 0.008)], trim='strap', r=0.0024): on_panel(pc, q, [-0.86, 0.86], [0.24, 0.24], r=0.0046, mat='trim')


def fore2(pc, T):
    q, S, W, d = bracer(pc, 2, hi=0.062); q2 = Plate(S, 20 - 78, 20 + 78, lambda u: 0.200 + 0 * u, lambda u: 0.082 + 0 * u, 0.0145, lambda U, V, A, t: d(U, V, A, t), 40, 16); panel(pc, q2, 'leather', W, th=0.0036, edge='BRTL', r=0.0020, trim='strap')
    for t in (0.100, 0.180): a = np.linspace(-150, 190, 40); tt = np.full(40, t); P = S.at(a, tt, 0.0170 + d(0, 0, 20, t)); strap(pc, P, norm(P - S.mid(tt)), W, w=0.0085, buckle_at=0.72)


def legs2(pc, T): trousers(pc, 2, 0.405)


def boots2(pc, T):
    ob, P, d, s, sk = tall_boot(pc, 2, 0.445); boot_lace(pc, sk, 0.418, 0.125, 10); seam_ring(pc, sk); boot_strap(pc, sk, 0.432, w=0.011); boot_strap(pc, sk, 0.098, tilt=-0.020, w=0.009)


# ------------------------------------------------------------------ 3 tooled long coat
def chest3(pc, T):
    c = vest(pc, 3, 'vest', 'tooled', cut=lambda p: ~((p[:, 1] < 0) & (p[:, 2] > 1.335 + 1.15 * np.abs(p[:, 0]))))
    c0 = shirt_part(pc, 3, body=c); collar(pc, c0, 'shirt', h=0.022, gap=9, neck_off=0.007, r=0.0016)
    edging(pc, c, lambda P: P[:, 2].mean() > 1.0, 'roll', r=0.0028, mat='strap')
    # the closing edge with its buttons
    z = np.linspace(0.965, 1.322, 30); b = tree(c.P, c.tris()); y = []
    for q in z: h = b.ray_cast(Vector((0.004, -0.4, q)), Vector((0, 1, 0)), 0.6); y.append(h[0].y if h[0] is not None else np.nan)
    y = np.array(y); g = ~np.isnan(y); y = gaussian_filter1d(np.interp(z, z[g], y[g]), 2, mode='nearest'); q = np.c_[np.full(30, 0.004), y - 0.0008, z]; nn = np.repeat([[0, -1.0, 0]], 30, 0); ob = tube(pc, q, nn, 0.0145, 0.0022, 'leather', None, k=12, power=6, step=0.008, flat_ends=True, name='placket'); ride(ob, cloth=c)
    zb = np.array([1.300, 1.245, 1.190, 1.135, 1.080]); yb = np.interp(zb, z, y) - 0.0030; ob = rivet(pc, np.c_[np.full(5, 0.004), yb, zb], np.repeat([[0, -1.0, 0]], 5, 0), None, r=0.0078, h=0.0056, mat='trim', segs=18); ride(ob, cloth=c)
    # seams that shape the body
    for sg in (-1, 1):
        zz = np.linspace(0.985, 1.36, 34); a = sg * np.interp(zz, [0.98, 1.10, 1.25, 1.36], [34, 40, 46, 62]); p = torso_at(a, zz, 0.018); p = np.array([np.array(b.find_nearest(Vector(x))[0]) for x in p]); n = norm((p - (0, -0.024, 0)) * (1, 1, 0)); ob = tube(pc, p + n * 0.0006, n, 0.0022, 0.0014, 'strap', None, k=8, step=0.008, name='seam'); ride(ob, cloth=c)
    # tails: two in front, two at the sides and back
    for sg in (-1, 1):
        for a0, a1, z0, o, sk_ in ((3, 58, 0.660, 0.0235, 0.10), (52, 178, 0.545, 0.0200, 0.02)):
            q = onbody(lambda v, a=a0: sg * (a + (9 * (1 - v) if a < 10 else 0)), lambda v, a=a1: sg * a, lambda u: z0 + (0.03 * np.clip(-u * 1, 0, 1) ** 2 if a0 < 10 else 0.05 * np.clip(-u, 0, 1)), 1.000, o, 60 if a0 > 10 else 34, 44, flare=0.036, disp=lambda U, V, A, Z: 0.0065 * np.sin(np.radians(A) * 6.5 + 0.6) * (1 - V) ** 1.4)
            panel(pc, q, 'tooled', None, th=0.0040, edge='BRL', r=0.0024, trim='strap', smooth=40, keep=HIP); on_panel(pc, q, [-0.88, 0.88], [0.04, 0.04], r=0.0050, mat='trim')
    belt(pc, 0.998, 0.0265, w=0.015, tongue=False)
    # strap across the chest, from her right shoulder to the left hip, round the back
    t = np.linspace(0, 1, 80); a = 180 - 360 * t; zz = 1.225 - 0.0 * t; p0 = np.array([-0.105, -0.02, 1.47]); al = np.radians(np.linspace(0, 360, 81)[:-1]); nrm = norm(np.array([0.62, 0.0, 0.78])); e1 = norm(np.cross(nrm, (0, 1.0, 0))); e2 = np.array([0, 1.0, 0]); cen = np.array([0.010, -0.018, 1.250])
    pts, nns = [], []
    for x in al:
        dd = e1 * np.cos(x) + e2 * np.sin(x); h = b.ray_cast(Vector(cen + dd * 0.5), Vector(-dd), 0.5); pts.append(np.array(h[0]) if h[0] is not None else np.full(3, np.nan)); nns.append(dd)
    pts, nns = np.array(pts), np.array(nns); g = ~np.isnan(pts[:, 0]); i = np.arange(80); pts = np.stack([np.interp(i, np.r_[i[g] - 80, i[g], i[g] + 80], np.tile(pts[g, k], 3)) for k in range(3)], -1); r_ = np.einsum('ij,ij->i', pts - cen, nns); from scipy.ndimage import maximum_filter1d as mx; r_ = gaussian_filter1d(mx(r_, 3, mode='wrap'), 1.5, mode='wrap') + 0.0040; pts = cen + nns * r_[:, None]
    ob = tube(pc, pts, nns, 0.0145, 0.0021, 'strap', None, k=12, power=6, closed=True, step=0.008, name='strap'); ride(ob, cloth=c); k = int(np.argmin(np.abs(pts[:, 2] - 1.285) + 9 * (pts[:, 1] > -0.05) + 5 * (pts[:, 0] > 0.03))); i0 = len(pc.obs); buckle(pc, pts[k] + nns[k] * 0.002, nns[k], pts[(k + 1) % 80] - pts[k - 1], None, w=0.0195, l=0.0165, r=0.0026); [ride(o, cloth=c) for o in pc.obs[i0:]]


def shoulders3(pc, T):
    for q, B_ in cap(pc, 3, [(0.120, 0.215, 92, 0.0235, 0.016), (0.034, 0.155, 104, 0.0285, 0.016)], mat='tooled', trim='strap', r=0.0026, disp=lambda U, V, A, t: 0.004 * ridge(A, 40, 1.3) + 0.004 * (1 - V) ** 3): on_panel(pc, q, [-0.84, 0.84], [0.14, 0.14], r=0.0050, mat='trim')


def fore3(pc, T):
    q, S, W, d = bracer(pc, 3, hi=0.066, mat='tooled')
    for t in (0.092, 0.196): a = np.linspace(-148, 188, 40); tt = np.full(40, t); P = S.at(a, tt, 0.0135 + d(0, 0, 20, t)); strap(pc, P, norm(P - S.mid(tt)), W, w=0.0070, buckle_at=0.72)


def legs3(pc, T): trousers(pc, 3, 0.405)


def boots3(pc, T):
    ob, P, d, s, sk = tall_boot(pc, 3, 0.450); seam_ring(pc, sk); boot_strap(pc, sk, 0.405, w=0.009); boot_strap(pc, sk, 0.100, tilt=-0.022, w=0.010); m = ring(sk, 0.25)
    z = np.linspace(0.115, 0.438, 26)            # seam up the outer side
    q = np.array([ring(sk, k)[0][36] for k in z]); n = np.repeat([[1.0, 0, 0]], 26, 0); tube(pc, q, n, 0.0022, 0.0012, 'boot', None, k=8, step=0.008, name='seam'); ride_on(pc.obs[-1], sk)


# ------------------------------------------------------------------ 4 white feathers
def chest4(pc, T):
    c = vest(pc, 4, 'vest'); shirt_part(pc, 4, neck=False, body=c); edging(pc, c, lambda P: P[:, 2].mean() > 1.0, 'roll', r=0.0030, mat='trim'); b = tree(c.P, c.tris())
    q = collar(pc, c, 'leather', h=0.050, gap=17, neck_off=0.013, r=0.0028, trim='trim')
    def on(a, z, up=0.0):
        p = torso_at(a, z, 0.05); o = np.c_[0 * a, 0 * a - 0.024, z]; d = norm(o - p); r = []
        for x, y in zip(p, d): h = b.ray_cast(Vector(x), Vector(y), 0.2); r.append(np.array(h[0]) if h[0] is not None else x + y * 0.03)
        r = gaussian_filter1d(np.array(r), 1.5, axis=0, mode='nearest'); return r - d * up, -d
    # long feathers laid down over the chest from both shoulders, meeting in a point
    for sg in (-1, 1):
        for a0, z0, a1, z1, w, up in ((78, 1.250, 24, 1.080, 0.030, 0.0035), (66, 1.315, 13, 1.130, 0.033, 0.0060), (48, 1.375, 3, 1.190, 0.034, 0.0085)):
            t = np.linspace(0, 1, 26); ax, n = on(sg * (a0 + (a1 - a0) * t ** 0.9), z0 + (z1 - z0) * t, up); T_ = norm(np.gradient(ax, axis=0)); s_ = np.cross(T_, n)
            def pos(U, V):
                k = (1 - V) * 25; f = lambda X: np.stack([np.interp(k, np.arange(26), X[:, m]) for m in range(3)], -1); wd = w * np.interp(1 - V, [0, 0.12, 0.5, 0.82, 0.94, 1], [0.40, 0.75, 1.0, 0.72, 0.36, 0.03]); return f(ax) + f(s_) * (U * wd)[..., None] + f(n) * (0.10 * wd * (1 - np.abs(U) ** 1.6) - 0.10 * wd * np.abs(U) ** 2)[..., None]
            p = Plate(None, 0, 0, 0, 0, 0, None, 12, 30, center=(0, 0.05, 1.2), pos=pos); panel(pc, p, 'feather', None, th=0.0022, inner='feather', edges='BLR', smooth=20, keep=TRUNK); cc, m = p.pick(np.zeros(20), np.linspace(0.10, 0.98, 20), 0.0012); r = tube(pc, cc, m, lambda x: 0.0010 + 0.0018 * x, 0.0014, 'trim', None, k=6, step=0.010, name='shaft'); follow(r, p)
    p = on(np.zeros(2), np.array([1.432, 1.432]))[0][0]; h = b.ray_cast(Vector((0, -0.4, 1.408)), Vector((0, 1, 0)), 0.6); i0 = len(pc.obs); gem(pc, np.array(h[0]) + (0, -0.004, 0), (0, -1, 0.35), {'spine_05': 1.0}, r=0.0125, tall=1.35); 
    for sg in (-1, 1):
        t = np.linspace(0, 1, 16); ax, n = on(sg * (8 + 34 * t), 1.408 + 0.026 * t, 0.0010); o = tube(pc, ax, n, lambda x: 0.0052 * (1 - 0.8 * x), 0.0024, 'trim', None, k=8, step=0.006, name='sweep'); ride(o, cloth=c)
    belt(pc, 1.000, 0.0275, w=0.021, big=1.15, tongue=False)
    # skirt: rows of feathers, longest underneath, open in front and at the sides
    rows = [(0.965, 0.40, 0.034, 0.0200, np.r_[np.linspace(46, 176, 8)]), (0.975, 0.30, 0.033, 0.0230, np.r_[np.linspace(38, 172, 8)]), (0.985, 0.205, 0.032, 0.0260, np.r_[np.linspace(34, 176, 9)])]
    for z, L, w, o, A in rows:
        for a in A:
            for sg in (-1, 1):
                p, q_ = torso_at(np.array([sg * a]), np.array([z]), o)[0], torso_at(np.array([sg * a * 1.02]), np.array([z - L]), o + 0.004, 0.030)[0]; n = norm((p - (0, -0.024, 0)) * (1, 1, 0)); feather_on(pc, sg * a, z, L, w, o)
    for a, L, o in ((-13, 0.26, 0.0215), (13, 0.26, 0.0215), (0, 0.32, 0.0190), (-7, 0.17, 0.0250), (7, 0.17, 0.0250)): feather_on(pc, a, 0.985, L, 0.032, o)
    for sg in (-1, 1): feather_on(pc, sg * 27, 0.985, 0.24, 0.032, 0.0235)
    q = onbody(-15, 15, lambda u: 0.80 + 0.075 * np.abs(u), 0.990, 0.0290, 16, 18, flare=0.02); panel(pc, q, 'leather', None, th=0.0034, edge='BRL', r=0.0024, trim='trim', smooth=30, keep=HIP)


def feather_on(pc, a, z, L, w, o):
    """A feather of the skirt, following the bell of the hips."""
    zz = z - L * np.linspace(0, 1, 24); ax = torso_at(np.full(24, float(a)), zz, o + 0.012 * np.linspace(0, 1, 24) ** 2, 0.030); n = norm((ax - (0, -0.024, 0)) * (1, 1, 0)); s_ = norm(np.cross(np.gradient(ax, axis=0), n))
    def pos(U, V):
        k = (1 - V) * 23; f = lambda X: np.stack([np.interp(k, np.arange(24), X[:, m]) for m in range(3)], -1); wd = w * np.interp(1 - V, [0, 0.10, 0.5, 0.82, 0.94, 1], [0.62, 0.80, 1.0, 0.70, 0.34, 0.03]); return f(ax) + f(s_) * (U * wd)[..., None] + f(n) * (0.13 * wd * (1 - np.abs(U) ** 1.5) - 0.10 * wd * U ** 2)[..., None]
    p = Plate(None, 0, 0, 0, 0, 0, None, 8, 16, center=(0, -0.024, z), pos=pos); panel(pc, p, 'feather', None, th=0.0020, inner='feather', edges='BLR', smooth=30, keep=HIP); c, m = p.pick(np.zeros(10), np.linspace(0.08, 0.98, 10), 0.0010); follow(tube(pc, c, m, lambda x: 0.0009 + 0.0014 * x, 0.0012, 'feather', None, k=5, step=0.02, name='shaft'), p)


def shoulders4(pc, T):
    S = shell('shoulder'); B0 = {'clavicle_l': 0.62, 'upperarm_l': 0.38}
    q = Plate(S, lambda v: -84 + 10 * v, lambda v: 84 - 10 * v, lambda u: 0.150 + 0.014 * (1 - u * u), lambda u: 0.040 + 0.016 * u * u, 0.0230, None, 56, 20); panel(pc, q, 'leather', B0, th=0.0034, edge='BRTL', r=0.0022, trim='trim')
    # feathers in four rows, from the arm up to the collar bone; the upper ones stand off like a folded wing
    for i, (t0, L, w, o, rise, n) in enumerate(((0.120, 0.135, 0.022, 0.0250, 0.02, 9), (0.098, 0.130, 0.022, 0.0285, 0.10, 9), (0.076, 0.120, 0.021, 0.0320, 0.20, 8), (0.056, 0.105, 0.019, 0.0355, 0.32, 7))):
        w_ = float(smooth01((t0 + 0.02) / 0.175)); W = {'clavicle_l': 1 - w_, 'upperarm_l': w_}
        for k, a in enumerate(np.linspace(-80 + 6 * i, 72 - 6 * i, n)):
            p = S.at(np.array([a]), np.array([t0]), o)[0]; m = norm(p - S.mid(np.array([t0]))[0]); p2 = S.at(np.array([a * 1.05]), np.array([t0 + 0.06]), o)[0]; d = norm(p2 - p) + m * rise * (0.4 + 0.6 * np.cos(np.radians(a))) + np.array([0, 0.22 * (0.3 + 0.7 * smooth01((40 - a) / 80)), 0]); feather(pc, p, d, m, L * (0.86 + 0.14 * np.cos(np.radians(a * 1.1))), w, W, curl=0.05)
    A = np.linspace(-76, 70, 40); tt = 0.050 + 0.012 * (A / 80) ** 2; P = S.at(A, tt, 0.0375); n = norm(P - S.mid(tt)); tube(pc, P, n, 0.0085, 0.0040, 'trim', B0, k=10, power=2.4, step=0.007, name='wingbone')
    p = S.at(np.array([52.0]), np.array([0.055]), 0.041)[0]; rivet(pc, p, p - S.mid(np.array([0.055]))[0], B0, r=0.0150, h=0.0110, mat='trim', segs=20)


def fore4(pc, T):
    q, S, W, d = bracer(pc, 4, hi=0.078, trim='trim', lace_=True)
    for a, sg in ((20, 0), (-2, -1), (42, 1)):
        t = np.linspace(0, 1, 18); A = a + sg * 16 * t; tt = 0.196 - (0.100 if sg == 0 else 0.080) * t; P = S.at(A, tt, 0.0135 + d(0, 0, 20, tt)); tube(pc, P, norm(P - S.mid(tt)), lambda x: 0.0026 * np.sin(np.pi * np.clip(0.08 + 0.92 * x, 0, 1)) + 0.0004, 0.0018, 'trim', W, k=8, step=0.006)


def legs4(pc, T): trousers(pc, 4, 0.405)


def boots4(pc, T):
    ob, P, d, s, sk = tall_boot(pc, 4, 0.445, edge=False, heel=0.024); seam_ring(pc, sk)
    a = np.linspace(-np.pi, np.pi, 57)[:-1]; up = 0.044 * np.clip(1 - np.abs(a) / 0.85, 0, 1) ** 1.2; C = shell('calf'); zt = 0.440
    pl = Plate(C, -180, 180, lambda u: 0.499 - 0.395 + 0.030 * np.clip(1 - np.abs(u) * 3.4, 0, 1) + 0 * u, lambda u: 0.499 - zt - 0.040 * np.clip(1 - np.abs(u) * 3.4, 0, 1) ** 1.1, 0.0205, lambda U, V, A, t: 0.003 * V, 72, 12); panel(pc, pl, 'leather', {'calf_l': 1.0}, th=0.0034, edge='BT', r=0.0028, trim='trim')
    P_, u = ring(sk, 0.150, 0.0); z = np.abs(np.arctan2(u[:, 0], -u[:, 1])); q = np.array([ring(sk, 0.120 + 0.075 * max(0, 1 - k / 1.1) ** 1.2)[0][i] for i, k in enumerate(z)]); tube(pc, q, u, 0.0024, 0.0020, 'trim', None, closed=True, step=0.006); ride_on(pc.obs[-1], sk)


SET = {'Chest': (chest1, chest2, chest3, chest4), 'Shoulders': (shoulders1, shoulders2, shoulders3, shoulders4), 'Forearms': (fore1, fore2, fore3, fore4), 'Gloves': (glove,) * 4, 'Legs': (legs1, legs2, legs3, legs4), 'Boots': (boots1, boots2, boots3, boots4)}
TWO = ('Shoulders', 'Forearms', 'Gloves', 'Boots')


def maker(kind, sets):
    def f(pc, T):
        sets[kind][T - 1](pc, T)
        for ob in pc.obs: set_fab(ob)
    return f


PIECES.update({'Leather' + k: (maker(k, SET), k in TWO) for k in SET})
