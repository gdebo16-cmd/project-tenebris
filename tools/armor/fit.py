"""Fitting plates to Umbria: body distance fields, plates, rolled edges, straps, buckles.

A Shell is an axis curve inside the body plus the body's distance from it in every
direction, made convex and smooth (sheet metal never copies muscles). A plate is a patch of a
Shell: angle a (degrees, 0 = outside/front) across, t (metres along the axis) up or down.
Angles and lengths go in, world positions in metres come out.
"""
import os
import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d, map_coordinates
from scipy.spatial import ConvexHull
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from lib import new_obj, set_attr, set_mat, fix_normals, D

B = np.load(os.environ.get('BODY', 'body.npz'))
BONES = [str(x) for x in B['bones']]
BI = {n: i for i, n in enumerate(BONES)}
HEAD = {n: B['rest'][i][:3, 3] for n, i in BI.items()}
bv, bt, bj, bw = B['body_v'], B['body_t'], B['body_j'], B['body_w']
fv, ft = B['face_v'], B['face_t']
DOM = np.array(BONES)[bj[np.arange(len(bv)), bw.argmax(1)]]


def tree(v, t):
    return BVHTree.FromPolygons([tuple(x) for x in v], [tuple(int(k) for k in f) for f in t])


def body_part(keep):
    """Triangles of the body whose main bone passes keep(name)."""
    ok = np.array([keep(d) for d in DOM])
    return bt[ok[bt].all(1)]


