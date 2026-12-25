"""Shared parts of the leather and mail sets: draped cloth with sewn edges, softened skin weights, belts, laces, and the cloth, mail and leather materials.
Fabric coordinates live in a second UV layer, FAB, in metres: across the cloth and up the body."""
import os
import numpy as np
import scipy.sparse as sp
from scipy.spatial import cKDTree
import mats as M
from mats import G
from armor import *
from armor_mats import trim_mat, leather_mat, plate_mat, _finish, band as mband
from common import GLOW, inlay_metal
HERE = os.path.dirname(os.path.abspath(__file__)); BN = np.array(BONES)
_n = (fv[:, 2] < 1.56) & (np.abs(fv[:, 0]) < 0.22); SV = np.vstack([bv, fv[_n]]); SJ = np.vstack([bj, B['face_j'][_n]]); SW = np.vstack([bw, B['face_w'][_n]]); SD = np.array(BONES)[SJ[np.arange(len(SV)), SW.argmax(1)]]      # all skin below the chin
ARMHOLE = lambda p: ((np.abs(p[:, 0]) - 0.150) * 0.85 + (p[:, 2] - 1.36) * 0.22 > 0) & ((p[:, 2] > 1.03) | (np.abs(p[:, 0]) > 0.30))


# ------------------------------------------------------------------ materials
def fab(g, sx=1.0, sy=1.0):
    uv = g.n('ShaderNodeUVMap', uv_map='FAB').outputs[0]; s = g.n('ShaderNodeVectorMath', operation='MULTIPLY'); g.L.new(uv, s.inputs[0]); s.inputs[1].default_value = (sx, sy, 1); return s.outputs[0]


def split(g, v):
    n = g.n('ShaderNodeSeparateXYZ'); g.L.new(v, n.inputs[0]); return n.outputs[0], n.outputs[1]


def tile(g, name, v, cubic=True):
    n = g.n('ShaderNodeTexImage', interpolation='Cubic' if cubic else 'Linear'); n.image = D.images.load(f'{HERE}/tiles/{name}.png', check_existing=True); n.image.colorspace_settings.name = 'Non-Color'; g.L.new(v, n.inputs[0]); return n.outputs[0]


def rgb(g, c):
    n = g.n('ShaderNodeSeparateColor'); g.L.new(c, n.inputs[0]); return n.outputs


def stitched(g, d, at=0.0068, thread=(0.30, 0.23, 0.14), depth=0.6, along=None):
    """A sewn line beside every free edge (attribute ed = distance to it)."""
    ed = g.attr('ed'); u, v = split(g, fab(g)); s = along or g.add(u, v); gr = mband(g, ed, at - 0.0010, at + 0.0012, 0.0006); dash = g.step(g.m('ABSOLUTE', g.sub(g.m('FRACT', g.m('DIVIDE', s, 0.0052)), 0.5)), 0.36, 0.30)
    th = g.mul(mband(g, ed, at - 0.0004, at + 0.0008), dash); d['h'] = g.add(g.sub(d['h'], g.mul(gr, depth)), g.mul(th, depth * 1.3)); d['base'] = g.col(g.mul(gr, 0.5), d['base'], (0.01, 0.007, 0.005)); d['base'] = g.col(th, d['base'], thread); return d


def cloth_mat(name, tint, kind='linen', stitch=True, thread=None, quilt=None):
    """linen: crisp slubby weave; wool: soft and felted; quilt=(kind, size): 'v' channels, 'd' diamonds, sewn through."""
    g = G(name); u, v = split(g, fab(g)); co = g.co; e, c = g.edge(0.003), g.cavity(0.03); big = g.noise(co, 9.0, 4, 0.6); slub = g.noise(fab(g, 90, 900), 1.0, 2, 0.6); slub2 = g.noise(fab(g, 900, 90), 1.0, 2, 0.6)
    p = {'linen': 0.0013, 'wool': 0.0021}[kind]; a = g.m('SINE', g.mul(u, 2 * np.pi / p)); b = g.m('SINE', g.mul(v, 2 * np.pi / p)); weave = g.mul(a, b)
    fuzz = g.noise(co, 1500.0 if kind == 'linen' else 900.0, 2, 0.7)
    h = g.add(g.mul(weave, 0.07 if kind == 'linen' else 0.05), g.add(g.mul(g.add(slub, slub2), 0.10), g.mul(fuzz, 0.06 if kind == 'linen' else 0.22)))
    lo, hi = tuple(x * 0.72 for x in tint), tuple(min(1, x * 1.18) for x in tint)
    base = g.col(g.step(big, 0.32, 0.70), lo, tint); base = g.col(g.mul(g.step(g.add(slub, slub2), 0.95, 1.35), 0.55), base, hi); base = g.col(g.mul(g.step(weave, 0.1, -0.7), 0.22), base, tuple(x * 0.45 for x in tint))
    if kind == 'wool': base = g.col(g.mul(g.step(fuzz, 0.55, 0.75), 0.35), base, hi)
    base = g.col(g.mul(e, 0.30), base, tuple(min(1, x * 1.35 + 0.02) for x in tint)); base = g.col(g.mul(c, 0.30), base, tuple(x * 0.25 for x in tint))
    d = dict(base=base, rough=g.add(0.86 if kind == 'linen' else 0.93, g.mul(g.sub(big, 0.5), 0.08)), metal=0.0, h=h)
    if quilt:
        k, s = quilt; f = lambda x: g.m('ABSOLUTE', g.sub(g.m('FRACT', g.m('DIVIDE', x, s)), 0.5))
        ln = f(u) if k == 'v' else g.m('MINIMUM', f(g.add(u, g.mul(v, 0.72))), f(g.sub(u, g.mul(v, 0.72))))       # 0 on the seam, 0.5 in the middle
        puff = g.m('POWER', g.sat(g.mul(ln, 2.0)), 0.55); d['h'] = g.add(d['h'], g.mul(puff, 2.6 if k == 'v' else 1.7)); w = 0.0010 / s
        run = g.step(g.m('ABSOLUTE', g.sub(g.m('FRACT', g.m('DIVIDE', v if k == 'v' else g.mul(v, 1.6), 0.0062)), 0.5)), 0.34, 0.28); seam = g.step(ln, w * 1.6, w * 0.7)
        d['base'] = g.col(g.mul(g.step(ln, 0.13, 0.0), 0.55), d['base'], tuple(x * 0.35 for x in tint)); d['base'] = g.col(g.mul(seam, run), d['base'], thread or hi)
        pk = g.mul(g.step(ln, 0.22, 0.02), g.noise(fab(g, 260, 160) if k == 'v' else fab(g, 220, 220), 1.0, 2, 0.5)); d['h'] = g.add(d['h'], g.mul(pk, 0.7))            # the cloth puckers at the thread
    if stitch: d = stitched(g, d, 0.0080, thread or tuple(x * 0.55 for x in tint), 0.25)
    return _finish(g, d, bevel=0.0010)


