"""Umbria's skeleton for keying moves by hand: the poses come from a move file (draw.py, stow.py), this turns them into bones.
Body axes in rest pose, metres: +X her left, +Y behind her, +Z up. Angles in degrees: yaw + = turn left, pitch + = lean forward, roll + = lean left.
Hand keys are written as if her chest stood in rest pose, so a hand on the sword stays on the sword whatever her back does."""
import os, sys, json, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lib import *
from mathutils import Quaternion
from scipy.interpolate import PchipInterpolator, Akima1DInterpolator
from scipy.spatial.transform import Rotation, RotationSpline
BODY = 'Umbria_Body.fbx'; OUT = 'out'
rad = math.radians
FING = ('index', 'middle', 'ring', 'pinky')


def frame(t, f, pos):
    """A right hand's place: t = where the thumb side (and the blade) points, f = where the fingers point, pos = middle of the grip."""
    t = Vector(t).normalized(); f = Vector(f); f = (f - t * f.dot(t)).normalized()
    x, z = -f, t; y = z.cross(x)
    M = Matrix(((x.x, y.x, z.x, 0), (x.y, y.y, z.y, 0), (x.z, y.z, z.z, 0), (0, 0, 0, 1))); M.translation = Vector(pos)
    return M


BARE_R = Matrix.Translation((-0.088, -0.034, 0.004))        # from the hand bone to the middle of the empty fist
# where the game holds a sword: the Weapon_R socket on hand_r, read in Unreal 2026-12-24 (its Y axis is mirrored here)
_S = Matrix.Diagonal((1, -1, 1, 1))
_W = Matrix(((-0.9720, 0.0355, -0.2324, -0.073788), (0.0081, -0.9829, -0.1839, 0.026310), (-0.2349, -0.1806, 0.9551, 0.008432), (0, 0, 0, 1)))
WEAPON_R = (_S @ _W @ _S).to_quaternion().to_matrix().to_4x4(); WEAPON_R.translation = (_S @ _W @ _S).translation
GRIP_R = WEAPON_R @ Matrix.Rotation(math.pi, 4, 'Z')


def bare(t, f, pos):
    """Like frame(), for the right hand without a sword: t and f are the hand's own directions."""
    return frame(t, f, pos) @ BARE_R.inverted() @ GRIP_R
def frame_l(t, f, pos):
    """Left hand: its bones are mirrored, so +X runs to the fingers and -Z to the thumb."""
    t = Vector(t).normalized(); f = Vector(f); f = (f - t * f.dot(t)).normalized()
    x, z = f, -t; y = z.cross(x)
    M = Matrix(((x.x, y.x, z.x, 0), (x.y, y.y, z.y, 0), (x.z, y.z, z.z, 0), (0, 0, 0, 1))); M.translation = Vector(pos)
    return M


GRIP_L = Matrix.Translation((0.088, 0.034, -0.004))


