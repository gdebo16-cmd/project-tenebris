"""Previews from the exported FBX (so the export itself is tested): exterior view, war hall, staircase sheet, and a backface check.
    python preview.py <fbx dir> <render dir>"""
import sys, os, glob
from render_util import *
import pieces_props as R


def load_all(fbxdir):
    """Import every FBX; give each slot the preview shader by slot name. Returns name -> object (hidden)."""
    objs = {}
    mats = {}
    for kind in ('ext', 'int'):
        for m in get_mats_for(kind):
            mats[m.name] = m
    for f in sorted(glob.glob(os.path.join(fbxdir, '*', '*', '*.fbx'))):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=f)
        for ob in set(bpy.data.objects) - before:
            if ob.type != 'MESH' or ob.name.startswith('UCX_'):
                bpy.data.objects.remove(ob); continue
            for i, slot in enumerate(ob.material_slots):
                nm = slot.material.name.split('.')[0] if slot.material else ''
                if nm in mats:
                    slot.material = mats[nm]
            ob.hide_render = True
            objs[os.path.splitext(os.path.basename(f))[0]] = ob
    return objs


def extras():
    """A few props from the orc interior kit (same material slots) to dress the hall."""
    use('int')
    mats = get_mats_for('int')
    out = {}
    for fn in (R.hall_fire_pit, R.table_long, R.bench_long, R.stool, R.chandelier, R.torch_sconce, R.shield_wall, R.axes_crossed, R.banner_wall,
               R.skull_pile, R.brazier, R.barrel_open, R.throne, R.rug, R.crate_stack, R.sacks, R.trophy_horns, R.war_hearth, R.table_setting):
        P = fn(); ob = P.build(mats); bake(ob, 'int', rays=8, soot_at=(0, 0, 2.0) if 'Fire' in P.name or 'Hearth' in P.name else None)
        ob.hide_render = True
        out[P.name] = ob
    return out


def scene_exterior(O):
    N = lambda s: 'SM_OrcC_' + s
    put(O, N('Gatehouse_Base_12x8'), 0, 0); put(O, N('Gatehouse_Upper_12x8'), 0, 0, 6)
    put(O, N('Gate_Portcullis'), 0, -2.6, 3.4)
    put(O, N('Gate_Door_Leaf'), -2.1, -4.25, 0, -75); put(O, N('Gate_Door_Leaf'), 2.1, -4.25, 0, 255)
    put(O, N('Drawbridge_4x6'), 0, -4.0, 0)
    for sgn in (-1, 1):
        put(O, N('Wall_Straight_4m'), sgn * 8, 0); put(O, N('Wall_Hoarded_4m'), sgn * 12, 0)
        x = sgn * 17
        put(O, N('Tower_Base'), x, 0); put(O, N('Tower_Mid_Balcony'), x, 0, 6); put(O, N('Tower_Top'), x, 0, 12); put(O, N('Tower_Roof_Hip'), x, 0, 17.9)
        put(O, N('Wall_Skull_4m'), sgn * 22.0, 0); put(O, N('Wall_Straight_4m'), sgn * 26.0, 0)
        put(O, N('Wall_Corner_4x4'), sgn * 30.0, 0, 0, 0 if sgn < 0 else 90)
    ky = 24
    put(O, N('Keep_Base_12x12'), 0, ky); put(O, N('Keep_Mid_12x12'), 0, ky, 6); put(O, N('Keep_Top_12x12'), 0, ky, 12); put(O, N('Keep_Roof_Hip_14x14'), 0, ky, 17.85)
    put(O, N('Keep_Steps_6m'), 0, ky - 6.0 - 3.0 + 0.2, 0)


def scene_hall(O, X):
    N = lambda s: 'SM_OrcCI_' + s
    for x in (-4, 0, 4):
        for y in (2, 6):
            put(O, N('Floor_Flagstone_4x4'), x, y)
    for x, k in ((-4, 'Window'), (0, 'Gallery'), (4, 'Window')):
        put(O, N('Hall_Wall_6m_' + k), x, 8.45, 0, 180)
    put(O, N('Hall_Wall_6m_Window'), -6.45, 2, 0, -90); put(O, N('Hall_Wall_6m_Plain'), -6.45, 6, 0, -90)
    put(O, N('Hall_Wall_6m_Window'), 6.45, 2, 0, 90); put(O, N('Hall_Wall_6m_Plain'), 6.45, 6, 0, 90)
    for x in (-4, 0, 4):
        put(O, N('Gallery_4m'), x, 8.0, 3.0, 180)
    for x in (-3, 3):
        put(O, N('Hall_Pillar_Carved_6m'), x, 5.9, 0)
    for x in (-5.9, -2, 2, 5.9):
        put(O, N('Truss_Open_8m'), x, 4.0, 6.0)
    put(O, N('Dais_Throne_4x4'), -4.0, 4.0, 0, 90)
    put(O, N('Table_War_Map_3m'), 3.3, 2.0, 0, 0)
    put(O, N('Armory_Rack_Wall_3m'), 6.0, 5.0, 0, 90)
    put(X, 'SM_OrcI_Hall_Fire_Pit', 0.2, 3.4)
    put(X, 'SM_OrcI_Brazier_Standing', 5.3, 7.2); put(X, 'SM_OrcI_Brazier_Standing', -5.3, 0.6)
    put(X, 'SM_OrcI_Barrel_Water', 5.4, 0.9); put(X, 'SM_OrcI_Sacks_Pile', 4.6, 7.3); put(X, 'SM_OrcI_Crates_Stack', 5.3, 3.3, 0, 90)
    put(X, 'SM_OrcI_Rug_Fur_Bear_2x3', 0.2, 0.3, 0.012, 0)
    put(X, 'SM_OrcI_Skulls_Pile', -5.2, 7.3)
    put(X, 'SM_OrcI_Chandelier_Bone_Wheel', 0.2, 3.4, 4.2)
    put(X, 'SM_OrcI_Table_Long_3m', 3.0, 5.0, 0, 90) if False else None
    put(X, 'SM_OrcI_Shield_Round_Wall', -1.6, 8.0, 3.8, 180) if False else None


