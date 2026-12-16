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


def terrain_hill(ground_png, layout):
    """displaced grid (hill_terrain.npy) with the plan texture, plus retaining pads under every house"""
    import numpy as np
    d = json.load(open(layout)); T = d['terrain']; ext = d['extent_m']
    Hh = np.load(os.path.join(os.path.dirname(layout), T['file'])); ny, nx = Hh.shape; c = T['cell_m']; ox, oy = T['origin_m']
    vs = [(ox + i * c, oy + j * c, float(Hh[j, i])) for j in range(ny) for i in range(nx)]
    fs = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    nv = len(vs); ring = [(j, i) for j in range(ny) for i in range(nx) if j in (0, ny - 1) or i in (0, nx - 1)]
    # skirt: boundary walk (counter-clockwise) dropped to z=-14
    walk = [(0, i) for i in range(nx)] + [(j, nx - 1) for j in range(1, ny)] + [(ny - 1, i) for i in range(nx - 2, -1, -1)] + [(j, 0) for j in range(ny - 2, 0, -1)]
    base = {}
    for (j, i) in walk:
        base[(j, i)] = len(vs); vs.append((vs[j * nx + i][0], vs[j * nx + i][1], -14.0))
    for k in range(len(walk)):
        a_, b_ = walk[k], walk[(k + 1) % len(walk)]
        fs.append((a_[0] * nx + a_[1], base[a_], base[b_], b_[0] * nx + b_[1]))
    fs.append(tuple(base[w] for w in reversed(walk)))
    me = bpy.data.meshes.new('Hill'); me.from_pydata(vs, [], fs); me.update()
    uv = me.uv_layers.new(name='UV')
    for l in me.loops:
        x, y, _ = vs[l.vertex_index]; x = min(max(x, ox), ox + ext[0]); y = min(max(y, oy), oy + ext[1]); uv.data[l.index].uv = ((x - ox) / ext[0], (y - oy) / ext[1])
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4 and p.index < (ny - 1) * (nx - 1)
    ob = bpy.data.objects.new('Hill', me); bpy.context.scene.collection.objects.link(ob)
    gm = bpy.data.materials.new('HillPlan'); gm.use_nodes = True
    n, L = gm.node_tree.nodes, gm.node_tree.links.new
    tex = n.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(ground_png); tex.interpolation = 'Cubic'
    bs = n['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.95
    noise = n.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 3.0; noise.inputs['Detail'].default_value = 8
    coord = n.new('ShaderNodeTexCoord'); L(coord.outputs['Object'], noise.inputs['Vector'])
    bmp = n.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.5; L(noise.outputs['Fac'], bmp.inputs['Height']); L(bmp.outputs[0], bs.inputs['Normal'])
    vo = n.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 1.4; L(coord.outputs['Object'], vo.inputs['Vector'])
    mr = n.new('ShaderNodeMapRange'); mr.inputs[2].default_value = 0.07; mr.inputs[3].default_value = 0.4; mr.inputs[4].default_value = 1.0; L(vo.outputs['Distance'], mr.inputs[0])
    gray = n.new('ShaderNodeCombineColor'); [L(mr.outputs[0], gray.inputs[i]) for i in range(3)]
    mul = n.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 0.7
    L(tex.outputs['Color'], mul.inputs[6]); L(gray.outputs[0], mul.inputs[7]); L(mul.outputs[2], bs.inputs['Base Color'])
    ob.data.materials.append(gm)
    ob.data.materials.append(mk_ground_mat('Hill_Rock', (0.03, 0.028, 0.025), (0.11, 0.1, 0.085), 2.5, bump=1.2))
    for p in me.polygons:
        if p.index >= (ny - 1) * (nx - 1): p.material_index = 1
    stone = mk_ground_mat('Pad_Stone', (0.09, 0.085, 0.075), (0.23, 0.21, 0.185), 5.0, bump=1.0, brick=True)
    import math as _m
    import math as _m
    for e in d['pieces']:
        if 'pad' not in e: continue
        P_ = e['pad']; hx, ya, yb = P_['hx'], P_['y0'], P_['y1']
        o = slab('Pad', -hx, ya, hx, yb, e['pad']['z0'], e['pad']['z1'], stone)
        o.location = (e['x'], e['y'], 0); o.rotation_euler = (0, 0, _m.radians(e['rot']))
    return ob


HILL_STREET = ((-30, 60, 40), (20, 20, 36), 26)


def main(layout, tribal, castle, gpng, rdir, save=None, quick=False):
    os.makedirs(rdir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ext = json.load(open(layout))['extent_m']
    n = build(layout, tribal, castle)
    if json.load(open(layout)).get('terrain'): terrain_hill(gpng, layout)
    else: terrain_town(gpng, ext)
    print('placed', n)
    setup(1920, 1080, 12 if quick else 64, sky=(0.55, 0.62, 0.75), strength=0.9)
    light('SUN', (0, 0, 80), 3.6, (1.0, 0.88, 0.7), rot=(46, 0, 35))
    if save: bpy.ops.wm.save_as_mainfile(filepath=save)
    if json.load(open(layout)).get('terrain'):
        import numpy as np
        Hh = np.load(os.path.join(os.path.dirname(layout), json.load(open(layout))['terrain']['file']))
        hz = lambda x, y: float(Hh[int((y + 164.5) / 2), int((x + 164.5) / 2)])
        shots = {'hero': ((-45, 340, 135), (0, -5, 40), 30),
                 'street': ((56, -44, hz(56, -44) + 2.0), (30, -72, hz(30, -72) + 9), 24)}
    else:
        shots = {'hero': ((-105, -225, 135), (0, 0, 6), 38), 'street': ((-52, -4.6, 1.8), (-12, 6, 9), 24)}
    for k, (c, t, lens) in shots.items():
        if k == 'street' and json.load(open(layout)).get('terrain'):        # dusk, eye level: low warm sun, violet sky, a haze of dim sky light
            sun = [o for o in bpy.data.objects if o.type == 'LIGHT'][0]
            sun.data.energy = 5.5; sun.data.color = (1.0, 0.52, 0.24); sun.data.angle = 0.03
            sun.rotation_euler = tuple(math.radians(v) for v in (80, 0, -150))
            bg = bpy.context.scene.world.node_tree.nodes['Background']
            bg.inputs[0].default_value = (0.36, 0.30, 0.42, 1); bg.inputs[1].default_value = 0.55
            for pos in ((50, -52, 5.5), (40, -62, 5.0)):                      # two lanterns' warm glow near the camera
                light('POINT', (pos[0], pos[1], hz(*pos[:2]) + 2.5), 900, (1.0, 0.62, 0.3), size=0.2)
        cam(c, t, lens); render(os.path.join(rdir, 'town_%s.png' % k))


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], a[2], a[3], a[4], a[5] if len(a) > 5 and a[5] != '-' else None, len(a) > 6)
