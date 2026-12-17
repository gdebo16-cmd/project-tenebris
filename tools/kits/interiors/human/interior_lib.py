"""Building blocks for the human interior kit (Blender, pip `bpy`).

Units are metres; the exterior human kit snaps on a 3 m grid, and so does this one.
A piece is a `Piece`: one mesh, one material slot per kind of stuff. `box()`, `cyl()`,
`solid()` and `beam()` add bevelled, lumpy, hand-worked solids (no sharp CG edges).
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

# Material slots. The names are what Unreal swaps by (see README.md).
SLOTS = [
    "M_HumanInt_Wall",      # plaster (Unreal: MI_Building_Ms_plaster_old)
    "M_HumanInt_Timber",    # oak (MI_Building_Timber)
    "M_HumanInt_Stone",     # dressed stone (MI_Building_Ms_stonewall)
    "M_HumanInt_Floor",     # flagstone (Megascans Flagstone_Floor_vhogcgc)
    "M_HumanInt_Metal",
    "M_HumanInt_Fabric",
    "M_HumanInt_Fur",
    "M_HumanInt_Pottery",
    "M_HumanInt_Glow",      # flames, candle glow
    "M_HumanInt_Foliage",
    "M_HumanInt_Straw",
    "M_HumanInt_Trim",      # window glass, small painted/gilt trim
]
SHORT = {
    "Plaster": 0, "Timber": 1, "Stone": 2, "Flag": 3, "Iron": 4, "Cloth": 5, "Rug": 5, "Fur": 6, "Ceramic": 7,
    "Flame": 8, "Leaf": 9, "Straw": 10, "Trim": 11, "Glass": 11, "Roof": 11,
}

rnd = random.Random(11)


class Piece:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.boxes = []          # collision boxes (x0, x1, y0, y1, z0, z1)
        self.hulls = []          # extra convex hulls, lists of points

    def absorb(self, tmp, slot):
        idx = SHORT[slot]
        vmap = {v: self.bm.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            try:
                nf = self.bm.faces.new([vmap[v] for v in f.verts])
                nf.material_index = idx
            except ValueError:
                pass


def _refine(bm, res):
    for _ in range(5):
        long_edges = [e for e in bm.edges if e.calc_length() > res * 1.45]
        if not long_edges:
            break
        bmesh.ops.subdivide_edges(bm, edges=long_edges, cuts=1, use_grid_fill=True)


DETAIL = True
DETAIL_RES = 0.04


def detail(tmp, slot, dims, seed):
    """Fine sculpt pass: wood grain and cracks, chiselled stone with pits, trowelled plaster with hairline cracks.
    Real geometry (the piece is imported with Nanite), done in the block's own frame so grain follows its long axis."""
    if slot not in ("Timber", "Stone", "Plaster"):
        return
    for _ in range(4):
        long_edges = [e for e in tmp.edges if e.calc_length() > DETAIL_RES * 1.45]
        if not long_edges:
            break
        bmesh.ops.subdivide_edges(tmp, edges=long_edges, cuts=1, use_grid_fill=True)
    tmp.normal_update()
    sd = Vector((seed * 5.3 % 91, seed * 2.9 % 77, seed * 8.1 % 63))
    ax = 0
    if dims:
        ax = max(range(3), key=lambda i: dims[i])
    mv = []
    for v in tmp.verts:
        p = v.co
        if slot == "Timber":
            q = Vector((p[0] * (4 if ax == 0 else 70), p[1] * (4 if ax == 1 else 70), p[2] * (4 if ax == 2 else 70))) + sd
            g = noise.noise(q)
            groove = -abs(g) ** 0.6 * 0.0016                       # grain lines
            crack = -max(0.0, 0.5 - abs(noise.noise(q * Vector((0.5, 0.5, 0.5)) + Vector((9, 9, 9))))) * 0.004 if abs(noise.noise(p * 3.0 + sd)) > 0.62 else 0.0
            d = groove + 0.0012 * noise.noise(p * 22 + sd) + crack
        elif slot == "Stone":
            n1 = noise.noise(p * 30 + sd)
            pit = noise.noise(p * 13 + sd * 2)
            d = 0.0018 * n1 - (max(0.0, pit - 0.35) * 0.012) + 0.0008 * noise.noise(p * 80 + sd)
        else:
            tr = noise.noise(p * 5 + sd)
            hair = abs(noise.noise(p * 4.5 + sd * 3))
            d = 0.003 * tr + 0.0009 * noise.noise(p * 34 + sd) - (max(0.0, 0.035 - hair) * 0.08)
        mv.append((v, p + v.normal * d))
    for v, c in mv:
        v.co = c


