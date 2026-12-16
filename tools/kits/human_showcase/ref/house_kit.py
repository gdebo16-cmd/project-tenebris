# Human house kit: snap-and-stack pieces on a 3 m grid, pivot on the grid corner.
#   blender -b -P house_kit.py -- <export folder> <render folder>
# Walls run along +X from the pivot, 3 m long and 3 m tall; the outside faces -Y.
# Every piece exports as its own FBX with UCX_ collision, UVs at 1 unit = 1 m.
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix, noise

OUT, SHOTS = sys.argv[sys.argv.index("--") + 1:][:2]
os.makedirs(OUT, exist_ok=True)
os.makedirs(SHOTS, exist_ok=True)
rnd = random.Random(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ---- materials (preview only; Unreal swaps in textured ones by slot name) ----
def material(name, dark, light, scale, rough=0.85, bump=0.4, stretch=(1, 1, 1), metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    bsdf = n["Principled BSDF"]
    coord = n.new("ShaderNodeNewGeometry")
    mapping = n.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = stretch
    link(coord.outputs["Position"], mapping.inputs["Vector"])
    tex = n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 9
    tex.inputs["Roughness"].default_value = 0.65
    link(mapping.outputs["Vector"], tex.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.36
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = (*light, 1)
    link(tex.outputs["Fac"], ramp.inputs["Fac"])
    link(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    b = n.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = bump
    b.inputs["Distance"].default_value = 0.02
    link(tex.outputs["Fac"], b.inputs["Height"])
    link(b.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return m


MATS = {
    "Plaster": material("Plaster", (0.42, 0.33, 0.22), (0.72, 0.62, 0.45), 2.2),
    "Timber": material("Timber", (0.035, 0.016, 0.007), (0.17, 0.085, 0.035), 5.0, 0.7, 0.8, (1, 1, 1)),
    "Stone": material("Stone", (0.09, 0.085, 0.075), (0.34, 0.31, 0.26), 3.4, 0.9, 0.9),
    "Shingle": material("Shingle", (0.055, 0.025, 0.018), (0.26, 0.11, 0.06), 4.0, 0.8, 0.6),
    "Iron": material("Iron", (0.015, 0.016, 0.018), (0.07, 0.07, 0.075), 9.0, 0.45, 0.3, metal=0.85),
    "Glass": material("Glass", (0.015, 0.03, 0.045), (0.07, 0.12, 0.16), 1.2, 0.08, 0.1),
}


# ---- building blocks ----
def piece_object(name, bm, slot):
    """Box-project UVs in metres, then make the object."""
    bm.normal_update()
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        axis = max(range(3), key=lambda i: abs(n[i]))
        a, b = [i for i in range(3) if i != axis]
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co[a], loop.vert.co[b])
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATS[slot])
    me.set_sharp_from_angle(angle=math.radians(50))
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


def block(parts, slot, center, size, bevel=0.012, lump=0.004, res=0.06, rot=(0, 0, 0), wonky=0.0, chips=0.0):
    """A hand-worked solid: rounded edges, uneven faces, optional chipped corners."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    for v in bm.verts:
        v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * wonky
    r = min(bevel, min(size) * 0.45)
    # slice each axis: two cuts hug the edges, the rest are evenly spaced
    for axis in range(3):
        h = size[axis] / 2
        cuts = [-h + r, h - r, -h + r * 0.35, h - r * 0.35]
        n = int(size[axis] / res)
        cuts += [-h + size[axis] * i / (n + 1) for i in range(1, n + 1)]
        normal = Vector([1 if i == axis else 0 for i in range(3)])
        for c in sorted(set(round(c, 4) for c in cuts)):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=normal * c, plane_no=normal)
    half = Vector(size) / 2
    seed = Vector((rnd.uniform(0, 99), rnd.uniform(0, 99), rnd.uniform(0, 99)))
    bm.normal_update()
    moves = []
    for v in bm.verts:
        p = v.co.copy()
        inner = Vector([max(-half[i] + r, min(half[i] - r, p[i])) for i in range(3)])
        d = p - inner
        edge = sum(1 for i in range(3) if abs(p[i]) > half[i] - r * 1.1)
        if d.length > r:
            p = inner + d.normalized() * r
        n = d.normalized() if d.length > 1e-5 else v.normal.copy()
        wave = noise.noise(p * 4.0 + seed) + 0.45 * noise.noise(p * 13.0 + seed)
        chip = max(0.0, noise.noise(p * 8.0 + seed * 3) - 0.2) * chips if edge >= 2 else 0.0
        moves.append((v, p + n * (wave * lump - chip)))
    for v, p in moves:
        v.co = p
    rotation = Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X')
    bm.transform(Matrix.Translation(center) @ rotation)
    parts.append(piece_object(slot, bm, slot))


def beam(parts, a, b, width, depth, y=0.0):
    """A hewn timber from point a to b, both (x, z), `depth` thick along Y."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    block(parts, "Timber", ((a[0] + b[0]) / 2, y, (a[1] + b[1]) / 2), (math.hypot(dx, dz), depth, width),
          bevel=0.022, lump=0.006, res=0.07, rot=(0, -math.atan2(dz, dx), 0), wonky=0.006, chips=0.03)


def peg(parts, x, z, face):
    block(parts, "Timber", (x, face, z), (0.045, 0.035, 0.045), bevel=0.014, lump=0.002, res=0.03)


def prism(parts, slot, pts, y0, y1):
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x, y0, z)) for x, z in pts])
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    bmesh.ops.translate(bm, vec=(0, y1 - y0, 0), verts=[v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(piece_object(slot, bm, slot))


def plaster(parts, x0, x1, z0, z1):
    if x1 - x0 > 0.02 and z1 - z0 > 0.02:
        block(parts, "Plaster", ((x0 + x1) / 2, 0, (z0 + z1) / 2), (x1 - x0, 0.2, z1 - z0), bevel=0.006, lump=0.007, res=0.07)


def box_hull(x0, x1, y0, y1, z0, z1):
    return [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]


# ---- shape language: pointed arches, jettied floors, flared stone feet, upswept roofs ----
JET = 0.3  # how far upper floors lean out past the grid line
# opening: x0, x1, sill, spring line (the pointed arch rises 0.75 x width above it)
OPENINGS = {"": None, "Window": (0.95, 2.05, 0.95, 1.75), "Door": (0.8, 2.2, 0.0, 1.55)}


def half_width(hole, z):
    x0, x1, z0, spring = hole
    w = x1 - x0
    if z <= spring:
        return w / 2
    t = (z - spring) / (0.75 * w)
    return 0.0 if t >= 1 else w / 2 * (1 - t ** 1.6)


def arch_points(hole, grow=0.0, n=8):
    """From the left spring, over the point, to the right spring."""
    x0, x1, z0, spring = hole
    w, cx = x1 - x0 + grow * 2, (x0 + x1) / 2
    left = [(cx - w / 2 * (1 - (i / n) ** 1.6), spring + w * 0.75 * i / n) for i in range(n + 1)]
    return left + [(2 * cx - x, z) for x, z in reversed(left[:-1])]


def apex(hole, grow=0.0):
    return hole[3] + (hole[1] - hole[0] + grow * 2) * 0.75


def shift(parts, dx=0.0, dy=0.0, dz=0.0):
    for o in parts:
        o.data.transform(Matrix.Translation((dx, dy, dz)))
    return parts


def moved(hulls, dx=0.0, dy=0.0, dz=0.0):
    return [[(x + dx, y + dy, z + dz) for x, y, z in h] for h in hulls]


def wall_hulls(hole):
    if not hole:
        return [box_hull(0, 3, -0.15, 0.15, 0, 3)]
    x0, x1, z0, spring = hole
    top = apex(hole)
    hulls = [box_hull(0, x0, -0.15, 0.15, 0, 3), box_hull(x1, 3, -0.15, 0.15, 0, 3), box_hull(x0, x1, -0.15, 0.15, top, 3)]
    if z0 > 0:
        hulls.append(box_hull(x0, x1, -0.15, 0.15, 0, z0))
    return hulls


def window(p, hole):
    x0, x1, z0, spring = hole
    cx, w, top = (x0 + x1) / 2, x1 - x0, apex(hole)
    prism(p, "Glass", [(x0, z0), (x1, z0)] + arch_points(hole)[::-1], -0.012, 0.012)
    block(p, "Timber", (cx, 0, (z0 + top) / 2), (0.06, 0.1, top - z0 - 0.04), res=0.1)
    for x in (x0 + 0.03, x1 - 0.03):
        block(p, "Timber", (x, 0, (z0 + spring) / 2), (0.07, 0.11, spring - z0), res=0.1)
    for z in (z0 + 0.035, spring):
        block(p, "Timber", (cx, 0, z), (w, 0.1, 0.065), res=0.1)
    pts = arch_points(hole, -0.02)
    for a, b in zip(pts, pts[1:]):
        beam(p, a, b, 0.07, 0.11)
    for face in (-0.02, 0.02):  # leaded glass
        x = x0 + 0.18
        while x < x1 - 0.05:
            h = (spring - z0) + 0.75 * w * max(0.0, 1 - abs(x - cx) / (w / 2)) ** 0.62
            block(p, "Iron", (x, face * 0.8, z0 + h / 2), (0.008, 0.008, h - 0.03), bevel=0.002, res=1, lump=0)
            x += 0.18
        z = z0 + 0.22
        while z < top - 0.1:
            block(p, "Iron", (cx, face * 0.8, z), (2 * half_width(hole, z) - 0.02, 0.008, 0.008), bevel=0.002, res=1, lump=0)
            z += 0.22


def shutters(p, hole, y):
    x0, x1, z0, spring = hole
    w, cx, h = x1 - x0, (x0 + x1) / 2, spring - z0 + 0.25
    for side in (-1, 1):
        sx = cx + side * (w / 2 + 0.16 + w / 4)
        for i in range(3):
            block(p, "Timber", (sx - w / 4 + w / 6 * (i + 0.5), y, z0 + h / 2 + rnd.uniform(-0.01, 0.01)),
                  (w / 6 - 0.012, 0.045, h), bevel=0.01, lump=0.003, wonky=0.004, chips=0.02)
        for z in (z0 + 0.18, z0 + h - 0.18):
            block(p, "Iron", (sx, y - 0.028, z), (w / 2 - 0.03, 0.016, 0.055), bevel=0.006, res=0.08, lump=0.001)


def solid_extrude(p, slot, pts, x0, x1, bevel=0.014):
    """A (y, z) outline given thickness along X, with softened edges."""
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x0, y, z)) for y, z in pts])
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    bmesh.ops.translate(bm, vec=(x1 - x0, 0, 0), verts=[v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect='EDGES', clamp_overlap=True)
    p.append(piece_object(slot, bm, slot))


def bracket(p, x, y=-0.15, reach=0.34, top=-0.09, drop=0.37):
    """A curved wooden brace under an overhang."""
    curve = [(y - reach + reach * 0.8 * math.sin(math.radians(a)), top - drop + (drop - 0.05) * math.cos(math.radians(a))) for a in range(0, 91, 10)]
    pts = [(y, top), (y - reach, top)] + curve + [(y, top - drop)]
    solid_extrude(p, "Timber", pts, x - 0.065, x + 0.065)


def jetty_trim(p):
    """The beam, joist ends and curved braces under an overhanging floor."""
    block(p, "Timber", (1.5, -JET, -0.02), (3.0, 0.4, 0.2), bevel=0.04, lump=0.007, wonky=0.005, chips=0.04)
    block(p, "Timber", (1.5, -JET / 2, 0.04), (3.0, JET, 0.06), res=0.2, lump=0.002)
    x = 0.12
    while x < 3.0:
        block(p, "Timber", (x, -JET - 0.19, -0.14), (0.11, 0.14, 0.11), bevel=0.02, lump=0.003, chips=0.02)
        x += 0.31
    for x in (0.3, 1.5, 2.7):
        bracket(p, x, y=-0.15, reach=0.34, top=-0.11, drop=0.46)


def timber_wall(kind, jetty=True):
    p, hole = [], OPENINGS[kind]
    if kind == "Door":
        beam(p, (0, 0.11), (0.8, 0.11), 0.22, 0.3)
        beam(p, (2.2, 0.11), (3, 0.11), 0.22, 0.3)
    else:
        beam(p, (0, 0.11), (3, 0.11), 0.22, 0.3)
    beam(p, (0, 2.89), (3, 2.89), 0.22, 0.31)
    for x in (0.09, 2.91):
        beam(p, (x, 0.22), (x, 2.78), 0.18, 0.28)
    if not hole:
        plaster(p, 0.1, 2.9, 0.2, 2.8)
        beam(p, (1.5, 0.22), (1.5, 2.78), 0.17, 0.27)
        beam(p, (0.18, 1.5), (1.42, 1.5), 0.15, 0.26)
        beam(p, (1.58, 1.5), (2.82, 1.5), 0.15, 0.26)
        for a, b in (((0.2, 0.24), (1.4, 1.4)), ((2.8, 0.24), (1.6, 1.4)), ((0.2, 2.76), (1.4, 1.62)), ((2.8, 2.76), (1.6, 1.62))):
            beam(p, a, b, 0.13, 0.25)
    else:
        x0, x1, z0, spring = hole
        cx, top = (x0 + x1) / 2, apex(hole)
        plaster(p, 0.1, x0, 0.2, 2.8)
        plaster(p, x1, 2.9, 0.2, 2.8)
        pts = arch_points(hole)
        mid = len(pts) // 2
        prism(p, "Plaster", pts[:mid + 1] + [(cx, 2.8), (x0, 2.8)], -0.1, 0.1)
        prism(p, "Plaster", pts[mid:] + [(x1, 2.8), (cx, 2.8)], -0.1, 0.1)
        for x in (x0 - 0.06, x1 + 0.06):
            beam(p, (x, 0.0 if kind == "Door" else 0.22), (x, spring + 0.02), 0.13, 0.31)
            beam(p, (x, spring), (x, 2.78), 0.12, 0.27)
        pts = arch_points(hole, 0.05)
        for a, b in zip(pts, pts[1:]):
            beam(p, a, b, 0.12, 0.33)
        beam(p, (cx, top + 0.08), (cx, 2.8), 0.12, 0.27)
        beam(p, (0.18, 1.5), (x0 - 0.12, 1.5), 0.13, 0.26)
        beam(p, (x1 + 0.12, 1.5), (2.82, 1.5), 0.13, 0.26)
        beam(p, (0.2, 0.24), (x0 - 0.16, 1.42), 0.11, 0.25)
        beam(p, (2.8, 0.24), (x1 + 0.16, 1.42), 0.11, 0.25)
        if kind == "Window":
            plaster(p, x0, x1, 0.2, z0)
            beam(p, (x0 - 0.1, z0 - 0.07), (x1 + 0.1, z0 - 0.07), 0.14, 0.38)
            beam(p, (x0 + 0.04, 0.24), (cx, z0 - 0.15), 0.11, 0.25)
            beam(p, (x1 - 0.04, 0.24), (cx, z0 - 0.15), 0.11, 0.25)
    for face in (-0.16, 0.16):
        for x in (0.09, 2.91):
            for z in (0.11, 2.89):
                peg(p, x, z, face)
    if kind == "Window":
        window(p, hole)
        shutters(p, hole, -0.19)
    hulls = wall_hulls(hole)
    if jetty:
        shift(p, dy=-JET)
        hulls = moved(hulls, dy=-JET)
        jetty_trim(p)
    return p, hulls


def flare(z):
    """How far the foot of a stone wall kicks out."""
    return 0.5 * max(0.0, 1 - z / 1.6) ** 1.8


def stone(p, x0, x1, z0, z1, depth=0.34):
    if x1 - x0 < 0.07:
        return
    out = flare((z0 + z1) / 2)
    block(p, "Stone", ((x0 + x1) / 2, rnd.uniform(-0.012, 0.012) - out / 2, (z0 + z1) / 2),
          (x1 - x0 - 0.016, depth + out + rnd.uniform(-0.03, 0.03), z1 - z0 - 0.016),
          bevel=0.045, lump=0.018, res=0.05, wonky=0.014, chips=0.07,
          rot=((flare(z0) - flare(z1)) * -0.5, 0, 0))


COURSES = (0.44, 0.38, 0.4, 0.34, 0.4, 0.34, 0.36, 0.34)


def stone_wall(kind):
    p, hole = [], OPENINGS[kind]
    z = 0.0
    for row, h in enumerate(COURSES):
        top = z + h
        spans = [(0.0, 3.0)]
        if hole and top > hole[2] + 0.05 and z < apex(hole, 0.14) - 0.05:
            half = max(half_width(hole, max(z, hole[2])), 0.0) + 0.12
            spans = [(0.0, 1.5 - half), (1.5 + half, 3.0)]
        for a, b in spans:
            x, first = a, row % 2 == 1
            while x < b - 0.01:
                width = rnd.uniform(0.2, 0.34) if first else rnd.uniform(0.36, 0.72)
                first = False
                end = min(b, x + width)
                if b - end < 0.2:
                    end = b
                stone(p, x, end, z, top)
                x = end
        z = top
    if hole:
        x0, x1, z0, spring = hole
        zz = z0
        while zz < spring - 0.05:  # dressed jambs
            hh = min(0.36, spring - zz)
            for x in (x0 - 0.07, x1 + 0.07):
                block(p, "Stone", (x, 0, zz + hh / 2), (0.17, 0.4, hh - 0.012), bevel=0.025, lump=0.006, chips=0.03)
            zz += hh
        pts = arch_points(hole, 0.09, 5)
        for a, b in zip(pts, pts[1:]):  # wedge stones around the arch
            block(p, "Stone", ((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2), (math.hypot(b[0] - a[0], b[1] - a[1]) + 0.02, 0.42, 0.2),
                  bevel=0.028, lump=0.006, chips=0.03, rot=(0, -math.atan2(b[1] - a[1], b[0] - a[0]), 0))
        cores = [(0, x0 - 0.1, 0, 3), (x1 + 0.1, 3, 0, 3), (x0 - 0.1, x1 + 0.1, apex(hole, 0.2), 3), (x0 - 0.1, x1 + 0.1, 0, z0 - 0.1)]
        if kind == "Window":
            block(p, "Stone", (1.5, -0.1, z0 - 0.07), (x1 - x0 + 0.32, 0.52, 0.14), bevel=0.03, lump=0.008, chips=0.04)
            window(p, hole)
    else:
        cores = [(0, 3, 0, 3)]
    for a, b, c, d in cores:
        if b - a > 0.02 and d - c > 0.02:
            block(p, "Stone", ((a + b) / 2, 0, (c + d) / 2), (b - a, 0.18, d - c), res=1, lump=0)
    return p, wall_hulls(hole)


def door():
    """Arched plank door; pivot on the hinge so it can swing open."""
    p = []
    for i in range(6):
        a, b = 0.23 * i + 0.004, 0.23 * (i + 1) - 0.004
        zs = [1.55 + 1.035 * max(0.0, 1 - abs(x - 0.69) / 0.69) ** 0.62 for x in (a, (a + b) / 2, b)]
        prism(p, "Timber", [(a, 0.02), (b, 0.02), (b, zs[2]), ((a + b) / 2, zs[1]), (a, zs[0])], -0.045, 0.045)
    for z in (0.35, 0.95, 1.55):
        for face in (-0.055, 0.055):
            block(p, "Iron", (0.56, face, z), (1.1, 0.02, 0.09), bevel=0.008, lump=0.002)
            for k in range(6):
                block(p, "Iron", (0.08 + k * 0.19, face * 1.25, z), (0.035, 0.025, 0.035), bevel=0.012, lump=0, res=0.1)
    for face in (-0.085, 0.085):
        for a in range(16):
            t = a * math.tau / 16
            block(p, "Iron", (1.14 + 0.075 * math.cos(t), face, 1.12 + 0.075 * math.sin(t)), (0.04, 0.022, 0.022),
                  bevel=0.008, lump=0, res=1, rot=(0, -(t + math.pi / 2), 0))
    return p, [box_hull(0, 1.38, -0.05, 0.05, 0, 2.55)]


def corner_stone():
    """Flared quoin pier for the ground-floor corners (outside is -X, -Y)."""
    p, z, row = [], 0.0, 0
    for h in COURSES:
        out = flare(z + h / 2)
        long, short = (0.62, 0.44) if row % 2 else (0.44, 0.62)
        sx, sy = long + out, short + out
        block(p, "Stone", (long - 0.22 - sx / 2, short - 0.22 - sy / 2, z + h / 2), (sx, sy, h - 0.016),
              bevel=0.05, lump=0.018, res=0.05, wonky=0.012, chips=0.07)
        z, row = z + h, row + 1
    return p, [box_hull(-0.3, 0.2, -0.3, 0.2, 0, 3)]


def corner_jetty():
    """Corner post of an overhanging floor; closes the gap where the two leaning walls meet."""
    p = []
    block(p, "Timber", (-JET, -JET, 1.5), (0.34, 0.34, 3.0), bevel=0.05, lump=0.009, wonky=0.008, chips=0.05)
    block(p, "Plaster", (-JET / 2, -JET, 1.5), (JET, 0.2, 2.8), bevel=0.004, lump=0.005, res=0.07)
    block(p, "Plaster", (-JET, -JET / 2, 1.5), (0.2, JET, 2.8), bevel=0.004, lump=0.005, res=0.07)
    for z in (0.11, 1.5, 2.89):
        block(p, "Timber", (-JET / 2, -JET - 0.04, z), (JET + 0.04, 0.24, 0.18), bevel=0.02, lump=0.005)
        block(p, "Timber", (-JET - 0.04, -JET / 2, z), (0.24, JET + 0.04, 0.18), bevel=0.02, lump=0.005)
    block(p, "Timber", (-JET, -JET, -0.02), (0.46, 0.46, 0.22), bevel=0.04, lump=0.007, chips=0.04)
    bracket(p, -JET, y=-0.05, reach=0.5, top=-0.12, drop=0.62)
    return p, [box_hull(-0.47, 0.0, -0.47, 0.0, 0, 3)]


def floor():
    p, y = [], 0.0
    while y < 2.99:
        w = min(rnd.uniform(0.24, 0.34), 3.0 - y)
        if 3.0 - y - w < 0.15:
            w = 3.0 - y
        split = rnd.uniform(0.9, 2.1)
        for a, b in ((0.0, split), (split, 3.0)):
            block(p, "Timber", ((a + b) / 2, y + w / 2, -0.04 + rnd.uniform(-0.004, 0.004)), (b - a - 0.008, w - 0.01, 0.08),
                  bevel=0.01, lump=0.003, res=0.1, chips=0.02)
        y += w
    for x in (0.12, 1.5, 2.88):
        block(p, "Timber", (x, 1.5, -0.17), (0.16, 3.0, 0.18), bevel=0.02, lump=0.005, chips=0.03)
    return p, [box_hull(0, 3, 0, 3, -0.2, 0)]


def stair():
    p = []
    for i in range(15):
        z = 0.2 * (i + 1)
        block(p, "Timber", (0.6, 0.3 * i + 0.16, z - 0.035), (1.12, 0.34, 0.07), bevel=0.014, lump=0.004, chips=0.03)
    angle = math.atan2(3.0, 4.5)
    for x in (0.04, 1.16):
        block(p, "Timber", (x, 2.25, 1.38), (0.09, math.hypot(4.5, 3.0), 0.3), bevel=0.018, lump=0.005, rot=(angle, 0, 0), chips=0.03)
    ramp = [(x, y, z) for x in (0, 1.2) for y, z in ((0, 0), (4.5, 3.0), (4.5, 2.7), (0.45, 0))]
    return p, [ramp]


# ---- roof: steep, with an upturned eave ----
EAVE, RIDGE, RISE, KICK = -1.15, 3.0, 4.6, 0.75


def roof_z(y):
    """Height of the roof surface above the wall top, y metres in from the grid line."""
    t = (y - EAVE) / (RIDGE - EAVE)
    return RISE * t ** 1.45 + KICK * (1 - t) ** 5 - 0.42


def roof_profile(n=40):
    return [(y, roof_z(y)) for y in (EAVE + (RIDGE - EAVE) * i / n for i in range(n + 1))]


def along(pts, s):
    """Point and slope angle s metres up a polyline."""
    for (ay, az), (by, bz) in zip(pts, pts[1:]):
        L = math.hypot(by - ay, bz - az)
        if s <= L:
            return ay + (by - ay) * s / L, az + (bz - az) * s / L, math.atan2(bz - az, by - ay)
        s -= L
    return pts[-1][0], pts[-1][1], math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])


