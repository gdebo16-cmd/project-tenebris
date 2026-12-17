"""Builds the orc CASTLE model scene from castle_layout.json (castle kit FBX only) and renders the hero, gate approach and cutaway shots.
Pieces whose note contains cut_roof / cut_wall are hidden in the cutaway shots.
    python castle_build.py layout.json <castle fbx root> <render dir> [save.blend] [quick]   (env CASTLE_SHOTS=a,b filters the shots)"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from town_build import *


def terrain_castle():
    from ground_mats import mk_ashlar
    cob = mk_ground_mat('Cobble', (0.10, 0.095, 0.085), (0.26, 0.24, 0.21), 7.0, bump=0.9, brick=True)
    dirt = mk_ground_mat('Ground_Dirt', (0.07, 0.055, 0.035), (0.2, 0.15, 0.09), 1.6)
    grass = mk_ground_mat('Ground_Grass', (0.035, 0.06, 0.02), (0.17, 0.2, 0.075), 1.2, bump=0.7)
    rock = mk_ashlar('Podium')
    soil = mk_ground_mat('Soil', (0.05, 0.04, 0.03), (0.16, 0.12, 0.08), 3.0, bump=1.0)
    # grass field and stone podium; the podium and field have a pit over the dungeon (x 3..19, y 28..42)
    PX0, PX1, PY0, PY1 = -36.0, 36.0, -7.0, 63.0
    for (a, b_, c, d) in ((PX0, PX1, PY0, 28.0), (PX0, 3.0, 28.0, 42.0), (19.0, PX1, 28.0, 42.0), (PX0, PX1, 42.0, PY1)):
        slab('Podium', a, c, b_, d, -9.0, -0.02, rock)
    slab('Field', -80, -90, 80, -7.0, -9.0, -0.02, grass); slab('Field', -80, -7.0, -36, 63, -9.0, -0.02, grass)
    slab('Field', 36, -7.0, 80, 63, -9.0, -0.02, grass); slab('Field', -80, 63, 80, 120, -9.0, -0.02, grass)
    slab('PitFloor', 3.0, 28.0, 19.0, 42.0, -10.0, DZ_FLOOR - 0.36, soil)
    for (a, b_, c, d) in ((-17.5, 17.5, 14.0, 28.0), (-17.5, 3.0, 28.0, 42.0)):
        slab('Courtyard', a, c, b_, d, 0.0, 0.05, cob)
    slab('GateApron', -6.0, -10, 6.0, 2.0, 0.0, 0.05, cob)
    slab('Approach', -4.5, -90, 4.5, -4.0, 0.0, 0.03, dirt)


DZ_FLOOR = -3.2


def main(layout, castle, rdir, save=None, quick=False):
    os.makedirs(rdir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    n = build(layout, castle, castle)
    terrain_castle()
    print('placed', n)
    setup(1920, 1080, 16 if quick else 56, sky=(0.55, 0.62, 0.75), strength=0.9)
    light('SUN', (0, 0, 60), 3.6, (1.0, 0.88, 0.7), rot=(48, 0, 38))
    if save:
        bpy.ops.wm.save_as_mainfile(filepath=save)
    shots = {   # name: (camera, target, lens, cutaway?)
        'hero': ((82, -72, 42), (0, 28, 9), 34, False),
        'approach': ((3.5, -50, 3.0), (0, 0, 9.5), 30, False),
        'cutaway_hall': ((-14, -34, 40), (-12, 46, 2), 32, True),
        'cutaway_court': ((66, -22, 34), (-8, 30, 2), 32, True),
        'cutaway_chapel': ((-58, 8, 30), (22, 28, 2), 34, True),
        'dungeon': ((-2, 20, 17), (11, 35, -3), 30, True)}
    only = os.environ.get('CASTLE_SHOTS')
    if only: shots = {k: v for k, v in shots.items() if k in only.split(',')}
    for k, (c, t, lens, cut) in shots.items():
        for ob in bpy.data.objects:
            if ob.get('note') is not None and ('cut_' in ob['note']):
                ob.hide_render = cut
        cam(c, t, lens); render(os.path.join(rdir, 'castle_%s.png' % k))


if __name__ == '__main__':
    q = sys.argv[5] if len(sys.argv) > 5 else False
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != '-' else None, q)
