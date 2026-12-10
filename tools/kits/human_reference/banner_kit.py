# FarHaven crest banners. blender -b -P banner_kit.py -- <export folder> <unused>
# Pivot: top middle of the rod (pole banner: foot of the pole). Cloth faces -Y.
import bpy, bmesh, math, os, sys
from mathutils import Matrix

OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
# the cloth's rectangle inside the 864 x 1152 crest picture
U0, U1, V0, V1 = 106 / 864, 760 / 864, 1 - 1115 / 1152, 1 - 98 / 1152
MATS = {n: bpy.data.materials.new(n) for n in ("Banner", "Timber", "Iron")}


def obj(name, bm, slot):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[slot])
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    return o


def cloth(w, top, dy):
    h = w * 1017 / 654
    nx, nz = 24, 36
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    def at(i, k):
        u, v = i / nx, k / nz
        wave = math.sin(u * math.pi * 3 + 1.3 * v) * 0.035 * w * v + math.sin(v * math.pi * 1.5) * 0.02 * w
        return ((u - 0.5) * w, dy - 0.03 - abs(wave), top - v * h), (U0 + (U1 - U0) * u, V1 - (V1 - V0) * v)
    grid = [[bm.verts.new(at(i, k)[0]) for i in range(nx + 1)] for k in range(nz + 1)]
    for k in range(nz):
        for i in range(nx):
            keys = ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))
            f = bm.faces.new([grid[b][a] for a, b in keys])
            f.smooth = True
            for loop, (a, b) in zip(f.loops, keys):
                loop[uv].uv = at(a, b)[1]
    return obj("cloth", bm, "Banner")


def cyl(slot, r, a, b, segs=12):
    bm = bmesh.new()
    d = [b[i] - a[i] for i in range(3)]
    length = math.sqrt(sum(x * x for x in d))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=length)
    from mathutils import Vector
    rot = Vector((0, 0, 1)).rotation_difference(Vector(d).normalized()).to_matrix().to_4x4()
    bm.transform(Matrix.Translation([(a[i] + b[i]) / 2 for i in range(3)]) @ rot)
    bm.loops.layers.uv.new("UVMap")
    return obj("rod", bm, slot)


def ball(slot, r, at):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r, matrix=Matrix.Translation(at))
    bm.loops.layers.uv.new("UVMap")
    return obj("ball", bm, slot)


def hanging(w, top=0.0, dy=-0.1):
    half = w / 2 + 0.1 * w
    parts = [cloth(w, top, dy), cyl("Timber", 0.03 * w, (-half, dy, top), (half, dy, top))]
    for s in (-1, 1):
        parts.append(ball("Iron", 0.045 * w, (s * half, dy, top)))
        parts.append(cyl("Iron", 0.012 * w, (s * w * 0.45, dy, top), (s * w * 0.45, 0.02, top + 0.05)))
    return parts


def pole():
    parts = hanging(1.1, 3.9, -0.55)
    parts += [cyl("Iron", 0.07, (0.75, 0, 0), (0.75, 0, 4.25)), cyl("Iron", 0.17, (0.75, 0, 0), (0.75, 0, 0.35)),
              cyl("Iron", 0.04, (0.75, 0, 4.05), (-0.7, -0.55, 4.05)), cyl("Iron", 0.03, (0.75, 0, 3.4), (0.35, -0.2, 4.0)),
              ball("Iron", 0.11, (0.75, 0, 4.33))]
    return parts


for name, parts in (("SM_Banner_Wall", lambda: hanging(2.0)), ("SM_Banner_Great", lambda: hanging(3.6)), ("SM_Banner_Pole", pole)):
    made = parts()
    bpy.ops.object.select_all(action='DESELECT')
    for o in made:
        o.select_set(True)
    bpy.context.view_layer.objects.active = made[0]
    bpy.ops.object.join()
    o = made[0]
    o.name = o.data.name = name
    extra = []
    if name == "SM_Banner_Pole":
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((0.75, 0, 2.1)) @ Matrix.Diagonal((0.2, 0.2, 4.2, 1)))
        c = obj("UCX_%s_00" % name, bm, "Iron")
        extra.append(c)
        c.select_set(True)
    o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, mesh_smooth_type='FACE')
    for e in extra + [o]:
        bpy.data.objects.remove(e)
    print("PIECE", name)