def run_length(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def shingle_roof(p, pts, x0, x1, step=0.22):
    solid_extrude(p, "Timber", pts + [(y, z - 0.07) for y, z in pts[::-1]], x0, x1, bevel=0)
    length = run_length(pts)
    s, r = 0.1, 0
    while s < length - 0.05:
        x = x0 - (0.12 if r % 2 else 0)
        while x < x1 - 0.02:
            w = rnd.uniform(0.17, 0.27)
            a, b = max(x0, x), min(x1, x + w)
            x += w
            if b - a < 0.04:
                continue
            y, z, ang = along(pts, s + rnd.uniform(-0.025, 0.025))
            block(p, "Shingle", ((a + b) / 2, y - math.sin(ang) * 0.045, z + math.cos(ang) * 0.045),
                  (b - a - 0.012, min(0.36, (length - s) * 2), 0.035 + rnd.uniform(0, 0.012)),
                  bevel=0.012, lump=0.004, res=0.12, wonky=0.007, chips=0.03, rot=(ang - 0.085, 0, 0))
        s, r = s + step, r + 1


def roof():
    """3 m of one roof side. Pivot on the grid line at wall-top height; rises toward +Y to the ridge."""
    p, pts = [], roof_profile()
    shingle_roof(p, pts, 0.0, 3.0)
    for x in (0.2, 1.1, 1.9, 2.8):  # curved rafter tails under the eave
        solid_extrude(p, "Timber", [(y, z - 0.07) for y, z in pts[:16]] + [(y, z - 0.2) for y, z in pts[:16][::-1]], x - 0.06, x + 0.06)
    block(p, "Timber", (1.5, 2.98, roof_z(3.0) + 0.08), (3.0, 0.2, 0.2), bevel=0.05, lump=0.006)
    hulls = [[(x, y, z + dz) for x in (0, 3) for y, z in (pts[i], pts[i + 8]) for dz in (-0.12, 0.14)] for i in range(0, 40, 8)]
    return p, hulls


def verge():
    """Carved edge board for the open end of a roof; mirror it for the other end."""
    p, pts = [], roof_profile()
    solid_extrude(p, "Timber", [(y, z + 0.1) for y, z in pts] + [(y, z - 0.24) for y, z in pts[::-1]], -0.42, -0.3)
    solid_extrude(p, "Timber", [(y, z + 0.18) for y, z in pts] + [(y, z + 0.08) for y, z in pts[::-1]], -0.45, -0.24)
    shingle_roof(p, pts, -0.32, 0.0)
    length, s = run_length(pts), 0.3
    while s < length - 0.3:  # teeth
        y, z, ang = along(pts, s)
        solid_extrude(p, "Timber", [(y - 0.07, z - 0.22), (y + 0.09, z - 0.18), (y + 0.02, z - 0.42)], -0.41, -0.32)
        s += 0.3
    top = roof_z(3.0)
    block(p, "Timber", (-0.36, 3.0, top + 0.45), (0.1, 0.1, 0.95), bevel=0.03, lump=0.004)
    block(p, "Iron", (-0.36, 3.0, top + 1.05), (0.05, 0.05, 0.32), bevel=0.02, lump=0)
    return p, []


def gable():
    """Half the end wall under the roof, leaning out like the floor below. Mirror for the other half."""
    p, top = [], [(y, z - 0.16) for y, z in roof_profile() if -JET <= y]
    outline = [(-JET, 0.0), (3.0, 0.0)] + top[::-1]
    prism(p, "Plaster", outline, -0.1, 0.1)
    beam(p, (-JET, 0.1), (3.0, 0.1), 0.2, 0.34)
    for a, b in zip(top[::3], top[3::3]):
        beam(p, a, b, 0.17, 0.3)
    z_at = lambda x: roof_z(x) - 0.2
    beam(p, (2.93, 0.2), (2.93, z_at(2.9)), 0.15, 0.28)
    for x in (0.75, 1.8):
        beam(p, (x, 0.2), (x, z_at(x)), 0.14, 0.27)
    rail = z_at(1.8) * 0.62
    beam(p, (0.75, rail), (3.0, rail), 0.14, 0.29)
    beam(p, (0.82, 0.22), (1.74, rail - 0.1), 0.12, 0.25)
    beam(p, (1.86, rail - 0.1), (2.86, 0.22), 0.12, 0.25)
    beam(p, (1.86, rail + 0.1), (2.86, z_at(2.4)), 0.12, 0.25)
    shift(p, dy=-JET)
    block(p, "Timber", (1.35, -JET, -0.04), (3.3, 0.44, 0.16), bevel=0.04, lump=0.006, chips=0.04)
    x = -0.2
    while x < 3.0:
        block(p, "Timber", (x, -JET - 0.19, -0.15), (0.1, 0.12, 0.1), bevel=0.02, lump=0.003)
        x += 0.31
    return p, [[(x, y - JET, z) for y in (-0.15, 0.15) for x, z in ((-JET, 0), (3, 0), (3, roof_z(3.0) - 0.1))]]


def gable_window():
    """Arched attic window; pivot at the middle of its sill, sits on the face of a gable."""
    p, hole = [], (-0.4, 0.4, 0.0, 0.7)
    window(p, hole)
    pts = arch_points(hole, 0.07)
    for a, b in zip(pts, pts[1:]):
        beam(p, a, b, 0.13, 0.2)
    for x in (-0.46, 0.46):
        beam(p, (x, 0.0), (x, 0.74), 0.12, 0.2)
    block(p, "Timber", (0, -0.06, -0.06), (1.16, 0.28, 0.12), bevel=0.03, lump=0.004)
    for x in (-0.35, 0.35):
        bracket(p, x, y=0.02, reach=0.18, top=-0.11, drop=0.22)
    return p, []


def dormer():
    """Little gabled window that sits on a roof side. Pivot at the foot of its front face."""
    p = []
    prism(p, "Plaster", [(-0.55, -0.3), (0.55, -0.3), (0.55, 1.1), (0.0, 1.85), (-0.55, 1.1)], -0.08, 0.08)
    for x in (-0.55, 0.55):
        beam(p, (x, -0.3), (x, 1.1), 0.13, 0.22)
        solid_extrude(p, "Plaster", [(0.05, -0.3), (1.0, 1.1), (0.05, 1.1)], x - 0.05, x + 0.05, bevel=0)
    for side in (-1, 1):  # two swept roof planes running back into the main roof
        prof = [(side * 0.92, 1.0), (side * 0.7, 1.05), (side * 0.45, 1.34), (side * 0.2, 1.68), (0.0, 2.0)]
        for (ax, az), (bx, bz) in zip(prof, prof[1:]):
            ang, L = math.atan2(bz - az, bx - ax), math.hypot(bx - ax, bz - az)
            for k in range(7):
                block(p, "Shingle", ((ax + bx) / 2, -0.2 + k * 0.24, (az + bz) / 2 + 0.03), (L + 0.05, 0.23, 0.045),
                      bevel=0.012, lump=0.004, res=0.12, wonky=0.006, chips=0.025, rot=(0, -ang, 0))
        for a, b in zip(prof, prof[1:]):
            beam(p, (a[0], a[1] - 0.06), (b[0], b[1] - 0.06), 0.11, 0.12, y=-0.28)
    n = len(p)
    window(p, (-0.32, 0.32, 0.2, 0.75))
    shift(p[n:], dy=-0.09)
    block(p, "Timber", (0, -0.14, 0.13), (0.86, 0.22, 0.1), bevel=0.025, lump=0.004)
    return p, [box_hull(-0.6, 0.6, -0.15, 0.9, -0.3, 1.8)]


# ---- corner turret: pivot on the grid corner, centred where the leaning walls meet ----
TX, TY, TR = -JET, -JET, 1.05


def ring(p, slot, radius, z, height, depth, count=22, bevel=0.02, **kw):
    for i in range(count):
        a = (i + 0.5) * math.tau / count
        block(p, slot, (TX + radius * math.cos(a), TY + radius * math.sin(a), z),
              (depth, math.tau * radius / count - 0.008, height), bevel=bevel, res=0.2, rot=(0, 0, a), **kw)


def drum(p, radius, z0, z1, slot="Plaster", top=None, segs=36):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=radius, radius2=top or radius, depth=z1 - z0,
                          matrix=Matrix.Translation((TX, TY, (z0 + z1) / 2)))
    p.append(piece_object(slot, bm, slot))


