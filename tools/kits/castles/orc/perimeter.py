"""Orc PERIMETER pass (2026-12-16): the orc wall stair no longer looks like the human/dwarf block stair.
    python perimeter.py <fbx dir> [only-substring]
Same piece name, pivot and size as ext_walls.stair_wall(), so a reimport replaces it in place.
Orc stair = a ramp of cyclopean boulders (every step a different rough slab), a carved-relief cheek wall on the open side
(knotwork plait from hmap.py, the same Uron height-map method the orc interior uses) topped with tusks and a skull, and no timber rail."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import orc_castle as OC
from castle_lib import *
from carving import relief
from hmap import plait
import ext_walls as W
import ext_keep as K
from orc_kit import tusk


def stair_wall_new():
    P = Piece('SM_OrcC_Stair_Wall_12m')
    n = 24
    rs, run = 6.0 / n, 12.0 / n
    for seg in range(6):                                  # the mass under the stair: six big boulders, each a metre higher
        xa = seg * 2.0
        top = (seg + 1) * 1.0 - .15
        sh = P.r.uniform(.7, 1.0)
        P.blk((xa + 1.0, 0.0, top / 2), (2.1, 1.9, top), 'stone', bevel=.14, lump=.05, res=.35, wonky=.05, chips=.16, shade=(sh, sh, sh))
    for k in range(n):                                    # the treads: rough slabs laid on top, each a little different
        x0 = k * run + P.r.uniform(-.04, .04)
        wd = 1.8 + P.r.uniform(-.05, .2)
        sh = P.r.uniform(.75, 1.0)
        P.blk((x0 + run / 2, 0.0, (k + 1) * rs - .09), (run * 1.2, wd, .22), 'stone', bevel=.06, lump=.02, res=.35, wonky=.02, chips=.1, shade=(sh, sh, sh))
    # carved cheek wall on the open (-y) side: a rising rubble wall with plait panels, tusks on its top
    for seg in range(6):
        xa, xb = seg * 2.0, seg * 2.0 + 2.0
        top = (seg + 1) * 1.0 + .5
        sh = P.r.uniform(.75, 1.0)
        P.blk(((xa + xb) / 2, -1.02, top / 2), (2.04, .4, top), 'stone', bevel=.1, lump=.04, res=.35, wonky=.04, chips=.14, shade=(sh, sh, sh))
        relief(P, plait(190, min(60, top * 100 - 30), strands=3, seed=seg + 3), (xa + .05, -1.2, top - .1 - min(.6, top - .3)), (1, 0, 0), (0, 0, 1), (0, -1, 0), 1.9, min(.6, top - .3), mat='stone', scale=.03)
        tusk(P, ((xa + xb) / 2, -1.02, top), (0, 0, 1), (0, -1, .2), .9, .12, 'bone', n=9)
    skull(P, (11.6, -1.2, 6.5), .34, (0, -1, 0))
    return P


W.stair_wall = stair_wall_new


def fang_parapet(P, x0=-2.0, x1=2.0, out=-1, merl=True):
    """Orc skyline: no square merlons. A low band, then tall tapering stone FANGS (three stepped boulders ending in a bone point), two per bay."""
    y = out * (W.WT / 2 - 0.25)
    P.blk(((x0 + x1) / 2, y, W.WALK + 0.3), (x1 - x0 - 0.02, 0.5, 0.6), 'stone', bevel=0.07, lump=0.02, res=0.4, wonky=0.012, chips=0.06, shade=(0.8, 0.8, 0.8))
    if not merl:
        return
    for cx in (-1.0, 1.0):
        if not (x0 - 0.01 <= cx - 0.6 and cx + 0.6 <= x1 + 0.01):
            continue
        k = P.r.uniform(0.8, 1.0)
        z = W.WALK + 0.6
        for w, h in ((1.0, 0.7), (0.72, 0.7), (0.44, 0.7)):
            P.blk((cx + P.r.uniform(-.04, .04), y, z + h / 2), (w, 0.5, h), 'stone', bevel=0.1, lump=0.03, res=0.3, wonky=0.03, chips=0.1, shade=(k, k, k))
            z += h - 0.04
        W.spike(P, (cx, y, z - 0.05), (cx + P.r.uniform(-0.1, 0.1), y, z + 0.8), 0.2, 'bone')
        relief(P, plait(60, 50, strands=2, seed=int(cx * 7) + 11), (cx - .3, y + out * .26, W.WALK + .85), (1, 0, 0), (0, 0, 1), (0, out, 0), .6, .5, mat='stone', scale=.03)


W.parapet = fang_parapet
_gate0 = K.gatehouse_base


def gate_new():
    """The old gatehouse base plus a pair of giant curved tusks framing the passage mouth on both faces (the orc gate signature)."""
    P = _gate0()
    for fy in (-1, 1):
        for sx in (-1, 1):
            tusk(P, (sx * 2.3, fy * (4.0 + .3), .4), (sx * .1, 0, 1), (-sx * .38, fy * .3, .6), 5.2, .22, 'bone', n=12)
    return P


K.gatehouse_base = gate_new
W.stair_straight_3m = lambda: W.stair_straight_3m.__wrapped__() if False else None

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    out = a[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = {}
    for f in ('Stair_Wall', 'SM_OrcC_Wall', 'Gatehouse_Base'):
        objs.update(OC.build_group('ext', f))
    rep = OC.export(objs, os.path.join(out, 'exterior'))
    print(rep)
    if len(a) > 1:                                   # perimeter.py <out> <render.png>: picture of the stair beside the wall
        from render_util import put, setup, light, cam, ground, render
        setup(1400, 800, 32); ground(-0.02)
        for k, v in objs.items():
            if isinstance(v, tuple): v[1].hide_render = True
        put(objs, 'SM_OrcC_Gatehouse_Base_12x8', 0, 0)
        for i, sgn in enumerate((-1, 1)):
            put(objs, 'SM_OrcC_Wall_Straight_4m', sgn * 8, 0); put(objs, 'SM_OrcC_Wall_Skull_4m', sgn * 12, 0)
        put(objs, 'SM_OrcC_Stair_Wall_12m', 14, 2.0, 0)
        light('SUN', (0, 0, 10), 3.2, (1, .93, .82), rot=(52, 8, -140))
        cam((-6, -30, 12), (3, 0, 3.5), 30)
        render(a[1])
