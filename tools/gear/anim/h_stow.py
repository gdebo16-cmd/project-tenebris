"""Battle axe and hammer back over the shoulder: the fist slides to the end of the haft while the head swings behind her."""
from kit import *
import h_draw as d, stow
P = d.P; HARNESS = d.HARNESS; N = 72; B = d.B; S = d.S
TIME = [(59, 0), (49, 7), (41, 12), (37, 15), (34, 19), (31, 22), (28, 26), (24, 32), (20, 39), (17, 46), (15, 50), (11, 55), (7, 59), (3, 65), (0, 71)]
K = back_to_front(d.K, TIME); K.update({n: v for n, v in warp(stow.K, [(0, 0), (38, 47), (42, 51), (65, 71)]).items() if n in BODY_KEYS})
K['fist_r'] = [(0, 1), (12, 1), (16, .8), (26, .8), (30, 1), (49, 1), (53, .1), (60, .05), (71, .18)]
SLIDE = 16
def exact(c): return second_hand(c, 9, 15, -.20, -80, lambda f: mix(Matrix(), spin(S, 180), ease((f - 14) / SLIDE)), ease_out=8)
TRACKS = {P: [(0, 'r', Matrix(), 0), (14, 'r', spin(S, 180), SLIDE), (47, 'back', B, 3)]}