def round_hull(radius, z0, z1):
    return [(TX + radius * math.cos(i * math.tau / 10), TY + radius * math.sin(i * math.tau / 10), z) for i in range(10) for z in (z0, z1)]


def turret_base():
    """Stone corbelling that carries the turret; occupies the top of the floor below."""
    p = []
    for k, (z, r) in enumerate(((-1.35, 0.3), (-1.07, 0.5), (-0.79, 0.69), (-0.51, 0.88), (-0.23, 1.07))):
        drum(p, r - 0.14, z - 0.14, z + 0.14, "Stone", r - 0.03, 18)
        ring(p, "Stone", r - 0.08, z, 0.28, 0.2, count=7 + k * 3, lump=0.012, chips=0.06, wonky=0.01)
    drum(p, 0.06, -1.8, -1.45, "Stone", 0.22, 12)
    return p, [round_hull(TR, -0.7, 0.0)]


def turret_drum():
    p = []
    drum(p, TR, 0.0, 3.0)
    for z, h in ((0.06, 0.2), (2.9, 0.2), (0.85, 0.12)):
        ring(p, "Timber", TR + 0.02, z, h, 0.14, count=24)
    ring(p, "Timber", TR + 0.1, -0.1, 0.12, 0.2, count=18)
    for i in range(8):
        a = i * math.tau / 8
        block(p, "Timber", (TX + (TR + 0.01) * math.cos(a), TY + (TR + 0.01) * math.sin(a), 1.5), (0.09, 0.13, 2.8),
              bevel=0.02, lump=0.005, rot=(0, 0, a))
    for deg in (202.5, 247.5, 292.5):
        hole, w = (-0.27, 0.27, 1.05, 1.9), []
        window(w, hole)
        pts = arch_points(hole, 0.05, 5)
        for a, b in zip(pts, pts[1:]):
            beam(w, a, b, 0.1, 0.12)
        for x in (-0.32, 0.32):
            beam(w, (x, 1.0), (x, 1.9), 0.09, 0.12)
        block(w, "Timber", (0, -0.05, 0.98), (0.8, 0.2, 0.1), bevel=0.025)
        turn = Matrix.Rotation(math.radians(deg + 90), 4, 'Z')
        for o in w:
            o.data.transform(Matrix.Translation((TX, TY, 0)) @ turn @ Matrix.Translation((0, -TR - 0.02, 0)))
        p.extend(w)
    return p, [round_hull(TR + 0.08, 0, 3)]


