"""Human castle SIGNATURE pieces (2026-12-16): what makes a human border wall read as human even in grey ashlar.
python signature.py <outdir> [name filters]     Metres, FBX at true size. Uses the dwarf castle's helper library (lib.py).
- HC_Machicolation_4m : stepped-corbel overhang with floor slots to drop things through, crenellated outer parapet. Sits on a wall top
  (pivot at the wall top, centre of thickness, outside = -y, 4 m long like the dwarf/orc bays; stack on a 3 m thick human wall bay pair).
- HC_Gate_Heraldry    : heater shield with a chevron and three roundels in a carved stone frame, two banner poles with pennants. Pivot: bottom
  centre of the gate arch's outer face, facing -y. Hang over the gate.
- HC_Portcullis_Grille: iron-banded grille with pointed bars in a stone surround, 4 m wide x 5 m high. Pivot bottom centre, faces -y."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dwarf'))
from lib import *
import lib

bpy.ops.wm.read_factory_settings(use_empty=True)
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = args[0] if args else '/tmp/hsig'
ONLY = args[1:] or None
ASH = dict(ch=(.28, .36), ln=(.55, .9), res=.25)        # even ashlar: the human look is TIDY courses


def machicolation():
    TH = 3.0; W = 4.0; yo = -TH / 2
    for i in range(5):                                    # corbel stacks under the overhang, 5 per 4 m
        x = .4 + i * .8
        for k, (z0, z1, p) in enumerate(((-.9, -.6, .2), (-.6, -.3, .4), (-.3, 0, .6))):
            box('stone', (x, yo - p / 2 + .1, (z0 + z1) / 2), (.36, p + .2, z1 - z0 - .01), bev=.025, tint=(R.uniform(.85, 1.05),) * 3)
    box('stone', (W / 2, yo - .3 + .1, .06), (W, .8, .12), bev=.02, tint=(.8,) * 3)         # floor of the overhang
    # the floor slots: a flagged strip leaving three slots, laid as separate slabs
    for i in range(4):
        box('stone', (.2 + i * 1.2 + .4, yo - .4, .16), (.8, .7, .1), bev=.02)
    # outer parapet on the overhang: ashlar wall with crenels
    holes = []
    for k in range(4):
        a = .2 + k * 1.0; holes.append((a, a + .55, (lambda u: 1.0), (lambda u: 99)))
    masonry(0, W, .12, 1.55, yo - .62, .3, holes, **ASH)
    for k in range(4):
        box('stone', (.2 + k * 1.0 + .5, yo - .62, 1.62), (.9, .36, .1), bev=.03)        # merlon caps
    masonry(0, W, .12, .6, yo + .3, .3, (), **ASH)


def heraldry():
    # stone frame
    box('stone', (0, 0, 2.2), (2.2, .24, 3.2), bev=.05, tint=(.9,) * 3)
    box('stone', (0, -.06, 2.2), (1.8, .2, 2.8), bev=.04, tint=(.75,) * 3)
    # heater shield: polygon extruded
    pts = [(-.7, 3.2), (.7, 3.2), (.7, 2.4), (.62, 1.8), (.3, 1.25), (0, 1.0), (-.3, 1.25), (-.62, 1.8), (-.7, 2.4)]
    t = bmesh.new(); vs = [t.verts.new((x, -.2, z)) for x, z in pts]; f = t.faces.new(vs)
    r = bmesh.ops.extrude_face_region(t, geom=[f]); mv = [v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(t, vec=(0, -.14, 0), verts=mv)
    bmesh.ops.bevel(t, geom=t.edges[:], offset=.025, segments=1)
    lib._commit('banner', t, (.65, .08, .06))
    # chevron and three roundels in gold
    for sx in (-1, 1):
        box('gold', ((sx * .33), -.37, 2.28), (.7, .06, .16), M=Matrix.Translation((sx * .33, -.37, 2.28)) @ Euler((0, math.radians(sx * 32), 0)).to_matrix().to_4x4(), bev=.02)
    for x, z in ((-.35, 2.95), (0, 2.95), (.35, 2.95), (0, 1.55)):
        lathe('gold', [(0, 0), (.14, 0), (.14, .05), (0, .05)], seg=14, c=(x, -.36, z)) if False else box('gold', (x, -.37, z), (.2, .06, .2), bev=.05)
    for sx in (-1, 1):                                     # banner poles and pennants
        box('timber', (sx * 1.25, -.2, 3.0), (.07, .07, 3.4), bev=.015)
        box('gold', (sx * 1.25, -.2, 4.75), (.1, .1, .14), bev=.04)
        quad('banner', [(sx * 1.25, -.2, 4.3), (sx * 1.25, -.2, 3.7), (sx * 1.25 + sx * 1.1, -.45, 3.95)], (.65, .08, .06))
        quad('banner', [(sx * 1.25, -.2, 3.7), (sx * 1.25, -.2, 4.3), (sx * 1.25 + sx * 1.1, -.45, 3.95)], (.65, .08, .06))


def grille():
    W, H = 4.0, 5.0
    for sx in (-1, 1):
        box('stone', (sx * (W / 2 + .35), 0, H / 2), (.7, .8, H + .6), bev=.04, tint=(.9,) * 3)
    box('stone', (0, 0, H + .35), (W + 1.7, .8, .7), bev=.05, tint=(.95,) * 3)
    n = 13
    for i in range(n):
        x = -W / 2 + .15 + i * (W - .3) / (n - 1)
        box('iron', (x, -.1, H / 2 - .1), (.07, .07, H - .1), bev=.01)
        lathe('iron', [(0, H - .15), (.05, H - .15), (0, H + .05)], seg=4, c=(x, -.1, 0)) if False else box('iron', (x, -.1, H - .05), (.05, .05, .24), bev=.015)
    for z in (.6, 1.8, 3.0, 4.2):
        box('iron', (0, -.17, z), (W - .1, .06, .14), bev=.02)
    for z in (.6, 1.8, 3.0, 4.2):
        for i in range(0, n, 2):
            x = -W / 2 + .15 + i * (W - .3) / (n - 1)
            box('iron', (x, -.21, z), (.1, .03, .1), bev=.012)


PIECES = [('HC_Machicolation_4m', machicolation), ('HC_Gate_Heraldry', heraldry), ('HC_Portcullis_Grille', grille)]
MATS = {
    'stone': mat('M_Human_Stone', (.30, .29, .27), .85, bump=.7, scale=3.0),
    'iron': mat('M_Human_Iron', (.04, .04, .045), .5, metal=.8, bump=.2),
    'timber': mat('M_Human_Timber', (.12, .08, .05), .7, grain=(1.2, 1.2, 1.2), bump=.3, scale=5),
    'banner': mat('M_Human_Banner', (.55, .06, .05), .8, bump=.1),
    'gold': mat('M_Human_Gold', (.85, .62, .2), .35, metal=1.0, bump=.1),
}
if __name__ == '__main__':
    run(PIECES, MATS, OUT, 'exterior', ONLY)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'signature.blend'))
