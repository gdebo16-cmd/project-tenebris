"""Does each sword sit in and slide out of its scabbard without touching it? python3 fitcheck.py <outroot> <Type_Tn_Tier>..."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from mathutils.bvhtree import BVHTree
import sword as S
root = sys.argv[1]


def load(path):
    before = set(D.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in D.objects if o not in before]
    ob = [o for o in new if o.type == 'MESH'][0]
    M = ob.matrix_world
    v = [M @ x.co for x in ob.data.vertices]; f = [tuple(p.vertices) for p in ob.data.polygons]
    return v, f


for name in sys.argv[2:]:
    reset()
    fit = json.load(open(f'{root}/Scabbard_{name}/fit.json')); z = fit['sheathed_z_cm'] / 100
    sv, sf = load(f'{root}/{name}/SM_{name}.fbx'); cv, cf = load(f'{root}/Scabbard_{name}/SM_Scabbard_{name}.fbx')
    R = z0 = 0
    if name.startswith('Curved'):      # a curved blade leaves along its own circle
        R = S.BEND[int(name.split('_T')[1][0]) - 1]; z0 = S.KIND['curved']['grip'] / 2 + 0.012 + z
    # the lining is closed off 7 cm down; the blade passes through that hidden floor on purpose
    deep = lambda p: z0 + R * math.atan2(p.z - z0, p.x + R) if R and p.z > z0 else p.z
    floor = {i for i, p in enumerate(cf) if all(abs(deep(cv[k]) - 0.07) < 1e-4 for k in p)}
    keep = [p for i, p in enumerate(cf) if i not in floor]
    scab = BVHTree.FromPolygons(cv, keep)
    res = []
    def moved(v, up):
        v = v + Vector((0, 0, z))
        if not R: return v - Vector((0, 0, up))
        c = Vector((-R, 0, z0)); return c + Matrix.Rotation(up / R, 3, 'Y') @ (v - c)
    for up in (0, 0.0005, 0.005, 0.02, 0.05, 0.1, 0.2, 0.4):
        sw = BVHTree.FromPolygons([moved(v, up) for v in sv], sf)
        hit = scab.overlap(sw); res.append(len(hit))
        if hit and up == 0:
            zs = [cv[keep[a][0]].z for a, b in hit]; print('   touches at z', round(min(zs), 4), round(max(zs), 4))
    print(name, 'lengths cm: scabbard %.1f' % (100 * max(v.z for v in cv)), 'widest %.2f x %.2f' % (200 * max(abs(v.x) for v in cv), 200 * max(abs(v.y) for v in cv)),
          'overlaps while drawing', res, 'OK' if not any(res) else 'TOUCHES')