def turret_spire():
    """Flared shingle cone with a finial."""
    p = []

    def radius(z):
        t = z / 3.9
        return (TR + 0.42) * (1 - t) ** 1.35 + 0.22 * (1 - t) ** 7 + 0.04
    ring(p, "Timber", TR + 0.08, 0.0, 0.22, 0.18, count=22)
    drum(p, TR + 0.3, 0.08, 0.2, "Timber")
    z, k = 0.16, 0
    while z < 3.75:
        r0, r1 = radius(z), radius(min(3.9, z + 0.2))
        tilt = math.atan2(r0 - r1, 0.2)
        count = max(6, int(math.tau * r0 / 0.19))
        for i in range(count):
            a = (i + 0.5 * (k % 2)) * math.tau / count
            r = (r0 + r1) / 2 + 0.03
            block(p, "Shingle", (TX + r * math.cos(a), TY + r * math.sin(a), z + 0.1),
                  (0.04, math.tau * r0 / count - 0.006, math.hypot(0.2, r0 - r1) + 0.1),
                  bevel=0.012, lump=0.003, res=0.15, wonky=0.006, chips=0.02, rot=(0, -(tilt + 0.09), a))
        drum(p, max(0.03, r0 - 0.03), z, z + 0.2, "Shingle", max(0.02, r1 - 0.03), 20)
        z, k = z + 0.19, k + 1
    drum(p, 0.09, 3.75, 4.05, "Iron", 0.03, 10)
    block(p, "Iron", (TX, TY, 4.35), (0.035, 0.035, 0.7), bevel=0.012, lump=0)
    block(p, "Iron", (TX, TY, 4.3), (0.16, 0.16, 0.16), bevel=0.075, lump=0)
    return p, [round_hull(TR + 0.3, 0, 0.8), round_hull(0.6, 0.8, 2.4)]


