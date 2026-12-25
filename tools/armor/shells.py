"""The Shells every armor piece is cut from (left side; the right side is a mirror)."""
import numpy as np
from fit import *

_c = {}
def _hull(): return HullShell((0, -0.024, 1.672))


def shell(name):
    if name not in _c: _c[name] = globals()['_' + name]()
    return _c[name]


def _torso():
    keep = lambda d: d.startswith(('spine', 'pelvis', 'clavicle', 'thigh'))
    z = np.arange(0.66, 1.50, 0.006)
    neck = ft[(fv[ft][:, :, 2] < 1.53).all(1)]
    t = tree(np.vstack([bv, fv]), np.vstack([body_part(keep), neck + len(bv)]))
    return Shell(np.c_[0 * z, 0 * z - 0.022, z], z, (0, -1, 0), t, (0.03, 0.24), sm=(0.016, 8.0), grow=0.012, far=True)


def _neck():      # t = height; angle 0 = front
    z = np.arange(1.47, 1.585, 0.004); y = np.interp(z, [1.47, 1.53, 1.585], [0.004, 0.002, -0.012])
    t = tree(np.vstack([bv, fv]), np.vstack([body_part(lambda d: d.startswith(('spine', 'neck', 'clavicle'))), ft[(fv[ft][:, :, 2] < 1.60).all(1)] + len(bv)]))
    return Shell(np.c_[0 * z, y, z], z, (0, -1, 0), t, (0.03, 0.085), sm=(0.010, 10.0))


def limb(a, b, ext0, ext1, out, keep, step=0.005, **kw):
    a, b = HEAD[a], HEAD[b]; L = np.linalg.norm(b - a); d = (b - a) / L
    t = np.arange(-ext0, L + ext1, step)
    return Shell(a + d * t[:, None], t, out, tree(bv, body_part(keep)), outer=(1, 0, 0), **kw)


def elbow_back():
    e, s, h = HEAD['lowerarm_l'], HEAD['upperarm_l'], HEAD['hand_l']
    return -norm(norm(s - e) + norm(h - e))


ARM = lambda d: d.endswith('_l') and d.startswith(('lowerarm', 'upperarm', 'hand', 'wrist'))
LEG = lambda d: d.endswith('_l') and d.startswith(('calf', 'thigh', 'foot', 'ankle'))


def _fore():    # t = 0 at the elbow, 0.27 at the wrist; angle 0 = back of the elbow
    return limb('lowerarm_l', 'hand_l', 0.0, 0.03, elbow_back(), ARM, clip=(0.02, 0.075), sm=(0.012, 10))


def _upper():   # t = 0 at the shoulder joint, 0.28 at the elbow
    return limb('upperarm_l', 'lowerarm_l', 0.0, 0.0, elbow_back(), ARM, clip=(0.02, 0.08), sm=(0.012, 10))


def _thigh():   # t = 0 at the hip, 0.45 at the knee; angle 0 = front, + = outer side
    return limb('thigh_l', 'calf_l', 0.0, 0.0, (0, -1, 0), LEG, clip=(0.03, 0.13), sm=(0.016, 10))


def _calf():    # t = 0 at the knee, 0.41 at the ankle
    return limb('calf_l', 'foot_l', 0.0, 0.0, (0, -1, 0), LEG, clip=(0.025, 0.09), sm=(0.012, 10))


def _shoulder():
    """Axis runs outward along the collar bone, then bends down the upper arm."""
    j, e = HEAD['upperarm_l'], HEAD['lowerarm_l']; d = norm(e - j)
    p0 = np.array([0.055, 0.012, 1.405])
    ctrl = [p0, j + np.array([-0.045, 0, -0.012]), j + d * 0.035, e]
    P = []
    a, b, c, f = ctrl
    P += [a + (b - a) * x for x in np.linspace(0, 1, 12)[:-1]]
    P += [(1 - x) ** 2 * b + 2 * x * (1 - x) * (j + np.array([-0.004, 0, -0.004])) + x * x * c for x in np.linspace(0, 1, 16)]
    P += [c + (f - c) * x for x in np.linspace(0, 1, 40)[1:]]
    P = np.array(P); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.arange(0, s[-1], 0.005); P = np.stack([np.interp(t, s, P[:, k]) for k in range(3)], -1)
    P = gaussian_filter1d(P, 2, axis=0, mode='nearest')
    keep = lambda n: n.startswith(('spine', 'clavicle', 'neck')) or (n.endswith('_l') and n.startswith(('upperarm', 'lowerarm')))
    side = np.array([0, 1.0, 0])            # angles: 0 = outside/top, + = front
    T = norm(np.gradient(P, axis=0)); out = np.cross(side, T); out *= np.sign(out[0][2])
    s_ = Shell(P, t, out, tree(bv, body_part(keep)), clip=(0.03, 0.085), sm=(0.016, 12))
    return s_