def _finish(tmp, bevel, lump, res, seed, chips=0.0, wonky=0.0, bevel_ok=True, slot=None, dims=None):
    """bevel, refine, displace. Called on a fresh solid."""
    if wonky:
        for v in tmp.verts:
            v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * wonky
    if bevel > 0.001 and bevel_ok:
        try:
            bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=bevel, segments=2, profile=0.55, affect="EDGES")
        except Exception:
            pass
    _refine(tmp, res)
    tmp.normal_update()
    if lump or chips:
        sd = Vector((seed * 7.1 % 97, seed * 3.7 % 89, seed * 1.9 % 83))
        mv = []
        for v in tmp.verts:
            p = v.co
            wave = noise.noise(p * 3.6 + sd) + 0.45 * noise.noise(p * 11.0 + sd)
            chip = 0.0
            if chips and v.is_boundary is False:
                sharp = sum(1 for e in v.link_edges if len(e.link_faces) == 2 and
                            e.link_faces[0].normal.dot(e.link_faces[1].normal) < 0.7)
                if sharp >= 2:
                    chip = max(0.0, noise.noise(p * 9.0 + sd * 3) - 0.15) * chips
            mv.append((v, v.co + v.normal * (wave * lump - chip)))
        for v, c in mv:
            v.co = c
    if DETAIL and slot:
        detail(tmp, slot, dims, seed)
    bmesh.ops.triangulate(tmp, faces=list(tmp.faces))


def solid(p, slot, outline, y0, y1, bevel=0.012, lump=0.004, res=0.09, chips=0.0, wonky=0.0, xform=None, dims=None):
    """Extrude an (x, z) outline from y0 to y1. Outline must be convex-ish simple polygon."""
    tmp = bmesh.new()
    pts = [tmp.verts.new((x, y0, z)) for x, z in outline]
    try:
        face = tmp.faces.new(pts)
    except ValueError:
        tmp.free()
        return
    tmp.normal_update()
    ext = bmesh.ops.extrude_face_region(tmp, geom=[face])
    verts = [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(tmp, vec=(0, y1 - y0, 0), verts=verts)
    bmesh.ops.recalc_face_normals(tmp, faces=list(tmp.faces))
    thick = abs(y1 - y0)
    b = min(bevel, thick * 0.4)
    _finish(tmp, b, lump, res, len(p.bm.verts) + 1, chips, wonky, slot=slot, dims=dims)
    if xform is not None:
        tmp.transform(xform)
    p.absorb(tmp, slot)
    tmp.free()


def _rot(rot):
    return Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")


def box(p, slot, center, size, rot=(0, 0, 0), bevel=0.012, lump=0.004, res=0.09, chips=0.0, wonky=0.0):
    sx, sy, sz = size
    outline = [(-sx / 2, -sz / 2), (sx / 2, -sz / 2), (sx / 2, sz / 2), (-sx / 2, sz / 2)]
    b = min(bevel, min(size) * 0.42)
    x = Matrix.Translation(center) @ _rot(rot)
    solid(p, slot, outline, -sy / 2, sy / 2, b, lump, res, chips, wonky, xform=x, dims=(sx, sy, sz))


def cyl(p, slot, center, r, h, r2=None, segs=18, rot=(0, 0, 0), bevel=0.01, lump=0.003, res=0.1, caps=True):
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=caps, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=h)
    _finish(tmp, min(bevel, r * 0.4, h * 0.4), lump, res, len(p.bm.verts) + 3, slot=slot, dims=(r, r, h))
    tmp.transform(Matrix.Translation(center) @ _rot(rot))
    p.absorb(tmp, slot)
    tmp.free()


