"""Bow: right hand takes the lower limb, which sticks up over her shoulder, brings it round to the front, the left hand takes the grip."""
from kit import *; from kit import _S
import draw
P = 'Bow_T1_Common'; HARNESS = 'Bow'; N = 62; S = -.30; B = Matrix(ST[P]); LEFT = _S @ Matrix(((1, 0, 0, 0), (0, -1, 0, 0), (0, 0, -1, 0), (0, 0, 0, 1))) @ _S
o = lambda: on(P, S, 0); near = o(); near.translation += Vector((-.05, .06, .03)); off = o(); off.translation += Vector((-.05, .08, .06))
END_L = frame_l((.16, -.30, 1), (.35, -1, -.1), (.40, -.20, 1.05))
K = warp(draw.K, [(0, 0), (13, 14), (20, 22), (30, 34), (51, 61)])
K.update(
    pitch=[(0, 1), (7, 6), (14, 7), (22, -4), (32, 5), (42, 3), (61, 2)], roll=[(0, 0), (14, 8), (22, 12), (32, 0), (61, 0)],
    yaw=[(0, 0), (4, 3), (14, -14), (22, 0), (32, 8), (42, -8), (61, 0)], head_yaw=[(0, 0), (6, -8), (14, 12), (22, 0), (33, -4), (44, 10), (61, 0)],
    head_pitch=[(0, 0), (8, 4), (22, 2), (33, 10), (44, 4), (61, 0)],
    hip_z=[(0, -.03), (7, -.05), (14, -.045), (22, -.03), (33, -.05), (61, -.035)],
    hand_r=[(0, draw.IDLE_R), (3, bare((.1, -1, 0), (-.05, -.35, -1), (-.36, -.14, .95))), (6, bare((.45, -.7, -.5), (.2, -.75, .1), (-.40, -.23, 1.27))),
            (10, bare((.72, -.1, -.68), (.6, .3, .7), (-.41, -.05, 1.60))), (13, near), (14, o()), (16, o()), (19, off),
            (22, frame((.40, .60, -.60), (.65, -.2, .6), (-.43, .06, 1.82))), (25, frame((.20, .95, .15), (.3, -.6, .7), (-.42, -.10, 1.80))),
            (28, frame((.10, .45, .90), (.2, -.95, .3), (-.36, -.28, 1.58))), (32, frame((.24, -.12, 1), (.2, -1, .0), (-.17, -.40, 1.24))),
            (36, frame((.22, -.10, 1), (.25, -1, 0), (-.03, -.40, 1.12))), (43, frame((.20, -.14, 1), (.3, -1, 0), (.00, -.40, 1.10))),
            (47, bare((.1, -.6, .8), (.3, -.8, -.6), (-.12, -.33, .98))), (61, draw.IDLE_R)],
    fist_r=[(0, .18), (6, .05), (12, 0), (15, 1), (42, 1), (46, .1), (61, .18)],
    hand_l=[(0, draw.IDLE_L), (14, frame_l((-.3, -.9, .2), (.32, -.8, -.7), (.39, -.23, 1.02))), (24, frame_l((-.2, -.7, .6), (.1, -.9, -.4), (.34, -.30, 1.08))), (61, END_L)],
    fist_l=[(0, .18), (20, .1), (37, .05), (41, 1), (61, 1)],
    elbow_l=[(0, (.5, 1, 0)), (25, (1, .3, -.5)), (45, (1, .2, -.6)), (61, (.7, 1, -.1))],
)
TRACKS = {P: [(0, 'back', B, 0), (15, 'r', spin(S), 1), (41, 'l', LEFT, 4)]}
TO_L = LEFT.inverted() @ HOLD_L.inverted() @ GRIP_L          # the left hand's place round a bow standing at M
def swing_out(M, w):
    """Away from her thigh, the lower limb forward."""
    p = M.translation.copy(); M = Matrix.Rotation(rad(-24) * w, 4, 'Y') @ Matrix.Rotation(rad(-22) * w, 4, 'X') @ M; M.translation = p + Vector((.05, -.05, .05)) * w; return M
def exact(c, a=32, b=41, out=52):
    """The left hand comes to the grip while the right still holds the bow, then carries it."""
    g = [m.copy() for m in c['hand_l']]
    for f in range(N):
        m = c['hand_r'][min(f, 43)] @ FLIP @ spin(S) @ TO_L; w = ease((f - a + 6) / 12) if f <= b else ease((out - f) / (out - b))
        if a - 6 < f < out: c['hand_l'][f] = mix(g[f], m, w)
    # clear of her thigh on the way out to the side
    for f in range(b, out + 4): c['hand_l'][f] = swing_out(c['hand_l'][f], math.sin(math.pi * (f - b) / (out + 4 - b)))
    return c
