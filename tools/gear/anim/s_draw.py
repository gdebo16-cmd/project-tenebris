"""Spear: she takes the shaft above her shoulder like a pole, lifts it off, lets the point fall forward and runs her fist back to the middle."""
from kit import *
import draw
P = 'Spear_T3_Arcane'; HARNESS = 'Haft'; N = 58; S = .52; B = Matrix(ST[P])
END = frame((-.10, -.90, -.38), (.03, .35, -1), (-.375, -.08, .93))
hold = Matrix(ST[P]) @ Matrix.Translation((0, 0, S)); t = hold.to_3x3() @ Vector((0, 0, 1)); at = lambda d=(0, 0, 0): frame(t, (.85, .5, .1), hold.translation + Vector(d)) @ Matrix.Rotation(rad(150), 4, 'Z')
TURN = math.degrees(math.atan2(*reversed((lambda m: (m[0][0], m[1][0]))((at() @ FLIP).to_3x3().inverted() @ Matrix(ST[P]).to_3x3()))))
GOT = spin(S, TURN)
tw = lambda M, a: M @ Matrix.Rotation(rad(a), 4, 'Z')          # the fist turned round the shaft
K = warp(draw.K, [(0, 0), (13, 14), (20, 22), (30, 36), (51, 57)])
K.update(
    hand_r=[(0, draw.IDLE_R), (4, bare((.1, -1, .2), (-.05, -.35, -1), (-.38, -.20, 1.02))), (8, bare((-.05, -.4, .9), (.1, -.9, -.1), (-.42, -.16, 1.45)) @ Matrix.Rotation(rad(-60), 4, 'Z')),
            (11, bare((-.25, -.1, .95), (.6, -.3, .1), (-.38, .06, 1.74)) @ Matrix.Rotation(rad(-135), 4, 'Z')), (14, at((-.02, -.03, 0))), (15, at()), (17, at()),
            (20, at((-.05, .07, .05))), (24, tw(frame((-.22, -.45, .87), (.9, .1, .3), (-.42, .03, 1.80)), -172)),
            (28, tw(frame((-.10, -.92, .35), (.65, -.3, .3), (-.46, -.14, 1.70)), -140)),
            (33, tw(frame((-.06, -.98, -.12), (.5, .1, -.8), (-.47, -.22, 1.42)), -60)),
            (37, frame((-.08, -.92, -.34), (.2, .3, -1), (-.27, -.27, 1.17))), (47, frame((-.10, -.92, -.32), (.05, .35, -1), (-.375, -.12, .95))), (57, END)],
    elbow_r=[(0, (-.5, 1, 0)), (8, (-1, -.2, -.5)), (14, (-1, -.3, -.7)), (24, (-1, -.1, -.9)), (33, (-1, -.6, -.7)), (36, (-1, -.5, .1)), (39, (-1, .1, .3)), (44, (-1, .7, .2)), (57, (-.5, 1, 0))],
    fist_r=[(0, .18), (8, .05), (13, 0), (16, 1), (24, 1), (28, .75), (38, .75), (42, 1), (57, 1)],
    clav_r_up=[(0, 0), (8, 14), (15, 30), (24, 30), (30, 16), (40, 0), (57, -1)],
    yaw=[(0, 0), (5, 3), (14, -12), (22, -8), (32, 16), (42, 6), (57, 3)],
    pitch=[(0, 1), (7, 5), (14, 4), (22, -5), (32, 10), (42, 5), (57, 3)],
    roll=[(0, 0), (14, 8), (22, 11), (32, 0), (57, 0)],
)
SLIDE = 14
TRACKS = {P: [(0, 'back', B, 0), (16, 'r', GOT, 1), (27, 'r', Matrix(), SLIDE)]}