# ---- build, export, preview ----
BUILDERS = {
    "Stone_Wall": lambda: stone_wall(""), "Stone_Window": lambda: stone_wall("Window"), "Stone_Door": lambda: stone_wall("Door"),
    "Stone_Corner": corner_stone,
    "Jetty_Wall": lambda: timber_wall(""), "Jetty_Window": lambda: timber_wall("Window"), "Jetty_Corner": corner_jetty,
    "Timber_Wall": lambda: timber_wall("", False), "Timber_Window": lambda: timber_wall("Window", False), "Timber_Door": lambda: timber_wall("Door", False),
    "Door": door, "Floor": floor, "Stair": stair,
    "Roof": roof, "Roof_Verge": verge, "Gable": gable, "Gable_Window": gable_window, "Dormer": dormer,
    "Turret_Base": turret_base, "Turret_Drum": turret_drum, "Turret_Spire": turret_spire,
}


def build(name, builder):
    parts, hulls = builder()
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    ob = parts[0]
    ob.name = ob.data.name = "SM_HK_" + name
    colliders = []
    for i, pts in enumerate(hulls):
        bm = bmesh.new()
        bmesh.ops.convex_hull(bm, input=[bm.verts.new(q) for q in pts])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("c")
        bm.to_mesh(me)
        bm.free()
        c = bpy.data.objects.new("UCX_%s_%02d" % (ob.name, i), me)
        scene.collection.objects.link(c)
        colliders.append(c)
    bpy.ops.object.select_all(action='DESELECT')
    for o in [ob] + colliders:
        o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, ob.name + ".fbx"), use_selection=True, mesh_smooth_type='FACE')
    for c in colliders:
        bpy.data.objects.remove(c)
    print("PIECE", ob.name, len(ob.data.polygons), "faces")
    return ob


