"""One piece, explicit camera: python shot.py <piece> <out.jpg> cx,cy,cz tx,ty,tz [lens] [lift z] """
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, studio, build
name, out = sys.argv[1], sys.argv[2]
cam = tuple(map(float, sys.argv[3].split(',')))
tgt = tuple(map(float, sys.argv[4].split(',')))
lens = float(sys.argv[5]) if len(sys.argv) > 5 else 40
lift = float(sys.argv[6]) if len(sys.argv) > 6 else 0
bpy.ops.wm.read_factory_settings(use_empty=True)
studio.setup((1400, 900), 36)
studio.ground(200)
for (n, g, fn) in build.registry():
    if n == name:
        P, ob, c = build.make(n, g, fn, seed=abs(hash(n)) % 1000)
        for o in c:
            o.hide_render = True
        ob.location.z = lift
        print(n, P.stats)
studio.camera(cam, tgt, lens)
studio.render(out)
