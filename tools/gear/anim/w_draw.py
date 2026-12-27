"""Long sword and shield together: the left hand slips in behind the shield at her side and swings it round onto the arm, while the right hand draws."""
from kit import *; from kit import _S
import draw
SH = os.environ.get('SHIELD', 'Shield_T2_Magical'); P = 'LongSword_T2_Magical'; HARNESS = 'LongSword'; DELAY = 8; N = 62
B = Matrix(ST[P]); BS = Matrix(ST[SH]); LEFT = shield_place(SH)
K = warp(draw.K, [(0, 0), (6, 9), (13, 21), (51, 59)])
strap = BS @ (_S @ (Vector(GEAR['Shield_T2_Magical']['sockets']['Grip']) / 100))
got = frame_l((1, -.10, -.15), (.05, -.12, -1), strap + Vector((.065, -.022, -.01)))
mv = lambda t, f, p: frame_l(t, f, p)
END_L = frame_l((.10, .1, 1), (-.55, -.85, -.05), (.24, -.36, 1.06))
K.update(
    hand_l=[(0, draw.IDLE_L), (4, mv((.7, -.7, .2), (.3, .3, -1), (.42, .02, .98))), (8, mv((1, -.3, .3), (-.1, .1, -1), (.36, .17, 1.12))), (11, got), (13, got),
            (17, mv((.98, -.1, .1), (.0, -.05, -1), (.30, .24, 1.19))), (21, mv((.70, -.45, .5), (.15, -.15, -1), (.52, .13, 1.17))),
            (25, mv((.4, -.3, 1), (.3, -.8, -.5), (.56, -.12, 1.15))), (31, mv((.15, 0, 1), (-.2, -.95, 0), (.40, -.36, 1.16))), (42, mv((.10, .05, 1), (-.5, -.85, -.05), (.26, -.38, 1.10))), (61, END_L)],
    elbow_l=[(0, (.5, 1, 0)), (8, (1, .3, .8)), (13, (1, .25, .8)), (17, (1, .3, .6)), (20, (1, .4, 0)), (27, (1, .4, -.6)), (61, (.9, .4, -.8))],
    fist_l=[(0, .18), (7, .1), (10, .05), (13, 1), (61, 1)],
    clav_l_up=[(0, 0), (11, 8), (20, 4), (30, 2), (61, 0)], clav_l_fwd=[(0, 0), (11, -16), (20, -8), (30, 8), (61, 0)],
    yaw=[(0, 0), (11, 12), (21, -10), (28, 0), (37, 16), (46, 8), (61, 4)], roll=[(0, 0), (11, -5), (21, 7), (28, 13), (36, 0), (46, -3), (61, 0)],
)
KEEP = HOLD_L.inverted() @ GRIP_L @ got.inverted() @ BS          # how the shield lies in the hand at the moment it is taken
TRACKS = {P: [(0, 'back', B, 0), (21, 'r', Matrix(), 3)], SH: [(0, 'back', BS, 0), (13, 'l', KEEP, 1), (17, 'l', LEFT, 13)]}
FIXED = {'Scabbard_LongSword_T2_Magical': ('back', Matrix(ST['Scabbard_LongSword_T2_Magical']))}
def exact(c):
    s = PchipInterpolator([21, 23, 25, 27], [0, 0, .11, .32])
    for f in range(21, 28): c['hand_r'][f] = draw.on(float(s(f)))
    return c