def joint(a, b, c, out, keep, back, fwd, step=0.004, **kw):
    """A shell round a bent joint b: t = 0 at the joint, negative toward a, positive toward c."""
    A, Bp, C = HEAD[a], HEAD[b], HEAD[c]; da, dc = norm(A - Bp), norm(C - Bp)
    t = np.arange(-back, fwd, step)
    P = np.where(t[:, None] < 0, Bp - da * t[:, None], Bp + dc * t[:, None])
    P = gaussian_filter1d(P, 4, axis=0, mode='nearest')
    return Shell(P, t, out, tree(bv, body_part(keep)), outer=(1, 0, 0), **kw)


def _elbow():
    return joint('upperarm_l', 'lowerarm_l', 'hand_l', elbow_back(), ARM, 0.10, 0.10, clip=(0.02, 0.07), sm=(0.012, 12))


def _knee():
    return joint('thigh_l', 'calf_l', 'foot_l', (0, -1, 0), LEG, 0.14, 0.12, clip=(0.03, 0.09), sm=(0.014, 12))


def dorsal():
    """Outward normal of the back of the left hand."""
    w = HEAD['hand_l']; n = norm(np.cross(HEAD['index_01_l'] - w, HEAD['pinky_01_l'] - w))
    curl = HEAD['middle_03_l'] - HEAD['middle_01_l'] - (HEAD['middle_01_l'] - w) * 0.5
    return -n if n @ curl > 0 else n


def _hand():    # t = 0 at the wrist, about 0.09 at the knuckles; angle 0 = back of the hand
    a = HEAD['hand_l']; b = (HEAD['middle_01_l'] + HEAD['ring_01_l']) / 2; L = np.linalg.norm(b - a); d = (b - a) / L
    keep = lambda n: n.endswith('_l') and n.startswith(('hand', 'wrist', 'lowerarm', 'middle', 'ring', 'index', 'pinky'))
    t = np.arange(-0.05, L + 0.02, 0.003)
    return Shell(a + d * t[:, None], t, dorsal(), tree(bv, body_part(keep)), clip=(0.008, 0.055), sm=(0.008, 12), outer=HEAD['index_01_l'] - HEAD['pinky_01_l'])


def finger(name, k):
    """Shell for one finger bone: t = 0 at its joint, up to its length L."""
    a = HEAD[f'{name}_0{k}_l']
    if k < 3: b = HEAD[f'{name}_0{k + 1}_l']
    else: b = a + (a - HEAD[f'{name}_0{k - 1}_l']) * 0.95
    L = np.linalg.norm(b - a); d = (b - a) / L
    keep = lambda n: n.endswith('_l') and n.startswith(name) and 'metacarpal' not in n
    t = np.arange(-0.006, L + 0.004, 0.001)
    up = dorsal() if name != 'thumb' else norm(np.cross(d, np.cross(dorsal() * 0.55 + norm(HEAD['index_01_l'] - HEAD['pinky_01_l']) * 0.8, d)))
    return Shell(a + d * t[:, None], t, up, tree(bv, body_part(keep)), clip=(0.005, 0.0115 if name != 'thumb' else 0.014), sm=(0.003, 14)), L


def _foot():    # t = 0 below the ankle, about 0.17 at the toe tips; angle 0 = top of the foot, + = outer side
    h, b = HEAD['foot_l'], HEAD['ball_l']; d = b - h; d[2] = 0; d /= np.linalg.norm(d)
    t = np.arange(-0.03, 0.215, 0.004); s0 = np.array([h[0], h[1], 0.030])
    keep = lambda n: n.endswith('_l') and n.startswith(('foot', 'ball', 'bigtoe', 'littletoe', 'ankle', 'indextoe', 'middletoe', 'ringtoe', 'calf'))
    return Shell(s0 + d * t[:, None], t, (0, 0, 1), tree(bv, body_part(keep)), clip=(0.012, 0.13), sm=(0.010, 10), far=True, outer=(1, 0, 0))


def _head():
    """Spherical shell round the skull: t is the angle above the ear line in radians x 0.1."""
    c = np.array([0, -0.024, 1.672])
    skin = ft[B['face_mi'] == np.bincount(B['face_mi']).argmax()]
    ear = np.abs(fv[:, 0]) > 0.079
    t = tree(fv, skin[~ear[skin].any(1)])
    return HeadShell(c, t)