RING = 0.0045      # ring radius in metres (rings are 11 mm across, as on real shirts)
def mail_mat(name, tint=(0.42, 0.42, 0.43), rough=0.36, rust=0.0, ring=RING, second=None, border=0.0):
    """Riveted rings, four in one. second: metal of the rings within `border` metres of an edge."""
    g = G(name); W, H = 7.92 * ring, 7.44 * ring; v = fab(g, 1 / W, 1 / H); h = tile(g, 'mail_h', v); on, rid, cav = rgb(g, tile(g, 'mail_m', v))
    co = g.co; big = g.noise(co, 14.0, 4, 0.6); c = g.cavity(0.03); t2 = tuple(x * 0.62 for x in tint)
    base = g.col(rid, t2, tint)
    if second: 
        ed = g.attr('ed'); z = g.step(ed, border + 0.0008, border); base = g.col(z, base, g.col(rid, tuple(x * 0.7 for x in second), second))
    if rust: base = g.col(g.mul(g.mul(g.step(big, 0.48, 0.72), rust), g.add(0.35, g.mul(cav, 0.65))), base, (0.10, 0.042, 0.018))
    base = g.col(g.mul(cav, 0.80), base, (0.008, 0.007, 0.006)); base = g.col(g.inv(on), base, (0.012, 0.011, 0.010)); base = g.col(g.mul(c, 0.5), base, (0.01, 0.009, 0.008))
    r = g.add(rough, g.add(g.mul(g.sub(rid, 0.5), 0.14), g.mul(cav, 0.30))); r = g.lerp(on, 0.9, r); m = g.mul(on, g.sub(1.0, g.mul(g.mul(g.step(big, 0.55, 0.78), rust), 0.6)))
    return _finish(g, dict(base=base, rough=r, metal=m, h=g.mul(h, ring * 1000 * 0.80)), bevel=0.0004)


def tooled_mat(name, tint, size=0.088, rough=0.50, gold=None, stitch=True, margin=0.013):
    """Leather with leaves and thorns cut into it, kept clear of the edges."""
    g = G(name); d = M.leather(g, tint=tint, rough=rough, wear=0.6); v = fab(g, 1 / size, 1 / (size * 1.5)); h = tile(g, 'tooled_h', v); on, ve, cav = rgb(g, tile(g, 'tooled_m', v)); ed = g.attr('ed'); z = g.mul(g.step(ed, margin, margin + 0.004), g.step(g.attr('gz'), 0.4, 0.6))
    d['h'] = g.add(d['h'], g.mul(g.mul(h, z), 1.9)); d['base'] = g.col(g.mul(g.mul(cav, z), 0.75), d['base'], tuple(x * 0.18 for x in tint)); d['base'] = g.col(g.mul(g.mul(on, z), 0.35), d['base'], tuple(min(1, x * 1.9 + 0.015) for x in tint)); d['rough'] = g.sub(d['rough'], g.mul(g.mul(on, z), 0.08))
    if gold: d = M.layer(g, d, gold(g), g.mul(g.mul(on, z), g.step(g.noise(g.co, 260.0, 3, 0.6), 0.36, 0.46)))
    if stitch: d = stitched(g, d)
    return _finish(g, d, bevel=0.0007)


def hide_mat(name, tint, rough=0.56, wear=0.6, stitch=True, thread=(0.30, 0.23, 0.14), scuff=0.0):
    g = G(name); d = M.leather(g, tint=tint, rough=rough, wear=wear)
    if scuff:
        s = g.noise(g.scale(g.co, (1, 1, 0.35)), 60.0, 5, 0.7); d['base'] = g.col(g.mul(g.step(s, 0.56, 0.74), scuff), d['base'], tuple(min(1, x * 2.0 + 0.03) for x in tint)); q = g.noise(g.co, 16.0, 3, 0.6); d['base'] = g.col(g.mul(g.step(q, 0.55, 0.75), scuff * 0.6), d['base'], tuple(x * 0.45 for x in tint))
    if stitch: d = stitched(g, d, thread=thread)
    return _finish(g, d, bevel=0.0007)


# ------------------------------------------------------------------ cloth meshes
def limb_uv(P, F):
    """FAB coordinates per face corner. Torso and skirt: round the body; arms and legs: round the limb."""
    c = np.array([P[f].mean(0) for f in F]); arm = ARMHOLE(c); out = []
    a, e, h = HEAD['upperarm_l'], HEAD['lowerarm_l'], HEAD['hand_l']; L = np.linalg.norm(e - a); d1, d2 = norm(e - a), norm(h - e); back = elbow_back()
    for f, m, ar in zip(F, c, arm):
        q = P[f]
        if ar:
            s = np.sign(m[0]); q = q * (s, 1, 1); k = m * (s, 1, 1); up = (k - e) @ (d1 + d2) < 0; o, d, t0, r = (a, d1, 0.0, 0.056) if up else (e, d2, L, 0.047)
            O = norm(-back + d * (back @ d)); S_ = np.cross(d, O); x = q - o; th = np.arctan2(x @ S_, x @ O); tm = np.arctan2((k - o) @ S_, (k - o) @ O); th = tm + (th - tm + np.pi) % (2 * np.pi) - np.pi; out.append(np.c_[th * r * s + 2.0 * s, -(t0 + x @ d)])
        else:
            y0 = -0.024; th = np.arctan2(q[:, 0], -(q[:, 1] - y0)); tm = np.arctan2(m[0], -(m[1] - y0)); th = tm + (th - tm + np.pi) % (2 * np.pi) - np.pi; r = np.hypot(q[:, 0], q[:, 1] - y0)
            top = np.clip(0.155 - r, 0, 0.2) * smooth01((q[:, 2] - 1.34) / 0.05); out.append(np.c_[th * 0.155, q[:, 2] + top])
    return out