def norm(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


class Shell:
    NA = 144

    def __init__(s, path, ts, out, bvh, clip=(0.02, 0.2), hull=True, sm=(0.012, 7.0), grow=0.0, far=False, outer=None):
        """path: axis points, ts: their t values, out: direction of angle 0."""
        s.ts = np.asarray(ts, float); s.p = np.asarray(path, float)
        T = norm(np.gradient(s.p, s.ts, axis=0))
        o = np.asarray(out, float); o = o if o.ndim == 2 else np.repeat(o[None], len(T), 0)
        s.T = T; s.O = norm(o - T * (o * T).sum(1, keepdims=True)); s.S = np.cross(T, s.O)
        if outer is not None and (s.S @ np.asarray(outer, float)).mean() < 0: s.S = -s.S      # + angles go this way
        ang = np.radians(np.arange(s.NA) * 360 / s.NA)
        R = np.zeros((len(T), s.NA))
        for i in range(len(T)):
            for k, a in enumerate(ang):
                d = s.O[i] * np.cos(a) + s.S[i] * np.sin(a)
                if far:      # from outside in: the outermost skin, whatever is between
                    h = bvh.ray_cast(Vector(s.p[i] + d * clip[1]), Vector(-d), clip[1])
                    R[i, k] = clip[1] - h[3] if h[0] is not None else np.nan
                else:
                    h = bvh.ray_cast(Vector(s.p[i]), Vector(d), clip[1])
                    R[i, k] = h[3] if h[0] is not None else np.nan
        bad = np.isnan(R)
        for i in range(len(T)):           # openings: carry on from the neighbours round the ring
            if bad[i].all(): R[i] = clip[0]; continue
            g = ~bad[i]; x = np.arange(s.NA)
            R[i] = np.interp(x, np.r_[x[g] - s.NA, x[g], x[g] + s.NA], np.tile(R[i][g], 3))
        R = np.clip(R, *clip)
        if hull:
            for i in range(len(T)):
                P = np.c_[R[i] * np.cos(ang), R[i] * np.sin(ang)]
                H = ConvexHull(P); eq = H.equations
                dn = np.c_[np.cos(ang), np.sin(ang)] @ eq[:, :2].T
                with np.errstate(divide='ignore'):
                    r = np.where(dn > 1e-6, -eq[:, 2] / dn, np.inf)
                R[i] = r.min(1)
        dt = abs(s.ts[1] - s.ts[0])
        R = maximum_filter1d(R, max(1, int(grow / dt) * 2 + 1), axis=0, mode='nearest')
        R = gaussian_filter1d(R, sm[0] / dt, axis=0, mode='nearest')
        R = gaussian_filter1d(R, sm[1] / (360 / s.NA), axis=1, mode='wrap')
        s.R = R

    def at(s, a, t, off=0.0):
        """a in degrees, t in metres, off = distance off the body. Returns positions."""
        a = np.asarray(a, float); t = np.asarray(t, float)
        a, t = np.broadcast_arrays(a, t)
        i = np.interp(t, s.ts, np.arange(len(s.ts))) if s.ts[0] < s.ts[-1] else np.interp(-t, -s.ts, np.arange(len(s.ts)))
        k = (a / 360 * s.NA) % s.NA
        r = map_coordinates(np.c_[s.R, s.R[:, :1]], [i, k], order=1, mode='nearest') + off
        def ip(M): return np.stack([np.interp(i, np.arange(len(M)), M[:, c]) for c in range(3)], -1)
        O, Sd, p = norm(ip(s.O)), norm(ip(s.S)), ip(s.p)
        ar = np.radians(a)[..., None]
        return p + (O * np.cos(ar) + Sd * np.sin(ar)) * r[..., None]

    def mid(s, t):
        i = np.interp(t, s.ts, np.arange(len(s.ts))) if s.ts[0] < s.ts[-1] else np.interp(-np.asarray(t), -s.ts, np.arange(len(s.ts)))
        return np.stack([np.interp(i, np.arange(len(s.p)), s.p[:, c]) for c in range(3)], -1)


# ------------------------------------------------------------------ parts
def set_uv(ob, loops):
    """Texture layout in metres, one (u, v) per face corner, in face order."""
    l = ob.data.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', np.asarray(loops, float).ravel())


def auto_uv(ob):
    """Free shapes (glove, boot, stones): Blender's unwrap, rescaled to metres."""
    import bpy
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.scene.objects: o.select_set(o is ob)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=np.radians(70), island_margin=0.01, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    me = ob.data; ua = 0.0; uv = np.zeros(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    for p in me.polygons:
        q = uv[p.loop_start:p.loop_start + p.loop_total]; ua += abs((q[:, 0] * np.roll(q[:, 1], -1) - q[:, 1] * np.roll(q[:, 0], -1)).sum()) / 2
    a3 = sum(p.area for p in me.polygons); me.uv_layers.active.data.foreach_set('uv', (uv * np.sqrt(a3 / max(ua, 1e-9))).ravel())
    me.uv_layers.active.name = 'UVMap'


class Piece:
    """Collects the parts of one armor piece, each with its own rigid bone weights."""
    def __init__(s, mats):
        s.obs = []; s.m = mats; s.row = 1.0

    def add(s, ob, mat, bones, **attrs):
        set_mat(ob, s.m[mat])
        n = len(ob.data.vertices)
        for k in ('ed', 'cu', 'cv', 'rune', 'gz', 'tone'):
            if k not in ob.data.attributes:
                v = attrs.get(k, 1.0 if k == 'ed' else 0.0)
                set_attr(ob, k, np.broadcast_to(np.asarray(v, float), n))
        if isinstance(bones, dict):
            for b, w in bones.items():
                ob.vertex_groups.new(name=b).add(range(n), w, 'REPLACE')
        me = ob.data
        if not me.uv_layers: auto_uv(ob)
        k = {'trim': 0.75, 'sole': 0.5, 'gem': 1.4}.get(mat, 1.0); uv = np.zeros(len(me.loops) * 2); L = me.uv_layers.active.data; L.foreach_get('uv', uv)
        uv = uv.reshape(-1, 2) * k
        if ob.name.startswith('rivets'): uv = uv + (0, {'plate': -2.0, 'trim': -3.0}.get(mat, -1.0))     # every rivet shares one patch of texture
        else: uv = uv - uv.min(0) + (0, s.row); s.row += np.ptp(uv[:, 1]) + 0.01
        L.foreach_set('uv', uv.ravel())
        s.obs.append(ob)
        return ob


def fnv(f, x):
    return f(x) if callable(f) else np.full_like(np.asarray(x, float), float(f))


def ease(n, k=0.55):
    x = np.linspace(-1, 1, n + 1)
    return x * (1 - k) + np.sin(x * np.pi / 2) * k


class Plate:
    """The grid behind one plate; keeps positions and normals so trims and rivets can sit on it."""
    def __init__(s, P, a0, a1, t0, t1, off, disp, nu, nv, center=None, pos=None):
        s.nu, s.nv = nu, nv
        s.u = ease(nu); s.v = (ease(nv) + 1) / 2
        U, V = np.meshgrid(s.u, s.v)
        if pos is not None:
            s.P = pos(U, V)
        else:
            A = fnv(a0, V) + (fnv(a1, V) - fnv(a0, V)) * (U + 1) / 2
            T = fnv(t0, U) + (fnv(t1, U) - fnv(t0, U)) * V
            o = off(U, V) if callable(off) else off
            if disp is not None: o = o + disp(U, V, A, T)
            s.P = P.at(A, T, o); s.A, s.Tt = A, T
        du = np.gradient(s.P, axis=1); dv = np.gradient(s.P, axis=0)
        n = np.cross(du, dv)
        if P is not None and center is None: c = P.mid(T)
        else: c = np.asarray(center, float)
        flip = (n * (s.P - c)).sum(-1)
        s.N = norm(n * (1 if np.median(flip) > 0 else -1)); s.sgn = 1 if np.median(flip) > 0 else -1
        lu = np.linalg.norm(np.diff(s.P, axis=1), axis=-1); lv = np.linalg.norm(np.diff(s.P, axis=0), axis=-1)
        s.cu = np.c_[np.zeros(nv + 1), np.cumsum(lu, 1)]; s.cv = np.vstack([np.zeros(nu + 1), np.cumsum(lv, 0)])
        s.edL, s.edR = s.cu, s.cu[:, -1:] - s.cu
        s.edB, s.edT = s.cv, s.cv[-1:] - s.cv
        mid = np.array([np.interp(0, s.u, r) for r in s.cu])[:, None]
        s.cuc = s.cu - mid

    def ed(s, edges):
        d = {'L': s.edL, 'R': s.edR, 'B': s.edB, 'T': s.edT}
        return np.minimum.reduce([d[k] for k in edges]) if edges else np.full(s.P.shape[:2], 1.0)

    def pick(s, u, v, up=0.0):
        """Point and normal at plate coordinates u (-1..1), v (0..1)."""
        i = np.interp(v, s.v, np.arange(s.nv + 1)); j = np.interp(u, s.u, np.arange(s.nu + 1))
        i, j = np.broadcast_arrays(np.asarray(i, float), np.asarray(j, float))
        f = lambda M: np.stack([map_coordinates(M[..., c], [i, j], order=1) for c in range(3)], -1)
        n = norm(f(s.N)); return f(s.P) + n * up, n

    def border(s, edges):
        """Outline points and normals along a run of edges, in order, for example 'LTR'."""
        E = {'B': (s.P[0], s.N[0]), 'T': (s.P[-1][::-1], s.N[-1][::-1]), 'R': (s.P[:, -1], s.N[:, -1]), 'L': (s.P[::-1, 0], s.N[::-1, 0])}
        order = 'BRTL'
        p = [E[k][0] for k in edges]; n = [E[k][1] for k in edges]
        pp, nn = [p[0]], [n[0]]
        for q, m in zip(p[1:], n[1:]): pp.append(q[1:]); nn.append(m[1:])
        return np.vstack(pp), np.vstack(nn)


def grid_mesh(name, G, closed=False, caps=False):
    """G[row, col, 3]; closed joins the last column to the first."""
    nr, nc = G.shape[:2]
    idx = np.arange(nr * nc).reshape(nr, nc)
    if closed: idx = np.c_[idx, idx[:, :1]]
    f = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    v = G.reshape(-1, 3); f = f.tolist()
    if caps: f += [idx[0, :nc].tolist()[::-1], idx[-1, :nc].tolist()]
    return new_obj(name, v, f)


def make_plate(pc, pl, mat, bones, th=0.0022, edges='BRTL', inner='inner', rune=0.0, gz=0.0, tone=0.0, name='plate'):
    """Turn a Plate into a two sided sheet: front in `mat`, back in `inner`."""
    nr, nc = pl.P.shape[:2]
    F = pl.P + pl.N * th / 2; K = pl.P - pl.N * th / 2
    idx = np.arange(nr * nc).reshape(nr, nc)
    q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    if pl.sgn < 0: q = q[:, ::-1]
    n = nr * nc
    loop = np.r_[idx[0, :-1], idx[:-1, -1], idx[-1, :0:-1], idx[:0:-1, 0]]
    rim = np.stack([loop, loop + n, np.roll(loop, -1) + n, np.roll(loop, -1)], -1)
    if pl.sgn < 0: rim = rim[:, ::-1]
    faces = np.vstack([q, q[:, ::-1] + n, rim])
    ob = new_obj(name, np.vstack([F.reshape(-1, 3), K.reshape(-1, 3)]), faces.tolist())
    uv = np.c_[pl.cuc.ravel(), pl.cv.ravel()]; w = np.ptp(uv[:, 0]); h_ = np.ptp(uv[:, 1])
    q2 = q[:, ::-1]; s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pl.P.reshape(-1, 3)[np.r_[loop, loop[:1]]], axis=0), axis=1))]
    y0 = uv[:, 1].min() - 0.004; m = len(loop); seg = np.floor(s_[:-1] / 0.25); a, b = s_[:-1] - seg * 0.25, s_[1:] - seg * 0.25; y = y0 - seg * 0.005
    rv = np.stack([np.c_[a, y], np.c_[a, y - th], np.c_[b, y - th], np.c_[b, y]], 1)
    if pl.sgn < 0: rv = rv[:, ::-1]
    set_uv(ob, np.concatenate([uv[q].reshape(-1, 2), (uv[q2] * 0.4 + (0, h_ + 0.01)).reshape(-1, 2), rv.reshape(-1, 2)]))
    set_attr(ob, 'ed', np.tile(pl.ed(edges).ravel(), 2))
    set_attr(ob, 'cu', np.tile(pl.cuc.ravel(), 2)); set_attr(ob, 'cv', np.tile(pl.cv.ravel(), 2))
    pc.add(ob, mat, bones, rune=rune, gz=gz, tone=tone)
    if inner:
        ob.data.materials.append(pc.m[inner])
        mi = np.zeros(len(faces), int); mi[len(q):2 * len(q)] = 1
        ob.data.polygons.foreach_set('material_index', mi)
    fix_normals(ob, merge=1e-5)
    return ob


