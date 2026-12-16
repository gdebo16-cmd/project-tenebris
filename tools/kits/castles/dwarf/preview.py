"""Render helper: python preview.py <blend> <out.png> <spec.json> [samples]
spec = {"items": [[name, x, y, z, rz]...], "cam": [x,y,z], "look": [x,y,z], "lens": 35, "res": [w,h], "ground": true, "sun": [rx, rz]}
Pieces are appended from <blend> (a blend written by exterior.py / interior.py). Materials are the procedural stand-ins."""
import bpy, sys, json, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
blend, out, spec = a[0], a[1], json.load(open(a[2]))
samples = int(a[3]) if len(a) > 3 else 48
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
src = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
for o in src.values(): o.hide_render = True; o.hide_viewport = True
for it in spec['items']:
    name, x, y, z, rz = (it + [0, 0, 0, 0])[:5] if len(it) < 5 else it
    s = src[name]; o = bpy.data.objects.new(name + '_i', s.data); sc.collection.objects.link(o)
    o.location = (x, y, z); o.rotation_euler = (0, 0, math.radians(rz))
    for m in s.modifiers:
        o.modifiers.new(m.name, m.type)
if spec.get('ground', True):
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, spec.get('gz', -0.02)))
    g = bpy.context.object; gm = bpy.data.materials.new('g'); gm.use_nodes = True
    gb = gm.node_tree.nodes['Principled BSDF']; gb.inputs['Base Color'].default_value = tuple(spec.get('gcol', (.09, .1, .08))) + (1,); gb.inputs['Roughness'].default_value = .95
    g.data.materials.append(gm)
w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']
bg.inputs['Color'].default_value = tuple(spec.get('sky', (.5, .58, .7))) + (1,); bg.inputs['Strength'].default_value = spec.get('skyk', .7); sc.world = w
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = spec.get('sunk', 3.0); sun.angle = math.radians(8); sun.color = (1.0, .93, .82)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(spec.get('sun', [55, -140])[0]), math.radians(8), math.radians(spec.get('sun', [55, -140])[1]))
for p, e, col in spec.get('lights', []):
    l = bpy.data.lights.new('l', 'POINT'); l.energy = e; l.color = col; l.shadow_soft_size = .25
    lo = bpy.data.objects.new('l', l); sc.collection.objects.link(lo); lo.location = p
cam = bpy.data.cameras.new('c'); cam.lens = spec.get('lens', 35); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
co.location = spec['cam']; co.rotation_euler = (Vector(spec['look']) - co.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = spec.get('res', [1400, 900])
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