kit = {name: build(name, fn) for name, fn in BUILDERS.items()}
for o in kit.values():
    scene.collection.objects.unlink(o)


def place(name, x, y, z, turn=0, mirror=False):
    o = kit[name].copy()
    o.location, o.rotation_euler = (x, y, z), (0, 0, math.radians(turn))
    if mirror:
        o.scale = (-1, 1, 1)
    scene.collection.objects.link(o)


# a 6 x 6 m house, gable to the street, snapped exactly as it would be in the editor
for i in range(2):
    place(("Stone_Door", "Stone_Window")[i], 3 * i, 0, 0)
    place("Stone_Wall", 3 * i + 3, 6, 0, 180)
    place(("Stone_Window", "Stone_Wall")[i], 0, 3 * i + 3, 0, -90)
    place(("Stone_Wall", "Stone_Window")[i], 6, 3 * i, 0, 90)
    place("Jetty_Window", 3 * i, 0, 3)
    place("Jetty_Wall", 3 * i + 3, 6, 3, 180)
    place(("Jetty_Window", "Jetty_Wall")[i], 0, 3 * i + 3, 3, -90)
    place("Jetty_Window", 6, 3 * i, 3, 90)
    for j in range(2):
        place("Floor", 3 * i, 3 * j, 3.0)
    place("Roof", 0, 3 * i + 3, 6.0, -90)
    place("Roof", 6, 3 * i, 6.0, 90)