def leg_uv(P, F):
    out = []; a, k, f_ = HEAD['thigh_l'], HEAD['calf_l'], HEAD['foot_l']
    for f in F:
        q = P[f]; m = q.mean(0); s = np.sign(m[0]) or 1; z = q[:, 2]; hip = smooth01((m[2] - 0.84) / 0.02) > 0.5
        cx = 0 if hip else np.interp(z, [0.085, 0.5, 0.95], [0.141, 0.123, 0.100]) * s; cy = -0.02; x, y = q[:, 0] - cx, q[:, 1] - cy; mx = m[0] - (0 if hip else np.interp(m[2], [0.085, 0.5, 0.95], [0.141, 0.123, 0.100]) * s); tm = np.arctan2(mx, -(m[1] - cy)); th = np.arctan2(x, -y)
        th = tm + (th - tm + np.pi) % (2 * np.pi) - np.pi; r = 0.155 if hip else np.interp(z, [0.3, 0.5, 0.85], [0.060, 0.066, 0.095]); out.append(np.c_[th * r + (0 if hip else 2 * s), z])
    return out


def edges_of(F, n):
    e = np.concatenate([np.stack([f, np.roll(f, -1)], 1) for f in F]); return e


def adjacency(F, n):
    e = edges_of(F, n); A = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A.data[:] = 1; return A


def loops_of(F):
    """Free edges as ordered closed loops of vertex numbers."""
    e = edges_of(F, 0); k = {}
    for a, b in e.tolist(): k[(min(a, b), max(a, b))] = k.get((min(a, b), max(a, b)), 0) + 1
    nb = {}
    for (a, b), c in k.items():
        if c == 1: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    left = set(nb); out = []
    while left:
        s = min(left); L = [s]; left.discard(s); cur = s
        while True:
            nx = [x for x in nb[cur] if x in left]
            if not nx: break
            cur = nx[0]; left.discard(cur); L.append(cur)
        if len(L) > 8: out.append(np.array(L))
    return out


def weights(P, F=None, smooth=8, keep=None, k=6, rigid=None):
    """Skin weights from the nearest skin, softened over the garment. keep(bone name): which skin may be used."""
    ok = np.ones(len(SV), bool) if keep is None else np.array([keep(d) for d in SD]); t = cKDTree(SV[ok]); d, i = t.query(P, k=k); w = 1 / (d + 0.006) ** 2; w /= w.sum(1, keepdims=True)
    W = np.zeros((len(P), len(BONES)), np.float32); J_, W_ = SJ[ok][i], SW[ok][i]; r = np.arange(len(P))
    for a in range(k):
        for b in range(J_.shape[2]): np.add.at(W, (r, J_[:, a, b]), (w[:, a] * W_[:, a, b]))
    if F is not None and smooth:
        A = adjacency(F, len(P)); D_ = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
        for _ in range(smooth): W = 0.4 * W + 0.6 * (D_ @ W)
    return W


def put_weights(ob, W, top=5):
    o = np.argsort(-W, 1)[:, :top]; w = np.take_along_axis(W, o, 1); w[w < 0.012] = 0; w /= w.sum(1, keepdims=True); gs = {}
    for v in range(len(W)):
        for j, x in zip(o[v], w[v]):
            if x > 0: g = gs.get(j) or gs.setdefault(j, ob.vertex_groups.new(name=BONES[j])); g.add([v], float(x), 'REPLACE')


def normals_of(P, F):
    n = np.zeros_like(P)
    for f in F: c = np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]]); n[f] += c
    return norm(n)


def soft(P, F, it, lam=0.5, hold=None):
    A = adjacency(F, len(P)); dg = np.asarray(A.sum(1)).ravel(); D_ = sp.diags(1 / np.maximum(dg, 1)) @ A; hold = (dg == 0) | (False if hold is None else hold); Q = P.copy()
    for _ in range(it): R = Q + lam * (D_ @ Q - Q); Q = np.where(hold[:, None], Q, R)
    return Q


def body_n():
    n = np.zeros_like(bv); f = np.cross(bv[bt[:, 1]] - bv[bt[:, 0]], bv[bt[:, 2]] - bv[bt[:, 0]])
    for k in range(3): np.add.at(n, bt[:, k], f)
    return norm(n)


