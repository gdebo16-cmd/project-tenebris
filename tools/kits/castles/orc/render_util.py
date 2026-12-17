"""Small render helpers (from the interior kit's preview.py): put a built piece in the scene, set up Cycles, lights, camera."""
from castle_lib import *
CHECK_RAW = False


def put(objs, name, x, y, z=0.0, rot=0.0, sx=1.0):
    src = objs[name][1] if isinstance(objs[name], tuple) else objs[name]
    ob = src.copy()
    bpy.context.collection.objects.link(ob)
    ob.hide_render = False
    ob.location = (x, y, z)
    ob.rotation_euler = (0, 0, math.radians(rot))
    if sx != 1.0:
        ob.scale = (sx, 1, 1)
    return ob


def setup(w, h, samples=32, sky=(0.5, 0.58, 0.7), strength=0.6):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.samples = samples
    scn.cycles.device = 'CPU'
    scn.cycles.use_denoising = not CHECK_RAW
    scn.render.resolution_x, scn.render.resolution_y = w, h
    scn.view_settings.view_transform = 'Standard'
    scn.world = bpy.data.worlds.new('w')
    scn.world.use_nodes = True
    bg = scn.world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (*sky, 1)
    bg.inputs[1].default_value = strength
    return scn


def light(kind, loc, energy, color=(1, 1, 1), rot=None, size=None):
    L = bpy.data.lights.new(kind, kind)
    L.energy = energy
    L.color = color
    if size is not None and kind == 'POINT':
        L.shadow_soft_size = size
    o = bpy.data.objects.new(kind, L)
    o.location = loc
    if rot:
        o.rotation_euler = tuple(math.radians(r) for r in rot)
    bpy.context.collection.objects.link(o)


def cam(loc, tgt, lens=28):
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    c.data.lens = lens
    bpy.context.collection.objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = c


def ground(z=0.0, size=400, color=(0.12, 0.11, 0.09)):
    g = bpy.data.materials.new('g'); g.use_nodes = True
    g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*color, 1)
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    bpy.context.object.data.materials.append(g)


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
