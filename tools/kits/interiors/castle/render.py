"""Render helpers shared by the previews: put a piece, set up Cycles, lights, camera."""
import os, sys
from bake import *


def put(objs, name, x, y, z=0.0, rot=0.0):
    src = objs[name][1]
    ob = src.copy()
    bpy.context.collection.objects.link(ob)
    ob.hide_render = False
    ob.location = (x, y, z)
    d = ob.dimensions                     # wood grain follows the piece's longest side
    ax = max(range(3), key=lambda i: d[i])
    for i, a in enumerate('xyz'):
        ob['g' + a] = 1.0 if i == ax else 0.0
    ob.rotation_euler = (0, 0, math.radians(rot))
    return ob

def setup(scn, w, h, samples=48):
    scn.render.engine = 'CYCLES'
    scn.cycles.samples = samples
    scn.cycles.device = 'CPU'
    scn.cycles.use_denoising = True
    scn.render.resolution_x, scn.render.resolution_y = w, h
    scn.view_settings.view_transform = 'Standard'
    scn.world = bpy.data.worlds.new('w')
    scn.world.use_nodes = True
    bg = scn.world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (0.5, 0.58, 0.7, 1)
    bg.inputs[1].default_value = 0.5 if samples > 30 else 0.4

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

def cam(loc, tgt, lens=22):
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    c.data.lens = lens
    bpy.context.collection.objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = c