class Cloth:
    """One draped garment: P points, F faces. cut() trims it, add() puts it on the piece."""
    def __init__(s, name=None, P=None, F=None, uv=None):
        if name: z = np.load(f'{HERE}/drape/{name}.npz'); P = z['P']; F = [np.array([int(k) for k in f if k >= 0]) for f in z['F']]; uv = uv or (leg_uv if 'trous' in name else limb_uv)
        s.P, s.F, s.uv = P, [np.asarray(f) for f in F], uv or limb_uv
        if name and 'trous' in name: s.fit_ends()

    def fit_ends(s, top=0.460):
        """Trousers: a flat waist under the belt, and legs gathered into the boot tops."""
        P = s.P; x, y, z = P[:, 0], P[:, 1] + 0.024, P[:, 2]; a = np.degrees(np.arctan2(x, -y)); r = np.hypot(x, y); q = shell('torso').at(a, np.maximum(z, 0.93), 0.008); w = smooth01((z - 0.930) / 0.055); k = 1 + (np.minimum(np.hypot(q[:, 0], q[:, 1] + 0.024) / r, 1) - 1) * w; P[:, 0] *= k; P[:, 1] = y * k - 0.024
        C = shell('calf'); t0 = HEAD['calf_l'][2]; ag = np.linspace(-180, 180, 73); zz = np.arange(0.38, 0.501, 0.01); G = np.stack([C.at(ag, np.full(73, t0 - v), 0.0085) for v in zz])
        for sg in (-1, 1):
            m = (P[:, 0] * sg > 0) & (P[:, 2] < 0.50); q = P[m] * (sg, 1, 1); c = np.stack([np.interp(q[:, 2], zz, G[:, :-1].mean(1)[:, i]) for i in (0, 1)], -1); d = q[:, :2] - c; r = np.linalg.norm(d, axis=1); an = np.degrees(np.arctan2(d[:, 0], -d[:, 1])); R = np.linalg.norm(G[:, :, :2] - G[:, :-1].mean(1)[:, None, :2], axis=-1); an_g = np.degrees(np.arctan2(G[..., 0] - G[:, :-1].mean(1)[:, None, 0], -(G[..., 1] - G[:, :-1].mean(1)[:, None, 1])))
            i = np.clip(np.round((q[:, 2] - 0.38) / 0.01).astype(int), 0, len(zz) - 1); want = np.array([np.interp(b, np.sort(an_g[j]), R[j][np.argsort(an_g[j])]) for b, j in zip(an, i)]); w = smooth01((top + 0.040 - q[:, 2]) / 0.042); n = np.where(r > want, r + (want - r) * w, r); q[:, :2] = c + d * (n / r)[:, None]; P[m] = q * (sg, 1, 1)
        s.P = soft(P, s.F, 8, 0.5, (P[:, 2] > 0.535) | (P[:, 2] < 0.412))

    def smooth_chest(s, off=0.013):
        """Heavy mail bridges the hollow between the breasts: never lie deeper than one smooth hull."""
        P = s.P; x, y, z = P[:, 0], P[:, 1] + 0.024, P[:, 2]; m = (np.abs(x) < 0.175) & (z > 0.98) & (z < 1.36); a = np.degrees(np.arctan2(x, -y)); q = shell('torso').at(a, np.clip(z, 0.98, 1.34), off); r = np.hypot(x, y); rr = np.hypot(q[:, 0], q[:, 1] + 0.024); w = smooth01((z - 0.98) / 0.06) * smooth01((1.36 - z) / 0.05) * smooth01((0.175 - np.abs(x)) / 0.02) * m
        k = 1 + (np.clip(rr + np.clip(r - rr, 0, 0.003), 0, None) / r - 1) * w; P[:, 0] *= k; P[:, 1] = y * k - 0.024
        s.P = soft(P, s.F, 14, 0.6, (w < 0.5) | (P[:, 1] > 0.0)); return s

    def cut(s, keep):
        """keep(points) -> bool per face centre."""
        c = np.array([s.P[f].mean(0) for f in s.F]); k = keep(c); F = [f for f, q in zip(s.F, k) if q]; u = np.unique(np.concatenate(F)); m = -np.ones(len(s.P), int); m[u] = np.arange(len(u)); s.P = s.P[u]; s.F = [m[f] for f in F]
        for L in loops_of(s.F):       # straighten the new edge
            Q = s.P[L]; s.P[L] = gaussian_filter1d(Q, 3, axis=0, mode='wrap')
        return s

    def push(s, tree_, gap, it=3):
        """Keep this layer at least gap outside another surface."""
        for _ in range(it):
            mv = np.zeros(len(s.P))
            for i, p in enumerate(s.P):
                h, n, _, d = tree_.find_nearest(Vector(p))
                if h is None: continue
                sd = (Vector(p) - h).dot(n)
                if sd < gap and d < 0.05: s.P[i] = p + np.array(n) * (gap - sd)
            s.P = soft(s.P, s.F, 1, 0.3)
        return s

    def clear_legs(s, gap=0.006):
        """Hang outside the trousers."""
        x, y = s.P[:, 0], s.P[:, 1] + 0.024; m = (s.P[:, 2] < 1.03) & (np.abs(x) < 0.26); r = np.hypot(x, y); k = np.where(m, np.maximum((env_at(np.degrees(np.arctan2(x, -y)), s.P[:, 2]) + gap) * smooth01((1.03 - s.P[:, 2]) / 0.05) / r, 1), 1); s.P[:, 0] *= k; s.P[:, 1] = y * k - 0.024
        x, y, z = s.P[:, 0], s.P[:, 1] + 0.024, s.P[:, 2]; q = shell('torso').at(np.degrees(np.arctan2(x, -y)), np.clip(z, 0.90, 1.1), WAIST - 0.0005); w = at_waist(z) * (np.abs(x) < 0.24); k = 1 + (np.hypot(q[:, 0], q[:, 1] + 0.024) / np.hypot(x, y) - 1) * w; s.P[:, 0] *= k; s.P[:, 1] = y * k - 0.024; return s

    def under(s, other, gap=0.003, reach=0.030, side=0.012):
        """Tuck this layer inside another garment wherever that one covers it."""
        t = tree(other.P, other.tris()); lp = loops_of(other.F); e = cKDTree(other.P[np.concatenate(lp)])
        for it in range(4):
            for i, p in enumerate(s.P):
                h, n, _i, d = t.find_nearest(Vector(p), reach)
                if h is None: continue
                sd = (Vector(p) - h).dot(n); lateral = (Vector(p) - h - n * sd).length
                if sd > -gap and lateral < side: s.P[i] = p - np.array(n) * (sd + gap)
            if it < 3: s.P = soft(s.P, s.F, 2, 0.5)
        return s

    def lift_nape(self, z0=1.492):
        """The drape sags into a deep dip at the back of the neck. Draw that edge up again, and the cloth below it a little less and less, so a collar covers it."""
        for lp in loops_of(self.F):
            q = self.P[lp]; r = np.hypot(q[:, 0], q[:, 1] - 0.004)
            if q[:, 2].mean() < 1.42 or abs(q[:, 0].mean()) > 0.05: continue
            dz = np.where(q[:, 1] > 0.03, np.clip(z0 - q[:, 2], 0, 0.05), 0) * 0.9; dz = gaussian_filter1d(dz, 2.0, mode='wrap'); out_ = np.c_[q[:, 0], q[:, 1] - 0.004, 0 * r] / r[:, None]; D_ = np.c_[0 * r, 0 * r, dz] - out_ * (0.30 * dz)[:, None]
            D_ = D_ + gaussian_filter1d(q, 3.0, axis=0, mode='wrap') - q      # and an even line
            d, i = cKDTree(q).query(self.P, k=8); w = 1 / (d + 0.0005) ** 2; w /= w.sum(1, keepdims=True); self.P = self.P + (D_[i] * w[..., None]).sum(1) * (1 - smooth01(d[:, 0] / 0.10))[:, None]
        return self

    def off_body(s, gap=0.0035):
        """Never sink into the skin."""
        t = tree(bv, bt); n_ = body_n()
        for it in range(2):
            d, i = cKDTree(bv).query(s.P); lift = np.zeros(len(s.P))
            for k in np.nonzero(d < 0.03)[0]:
                h, n, f, dist = t.find_nearest(Vector(s.P[k])); m = norm(n_[bt[f]].sum(0)); sd = float((s.P[k] - np.array(h)) @ m)
                if sd < gap: s.P[k] += m * (gap - sd)
            if it == 0: s.P = soft(s.P, s.F, 2, 0.4)
        return s

    def tuck(s, T0, off):
        """Gather the sleeves into a bracer that starts T0 below the elbow and stands off the arm by off."""
        S = shell('fore'); a, h = HEAD['lowerarm_l'], HEAD['hand_l']; d = norm(h - a)
        for sg in (-1, 1):
            q = s.P * (sg, 1, 1); t = (q - a) @ d; m = (q[:, 0] > 0.24) & (t > T0 - 0.03); x = q[m] - S.mid(t[m]); r = np.linalg.norm(x, axis=1); tt = t[m]; u = x / r[:, None]; ref = _fore_r(S, u, tt) + off; w = smooth01((tt - (T0 - 0.028)) / 0.026); nr = np.where(r > ref, r + (ref - r) * w, r); q[m] = S.mid(tt) + u * nr[:, None]; s.P[m] = q[m] * (sg, 1, 1)
        return s

    def tris(s): return np.array([t for f in s.F for t in ([f[0], f[i], f[i + 1]] for i in range(1, len(f) - 1))])

    def add(s, pc, mat, thick=0.0022, inner=True, lining=None, W=None, smooth=8, keep=None, gz=1.0, inside=lambda P: P[:, 2] < 0.93, hem=0.030, flat=True):
        """Outer face everywhere; the inside only where it can be seen: below the waist and a hand's breadth in from every edge."""
        for L in loops_of(s.F) if flat else ():          # neck and armholes were cut along whole faces: take the steps out of the edge
            if len(L) > 30 and s.P[L][:, 2].mean() > 1.2: s.P = s.P.copy(); s.P[L] = gaussian_filter1d(s.P[L], 4, axis=0, mode='wrap')
        for L in loops_of(s.F) if flat else ():          # the cloth lies flat where a collar is sewn on
            q = s.P[L]
            if len(L) > 30 and q[:, 2].mean() > 1.38 and np.abs(q[:, 0].mean()) < 0.05:
                d = cKDTree(q).query(s.P)[0]; t = (1 - smooth01((d - 0.018) / 0.022))[:, None]; t[L] = 0; A = adjacency(s.F, len(s.P)); D_ = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
                for _ in range(40): s.P = s.P + 0.7 * t * (D_ @ s.P - s.P)
        P, F = s.P, s.F; n = len(P); N = normals_of(P, F); C = P.mean(0)
        lp = loops_of(F); s.loops = lp; ed = np.full(n, 1.0)
        if lp: ed = cKDTree(P[np.concatenate(lp)]).query(P)[0]
        s.N, s.ed = N, ed; s.W = W = weights(P, F, smooth, keep) if W is None else W
        inn = inner & (inside(P) | (ed < hem)); ix = -np.ones(n, int); ix[inn] = n + np.arange(inn.sum()); PP = np.vstack([P, (P - N * thick)[inn]])
        FI = [ix[f][::-1] for f in F if inn[f].all()]; rim = []
        half = {}
        for f in F:
            for a, b in zip(f, np.roll(f, -1)): half[(int(a), int(b))] = 1
        for (a, b) in half:
            if (b, a) not in half and ix[a] >= 0 and ix[b] >= 0: rim.append([b, a, ix[a], ix[b]])
        ob = new_obj('cloth', PP, [f.tolist() for f in F] + [f.tolist() for f in FI] + rim); me = ob.data
        uv = s.uv(P, F); inv = -np.ones(len(PP), int); inv[:n] = np.arange(n); inv[ix[inn]] = np.nonzero(inn)[0]
        uvi = s.uv(P, [inv[f] for f in FI]) if FI else []; uvr = s.uv(P, [inv[f] for f in rim]) if rim else []; U = np.concatenate(uv + uvi + uvr)
        l = me.uv_layers.new(name='UVMap'); box = np.concatenate(uv); hgt = np.ptp(box[:, 1]); V = U.copy(); no, ni = len(box), len(np.concatenate(uvi)) if uvi else 0
        V[no:no + ni] = V[no:no + ni] * 0.5 + (0, 5.0); V[no + ni:] = V[no + ni:] * 0.5 + (0, 9.0); set_uv_blocks(l, V, [len(box), ni, len(V) - no - ni]); f_ = me.uv_layers.new(name='FAB'); f_.data.foreach_set('uv', U.ravel()); me.uv_layers.active_index = 0
        EE = np.r_[ed, ed[inn]]; set_attr(ob, 'ed', EE); put_weights(ob, np.vstack([W, W[inn]])); pc.add(ob, mat, None, gz=gz)
        if lining and FI:
            me.materials.append(pc.m[lining]); mi = np.zeros(len(me.polygons), int); mi[len(F):len(F) + len(FI)] = 1; me.polygons.foreach_set('material_index', mi)
        for i, p in enumerate(me.polygons): p.use_smooth = i < len(F) + len(FI)      # flat rims, or their slope darkens the faces beside them
        s.ob = ob; return s

    def line(s, L, up=0.0):
        """Points, normals and weights along one free edge."""
        return s.P[L] + s.N[L] * up, s.N[L], s.W[L]