def resample(p, n, step):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    m = max(3, int(round(d[-1] / step)) + 1); s = np.linspace(0, d[-1], m)
    f = lambda M: np.stack([np.interp(s, d, M[:, c]) for c in range(3)], -1)
    return f(p), norm(f(n)), s


def tube(pc, p, n, w, h, mat, bones, k=8, power=2.0, step=0.006, taper=0.0, closed=False, lift=0.0, name='tube', smooth=0, **at):
    """A bar along points p lying on a surface with normals n. w: half width, h: half height (can be functions of 0..1)."""
    p = np.asarray(p, float); n = np.asarray(n, float)
    if closed: p = np.vstack([p, p[:1]]); n = np.vstack([n, n[:1]])
    p, n, s = resample(p, n, step)
    if smooth and not closed:
        p[1:-1] = gaussian_filter1d(p, smooth, axis=0, mode='nearest')[1:-1]
    x = s / s[-1]
    T = np.gradient(p, axis=0)
    if closed: T[0] = T[-1] = p[1] - p[-2]
    T = norm(T); S = norm(np.cross(T, n)); N = np.cross(S, T)
    W = fnv(w, x)[:, None]; H = fnv(h, x)[:, None]
    ang = np.arange(k) * 2 * np.pi / k + np.pi / k
    e = 2.0 / power
    cx = np.sign(np.cos(ang)) * np.abs(np.cos(ang)) ** e; cy = np.sign(np.sin(ang)) * np.abs(np.sin(ang)) ** e
    if not closed:       # rounded noses
        q = np.minimum(1, np.minimum(s, s[-1] - s) / np.maximum(W[:, 0], 1e-4)); nose = np.sqrt(np.clip(1 - (1 - q) ** 2, 0.02, 1))[:, None]
        if at.pop('flat_ends', False): nose = nose * 0 + 1
        W = W * nose; H = H * (0.4 + 0.6 * nose)
    else: at.pop('flat_ends', None)
    G = p[:, None] + S[:, None] * (W * cx)[..., None] + N[:, None] * (H * cy + lift)[..., None]
    if closed: G = G[:-1]; s = s[:-1]
    if closed:
        ob = grid_mesh(name, np.concatenate([G, G[:1]]), True)
        s = np.r_[s, s[-1] + step]
    else: ob = grid_mesh(name, G, True, True)
    r_ = np.linalg.norm(np.c_[np.median(W) * np.diff(np.r_[cx, cx[:1]]), np.median(H) * np.diff(np.r_[cy, cy[:1]])], axis=1); v_ = np.r_[0, np.cumsum(r_)]
    i, j = np.meshgrid(np.arange(len(s) - 1), np.arange(k), indexing='ij'); i, j = i.ravel(), j.ravel()
    LEN = 0.25; sg_ = np.floor((s[i] + s[i + 1]) / 2 / LEN); off_ = sg_ * (v_[-1] + 0.004)
    U = lambda a, b: np.c_[s[a] - sg_ * LEN, v_[b] + off_]
    lu = np.stack([U(i, j), U(i, j + 1), U(i + 1, j + 1), U(i + 1, j)], 1).reshape(-1, 2)
    if not closed: 
        cap = np.c_[np.median(W) * cx, np.median(H) * cy] * 0.5 - (0.02, 0); lu = np.vstack([lu, cap[::-1], cap - (0.02, 0)])
    set_uv(ob, lu)
    set_attr(ob, 'cu', np.repeat(s, k)); set_attr(ob, 'cv', np.tile(ang, len(s)))
    pc.add(ob, mat, bones, **at)
    fix_normals(ob, merge=1e-6 if closed else 0)
    return ob