class HeadShell(Shell):
    def __init__(s, c, bvh):
        s.c = c; s.NA = 144; s.ts = np.radians(np.arange(-72, 91, 2.0)); ang = np.radians(np.arange(s.NA) * 360 / s.NA)
        R = np.full((len(s.ts), s.NA), np.nan)
        for i, e in enumerate(s.ts):
            for k, a in enumerate(ang):
                d = (np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e))
                h = bvh.ray_cast(Vector(c), Vector(d), 0.2)
                if h[0] is not None: R[i, k] = h[3]
        for i in range(len(s.ts)):
            g = ~np.isnan(R[i]); x = np.arange(s.NA)
            R[i] = np.interp(x, np.r_[x[g] - s.NA, x[g], x[g] + s.NA], np.tile(R[i][g], 3)) if g.any() else 0.1
        R = np.minimum(R, 0.135)
        R = gaussian_filter1d(R, 3, axis=0, mode='nearest'); R = gaussian_filter1d(R, 4, axis=1, mode='wrap')
        w = np.clip((s.ts - np.radians(70)) / np.radians(20), 0, 1)[:, None]
        s.R = R * (1 - w) + R[-1].mean() * w

    def at(s, a, t, off=0.0):
        a, t = np.broadcast_arrays(np.asarray(a, float), np.asarray(t, float))
        i = np.interp(t, s.ts, np.arange(len(s.ts))); k = (a / 360 * s.NA) % s.NA
        r = map_coordinates(np.c_[s.R, s.R[:, :1]], [i, k], order=1, mode='nearest') + off
        ar = np.radians(a)
        return s.c + np.stack([np.sin(ar) * np.cos(t), -np.cos(ar) * np.cos(t), np.sin(t)], -1) * r[..., None]

    def mid(s, t): return np.broadcast_to(s.c, np.shape(t) + (3,))


class HullShell(HeadShell):
    """A tight, smooth hull around the head without the ears: what a helmet is hammered to. Unlike HeadShell it also holds over nose, chin and jaw."""
    def __init__(s, c):
        from scipy.spatial import ConvexHull
        s.c = np.asarray(c, float); s.NA = 144; s.ts = np.radians(np.arange(-72, 91, 2.0)); ang = np.radians(np.arange(s.NA) * 360 / s.NA)
        q = fv[(fv[:, 2] > 1.553) & (np.abs(fv[:, 0]) < 0.0745)] - s.c; h = ConvexHull(q).equations          # n.x + d <= 0 inside
        E, A = np.meshgrid(s.ts, ang, indexing='ij'); d = np.stack([np.sin(A) * np.cos(E), -np.cos(A) * np.cos(E), np.sin(E)], -1)
        k = d @ h[:, :3].T; R = np.where(k > 1e-6, -h[:, 3] / np.where(k > 1e-6, k, 1), 9).min(-1)
        R = (R + R[:, (-np.arange(s.NA)) % s.NA]) / 2
        R = gaussian_filter1d(R, 1.6, axis=0, mode='nearest'); R = gaussian_filter1d(R, 2.5, axis=1, mode='wrap')
        w = np.clip((s.ts - np.radians(76)) / np.radians(14), 0, 1)[:, None]; w = w * w * (3 - 2 * w); s.R = R * (1 - w) + R[-1].mean() * w

    def elev(s, a, z, off=0.0):
        """The elevation at which the surface passes height z, at angle a."""
        a, z, off = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float), np.asarray(off, float)); t = np.zeros(a.shape)
        for _ in range(25):
            r = np.linalg.norm(s.at(a, t, off) - s.c, axis=-1); t = 0.5 * t + 0.5 * np.arcsin(np.clip((z - s.c[2]) / r, -0.95, 0.95))
        return t


_allbody = None
def drape(x, y, z0=1.62):
    """Height of the body (with neck) under a point, looking straight down."""
    global _allbody
    if _allbody is None: _allbody = tree(np.vstack([bv, fv]), np.vstack([bt, ft[(fv[ft][:, :, 2] < 1.56).all(1)] + len(bv)]))
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); out = np.zeros(x.shape)
    for i in np.ndindex(x.shape):
        h = _allbody.ray_cast(Vector((x[i], y[i], z0)), Vector((0, 0, -1)), 0.8)
        out[i] = h[0].z if h[0] is not None else 1.3
    return out


def clear_of_body(G, gap, rounds=14):
    """Push a closed ring grid (rows x angles, last column repeats the first) off the body until every point has `gap` of room."""
    from scipy.ndimage import gaussian_filter1d as blur
    drape(0.0, 0.0); G = G[:, :-1].copy()
    def push(G):
        for k in np.ndindex(G.shape[:2]):
            p, n, _, dist = _allbody.find_nearest(Vector(G[k]))
            side = (Vector(G[k]) - p).dot(n); room = dist if side > 0 else -dist
            if room < gap: G[k] = np.array(p) + np.array(n) * gap if room <= 0.002 else G[k] + np.array(n) * (gap - room)
        return G
    for _ in range(rounds): G = blur(blur(push(G), 0.9, axis=0, mode='nearest'), 1.3, axis=1, mode='wrap')
    G = blur(push(G), 0.6, axis=1, mode='wrap')
    return np.concatenate([G, G[:, :1]], 1)
