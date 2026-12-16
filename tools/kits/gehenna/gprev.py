"""Preview helpers: scene setup, lights, camera, place copies of built pieces."""
from glib import *


def setup(scn, w, h, samples=32, sky=(0.12, 0.1, 0.14), strength=0.6):
    scn.render.engine = 'CYCLES'
    scn.cycles.samples = samples
    scn.cycles.device = 'CPU'
    scn.cycles.use_denoising = True
    scn.render.resolution_x, scn.render.resolution_y = w, h
    scn.view_settings.view_transform = 'Standard'
    scn.world = bpy.data.worlds.new('w')
    scn.world.use_nodes = True
    bg = scn.world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (*sky, 1)
    bg.inputs[1].default_value = strength


def light(kind, loc, energy, color=(1, 1, 1), rot=None, size=None):
    L = bpy.data.lights.new(kind, kind)
    L.energy = energy
    L.color = color
    if size is not None and kind in ('POINT', 'SUN'):
        if kind == 'POINT':
            L.shadow_soft_size = size
        else:
            L.angle = size
    o = bpy.data.objects.new(kind, L)
    o.location = loc
    if rot:
        o.rotation_euler = tuple(math.radians(r) for r in rot)
    bpy.context.collection.objects.link(o)
    return o


def cam(loc, tgt, lens=35):
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    c.data.lens = lens
    c.data.clip_end = 600
    bpy.context.collection.objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = c
    return c


def ground(z=0.0, color=(0.04, 0.035, 0.04), size=400):
    g = bpy.data.materials.new('ground'); g.use_nodes = True
    g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*color, 1)
    g.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.7
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    o = bpy.context.object
    o.data.materials.append(g)
    return o


def put(src, x, y, z=0.0, rot=0.0, sx=1.0):
    ob = src.copy()
    bpy.context.collection.objects.link(ob)
    ob.hide_render = False
    ob.location = (x, y, z)
    ob.rotation_euler = (0, 0, math.radians(rot))
    return ob
