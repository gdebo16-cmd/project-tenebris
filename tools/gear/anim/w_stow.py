"""Sword home first, then the shield goes on top of it."""
from kit import *
import w_draw as d, stow
SH, P, HARNESS = d.SH, d.P, d.HARNESS; N = 84; B, BS, LEFT = d.B, d.BS, d.LEFT
K = {n: list(v) for n, v in stow.K.items()}
L = back_to_front({n: d.K[n] for n in ('hand_l', 'elbow_l', 'fist_l', 'clav_l_up', 'clav_l_fwd')}, [(61, 34), (42, 40), (31, 45), (25, 51), (21, 56), (17, 61), (13, 65), (11, 67), (8, 71), (4, 76), (0, 83)])
for n, v in L.items(): K[n] = [(0, v[0][1])] + v
K['fist_l'] = [(0, 1), (66, 1), (69, .05), (75, .1), (83, .18)]
K['yaw'] = [(0, 4), (12, 9), (24, 0), (38, -13), (48, -4), (64, 12), (74, 4), (83, 0)]; K['roll'] = [(0, 0), (12, 2), (26, 12), (38, 8), (50, 0), (64, -5), (83, 0)]
K['head_yaw'] = [(0, -5), (10, -4), (20, -22), (30, -34), (38, -14), (50, 10), (62, 14), (74, 0), (83, 0)]
TRACKS = {P: [(0, 'r', Matrix(), 0), (41, 'back', B, 2)], SH: [(0, 'l', LEFT, 0), (46, 'l', d.KEEP, 14), (65, 'back', BS, 3)]}
FIXED = d.FIXED; exact = stow.exact
