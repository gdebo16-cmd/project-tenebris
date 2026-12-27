"""Bow back over the shoulder: the left hand gives it to the right, which hangs it into the clips."""
from kit import *
import b_draw as d, stow
P = d.P; HARNESS = d.HARNESS; N = 70; B = d.B; S = d.S; T0 = 61
TIME = [(61, 0), (47, 11), (43, 15), (36, 21), (32, 25), (28, 30), (25, 34), (22, 38), (19, 42), (16, 47), (14, 50), (10, 54), (6, 58), (3, 63), (0, 69)]
K = back_to_front(d.K, TIME); K.update({n: v for n, v in warp(stow.K, [(0, 0), (12, 22), (24, 34), (38, 47), (42, 51), (65, 69)]).items() if n in BODY_KEYS and n not in ('yaw', 'head_yaw')})
K['yaw'] = [(0, 0), (14, -6), (24, 8), (36, 0), (47, -13), (58, -3), (69, 0)]; K['head_yaw'] = [(0, 0), (14, 8), (24, 0), (36, -30), (47, -14), (58, 4), (69, 0)]
K['fist_r'] = [(0, .18), (12, .1), (16, 1), (49, 1), (52, .1), (60, .05), (69, .18)]; K['fist_l'] = [(0, 1), (17, 1), (21, .05), (40, .2), (69, .18)]
TRACKS = {P: [(0, 'l', d.LEFT, 0), (17, 'r', spin(S), 4), (48, 'back', B, 3)]}
def exact(c, a=8, b=17, out=28):
    g = [m.copy() for m in c['hand_l']]
    for f in range(N):
        m = c['hand_r'][max(f, 15)] @ FLIP @ spin(S) @ d.TO_L; w = ease((f - a + 6) / (b - a + 6)) if f <= b else ease((out - f) / (out - b))
        if a - 6 < f < out: c['hand_l'][f] = mix(g[f], m, w)
    for f in range(0, b): c['hand_l'][f] = d.swing_out(c['hand_l'][f], math.sin(math.pi * f / b))
    return c
