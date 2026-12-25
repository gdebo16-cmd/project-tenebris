"""Spear back into its clips: the fist runs up the shaft, the point swings up, the shaft drops in behind her shoulder."""
from kit import *
import s_draw as d, stow
P = d.P; HARNESS = d.HARNESS; N = 70; B = d.B
TIME = [(57, 0), (47, 7), (37, 14.5), (33, 19), (28, 25), (24, 31), (20, 38), (17, 45), (15, 49), (11, 54), (8, 58), (4, 63), (0, 69)]
K = back_to_front(d.K, TIME); K.update({n: v for n, v in warp(stow.K, [(0, 0), (38, 46), (42, 50), (65, 69)]).items() if n in BODY_KEYS})
K['fist_r'] = [(0, 1), (8, 1), (11, .75), (24, .75), (28, 1), (48, 1), (52, .1), (60, .05), (69, .18)]
TRACKS = {P: [(0, 'r', Matrix(), 0), (10, 'r', d.GOT, 17), (46, 'back', B, 3)]}
