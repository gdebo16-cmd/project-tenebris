"""Close-up check of the stone: python closeup.py <png>"""
import sys
from render import *
from castle_interior import *
import pieces_props as PR, pieces_walls as W, pieces_structure as S, pieces_stairs as A, pieces_levels as G
bpy.ops.wm.read_factory_settings(use_empty=True)
mats = get_mats()
def mk(f):
    P = f(); ob = P.build(mats); bake_shade(ob, soot_at=SOOT.get(P.name)); return ob
def put_(ob, x, y, z=0, rot=0):
    o = ob.copy(); bpy.context.collection.objects.link(o); o.location = (x, y, z); o.rotation_euler = (0, 0, math.radians(rot))
    dm = ob.dimensions; ax = max(range(3), key=lambda i: dm[i])
    for i, a in enumerate('xyz'): o['g' + a] = 1.0 if i == ax else 0.0
    return o
w = mk(W.wall_window); d = mk(W.wall_door); fl = mk(lambda: S.floor_flagstone()); col = mk(S.column_round); sp = mk(A.stair_spiral); pn = mk(S.panelled_window)
tb = mk(PR.table_high); ch = mk(PR.chest); ba = mk(PR.barrel); bn = mk(PR.bench_long)
for o in (w, d, fl, col, sp, pn, tb, ch, ba, bn): o.hide_render = True
for o, x, y, z, r in ((w, 0, 0, 0, 0), (d, 4, 0, 0, 0), (fl, 0, 2.5, 0, 0), (fl, 4, 2.5, 0, 0), (col, -1.2, 3.0, 0, 0), (pn, -4, 0, 0, 0), (sp, 8.5, 2.0, 0, 0), (tb, 4.2, 4.6, 0, 0), (bn, 4.2, 3.7, 0, 0), (ch, 1.1, 4.4, 0, 20), (ba, 2.3, 4.0, 0, 0)):
    c = put_(o, x, y, z, r); c.hide_render = False
scn = bpy.context.scene
setup(scn, 2000, 1100, 56)
scn.world.node_tree.nodes['Background'].inputs[1].default_value = 0.3
light('SUN', (0, 0, 30), 2.0, (1, 0.85, 0.65), rot=(55, 0, 25))
light('POINT', (1.5, 3.0, 2.4), 700, (1.0, 0.6, 0.3), size=0.3)
cam((2.4, 8.5, 2.6), (2.2, 0.0, 1.2), 28)
scn.render.filepath = sys.argv[1]
bpy.ops.render.render(write_still=True)
