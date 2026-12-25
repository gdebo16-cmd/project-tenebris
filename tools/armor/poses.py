"""Test poses for Umbria's skeleton (checks only, not animation). Poses are turns about joints in world axes."""
import numpy as np
from fit import B, BONES, BI, HEAD, norm

PAR = B['parent']


def rot(axis, deg):
    a = norm(np.asarray(axis, float)); t = np.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def between(a, b):
    a, b = norm(a), norm(b); v = np.cross(a, b); s = np.linalg.norm(v)
    return np.eye(3) if s < 1e-8 else rot(v / s, np.degrees(np.arctan2(s, a @ b)))


class Pose:
    def __init__(s): s.turn = {}; s.aim = {}; s.move = np.zeros(3)

    def solve(s):
        """4x4 per bone taking rest points to posed points."""
        G = np.zeros((len(BONES), 4, 4))
        for i, b in enumerate(BONES):
            P = G[PAR[i]] if PAR[i] >= 0 else np.block([[np.eye(3), s.move[:, None]], [np.zeros((1, 3)), 1]])
            Rm = np.eye(3); j = HEAD[b]
            if b in s.aim:
                child, d = s.aim[b]; cur = P[:3, :3] @ (HEAD[child] - j); W = between(cur, d); Rm = P[:3, :3].T @ W @ P[:3, :3]
            if b in s.turn:
                for ax, dg in s.turn[b]: Rm = rot(ax, dg) @ Rm
            D = np.eye(4); D[:3, :3] = Rm; D[:3, 3] = j - Rm @ j
            G[i] = P @ D
        return G


X, Y, Z = np.eye(3)


def spine(p, bend=0, twist=0, side=0):
    for b in ('spine_01', 'spine_02', 'spine_03', 'spine_04', 'spine_05'):
        p.turn[b] = [(X, bend / 5), (Z, twist / 5), (Y, side / 5)]


def fist(p, sides='lr', k=1.0):
    from shells import dorsal
    for s in sides:
        m = np.array([1 if s == 'l' else -1, 1, 1])
        w, n = HEAD['hand_l'], dorsal()
        for f in ('index', 'middle', 'ring', 'pinky'):
            d = norm(HEAD[f'{f}_02_l'] - HEAD[f'{f}_01_l']); ax = np.cross(n, d)          # curl: from back of hand toward palm
            for i, dg in ((1, 62), (2, 75), (3, 45)):
                a = ax * m; p.turn[f'{f}_0{i}_{s}'] = [(a, dg * k * (1 if s == 'l' else -1))]


def make(name):
    p = Pose()
    if name == 'stand': return p
    if name == 'raised':
        for s, q in (('l', 1), ('r', -1)):
            p.turn['clavicle_' + s] = [(Y, -24 * q)]
            p.aim['upperarm_' + s] = ('lowerarm_' + s, (0.32 * q, -0.10, 0.94)); p.aim['lowerarm_' + s] = ('hand_' + s, (-0.10 * q, -0.30, 0.95))
    if name in ('windup', 'windupb'):
        spine(p, 4, -32); p.turn['head'] = [(Z, 25)]
        p.turn['clavicle_r'] = [(Y, 20)]
        p.aim['upperarm_r'] = ('lowerarm_r', (-0.55, 0.10, 0.80)); p.aim['lowerarm_r'] = ('hand_r', (0.35, 0.55, 0.75))
        p.aim['upperarm_l'] = ('lowerarm_l', (0.35, -0.80, 0.10)); p.aim['lowerarm_l'] = ('hand_l', (-0.45, -0.75, 0.45))
        legs(p, (28, 30), (-22, 22)); fist(p)
    if name == 'swing':
        spine(p, 16, 34); p.turn['head'] = [(Z, -22)]
        p.turn['clavicle_r'] = [(Z, 14)]
        p.aim['upperarm_r'] = ('lowerarm_r', (0.42, -0.78, -0.42)); p.aim['lowerarm_r'] = ('hand_r', (0.85, -0.35, -0.30))
        p.aim['upperarm_l'] = ('lowerarm_l', (0.70, 0.45, -0.50)); p.aim['lowerarm_l'] = ('hand_l', (0.55, -0.10, -0.75))
        legs(p, (58, 62), (-26, 14)); p.move = np.array([0, 0, -0.10]); fist(p)
    if name == 'crouch':
        spine(p, 30); p.turn['neck_01'] = [(X, -22)]
        for s, q in (('l', 1), ('r', -1)):
            p.aim['upperarm_' + s] = ('lowerarm_' + s, (0.35 * q, -0.55, -0.75)); p.aim['lowerarm_' + s] = ('hand_' + s, (-0.25 * q, -0.95, 0.10))
        legs(p, (98, 118), (72, 122)); p.move = np.array([0, 0.05, -0.40]); fist(p)
    if name == 'run':
        spine(p, 10, 10)
        p.aim['upperarm_l'] = ('lowerarm_l', (0.25, 0.55, -0.80)); p.aim['lowerarm_l'] = ('hand_l', (0.10, -0.85, -0.10))
        p.aim['upperarm_r'] = ('lowerarm_r', (-0.25, -0.55, -0.80)); p.aim['lowerarm_r'] = ('hand_r', (0.15, -0.70, 0.65))
        legs(p, (62, 78), (-24, 48)); fist(p, k=0.6)
    if name == 'reach':        # arms straight forward and crossed a little: worst case for shoulders on the breastplate
        for s, q in (('l', 1), ('r', -1)):
            p.turn['clavicle_' + s] = [(Z, -14 * q)]
            p.aim['upperarm_' + s] = ('lowerarm_' + s, (-0.05 * q, -1.0, 0.0)); p.aim['lowerarm_' + s] = ('hand_' + s, (-0.45 * q, -0.9, 0.1))
        fist(p)
    return p


def legs(p, l, r):
    for s, (hip, knee) in (('l', l), ('r', r)):
        p.turn['thigh_' + s] = [(X, -hip), (Y, -6 if s == 'l' else 6)]
        p.turn['calf_' + s] = [(X, knee)]
        p.turn['foot_' + s] = [(X, -max(-25, min(35, (knee - hip) * 0.7)))]


POSES = ('stand', 'raised', 'windup', 'swing', 'crouch', 'run', 'reach')


def skin(v, J, W, G):
    vh = np.c_[v, np.ones(len(v))]; out = np.zeros((len(v), 3))
    for k in range(J.shape[1]):
        out += W[:, k:k + 1] * np.einsum('nij,nj->ni', G[J[:, k]][:, :3], vh)
    return out


def groups(ob, k=6):
    """Vertex groups of a Blender object as index and weight arrays."""
    ids = [BI[g.name] for g in ob.vertex_groups]; n = len(ob.data.vertices); J = np.zeros((n, k), int); W = np.zeros((n, k))
    for v in ob.data.vertices:
        for q, g in enumerate(sorted(v.groups, key=lambda g: -g.weight)[:k]): J[v.index, q] = ids[g.group]; W[v.index, q] = g.weight
    return J, W / np.maximum(W.sum(1, keepdims=True), 1e-9)
