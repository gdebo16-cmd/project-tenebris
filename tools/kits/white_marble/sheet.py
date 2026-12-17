"""Render a contact sheet: python sheet.py <out.jpg> <layout cols> <spacing> <cam x y z> <target x y z> <lens> name_filter..."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import studio
import build
from lib import *


def run(out, names, cols=0, spacing=0, cam=None, target=None, lens=40, res=(1800, 1000), samples=36, rowmax=46.0, view=(0.5, -1.0, 0.42), gap=2.5):
    """Lay the pieces out left to right in rows (by their real size), frame them with one camera and render."""
    import math
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    studio.setup(res, samples)
    reg = [r for r in build.registry() if any(n == r[0] or (n.endswith('*') and r[0].startswith(n[:-1])) for n in names)]
    key = lambda r: min(i for i, n in enumerate(names) if n == r[0] or (n.endswith('*') and r[0].startswith(n[:-1])))
    reg.sort(key=key)
    items = []
    for (name, group, fn) in reg:
        t = time.time()
        P, ob, c = build.make(name, group, fn, seed=abs(hash(name)) % 1000)
        for o in c:
            o.hide_render = True
            o.hide_viewport = True
        bb = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
        mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
        mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
        items.append((ob, c, mn, mx))
        print('%-40s %7d verts  %.1fs' % (name, P.stats[0], time.time() - t), flush=True)
    x = y = rowh = 0.0
    xmax = 0.0
    rows = []
    for ob, c, mn, mx in items:
        w, d = mx.x - mn.x, mx.y - mn.y
        if x > 0 and x + w > rowmax:
            x = 0.0
            y -= rowh + gap
            rowh = 0.0
        off = Vector((x - mn.x, y - mx.y, 0))
        for o in [ob] + c:
            o.location = off
        x += w + gap
        rowh = max(rowh, d)
        xmax = max(xmax, x)
    ymin = y - rowh
    cx, cy = (xmax - gap) / 2, ymin / 2
    hmax = max(mx.z for _, _, mn, mx in items)
    studio.ground(max(xmax, -ymin, hmax) * 8)
    v = Vector(view).normalized()
    fov = 2 * math.atan(18.0 / lens)
    D = (xmax / 2) / math.tan(fov / 2) * 1.12 + (-ymin) * 0.6 + hmax * 0.5
    cam_loc = Vector((cx, cy, hmax * 0.35)) + v * D
    studio.camera(tuple(cam_loc), (cx, cy, hmax * 0.4), lens)
    studio.render(out)


if __name__ == '__main__':
    pass
