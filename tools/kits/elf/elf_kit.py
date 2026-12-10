"""
Elf building kit (Dawn Elf look: silvered timber, warm pale limestone, swept leaf-shaped roofs).

Run (needs Blender, or `pip install bpy`):
    blender -b -P elf_kit.py -- <fbx dir> <render dir>
    python elf_kit.py <fbx dir> <render dir>          (with the pip bpy module)

Units: 1 Blender unit = 1 Unreal unit (cm). Grid is 400. Every piece:
  * pivot at ground (z = 0), one separate mesh per piece, flush at 0 / 400 so neighbours snap with no gap
  * walls run along +X from the pivot (x 0..400), centred on Y; the "inside" of a wall is +Y
  * towers, columns, houses and clutter are centred on the pivot in X and Y
Materials (slot names): M_Elf_Wall, M_Elf_Roof, M_Elf_Timber, M_Elf_Metal, M_Elf_Foliage, M_Elf_Banner.
Tinting in Unreal uses Custom Primitive Data like the human kit: walls 0-2, roof 3-5, timber 6-8.
"""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

G = 400.0
MATS = ["M_Elf_Wall", "M_Elf_Roof", "M_Elf_Timber", "M_Elf_Metal", "M_Elf_Foliage", "M_Elf_Banner"]
WALL, ROOF, TIM, METAL, FOLI, BAN = range(6)
PIECES = []  # (category, name, object)


# ---------------------------------------------------------------- scene / materials
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 0.01  # 1 unit = 1 cm, like Unreal
    return sc


def make_materials():
    cols = {
        "M_Elf_Wall": (0.62, 0.54, 0.40, 0.85),
        "M_Elf_Roof": (0.14, 0.27, 0.24, 0.6),
        "M_Elf_Timber": (0.42, 0.30, 0.20, 0.7),
        "M_Elf_Metal": (0.72, 0.58, 0.25, 0.35),
        "M_Elf_Foliage": (0.25, 0.50, 0.22, 0.8),
        "M_Elf_Banner": (0.55, 0.12, 0.14, 0.9),
    }
    out = []
    for n in MATS:
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        r, g, bl, rough = cols[n]
        b.inputs["Base Color"].default_value = (r, g, bl, 1)
        b.inputs["Roughness"].default_value = rough
        if n == "M_Elf_Metal":
            b.inputs["Metallic"].default_value = 0.8
        out.append(m)
    return out


