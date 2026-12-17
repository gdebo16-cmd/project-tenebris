"""Build the Olympus city set: python build.py <out dir> [name filter ...]. Writes <out>/<group>/<name>.fbx (UCX_ collision inside)."""
import sys, os, time
from common import *
import bpy
import build_kit as K
make, export = K.make, K.export     # the kit's sheet.py calls build.make
import city_ext, city_ground, city_int


def registry():
    return city_ext.REG + city_ground.REG + city_int.REG


if __name__ == '__main__':
    out, flt = sys.argv[1], sys.argv[2:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name, group, fn in registry():
        if flt and not any(f in name for f in flt):
            continue
        t = time.time()
        P, ob, cols = K.make(name, group, fn, seed=abs(hash(name)) % 1000)
        K.export(ob, cols, os.path.join(out, group, name + '.fbx'))
        print('%-44s %7d verts %7d faces  %d hulls  open %d  bad %d  %.1fs' % (name, P.stats[0], P.stats[1], len(cols), P.open_edges, P.bad_edges, time.time() - t), flush=True)
        bpy.data.objects.remove(ob)
        for c in cols:
            bpy.data.objects.remove(c)
