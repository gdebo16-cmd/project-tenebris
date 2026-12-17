"""Builds the orc model-town showcase scene from layout.json and renders a hero shot and a street-level shot.
Pieces are imported from their kit FBX (each once) and placed as linked copies; kit files are never changed.
    python town_build.py layout.json <tribal fbx root> <castle fbx root> <render dir> [save.blend]
tribal fbx root = tools/kits/orc/tribal/fbx (branch claude/project-thread-3jqhja); castle fbx root = .../castles/orc/fbx"""
import sys, os, glob, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from render_util import *
import render_util


def find_files(roots):
    d = {}
    for r in roots:
        for f in glob.glob(os.path.join(r, '**', '*.fbx'), recursive=True):
            d[os.path.splitext(os.path.basename(f))[0]] = f
    return d


def load_pieces(names, files):
    mats = {}
    for kind in ('ext', 'int'):
        for m in get_mats_for(kind):
            mats[m.name] = m
    src = {}
    for n in names:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=files[n])
        new = set(bpy.data.objects) - before
        keep = [o for o in new if o.type == 'MESH' and not o.name.startswith('UCX_')]
        for o in new - set(keep):
            bpy.data.objects.remove(o)
        ob = keep[0]
        for s in ob.material_slots:
            nm = s.material.name.split('.')[0] if s.material else ''
            if nm in mats:
                s.material = mats[nm]
        ob.hide_render = True; ob.hide_viewport = True
        src[n] = ob
    return src


