"""Great sword back over the shoulder into its hooks."""
from kit import *
import g_draw as d, stow
P = d.P; HARNESS = d.HARNESS; N = 72; HOME = 48; LET_GO = 50; B = d.B
TIME = [(61, 0), (50, 7), (42, 12), (38, 15), (34, 19), (31, 22), (28, 26), (24, 31), (20, 38), (17, 45), (15, 50), (11, 55), (7, 59), (3, 65), (0, 71)]
K = back_to_front(d.K, TIME); K.update({n: v for n, v in warp(stow.K, [(0, 0), (38, 47), (42, 51), (65, 71)]).items() if n in BODY_KEYS})
K['fist_r'] = [(0, 1), (49, 1), (53, .1), (60, .05), (71, .18)]
def exact(c): return second_hand(c, 9, 15, -.13, -80, ease_out=8)
TRACKS = {P: [(0, 'r', Matrix(), 0), (47, 'back', B, 3)]}
