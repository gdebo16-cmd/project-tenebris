"""Build, bake and export one armor piece:  python3 build.py <Piece> <tier 1-4> [outroot]
Writes AR_<Piece>_T<n>_<Tier>/: SK_*.fbx (4 LODs on Umbria's skeleton), textures, .blend."""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import numpy as np
from common import TIER, GLOW_STR
from fit import Piece, mirror, BONES
import armor, armor_mats, helmets, leather, mailwork, arming
from clean_normals import clean_normals

BODY = os.environ.get('BODY_FBX', '/mnt/project-files/Umbria_Body.fbx')
LOD0 = {'HelmetClosed': 26000, 'HelmetOpen': 22000, 'HelmetCrown': 20000, 'Chest': 42000, 'Shoulders': 28000, 'Forearms': 26000, 'Gloves': 34000, 'Legs': 36000, 'Boots': 24000,
        'HelmetMail': 24000, 'HelmetHood': 24000, 'LeatherChest': 50000, 'LeatherShoulders': 26000, 'LeatherForearms': 22000, 'LeatherGloves': 24000, 'LeatherLegs': 16000, 'LeatherBoots': 24000,
        'MailChest': 46000, 'MailShoulders': 24000, 'MailForearms': 22000, 'MailGloves': 24000, 'MailLegs': 22000, 'MailBoots': 24000, 'ArmingJacket': 22000, 'ArmingHose': 14000}
MATS = lambda piece: arming.materials if piece.startswith('Arming') else leather.materials if piece.startswith('Leather') else mailwork.materials if piece.startswith('Mail') or piece in ('HelmetMail', 'HelmetHood') else armor_mats.materials
SMALL = {'2': lambda b: 'hand' + b[-2:] if b.startswith(('index', 'middle', 'ring', 'pinky', 'thumb')) else ('lowerarm' + b[-2:] if b.startswith('lowerarm_twist') else b)}


def decimated(ob, tris, name, src):
    o = dup(ob, name)
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1.0, tris / tri_count(ob)); m.use_collapse_triangulate = True
    t = o.modifiers.new('n', 'DATA_TRANSFER'); t.object = src; t.use_loop_data = True; t.data_types_loops = {'CUSTOM_NORMAL'}; t.loop_mapping = 'POLYINTERP_NEAREST'
    apply_mods(o); clean_normals(o)
    return o


def remap(ob, f):
    """Move weights of bones the body drops at far distance onto the bones that stay."""
    names = [g.name for g in ob.vertex_groups]; acc = {}
    for v in ob.data.vertices:
        for g in v.groups:
            k = f(names[g.group]); acc.setdefault(k, {}); acc[k][v.index] = acc[k].get(v.index, 0) + g.weight
    ob.vertex_groups.clear()
    for k, d in acc.items():
        g = ob.vertex_groups.new(name=k)
        for i, w in d.items(): g.add([i], w, 'REPLACE')


def skeleton():
    before = set(D.objects); bpy.ops.import_scene.fbx(filepath=BODY)
    new = [o for o in D.objects if o not in before]; arm = next(o for o in new if o.type == 'ARMATURE')
    mw = arm.matrix_world.copy(); arm.parent = None; arm.matrix_world = mw
    for o in new:
        if o is not arm: D.objects.remove(o)
    return arm


def main(piece, T, root):
    t0 = time.time(); reset(); sc = bpy.context.scene
    fn, two = armor.PIECES[piece]; name = f'{piece}_T{T}_{TIER[T]}'; out = os.path.join(root, name); os.makedirs(out, exist_ok=True)
    pc = Piece(MATS(piece)(T)); fn(pc, T)
    ob = join(pc.obs, 'SK_' + name); dense = tri_count(ob)
    ob.data.uv_layers.active_index = 0; ob.data.uv_layers[0].active_render = True
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.quads_convert_to_tris(quad_method='FIXED', ngon_method='BEAUTY'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', scale=True, merge_overlap=True, margin_method='FRACTION', margin=0.0016, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
    res = int(os.environ.get('RES', 4096 if piece.endswith('Chest') else 2048))
    print('BUILT', name, dense, round(time.time() - t0)); sys.stdout.flush()
    import lib; lib.AO_DEPTH = 0.8 if MATS(piece) is armor_mats.materials else 0.42      # cloth opens at the armpit, so what is shaded at rest must not be black
    paths = bake(ob, name, out, res=res, samples=4)
    if T == 1 and 'E' in paths: os.remove(paths.pop('E'))
    mat = baked_material(name, paths, GLOW_STR[T] * 0.4)
    set_mat(ob, mat); ob.data.polygons.foreach_set('material_index', [0] * len(ob.data.polygons))
    for a in ('ed', 'cu', 'cv', 'rune', 'gz', 'tone'):
        if a in ob.data.attributes: ob.data.attributes.remove(ob.data.attributes[a])
    for l in [l for l in ob.data.uv_layers if l.name != ob.data.uv_layers[0].name]: ob.data.uv_layers.remove(l)      # only the texture layout ships
    if two: ob = join([ob, mirror(ob)], 'SK_' + name)
    full = ob; full.name = 'full'; n0 = LOD0[piece]; lods = []
    for i, k in enumerate((1.0, 0.5, 0.24, 0.07)):
        o = decimated(full, n0 * k, f'SK_{name}_LOD{i}', full)
        if i >= 2: remap(o, SMALL['2'])
        if i == 3: remap(o, lambda b: 'spine_04' if b == 'spine_05' else b)
        lods.append(o)
    D.objects.remove(full)
    print('LODS', [tri_count(o) for o in lods])
    arm = skeleton()
    grp = D.objects.new('SK_' + name, None); link(grp); grp['fbx_type'] = 'LodGroup'; grp.scale = (0.01,) * 3      # centimetre data: every node leaves with an identity transform, like Unreal's own body export
    for o in lods:
        o.data.transform(Matrix.Scale(100, 4)); o.parent = grp
        m = o.modifiers.new('Armature', 'ARMATURE'); m.object = arm
    for o in sc.objects: o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, f'SK_{name}.fbx'), use_selection=True, object_types={'ARMATURE', 'MESH', 'EMPTY'}, axis_forward='Y', axis_up='Z',
                             use_custom_props=True, mesh_smooth_type='FACE', add_leaf_bones=False, armature_nodetype='ROOT', use_tspace=False, path_mode='STRIP', bake_anim=False)
    for im in D.images:
        if im.source == 'FILE': im.filepath = '//' + os.path.basename(im.filepath)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, name + '.blend'), compress=True, relative_remap=False)
    print('DONE', name, round(time.time() - t0))


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else 'out')