def _fore_r(S, u, t):
    """Radius of the bare forearm in direction u at length t."""
    a = np.arange(-180, 180, 5.0); out = np.zeros(len(t))
    for i, (d, q) in enumerate(zip(u, t)):
        k = int(round(q / 0.004)); g = _fr.get(k)
        if g is None: P = S.at(a, np.full(72, k * 0.004), 0.0) - S.mid(np.full(72, k * 0.004)); R = np.linalg.norm(P, axis=1); g = _fr[k] = (P / R[:, None], R)
        out[i] = g[1][(g[0] @ d).argmax()]
    return out
_fr = {}


def set_uv_blocks(layer, V, sizes):
    """Shelves: every body region of the cloth gets its own place, in metres."""
    layer.data.foreach_set('uv', V.astype(np.float32).ravel())


def ride(ob, pts=None, keep=None, smooth_len=0, cloth=None):
    """Weights for something lying on the clothes: from the cloth below it, or from the skin."""
    v = np.zeros(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    if cloth is not None: d, i = cKDTree(cloth.P).query(v, k=4); w = 1 / (d + 0.003) ** 2; w /= w.sum(1, keepdims=True); W = (cloth.W[i] * w[..., None]).sum(1)
    else: W = weights(v, None, 0, keep, k=12)
    ob.vertex_groups.clear(); put_weights(ob, W)


def edging(pc, cloth, pick, kind='roll', r=0.0024, w=0.010, mat='trim', lift=0.0006, th=0.0016, smooth=2):
    """Finish the free edges chosen by pick(points): a rolled cord or a flat band sewn on."""
    out = []
    for L in cloth.loops:
        P, N, W = cloth.line(L)
        if not pick(P): continue
        P = gaussian_filter1d(P, smooth, axis=0, mode='wrap')
        if kind == 'roll': ob = tube(pc, P, N, r, r, mat, None, k=8, closed=True, step=0.006, tone=1.0, name='roll')
        else:
            T = norm(np.gradient(P, axis=0)); inw = norm(np.cross(N, T)); c = cloth.P[np.unique(np.concatenate([f for f in cloth.F if np.isin(f, L).any()]))].mean(0) - P.mean(0)
            t = cKDTree(cloth.P); test = [np.mean(t.query(P + inw * s_ * w)[0]) for s_ in (1, -1)]; inw = inw * (1 if test[0] < test[1] else -1)
            ob = tube(pc, P + inw * (w * 0.92) + N * lift, N, w, th, mat, None, k=12, power=6, closed=True, step=0.007, name='band')
        ride(ob, cloth=cloth); out.append((ob, P, N))
    return out


# ------------------------------------------------------------------ belts, laces, flat pieces on the body
WAIST = 0.0185      # every garment is cinched to this distance under the belt
def at_waist(z): return smooth01((z - 0.950) / 0.028) * smooth01((1.072 - z) / 0.048)


_env = {}
def envelope():
    """How far the trousers stand out round the hips and thighs, as a smooth bell: whatever hangs over them must clear it."""
    if not _env:
        a = np.linspace(-180, 180, 145); z = np.arange(1.03, 0.50, -0.01); R = np.zeros((len(z), len(a)))
        for n in ('trousers_full', 'trousers_slim'):
            c = Cloth(n); b = tree(c.P, c.tris())
            for i, q in enumerate(z):
                for j, d in enumerate(np.radians(a)):
                    h = b.ray_cast(Vector((0.4 * np.sin(d), -0.024 - 0.4 * np.cos(d), q)), Vector((-np.sin(d), np.cos(d), 0)), 0.4)
                    if h[0] is not None: R[i, j] = max(R[i, j], 0.4 - h[3])
        from scipy.ndimage import maximum_filter
        R = maximum_filter(R, (3, 7), mode=('nearest', 'wrap')); R = np.maximum.accumulate(R, 0); R = gaussian_filter1d(gaussian_filter1d(R, 2.0, axis=0, mode='nearest'), 3.5, axis=1, mode='wrap'); _env['a'], _env['z'], _env['R'] = a, z, R
    return _env


def env_at(a, z):
    from scipy.ndimage import map_coordinates
    e = envelope(); return map_coordinates(e['R'], [np.clip((1.03 - z) / 0.01, 0, len(e['z']) - 1), ((a + 180) % 360) / 2.5], order=1, mode='nearest')


def torso_at(a, z, off=0.0, flare=0.0):
    """Round the torso; below the hips it carries on as a bell that opens by flare and always clears the trousers."""
    S = shell('torso'); a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float)); q = np.maximum(z, 0.80); off = WAIST + (off - WAIST) * (1 - 0.72 * at_waist(z)); P = S.at(a, q, off + flare * np.clip((0.95 - z) / 0.3, 0, 3)); P[..., 2] = z
    x, y = P[..., 0], P[..., 1] + 0.024; r = np.hypot(x, y); low = smooth01((1.01 - z) / 0.05); want = (env_at(np.degrees(np.arctan2(x, -y)), z) + off - 0.013) * low; k = np.maximum(want / r, 1.0); P[..., 0] = x * k; P[..., 1] = y * k - 0.024; return P


