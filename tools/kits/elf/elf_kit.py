"""
Elf building kit v2 (Dawn Elf look): hand-worked limestone, silvered hewn timber, leaf-scale roof tiles.
Same quality approach as the human kit (tools/kits/human_reference): every visible stone, beam and tile is a
bevelled, lumpy, chipped solid; arches are real voussoirs; roofs are laid tile by tile.

Run (needs Blender, or `pip install bpy`):
    blender -b -P elf_kit.py -- <fbx dir> <render dir> [norender]
    python elf_kit.py <fbx dir> <render dir> [norender]

Units: 1 Blender unit = 1 Unreal unit (cm). Grid is 400. Every piece:
  * pivot at ground (z = 0), one separate mesh per piece, flush at 0 / 400 so neighbours snap with no gap
  * walls run along +X from the pivot (x 0..400), centred on Y; the "inside" of a wall is +Y
  * towers, columns, houses and clutter are centred on the pivot in X and Y
  * each FBX carries UCX_ collision hulls (Unreal reads them as simple collision)
Material slots, always in this order: M_Elf_Wall, M_Elf_Roof, M_Elf_Timber, M_Elf_Metal, M_Elf_Foliage, M_Elf_Banner.
The preview materials here are procedural stand-ins; Unreal swaps in its own by slot name.
UVs are box-projected, 1 UV unit = 1 metre.
"""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector, noise
from mathutils.geometry import tessellate_polygon

G = 400.0
MATS = ["M_Elf_Wall", "M_Elf_Roof", "M_Elf_Timber", "M_Elf_Metal", "M_Elf_Foliage", "M_Elf_Banner"]
WALL, ROOF, TIM, METAL, FOLI, BAN = range(6)
PIECES = []  # (category, name, object, hulls)


# ---------------------------------------------------------------- scene / materials
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 0.01  # 1 unit = 1 cm, like Unreal
    return sc


def material(name, dark, light, scale, rough=0.85, bump=0.6, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    bsdf = n["Principled BSDF"]
    coord = n.new("ShaderNodeNewGeometry")
    mapping = n.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (0.01, 0.01, 0.01)  # cm -> m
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


def make_materials():
    spec = {
        "M_Elf_Wall": ((0.30, 0.27, 0.21), (0.80, 0.75, 0.63), 3.4, 0.9, 0.9, 0.0),
        "M_Elf_Roof": ((0.03, 0.10, 0.09), (0.14, 0.34, 0.29), 4.0, 0.55, 0.6, 0.0),
        "M_Elf_Timber": ((0.10, 0.08, 0.06), (0.44, 0.38, 0.30), 5.0, 0.7, 0.8, 0.0),
        "M_Elf_Metal": ((0.15, 0.10, 0.03), (0.60, 0.44, 0.14), 9.0, 0.4, 0.3, 0.85),
        "M_Elf_Foliage": ((0.05, 0.16, 0.05), (0.22, 0.46, 0.16), 6.0, 0.8, 0.4, 0.0),
        "M_Elf_Banner": ((0.30, 0.04, 0.05), (0.62, 0.12, 0.14), 8.0, 0.9, 0.3, 0.0),
    }
    for n in MATS:
        d, l, s, r, b, mt = spec[n]
        material(n, d, l, s, r, b, mt)


# ---------------------------------------------------------------- one piece = one bmesh
class Piece:
    """Collects geometry in one bmesh. The matrix stack lets a sub-part be built flat then placed."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.M = Matrix.Identity(4)
        self.stack = []
        self.rng = random.Random(name)
        self.mark = None
        self.hulls = []

    def push(self, m):
        self.stack.append(self.M)
        self.M = self.M @ m

    def pop(self):
        self.M = self.stack.pop()

    def v(self, p):
        if self.mark is None:
            self.bm.faces.ensure_lookup_table()
            self.mark = len(self.bm.faces)
        return self.bm.verts.new(self.M @ Vector(p))

    def fix_since_mark(self):
        """Make the faces of the primitive just built face outward (each primitive is one closed shape)."""
        self.bm.faces.ensure_lookup_table()
        if self.mark is not None:
            fs = list(self.bm.faces)[self.mark:]
            if fs:
                bmesh.ops.recalc_face_normals(self.bm, faces=fs)
        self.mark = None

    def hull_box(self, x0, x1, y0, y1, z0, z1):
        self.hulls.append([tuple(self.M @ Vector((x, y, z))) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])

    def finish(self, category):
        bm = self.bm
        bm.normal_update()
        uv = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            n = f.normal
            axis = max(range(3), key=lambda i: abs(n[i]))
            a, b = [i for i in range(3) if i != axis]
            for loop in f.loops:
                loop[uv].uv = (loop.vert.co[a] / 100.0, loop.vert.co[b] / 100.0)
            f.smooth = True
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for n in MATS:
            me.materials.append(bpy.data.materials[n])
        me.set_sharp_from_angle(angle=math.radians(50))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        PIECES.append((category, self.name, ob, self.hulls))
        return ob


# ---------------------------------------------------------------- shapes
def block(pc, mat, center, size, bevel=1.2, lump=0.4, res=8.0, rot=(0, 0, 0), wonky=0.0, chips=0.0, rotm=None):
    """A hand-worked solid: rounded edges, uneven faces, optional chipped corners (cm)."""
    rng = pc.rng
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    for v in bm.verts:
        v.co += Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * wonky
    r = min(bevel, min(size) * 0.45)
    for axis in range(3):
        h = size[axis] / 2
        cuts = [-h + r, h - r, -h + r * 0.35, h - r * 0.35]
        n = int(size[axis] / res)
        cuts += [-h + size[axis] * i / (n + 1) for i in range(1, n + 1)]
        normal = Vector([1 if i == axis else 0 for i in range(3)])
        for c in sorted(set(round(c, 3) for c in cuts)):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=normal * c, plane_no=normal)
    half = Vector(size) / 2
    seed = Vector((rng.uniform(0, 99), rng.uniform(0, 99), rng.uniform(0, 99)))
    bm.normal_update()
    moves = []
    for v in bm.verts:
        p = v.co.copy()
        inner = Vector([max(-half[i] + r, min(half[i] - r, p[i])) for i in range(3)])
        d = p - inner
        edge = sum(1 for i in range(3) if abs(p[i]) > half[i] - r * 1.1)
        if d.length > r:
            p = inner + d.normalized() * r
        nrm = d.normalized() if d.length > 1e-5 else v.normal.copy()
        q = p * 0.04
        wave = noise.noise(q + seed) + 0.45 * noise.noise(q * 3.25 + seed)
        chip = max(0.0, noise.noise(p * 0.08 + seed * 3) - 0.2) * chips if edge >= 2 else 0.0
        moves.append((v, p + nrm * (wave * lump - chip)))
    for v, p in moves:
        v.co = p
    R = rotm if rotm is not None else (Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X"))
    M = pc.M @ Matrix.Translation(center) @ R
    vm = {v: pc.bm.verts.new(M @ v.co) for v in bm.verts}
    for f in bm.faces:
        try:
            nf = pc.bm.faces.new([vm[v] for v in f.verts])
            nf.material_index = mat
        except ValueError:
            pass
    bm.free()


def box(pc, mn, mx, mat):
    """Plain hidden filler (cores, floors). Visible work uses block()."""
    x0, y0, z0 = mn
    x1, y1, z1 = mx
    vs = [pc.v(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    for idx in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        try:
            f = pc.bm.faces.new([vs[i] for i in idx])
            f.material_index = mat
        except ValueError:
            pass
    pc.fix_since_mark()


def poly_extrude(pc, pts, y0, y1, mat):
    """Extrude a 2D (x, z) outline along Y. Concave outlines are fine (caps are tessellated)."""
    ring0 = [pc.v((x, y0, z)) for x, z in pts]
    ring1 = [pc.v((x, y1, z)) for x, z in pts]
    bm = pc.bm

    def F(vs):
        try:
            f = bm.faces.new(vs)
            f.material_index = mat
        except ValueError:
            pass

    for a, b, c in tessellate_polygon([[Vector((x, z, 0.0)) for x, z in pts]]):
        F((ring0[a], ring0[b], ring0[c]))
        F((ring1[c], ring1[b], ring1[a]))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        F((ring0[i], ring0[j], ring1[j], ring1[i]))
    pc.fix_since_mark()


def seg_block(pc, mat, p0, p1, w, h, **kw):
    """A hewn beam between two 3D points; w across, h up."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    q = d.to_track_quat("X", "Z")
    block(pc, mat, (p0 + p1) / 2, (d.length, w, h), rotm=q.to_matrix().to_4x4(), **kw)


def lathe(pc, profile, seg, mat, cx=0.0, cy=0.0, z0=0.0, flute=None):
    """Turned solid. flute=(count, depth fraction) cuts shallow grooves."""
    ring = []
    for r, z in profile:
        row = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            rr = r
            if flute and r > 2:
                rr = r * (1 - flute[1] * (0.5 + 0.5 * math.cos(flute[0] * a)))
            row.append(pc.v((cx + rr * math.cos(a), cy + rr * math.sin(a), z0 + z)))
        ring.append(row)
    bm = pc.bm
    for i in range(len(ring) - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            try:
                f = bm.faces.new((ring[i][k], ring[i][k2], ring[i + 1][k2], ring[i + 1][k]))
                f.material_index = mat
            except ValueError:
                pass
    for end in (0, -1):
        if profile[end][0] > 0.01:
            try:
                f = bm.faces.new(ring[end] if end else list(reversed(ring[end])))
                f.material_index = mat
            except ValueError:
                pass
    pc.fix_since_mark()


def pointed_arch(cx, spring, half, rise_k=1.0, n=10):
    R = 2 * half
    right = [(cx - half + R * math.cos(math.radians(60) * (1 - i / n)),
              spring + rise_k * R * math.sin(math.radians(60) * (1 - i / n))) for i in range(n + 1)]
    left = [(2 * cx - x, z) for x, z in right]
    return left[::-1][:-1] + right  # left foot .. apex .. right foot


def opening_outline(cx, half, spring, base, rise_k=1.0):
    arch = pointed_arch(cx, spring, half, rise_k)
    return [(cx - half, base)] + [(cx - half, spring)] + arch[1:-1] + [(cx + half, spring), (cx + half, base)]


def inside(poly, p):
    x, z = p
    c = False
    n = len(poly)
    for i in range(n):
        x1, z1 = poly[i]
        x2, z2 = poly[(i + 1) % n]
        if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1 + 1e-9) + x1:
            c = not c
    return c


def dist_poly(poly, p):
    best = 1e9
    px, pz = p
    n = len(poly)
    for i in range(n):
        ax, az = poly[i]
        bx, bz = poly[(i + 1) % n]
        dx, dz = bx - ax, bz - az
        t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / (dx * dx + dz * dz + 1e-9)))
        best = min(best, math.hypot(px - ax - t * dx, pz - az - t * dz))
    return best