# ---------------------------------------------------------------- geometry helpers
class Piece:
    """Collects geometry in one bmesh. Matrix stack lets a sub-part be built flat then placed."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.M = Matrix.Identity(4)
        self.stack = []
        self.rng = random.Random(name)
        self.mark = None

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

    def quad(self, a, b, c, d, mat):
        try:
            f = self.bm.faces.new((self.v(a), self.v(b), self.v(c), self.v(d)))
            f.material_index = mat
            return f
        except ValueError:
            return None

    def finish(self, category, bevel=1.6):
        bm = self.bm
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for n in MATS:
            me.materials.append(bpy.data.materials[n])
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        if bevel:
            md = ob.modifiers.new("b", "BEVEL")
            md.width = bevel
            md.segments = 1
            md.limit_method = "ANGLE"
            md.angle_limit = math.radians(35)
            bpy.ops.object.modifier_apply(modifier="b")
        # box UVs
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.cube_project(cube_size=200.0)
        bpy.ops.object.mode_set(mode="OBJECT")
        for p in me.polygons:
            p.use_smooth = False
        ob.select_set(False)
        PIECES.append((category, self.name, ob))
        return ob


def box(pc, mn, mx, mat):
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
    from mathutils.geometry import tessellate_polygon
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


def pointed_arch(cx, spring, half, rise_k=1.0, n=10):
    """Pointed (two-centre) arch from left foot to right foot as (x, z) points."""
    R = 2 * half
    right = [(cx - half + R * math.cos(math.radians(60) * (1 - i / n)),
              spring + rise_k * R * math.sin(math.radians(60) * (1 - i / n))) for i in range(n + 1)]
    left = [(2 * cx - x, z) for x, z in right]
    return left[::-1][:-1] + right  # left foot .. apex .. right foot


def opening_outline(cx, half, spring, base, rise_k=1.0):
    arch = pointed_arch(cx, spring, half, rise_k)
    return [(cx - half, base)] + [(cx - half, spring)] + arch[1:-1] + [(cx + half, spring), (cx + half, base)]


def offset_poly(pts, d):
    """Offset an open polyline outward (left of travel) by d. Good enough for arch frames."""
    out = []
    n = len(pts)
    for i in range(n):
        a = Vector(pts[max(i - 1, 0)])
        b = Vector(pts[min(i + 1, n - 1)])
        t = (b - a).normalized()
        nx = Vector((-t.y, t.x))
        out.append((pts[i][0] + nx.x * d, pts[i][1] + nx.y * d))
    return out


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


def frame_ring(pc, outline_open, width, y0, y1, mat=TIM):
    """A timber frame following an open outline (jamb - arch - jamb)."""
    inner = outline_open
    outer = offset_poly(inner, -width)  # left of left-to-right travel over the top is outward... flip below if needed
    # choose the side that is farther from the opening centre
    cx = sum(p[0] for p in inner) / len(inner)
    cz = sum(p[1] for p in inner) / len(inner)
    if (Vector(outer[len(outer) // 2]) - Vector((cx, cz))).length < (Vector(inner[len(inner) // 2]) - Vector((cx, cz))).length:
        outer = offset_poly(inner, width)
    poly_extrude(pc, inner + list(reversed(outer)), y0, y1, mat)


# ---------------------------------------------------------------- stone relief (blocks laid on a face)
def stone_relief(pc, x0, x1, z0, z1, y_face, direction, holes=(), proud=4.0, row_h=46.0, skip_below=0.0):
    rng = pc.rng
    rows = max(1, round((z1 - z0) / row_h))
    h = (z1 - z0) / rows
    for r in range(rows):
        za, zb = z0 + r * h, z0 + (r + 1) * h
        x = x0
        first = True
        while x < x1 - 0.5:
            width = rng.uniform(52, 108)
            if first and r % 2:
                width *= 0.5
            first = False
            xe = min(x + width, x1)
            if x1 - xe < 30:
                xe = x1
            gap = 1.2
            a, b = x + (gap if x > x0 else 0), xe - (gap if xe < x1 else 0)
            bz0, bz1 = za + 1.0, zb - 1.0
            corners = [(a, bz0), (b, bz0), (a, bz1), (b, bz1), ((a + b) / 2, (bz0 + bz1) / 2)]
            if not any(inside(hh, c) for hh in holes for c in corners):
                d = proud + rng.uniform(-1.5, 1.0)
                ya, yb = y_face - direction * 1.0, y_face + direction * d
                box(pc, (a, min(ya, yb), bz0), (b, max(ya, yb), bz1), WALL)
            x = xe


# ---------------------------------------------------------------- wall bodies
def wall_body(pc, W, H, T, kind="plain", face_out=True, face_in=True, band=True):
    """One wall of length W (x 0..W), height H, thickness T centred on y=0. kind: plain|window|door|gate."""
    hole = None
    if kind == "window":
        hole = opening_outline(W / 2, 46, 230, 150, 1.15)
        sill = 150
        box(pc, (0, -T / 2, 0), (W, T / 2, sill), WALL)
        poly_extrude(pc, [(0, sill)] + [(p[0], p[1]) for p in hole[:-0 or None]] + [(W, sill), (W, H - 1), (0, H - 1)], -T / 2, T / 2, WALL)
        box(pc, (W / 2 - 62, -T / 2 - 5, sill - 8), (W / 2 + 62, T / 2 + 5, sill + 6), TIM)  # sill board
    elif kind in ("door", "gate"):
        half, spring = (62, 215) if kind == "door" else (112, 190)
        hole = opening_outline(W / 2, half, spring, 0, 1.2 if kind == "door" else 1.05)
        poly_extrude(pc, [(0, 0)] + hole + [(W, 0), (W, H - 1), (0, H - 1)], -T / 2, T / 2, WALL)
    else:
        box(pc, (0, -T / 2, 0), (W, T / 2, H - 1), WALL)
    holes = [hole] if hole else []
    if hole:  # extend polygon so blocks near the frame are skipped
        holes = [hole]
        if kind == "window":
            holes = [[(x, z) for x, z in hole]]
    if face_out:
        stone_relief(pc, 0, W, 16, H - 20, -T / 2, -1, holes)
    if face_in:
        stone_relief(pc, 0, W, 16, H - 20, T / 2, 1, holes)
    # timber plinth + eave beam (same on all pieces so they join)
    box(pc, (0, -T / 2 - 4, 0), (W, T / 2 + 4, 16), TIM)
    box(pc, (0, -T / 2 - 6, H - 22), (W, T / 2 + 6, H), TIM)
    if hole:
        ring = [p for p in hole]
        if kind == "window":
            frame_ring(pc, ring, 8, -T / 2 - 5, T / 2 + 5)
        else:
            frame_ring(pc, ring[:], 10, -T / 2 - 6, T / 2 + 6)
    if kind == "door":
        # plank door set back in the opening
        half = 62
        poly_extrude(pc, hole[1:-1] + [(hole[-1][0], hole[-1][1])], -3, 3, TIM) if False else None
        door = [(W / 2 - half, 0)] + hole[1:-1] + [(W / 2 + half, 0)]
        poly_extrude(pc, door, -3, 5, TIM)
        box(pc, (W / 2 + 40, 5, 100), (W / 2 + 47, 9, 108), METAL)
    if kind == "gate":
        door = [(W / 2 - 112, 0)] + hole[1:-1] + [(W / 2 + 112, 0)]
        poly_extrude(pc, door, -3, 3, TIM)  # open gate shows the leaf as a thin portcullis frame
        for xx in range(-90, 100, 45):
            box(pc, (W / 2 + xx - 3, -6, 0), (W / 2 + xx + 3, 6, 250), METAL)


def make_wall(name, kind, W=G, H=G, T=60):
    pc = Piece(name)
    wall_body(pc, W, H, T, kind)
    return pc.finish("Walls")


def make_corner_pier(name="SM_Elf_Wall_Pier"):
    pc = Piece(name)
    box(pc, (-44, -44, 0), (44, 44, 30), TIM)
    box(pc, (-38, -38, 30), (38, 38, G - 40), WALL)
    stone_relief_pier(pc, 38, 30, G - 40)
    # leaf finial
    box(pc, (-46, -46, G - 40), (46, 46, G - 20), TIM)
    pts = [(-30, 0), (30, 0), (14, 36), (0, 78), (-14, 36)]
    poly_extrude(pc, [(x, z + G - 20) for x, z in pts], -30, 30, WALL)
    return pc.finish("Walls")


def stone_relief_pier(pc, h, z0, z1):
    for sgn in (-1, 1):
        for axis in (0, 1):
            pc.push(Matrix.Rotation(math.radians(90 * axis), 4, "Z"))
            pc2_x = (-h, h)
            stone_relief_xy(pc, pc2_x[0], pc2_x[1], z0, z1, sgn * h, sgn)
            pc.pop()


def stone_relief_xy(pc, x0, x1, z0, z1, y_face, direction):
    stone_relief(pc, x0 + 0.0, x1, z0, z1, y_face, direction, (), proud=3.0, row_h=44)


# ---------------------------------------------------------------- merlons / parapet
def leaf_merlon_polys(W, n=4, h=70):
    """Leaf-shaped merlons along 0..W."""
    out = []
    pitch = W / n
    for i in range(n):
        c = (i + 0.5) * pitch
        w = pitch * 0.36
        out.append([(c - w, 0), (c + w, 0), (c + w * 0.9, h * 0.55), (c, h), (c - w * 0.9, h * 0.55)])
    return out


def make_rampart_walk(name="SM_Elf_Wall_Walk"):
    pc = Piece(name)
    # deck sits on a wall of thickness 60; outer (-Y) face flush with the wall's outer face
    box(pc, (0, -30, 0), (G, 150, 22), WALL)
    for x in (30, 130, 230, 330):  # timber corbels under the inner edge
        poly_extrude(pc, [(x - 8, 0), (x + 8, 0), (x + 8, -26), (x - 8, -26)], 90, 150, TIM)
    box(pc, (0, -30, 22), (G, -10, 40), TIM)
    for pts in leaf_merlon_polys(G, 4, 70):
        poly_extrude(pc, [(x, z + 40) for x, z in pts], -30, -10, WALL)
    box(pc, (0, -30, 40), (G, -10, 56), WALL)  # parapet base joins merlons
    # inner low rail
    box(pc, (0, 140, 22), (G, 150, 62), WALL)
    stone_relief(pc, 0, G, 22, 60, -30, -1, (), proud=3)
    return pc.finish("Walls")


# ---------------------------------------------------------------- columns
def lathe(pc, profile, seg, mat, cx=0.0, cy=0.0, z0=0.0):
    ring = []
    for r, z in profile:
        ring.append([pc.v((cx + r * math.cos(2 * math.pi * k / seg), cy + r * math.sin(2 * math.pi * k / seg), z0 + z)) for k in range(seg)])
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


def column_profile(H):
    return [(0.1, 0), (26, 0), (26, 12), (20, 18), (17, 30), (16.5, H * 0.5), (15, H - 52), (17, H - 40), (28, H - 22), (30, H - 12), (24, H - 8), (24, H), (0.1, H)]


def make_column(name="SM_Elf_Column"):
    pc = Piece(name)
    lathe(pc, column_profile(G), 14, WALL)
    return pc.finish("Walls")


def make_colonnade(name="SM_Elf_Colonnade_Arch"):
    """Two slender columns and a pointed arch between them: 400 wide, 400 high, along X (x 0..400)."""
    pc = Piece(name)
    for cx in (28, G - 28):
        lathe(pc, column_profile(250), 12, WALL, cx=cx, cy=0)
    arch = opening_outline(G / 2, 150, 150, 250, 0.7)
    outer = [(0, 250)] + [(p[0], p[1]) for p in arch[1:-1]][::1]
    # spandrel between arch and the box above it
    poly_extrude(pc, [(0, 250), (G, 250), (G, G), (0, G)] and [(28 - 28, 250)] + arch[1:-1] + [(G, 250), (G, G - 1), (0, G - 1)], -22, 22, WALL)
    frame_ring(pc, arch[1:-1], 9, -26, 26)
    box(pc, (0, -30, G - 20), (G, 30, G), TIM)
    return pc.finish("Walls")


# ---------------------------------------------------------------- roofs
def heightfield_solid(pc, hx, hy, top_fn, thick, mat, step=10.0):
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


def swept_profile(t, edge_dist, H, flick):
    t = max(0.0, min(1.0, t))
    z = H * (t ** 1.55)
    z += flick * max(0.0, 1 - edge_dist / 60.0) ** 2
    z += 1.3 * math.sin(edge_dist * 2 * math.pi / 26.0)  # tile ribs
    return z


def make_roof_swept(name, w, d, z0=G, H=190, over=70, thick=12):
    pc = Piece(name)
    hx, hy = w / 2 + over, d / 2 + over

    def top(x, y):
        tx, ty = 1 - abs(x) / hx, 1 - abs(y) / hy
        t = min(tx, ty)
        ed = min(hx - abs(x), hy - abs(y))
        return z0 + swept_profile(t, ed, H, 22)

    heightfield_solid(pc, hx, hy, top, thick, ROOF)
    # timber ridge cap sits on the hip peak
    if abs(w - d) < 1:
        lathe(pc, [(0.1, z0 + H - 4), (10, z0 + H - 4), (6, z0 + H + 20), (3, z0 + H + 50), (0.1, z0 + H + 70)], 8, METAL)
    else:
        box(pc, (-(w - d) / 2, -6, z0 + H - 3), ((w - d) / 2, 6, z0 + H + 9), TIM)
    return pc.finish("Roofs", bevel=0)


def make_roof_gable(name, w, d, z0=G, H=210, over_y=70, over_x=36, thick=12):
    """Ridge runs along X. Pointed leaf-shaped end plates."""
    pc = Piece(name)
    hx, hy = w / 2 + over_x, d / 2 + over_y

    def top(x, y):
        t = 1 - abs(y) / hy
        ed = hy - abs(y)
        return z0 + swept_profile(t, ed, H, 24)

    heightfield_solid(pc, hx, hy, top, thick, ROOF)
    # end plates: wall-coloured gable infill following the roof underside
    for sx in (-1, 1):
        pts = []
        steps = 24
        for i in range(steps + 1):
            y = -d / 2 + d * i / steps
            t = 1 - abs(y) / hy
            ed = hy - abs(y)
            pts.append((y, z0 + swept_profile(t, ed, H, 24) - thick - 1))
        pc.push(Matrix.Rotation(math.radians(90), 4, "Z"))  # make the (x,z) outline run along Y
        poly_extrude(pc, [(y, z0) for y, _ in [pts[0]]] + [(y, z) for y, z in pts] + [(pts[-1][0], z0)], sx * w / 2 - 8, sx * w / 2 + 8, WALL)
        pc.pop()
    box(pc, (-hx, -5, z0 + H - 4), (hx, 5, z0 + H + 8), TIM)
    return pc.finish("Roofs", bevel=0)


def make_roof_terrace(name, w, d, z0=G):
    pc = Piece(name)
    box(pc, (-w / 2 - 14, -d / 2 - 14, z0), (w / 2 + 14, d / 2 + 14, z0 + 22), WALL)
    # leaf parapet all round
    for side in range(4):
        L = w if side % 2 == 0 else d
        pc.push(Matrix.Rotation(math.radians(90 * side), 4, "Z") @ Matrix.Translation((-L / 2, -(d / 2 if side % 2 == 0 else w / 2) - 14, z0 + 22)))
        box(pc, (0, 0, 0), (L, 18, 34), WALL)
        for pts in leaf_merlon_polys(L, max(4, int(L // 100)), 60):
            poly_extrude(pc, [(x, z + 34) for x, z in pts], 0, 18, WALL)
        pc.pop()
    # pergola over half the roof
    for ix in (-1, 1):
        for iy in (-1, 1):
            box(pc, (ix * (w / 2 - 40) - 6, iy * (d / 2 - 40) - 6, z0 + 22), (ix * (w / 2 - 40) + 6, iy * (d / 2 - 40) + 6, z0 + 190), TIM)
    for k in range(9):
        y = -d / 2 + 40 + k * (d - 80) / 8
        box(pc, (-w / 2 + 30, y - 4, z0 + 188), (w / 2 - 30, y + 4, z0 + 200), TIM)
    for ix in (-1, 1):
        box(pc, (ix * (w / 2 - 40) - 7, -d / 2 + 30, z0 + 176), (ix * (w / 2 - 40) + 7, d / 2 - 30, z0 + 190), TIM)
    return pc.finish("Roofs", bevel=1.0)


# ---------------------------------------------------------------- towers
def tower_face(pc, kind, span, T=44, H=G):
    wall_body(pc, span, H, T, kind, face_in=True)


def make_tower(name, kind):
    pc = Piece(name)
    S = 400
    faces = [  # (rotation deg about Z, shift, span)
        (0, (-S / 2, -S / 2 + 22), S), (180, (S / 2, S / 2 - 22), S),
        (90, (S / 2 - 22, -S / 2 + 44), S - 88), (270, (-S / 2 + 22, S / 2 - 44), S - 88),
    ]
    for ang, (px, py), span in faces:
        pc.push(Matrix.Translation((px, py, 0)) @ Matrix.Rotation(math.radians(ang), 4, "Z"))
        k = "plain"
        if kind == "mid" and span == S:
            k = "window"
        if kind == "mid" and span != S:
            k = "plain"
        wall_body_tower(pc, span, G, 44, k, base=(kind == "base"))
        pc.pop()
    # corner posts (slim timber)
    for ix in (-1, 1):
        for iy in (-1, 1):
            box(pc, (ix * 190 - 12, iy * 190 - 12, 0), (ix * 190 + 12, iy * 190 + 12, G - 1), TIM)
    # floor slab at the bottom of base, floor at top for mid/base so levels are closed
    if kind in ("base", "mid"):
        box(pc, (-170, -170, G - 22), (170, 170, G - 10), TIM)
    if kind == "base":
        box(pc, (-206, -206, 0), (206, 206, 26), WALL)  # plinth: the only piece wider than the footprint
        pass
    return pc.finish("Towers")


def wall_body_tower(pc, span, H, T, kind, base=False):
    wall_body(pc, span, H, T, kind)


def make_tower_top(name="SM_Elf_Tower_Top"):
    pc = Piece(name)
    S = 400
    box(pc, (-S / 2, -S / 2, 0), (S / 2, S / 2, 24), WALL)  # floor / balcony slab
    # four piers + a column and pointed arch each side
    for ix in (-1, 1):
        for iy in (-1, 1):
            box(pc, (ix * 176 - 20 if ix > 0 else ix * 176 - 20, iy * 176 - 20, 24), (ix * 176 + 20, iy * 176 + 20, 270), WALL)
    for side in range(4):
        pc.push(Matrix.Rotation(math.radians(90 * side), 4, "Z") @ Matrix.Translation((-S / 2 + 20, -S / 2 + 24, 0)))
        arch = opening_outline(180, 130, 190, 24, 0.7)
        poly_extrude(pc, [(0, 24)] + arch[1:-1] + [(360, 24), (360, 270), (0, 270)][:0] + [(360, 24), (360, 270), (0, 270)], -2, 20, WALL)
        frame_ring(pc, arch[1:-1], 8, -4, 22)
        pc.pop()
    box(pc, (-S / 2, -S / 2, 250), (S / 2, S / 2, 280), TIM)
    # roof above
    roof = make_roof_swept_into(pc, 440, 440, 280, 190, 60)
    return pc.finish("Towers", bevel=1.2)


def make_roof_swept_into(pc, w, d, z0, H, over, thick=12):
    hx, hy = w / 2 + over, d / 2 + over

    def top(x, y):
        t = min(1 - abs(x) / hx, 1 - abs(y) / hy)
        ed = min(hx - abs(x), hy - abs(y))
        return z0 + swept_profile(t, ed, H, 26)

    heightfield_solid(pc, hx, hy, top, thick, ROOF)
    lathe(pc, [(0.1, z0 + H - 4), (14, z0 + H - 4), (8, z0 + H + 24), (4, z0 + H + 64), (0.1, z0 + H + 100)], 8, METAL)


# ---------------------------------------------------------------- stairs, bridges, walkways
def make_stairs(name, width):
    pc = Piece(name)
    steps, rise, run = 20, 20.0, 30.0
    for i in range(steps):
        box(pc, (i * run, -width / 2 + 24, 0), ((i + 1) * run, width / 2 - 24, (i + 1) * rise), WALL)
        # slight nosing
        box(pc, (i * run - 3, -width / 2 + 26, (i + 1) * rise - 3), ((i + 1) * run, width / 2 - 26, (i + 1) * rise + 1.5), TIM)
    # stone cheek walls follow the stair line
    for sy in (-1, 1):
        prof = [(0, 0), (steps * run, 0), (steps * run, steps * rise + 40), (0, 40)]
        y0, y1 = (sy * (width / 2 - 24), sy * (width / 2)) if sy > 0 else (sy * (width / 2), sy * (width / 2 - 24))
        poly_extrude(pc, prof, y0, y1, WALL)
        stone_relief(pc, 0, 1, 0, 1, 0, 1, ()) if False else None
        # timber handrail along the cheek
        rail = [(0, 40), (steps * run, steps * rise + 40), (steps * run, steps * rise + 52), (0, 52)]
        poly_extrude(pc, rail, y0 - 3 if sy < 0 else y0 - 3, y1 + 3, TIM)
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
    # parapets: strips of width 20 on each side, 56 tall, following the curve
    for sy in (-1, 1):
        strip = [(x, top(x)) for x in xs] + [(x, top(x) + 56) for x in reversed(xs)]
        y0, y1 = (sy * (width / 2 - 20), sy * width / 2) if sy > 0 else (sy * width / 2, sy * (width / 2 - 20))
        poly_extrude(pc, strip, y0, y1, WALL)
        cap = [(x, top(x) + 56) for x in xs] + [(x, top(x) + 64) for x in reversed(xs)]
        poly_extrude(pc, cap, y0 - 3 if sy < 0 else y0 - 3, y1 + 3, TIM)
    return pc.finish("Bridges")


def make_walkway(name="SM_Elf_Walkway"):
    pc = Piece(name)
    z = 300
    box(pc, (0, -100, z), (G, 100, z + 20), TIM)
    for x in range(10, int(G), 20):
        box(pc, (x - 1, -100, z + 20), (x + 1, 100, z + 21), TIM)
    for sy in (-1, 1):
        box(pc, (0, sy * 92 - 4, z - 24), (G, sy * 92 + 4, z), TIM)
        box(pc, (0, sy * 96 - 5, z + 20 + 70), (G, sy * 96 + 5, z + 20 + 82), TIM)
        for x in range(0, int(G) + 1, 50):
            box(pc, (x - 4 if x else 0, sy * 96 - 3, z + 20), (x + 4 if x < G else G, sy * 96 + 3, z + 20 + 70), TIM)
    for x in (0, G):
        for sy in (-1, 1):
            box(pc, (x - 10 if x else 0, sy * 80 - 10, 0), (x + 10 if x < G else G, sy * 80 + 10, z), TIM)
    for sy in (-1, 1):  # diagonal braces drawn as angled strips
        poly_extrude(pc, [(10, z - 60), (46, z - 24), (36, z - 24), (0, z - 60)], sy * 80 - 7, sy * 80 + 7, TIM) if False else None
    return pc.finish("Bridges")


# ---------------------------------------------------------------- houses (open shells; floors and roofs are separate pieces)
def make_shell(name, W, D, layout, H=G):
    pc = Piece(name)
    T = 50
    runs = {  # side -> list of (segment kinds), each 400 wide
        "S": layout[0], "E": layout[1], "N": layout[2], "W": layout[3],
    }
    # sides: S along +X at y=-D/2, N along -X at y=+D/2, E along +Y at x=W/2, W along -Y at x=-W/2
    def run(kinds, start, ang):
        for i, k in enumerate(kinds):
            pc.push(Matrix.Translation((start[0], start[1], 0)) @ Matrix.Rotation(math.radians(ang), 4, "Z") @ Matrix.Translation((i * G, 0, 0)))
            wall_body(pc, G, H, T, k)
            pc.pop()

    run(runs["S"], (-W / 2, -D / 2 + T / 2), 0)
    run(runs["E"], (W / 2 - T / 2, -D / 2), 90)
    run(runs["N"], (W / 2, D / 2 - T / 2), 180)
    run(runs["W"], (-W / 2 + T / 2, D / 2), 270)
    for ix in (-1, 1):
        for iy in (-1, 1):
            pc.push(Matrix.Translation((ix * W / 2, iy * D / 2, 0)))
            box(pc, (-38, -38, 0), (38, 38, H - 2.5), TIM)
            box(pc, (-44, -44, 0), (44, 44, 24), WALL)
            pc.pop()
    return pc.finish("Houses")


def make_floor(name, w, d):
    pc = Piece(name)
    box(pc, (-w / 2, -d / 2, -6), (w / 2, d / 2, 18), WALL)
    for k in range(int(d // 40)):
        y = -d / 2 + 40 * k
        box(pc, (-w / 2, y, 18), (w / 2, y + 1.2, 19.5), TIM)
    return pc.finish("Houses", bevel=1.0)


def make_balcony(name="SM_Elf_Balcony"):
    pc = Piece(name)
    z = 0
    box(pc, (-190, 0, z + 20), (190, 140, z + 38), TIM)
    for x in (-170, 0, 170):
        poly_extrude(pc, [(0, 20), (0, -50), (110, 20)], x - 7, x + 7, TIM) if False else None
        box(pc, (x - 7, 0, z), (x + 7, 8, z + 20), TIM)
    box(pc, (-190, 132, z + 38), (190, 142, z + 44), TIM)
    box(pc, (-190, 132, z + 38 + 70), (190, 142, z + 38 + 82), TIM)
    for x in range(-190, 191, 38):
        box(pc, (x - 3, 134, z + 38), (x + 3, 140, z + 38 + 70), TIM)
    return pc.finish("Houses", bevel=1.0)


# ---------------------------------------------------------------- clutter
def make_lamp_post(name="SM_Elf_Lamp_Post"):
    pc = Piece(name)
    lathe(pc, [(0.1, 0), (14, 0), (12, 14), (6, 36), (4.5, 200), (6, 230), (0.1, 230)], 10, TIM)
    # bracket and leaf-shaped lantern
    box(pc, (0, -3, 222), (46, 3, 230), METAL)
    lathe(pc, [(0.1, 196), (10, 200), (16, 214), (16, 228), (9, 246), (0.1, 262)], 8, METAL, cx=46)
    lathe(pc, [(0.1, 203), (9, 206), (14, 216), (14, 226), (7, 240), (0.1, 252)], 8, ROOF if False else FOLI, cx=46)
    return pc.finish("Clutter", bevel=0.8)


def make_bench(name="SM_Elf_Bench"):
    pc = Piece(name)
    box(pc, (-80, -22, 42), (80, 22, 48), TIM)
    for ix in (-62, 62):
        poly_extrude(pc, [(-18, 0), (18, 0), (14, 44), (-14, 44)], ix - 6, ix + 6, WALL) if False else box(pc, (ix - 8, -20, 0), (ix + 8, 20, 42), WALL)
    box(pc, (-80, 20, 48), (80, 26, 100), TIM)
    for s in (-1, 1):
        box(pc, (s * 78 - 4, -22, 42), (s * 78 + 4, 26, 108), TIM)
    return pc.finish("Clutter", bevel=0.8)


def make_planter(name="SM_Elf_Planter"):
    pc = Piece(name)
    lathe(pc, [(0.1, 0), (30, 0), (38, 20), (42, 58), (36, 62), (34, 56), (0.1, 56)], 14, WALL)
    rng = pc.rng
    lathe(pc, [(34, 54), (36, 62), (22, 90), (4, 120), (0.1, 128)], 12, FOLI)
    for k in range(5):
        a = k * 72 + rng.uniform(-15, 15)
        lathe(pc, [(0.1, 58), (11, 70), (8, 100), (0.1, 140 + rng.uniform(-20, 25))], 5, FOLI, cx=18 * math.cos(math.radians(a)), cy=18 * math.sin(math.radians(a)))
    return pc.finish("Clutter", bevel=0.6)


def make_banner_pole(name="SM_Elf_Banner_Pole"):
    pc = Piece(name)
    lathe(pc, [(0.1, 0), (16, 0), (10, 12), (5, 40), (4, 310), (0.1, 316)], 8, TIM)
    box(pc, (-4, -4, 296), (84, 4, 304), TIM)
    lathe(pc, [(0.1, 300), (6, 304), (0.1, 328)], 6, METAL)
    # cloth with a gentle wave, 60 wide x 190 long, ends in a leaf point
    cols = 14
    prev = None
    for i in range(cols + 1):
        t = i / cols
        wd = 30 * (1 - (t ** 3) * 0.95)
        z = 294 - 190 * t
        y = 5 * math.sin(t * 6)
        row = [pc.v((8 + 36 - wd * 1.0 + 0, y, z)), pc.v((8 + 36 + wd * 1.0 + 0, y, z))]
        if prev:
            for sgn in (0,):
                try:
                    f = pc.bm.faces.new((prev[0], prev[1], row[1], row[0]))
                    f.material_index = BAN
                    f2 = pc.bm.faces.new((row[0], row[1], prev[1], prev[0]))
                    f2.material_index = BAN
                except ValueError:
                    pass
        prev = row
    pc.mark = None
    return pc.finish("Clutter", bevel=0.0)


def make_hanging_lantern(name="SM_Elf_Hanging_Lantern"):
    pc = Piece(name)
    box(pc, (-3, -3, 0), (3, 3, 70), METAL)
    lathe(pc, [(0.1, -60), (10, -56), (16, -40), (16, -20), (9, -2), (0.1, 6)], 8, METAL, z0=0)
    lathe(pc, [(0.1, -52), (8, -48), (13, -38), (13, -22), (6, -8), (0.1, -2)], 8, FOLI)
    return pc.finish("Clutter", bevel=0.6)


# ---------------------------------------------------------------- build all
def build_all():
    for kind, label in (("plain", "Straight"), ("window", "Window"), ("door", "Door"), ("gate", "Gate")):
        make_wall(f"SM_Elf_Wall_{label}", kind)
    make_corner_pier()
    make_rampart_walk()
    make_column()
    make_colonnade()
    make_tower("SM_Elf_Tower_Base", "base")
    make_tower("SM_Elf_Tower_Mid", "mid")
    make_tower("SM_Elf_Tower_Plain", "plain")
    make_tower_top()
    make_stairs("SM_Elf_Stairs_Narrow", 200)
    make_stairs("SM_Elf_Stairs_Wide", 400)
    make_bridge_arch()
    make_walkway()
    # houses
    make_shell("SM_Elf_House_Small_Shell", 800, 800,
               (["door", "window"], ["window", "plain"], ["plain", "window"], ["plain", "plain"]))
    make_shell("SM_Elf_House_Hall_Shell", 1200, 800,
               (["window", "door", "window"], ["window", "plain"], ["plain", "window", "plain"], ["plain", "window"]))
    make_floor("SM_Elf_Floor_800x800", 800, 800)
    make_floor("SM_Elf_Floor_1200x800", 1200, 800)
    make_balcony()
    for (label, w, d) in (("800x800", 800, 800), ("1200x800", 1200, 800)):
        make_roof_swept(f"SM_Elf_Roof_Swept_{label}", w, d)
        make_roof_gable(f"SM_Elf_Roof_LeafGable_{label}", w, d)
        make_roof_terrace(f"SM_Elf_Roof_Terrace_{label}", w, d)
    make_lamp_post()
    make_bench()
    make_planter()
    make_banner_pole()
    make_hanging_lantern()


# ---------------------------------------------------------------- export + preview
def export_all(fbx_dir):
    os.makedirs(fbx_dir, exist_ok=True)
    rows = []
    for cat, name, ob in PIECES:
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(fbx_dir, name + ".fbx"), use_selection=True,
            axis_forward="-Y", axis_up="Z", global_scale=1.0, apply_unit_scale=True,
            apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="FACE", add_leaf_bones=False,
            object_types={"MESH"}, bake_space_transform=False)
        bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        mn = [min(v[i] for v in bb) for i in range(3)]
        mx = [max(v[i] for v in bb) for i in range(3)]
        rows.append(f"| {cat} | {name} | {mx[0]-mn[0]:.0f} x {mx[1]-mn[1]:.0f} x {mx[2]-mn[2]:.0f} | {len(ob.data.polygons)} |")
    with open(os.path.join(fbx_dir, "PIECES.md"), "w") as f:
        f.write("| Category | Piece | Size X x Y x Z (cm) | Faces |\n|---|---|---|---|\n" + "\n".join(rows) + "\n")


def render_layout(path, layout, res=(3200, 2500), tilt=58):
    """layout: list of rows; each row: list of entries (name | [name, name_on_top]). Rows go back along +Y."""
    sc = bpy.context.scene
    by = {n: ob for _, n, ob in PIECES}
    for ob in by.values():
        ob.hide_render = True
        ob.hide_viewport = True
    # ground
    sc_w = 0
    rowy = 0.0
    extents = []
    for spec in layout:
        x = 0.0
        depth = 0
        for item in spec:
            names = item if isinstance(item, (list, tuple)) else [item]
            base = by[names[0]]
            wdt = max(base.dimensions.x, base.dimensions.y, 200)
            x += wdt / 2 + (90 if x else 0)
            for k, nm in enumerate(names):
                src = by[nm]
                cp = src.copy()
                cp.data = src.data
                sc.collection.objects.link(cp)
                cp.hide_render = False
                cp.hide_viewport = False
                z = G if k else 0.0
                if src.name.startswith(("SM_Elf_Wall_Straight", "SM_Elf_Wall_Window", "SM_Elf_Wall_Door", "SM_Elf_Wall_Gate", "SM_Elf_Wall_Walk", "SM_Elf_Colonnade", "SM_Elf_Walkway")):
                    cp.location = (x - 200, rowy, 0)
                elif src.name.startswith(("SM_Elf_Stairs", "SM_Elf_Bridge")):
                    cp.location = (x - src.dimensions.x / 2, rowy, 0)
                else:
                    cp.location = (x, rowy, z)
                if "Roof" in src.name:
                    cp.location.z = G
                if "Walk" in src.name and "Walkway" not in src.name:
                    cp.location.z = 0
            x += wdt / 2
            depth = max(depth, base.dimensions.y)
        extents.append((x, rowy))
        sc_w = max(sc_w, x)
        rowy += 1250
    total_y = rowy
    # lighting and world
    sc.render.engine = "CYCLES"
    sc.view_settings.view_transform = "Standard"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = False
    sc.cycles.device = "CPU"
    sc.render.resolution_x, sc.render.resolution_y = res
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.62, 0.74, 0.88, 1)
    bg.inputs["Strength"].default_value = 1.1
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4.0
    sun.data.angle = math.radians(4)
    sun.rotation_euler = (math.radians(52), math.radians(8), math.radians(-35))
    sc.collection.objects.link(sun)
    gm = bpy.data.meshes.new("ground")
    gb = bmesh.new()
    gx0, gx1, gy0, gy1 = -4000, sc_w + 4000, -6000, total_y + 4000
    vs = [gb.verts.new(p) for p in ((gx0, gy0, -1), (gx1, gy0, -1), (gx1, gy1, -1), (gx0, gy1, -1))]
    gb.faces.new(vs)
    gb.to_mesh(gm)
    gob = bpy.data.objects.new("ground", gm)
    gmat = bpy.data.materials.new("g")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.30, 0.38, 0.22, 1)
    gm.materials.append(gmat)
    sc.collection.objects.link(gob)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 0.76 * max(sc_w + 300, (total_y * math.sin(math.radians(tilt)) + 1100) * res[0] / res[1])
    ang = math.radians(tilt)
    dist = 20000
    cx, cy = sc_w / 2, total_y / 2 + 250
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
    build_all()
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
    render_layout(os.path.join(render_dir, "elf_kit_sheet.png"), layout)


if __name__ == "__main__":
    main()