def roll(pc, pl, edges, bones, r=0.0026, mat='trim', **kw):
    p, n = pl.border(edges)
    closed = len(edges) == 4
    return tube(pc, p, n, r, r, mat, bones, k=kw.pop('k', 8), closed=closed, name='roll', tone=1.0 if r >= 0.0025 else 0.0, **kw)


def rivet(pc, P, N, bones, r=0.0042, h=0.0026, mat='rivet', segs=10):
    P = np.atleast_2d(P); N = np.atleast_2d(N)
    prof = [(1.0, -0.4), (1.0, 0.12), (0.82, 0.55), (0.45, 0.9)]
    V, F = [], []
    for p, n in zip(P, N):
        n = n / np.linalg.norm(n); t = np.cross(n, (0.3, 0.2, 1.0)); t /= np.linalg.norm(t); b = np.cross(n, t); o = len(V)
        a = np.arange(segs) * 2 * np.pi / segs
        for rr, zz in prof:
            V += list(p + (t * np.cos(a)[:, None] + b * np.sin(a)[:, None]) * rr * r + n * zz * h)
        V.append(p + n * h); top = len(V) - 1
        for j in range(len(prof) - 1):
            for i in range(segs):
                k = (i + 1) % segs; F.append((o + j * segs + i, o + j * segs + k, o + (j + 1) * segs + k, o + (j + 1) * segs + i))
        j = (len(prof) - 1) * segs
        F += [(o + j + i, o + j + (i + 1) % segs, top) for i in range(segs)]
    ob = new_obj('rivets', V, F)
    a = np.arange(segs + 1) * 2 * np.pi / segs; c_ = np.c_[np.cos(a), np.sin(a)] * 0.005; rr = [1.0, 0.86, 0.62, 0.32]; one = []
    for j in range(3):
        for i in range(segs): one += [c_[i] * rr[j], c_[i + 1] * rr[j], c_[i + 1] * rr[j + 1], c_[i] * rr[j + 1]]
    for i in range(segs): one += [c_[i] * rr[3], c_[i + 1] * rr[3], (0, 0)]
    set_uv(ob, np.tile(np.array(one), (len(P), 1)))
    pc.add(ob, mat, bones)
    return ob