def ball(p, slot, center, radii, cut_z=None, segs=18, lump=0.003, res=0.1, detail_slot=None):
    """Ellipsoid; optionally keep only the part below cut_z (a bowl or cauldron)."""
    tmp = bmesh.new()
    bmesh.ops.create_uvsphere(tmp, u_segments=segs, v_segments=max(6, segs // 2), radius=1.0)
    for v in tmp.verts:
        v.co = Vector((v.co.x * radii[0], v.co.y * radii[1], v.co.z * radii[2]))
    if cut_z is not None:
        bmesh.ops.bisect_plane(tmp, geom=list(tmp.verts) + list(tmp.edges) + list(tmp.faces),
                               plane_co=(0, 0, cut_z), plane_no=(0, 0, 1), clear_outer=True)
    _finish(tmp, 0, lump, res, len(p.bm.verts) + 5, slot=detail_slot)
    tmp.transform(Matrix.Translation(center))
    p.absorb(tmp, slot)
    tmp.free()


def beam(p, a, b, width, depth, y=0.0, slot="Timber", bevel=0.02, lump=0.005, chips=0.03):
    """A hewn timber from point a to b, both (x, z), `depth` thick along Y."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    box(p, slot, ((a[0] + b[0]) / 2, y, (a[1] + b[1]) / 2), (math.hypot(dx, dz), depth, width),
        rot=(0, -math.atan2(dz, dx), 0), bevel=bevel, lump=lump, res=0.08, chips=chips, wonky=0.003)


def pointed_arch(x0, x1, spring, n=10, ratio=0.75):
    """Points of a pointed arch over [x0, x1] starting at height `spring`. Returns (points, apex_z)."""
    W = x1 - x0
    R = W * ratio
    xm = (x0 + x1) / 2
    pts = []
    for i in range(n + 1):
        t = i / n
        if t <= 0.5:
            x = x0 + t * W
            cx = x0 + R
            z = spring + math.sqrt(max(0.0, R * R - (x - cx) ** 2))
        else:
            x = x0 + t * W
            cx = x1 - R
            z = spring + math.sqrt(max(0.0, R * R - (x - cx) ** 2))
        pts.append((x, z))
    return pts, pts[n // 2][1]


def wall_panel(p, slot, x0, x1, z0, z1, hole=None, y0=-0.055, y1=0.055, lump=0.006):
    """A wall slab with an optional pointed-arch opening: hole = (hx0, hx1, sill, spring)."""
    if hole is None:
        box(p, slot, ((x0 + x1) / 2, 0, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), bevel=0.008, lump=lump, res=0.1)
        return
    hx0, hx1, sill, spring = hole
    pts, apex = pointed_arch(hx0, hx1, spring)
    for a, b in ((x0, hx0), (hx1, x1)):
        if b - a > 0.01:
            box(p, slot, ((a + b) / 2, 0, (z0 + z1) / 2), (b - a, y1 - y0, z1 - z0), bevel=0.008, lump=lump, res=0.1)
    if sill - z0 > 0.01:
        box(p, slot, ((hx0 + hx1) / 2, 0, (z0 + sill) / 2), (hx1 - hx0, y1 - y0, sill - z0), bevel=0.008, lump=lump, res=0.1)
    outline = [(hx0, spring)] + pts + [(hx1, z1), (hx0, z1)]
    outline = [(hx0, z1), (hx0, spring)] + pts[1:-1] + [(hx1, spring), (hx1, z1)]
    solid(p, slot, outline, y0, y1, 0.008, lump, 0.1)
    return apex


def fix_normals(bm):
    """Make every closed part face outward (signed volume must be positive) so nothing shows as a hole in Unreal.
    Open parts (cloth, relief panels) keep the orientation they were built with. Returns how many parts were flipped."""
    bm.verts.ensure_lookup_table()
    seen, flipped = set(), 0
    for v0 in bm.verts:
        if v0.index in seen:
            continue
        stack, verts, faces = [v0], set(), set()
        while stack:
            v = stack.pop()
            if v.index in verts:
                continue
            verts.add(v.index)
            for e in v.link_edges:
                stack.append(e.other_vert(v))
            for f in v.link_faces:
                faces.add(f)
        seen |= verts
        closed = all(len(e.link_faces) == 2 for f in faces for e in f.edges)
        if not closed or not faces:
            continue
        vol = 0.0
        for f in faces:
            vs = f.verts
            a = vs[0].co
            for i in range(1, len(vs) - 1):
                vol += a.dot(vs[i].co.cross(vs[i + 1].co)) / 6.0
        if vol < 0:
            for f in faces:
                f.normal_flip()
            flipped += 1
    return flipped


def finalize(p, name, grime_bias=0.5):
    """Mesh, UVs (1 unit = 1 m), smooth shading, vertex colour 'Col', material slots."""
    bm = p.bm
    p.flipped = fix_normals(bm)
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
    me.set_sharp_from_angle(angle=math.radians(50))
    for slot in SLOTS:
        me.materials.append(bpy.data.materials[slot])
    col = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    import numpy as np
    nl = len(me.loops)
    lv = np.empty(nl, np.int32)
    me.loops.foreach_get("vertex_index", lv)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    low = np.clip(1.0 - co[:, 2] / 1.3, 0, 1)
    nz = np.array([noise.noise(Vector(c) * 2.2) for c in co]) * 0.5 + 0.5
    grime = np.clip(0.55 * low * grime_bias * 2 + 0.35 * nz, 0, 1)
    c = np.zeros((nl, 4), np.float32)
    c[:, 0] = grime[lv]
    c[:, 3] = 1.0
    col.data.foreach_set("color", c.ravel())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def hull_object(name, pts):
    bm = bmesh.new()
    bmesh.ops.convex_hull(bm, input=[bm.verts.new(q) for q in pts])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("c")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def box_pts(x0, x1, y0, y1, z0, z1):
    return [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]


def cloth(p, slot, center, size, height, thick=0.02, res=0.05, rot=(0, 0, 0), nx=None):
    """A sheet of cloth: a grid of size (sx, sy) whose height at (u, v) in -0.5..0.5 is height(u, v) metres.
    Used for blankets, sheets and rugs so they have folds instead of being flat slabs."""
    sx, sy = size
    nx = nx or max(4, int(sx / res))
    ny = max(4, int(sy / res))
    tmp = bmesh.new()
    rows = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            u, v = i / nx - 0.5, j / ny - 0.5
            row.append(tmp.verts.new((u * sx, v * sy, height(u, v))))
        rows.append(row)
    for j in range(ny):
        for i in range(nx):
            tmp.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    tmp.normal_update()
    ext = bmesh.ops.extrude_face_region(tmp, geom=list(tmp.faces))
    bmesh.ops.translate(tmp, vec=(0, 0, -thick), verts=[g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(tmp, faces=list(tmp.faces))
    sd = Vector((len(p.bm.verts) % 50, 3.3, 7.7))
    for v in tmp.verts:
        v.co.z += noise.noise(v.co * 7.0 + sd) * 0.004
    tmp.transform(Matrix.Translation(center) @ _rot(rot))
    bmesh.ops.triangulate(tmp, faces=list(tmp.faces))
    p.absorb(tmp, slot)
    tmp.free()


def fur(p, center, radii, count=900, length=0.045, rot=(0, 0, 0), slot="Fur", only_top=True, seed=1):
    """Scatter thin tapered hair clumps over a flattened ellipsoid's upper surface (a real pelt, not a flat shape)."""
    r = random.Random(seed)
    tmp = bmesh.new()
    for _ in range(count):
        # random point on the ellipse disc, height from the dome
        while True:
            u, v = r.uniform(-1, 1), r.uniform(-1, 1)
            if u * u + v * v <= 1.0:
                break
        z = radii[2] * math.sqrt(max(0.0, 1.0 - u * u - v * v))
        pos = Vector((u * radii[0], v * radii[1], z))
        n = Vector((u * radii[2] / max(radii[0], 1e-3) * 0.4, v * radii[2] / max(radii[1], 1e-3) * 0.4, 1.0)).normalized()
        L = length * r.uniform(0.7, 1.4)
        m = bmesh.new()
        bmesh.ops.create_cone(m, cap_ends=False, segments=4, radius1=0.011 * r.uniform(0.8, 1.3), radius2=0.0015, depth=L)
        tilt = Vector((r.uniform(-0.45, 0.45), r.uniform(-0.45, 0.45), 0))
        d = (n + tilt).normalized()
        q = d.to_track_quat("Z", "Y")
        m.transform(Matrix.Translation(pos + d * L * 0.35) @ q.to_matrix().to_4x4() @ Matrix.Translation((0, 0, L / 2)) if False else
                    Matrix.Translation(pos) @ q.to_matrix().to_4x4() @ Matrix.Translation((0, 0, L / 2)))
        vm = {v: tmp.verts.new(v.co) for v in m.verts}
        for f in m.faces:
            try:
                tmp.faces.new([vm[v] for v in f.verts])
            except ValueError:
                pass
        m.free()
    tmp.transform(Matrix.Translation(center) @ _rot(rot))
    p.absorb(tmp, slot)
    tmp.free()
