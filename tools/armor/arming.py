"""What is worn UNDER the plate: a close padded jacket and hose, cut from the body itself so that they never leave it.
They follow the skin exactly (same weights), 5 to 6 mm out, inside the 13 to 17 mm the plates leave free."""
from lib import *
from fit import *
from fit import bj, bw, bv, bt, BONES
from wear import *
import wear
from armor import PIECES
import armor_mats as am
from leather import trim_mat
import scipy.sparse.csgraph

LOOK = {1: ((0.21, 0.155, 0.085), 'v', 0.030), 2: ((0.115, 0.016, 0.018), 'v', 0.028), 3: ((0.028, 0.029, 0.036), 'd', 0.034), 4: ((0.018, 0.034, 0.140), 'd', 0.030)}      # tan, wine, black, blue
HOSE = {1: (0.105, 0.075, 0.045), 2: (0.050, 0.030, 0.026), 3: (0.034, 0.035, 0.042), 4: (0.016, 0.028, 0.105)}


def materials(T):
    c, way, w = LOOK[T]
    return {'quilt': cloth_mat('quilt', c, 'linen', quilt=(way, w)), 'cloth': cloth_mat('cloth', HOSE[T], 'wool'), 'trim': trim_mat(T, rope=False), 'strap': cloth_mat('strap', tuple(x * 0.6 for x in c), 'linen', stitch=False), 'inner': cloth_mat('inner', tuple(x * 0.5 for x in c), 'linen', stitch=False)}


def whole_skin():
    """Body and head are two meshes that meet round the neckline: sewn into one here."""
    from fit import B
    fv, ft, fj, fw = B['face_v'], B['face_t'], B['face_j'], B['face_w']; low = fv[:, 2] < 1.56; ft = ft[low[ft].all(1)]
    fn_ = np.cross(fv[ft[:, 1]] - fv[ft[:, 0]], fv[ft[:, 2]] - fv[ft[:, 0]]); c_ = fv[ft].mean(1); out_ = c_ * (1, 1, 0); flip = (fn_ * out_).sum() < 0; print('neck turned', flip); ft = ft[:, ::-1] if flip else ft; V = np.vstack([bv, fv]); F = np.vstack([bt, ft + len(bv)]); W = np.zeros((len(V), len(BONES)), np.float32)
    for off, J, Q in ((0, bj, bw), (len(bv), fj, fw)):
        for k in range(J.shape[1]): np.add.at(W, (off + np.arange(len(J)), J[:, k]), Q[:, k])
    d, i = cKDTree(bv).query(fv); m = np.arange(len(V)); near = d < 0.0008; m[len(bv):][near] = i[near]; F = m[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; print('neck seam', near.sum())
    n = np.zeros_like(V); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for k in range(3): np.add.at(n, F[:, k], f)
    return V, F, W, norm(n + 1e-12)
_skin = []


def skin_part(keep, off, uv, it=6):
    """A layer of her own surface, lifted by off metres and softened. Only the one big connected part."""
    if not _skin: _skin.append(whole_skin())
    V, F, W, n = _skin[0]; f = F[keep(V[F].mean(1))]; k = len(V); G = sp.coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (k, k)); lab = sp.csgraph.connected_components(G, False)[1]; big = np.bincount(lab[f[:, 0]]).argmax(); f = f[lab[f[:, 0]] == big]
    u = np.unique(f); m = -np.ones(k, int); m[u] = np.arange(len(u)); c = Cloth(P=soft(V[u] + n[u] * off, list(m[f]), it, 0.5), F=list(m[f]), uv=uv); c.W0 = W[u] / W[u].sum(1, keepdims=True); return c


def clear(c, gap):
    """Never sink into her skin, neck included."""
    V, F, W, n = _skin[0]; t = tree(V, F); g_ = gap if callable(gap) else (lambda z: gap)
    for it in range(3):
        for k, p in enumerate(c.P):
            h, _n, f, d = t.find_nearest(Vector(p)); m = norm(n[F[f]].sum(0)); sd = float((p - np.array(h)) @ m)
            if sd < g_(p[2]): c.P[k] = p + m * (g_(p[2]) - sd)
        if it < 2: c.P = soft(c.P, c.F, 3, 0.4)


A, H = HEAD['lowerarm_l'], HEAD['hand_l']; FD = norm(H - A); FL = np.linalg.norm(H - A)
def along_arm(p): q = np.abs(p[:, [0]]) * (1, 0, 0) + p * (0, 1, 1); return (q - A) @ FD


def below_neck(p):
    """The jacket runs a little way up the neck as its own soft collar, higher at the nape than at the throat."""
    a = np.abs(np.degrees(np.arctan2(p[:, 0], -(p[:, 1] - 0.004)))); return (p[:, 2] < 1.484 + 0.040 * smooth01((a - 10) / 130) + 0.014 * np.exp(-((a - 88) / 34) ** 2)) | ((np.hypot(p[:, 0], p[:, 1] - 0.004) > 0.060) & (p[:, 2] < 1.540))


def jacket(pc, T):
    c = skin_part(lambda p: (p[:, 2] > 1.000) & below_neck(p) & ((np.abs(p[:, 0]) < 0.24) | (along_arm(p) < FL - 0.012)), 0.0062, limb_uv)
    n0 = len(c.P); c.smooth_chest(0.008); assert len(c.P) == n0
    L = max((l for l in loops_of(c.F) if c.P[l][:, 2].mean() > 1.4), key=len); c.P[L] = gaussian_filter1d(c.P[L], 4, axis=0, mode='wrap'); c.P = soft(c.P, c.F, 14, 0.5, np.abs(c.P[:, 0]) > 0.22); clear(c, 0.0050); c.add(pc, 'quilt', thick=0.0022, W=c.W0, flat=False, hem=0.022); edging(pc, c, lambda P: True, 'roll', r=0.0021, mat='strap')


def hose_cloth():
    c = skin_part(lambda p: (p[:, 2] < 1.020) & (p[:, 2] > 0.120) & (np.abs(p[:, 0]) < 0.30) & ((np.abs(p[:, 0]) < 0.24) | (p[:, 2] < 0.70)), 0.0042, leg_uv)
    c.P = soft(c.P, c.F, 45, 0.5, c.P[:, 2] < 0.70); clear(c, lambda z: 0.0034 + 0.0066 * smooth01((z - 0.905) / 0.030)); return c      # the waist goes over the jacket


def hose(pc, T): c = hose_cloth(); c.add(pc, 'cloth', thick=0.0016, W=c.W0, flat=False, hem=0.015); edging(pc, c, lambda P: True, 'roll', r=0.0018, mat='strap')


PIECES['ArmingJacket'] = (jacket, False); PIECES['ArmingHose'] = (hose, False)