class Rig:
    def __init__(s, lod=1):
        reset(); bpy.ops.import_scene.fbx(filepath=BODY)
        s.arm = [o for o in D.objects if o.type == 'ARMATURE'][0]
        for o in list(D.objects):
            if o.type == 'MESH' and not o.name.endswith(f'_LOD{lod}'): D.objects.remove(o, do_unlink=True)
        s.body = [o for o in D.objects if o.type == 'MESH'][0]
        s.A = s.arm.matrix_world.copy(); s.Ai = s.A.inverted()
        s.rest = {}
        for b in s.arm.data.bones:
            m = s.A @ b.matrix_local; q = m.to_3x3().normalized().to_4x4(); q.translation = m.translation; s.rest[b.name] = q
        s.par = {b.name: (b.parent.name if b.parent else None) for b in s.arm.data.bones}
        s.order = [b.name for b in s.arm.data.bones]
        for pb in s.arm.pose.bones: pb.rotation_mode = 'QUATERNION'

    def solve(s, k):
        """k: one frame's channels. Returns world matrices for every bone and how far each arm is stretched (1 = straight)."""
        W = {}; R = s.rest
        eul = lambda y, p, r: (Matrix.Rotation(rad(y), 4, 'Z') @ Matrix.Rotation(rad(p), 4, 'X') @ Matrix.Rotation(rad(r), 4, 'Y'))
        def turn(n, E):         # rotate a bone about its own joint, in body axes, on top of its parent
            P = s.par[n]; base = W[P] @ R[P].inverted() @ R[n]
            q = (E.to_3x3() @ base.to_3x3()).to_4x4(); q.translation = base.translation; W[n] = q
        p = R['pelvis'].copy(); q = (eul(k['hip_yaw'], k['hip_pitch'], k['hip_roll']).to_3x3() @ p.to_3x3()).to_4x4()
        q.translation = p.translation + Vector((k['hip_x'], k['hip_y'], k['hip_z'])); W['pelvis'] = q
        for i, w in zip(range(1, 6), (0.12, 0.2, 0.24, 0.24, 0.2)):
            turn(f'spine_0{i}', eul(k['yaw'] * w, k['pitch'] * w, k['roll'] * w))
        for n, w in (('neck_01', .3), ('neck_02', .3), ('head', .4)): turn(n, eul(k['head_yaw'] * w, k['head_pitch'] * w, k['head_roll'] * w))
        C = W['spine_04'] @ R['spine_04'].inverted()
        stretch = {}
        for sd, sg in (('r', -1), ('l', 1)):
            # up + = shrug, fwd + = shoulder forward
            turn(f'clavicle_{sd}', (C.to_3x3() @ (Matrix.Rotation(rad(k[f'clav_{sd}_up']) * -sg, 3, 'Y') @ Matrix.Rotation(rad(k[f'clav_{sd}_fwd']) * -sg, 3, 'Z')) @ C.to_3x3().inverted()).to_4x4())
            H = C @ k[f'hand_{sd}'] @ (GRIP_R if sd == 'r' else GRIP_L).inverted()
            P = s.par[f'upperarm_{sd}']; S = (W[P] @ R[P].inverted() @ R[f'upperarm_{sd}']).translation
            L1 = (R[f'lowerarm_{sd}'].translation - R[f'upperarm_{sd}'].translation).length; L2 = (R[f'hand_{sd}'].translation - R[f'lowerarm_{sd}'].translation).length
            v = H.translation - S; d = v.length; stretch[sd] = d / (L1 + L2)
            if d > 0.995 * (L1 + L2): H.translation = S + v * (0.995 * (L1 + L2) / d); v = H.translation - S; d = v.length
            u = v / d; pole = (C.to_3x3() @ Vector(k[f'elbow_{sd}'])); pole = (pole - u * pole.dot(u)).normalized()
            c = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d); E = S + u * L1 * c + pole * L1 * math.sqrt(max(0, 1 - c * c))
            d1, d2 = (E - S).normalized(), (H.translation - E).normalized(); z = -d1.cross(d2).normalized()
            for n, dr, o in ((f'upperarm_{sd}', d1, S), (f'lowerarm_{sd}', d2, E)):
                x = dr * sg; y = z.cross(x); W[n] = Matrix(((x.x, y.x, z.x, o.x), (x.y, y.y, z.y, o.y), (x.z, y.z, z.z, o.z), (0, 0, 0, 1)))
            W[f'hand_{sd}'] = H
            # the forearm shares the wrist's twist
            rel = W[f'lowerarm_{sd}'].to_3x3().inverted() @ H.to_3x3(); r0 = R[f'lowerarm_{sd}'].to_3x3().inverted() @ R[f'hand_{sd}'].to_3x3()
            q = (rel @ r0.inverted()).to_quaternion(); tw = 2 * math.atan2(q.x, q.w); tw = (tw + math.pi) % (2 * math.pi) - math.pi
            k[f'twist_{sd}'] = math.degrees(tw)
            for n, w in ((f'lowerarm_twist_01_{sd}', .66), (f'lowerarm_twist_02_{sd}', .33)):
                W[n] = W[f'lowerarm_{sd}'] @ Matrix.Rotation(tw * w, 4, 'X') @ R[f'lowerarm_{sd}'].inverted() @ R[n]
                W[n].translation = (W[f'lowerarm_{sd}'] @ R[f'lowerarm_{sd}'].inverted() @ R[n]).translation
            # fingers
            g = k[f'fist_{sd}']
            for fn in FING:
                par = f'{fn}_metacarpal_{sd}'; W[par] = W[f'hand_{sd}'] @ R[f'hand_{sd}'].inverted() @ R[par]
                for j, (a0, a1) in enumerate(((8, 58), (8, 62), (4, 34)), 1):
                    n = f'{fn}_0{j}_{sd}'; W[n] = W[par] @ R[par].inverted() @ R[n] @ Matrix.Rotation(rad(a0 + (a1 - a0) * g) * CURL, 4, 'Z'); par = n
            # legs: feet stay planted
            F = R[f'foot_{sd}'].copy(); piv = Vector((F.translation.x, F.translation.y, 0))
            T = Matrix.Translation(Vector((k[f'foot_{sd}_x'], k[f'foot_{sd}_y'], 0)) + piv) @ Matrix.Rotation(rad(k[f'foot_{sd}_yaw']), 4, 'Z') @ Matrix.Translation(-piv); F = T @ F
            S = (W['pelvis'] @ R['pelvis'].inverted() @ R[f'thigh_{sd}']).translation
            L1 = (R[f'calf_{sd}'].translation - R[f'thigh_{sd}'].translation).length; L2 = (R[f'foot_{sd}'].translation - R[f'calf_{sd}'].translation).length
            v = F.translation - S; d = min(v.length, 0.998 * (L1 + L2)); stretch['leg_' + sd] = v.length / (L1 + L2); u = v.normalized()
            pole = (T.to_3x3() @ Vector((sg * 0.12, -1, 0))); pole = (pole - u * pole.dot(u)).normalized()
            c = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d); E = S + u * L1 * c + pole * L1 * math.sqrt(max(0, 1 - c * c))
            r_th, r_ca = R[f'thigh_{sd}'], R[f'calf_{sd}']
            for n, a, b, o in ((f'thigh_{sd}', (E - S).normalized(), r_th, S), (f'calf_{sd}', (F.translation - E).normalized(), r_ca, E)):
                x = a * (-sg if True else 1) * (1 if (r_th.to_3x3().col[0].dot((r_ca.translation - r_th.translation)) > 0) == (-sg > 0) else -1)
                hz = u.cross(pole).normalized(); z0 = b.to_3x3().col[2]
                h0 = Vector((-1, 0, 0)); z = hz if z0.dot(h0) * hz.dot(h0) > 0 else -hz
                y = z.cross(x); W[n] = Matrix(((x.x, y.x, z.x, o.x), (x.y, y.y, z.y, o.y), (x.z, y.z, z.z, o.z), (0, 0, 0, 1)))
            W[f'foot_{sd}'] = F
        for n in s.order:
            if n not in W:
                P = s.par[n]; W[n] = W[P] @ R[P].inverted() @ R[n] if P else R[n]
        return W, C, stretch

    def put(s, W, fr):
        """Write one solved frame onto the skeleton as keys."""
        sc = 100.0
        for n in s.order:
            P = s.par[n]; pb = s.arm.pose.bones[n]
            loc = (s.rest[P].inverted() @ s.rest[n]) if P else s.rest[n]
            cur = (W[P].inverted() @ W[n]) if P else W[n]
            b = loc.inverted() @ cur; q = b.to_quaternion()
            if q.dot(pb.rotation_quaternion) < 0: q.negate()
            pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=fr)
            if n == 'pelvis': pb.location = b.translation * sc; pb.keyframe_insert('location', frame=fr)


