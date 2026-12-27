"""Battle axe and hammer: taken by the end of the haft behind the neck, swung over the shoulder; the fist slides up to the grip on the way down."""
from kit import *
import draw
HARNESS = 'Haft'; N = 60; PIECES = {'BattleAxe_T3_Arcane': -.19, 'Hammer_T2_Magical': -.12}; P = os.environ.get('PIECE', 'BattleAxe_T3_Arcane'); S = PIECES[P]
B = Matrix(ST[P]); o = lambda: on('BattleAxe_T3_Arcane', -.19, 180)
near = o(); near.translation += Vector((-.06, .06, .03))
off = o(); off.translation += Vector((-.05, .08, .08))
END = frame((-.12, -.84, -.50), (.03, .3, -1), (-.375, -.10, .93))
K = warp(draw.K, [(0, 0), (13, 15), (20, 24), (30, 37), (51, 59)])
K.update(
    pitch=[(0, 1), (7, 8), (15, 9), (24, -8), (30, 3), (37, 17), (47, 7), (59, 3)],
    hip_z=[(0, -.03), (8, -.06), (15, -.05), (24, -.03), (37, -.085), (49, -.05), (59, -.042)],
    hand_r=[(0, draw.IDLE_R), (3, bare((.1, -1, 0), (-.05, -.35, -1), (-.36, -.14, .95))), (7, bare((.45, -.7, -.5), (.2, -.75, .1), (-.40, -.23, 1.27))),
            (11, bare((.72, -.1, -.68), (.6, .3, .7), (-.38, -.02, 1.60))), (14, near), (15, o()), (17, o()), (20, off),
            (24, frame((.30, .62, -.55), (.75, -.2, .6), (-.36, .13, 1.86))),
            (28, frame((.15, .92, .30), (.3, -.6, .7), (-.38, -.04, 1.90))),
            (31, frame((.02, .35, .94), (0, -.95, .3), (-.36, -.28, 1.80))),
            (34, frame((-.05, -.62, .78), (0, -.8, -.6), (-.33, -.42, 1.55))),
            (37, frame((-.10, -.93, -.10), (0, .3, -1), (-.17, -.43, 1.13))), (41, frame((-.12, -.93, -.32), (0, .4, -.9), (-.20, -.36, 1.05))),
            (49, frame((-.12, -.84, -.46), (0, .35, -1), (-.37, -.12, .94))), (59, END)],
    fist_r=[(0, .18), (7, .05), (13, 0), (16, 1), (23, 1), (27, .8), (33, .8), (36, 1), (59, 1)],
)
SLIDE = 14
TRACKS = {P: [(0, 'back', B, 0), (16, 'r', spin(S, 180), 1), (22, 'r', Matrix(), SLIDE)]}
def exact(c): return second_hand(c, 37, 43, -.20, -80, lambda f: mix(spin(S, 180), Matrix(), ease((f - 22) / SLIDE)), ease_in=8)