# ---------------------------------------------------------------- masonry
def course_heights(rng, z0, z1, avg=42.0):
    rows = max(1, round((z1 - z0) / avg))
    hs = [rng.uniform(0.85, 1.15) for _ in range(rows)]
    s = sum(hs)
    return [h / s * (z1 - z0) for h in hs]


def stone_relief(pc, x0, x1, z0, z1, y_face, direction, holes=(), res=9.0, depth=14.0, proud=5.0, margin=6.0, fine=True):
    """Courses of individually modelled ashlar laid on a face. fine=False makes cheap flat stones (hidden faces)."""
    rng = pc.rng
    z = z0
    for r, h in enumerate(course_heights(rng, z0, z1)):
        za, zb = z, z + h
        z = zb
        x = x0
        first = r % 2 == 1
        while x < x1 - 0.5:
            width = rng.uniform(38, 66) * (0.55 if first else 1.0)
            first = False
            xe = min(x + width, x1)
            if x1 - xe < 26:
                xe = x1
            a = x + (1.0 if x > x0 else 0.8)
            b = xe - (1.0 if xe < x1 else 0.8)
            bz0, bz1 = za + 0.9, zb - 0.9
            cs = [(a, bz0), (b, bz0), (a, bz1), (b, bz1), ((a + b) / 2, (bz0 + bz1) / 2)]
            ok = True
            for hh in holes:
                if any(inside(hh, c) or dist_poly(hh, c) < margin for c in cs):
                    ok = False
                    break
            if ok:
                cy = y_face + direction * (proud - depth / 2 + rng.uniform(-0.8, 0.5))
                if fine:
                    block(pc, WALL, ((a + b) / 2, cy, (bz0 + bz1) / 2), (b - a, depth, bz1 - bz0), bevel=3.0, lump=1.1,
                          res=res, wonky=0.8, chips=4.0, rot=(rng.uniform(-0.012, 0.012), 0, 0))
                else:
                    block(pc, WALL, ((a + b) / 2, cy, (bz0 + bz1) / 2), (b - a, depth, bz1 - bz0), bevel=2.0, lump=0.6, res=60)
            x = xe