CURL = 1


def channels(keys, n):
    """keys: {name: [(frame, value), ...]}. Smooth curves through hand-set keys; a flat key is a hold."""
    out = {}
    for name, ks in keys.items():
        f = np.array([a for a, _ in ks], float); fr = np.arange(n)
        if isinstance(ks[0][1], Matrix):
            P = np.array([list(v.translation) for _, v in ks]); Q = []
            for _, v in ks:
                q = v.to_quaternion(); q = [q.x, q.y, q.z, q.w]
                if Q and np.dot(Q[-1], q) < 0: q = [-a for a in q]
                Q.append(q)
            pos = np.stack([Akima1DInterpolator(f, P[:, i], method='makima')(np.clip(fr, f[0], f[-1])) for i in range(3)], 1)
            rot = RotationSpline(f, Rotation.from_quat(Q))(np.clip(fr, f[0], f[-1])).as_quat()
            r = []
            for p, q in zip(pos, rot):
                M = Quaternion((q[3], q[0], q[1], q[2])).to_matrix().to_4x4(); M.translation = Vector(p); r.append(M)
            out[name] = r
        elif isinstance(ks[0][1], (tuple, list)):
            V = np.array([v for _, v in ks], float)
            out[name] = list(np.stack([PchipInterpolator(f, V[:, i])(np.clip(fr, f[0], f[-1])) for i in range(3)], 1))
        else:
            v = np.array([v for _, v in ks], float)
            out[name] = list(PchipInterpolator(f, v)(np.clip(fr, f[0], f[-1]))) if len(ks) > 1 else [v[0]] * n
    return out