def buckle(pc, p, n, d, bones, w=0.013, l=0.011, r=0.0018, mat='trim'):
    """A square buckle with a tongue. p centre on the strap, n outward, d strap direction."""
    p, n, d = (np.asarray(x, float) for x in (p, n, d)); n = n / np.linalg.norm(n)
    d = d - n * (d @ n); d /= np.linalg.norm(d); s = np.cross(d, n)
    c = p + n * 0.0035
    th = np.linspace(0, 2 * np.pi, 25)[:-1]; e = 0.35
    X = np.sign(np.cos(th)) * np.abs(np.cos(th)) ** e * w; Y = np.sign(np.sin(th)) * np.abs(np.sin(th)) ** e * l
    loop = c + s * X[:, None] + d * Y[:, None]
    tube(pc, loop, np.repeat(n[None], len(loop), 0), r, r, mat, bones, k=6, closed=True, step=0.004)
    tube(pc, np.array([c - d * l, c + n * 0.0016, c + d * (l + 0.002)]), np.repeat(n[None], 3, 0), r * 0.7, r * 0.7, mat, bones, k=6, step=0.004)


def strap(pc, p, n, bones, w=0.009, th=0.0017, mat='strap', buckle_at=None, **kw):
    """A leather strap through surface points p; buckle_at: 0..1 along it."""
    ob = tube(pc, p, n, w, th, mat, bones, k=12, power=6.0, step=0.007, name='strap', **kw)
    if buckle_at is not None:
        q, m, s = resample(np.asarray(p, float), np.asarray(n, float), 0.004)
        for b in np.atleast_1d(buckle_at):
            i = int(np.clip(b * (len(q) - 1), 1, len(q) - 2))
            buckle(pc, q[i] + m[i] * th, m[i], q[i + 1] - q[i - 1], bones if isinstance(bones, dict) else None, w=w + 0.0035, l=w * 0.95)
    return ob


def ridge(x, w, p=1.4):
    """A crisp fold line: 1 on it, 0 at distance w."""
    return np.clip(1 - np.abs(x) / w, 0, 1) ** p


def bump(x, w):
    return np.exp(-(x / w) ** 2)


def mirror(ob):
    """The other side: mirrored in x, bone names swapped, same UVs."""
    from lib import link
    o = ob.copy(); o.data = ob.data.copy(); link(o)
    c = np.zeros(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', c); c[0::3] *= -1
    o.data.vertices.foreach_set('co', c); o.data.flip_normals(); o.data.update()
    for g in o.vertex_groups:
        if g.name.endswith('_l'): g.name = g.name[:-2] + '_r'
    return o
