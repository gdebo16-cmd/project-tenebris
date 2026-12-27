"""Re-render saved pieces: python3 view.py out.jpg W H x0,z0,x1,z1|auto file.blend[@dx] ..."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
out, W, H, box = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
sc = reset()
obs = []
for a in sys.argv[5:]:
    f, _, dx = a.partition('@')
    with D.libraries.load(f, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith('SM_')]
    for o in dst.objects:
        link(o); o.location.x += float(dx or 0); o.rotation_euler.z = math.radians(float(os.environ.get('TURN', 22))); obs.append(o)
        for m in o.data.materials:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED' and n.inputs['Emission Strength'].default_value > 0:
                    n.inputs['Emission Strength'].default_value = float(os.environ.get('GLOW', 1.0))
bpy.context.view_layer.update()
lo = np.min([np.array(o.matrix_world @ Vector(c)) for o in obs for c in o.bound_box], 0)
hi = np.max([np.array(o.matrix_world @ Vector(c)) for o in obs for c in o.bound_box], 0)
if box != 'auto':
    x0, z0, x1, z1 = map(float, box.split(','))
    lo = np.array([x0, lo[1], z0]); hi = np.array([x1, hi[1], z1])
c = (lo + hi) / 2
ext = max((hi[2] - lo[2]), (hi[0] - lo[0]) * H / W) * 1.08
cen = os.environ.get('CEN')
view = tuple(float(v) for v in os.environ.get('VIEW', '0,-1.0,0.06').split(','))
studio(sc, flip=view[1] > 0, back_y=(hi[1] + 0.25) if view[1] < 0 else (lo[1] - 0.25), span=max(hi[2] - lo[2], hi[0] - lo[0], 0.6))
cam = camera(sc, c, ext / 2 / math.tan(math.atan(18 / 85)) , 85, view)
if W > H: cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36
render(sc, out, W, H, int(os.environ.get('SPP', 48)))
