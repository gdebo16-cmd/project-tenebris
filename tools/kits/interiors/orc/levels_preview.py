"""Preview of the multi-level pieces: stairs with their upper floors, a gallery, a hatch. python levels_preview.py <render dir>"""
import sys
from preview import *

def main(rdir):
    os.makedirs(rdir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = get_mats()
    objs = {}
    for grp, P in piece_list_levels() + [('floors', S.floor_plank()), ('floors', flagstone_floor()), ('walls', S.wall_plain()), ('walls', S.wall_stone_plain()), ('stairs', S.ladder())]:
        ob = P.build(mats)
        if P.name in CARVE:
            CARVE[P.name](P)
        bake_shade(ob)
        objs[P.name] = (grp, ob); ob.hide_render = True
    N = lambda s: 'SM_OrcI_' + s
    # spiral
    put(objs, N('Floor_Stone_4x4'), 0, 0); put(objs, N('Stair_Spiral_Totem_3m'), 0, 0)
    put(objs, N('Floor_Spiral_Cutout_4x4'), 0, 0, 3.0); put(objs, N('Floor_Plank_4x4'), 4, 0, 3.0); put(objs, N('Floor_Plank_4x4'), -4, 0, 3.0)
    put(objs, N('Wall_Plank_Plain'), 0, 2.15, 0, 180); put(objs, N('Gallery_Bracket_4m'), 0, 2.0, 0, 180)
    # switchback
    put(objs, N('Floor_Stone_4x4'), 9, 0); put(objs, N('Stair_Switchback_3m'), 9, 0)
    put(objs, N('Floor_Stairwell_Open_4x4'), 9, 0, 3.0); put(objs, N('Floor_Plank_4x4'), 5, 0, 3.0)
    put(objs, N('Wall_Stone_Plain'), 9, 2.3, 0, 180)
    # log stair + hatch
    put(objs, N('Floor_Stone_4x4'), 18, 0); put(objs, N('Stair_Log_Steep_3m'), 18, 0)
    put(objs, N('Floor_Plank_4x4'), 18, 0, 3.0); put(objs, N('Floor_Hatch_4x4'), 22, 0, 3.0); put(objs, N('Ladder_3m'), 22, 0.0, 0)
    # dais
    put(objs, N('Floor_Stone_4x4'), 27, 0); put(objs, N('Stair_Dais_Hall_1m2'), 27, 0)
    put(objs, N('Floor_Mezzanine_Half_4x4'), 27, 4, 3.0); put(objs, N('Floor_Stone_4x4'), 27, 4)
    scn = bpy.context.scene
    setup(scn, 2400, 1300, 40)
    light('SUN', (0, 0, 20), 1.6, (1, 0.9, 0.75), rot=(52, 0, 22))
    for x in (0, 9, 18, 27):
        light('POINT', (x, -1.5, 2.0), 500, (1.0, 0.6, 0.3), size=0.4)
    for tag, cx in (('a', 4.5), ('b', 22.5)):
        for o in [o for o in bpy.data.objects if o.type == 'CAMERA']:
            bpy.data.objects.remove(o)
        cam((cx, -17, 8.5), (cx, 0.5, 1.8), 30)
        scn.render.filepath = os.path.join(rdir, 'orc_levels_%s.png' % tag)
        bpy.ops.render.render(write_still=True)

main(sys.argv[1])