def onbody(a0, a1, z0, z1, off, nu, nv, disp=None, flare=0.0):
    def pos(U, V):
        A0, A1 = fnv(a0, V), fnv(a1, V); A = A0 + (A1 - A0) * (U + 1) / 2; Z0, Z1 = fnv(z0, U), fnv(z1, U); Z = Z0 + (Z1 - Z0) * V; o = off(U, V) if callable(off) else off
        return torso_at(A, Z, o + (disp(U, V, A, Z) if disp else 0), flare)
    return Plate(None, 0, 0, 0, 0, 0, None, nu, nv, center=(0, -0.024, (np.mean(fnv(z0, np.zeros(1))) + np.mean(fnv(z1, np.zeros(1)))) / 2), pos=pos)


def belt(pc, z, off, w=0.020, th=0.0022, mat='strap', tilt=0.0, buckle_a=0.0, big=1.0, tongue=True, holes=True, metal='trim', cloth=None):
    a = np.linspace(-180, 180, 121)[:-1]; zz = z + tilt * np.cos(np.radians(a)); P = torso_at(a, zz, off); n = norm((P - (0, -0.024, 0)) * (1, 1, 0)); W = lambda ob: ride(ob, keep=lambda d: d.startswith(('spine', 'pelvis')))
    ob = tube(pc, P, n, w, th, mat, None, k=12, power=6, closed=True, step=0.008, name='belt'); W(ob); set_fab(ob)
    p = torso_at(np.array([buckle_a]), np.array([z + tilt]), off + th)[0]; m = norm((p - (0, -0.024, 0)) * (1, 1, 0)); sgn = norm(np.cross((0, 0, 1.0), m)); c = p + m * 0.0030; bw_, bl = (w + 0.0065) * big, (w * 1.05) * big
    th_ = np.linspace(0, 2 * np.pi, 41)[:-1]; X = np.sign(np.cos(th_)) * np.abs(np.cos(th_)) ** 0.35 * bl; Y = np.sign(np.sin(th_)) * np.abs(np.sin(th_)) ** 0.35 * bw_; lp = c + sgn * X[:, None] + np.array([0, 0, 1.0]) * Y[:, None]; r = 0.0030 * big ** 0.5
    o = [tube(pc, lp, np.repeat(m[None], 40, 0), r, r * 0.9, metal, None, k=8, closed=True, step=0.004), tube(pc, np.array([c - sgn * bl, c + m * 0.003, c + sgn * (bl + 0.002)]), np.repeat(m[None], 3, 0), r * 0.75, r * 0.75, metal, None, k=6, step=0.004)]
    if tongue:      # the loose end, tucked behind and hanging
        s_ = np.linspace(0, 1, 26); A = buckle_a + s_ * 58; Z = z + tilt - 0.004 * s_ - 0.17 * np.clip((s_ - 0.50) / 0.5, 0, 1) ** 1.7; q = torso_at(A * np.where(s_ < .5, 1, .5 / np.maximum(s_, .5) * (1 + .35 * (s_ - .5))), Z, off + th * 2.2 + 0.002 * s_, 0.02); o.append(tube(pc, q, norm((q - (0, -0.024, 0)) * (1, 1, 0)), w * 0.86, th * 0.8, mat, None, k=12, power=6, step=0.007, name='strap'))
    if holes:
        A = buckle_a + np.array([14, 20, 26.0]); q = torso_at(A, np.full(3, z + tilt), off + th * (3.1 if tongue else 1.05)); o.append(rivet(pc, q, norm((q - (0, -0.024, 0)) * (1, 1, 0)), None, r=0.0028, h=0.0010, mat='rivet'))
    for ob in o: W(ob)