for x, y, turn in ((0, 0, 0), (6, 0, 90), (6, 6, 180), (0, 6, -90)):
    place("Stone_Corner", x, y, 0, turn)
    place("Jetty_Corner", x, y, 3, turn)
place("Gable", 0, 0, 6.0)
place("Gable", 6, 0, 6.0, 0, True)
place("Gable", 6, 6, 6.0, 180)
place("Gable", 0, 6, 6.0, 180, True)
place("Gable_Window", 3, -JET - 0.16, 7.25)
# verges: local X runs along the ridge, so mirroring sends one to the other end
place("Roof_Verge", 0, 0, 6.0, -90, True)
place("Roof_Verge", 0, 6, 6.0, -90)
place("Roof_Verge", 6, 0, 6.0, 90)
place("Roof_Verge", 6, 6, 6.0, 90, True)
place("Turret_Base", 6, 0, 3.0, 90)
place("Turret_Drum", 6, 0, 3.0, 90)
place("Turret_Drum", 6, 0, 6.0, 90)
place("Turret_Spire", 6, 0, 9.0, 90)
place("Dormer", 0.35, 3.0, 7.3, -90)
place("Door", 0.81, 0.02, 0.0)

bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=60)
bm.transform(Matrix.Translation((3, 3, -0.005)))
piece_object("ground", bm, "Stone").data.materials[0] = material("Dirt", (0.07, 0.05, 0.032), (0.17, 0.13, 0.085), 1.4)

