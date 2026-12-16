"""Builds the orc castle model scene from layout.json (castle kit FBX only) and renders hero, gate-approach and cutaway shots.
    python castle_build.py layout.json <castle fbx root> <render dir> [save.blend] [quick]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from town_build import *


def terrain_castle():
    dirt = mk_ground_mat('Ground_Dirt', (0.07, 0.055, 0.035), (0.2, 0.15, 0.09), 1.6)
    grass = mk_ground_mat('Ground_Grass', (0.035, 0.06, 0.02), (0.17, 0.2, 0.075), 1.2, bump=0.7)
    cob = mk_ground_mat('Cobble', (0.1, 0.095, 0.085), (0.24, 0.225, 0.2), 8.0, bump=0.9, brick=True)
    wood = mk_ground_mat('Plinth', (0.025, 0.014, 0.008), (0.09, 0.05, 0.025), 6.0)
    slab('Plinth', -52, -80, 52, 64, -4.0, -0.01, wood)
    slab('Ground', -50, -78, 50, 62, -0.9, 0.0, grass)
    slab('Approach', -4.5, -78, 4.5, -3.0, 0.0, 0.03, dirt)
    slab('GateApron', -6.0, -10, 6.0, 1.5, 0.0, 0.05, cob)
    slab('Courtyard', -23.2, 1.5, 23.2, 47.2, 0.0, 0.05, cob)


def main(layout, castle, rdir, save=None, quick=False):
    os.makedirs(rdir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    n = build(layout, castle, castle)
    terrain_castle()
    print('placed', n)
    setup(1920, 1080, 16 if quick else 64, sky=(0.55, 0.62, 0.75), strength=0.9)
    light('SUN', (0, 0, 50), 3.6, (1.0, 0.88, 0.7), rot=(48, 0, 38))
    if save:
        bpy.ops.wm.save_as_mainfile(filepath=save)
    shots = {'cut': ((16, -3, 22), (16, 14, 4), 30)} if quick == 'cut' else {
        'hero': ((-58, -92, 46), (0, 22, 9), 36),
        'approach': ((3.5, -50, 3.0), (0, 0, 9.5), 30),
        'cutaway': ((-2, -26, 40), (0, 16, 3), 32),
        'cutaway_stairs': ((16, -3, 22), (16, 14, 4), 30),
        'cutaway_hall': ((-15, -3, 19), (-15, 20, 3), 30)}
    only = os.environ.get('CASTLE_SHOTS')
    if only: shots = {k: v for k, v in shots.items() if k in only.split(',')}
    for k, (c, t, lens) in shots.items():
        cam(c, t, lens); render(os.path.join(rdir, 'castle_%s.png' % k))


if __name__ == '__main__':
    q = sys.argv[5] if len(sys.argv) > 5 else False
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != '-' else None, q)