def voussoirs(pc, outline, depth, ring=17.0, res=30.0):
    """Wedge stones laid round an opening outline (left foot .. arch .. right foot), through the wall."""
    cx = sum(p[0] for p in outline) / len(outline)
    cz = sum(p[1] for p in outline) / len(outline)
    rng = pc.rng
    i = 0
    for a, b in zip(outline, outline[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 1.0:
            continue
        n = max(1, round(L / 34.0))
        dx, dz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, nz = -dz, dx
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if (mid[0] + nx - cx) ** 2 + (mid[1] + nz - cz) ** 2 < (mid[0] - cx) ** 2 + (mid[1] - cz) ** 2:
            nx, nz = -nx, -nz
        ang = math.atan2(dz, dx)
        for k in range(n):
            t = (k + 0.5) / n
            px, pz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            rw = ring + (6.0 if i % 2 else 0.0) + rng.uniform(-1.5, 1.5)
            block(pc, WALL, (px + nx * rw / 2, 0, pz + nz * rw / 2), (L / n - 1.2, depth, rw),
                  bevel=2.6, lump=0.9, res=res, rot=(0, -ang, 0), wonky=0.6, chips=3.5)
            i += 1


def hewn_beam(pc, x0, x1, y, z, w, h, mat=TIM, res=14.0):
    block(pc, mat, ((x0 + x1) / 2, y, z), (x1 - x0, w, h), bevel=1.8, lump=0.6, res=res, wonky=0.5, chips=3.0)


def leaf_poly(w, h):
    """Pointed leaf outline, base on z=0."""
    pts = []
    for i in range(0, 7):
        t = i / 6
        pts.append((w / 2 * math.sin(math.pi * t) ** 0.8 * (1 - 0.15 * t), h * t))
    left = [(-x, z) for x, z in reversed(pts[1:-1])]
    return pts + left


def corbel(pc, x, y0, y1, z, drop=26.0, w=14.0):
    pts = [(x - w / 2, z), (x + w / 2, z), (x + w * 0.3, z - drop * 0.6), (x, z - drop), (x - w * 0.3, z - drop * 0.6)]
    poly_extrude(pc, pts, y0, y1, TIM)


# ---------------------------------------------------------------- wall bodies
def wall_body(pc, W, H, T, kind="plain", outer=True, inner=True, res_out=9.0):
    """One wall of length W (x 0..W), height H, thickness T centred on y=0. kind: plain|window|door|gate."""
    hole = None
    sill = 150
    if kind == "window":
        hole = opening_outline(W / 2, 46, 230, sill, 1.15)
        box(pc, (0, -T / 2, 0), (W, T / 2, sill), WALL)
        poly_extrude(pc, [(0, sill)] + hole + [(W, sill), (W, H - 1), (0, H - 1)], -T / 2, T / 2, WALL)
    elif kind in ("door", "gate"):
        half, spring = (62, 215) if kind == "door" else (112, 165)
        hole = opening_outline(W / 2, half, spring, 0, 1.2 if kind == "door" else 1.05)
        poly_extrude(pc, [(0, 0)] + hole + [(W, 0), (W, H - 1), (0, H - 1)], -T / 2, T / 2, WALL)
    else:
        box(pc, (0, -T / 2, 0), (W, T / 2, H - 1), WALL)
    holes = [hole] if hole else []
    z_lo, z_hi = 24, H - 24
    if outer:
        stone_relief(pc, 0, W, z_lo, z_hi, -T / 2, -1, holes, res=res_out)
    if inner:
        stone_relief(pc, 0, W, z_lo, z_hi, T / 2, 1, holes, fine=False)
    rng = pc.rng
    # flared footing course
    x = 0.0
    while x < W - 0.5:
        w = rng.uniform(38, 70)
        xe = min(W, x + w)
        if W - xe < 26:
            xe = W
        a = x + (1.0 if x > 0 else 0.6)
        b = xe - (1.0 if xe < W else 0.6)
        block(pc, WALL, ((a + b) / 2, 0, 12), (b - a, T + 8, 24), bevel=3.2, lump=1.0, res=res_out + 3, wonky=0.6, chips=4.0)
        x = xe
    # stepped timber cornice with carved corbels
    hewn_beam(pc, 0.6, W - 0.6, 0, H - 16.5, T + 8, 11)
    hewn_beam(pc, 0.6, W - 0.6, 0, H - 6.0, T + 12, 12)
    for cxp in range(25, int(W), 50):
        corbel(pc, cxp, -T / 2 - 4, -T / 2 - 0.5, H - 22)
        corbel(pc, cxp, T / 2 + 0.5, T / 2 + 4, H - 22)
    if hole:
        voussoirs(pc, hole, T + 8)
    if kind == "window":
        block(pc, WALL, (W / 2, 0, sill - 6), (128, T + 14, 14), bevel=3.0, lump=0.8, res=12, wonky=0.5, chips=3.5)
        block(pc, TIM, (W / 2, 0, (sill + 232) / 2), (5, 9, 232 - sill), bevel=1.4, lump=0.3, res=14)
        poly_extrude(pc, [(W / 2 + x, 232 + z) for x, z in leaf_poly(34, 74)], -2.5, 2.5, TIM)
        block(pc, TIM, (W / 2, 0, sill + 38), (92, 8, 5), bevel=1.2, lump=0.3, res=20)
        pc.hull_box(0, W, -T / 2, T / 2, 0, sill)
        pc.hull_box(0, W / 2 - 46, -T / 2, T / 2, sill, H)
        pc.hull_box(W / 2 + 46, W, -T / 2, T / 2, sill, H)
        pc.hull_box(W / 2 - 46, W / 2 + 46, -T / 2, T / 2, 322, H)
    elif kind == "door":
        half = 62
        leaf = [(W / 2 - half, 0)] + hole[1:-1] + [(W / 2 + half, 0)]
        poly_extrude(pc, leaf, -3.5, 3.5, TIM)
        for k in range(1, 6):
            xx = W / 2 - half + k * (2 * half) / 6
            block(pc, TIM, (xx, -4.5, 100), (2.2, 2.0, 190), bevel=0.6, lump=0.2, res=60)
        for zz in (45, 105, 165):
            block(pc, METAL, (W / 2, -5.2, zz), (2 * half - 4, 2.2, 8), bevel=1.0, lump=0.2, res=30)
            for k in range(6):
                block(pc, METAL, (W / 2 - half + 12 + k * 20.4, -6.8, zz), (4.2, 2.6, 4.2), bevel=1.4, lump=0, res=60)
        lathe(pc, [(0.1, -9), (6.5, -9), (6.5, -6), (0.1, -6)], 14, METAL, cx=W / 2 + 36, z0=0)
        pc.hull_box(0, W / 2 - half, -T / 2, T / 2, 0, H)
        pc.hull_box(W / 2 + half, W, -T / 2, T / 2, 0, H)
        pc.hull_box(W / 2 - half, W / 2 + half, -T / 2, T / 2, 330, H)
    elif kind == "gate":
        for xx in range(-95, 100, 38):
            block(pc, METAL, (W / 2 + xx, 0, 105), (5, 5, 210), bevel=1.2, lump=0.2, res=40)
        for zz in (40, 110, 180):
            block(pc, METAL, (W / 2, 0, zz), (206, 5, 6), bevel=1.2, lump=0.2, res=40)
        pc.hull_box(0, W / 2 - 112, -T / 2, T / 2, 0, H)
        pc.hull_box(W / 2 + 112, W, -T / 2, T / 2, 0, H)
        pc.hull_box(W / 2 - 112, W / 2 + 112, -T / 2, T / 2, 330, H)
    else:
        pc.hull_box(0, W, -T / 2, T / 2, 0, H)


def make_wall(name, kind, W=G, H=G, T=60):
    pc = Piece(name)
    wall_body(pc, W, H, T, kind)
    return pc.finish("Walls")


def make_corner_pier(name="SM_Elf_Wall_Pier"):
    pc = Piece(name)
    rng = pc.rng
    box(pc, (-38, -38, 24), (38, 38, G - 40), WALL)
    block(pc, WALL, (0, 0, 12), (90, 90, 24), bevel=3.5, lump=1.0, res=12, wonky=0.6, chips=4.0)
    z = 24.0
    for r, h in enumerate(course_heights(rng, 24, G - 40, 44)):
        za, zb = z, z + h
        z = zb
        long_, short_ = (60, 44) if r % 2 else (44, 60)
        block(pc, WALL, (0, 0, (za + zb) / 2), (long_ + 24, short_ + 24, h - 1.8), bevel=3.2, lump=1.1, res=11, wonky=0.8, chips=4.0,
              rot=(0, 0, rng.uniform(-0.01, 0.01)))
        block(pc, WALL, (0, 0, (za + zb) / 2), (short_ + 24, long_ + 24, h - 1.8), bevel=3.2, lump=0.9, res=40, wonky=0.4, chips=0)
    hewn_beam(pc, -45, 45, 0, G - 30, 90, 20)
    lathe(pc, [(0.1, 0), (26, 0), (22, 4), (14, 22), (19, 38), (11, 58), (4, 72), (0.1, 77)], 12, WALL, z0=G - 20)
    pc.hull_box(-45, 45, -45, 45, 0, G)
    return pc.finish("Walls")


# ---------------------------------------------------------------- columns
def column_profile(H):
    return [(0.1, 0), (27, 0), (27, 10), (22, 16), (20, 24), (17.5, 40), (16.5, H * 0.5), (15, H - 58), (17.5, H - 46), (19, H - 34), (23, H - 26), (24, H - 14), (28, H - 10), (28, H), (0.1, H)]


def column(pc, cx, cy, H):
    lathe(pc, column_profile(H), 24, WALL, cx=cx, cy=cy, flute=(8, 0.07))
    for k in range(8):  # carved leaf petals under the capital
        a = 2 * math.pi * k / 8
        pc.push(Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((18.5, 0, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z"))
        poly_extrude(pc, [(x, H - 58 + z) for x, z in leaf_poly(13, 46)], -2.5, 2.5, WALL)
        pc.pop()


def make_column(name="SM_Elf_Column"):
    pc = Piece(name)
    column(pc, 0, 0, G)
    pc.hull_box(-28, 28, -28, 28, 0, G)
    return pc.finish("Walls")


def make_colonnade(name="SM_Elf_Colonnade_Arch"):
    """Two slender columns and a pointed arch between them: 400 wide, along X (x 0..400)."""
    pc = Piece(name)
    for cx in (28, G - 28):
        column(pc, cx, 0, 250)
    arch = opening_outline(G / 2, 150, 150, 250, 0.7)
    poly_extrude(pc, [(0, 250)] + arch[1:-1] + [(G, 250), (G, G - 1), (0, G - 1)], -22, 22, WALL)
    voussoirs(pc, arch[1:-1], 56, ring=16, res=26)
    hewn_beam(pc, 0.6, G - 0.6, 0, G - 10, 64, 20)
    pc.hull_box(0, 56, -28, 28, 0, 250)
    pc.hull_box(G - 56, G, -28, 28, 0, 250)
    pc.hull_box(0, G, -22, 22, 250, G)
    return pc.finish("Walls")


# ---------------------------------------------------------------- rampart walk
def leaf_merlon_polys(W, n=4, h=70):
    out = []
    pitch = W / n
    for i in range(n):
        c = (i + 0.5) * pitch
        w = pitch * 0.36
        out.append([(c - w, 0), (c + w, 0), (c + w * 0.9, h * 0.55), (c, h), (c - w * 0.9, h * 0.55)])
    return out


def make_rampart_walk(name="SM_Elf_Wall_Walk"):
    pc = Piece(name)
    rng = pc.rng
    box(pc, (0, -30, 8), (G, 150, 22), WALL)
    y = -30.0
    while y < 150 - 1:
        yy = min(150, y + rng.uniform(40, 60))
        x = 0.0
        while x < G - 0.5:
            xe = min(G, x + rng.uniform(70, 130))
            if G - xe < 40:
                xe = G
            block(pc, WALL, ((x + xe) / 2, (y + yy) / 2, 12), (xe - x - 1.4, yy - y - 1.4, 16), bevel=2.2, lump=0.7, res=24, wonky=0.5, chips=3.0)
            x = xe
        y = yy
    for x in (30, 130, 230, 330):
        poly_extrude(pc, [(x - 8, 0), (x + 8, 0), (x + 6, -26), (x, -34), (x - 6, -26)], 90, 150, TIM)
    hewn_beam(pc, 0.6, G - 0.6, -20, 31, 20, 14)
    for pts in leaf_merlon_polys(G, 4, 70):
        poly_extrude(pc, [(x, z + 38) for x, z in pts], -30, -10, WALL)
    stone_relief(pc, 0, G, 22, 54, -30, -1, (), res=14, proud=4.0)
    box(pc, (0, 140, 22), (G, 150, 62), WALL)
    stone_relief(pc, 0, G, 22, 62, 150, 1, (), fine=False, proud=4.0)
    pc.hull_box(0, G, -30, 150, 0, 22)
    pc.hull_box(0, G, -30, -10, 22, 108)
    return pc.finish("Walls")


# ---------------------------------------------------------------- roofs
def top_surface(w2, d2, z0, H, flick, kind):
    """Height function of a swept (concave, upturned-eave) roof over half-extents w2 x d2."""
    def f(x, y):
        if kind == "hip":
            t = min(1 - abs(x) / w2, 1 - abs(y) / d2)
            ed = min(w2 - abs(x), d2 - abs(y))
        else:
            t = 1 - abs(y) / d2
            ed = d2 - abs(y)
        t = max(0.0, min(1.0, t))
        return z0 + H * (t ** 1.55) + flick * max(0.0, 1 - ed / 60.0) ** 2
    return f


def heightfield_solid(pc, hx, hy, top_fn, thick, mat, step=14.0):
    nx = max(2, int(2 * hx / step))
    ny = max(2, int(2 * hy / step))
    xs = [-hx + 2 * hx * i / nx for i in range(nx + 1)]
    ys = [-hy + 2 * hy * j / ny for j in range(ny + 1)]
    T = [[pc.v((x, y, top_fn(x, y))) for y in ys] for x in xs]
    B = [[pc.v((x, y, top_fn(x, y) - thick)) for y in ys] for x in xs]
    bm = pc.bm

    def F(vs):
        try:
            f = bm.faces.new(vs)
            f.material_index = mat
        except ValueError:
            pass

    for i in range(nx):
        for j in range(ny):
            F((T[i][j], T[i + 1][j], T[i + 1][j + 1], T[i][j + 1]))
            F((B[i][j + 1], B[i + 1][j + 1], B[i + 1][j], B[i][j]))
    for i in range(nx):
        F((T[i][0], B[i][0], B[i + 1][0], T[i + 1][0]))
        F((T[i + 1][ny], B[i + 1][ny], B[i][ny], T[i][ny]))
    for j in range(ny):
        F((T[0][j + 1], B[0][j + 1], B[0][j], T[0][j]))
        F((T[nx][j], B[nx][j], B[nx][j + 1], T[nx][j + 1]))
    pc.fix_since_mark()


def leaf_tile(pc, pos, bx, by, bz, length=40.0, width=29.0, thick=2.4):
    """One pointed leaf-scale roof tile, laid on the surface (local x across, y up-slope, z out)."""
    pts = [(-width / 2, length * 0.45), (width / 2, length * 0.45), (width / 2, -length * 0.12), (0, -length * 0.55), (-width / 2, -length * 0.12)]

    def w(x, y, z):
        return pos + bx * x + by * y + bz * z

    top = [pc.v(w(x, y, thick / 2)) for x, y in pts]
    bot = [pc.v(w(x, y, -thick / 2)) for x, y in pts]
    ct = pc.v(w(0, 0, thick / 2 + 1.1))
    cb = pc.v(w(0, 0, -thick / 2))
    bm = pc.bm
    n = len(pts)

    def F(vs):
        try:
            f = bm.faces.new(vs)
            f.material_index = ROOF
        except ValueError:
            pass

    for i in range(n):
        j = (i + 1) % n
        F((ct, top[i], top[j]))
        F((cb, bot[j], bot[i]))
        F((top[i], bot[i], bot[j], top[j]))
    pc.fix_since_mark()


def tile_roof(pc, f, hx, hy, kind, row=20.0, lift=1.6, cols=27.0):
    rng = pc.rng
    planes = [("y", -1), ("y", 1)] + ([("x", -1), ("x", 1)] if kind == "hip" else [])
    for axis, sgn in planes:
        extent = hy if axis == "y" else hx
        other = hx if axis == "y" else hy
        ed = 8.0
        r = 0
        while ed < extent - 10:
            lim = other * (1 - ed / extent) if kind == "hip" else other
            if lim < 12:
                break
            u = -lim + 10 + (cols / 2 if r % 2 else 0)
            while u < lim - 8:
                cw = cols + rng.uniform(-2, 2)
                if axis == "y":
                    x, y = u, sgn * (extent - ed)
                    bxv = Vector((1, 0, 0)) * (-sgn)
                else:
                    x, y = sgn * (extent - ed), u
                    bxv = Vector((0, 1, 0)) * (sgn)
                z = f(x, y)
                e = 1.0
                fx = (f(x + e, y) - f(x - e, y)) / (2 * e)
                fy = (f(x, y + e) - f(x, y - e)) / (2 * e)
                nrm = Vector((-fx, -fy, 1)).normalized()
                bxv = (bxv - nrm * bxv.dot(nrm)).normalized()
                byv = nrm.cross(bxv)
                a = -0.10 + rng.uniform(-0.02, 0.02)
                by2 = byv * math.cos(a) + nrm * math.sin(a)
                bz2 = nrm * math.cos(a) - byv * math.sin(a)
                leaf_tile(pc, Vector((x, y, z)) + nrm * lift, bxv, by2, bz2, width=cw)
                u += cw + 1.0
            ed += row
            r += 1


def hip_ribs(pc, f, hx, hy, kind):
    if kind != "hip":
        return
    for sx in (-1, 1):
        for sy in (-1, 1):
            prev = None
            for i in range(0, 9):
                t = i / 8
                x, y = sx * hx * (1 - t), sy * hy * (1 - t)
                p = Vector((x, y, f(x, y) + 1.5))
                if prev is not None:
                    seg_block(pc, TIM, prev, p, 9, 8, bevel=1.5, lump=0.3, res=40)
                prev = p


def rafter_tails(pc, f, hx, hy, kind):
    sides = [("y", -1), ("y", 1)] + ([("x", -1), ("x", 1)] if kind == "hip" else [])
    for axis, sgn in sides:
        ext, other = (hy, hx) if axis == "y" else (hx, hy)
        u = -other + 40
        while u < other - 30:
            if axis == "y":
                x, y = u, sgn * (ext - 20)
                rot = (0, 0, 0)
            else:
                x, y = sgn * (ext - 20), u
                rot = (0, 0, math.pi / 2)
            if kind == "hip" and abs(u) > other * (1 - 20 / ext) - 10:
                u += 44
                continue
            block(pc, TIM, (x, y, f(x, y) - 20), (9, 40, 10), bevel=1.6, lump=0.3, res=20, rot=rot)
            u += 44


def finial(pc, z):
    lathe(pc, [(0.1, z - 4), (14, z - 4), (8, z + 24), (4, z + 64), (0.1, z + 100)], 10, METAL)


def make_roof_swept(name, w, d, z0=G, H=190, over=70, thick=12):
    pc = Piece(name)
    hx, hy = w / 2 + over, d / 2 + over
    f = top_surface(hx, hy, z0, H, 22, "hip")
    heightfield_solid(pc, hx, hy, f, thick, ROOF)
    tile_roof(pc, f, hx, hy, "hip")
    hip_ribs(pc, f, hx, hy, "hip")
    rafter_tails(pc, f, hx, hy, "hip")
    finial(pc, z0 + H)
    pc.hull_box(-hx, hx, -hy, hy, z0, z0 + 30)
    return pc.finish("Roofs")


def make_roof_gable(name, w, d, z0=G, H=210, over_y=70, over_x=36, thick=12):
    """Ridge runs along X. Carved bargeboards on the end plates."""
    pc = Piece(name)
    hx, hy = w / 2 + over_x, d / 2 + over_y
    f = top_surface(hx, hy, z0, H, 24, "gable")
    heightfield_solid(pc, hx, hy, f, thick, ROOF)
    tile_roof(pc, f, hx, hy, "gable", row=20.0)
    rafter_tails(pc, f, hx, hy, "gable")
    for sx in (-1, 1):
        pts = []
        steps = 24
        for i in range(steps + 1):
            y = -d / 2 + d * i / steps
            pts.append((y, f(0, y) - thick - 1))
        pc.push(Matrix.Rotation(math.radians(90), 4, "Z"))
        poly_extrude(pc, [(pts[0][0], z0)] + pts + [(pts[-1][0], z0)], sx * w / 2 - 8, sx * w / 2 + 8, WALL)
        pc.pop()
        for sy in (-1, 1):
            prev = None
            for i in range(0, 9):
                y = sy * (hy - 14) * (1 - i / 8)
                p = Vector((sx * (hx - 6), y, f(0, y) - 3))
                if prev is not None:
                    seg_block(pc, TIM, prev, p, 8, 14, bevel=1.5, lump=0.3, res=40)
                prev = p
    prev = None
    for i in range(0, 9):
        p = Vector((-hx + 2 * hx * i / 8, 0, f(0, 0) + 3))
        if prev is not None:
            seg_block(pc, TIM, prev, p, 11, 10, bevel=2.0, lump=0.4, res=60)
        prev = p
    for sx in (-1, 1):
        lathe(pc, [(0.1, 0), (8, 0), (4, 22), (0.1, 56)], 8, METAL, cx=sx * hx, z0=f(0, 0))
    pc.hull_box(-hx, hx, -hy, hy, z0, z0 + 30)
    return pc.finish("Roofs")


def make_roof_terrace(name, w, d, z0=G):
    pc = Piece(name)
    rng = pc.rng
    box(pc, (-w / 2 - 14, -d / 2 - 14, z0), (w / 2 + 14, d / 2 + 14, z0 + 20), WALL)
    for side in range(4):
        L = w if side % 2 == 0 else d
        pc.push(Matrix.Rotation(math.radians(90 * side), 4, "Z") @ Matrix.Translation((-L / 2, -(d / 2 if side % 2 == 0 else w / 2) - 14, z0 + 20)))
        x = 0.0
        while x < L - 0.5:
            xe = min(L, x + rng.uniform(50, 80))
            if L - xe < 35:
                xe = L
            block(pc, WALL, ((x + xe) / 2, 9, 16), (xe - x - 1.5, 22, 32), bevel=3.0, lump=0.8, res=14, wonky=0.5, chips=3.0)
            x = xe
        for pts in leaf_merlon_polys(L, max(4, int(L // 100)), 60):
            poly_extrude(pc, [(x_, z + 32) for x_, z in pts], 2, 16, WALL)
        pc.pop()
    for ix in (-1, 1):
        for iy in (-1, 1):
            block(pc, TIM, (ix * (w / 2 - 40), iy * (d / 2 - 40), z0 + 106), (14, 14, 168), bevel=2.2, lump=0.5, res=26, chips=2.5)
    for k in range(9):
        y = -d / 2 + 40 + k * (d - 80) / 8
        hewn_beam(pc, -w / 2 + 30, w / 2 - 30, y, z0 + 194, 8, 12, res=40)
    for ix in (-1, 1):
        block(pc, TIM, (ix * (w / 2 - 40), 0, z0 + 183), (14, d - 60, 14), bevel=2.0, lump=0.4, res=40)
    pc.hull_box(-w / 2 - 14, w / 2 + 14, -d / 2 - 14, d / 2 + 14, z0, z0 + 22)
    return pc.finish("Roofs")


# ---------------------------------------------------------------- towers
def make_tower(name, kind):
    pc = Piece(name)
    S = 400
    faces = [(0, (-S / 2, -S / 2 + 22), S), (180, (S / 2, S / 2 - 22), S),
             (90, (S / 2 - 22, -S / 2 + 44), S - 88), (270, (-S / 2 + 22, S / 2 - 44), S - 88)]
    for ang, (px, py), span in faces:
        pc.push(Matrix.Translation((px, py, 0)) @ Matrix.Rotation(math.radians(ang), 4, "Z"))
        k = "window" if (kind == "mid" and span == S) else "plain"
        wall_body(pc, span, G, 44, k, res_out=10.0)
        pc.pop()
    for ix in (-1, 1):
        for iy in (-1, 1):
            lathe(pc, [(0.1, 0), (19, 0), (19, 7), (16, 13), (16.5, G - 14), (19, G - 8), (19, G - 1), (0.1, G - 1)], 14, WALL, cx=ix * 187, cy=iy * 187, flute=(6, 0.05))
    if kind in ("base", "mid"):
        box(pc, (-170, -170, G - 22), (170, 170, G - 10), TIM)
    if kind == "base":
        rng = pc.rng
        for side in range(4):
            pc.push(Matrix.Rotation(math.radians(90 * side), 4, "Z") @ Matrix.Translation((-206, -206, 0)))
            x = 0.0
            while x < 412 - 0.5:
                xe = min(412, x + rng.uniform(50, 82))
                if 412 - xe < 40:
                    xe = 412
                block(pc, WALL, ((x + xe) / 2, 14, 14), (xe - x - 1.5, 30, 28), bevel=3.5, lump=1.0, res=14, wonky=0.6, chips=4.0)
                x = xe
            pc.pop()
    pc.hull_box(-200, 200, -200, -156, 0, G)
    pc.hull_box(-200, 200, 156, 200, 0, G)
    pc.hull_box(-200, -156, -156, 156, 0, G)
    pc.hull_box(156, 200, -156, 156, 0, G)
    return pc.finish("Towers")


def make_tower_top(name="SM_Elf_Tower_Top"):
    pc = Piece(name)
    S = 400
    rng = pc.rng
    box(pc, (-S / 2, -S / 2, 0), (S / 2, S / 2, 24), WALL)
    for sx in range(-2, 2):
        for sy in (-1, 1):
            block(pc, WALL, (sx * 100 + 50, sy * 190, 12), (98, 40, 24), bevel=3.0, lump=0.8, res=22, wonky=0.5, chips=3.0)
            block(pc, WALL, (sy * 190, sx * 100 + 50, 12), (40, 98, 24), bevel=3.0, lump=0.8, res=22, wonky=0.5, chips=3.0)
    for ix in (-1, 1):
        for iy in (-1, 1):
            z = 24.0
            for h in course_heights(rng, 24, 270, 45):
                block(pc, WALL, (ix * 176, iy * 176, z + h / 2), (42, 42, h - 1.6), bevel=3.0, lump=1.0, res=18, wonky=0.6, chips=3.5,
                      rot=(0, 0, rng.uniform(-0.03, 0.03)))
                z += h
    for side in range(4):
        pc.push(Matrix.Rotation(math.radians(90 * side), 4, "Z") @ Matrix.Translation((-S / 2 + 20, -S / 2 + 24, 0)))
        arch = opening_outline(180, 130, 190, 24, 0.7)
        poly_extrude(pc, [(0, 24)] + arch + [(360, 24), (360, 270), (0, 270)], -2, 20, WALL)
        voussoirs(pc, arch[1:-1], 30, ring=14, res=26)
        pc.pop()
    hewn_beam(pc, -S / 2, S / 2, -S / 2 + 12, 265, 24, 30)
    hewn_beam(pc, -S / 2, S / 2, S / 2 - 12, 265, 24, 30)
    block(pc, TIM, (-S / 2 + 12, 0, 265), (24, S - 48, 30), bevel=1.8, lump=0.6, res=24, chips=3)
    block(pc, TIM, (S / 2 - 12, 0, 265), (24, S - 48, 30), bevel=1.8, lump=0.6, res=24, chips=3)
    z0, H, over = 280.0, 190.0, 60.0
    hx = hy = 220 + over
    f = top_surface(hx, hy, z0, H, 26, "hip")
    heightfield_solid(pc, hx, hy, f, 12, ROOF)
    tile_roof(pc, f, hx, hy, "hip")
    hip_ribs(pc, f, hx, hy, "hip")
    rafter_tails(pc, f, hx, hy, "hip")
    finial(pc, z0 + H)
    pc.hull_box(-200, 200, -200, 200, 0, 24)
    return pc.finish("Towers")


# ---------------------------------------------------------------- stairs, bridges, walkways
def make_stairs(name, width):
    pc = Piece(name)
    rng = pc.rng
    steps, rise, run = 20, 20.0, 30.0
    for i in range(steps):
        box(pc, (i * run, -width / 2 + 24, 0), ((i + 1) * run, width / 2 - 24, (i + 1) * rise - 4), WALL)
        y = -width / 2 + 24
        while y < width / 2 - 24 - 0.5:
            ye = min(width / 2 - 24, y + rng.uniform(70, 110)) if width > 250 else width / 2 - 24
            if width / 2 - 24 - ye < 30:
                ye = width / 2 - 24
            block(pc, WALL, (i * run + run / 2 + 1.5, (y + ye) / 2, (i + 1) * rise - 4), (run + 3, ye - y - 1.0, 9),
                  bevel=2.6, lump=0.7, res=18, wonky=0.4, chips=3.0)
            y = ye
    for sy in (-1, 1):
        prof = [(0, 0), (steps * run, 0), (steps * run, steps * rise + 40), (0, 40)]
        y0, y1 = (sy * (width / 2 - 24), sy * width / 2) if sy > 0 else (sy * width / 2, sy * (width / 2 - 24))
        poly_extrude(pc, prof, y0, y1, WALL)
        for k in range(12):
            t0, t1 = k / 12, (k + 1) / 12
            p0 = Vector((t0 * steps * run, (y0 + y1) / 2, 40 + t0 * steps * rise + 4))
            p1 = Vector((t1 * steps * run, (y0 + y1) / 2, 40 + t1 * steps * rise + 4))
            seg_block(pc, WALL, p0, p1, 30, 14, bevel=3.0, lump=0.8, res=26, wonky=0.4, chips=3.0)
    pc.hull_box(0, steps * run, -width / 2, width / 2, 0, 100)
    return pc.finish("Stairs")


def make_bridge_arch(name="SM_Elf_Bridge_Arch", length=800, width=240):
    pc = Piece(name)
    half = length / 2

    def top(x):
        u = (x - half) / half
        return 100 * (1 - u * u)

    def bot(x):
        u = (x - half) / half
        return top(x) - 30 - 70 * u * u - 25

    n = 32
    xs = [length * i / n for i in range(n + 1)]
    prof = [(x, top(x)) for x in xs] + [(x, bot(x)) for x in reversed(xs)]
    poly_extrude(pc, prof, -width / 2 + 20, width / 2 - 20, WALL)
    for sy in (-1, 1):
        yc = sy * (width / 2 - 10)
        strip = [(x, top(x)) for x in xs] + [(x, top(x) + 56) for x in reversed(xs)]
        y0, y1 = (sy * (width / 2 - 20), sy * width / 2) if sy > 0 else (sy * width / 2, sy * (width / 2 - 20))
        poly_extrude(pc, strip, y0, y1, WALL)
        for i in range(0, n, 2):
            a, b = (xs[i], bot(xs[i])), (xs[i + 2], bot(xs[i + 2]))
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            block(pc, WALL, (mid[0] + math.sin(ang) * 8, yc, mid[1] - math.cos(ang) * 8), (L - 1.4, 22, 20), bevel=3.0, lump=0.9,
                  res=20, rot=(0, -ang, 0), wonky=0.5, chips=3.5)
            c0, c1 = Vector((xs[i], yc, top(xs[i]) + 60)), Vector((xs[i + 2], yc, top(xs[i + 2]) + 60))
            seg_block(pc, WALL, c0, c1, 26, 12, bevel=2.8, lump=0.8, res=24, wonky=0.4, chips=3.0)
    pc.hull_box(0, length, -width / 2, width / 2, 0, 100)
    return pc.finish("Bridges")


def make_walkway(name="SM_Elf_Walkway"):
    pc = Piece(name)
    z = 300
    for k in range(20):
        block(pc, TIM, (k * 20 + 10, 0, z + 10), (19, 200, 20), bevel=1.4, lump=0.5, res=30, chips=2.0, wonky=0.3)
    for sy in (-1, 1):
        hewn_beam(pc, 0.6, G - 0.6, sy * 92, z - 12, 10, 24, res=30)
        hewn_beam(pc, 0.6, G - 0.6, sy * 96, z + 20 + 76, 11, 12, res=30)
        for x in range(0, int(G) + 1, 50):
            xc = min(max(x, 5), G - 5)
            block(pc, TIM, (xc, sy * 96, z + 20 + 38), (9, 7, 76), bevel=1.4, lump=0.4, res=30)
    for x in (0, G):
        for sy in (-1, 1):
            xc = 8 if x == 0 else G - 8
            block(pc, TIM, (xc, sy * 80, z / 2), (16, 20, z), bevel=2.0, lump=0.6, res=40, chips=2.5)
    for sy in (-1, 1):
        seg_block(pc, TIM, Vector((10, sy * 80, z - 66)), Vector((G / 2 - 6, sy * 80, z - 12)), 9, 14, bevel=1.6, lump=0.4, res=30)
        seg_block(pc, TIM, Vector((G - 10, sy * 80, z - 66)), Vector((G / 2 + 6, sy * 80, z - 12)), 9, 14, bevel=1.6, lump=0.4, res=30)
    pc.hull_box(0, G, -100, 100, z, z + 20)
    return pc.finish("Bridges")


# ---------------------------------------------------------------- houses (open shells; floors and roofs are separate pieces)
def make_shell(name, W, D, layout, H=G):
    pc = Piece(name)
    T = 50

    def run(kinds, start, ang):
        for i, k in enumerate(kinds):
            pc.push(Matrix.Translation((start[0], start[1], 0)) @ Matrix.Rotation(math.radians(ang), 4, "Z") @ Matrix.Translation((i * G, 0, 0)))
            wall_body(pc, G, H, T, k, res_out=14.0)
            pc.pop()

    run(layout[0], (-W / 2, -D / 2 + T / 2), 0)
    run(layout[1], (W / 2 - T / 2, -D / 2), 90)
    run(layout[2], (W / 2, D / 2 - T / 2), 180)
    run(layout[3], (-W / 2 + T / 2, D / 2), 270)
    rng = pc.rng
    for ix in (-1, 1):
        for iy in (-1, 1):
            pc.push(Matrix.Translation((ix * W / 2, iy * D / 2, 0)))
            z = 0.0
            for h in course_heights(rng, 0, H - 2.5, 44):
                block(pc, WALL, (0, 0, z + h / 2), (84, 84, h - 1.6), bevel=3.2, lump=1.0, res=20, wonky=0.8, chips=4.0, rot=(0, 0, rng.uniform(-0.02, 0.02)))
                z += h
            pc.pop()
    return pc.finish("Houses")


def make_floor(name, w, d):
    pc = Piece(name)
    rng = pc.rng
    box(pc, (-w / 2, -d / 2, -6), (w / 2, d / 2, 14), WALL)
    y = -d / 2
    while y < d / 2 - 0.5:
        pw = min(rng.uniform(26, 38), d / 2 - y)
        if d / 2 - y - pw < 14:
            pw = d / 2 - y
        split = rng.uniform(-w * 0.25, w * 0.25)
        for a, b in ((-w / 2, split), (split, w / 2)):
            block(pc, TIM, ((a + b) / 2, y + pw / 2, 11), (b - a - 0.8, pw - 0.8, 8), bevel=1.2, lump=0.4, res=34, chips=2.0, wonky=0.3)
        y += pw
    pc.hull_box(-w / 2, w / 2, -d / 2, d / 2, -6, 18)
    return pc.finish("Houses")


def make_balcony(name="SM_Elf_Balcony"):
    pc = Piece(name)
    for k in range(10):
        block(pc, TIM, (-190 + k * 38 + 19, 70, 29), (37, 142, 18), bevel=1.4, lump=0.5, res=30, chips=2.0)
    for x in (-170, 0, 170):
        seg_block(pc, TIM, Vector((x, 4, 18)), Vector((x, 80, -8)), 12, 14, bevel=1.6, lump=0.4, res=30)
        block(pc, TIM, (x, 4, 10), (14, 8, 28), bevel=1.6, lump=0.4, res=30)
    hewn_beam(pc, -190, 190, 137, 38 + 82, 10, 12, res=30)
    hewn_beam(pc, -190, 190, 137, 41, 10, 7, res=30)
    for x in range(-190, 191, 38):
        xc = min(max(x, -186), 186)
        block(pc, TIM, (xc, 137, 38 + 39), (7, 6, 70), bevel=1.2, lump=0.3, res=40)
    pc.hull_box(-190, 190, 0, 142, 20, 38)
    return pc.finish("Houses")


# ---------------------------------------------------------------- clutter
def make_lamp_post(name="SM_Elf_Lamp_Post"):
    pc = Piece(name)
    lathe(pc, [(0.1, 0), (15, 0), (13, 10), (9, 24), (6, 40), (4.8, 200), (6.5, 226), (0.1, 230)], 14, TIM, flute=(5, 0.06))
    block(pc, METAL, (23, 0, 226), (48, 5, 6), bevel=1.6, lump=0.2, res=30)
    lathe(pc, [(0.1, 196), (10, 200), (16, 214), (16, 228), (9, 246), (0.1, 262)], 10, METAL, cx=46)
    lathe(pc, [(0.1, 203), (9, 206), (14, 216), (14, 226), (7, 240), (0.1, 252)], 10, FOLI, cx=46)
    pc.hull_box(-15, 15, -15, 15, 0, 230)
    return pc.finish("Clutter")


def make_bench(name="SM_Elf_Bench"):
    pc = Piece(name)
    for k in range(3):
        block(pc, TIM, (0, -14 + k * 14, 45), (160, 12.5, 7), bevel=1.4, lump=0.5, res=26, chips=2.0)
    for ix in (-62, 62):
        block(pc, WALL, (ix, 0, 20), (18, 40, 40), bevel=3.0, lump=0.8, res=14, chips=3.5, wonky=0.4)
    for k in range(3):
        block(pc, TIM, (0, 22.5, 60 + k * 18), (160, 5, 14), bevel=1.2, lump=0.4, res=26)
    for s in (-1, 1):
        block(pc, TIM, (s * 78, 22, 70), (8, 8, 76), bevel=1.6, lump=0.4, res=26)
    pc.hull_box(-80, 80, -22, 26, 0, 100)
    return pc.finish("Clutter")


def make_planter(name="SM_Elf_Planter"):
    pc = Piece(name)
    rng = pc.rng
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        block(pc, WALL, (33 * math.cos(a), 33 * math.sin(a), 29), (14, 17.5, 56), bevel=3.0, lump=0.9, res=18, rot=(0, 0, a), wonky=0.4, chips=3.0)
    lathe(pc, [(0.1, 0), (30, 0), (30, 6), (0.1, 6)], 14, WALL)
    lathe(pc, [(34, 54), (36, 62), (22, 90), (4, 120), (0.1, 128)], 12, FOLI)
    for k in range(5):
        a = k * 72 + rng.uniform(-15, 15)
        lathe(pc, [(0.1, 58), (11, 70), (8, 100), (0.1, 140 + rng.uniform(-20, 25))], 5, FOLI, cx=18 * math.cos(math.radians(a)), cy=18 * math.sin(math.radians(a)))
    pc.hull_box(-42, 42, -42, 42, 0, 60)
    return pc.finish("Clutter")


def make_banner_pole(name="SM_Elf_Banner_Pole"):
    pc = Piece(name)
    lathe(pc, [(0.1, 0), (16, 0), (10, 12), (5, 40), (4, 310), (0.1, 316)], 10, TIM)
    hewn_beam(pc, -4, 84, 0, 300, 7, 8, res=30)
    lathe(pc, [(0.1, 300), (6, 304), (0.1, 328)], 8, METAL)
    cols = 16
    prev = None
    for i in range(cols + 1):
        t = i / cols
        wd = 30 * (1 - (t ** 3) * 0.95)
        z = 294 - 190 * t
        y = 5 * math.sin(t * 6)
        row = [pc.v((8 + 36 - wd, y, z)), pc.v((8 + 36 + wd, y, z))]
        if prev:
            try:
                f = pc.bm.faces.new((prev[0], prev[1], row[1], row[0]))
                f.material_index = BAN
                f2 = pc.bm.faces.new((row[0], row[1], prev[1], prev[0]))
                f2.material_index = BAN
            except ValueError:
                pass
        prev = row
    pc.mark = None
    pc.hull_box(-8, 8, -8, 8, 0, 316)
    return pc.finish("Clutter")


def make_hanging_lantern(name="SM_Elf_Hanging_Lantern"):
    pc = Piece(name)
    block(pc, METAL, (0, 0, 35), (5, 5, 70), bevel=1.2, lump=0.2, res=40)
    lathe(pc, [(0.1, -60), (10, -56), (16, -40), (16, -20), (9, -2), (0.1, 6)], 10, METAL)
    lathe(pc, [(0.1, -52), (8, -48), (13, -38), (13, -22), (6, -8), (0.1, -2)], 10, FOLI)
    return pc.finish("Clutter")


# ---------------------------------------------------------------- build all
def build_all(only=None):
    jobs = [
        ("SM_Elf_Wall_Straight", lambda: make_wall("SM_Elf_Wall_Straight", "plain")),
        ("SM_Elf_Wall_Window", lambda: make_wall("SM_Elf_Wall_Window", "window")),
        ("SM_Elf_Wall_Door", lambda: make_wall("SM_Elf_Wall_Door", "door")),
        ("SM_Elf_Wall_Gate", lambda: make_wall("SM_Elf_Wall_Gate", "gate")),
        ("SM_Elf_Wall_Pier", make_corner_pier),
        ("SM_Elf_Wall_Walk", make_rampart_walk),
        ("SM_Elf_Column", make_column),
        ("SM_Elf_Colonnade_Arch", make_colonnade),
        ("SM_Elf_Tower_Base", lambda: make_tower("SM_Elf_Tower_Base", "base")),
        ("SM_Elf_Tower_Mid", lambda: make_tower("SM_Elf_Tower_Mid", "mid")),
        ("SM_Elf_Tower_Plain", lambda: make_tower("SM_Elf_Tower_Plain", "plain")),
        ("SM_Elf_Tower_Top", make_tower_top),
        ("SM_Elf_Stairs_Narrow", lambda: make_stairs("SM_Elf_Stairs_Narrow", 200)),
        ("SM_Elf_Stairs_Wide", lambda: make_stairs("SM_Elf_Stairs_Wide", 400)),
        ("SM_Elf_Bridge_Arch", make_bridge_arch),
        ("SM_Elf_Walkway", make_walkway),
        ("SM_Elf_House_Small_Shell", lambda: make_shell("SM_Elf_House_Small_Shell", 800, 800,
                                                         (["door", "window"], ["window", "plain"], ["plain", "window"], ["plain", "plain"]))),
        ("SM_Elf_House_Hall_Shell", lambda: make_shell("SM_Elf_House_Hall_Shell", 1200, 800,
                                                        (["window", "door", "window"], ["window", "plain"], ["plain", "window", "plain"], ["plain", "window"]))),
        ("SM_Elf_Floor_800x800", lambda: make_floor("SM_Elf_Floor_800x800", 800, 800)),
        ("SM_Elf_Floor_1200x800", lambda: make_floor("SM_Elf_Floor_1200x800", 1200, 800)),
        ("SM_Elf_Balcony", make_balcony),
    ]
    for label, w, d in (("800x800", 800, 800), ("1200x800", 1200, 800)):
        jobs.append((f"SM_Elf_Roof_Swept_{label}", lambda l=label, w=w, d=d: make_roof_swept(f"SM_Elf_Roof_Swept_{l}", w, d)))
        jobs.append((f"SM_Elf_Roof_LeafGable_{label}", lambda l=label, w=w, d=d: make_roof_gable(f"SM_Elf_Roof_LeafGable_{l}", w, d)))
        jobs.append((f"SM_Elf_Roof_Terrace_{label}", lambda l=label, w=w, d=d: make_roof_terrace(f"SM_Elf_Roof_Terrace_{l}", w, d)))
    jobs += [("SM_Elf_Lamp_Post", make_lamp_post), ("SM_Elf_Bench", make_bench), ("SM_Elf_Planter", make_planter),
             ("SM_Elf_Banner_Pole", make_banner_pole), ("SM_Elf_Hanging_Lantern", make_hanging_lantern)]
    for name, fn in jobs:
        if only and not any(o in name for o in only):
            continue
        fn()


# ---------------------------------------------------------------- export + preview
def hull_object(name, pts):
    bm = bmesh.new()
    bmesh.ops.convex_hull(bm, input=[bm.verts.new(q) for q in pts])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def export_all(fbx_dir):
    os.makedirs(fbx_dir, exist_ok=True)
    rows = []
    for cat, name, ob, hulls in PIECES:
        cols = [hull_object("UCX_%s_%02d" % (name, i), pts) for i, pts in enumerate(hulls)]
        bpy.ops.object.select_all(action="DESELECT")
        for o in [ob] + cols:
            o.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(fbx_dir, name + ".fbx"), use_selection=True,
            axis_forward="-Y", axis_up="Z", global_scale=1.0, apply_unit_scale=True,
            apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="FACE", add_leaf_bones=False,
            object_types={"MESH"}, bake_space_transform=False)
        for c in cols:
            bpy.data.objects.remove(c)
        bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        mn = [min(v[i] for v in bb) for i in range(3)]
        mx = [max(v[i] for v in bb) for i in range(3)]
        rows.append(f"| {cat} | {name} | {mx[0]-mn[0]:.0f} x {mx[1]-mn[1]:.0f} x {mx[2]-mn[2]:.0f} | {len(ob.data.polygons)} | {len(hulls)} |")
        print("PIECE", name, len(ob.data.polygons), "faces", flush=True)
    with open(os.path.join(fbx_dir, "PIECES.md"), "w") as f:
        f.write("| Category | Piece | Size X x Y x Z (cm) | Faces | UCX hulls |\n|---|---|---|---|---|\n" + "\n".join(rows) + "\n")


def render_layout(path, layout, res=(2600, 2000), tilt=58, samples=32):
    """layout: list of rows; each row: list of entries (name | [name, name_on_top]). Rows go back along +Y."""
    sc = bpy.context.scene
    by = {n: ob for _, n, ob, _h in PIECES}
    for ob in by.values():
        sc.collection.objects.unlink(ob)
    sc_w = 0
    rowy = 0.0
    for spec in layout:
        x = 0.0
        for item in spec:
            names = [n for n in (item if isinstance(item, (list, tuple)) else [item]) if n in by]
            if not names:
                continue
            base = by[names[0]]
            wdt = max(base.dimensions.x, base.dimensions.y, 200)
            x += wdt / 2 + (90 if x else 0)
            for k, nm in enumerate(names):
                src = by[nm]
                cp = src.copy()
                sc.collection.objects.link(cp)
                z = G if k else 0.0
                if src.name.startswith(("SM_Elf_Wall_Straight", "SM_Elf_Wall_Window", "SM_Elf_Wall_Door", "SM_Elf_Wall_Gate", "SM_Elf_Wall_Walk", "SM_Elf_Colonnade", "SM_Elf_Walkway")):
                    cp.location = (x - 200, rowy, 0)
                elif src.name.startswith(("SM_Elf_Stairs", "SM_Elf_Bridge")):
                    cp.location = (x - src.dimensions.x / 2, rowy, 0)
                else:
                    cp.location = (x, rowy, z)
                if "Roof" in src.name:
                    cp.location.z = 0
            x += wdt / 2
        sc_w = max(sc_w, x)
        rowy += 1250
    total_y = rowy
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.device = "CPU"
    sc.view_settings.view_transform = "AgX"
    sc.render.resolution_x, sc.render.resolution_y = res
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.42, 0.52, 0.78, 1)
    bg.inputs["Strength"].default_value = 0.8
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.color, sun.data.angle = 3.6, (1.0, 0.86, 0.68), math.radians(3)
    sun.rotation_euler = (math.radians(52), math.radians(8), math.radians(-35))
    sc.collection.objects.link(sun)
    gm = bpy.data.meshes.new("ground")
    gb = bmesh.new()
    gx0, gx1, gy0, gy1 = -4000, sc_w + 4000, -6000, total_y + 4000
    vs = [gb.verts.new(p) for p in ((gx0, gy0, -1), (gx1, gy0, -1), (gx1, gy1, -1), (gx0, gy1, -1))]
    gb.faces.new(vs)
    gb.to_mesh(gm)
    gob = bpy.data.objects.new("ground", gm)
    gm.materials.append(material("Grass", (0.04, 0.09, 0.03), (0.16, 0.26, 0.08), 1.4, 0.95, 0.3))
    sc.collection.objects.link(gob)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = float(os.environ.get('ELF_ZOOM', '1')) * 0.76 * max(sc_w + 300, (total_y * math.sin(math.radians(tilt)) + 1100) * res[0] / res[1])
    dist = 20000
    cx, cy = sc_w / 2, float(os.environ.get('ELF_CY', total_y / 2 + 250))
    cam.location = (cx, cy - dist * math.sin(math.radians(tilt)), dist * math.cos(math.radians(tilt)))
    cam.rotation_euler = (math.radians(tilt), 0, 0)
    cam.data.clip_end = 100000
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = path
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv
    args = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    fbx_dir, render_dir = args[0], args[1]
    os.makedirs(render_dir, exist_ok=True)
    reset_scene()
    make_materials()
    only = os.environ.get("ELF_ONLY")  # e.g. ELF_ONLY=Wall_Door,Tower_Top builds just those (for quick tests)
    build_all(only.split(",") if only else None)
    export_all(fbx_dir)
    if len(args) > 2 and args[2] == "norender":
        return
    N = lambda s: "SM_Elf_" + s
    layout = [
        [N("Lamp_Post"), N("Bench"), N("Planter"), N("Banner_Pole"), N("Hanging_Lantern"), N("Balcony")],
        [N("Wall_Straight"), N("Wall_Window"), N("Wall_Door"), N("Wall_Gate"), N("Wall_Pier"), N("Wall_Walk"), N("Column"), N("Colonnade_Arch")],
        [[N("Tower_Base"), N("Tower_Mid")], N("Tower_Plain"), N("Tower_Top"), N("Stairs_Narrow"), N("Stairs_Wide"), N("Bridge_Arch"), N("Walkway")],
        [[N("House_Small_Shell"), N("Roof_Swept_800x800")], [N("House_Small_Shell"), N("Roof_LeafGable_800x800")], [N("House_Small_Shell"), N("Roof_Terrace_800x800")],
         [N("House_Hall_Shell"), N("Roof_LeafGable_1200x800")]],
    ]
    render_layout(os.path.join(render_dir, os.environ.get('ELF_OUT', 'elf_kit_sheet.png')), layout, res=tuple(int(v) for v in os.environ.get('ELF_RES', '2600x2000').split('x')), tilt=float(os.environ.get('ELF_TILT', 58)), samples=int(os.environ.get('ELF_SAMPLES', 32)))


if __name__ == "__main__":
    main()