def set_fab(ob):
    """Flat parts: the fabric coordinates are the layout in metres."""
    me = ob.data
    if 'FAB' in me.uv_layers or not me.uv_layers: return
    uv = np.zeros(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); l = me.uv_layers.new(name='FAB'); l.data.foreach_set('uv', uv); me.uv_layers.active_index = 0


def panel(pc, pl, mat, W=None, th=0.0030, inner='inner', edge=None, r=0.0022, gz=1.0, edges='BRTL', keep=None, smooth=6, trim='trim'):
    """A flat leather part with its own weights: rigid (dict) or following the skin below, softened."""
    ob = make_plate(pc, pl, mat, W, th=th, inner=inner, gz=gz, edges=edges); set_fab(ob)
    nr, nc = pl.P.shape[:2]
    if W is None:
        i = np.arange(nr * nc).reshape(nr, nc); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); w = weights(pl.P.reshape(-1, 3), list(F), smooth, keep, k=8); pl.W = w
        v = np.zeros(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', v); j = cKDTree(pl.P.reshape(-1, 3)).query(v.reshape(-1, 3))[1]; put_weights(ob, w[j])
    if edge:
        e = roll(pc, pl, edge, W, r=r, mat=trim)
        if W is None: follow(e, pl)
    return ob


def follow(ob, pl):
    v = np.zeros(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', v); j = cKDTree(pl.P.reshape(-1, 3)).query(v.reshape(-1, 3))[1]; ob.vertex_groups.clear(); put_weights(ob, pl.W[j])


def on_panel(pc, pl, u, v, r=0.0042, h=0.0028, mat='rivet', **k):
    p, m = pl.pick(np.atleast_1d(np.asarray(u, float)), np.atleast_1d(np.asarray(v, float)), 0.0013); ob = rivet(pc, p, m, None, r=r, h=h, mat=mat, **k)
    if hasattr(pl, 'W'): follow(ob, pl)
    return ob


def lace(pc, L, R, n, mat='strap', r=0.0017, eyelets=True, W=None, follow_=None, tail=0.05):
    """Criss-cross lacing between two rows of points L and R (same count), n = outward normals (mean)."""
    o = []; m = norm(n)
    for i in range(len(L) - 1):
        for a, b, up in ((L[i], R[i + 1], 0.0024), (R[i], L[i + 1], 0.0052)):
            t = np.linspace(0, 1, 7)[:, None]; q = a + (b - a) * t + m[i] * (up * np.sin(np.pi * t)); o.append(tube(pc, q, np.repeat(m[i][None], 7, 0), r, r, mat, W, k=6, step=0.005, name='lace'))
    if eyelets: o += [rivet(pc, np.vstack([L, R]), np.vstack([m, m]), W, r=0.0036, h=0.0012, mat='rivet')]
    if tail:
        for q0, s_ in ((L[-1], -1), (R[-1], 1)):
            sd = norm((R[-1] - L[-1])) * s_; t = np.linspace(0, 1, 12)[:, None]; mid = (L[-1] + R[-1]) / 2; q = mid + m[-1] * 0.006 + sd * (0.022 * np.sin(np.pi * t * 0.9)) + np.array([0, 0, 1.0]) * (0.012 * np.sin(np.pi * t) - tail * t ** 2); o.append(tube(pc, q, np.repeat(m[-1][None], 12, 0), r, r, mat, W, k=6, step=0.005, name='lace'))
    if W is None:
        for ob in o: follow_(ob)
    return o


def collar(pc, cloth, mat, h=0.032, lean=0.010, th=0.0030, gap=0.0, trim=None, neck_off=0.006, r=0.0022):
    """A standing collar that grows out of the neck edge of a garment. gap: opening at the throat in degrees."""
    L = np.concatenate(cloth.loops); q = cloth.P[L]; L = L[(q[:, 2] > 1.40) & (np.hypot(q[:, 0], q[:, 1] - 0.004) < 0.118)]; P = cloth.P[L]; a = np.degrees(np.arctan2(P[:, 0], -(P[:, 1] - 0.004))); o = np.argsort(a); A, Q = a[o], P[o]; N = shell('neck')
    # the foot lies ON the garment, a finger's breadth in from the edge, so the raw edge never shows
    q = gaussian_filter1d(Q, 5, axis=0, mode='wrap'); t = norm(np.roll(q, -3, 0) - np.roll(q, 3, 0)); free = np.ones(len(cloth.P), bool); free[np.concatenate(cloth.loops)] = False; I = cloth.P[free]; Ni = normals_of(cloth.P, cloth.F)[free]; near = cKDTree(I).query(q, k=14)[1]
    m = norm(gaussian_filter1d(Ni[near].mean(1), 4, axis=0, mode='wrap')); inw = I[near].mean(1) - q; inw -= t * (inw * t).sum(1, keepdims=True); inw = norm(gaussian_filter1d(norm(inw), 4, axis=0, mode='wrap'))
    edge = Q; Q = q + inw * 0.015 + m * 0.0034
    for _ in range(4):      # where the edge dips sharply, the softened foot would float above it: push it further in
        lack = 0.014 - ((gaussian_filter1d(Q, 4, axis=0, mode='wrap') - edge) * inw).sum(1); Q = Q + inw * gaussian_filter1d(maximum_filter1d(np.clip(lack, 0, 0.012), 5, mode='wrap'), 3, mode='wrap')[:, None]
    f = [np.poly1d([0])] * 3; xs = np.r_[A - 360, A, A + 360]; ip = lambda q, c: np.interp(q, xs, gaussian_filter1d(np.tile(Q[:, c], 3), 4))
    def pos(U, V):
        q = U * (180 - gap); lo = np.stack([ip(q, c) for c in range(3)], -1); r_ = norm((lo - (0, 0.004, 0)) * (1, 1, 0)); zt = lo[..., 2] + h * (1 - 0.18 * np.cos(np.radians(q))); hi = N.at(q, np.clip(zt, 1.475, 1.56), neck_off + lean); hi[..., 2] = zt; w = V[..., None]; return lo * (1 - w) + hi * w - r_ * (0.004 * np.sin(np.pi * w))
    # angle 0 = back when there is an opening in front
    if gap: p0 = pos; pos = lambda U, V: p0_(U, V, ip, N, h, lean, neck_off, gap)
    b_ = tree(cloth.P, cloth.tris()); raw = pos

    def pos(U, V):
        """Lift the foot clear of every wrinkle, so the garment never shows through the band."""
        p = raw(U, V); t = 1 - smooth01(V / 0.5)
        for _ in range(3):
            up = np.zeros(p.shape[:2]); nn = np.zeros_like(p)
            for i in np.ndindex(up.shape):
                if t[i] < 0.02: continue
                h, n, _i, d = b_.find_nearest(Vector(p[i])); nn[i] = n
                if d < 0.02: up[i] = max(0, 0.0036 - (Vector(p[i]) - h).dot(n))
            up = gaussian_filter1d(maximum_filter1d(up, 5, axis=1), 1.5, axis=1); nn = norm(gaussian_filter1d(nn, 4, axis=1) + 1e-9); p = p + nn * (up * t)[..., None]; p = p + (gaussian_filter1d(p, 1.8, axis=1, mode='nearest') - p) * t[..., None] * np.clip((1 - np.abs(U)) / 0.12, 0, 1)[..., None]
        return p
    n0 = len(pc.obs); pl = Plate(None, 0, 0, 0, 0, 0, None, 64, 8, center=(0, 0.004, 1.47), pos=pos); panel(pc, pl, mat, None, th=th, inner=mat, edge='RTL' if gap else 'T', r=r, trim=trim or mat, keep=lambda d: d.startswith(('neck', 'spine_05', 'spine_04')), smooth=12)
    # the foot moves with the garment it is sewn to, the top with the neck
    CW = getattr(cloth, 'W', None); CW = weights(cloth.P, cloth.F, 8) if CW is None else CW; p = pl.P.reshape(-1, 3); d, i = cKDTree(cloth.P).query(p, k=4); w = 1 / (d + 0.003) ** 2; w /= w.sum(1, keepdims=True); foot = (CW[i] * w[..., None]).sum(1)
    nr, nc = pl.P.shape[:2]; t = 1 - smooth01((np.repeat(np.linspace(0, 1, nr), nc) - 0.15) / 0.75)[:, None]; pl.W = foot * t + pl.W * (1 - t)
    for ob in pc.obs[n0:]: follow(ob, pl)
    return pl


def p0_(U, V, ip, N, h, lean, neck_off, gap):
    q = (180 + U * (180 - gap) + 180) % 360 - 180; lo = np.stack([ip(q, c) for c in range(3)], -1); r_ = norm((lo - (0, 0.004, 0)) * (1, 1, 0)); front = np.clip((np.cos(np.radians(q)) - 0.7) / 0.3, 0, 1); lev = smooth01((0.45 - np.cos(np.radians(q))) / 1.2); zt = lo[..., 2] * (1 - lev) + 0.5 * (lo[..., 2] + 1.488 + np.sqrt((lo[..., 2] - 1.488) ** 2 + 0.016 ** 2)) * lev + h * (1 - 0.12 * front)      # level at the nape
    hi = N.at(q, np.clip(zt, 1.475, 1.56), neck_off + lean + 0.008 * front); hi[..., 2] = zt; w = V[..., None]; return lo * (1 - w) + hi * w - r_ * (0.003 * np.sin(np.pi * w))
