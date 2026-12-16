"""Builds the orc TOWN model (real-plan layout from town_plan.py) and renders hero and street-level shots.
    python town_scene.py town_layout.json <tribal fbx root> <castle fbx root> ground.png <render dir> [save.blend] [quick]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from town_build import *


def terrain_town(ground_png, ext):
    gx, gy = ext[0] / 2, ext[1] / 2
    me = bpy.data.meshes.new('Ground')
    me.from_pydata([(-gx, -gy, 0), (gx, -gy, 0), (gx, gy, 0), (-gx, gy, 0)], [], [(0, 1, 2, 3)]); me.update()
    uv = me.uv_layers.new(name='UV')
    for l, c in zip(me.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[l.index].uv = c
    ob = bpy.data.objects.new('Ground', me); bpy.context.scene.collection.objects.link(ob)
    m = bpy.data.materials.new('GroundPlan'); m.use_nodes = True
    n, L = m.node_tree.nodes, m.node_tree.links.new
    tex = n.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(ground_png); tex.interpolation = 'Cubic'
    bs = n['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.95
    vo = n.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 1.2
    cg = n.new('ShaderNodeTexCoord'); L(cg.outputs['Object'], vo.inputs['Vector'])
    mr = n.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 0.0; mr.inputs[2].default_value = 0.07; mr.inputs[3].default_value = 0.35; mr.inputs[4].default_value = 1.0
    L(vo.outputs['Distance'], mr.inputs[0])
    mul = n.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
    L(tex.outputs['Color'], mul.inputs[6])
    gray = n.new('ShaderNodeCombineColor'); [L(mr.outputs[0], gray.inputs[i]) for i in range(3)]
    L(gray.outputs[0], mul.inputs[7]); L(mul.outputs[2], bs.inputs['Base Color'])
    bmp0 = n.new('ShaderNodeBump'); bmp0.inputs['Strength'].default_value = 0.8; bmp0.inputs['Distance'].default_value = 0.1; L(mr.outputs[0], bmp0.inputs['Height'])
    noise = n.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 3.0; noise.inputs['Detail'].default_value = 8
    coord = n.new('ShaderNodeTexCoord'); L(coord.outputs['Object'], noise.inputs['Vector'])
    bmp = n.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.4; L(noise.outputs['Fac'], bmp.inputs['Height']); L(bmp0.outputs[0], bmp.inputs['Normal']); L(bmp.outputs[0], bs.inputs['Normal'])
    ob.data.materials.append(m)
    wood = mk_ground_mat('Plinth', (0.025, 0.014, 0.008), (0.09, 0.05, 0.025), 6.0)
    grass = mk_ground_mat('Ground_Grass', (0.035, 0.06, 0.02), (0.17, 0.2, 0.075), 1.2, bump=0.7)
    slab('Plinth', -gx - 10, -gy - 10, gx + 10, gy + 10, -4.0, -0.02, wood)
    slab('Verge', -gx - 8, -gy - 8, gx + 8, gy + 8, -0.9, -0.01, grass)


def main(layout, tribal, castle, gpng, rdir, save=None, quick=False):
    os.makedirs(rdir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ext = json.load(open(layout))['extent_m']
    n = build(layout, tribal, castle)
    terrain_town(gpng, ext)
    print('placed', n)
    setup(1920, 1080, 12 if quick else 64, sky=(0.55, 0.62, 0.75), strength=0.9)
    light('SUN', (0, 0, 80), 3.6, (1.0, 0.88, 0.7), rot=(46, 0, 35))
    if save: bpy.ops.wm.save_as_mainfile(filepath=save)
    shots = {'hero': ((-105, -225, 135), (0, 0, 6), 38), 'street': ((-52, -4.6, 1.8), (-12, 6, 9), 24)}
    for k, (c, t, lens) in shots.items():
        cam(c, t, lens); render(os.path.join(rdir, 'town_%s.png' % k))


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], a[2], a[3], a[4], a[5] if len(a) > 5 and a[5] != '-' else None, len(a) > 6)
