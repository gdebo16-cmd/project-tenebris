"""Preview rendering (Cycles, CPU) for the white marble kit: sun + sky, camera, a ground plane."""
import math
import bpy
from mathutils import Vector


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup(res=(1600, 900), samples=40, sun=(40, 0, 28), strength=4.5):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']
    bg.inputs[0].default_value = (0.72, 0.78, 0.88, 1)
    bg.inputs[1].default_value = 1.25
    ld = bpy.data.lights.new('sun', 'SUN')
    ld.energy = strength
    ld.color = (1.0, 0.92, 0.80)
    ld.angle = math.radians(2.5)
    lo = bpy.data.objects.new('sun', ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.rotation_euler = (math.radians(sun[2] + 25), 0, math.radians(sun[0] + 180))
    return sc


def ground(size=120, color=(0.28, 0.24, 0.19)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, -0.002))
    g = bpy.context.object
    m = bpy.data.materials.new('ground')
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*color, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.95
    g.data.materials.append(m)
    return g


def camera(loc, target, lens=40):
    cam = bpy.data.cameras.new('c')
    cam.lens = lens
    co = bpy.data.objects.new('c', cam)
    bpy.context.scene.collection.objects.link(co)
    d = Vector(target) - Vector(loc)
    co.location = loc
    co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = co
    return co


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.context.scene.render.image_settings.file_format = 'JPEG'
    bpy.context.scene.render.image_settings.quality = 90
    bpy.ops.render.render(write_still=True)