glow = MATS["Glass"].node_tree.nodes["Principled BSDF"]
glow.inputs["Emission Color"].default_value = (1.0, 0.55, 0.18, 1)
glow.inputs["Emission Strength"].default_value = 2.2

world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.28, 0.36, 0.62, 1)
bg.inputs[1].default_value = 0.75
sun = bpy.data.lights.new("sun", 'SUN')
sun.energy, sun.color, sun.angle = 3.6, (1.0, 0.82, 0.6), 0.02
s = bpy.data.objects.new("sun", sun)
s.rotation_euler = (math.radians(60), 0, math.radians(-35))
scene.collection.objects.link(s)

cam = bpy.data.cameras.new("cam")
co = bpy.data.objects.new("cam", cam)
scene.collection.objects.link(co)
scene.camera = co
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
    try:
        prefs.compute_device_type = kind
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = 'GPU'
            break
    except Exception:
        pass
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
for shot, eye, target, lens in (("left", (-15.0, -9.0, 8.5), (1.0, 2.5, 6.6), 50),
                                ("house", (-3.0, -22.0, 4.6), (3.3, 1.0, 5.9), 45),
                                ("side", (19.0, -14.0, 7.0), (3.3, 2.0, 5.6), 45),
                                ("close", (10.5, -8.0, 3.0), (4.4, 0.0, 3.9), 40)):
    co.location, cam.lens = eye, lens
    co.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x, scene.render.resolution_y = 1000, 1200
    scene.render.filepath = os.path.join(SHOTS, shot + ".png")
    bpy.ops.render.render(write_still=True)
print("DONE", scene.cycles.device)
