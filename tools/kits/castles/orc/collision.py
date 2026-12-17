"""UCX_ collision: surface voxels (0.5 m) of a piece, merged greedily into boxes. Boxes are convex, as Unreal needs."""
import bpy, bmesh, math
from mathutils import Vector

STEP = 0.5


def voxels(ob, step=STEP):
    me = ob.data
    me.calc_loop_triangles()
    occ = set()
    vs = me.vertices
    for t in me.loop_triangles:
        a, b, c = (vs[i].co for i in t.vertices)
        L = max((b - a).length, (c - a).length, (c - b).length)
        n = max(1, int(L / (step * 0.4)) + 1)
        for i in range(n + 1):
            for j in range(n + 1 - i):
                u, v = i / n, j / n
                p = a + (b - a) * u + (c - a) * v
                occ.add((math.floor(p.x / step), math.floor(p.y / step), math.floor(p.z / step)))
    return occ


def boxes(occ):
    """Greedy merge: runs along x, then stack runs along y, then layers along z."""
    left = set(occ)
    out = []
    for key in sorted(left, key=lambda k: (k[2], k[1], k[0])):
        if key not in left:
            continue
        x, y, z = key
        x2 = x
        while (x2 + 1, y, z) in left:
            x2 += 1
        y2 = y
        while all((xx, y2 + 1, z) in left for xx in range(x, x2 + 1)):
            y2 += 1
        z2 = z
        while all((xx, yy, z2 + 1) in left for xx in range(x, x2 + 1) for yy in range(y, y2 + 1)):
            z2 += 1
        for xx in range(x, x2 + 1):
            for yy in range(y, y2 + 1):
                for zz in range(z, z2 + 1):
                    left.discard((xx, yy, zz))
        out.append((x, y, z, x2, y2, z2))
    return out


def make_ucx(ob, step=STEP):
    """Returns the list of UCX_ box objects for a baked piece (kept out of the main mesh)."""
    bx = boxes(voxels(ob, step))
    res = []
    for i, (x, y, z, x2, y2, z2) in enumerate(bx):
        lo = Vector((x * step, y * step, z * step)); hi = Vector(((x2 + 1) * step, (y2 + 1) * step, (z2 + 1) * step))
        vs = [(lo.x if a == 0 else hi.x, lo.y if b == 0 else hi.y, lo.z if c == 0 else hi.z)
              for a in (0, 1) for b in (0, 1) for c in (0, 1)]
        fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        me = bpy.data.meshes.new('UCX_%s_%02d' % (ob.name, i))
        me.from_pydata(vs, [], fs); me.update()
        o = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(o)
        res.append(o)
    return res