def scene_stairs(O):
    N = lambda s: 'SM_OrcCI_' + s
    gp_ = None
    put(O, N('Stair_Switchback_4x4_3m'), -14, 0)
    put(O, N('Stair_Spiral_Newel_4x4_3m'), -8, 0)
    put(O, N('Stair_Stone_Wide_3m'), -2, 0)
    put(O, N('Stair_Grand_Y_8x6_3m'), 8, 0)
    put(O, 'SM_OrcC_Tower_Stair_Spiral_6m', 16, 0)
    put(O, N('Ladder_Hatch_3m'), 20, 0)


def clear_scene(ALL):
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o not in ALL.values() and o.name != 'Plane']:
        bpy.data.objects.remove(o)
    for o in [o for o in bpy.data.objects if o.type in ('LIGHT', 'CAMERA')]:
        bpy.data.objects.remove(o)


def backface_material():
    chk = bpy.data.materials.new('chk'); chk.use_nodes = True
    n = chk.node_tree.nodes; n.clear()
    geo = n.new('ShaderNodeNewGeometry'); em = n.new('ShaderNodeEmission'); out = n.new('ShaderNodeOutputMaterial')
    mix = n.new('ShaderNodeMixShader'); dif = n.new('ShaderNodeBsdfDiffuse')
    em.inputs[0].default_value = (1, 0, 0, 1); em.inputs[1].default_value = 4
    dif.inputs[0].default_value = (0.5, 0.5, 0.5, 1)
    L = chk.node_tree.links.new
    L(geo.outputs['Backfacing'], mix.inputs[0]); L(dif.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs[0])
    return chk


def main(fbxdir, rdir, mode):
    os.makedirs(rdir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    O = load_all(fbxdir)
    X = extras()
    ALL = {**O, **X}
    if mode == 'check':           # any red in these renders = an inside-out face (Unreal would show a hole)
        import render_util; render_util.CHECK_RAW = True      # no denoiser, it smears thin red lines
        chk = backface_material()
        for ob in ALL.values():
            for s in ob.material_slots:
                s.material = chk
        setup(1600, 900, 6); ground(color=(0.1, 0.1, 0.1))
    else:
        setup(2000, 1250, 48, strength=0.55); ground(color=(0.16, 0.14, 0.11))
    gp = bpy.context.object
    gp = bpy.context.object
    scene_exterior(O)
    light('SUN', (0, 0, 20), 3.2, (1, 0.9, 0.75), rot=(42, 0, -35)); cam((20, -72, 34), (2, 12, 9), 34)
    render(os.path.join(rdir, '%s_exterior.png' % mode))
    clear_scene(ALL)
    gp.location.z = -0.45                 # below the floor slabs, so the flagstones are not hidden by (or fighting with) the ground
    scene_hall(O, X)
    light('SUN', (0, 0, 20), 0.8, (1, 0.8, 0.6), rot=(60, 0, -25))
    light('POINT', (0.2, 3.4, 1.0), 1800, (1.0, 0.55, 0.22), size=0.4)
    light('POINT', (-4.0, 3.4, 2.4), 600, (1.0, 0.6, 0.3), size=0.3); light('POINT', (3.3, 2.0, 2.2), 500, (1.0, 0.6, 0.3), size=0.3)
    light('POINT', (0, 6.8, 4.5), 700, (1.0, 0.6, 0.3), size=0.3)
    cam((0.5, -9.5, 6.0), (0, 4.5, 2.6), 24)
    render(os.path.join(rdir, '%s_hall.png' % mode))
    clear_scene(ALL)
    scene_stairs(O)
    light('SUN', (0, 0, 20), 3.0, (1, 0.93, 0.85), rot=(48, 0, -30)); cam((3, -29, 8), (3, 0, 2.4), 30)
    render(os.path.join(rdir, '%s_stairs.png' % mode))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'beauty')