def mk_ground_mat(name, a, b, scale, bump=0.5, rough=0.95, brick=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n, L = m.node_tree.nodes, m.node_tree.links.new
    bs = n['Principled BSDF']
    coord = n.new('ShaderNodeTexCoord')
    noise = n.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = scale; noise.inputs['Detail'].default_value = 8
    noise2 = n.new('ShaderNodeTexNoise'); noise2.inputs['Scale'].default_value = scale * 0.07; noise2.inputs['Detail'].default_value = 3
    mixn = n.new('ShaderNodeMix'); mixn.data_type = 'RGBA'
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*a, 1); ramp.color_ramp.elements[1].color = (*b, 1)
    L(coord.outputs['Object'], noise.inputs['Vector']); L(coord.outputs['Object'], noise2.inputs['Vector'])
    mul = n.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    L(noise.outputs['Fac'], mul.inputs[0]); L(noise2.outputs['Fac'], mul.inputs[1])
    add = n.new('ShaderNodeMath'); add.operation = 'ADD'; L(noise.outputs['Fac'], add.inputs[0]); L(noise2.outputs['Fac'], add.inputs[1])
    L(add.outputs[0], ramp.inputs[0]); L(ramp.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = rough
    bmp = n.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = bump; L(noise.outputs['Fac'], bmp.inputs['Height']); L(bmp.outputs[0], bs.inputs['Normal'])
    if brick:
        vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 4.2; vo.feature = 'DISTANCE_TO_EDGE'
        vo2 = n.new('ShaderNodeTexVoronoi'); vo2.inputs['Scale'].default_value = 4.2; vo2.inputs['Randomness'].default_value = 1.0
        L(coord.outputs['Object'], vo.inputs['Vector']); L(coord.outputs['Object'], vo2.inputs['Vector'])
        ramp2 = n.new('ShaderNodeValToRGB'); ramp2.color_ramp.elements[0].position = 0.0; ramp2.color_ramp.elements[0].color = (*a, 1); ramp2.color_ramp.elements[1].color = (*b, 1)
        L(vo2.outputs['Distance'], ramp2.inputs[0])
        edge = n.new('ShaderNodeMapRange'); edge.inputs[1].default_value = 0.0; edge.inputs[2].default_value = 0.09
        L(vo.outputs['Distance'], edge.inputs[0])
        mixc = n.new('ShaderNodeMix'); mixc.data_type = 'RGBA'
        L(edge.outputs[0], mixc.inputs[0]); mixc.inputs[6].default_value = (0.015, 0.014, 0.012, 1); L(ramp2.outputs[0], mixc.inputs[7])
        mm = n.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.inputs[0].default_value = 0.35; L(mixc.outputs[2], mm.inputs[6]); L(ramp.outputs[0], mm.inputs[7]); L(mm.outputs[2], bs.inputs['Base Color'])
        bmp2 = n.new('ShaderNodeBump'); bmp2.inputs['Strength'].default_value = 1.0; bmp2.inputs['Distance'].default_value = 0.08; L(edge.outputs[0], bmp2.inputs['Height']); L(bmp2.outputs[0], bs.inputs['Normal'])
    return m


def slab(name, x0, y0, x1, y1, z0, z1, mat):
    me = bpy.data.meshes.new(name)
    vs = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(vs, [], fs); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = False
    return ob


def build(layout, tribal, castle):
    files = find_files([tribal, castle])
    data = json.load(open(layout))['pieces']
    names = sorted({e['piece'] for e in data})
    miss = [n for n in names if n not in files]
    assert not miss, miss
    src = load_pieces(names, files)
    col = bpy.data.collections.new('Town'); bpy.context.scene.collection.children.link(col)
    for e in data:
        ob = src[e['piece']].copy()          # linked copy: shares the mesh
        ob.hide_render = False; ob.hide_viewport = False
        ob.location = (e['x'], e['y'], e['z']); ob.rotation_euler = (0, 0, math.radians(e['rot']))
        sc = e.get('scale')
        if sc: ob.scale = tuple(sc) if isinstance(sc, (list, tuple)) else (sc,) * 3
        ob['note'] = e.get('note', '')
        ob.name = '%s.%s' % (e['piece'], len(col.objects))
        col.objects.link(ob)
    return len(data)


def terrain():
    dirt = mk_ground_mat('Ground_Dirt', (0.07, 0.055, 0.035), (0.2, 0.15, 0.09), 1.6)
    grass = mk_ground_mat('Ground_Grass', (0.035, 0.06, 0.02), (0.17, 0.2, 0.075), 1.2, bump=0.7)
    cob = mk_ground_mat('Cobble', (0.1, 0.095, 0.085), (0.24, 0.225, 0.2), 8.0, bump=0.9, brick=True)
    wood = mk_ground_mat('Plinth', (0.025, 0.014, 0.008), (0.09, 0.05, 0.025), 6.0)
    slab('Plinth', -62, -98, 62, 86, -4.0, -0.01, wood)
    slab('Ground', -60, -96, 60, 84, -0.9, 0.0, grass)
    slab('Road', -5, -90, 5, -3.5, 0.0, 0.05, cob)
    slab('Plaza', -18, -76, 18, -60, 0.0, 0.055, cob)
    slab('Courtyard', -28.8, 1.5, 28.8, 63, 0.0, 0.05, cob)
    slab('GateApron', -6, -10, 6, 1.5, 0.0, 0.05, cob)
    slab('Yard_W', -28, -76, -4.5, -4, 0.0, 0.025, dirt)
    slab('Yard_E', 4.5, -76, 28, -4, 0.0, 0.025, dirt)


def main(layout, tribal, castle, rdir, save=None):
    os.makedirs(rdir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    n = build(layout, tribal, castle)
    terrain()
    print('placed', n)
    setup(1920, 1080, 64, sky=(0.55, 0.62, 0.75), strength=0.9)
    light('SUN', (0, 0, 50), 3.6, (1.0, 0.88, 0.7), rot=(48, 0, 38))
    scn = bpy.context.scene; scn.cycles.use_denoising = True
    if save:
        bpy.ops.wm.save_as_mainfile(filepath=save)
    cam((-82, -128, 60), (0, -12, 7), 36); render(os.path.join(rdir, 'town_hero.png'))
    cam((2.0, -58.0, 1.8), (0, 8, 10), 22); render(os.path.join(rdir, 'town_street.png'))


if __name__ == '__main__':
    main(*sys.argv[1:6])
