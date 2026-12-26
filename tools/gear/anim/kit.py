"""The other weapons' moves: what the hands hold and when. A move file has K (hand-set keys), N, and TRACKS:
  {piece: [(frame, holder, where, frames), ...]}   holder 'back', 'r' or 'l'
At each line the piece is handed to that holder without moving (it keeps its place in the world), then glides to its own place there in so many frames.
Unreal does the same with AN_HoldWeapon, so what is seen here is what the game shows."""
from rig import *
import rig
ST = json.load(open(OUT + '/stow.json')); GEAR = json.load(open('/home/user/gear/unreal/gear.json'))
FLIP = Matrix.Rotation(math.pi, 4, 'Z')
HOLD_R = GRIP_R @ FLIP
# Weapon_L on hand_l, read in Unreal: loc (7.3768, -2.6308, -0.8430) cm, pitch 13.594 yaw -0.473 roll -10.696
def ue_rot(p, y, r):
    p, y, r = map(rad, (p, y, r)); sp, cp, sy, cy, sr, cr = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(r), math.cos(r)
    X = (cp * cy, cp * sy, sp); Y = (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp); Z = (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp)
    return Matrix(((X[0], Y[0], Z[0], 0), (X[1], Y[1], Z[1], 0), (X[2], Y[2], Z[2], 0), (0, 0, 0, 1)))
_S = Matrix.Diagonal((1, -1, 1, 1)); _L = ue_rot(13.594482, -0.472972, -10.695804); _L.translation = Vector((.07376838, -.02630825, -.00842957))
HOLD_L = _S @ _L @ _S


def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def mix(a, b, t):
    q = a.to_quaternion().slerp(b.to_quaternion(), t); M = q.to_matrix().to_4x4(); M.translation = a.translation.lerp(b.translation, t); return M
def spin(s, turn=0):
    """The place in the fist when it holds the shaft s metres from the middle of the grip (+ toward the head), turned so many degrees."""
    return Matrix.Rotation(rad(turn), 4, 'Z') @ Matrix.Translation((0, 0, -s))
def on(piece, s=0, turn=0):
    """Right hand key: the fist round a piece on her back, as spin(s, turn) holds it."""
    return Matrix(ST[piece]) @ spin(s, turn).inverted() @ FLIP


def shield_place(piece, up_roll=0):
    """Where a shield sits in Weapon_L when the forearm is straight behind the fist (same sums as 6_hand_check.py)."""
    g = [x / 100 for x in GEAR[piece]['sockets']['Grip']]; L = _L
    if '_T1_' in piece:
        fy = Vector((.42, .906, 0)).normalized(); x = Vector((0, 0, 1)); x = (x - fy * x.dot(fy)).normalized(); z = x.cross(fy); o = fy * .041
    else:
        u = L.to_3x3().inverted() @ Vector((1, 0, 0)); wrist = L.inverted() @ Vector((0, 0, 0))
        out = Vector((0, 1, 0)); out = (out - u * out.dot(u)).normalized(); c, sn = math.cos(rad(8.5)), math.sin(rad(8.5)); up = (-u).cross(out)
        x, fy, z = -u * c + out * sn, out * c + u * sn, up; o = wrist + u * .055 - out * .015 - x * g[0] - fy * g[1] - z * g[2]
    M = Matrix(((x.x, fy.x, z.x, o.x), (x.y, fy.y, z.y, o.y), (x.z, fy.z, z.z, o.z), (0, 0, 0, 1)))
    return _S @ M @ _S
def bow_place(): return _S @ Matrix(((1, 0, 0, 0), (0, -1, 0, 0), (0, 0, -1, 0), (0, 0, 0, 1))) @ _S


def play(R, mv, K=None):
    """Solve every frame. Returns [(bones, chest, stretch, {piece: world matrix})]."""
    c = channels(mv.K, mv.N)
    if hasattr(mv, 'exact'): c = mv.exact(c)
    out = []; st = {}
    for f in range(mv.N):
        k = {n: v[f] for n, v in c.items()}; W, C, s = R.solve(k); s = dict(s, twist_r=k['twist_r'], twist_l=k['twist_l'])
        base = dict(back=C, r=W['hand_r'] @ HOLD_R, l=W['hand_l'] @ HOLD_L); M = {}
        for p, ev in mv.TRACKS.items():
            if f == 0: st[p] = [ev[0][1], ev[0][2], ev[0][2], 0, 1]
            cur = lambda: base[st[p][0]] @ mix(st[p][1], st[p][2], ease((f - st[p][3]) / st[p][4]))
            for fr, hold, where, n in ev[1:]:
                if fr == f: st[p] = [hold, base[hold].inverted() @ cur(), where, f, max(1, n)]
            M[p] = cur()
        for p, (parent, rel) in getattr(mv, 'FIXED', {}).items(): M[p] = base[parent] @ rel
        out.append((W, C, s, M, c))
    return out


def warp(K, ks):
    """The same keys on another clock: ks = [(old frame, new frame), ...]."""
    a, b = zip(*ks); return {n: [(float(np.interp(f, a, b)), v) for f, v in v_] for n, v_ in K.items()}


FL = frame_l((0, 0, 1), (1, 0, 0), (0, 0, 0))
def second_hand(c, f0, f1, s, ang, rel=lambda f: Matrix(), ease_in=5, ease_out=6):
    """The left hand closes round the shaft s metres from the grip during f0..f1; ang = which way its fingers point round the shaft."""
    for f in range(len(c['hand_l'])):
        w = ease((f - f0 + ease_in) / ease_in) if f < f0 else ease((f1 + ease_out - f) / ease_out) if f > f1 else 1
        if w > 0: c['hand_l'][f] = mix(c['hand_l'][f], c['hand_r'][f] @ FLIP @ rel(f) @ Matrix.Translation((0, 0, s)) @ Matrix.Rotation(rad(ang), 4, 'Z') @ FL, w)
    return c
def back_to_front(K, ks):
    """A move played the other way round on a new clock: ks = [(old frame, new frame), ...] with old frames falling."""
    a, b = zip(*sorted(ks)); return {n: sorted([(float(np.interp(f, a, b)), v) for f, v in v_], key=lambda q: q[0]) for n, v_ in K.items()}
BODY_KEYS = ('hip_x', 'hip_y', 'hip_z', 'hip_yaw', 'hip_pitch', 'hip_roll', 'yaw', 'pitch', 'roll', 'head_yaw', 'head_pitch', 'head_roll', 'clav_r_up', 'clav_r_fwd', 'clav_l_up', 'clav_l_fwd')
