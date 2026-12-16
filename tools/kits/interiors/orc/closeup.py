"""Close-up check render of a few pieces: python closeup.py <out png> <name fragment> [<name fragment> ...]"""
import sys
from preview import *

def main(out, frags):
    objs = build_all()
    for n, (g, o) in objs.items():
        o.hide_render = not any(f in n for f in frags)
    x = 0
    scn = bpy.context.scene
    for n, (g, o) in objs.items():
        if o.hide_render:
            continue
        bb = [Vector(c) for c in o.bound_box]
        w = max(c.x for c in bb) - min(c.x for c in bb)
        o.location = (x - min(c.x for c in bb), 0, 0)
        x += w + 0.8
    ground = bpy.data.materials.new('g'); ground.use_nodes = True
    ground.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.13, 0.12, 0.1, 1)
    bpy.ops.mesh.primitive_plane_add(size=100, location=(x / 2, 0, -0.01)); bpy.context.object.data.materials.append(ground)
    setup(scn, 1800, 1000, 40)
    light('SUN', (0, 0, 20), 3.2, (1, 0.93, 0.85), rot=(50, 0, -30))
    light('POINT', (x / 2, -4, 2.5), 400, (1, 0.7, 0.4), size=0.5)
    cam((x / 2, -x * 0.6 - 3, 2.2 + x * 0.08), (x / 2, 0, 1.3), 40)
    scn.render.filepath = out
    bpy.ops.render.render(write_still=True)

main(sys.argv[1], sys.argv[2:])
