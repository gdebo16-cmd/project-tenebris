"""Contact sheet of the roof kit: each roof on a plain stone block. python roofs_preview.py <fbx root> <out png>"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from town_build import *
root, out = sys.argv[1:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
files = find_files([root])
names = sorted(n for n in files if 'Roof_' in n and n.startswith('SM_OrcC_Roof_') and 'Hip' not in n)
src = load_pieces(names, files)
stone = mk_ground_mat('S', (0.08, 0.08, 0.075), (0.25, 0.24, 0.22), 3.0, bump=0.8, brick=True)
for i, n in enumerate(names):
    x = (i - (len(names) - 1) / 2) * 16
    ob = src[n].copy(); ob.hide_render = False; ob.hide_viewport = False; ob.location = (x, 0, 6); bpy.context.scene.collection.objects.link(ob)
    slab('Base%d' % i, x - 5.2, -5.2, x + 5.2, 5.2, 0, 6, stone)
slab('Ground', -60, -30, 60, 30, -0.5, -0.01, mk_ground_mat('G', (0.04, 0.05, 0.03), (0.12, 0.14, 0.07), 1.5))
setup(1920, 700, 48, sky=(0.55, 0.62, 0.75), strength=0.9)
light('SUN', (0, 0, 60), 3.6, (1.0, 0.88, 0.7), rot=(48, 0, 35))
cam((0, -98, 26), (0, 0, 9), 42)
render(out)
