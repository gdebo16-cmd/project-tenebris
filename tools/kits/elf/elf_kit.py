"""
Elf building kit v3: tall polished marble drums and pods woven into living trees.

Elf architecture here is round, not square: marble towers are cylinders that stack every 400 units, houses are
round pods and an oval hall under leaf-tiled petal domes, columns are twisted and fluted, and living tree trunks
(bark, buttress roots, branch crowns) stand beside them. Roots spiral up the marble, vines cross the walls, and
leaf clusters grow along them. Same build quality as the human kit (tools/kits/human_reference): every stone is a
bevelled, lumpy solid, arches are wedge stones, roofs are laid tile by tile.

Run (needs Blender, or `pip install bpy`):
    blender -b -P elf_kit.py -- <fbx dir> <render dir> [norender]
    python elf_kit.py <fbx dir> <render dir> [norender]
Quick tests: ELF_ONLY=Tower_Mid,Trunk_Base builds just those; ELF_ZOOM, ELF_CY, ELF_TILT, ELF_RES, ELF_SAMPLES,
ELF_OUT change the preview camera.

Units: 1 Blender unit = 1 Unreal unit (cm). Grid is 400. Every piece:
  * pivot at ground (z = 0), one separate mesh per piece
  * walls run along +X from the pivot (x 0..400), centred on Y; the "inside" of a wall is +Y
  * drums, trunks, columns, pods, towers and clutter are centred on the pivot in X and Y and stack every 400 in Z
  * each FBX carries UCX_ collision hulls
Material slots, always in this order: M_Elf_Wall (marble), M_Elf_Roof (leaf tiles), M_Elf_Timber (bark and wood),
M_Elf_Metal (gold), M_Elf_Foliage (leaves), M_Elf_Banner. The preview materials are procedural stand-ins.
UVs are box-projected, 1 UV unit = 1 metre.
"""
import bisect
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector, noise
from mathutils.geometry import tessellate_polygon

G = 400.0
TAU = 2 * math.pi
MATS = ["M_Elf_Wall", "M_Elf_Roof", "M_Elf_Timber", "M_Elf_Metal", "M_Elf_Foliage", "M_Elf_Banner", "M_Elf_Glass"]
WALL, ROOF, TIM, METAL, FOLI, BAN, GLASS = range(7)
PIECES = []  # (category, name, object, hulls)


# ---------------------------------------------------------------- scene / materials
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 0.01  # 1 unit = 1 cm, like Unreal
    return sc


def material(name, stops, scale, rough=0.85, bump=0.6, metal=0.0, stretch=(1, 1, 1), detail=9, moss=0.0, glow=0.0, grain=0.0, wear=0.3, veins=0.0, sss=0.0):
    """Procedural stand-in. stops = [(position, (r, g, b)), ...] for the colour ramp."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    bsdf = n["Principled BSDF"]
    coord = n.new("ShaderNodeNewGeometry")
    mapping = n.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (0.01 * stretch[0], 0.01 * stretch[1], 0.01 * stretch[2])  # cm -> m
    link(coord.outputs["Position"], mapping.inputs["Vector"])
    tex = n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = detail
    tex.inputs["Roughness"].default_value = 0.65
    link(mapping.outputs["Vector"], tex.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    while len(els) < len(stops):
        els.new(0.5)
    for el, (pos, col) in zip(els, stops):
        el.position = pos
        el.color = (*col, 1)
    fac_src = tex.outputs["Fac"]
    if grain:  # long fibrous grain mixed into the noise (bark, wood)
        wave = n.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Z"
        wave.inputs["Scale"].default_value = grain
        wave.inputs["Distortion"].default_value = 14.0
        wave.inputs["Detail"].default_value = 6.0
        link(mapping.outputs["Vector"], wave.inputs["Vector"])
        mixf = n.new("ShaderNodeMix")
        mixf.data_type = "FLOAT"
        mixf.inputs["Factor"].default_value = 0.22
        link(tex.outputs["Fac"], mixf.inputs[2])
        link(wave.outputs["Fac"], mixf.inputs[3])
        fac_src = mixf.outputs[0]
    link(fac_src, ramp.inputs["Fac"])
    base_col = ramp.outputs["Color"]
    if veins:  # marble veins: thin, branching grey-green lines from a noise-distorted wave
        vw = n.new("ShaderNodeTexWave")
        vw.wave_type = "BANDS"
        vw.bands_direction = "DIAGONAL"
        vw.inputs["Scale"].default_value = 0.9
        vw.inputs["Distortion"].default_value = 22.0
        vw.inputs["Detail"].default_value = 9.0
        vw.inputs["Detail Scale"].default_value = 1.6
        link(mapping.outputs["Vector"], vw.inputs["Vector"])
        vr = n.new("ShaderNodeValToRGB")
        ve = vr.color_ramp.elements
        ve[0].position, ve[0].color = 0.0, (1, 1, 1, 1)
        ve[1].position, ve[1].color = 0.06, (0, 0, 0, 1)
        link(vw.outputs["Fac"], vr.inputs["Fac"])
        vn = n.new("ShaderNodeTexNoise")  # veins fade in and out
        vn.inputs["Scale"].default_value = 1.3
        link(mapping.outputs["Vector"], vn.inputs["Vector"])
        vm = n.new("ShaderNodeMath")
        vm.operation = "MULTIPLY"
        link(vr.outputs["Color"], vm.inputs[0])
        link(vn.outputs["Fac"], vm.inputs[1])
        vm2 = n.new("ShaderNodeMath")
        vm2.operation = "MULTIPLY"
        vm2.inputs[1].default_value = veins
        link(vm.outputs[0], vm2.inputs[0])
        vmix = n.new("ShaderNodeMix")
        vmix.data_type = "RGBA"
        link(vm2.outputs[0], vmix.inputs["Factor"])
        link(base_col, vmix.inputs[6])
        vmix.inputs[7].default_value = (0.36, 0.40, 0.38, 1)
        base_col = vmix.outputs[2]
    if sss:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.85, 0.7)
        bsdf.inputs["Subsurface Scale"].default_value = 1.5
    # baked per-vertex shading: R = crevice light (dark in hollows), G = worn edges, B = moss / grime mask
    attr = n.new("ShaderNodeAttribute")
    attr.attribute_name = "Shade"
    sep = n.new("ShaderNodeSeparateColor")
    link(attr.outputs["Color"], sep.inputs["Color"])
    ao = n.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 45.0  # scene units are cm
    occ = n.new("ShaderNodeMath")
    occ.operation = "MULTIPLY"
    link(sep.outputs["Red"], occ.inputs[0])
    ao2 = n.new("ShaderNodeMath")
    ao2.operation = "POWER"
    ao2.inputs[1].default_value = 2.2
    link(ao.outputs["AO"], ao2.inputs[0])
    link(ao2.outputs[0], occ.inputs[1])
    lift = n.new("ShaderNodeMapRange")
    lift.inputs["To Min"].default_value = 0.1
    link(occ.outputs[0], lift.inputs["Value"])
    shaded = n.new("ShaderNodeMix")
    shaded.data_type = "RGBA"
    shaded.blend_type = "MULTIPLY"
    shaded.inputs["Factor"].default_value = 1.0
    link(base_col, shaded.inputs[6])
    link(lift.outputs["Result"], shaded.inputs[7])
    col = shaded.outputs[2]
    wearmix = n.new("ShaderNodeMix")  # worn edges a little paler
    wearmix.data_type = "RGBA"
    wearmix.blend_type = "SCREEN"
    wf = n.new("ShaderNodeMath")
    wf.operation = "MULTIPLY"
    wf.inputs[1].default_value = wear
    link(sep.outputs["Green"], wf.inputs[0])
    link(wf.outputs[0], wearmix.inputs["Factor"])
    link(col, wearmix.inputs[6])
    wearmix.inputs[7].default_value = (0.35, 0.33, 0.30, 1)
    col = wearmix.outputs[2]
    if moss:  # moss and grime gather where the mask says, broken up by noise
        mn = n.new("ShaderNodeTexNoise")
        mn.inputs["Scale"].default_value = 3.0
        mn.inputs["Detail"].default_value = 8.0
        link(mapping.outputs["Vector"], mn.inputs["Vector"])
        mm = n.new("ShaderNodeMath")
        mm.operation = "MULTIPLY"
        link(sep.outputs["Blue"], mm.inputs[0])
        link(mn.outputs["Fac"], mm.inputs[1])
        mr = n.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.12
        mr.inputs["From Max"].default_value = 0.3
        mr.inputs["To Max"].default_value = moss
        link(mm.outputs[0], mr.inputs["Value"])
        mossmix = n.new("ShaderNodeMix")
        mossmix.data_type = "RGBA"
        link(mr.outputs["Result"], mossmix.inputs["Factor"])
        link(col, mossmix.inputs[6])
        mossmix.inputs[7].default_value = (0.10, 0.17, 0.04, 1)
        col = mossmix.outputs[2]
    link(col, bsdf.inputs["Base Color"])
    if glow:
        link(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = glow
    b = n.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = bump
    b.inputs["Distance"].default_value = 0.02
    link(fac_src, b.inputs["Height"])
    link(b.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return m


def make_materials():
    # polished white marble with grey-green veins
    material("M_Elf_Wall", [(0.30, (0.74, 0.74, 0.70)), (0.50, (0.86, 0.85, 0.80)), (0.72, (0.94, 0.92, 0.87))],
             1.6, 0.24, 0.12, stretch=(1, 1, 0.6), detail=6, moss=0.4, veins=0.75, sss=0.12)
    material("M_Elf_Roof", [(0.30, (0.035, 0.06, 0.075)), (0.55, (0.10, 0.17, 0.19)), (0.75, (0.24, 0.32, 0.33))], 4.0, 0.45, 0.6, moss=0.5, wear=0.12)
    material("M_Elf_Timber", [(0.25, (0.07, 0.05, 0.035)), (0.45, (0.25, 0.19, 0.14)), (0.65, (0.48, 0.41, 0.33)), (0.85, (0.66, 0.60, 0.51))],
             9.0, 0.78, 1.6, stretch=(2.5, 2.5, 0.22), moss=0.7, detail=14)
    material("M_Elf_Metal", [(0.36, (0.20, 0.13, 0.03)), (0.68, (0.78, 0.58, 0.18))], 9.0, 0.3, 0.3, metal=0.9)
    material("M_Elf_Foliage", [(0.36, (0.05, 0.20, 0.04)), (0.68, (0.38, 0.66, 0.14))], 6.0, 0.6, 0.4, wear=0.0)
    g = material("M_Elf_Glass", [(0.30, (0.62, 0.74, 0.70)), (0.70, (0.86, 0.93, 0.88))], 3.0, 0.04, 0.02, glow=0.15, wear=0.0)
    gb = g.node_tree.nodes["Principled BSDF"]
    gb.inputs["Transmission Weight"].default_value = 0.85
    gb.inputs["IOR"].default_value = 1.45
    material("M_Elf_Banner", [(0.36, (0.45, 0.10, 0.18)), (0.68, (0.85, 0.55, 0.70))], 8.0, 0.9, 0.3)


# ---------------------------------------------------------------- one piece = one bmesh
class Piece:
    """Collects geometry in one bmesh. The matrix stack lets a sub-part be built flat then placed."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.M = Matrix.Identity(4)
        self.stack = []
        self.rng = random.Random(name)
        self.marble = True      # elf style: grown strands are living white marble
        self.marble_all = True  # wall cores too; doors, floors and planters pass wood=True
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

    def hull_pts(self, pts):
        self.hulls.append([tuple(self.M @ Vector(p)) for p in pts])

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
        bake_shade(bm)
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


def box(pc, mn, mx, mat, wood=False):
    """Plain hidden filler (cores, floors). Visible work uses block()."""
    if mat == TIM and not wood and getattr(pc, "marble_all", False):
        mat = WALL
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


def lathe(pc, profile, seg, mat, cx=0.0, cy=0.0, z0=0.0, flute=None, twist=0.0):
    """Turned solid. flute=(count, depth fraction) cuts shallow grooves; twist (rad per cm) spirals them."""
    ring = []
    for r, z in profile:
        row = []
        for k in range(seg):
            a = TAU * k / seg
            rr = r
            if flute and r > 2:
                rr = r * (1 - flute[1] * (0.5 + 0.5 * math.cos(flute[0] * (a - twist * z))))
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


def arch_top(u, half, spring, rise_k):
    """Height of the pointed arch at horizontal offset u from its centre (None outside)."""
    u = abs(u)
    if u >= half:
        return None
    return spring + rise_k * math.sqrt(max(0.0, (2 * half) ** 2 - (u + half) ** 2))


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


def course_heights(rng, z0, z1, avg=46.0):
    rows = max(1, round((z1 - z0) / avg))
    hs = [rng.uniform(0.88, 1.12) for _ in range(rows)]
    s = sum(hs)
    return [h / s * (z1 - z0) for h in hs]


def leaf_poly(w, h):
    """Pointed leaf outline, base on z=0."""
    pts = []
    for i in range(0, 7):
        t = i / 6
        pts.append((w / 2 * math.sin(math.pi * t) ** 0.8 * (1 - 0.15 * t), h * t))
    left = [(-x, z) for x, z in reversed(pts[1:-1])]
    return pts + left


def frame_matrix(px, py, nx, ny):
    """Local wall frame at a point on a loop: x along the wall, y inward, z up (outside is -y)."""
    tx, ty = -ny, nx
    return Matrix(((tx, -nx, 0, px), (ty, -ny, 0, py), (0, 0, 1, 0), (0, 0, 0, 1)))


# ---------------------------------------------------------------- organic: tubes, leaves, bark
def tube(pc, pts, radii, seg=8, mat=TIM, wobble=0.13, cap=True):
    """A bark root or branch swept along a path, with uneven radius."""
    if mat == TIM and getattr(pc, "marble", False):  # living marble: the grown wood is white marble
        mat = WALL
    P = [Vector(p) for p in pts]
    n = len(P)
    t0 = (P[1] - P[0]).normalized()
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    nrm = (ref - t0 * ref.dot(t0)).normalized()
    rings = []
    for i in range(n):
        t = ((P[min(i + 1, n - 1)] - P[max(i - 1, 0)])).normalized()
        nrm = (nrm - t * nrm.dot(t)).normalized()
        b = t.cross(nrm)
        row = []
        for k in range(seg):
            a = TAU * k / seg
            d = nrm * math.cos(a) + b * math.sin(a)
            w = 1 + wobble * noise.noise(P[i] * 0.045 + d * 1.3)
            row.append(pc.v(P[i] + d * radii[i] * w))
        rings.append(row)
    bm = pc.bm
    for i in range(n - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            try:
                f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
                f.material_index = mat
            except ValueError:
                pass
    if cap:
        for end, pt in ((0, P[0]), (-1, P[-1])):
            c = pc.v(pt)
            for k in range(seg):
                k2 = (k + 1) % seg
                try:
                    f = bm.faces.new((c, rings[end][k2], rings[end][k]) if end == 0 else (c, rings[end][k], rings[end][k2]))
                    f.material_index = mat
                except ValueError:
                    pass
    pc.fix_since_mark()


def leaf(pc, base, d, side, length, width=0.42, thick=0.7):
    """One thin pointed leaf, curved and slightly drooping. d = direction, side = a perpendicular."""
    d = Vector(d).normalized()
    s = (Vector(side) - d * Vector(side).dot(d)).normalized()
    u = d.cross(s)
    w = length * width
    b = Vector(base)
    outline = [b,
               b + d * length * 0.36 + s * w * 0.5 + u * length * 0.07,
               b + d * length * 0.78 + s * w * 0.34 + u * length * 0.05,
               b + d * length + u * length * 0.01 - u * length * 0.10,
               b + d * length * 0.78 - s * w * 0.34 + u * length * 0.05,
               b + d * length * 0.36 - s * w * 0.5 + u * length * 0.07]
    top = [pc.v(p + u * thick / 2) for p in outline]
    bot = [pc.v(p - u * thick / 2) for p in outline]
    bm = pc.bm

    def F(vs):
        try:
            f = bm.faces.new(vs)
            f.material_index = FOLI
        except ValueError:
            pass

    F((top[0], top[1], top[5]))
    F((top[1], top[2], top[4], top[5]))
    F((top[2], top[3], top[4]))
    F((bot[5], bot[1], bot[0]))
    F((bot[5], bot[4], bot[2], bot[1]))
    F((bot[4], bot[3], bot[2]))
    for i in range(6):
        j = (i + 1) % 6
        F((top[i], bot[i], bot[j], top[j]))
    pc.fix_since_mark()


def leaf_cluster(pc, pos, direction, count=14, size=20.0, spread=0.85):
    rng = pc.rng
    d0 = Vector(direction).normalized()
    ref = Vector((0, 0, 1)) if abs(d0.z) < 0.9 else Vector((1, 0, 0))
    a1 = d0.cross(ref).normalized()
    a2 = d0.cross(a1).normalized()
    count = int(count * 1.7)
    size = size * 1.5
    for _ in range(count):
        ang = rng.uniform(0, TAU)
        tilt = rng.uniform(0.0, spread)
        d = d0 * math.cos(tilt) + (a1 * math.cos(ang) + a2 * math.sin(ang)) * math.sin(tilt)
        side = a1 * math.cos(ang + 1.5) + a2 * math.sin(ang + 1.5)
        leaf(pc, Vector(pos) + d0 * rng.uniform(-3, 3), d, side, size * rng.uniform(0.75, 1.3))


def bark_trunk(pc, z0, z1, r_fn, seg=44, rows=24, twist=2.0, ridge=0.07):
    """A fluted, knotted bark trunk centred on the pivot. Periodic in z (period 400) so pieces stack seamlessly."""
    rings = []
    for j in range(rows + 1):
        z = z0 + (z1 - z0) * j / rows
        zp = TAU * z / G
        row = []
        for k in range(seg):
            a = TAU * k / seg
            r = r_fn(z) * (1 + ridge * math.sin(7 * a + twist * math.sin(zp) * 1.2) + 0.035 * math.sin(13 * a - 2 * zp)
                           + 0.05 * noise.noise(Vector((2 * math.cos(a) + math.cos(zp) * 1.3, 2 * math.sin(a) + math.sin(zp) * 1.3, 0.0))))
            row.append(pc.v((r * math.cos(a), r * math.sin(a), z)))
        rings.append(row)
    bm = pc.bm
    for j in range(rows):
        for k in range(seg):
            k2 = (k + 1) % seg
            try:
                f = bm.faces.new((rings[j][k], rings[j][k2], rings[j + 1][k2], rings[j + 1][k]))
                f.material_index = TIM
            except ValueError:
                pass
    for end in (0, -1):
        try:
            f = bm.faces.new(rings[end] if end else list(reversed(rings[end])))
            f.material_index = TIM
        except ValueError:
            pass
    pc.fix_since_mark()


# ---------------------------------------------------------------- a closed wall plan (circle or oval) and its masonry
class Loop:
    """Closed plan curve (ellipse with semi-axes a, b), counter-clockwise from +X, measured by arc length."""

    def __init__(self, a, b, n=1440):
        self.a, self.b, self.n = a, b, n
        pts = [(a * math.cos(TAU * i / n), b * math.sin(TAU * i / n)) for i in range(n + 1)]
        self.cum = [0.0]
        for i in range(n):
            self.cum.append(self.cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
        self.L = self.cum[-1]

    def t_at(self, s):
        s %= self.L
        i = min(bisect.bisect_right(self.cum, s) - 1, self.n - 1)
        f = (s - self.cum[i]) / max(1e-9, self.cum[i + 1] - self.cum[i])
        return TAU * (i + f) / self.n

    def s_of(self, deg):
        t = math.radians(deg) % TAU
        i = int(t / TAU * self.n)
        return self.cum[min(i, self.n)] + 0.0

    def pn(self, s):
        t = self.t_at(s)
        p = (self.a * math.cos(t), self.b * math.sin(t))
        nx, ny = self.b * math.cos(t), self.a * math.sin(t)
        m = math.hypot(nx, ny)
        return p, (nx / m, ny / m)

    def dist(self, s0, s1):
        d = abs(s0 - s1) % self.L
        return min(d, self.L - d)


def wedge(pc, loop, s0, s1, za, zb, r_in, r_out, mat):
    if mat == TIM and getattr(pc, "marble", False):
        mat = WALL
    (p0, n0), (p1, n1) = loop.pn(s0), loop.pn(s1)
    vs = []
    for (p, n) in ((p0, n0), (p1, n1)):
        for off in (r_in, r_out):
            for z in (za, zb):
                vs.append(pc.v((p[0] + n[0] * off, p[1] + n[1] * off, z)))
    # order: (s0,in,za) (s0,in,zb) (s0,out,za) (s0,out,zb) (s1,in,za) ...
    idx = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6))
    for q in idx:
        try:
            f = pc.bm.faces.new([vs[i] for i in q])
            f.material_index = mat
        except ValueError:
            pass
    pc.fix_since_mark()


def make_open(loop, openings):
    """openings: list of dicts(s, half, spring, rk, sill). Returns f(s, margin) -> (lo, hi) of the opening at s or None."""
    def f(s, margin=0.0):
        for o in openings:
            d = loop.dist(s, o["s"])
            h = o["half"] + margin
            if d < h:
                top = arch_top(min(d, o["half"] - 0.01), o["half"], o["spring"], o["rk"])
                if d >= o["half"]:
                    top = o["spring"]
                return (o["sill"] - margin, top + margin)
        return None
    return f


def curved_wall(pc, loop, H, T, openings, res=13.0, frieze=True):
    """Marble drum / pod wall: hollow core with openings, laid ashlar, footing, leaf frieze, cornice, wedge-stone arches."""
    rng = pc.rng
    opn = make_open(loop, openings)
    N = int(loop.L / 11.0)
    for i in range(N):
        s0, s1 = loop.L * i / N, loop.L * (i + 1) / N
        o = opn((s0 + s1) / 2)
        spans = [(0, H - 1)] if not o else [(0, o[0]), (o[1], H - 1)]
        for za, zb in spans:
            if zb - za > 1:
                wedge(pc, loop, s0, s1, za, zb, -T / 2, T / 2, WALL)
    z_hi = H - 74 if frieze else H - 24

    def courses(face_out, fine, depth, proud, zlo, zhi, margin):
        z = zlo
        for r, h in enumerate(course_heights(rng, zlo, zhi)):
            za, zb = z, z + h
            z = zb
            n = max(6, round(loop.L / rng.uniform(62, 80)))
            ws = [rng.uniform(0.82, 1.2) for _ in range(n)]
            tot = sum(ws)
            ws = [w / tot * loop.L for w in ws]
            s = (r % 2) * 0.5 * ws[0]
            for w in ws:
                sm = s + w / 2
                s += w
                o = None
                for sx in (sm - w / 2, sm, sm + w / 2):
                    oo = opn(sx, margin)
                    if oo and zb > oo[0] - 2 and za < oo[1] + 2:
                        o = oo
                        break
                if o:
                    continue
                p, nn = loop.pn(sm)
                sgn = 1 if face_out else -1
                rad = sgn * (T / 2 + proud - depth / 2 + rng.uniform(-0.6, 0.4))
                cx, cy = p[0] + nn[0] * rad, p[1] + nn[1] * rad
                Rm = Matrix(((-nn[1], nn[0], 0, 0), (nn[0], nn[1], 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))).transposed()
                Rm = Matrix.Rotation(math.atan2(nn[1], nn[0]) + math.pi / 2, 4, "Z")
                if fine:
                    block(pc, WALL, (cx, cy, (za + zb) / 2), (w - 1.8, depth, h - 1.8), bevel=2.6, lump=0.6, res=res, rotm=Rm, wonky=0.5, chips=1.4)
                else:
                    block(pc, WALL, (cx, cy, (za + zb) / 2), (w - 1.8, depth, h - 1.8), bevel=2.0, lump=0.4, res=70, rotm=Rm)

    courses(True, True, 14.0, 5.0, 24, z_hi, 7.0)
    courses(False, False, 10.0, 3.5, 24, H - 24, 4.0)
    # footing
    n = max(6, round(loop.L / 70))
    for k in range(n):
        sm = loop.L * (k + 0.5) / n
        p, nn = loop.pn(sm)
        w = loop.L / n
        Rm = Matrix.Rotation(math.atan2(nn[1], nn[0]) + math.pi / 2, 4, "Z")
        block(pc, WALL, (p[0], p[1], 12), (w - 1.6, T + 9, 24), bevel=3.4, lump=0.7, res=res + 4, rotm=Rm, wonky=0.4, chips=1.5)
    # cornice: two moulded marble bands
    for zc, dd, hh in ((H - 14, T + 16, 14), (H - 28, T + 8, 13)):
        n = max(8, round(loop.L / 80))
        for k in range(n):
            sm = loop.L * (k + 0.5) / n
            p, nn = loop.pn(sm)
            Rm = Matrix.Rotation(math.atan2(nn[1], nn[0]) + math.pi / 2, 4, "Z")
            block(pc, WALL, (p[0], p[1], zc), (loop.L / n - 1.4, dd, hh - 1.2), bevel=2.6, lump=0.5, res=res + 6, rotm=Rm, wonky=0.3, chips=1.0)
    # leaf frieze carved on the outside
    if frieze:
        n = max(12, round(loop.L / 21))
        for k in range(n):
            sm = loop.L * (k + 0.5) / n
            if opn(sm, 8) and opn(sm, 8)[1] > H - 80:
                continue
            p, nn = loop.pn(sm)
            pc.push(frame_matrix(p[0], p[1], nn[0], nn[1]))
            poly_extrude(pc, [(x, H - 72 + z) for x, z in leaf_poly(15, 38)], -T / 2 - 3.5, -T / 2 + 0.5, WALL)
            pc.pop()
    # wedge-stone arches and openings' details
    for o in openings:
        p, nn = loop.pn(o["s"])
        pc.push(frame_matrix(p[0], p[1], nn[0], nn[1]))
        outline = opening_outline(0, o["half"], o["spring"], o["sill"], o["rk"])
        voussoirs(pc, outline[1:] if o["sill"] > 0 else outline, T + 9, ring=15, res=24)
        if o["sill"] > 0:
            block(pc, WALL, (0, 0, o["sill"] - 6), (2 * o["half"] + 30, T + 14, 14), bevel=3.0, lump=0.5, res=14, wonky=0.4, chips=1.2)
            top = arch_top(0, o["half"], o["spring"], o["rk"])
            block(pc, METAL, (0, 0, (o["sill"] + top - 20) / 2), (3.5, 5, top - 20 - o["sill"]), bevel=1.0, lump=0.1, res=60)
            poly_extrude(pc, [(x, top - 62 + z) for x, z in leaf_poly(20, 44)], -2, 2, METAL)
        else:
            half = o["half"]
            leaf_pts = [(-half, 0)] + opening_outline(0, half, o["spring"], 0, o["rk"])[1:-1] + [(half, 0)]
            poly_extrude(pc, leaf_pts, -3.5, 3.5, TIM)
            for kx in range(-4, 5):
                block(pc, TIM, (kx * half / 4.6, -4.8, 100), (2.2, 2.0, 160), bevel=0.6, lump=0.2, res=60)
            for zz in (45, 105, 165):
                block(pc, METAL, (0, -5.4, zz), (2 * half - 4, 2.2, 8), bevel=1.0, lump=0.2, res=40)
        pc.pop()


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
        n = max(1, round(L / 32.0))
        dx, dz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, nz = -dz, dx
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if (mid[0] + nx - cx) ** 2 + (mid[1] + nz - cz) ** 2 < (mid[0] - cx) ** 2 + (mid[1] - cz) ** 2:
            nx, nz = -nx, -nz
        ang = math.atan2(dz, dx)
        for k in range(n):
            t = (k + 0.5) / n
            px, pz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            rw = ring + (5.0 if i % 2 else 0.0) + rng.uniform(-1.2, 1.2)
            block(pc, WALL, (px + nx * rw / 2, 0, pz + nz * rw / 2), (L / n - 1.2, depth, rw),
                  bevel=2.4, lump=0.5, res=res, rot=(0, -ang, 0), wonky=0.4, chips=1.3)
            i += 1



# ---------------------------------------------------------------- grown walls: living wood that parts around pointed windows
SCULPT = os.environ.get("ELF_SCULPT", "0") != "0"
SEAM_E = 36.0  # strands and core are grown past the top and bottom, then cut, so stacked levels join seamlessly


def face_mark(pc):
    pc.bm.faces.ensure_lookup_table()
    return len(pc.bm.faces)


def sculpt_fuse(pc, ranges, z0, z1, voxel=2.2, mat=WALL, ratio=0.2, cut_bottom=True):
    """Melt the faces in ranges (lists of [a, b) face indices) into ONE sculpted surface, the way a sculptor would:
    voxel remesh (strands fuse into the wall and each other, soft valleys between them), smooth, decimate, then cut
    flat at z0 and z1 so a level above or below continues the same strands without a seam."""
    bm = pc.bm
    bm.faces.ensure_lookup_table()
    allf = list(bm.faces)
    faces = [f for a, b in ranges for f in allf[a:b]]
    if not faces:
        return
    nb = bmesh.new()
    vmap = {}
    for f in faces:
        vs = []
        for v in f.verts:
            if v not in vmap:
                vmap[v] = nb.verts.new(v.co)
            vs.append(vmap[v])
        try:
            nb.faces.new(vs)
        except ValueError:
            pass
    bmesh.ops.delete(bm, geom=faces, context="FACES")
    loose = [v for v in vmap if v.is_valid and not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    me = bpy.data.meshes.new("_fuse")
    nb.to_mesh(me)
    nb.free()
    ob = bpy.data.objects.new("_fuse", me)
    bpy.context.scene.collection.objects.link(ob)
    rm = ob.modifiers.new("remesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = voxel
    rm.adaptivity = 0.0
    sm = ob.modifiers.new("smooth", "LAPLACIANSMOOTH")
    sm.iterations = 3
    sm.lambda_factor = 0.9
    sm.use_volume_preserve = True
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    sb = bmesh.new()
    sb.from_mesh(ev.to_mesh())
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    # sculpted surface detail: soft flowing grooves along the growth direction and a fine stone grain
    for v in sb.verts:
        c = v.co
        g = noise.noise(Vector((c.x * 0.09, c.y * 0.09, c.z * 0.012))) * 0.9 + noise.noise(c * 0.35) * 0.18
        v.co = c + v.normal * g
    if cut_bottom:
        bmesh.ops.bisect_plane(sb, geom=list(sb.verts) + list(sb.edges) + list(sb.faces), plane_co=(0, 0, z0), plane_no=(0, 0, 1), clear_inner=True)
    bmesh.ops.bisect_plane(sb, geom=list(sb.verts) + list(sb.edges) + list(sb.faces), plane_co=(0, 0, z1), plane_no=(0, 0, 1), clear_outer=True)
    me2 = bpy.data.meshes.new("_fuse2")
    sb.to_mesh(me2)
    sb.free()
    ob2 = bpy.data.objects.new("_fuse2", me2)
    bpy.context.scene.collection.objects.link(ob2)
    dc = ob2.modifiers.new("dec", "DECIMATE")
    dc.ratio = ratio
    dc.use_collapse_triangulate = False
    ev = ob2.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m3 = ev.to_mesh()
    vm = [bm.verts.new(v.co) for v in m3.vertices]
    for poly in m3.polygons:
        try:
            f = bm.faces.new([vm[i] for i in poly.vertices])
            f.material_index = mat
        except ValueError:
            pass
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob2)
    bpy.data.meshes.remove(me2)
    pc.mark = None


def grown_wall(pc, loop, H, T, openings, core_mat=TIM, strand_gap=19.0, periodic=True, top_rope=False, planters=True, portal=False, core=True, back=False, ref_loop=None, sculpt=None):
    """A wall grown from a tree: a core (marble) covered by flowing strands that part around each opening, which is
    framed by nested grown ribs with tracery. All of it is then fused into one sculpted surface (sculpt_fuse).
    periodic=True: every strand is placed by its index alone (not by the piece), and grown past the top and bottom,
    so a level stacked on another continues exactly the same strands. ref_loop: place strands as on this plan
    (by angle), for a piece whose plan differs a little from the levels around it (a star base with an entry bay)."""
    rng = pc.rng
    sculpt = SCULPT if sculpt is None else sculpt
    E = SEAM_E if (sculpt and periodic) else 0.0
    opn = make_open(loop, openings)
    f_start = face_mark(pc)
    N = int(loop.L / 12.0)
    for i in range(N if core else 0):  # core
        s0, s1 = loop.L * i / N, loop.L * (i + 1) / N
        o = opn((s0 + s1) / 2)
        spans = [(-E, H - 1 + E)] if not o else [(-E, o[0]), (o[1], H - 1 + E)]
        for za, zb in spans:
            if zb - za > 1:
                wedge(pc, loop, s0, s1, za, zb, -T / 2, T / 2 - 5, core_mat)
    L = loop.L

    def signed(s, c):
        d = (s - c) % L
        return d - L if d > L / 2 else d

    def clamp(s, z, rad, sb=None):
        for o in openings:
            d = signed(s, o["s"])
            clear = rad + 24
            if abs(d) < o["half"] + clear:
                top = arch_top(min(abs(d), o["half"] - 0.01), o["half"], o["spring"], o["rk"])
                if o["sill"] - clear < z < top + clear:
                    # the side comes from where the strand grows from, so it never jumps across the opening
                    ref = signed(sb, o["s"]) if sb is not None else d
                    side = 1 if ref >= 0 else -1
                    return o["s"] + side * (o["half"] + clear + min(abs(d), o["half"]) / o["half"] * 10)
        return s

    RL = ref_loop or loop
    ns = int(RL.L / strand_gap)
    rows = 36
    ext = int(round(E / (H / rows))) if E else 0
    closed = not isinstance(loop, Line) and hasattr(loop, "s_of")

    def place(s_ref):  # a strand's place on this plan, from its place on the reference plan
        if RL is loop:
            return s_ref
        p, _ = RL.pn(s_ref)
        return loop.s_of(math.degrees(math.atan2(p[1], p[0])))

    for k in range(ns):
        sr = random.Random(k * 7919 + 13)  # each strand's look comes from its index, the same on every level
        s_base = place(RL.L * (k + sr.uniform(-0.3, 0.3)) / ns)
        amp, ph = sr.uniform(8, 34), sr.uniform(0, TAU)
        cyc = sr.choice((1, 1, 2)) if periodic else sr.uniform(0.4, 1.3)
        rad0 = sr.uniform(5.5, 11.5)
        zs = [H * j / rows for j in range(-ext, rows + ext + 1)]
        ss = [s_base + amp * math.sin(TAU * cyc * z / H + ph) - amp * math.sin(ph) for z in zs]
        nz = len(zs)
        for _ in range(3):
            ss = [clamp(sv, z, rad0, s_base) for sv, z in zip(ss, zs)]
            ss = [ss[0]] + [(ss[j - 1] + 2 * ss[j] + ss[j + 1]) / 4 for j in range(1, nz - 1)] + [ss[-1]]
        ss = [clamp(sv, z, rad0 * 0.4, s_base) for sv, z in zip(ss, zs)]
        if isinstance(loop, Line):  # straight walls: keep strands inside the piece so walls butt cleanly
            ss = [min(max(sv, rad0 + 2), L - rad0 - 2) for sv in ss]
        pts, rad = [], []
        for j, (sv, z) in enumerate(zip(ss, zs)):
            p, nn = loop.pn(sv)
            r = rad0 * (1 + 0.22 * math.sin(TAU * 2 * z / H + k))
            off = T / 2 - 4 + r * 0.6 + 2.5 * math.sin(TAU * z / H + k * 0.7)
            pts.append((p[0] + nn[0] * off, p[1] + nn[1] * off, z))
            rad.append(r)
        tube(pc, pts, rad, seg=10, wobble=0.0 if sculpt else 0.18)
    if top_rope:  # two twisted strands binding the top, the roof sits on them
        for ph in (0.0, math.pi):
            pts, rad = [], []
            n = int(L / 20)
            for i in range(n + 1):
                p, nn = loop.pn(L * i / n)
                off = T / 2 + 4 + 5 * math.sin(i * 0.9 + ph)
                pts.append((p[0] + nn[0] * off, p[1] + nn[1] * off, H - 16 + 7 * math.cos(i * 0.9 + ph)))
                rad.append(10.0)
            tube(pc, pts, rad, seg=8, wobble=0.12)
    ranges = [(f_start, face_mark(pc))]
    for o in openings:  # grown rib frames, tracery, doors, window boxes
        p, nn = loop.pn(o["s"])
        pc.push(frame_matrix(p[0], p[1], nn[0], nn[1]))
        half, spring, rk, sill = o["half"], o["spring"], o["rk"], o["sill"]
        r_start = face_mark(pc)
        if not back:  # a bundle of strands rises from the ground as two pillars and flows round the arch
            braid(pc, [Vector((x, -(T / 2 + 10), z)) for x, z in densify(opening_outline(0, half + 13, spring, 0, rk), 12.0)],
                  7.0, n=4, turns=max(4.0, spring / 40), sr=5.0, phase=rng.uniform(0, TAU))
        for gi, (grow, y, rr) in enumerate(((3, -(T / 2 + 4), 6.5), (12, -(T / 2 + 9), 5.0), (21, -(T / 2 + 5), 4.0))):
            base = max(0.0, sill - grow * 0.7)
            ol = opening_outline(0, half + grow, spring, base, rk)
            pts = [(x, y, z) for x, z in ol]
            if sill > 0:
                pts.append(pts[0])
            tube(pc, pts, [rr + rng.uniform(-0.8, 0.8) for _ in pts], seg=7, wobble=0.1)
            if gi == 2 and arch_top(0, half + grow, spring, rk) + 60 < H - 10:  # the outer rib runs on above the apex and curls
                apex = max(ol, key=lambda q: q[1])
                side = rng.choice((-1, 1))
                cur = [(0, y, apex[1]), (side * 6, y - 2, apex[1] + 26), (side * 20, y - 4, apex[1] + 46),
                       (side * 30, y - 3, apex[1] + 34)]
                tube(pc, cur, [4.5, 3.8, 3.0, 2.0], seg=6, wobble=0.1)
        ranges.append((r_start, face_mark(pc)))
        top0 = arch_top(0, half, spring, rk)
        if back:
            pass
        elif sill > 0:  # tracery: mullion, two sub-arches and an eye, in pale marble
            tube(pc, [(0, 0, sill), (0, 0, spring)], [2.6, 2.6], seg=6, mat=WALL, wobble=0.0)
            for cx in (-half / 2, half / 2):
                tube(pc, [(x, 0, z) for x, z in pointed_arch(cx, spring, half / 2, rk)], [2.2] * 21, seg=6, mat=WALL, wobble=0.0)
            sub_top = arch_top(0, half / 2, spring, rk)
            ez = (sub_top + top0) / 2 + 2
            er = max(3.0, (top0 - sub_top) / 2 - 4)
            tube(pc, [(er * math.cos(TAU * i / 16), 0, ez + er * math.sin(TAU * i / 16)) for i in range(17)], [1.8] * 17, seg=6, mat=WALL, wobble=0.0)
            tube(pc, [(-half, 0, sill + (spring - sill) * 0.45), (half, 0, sill + (spring - sill) * 0.45)], [2.0, 2.0], seg=6, mat=WALL, wobble=0.0)
            if planters:  # window box with leaves and a few blooms
                box(pc, (-half - 8, -(T / 2 + 30), sill - 16), (half + 8, -(T / 2 + 2), sill - 2), TIM, wood=True)
                for kx in (-half * 0.6, 0, half * 0.6):
                    leaf_cluster(pc, (kx, -(T / 2 + 16), sill), (0, -0.4, 1), count=7, size=12, spread=1.3)
                    for _ in range(3):
                        bx, bz = kx + rng.uniform(-10, 10), sill + rng.uniform(8, 20)
                        block(pc, BAN, (bx, -(T / 2 + 18) + rng.uniform(-6, 6), bz), (5, 5, 5), bevel=2.0, lump=0.5, res=4)
        else:  # planked door filling the arch
            x = -half
            while x < half - 1:
                x1 = min(half, x + 13.5)
                xc = (x + x1) / 2
                t = arch_top(xc, half, spring, rk) or spring
                box(pc, (x + 0.6, -4, 0), (x1 - 0.6, 4, t - 2), TIM, wood=True)
                x = x1
            for bz in (40, 140):
                box(pc, (-half + 4, -6, bz), (half - 4, -4, bz + 7), METAL)
            if portal:  # an entrance portal: two slim tree pillars and a tall grown arch in front of the door
                px, py = half + 40, -(T / 2 + 52)
                for x in (-px, px):
                    tree_pillar(pc, x, py, spring + 40, R=9.0, strands=4)
                grown_arch(pc, -px, px, spring + 40, rise_k=1.25, y=py, R=7.0, inner=False)
        pc.pop()
    if sculpt:
        zo = pc.M.translation.z
        sculpt_fuse(pc, ranges, zo, zo + (H if periodic else H + 400.0))


def hull_ring(pc, loop, H, openings, T, skip=None, n=16):
    """Collision for a round wall: one hull per sector, left open where there is a doorway."""
    for i in range(n):
        s0, s1 = loop.L * i / n, loop.L * (i + 1) / n
        sm = (s0 + s1) / 2
        blocked = False
        for o in openings:
            if o["sill"] <= 0 and loop.dist(sm, o["s"]) < o["half"] + (s1 - s0) / 2:
                blocked = True
        if blocked:
            continue
        pts = []
        for s in (s0, s1):
            p, nn = loop.pn(s)
            for off in (-T / 2, T / 2):
                for z in (0, H):
                    pts.append((p[0] + nn[0] * off, p[1] + nn[1] * off, z))
        pc.hull_pts(pts)


def drum_roots(pc, R, H, count=3, phase=0.4, thick=12.0, leaves=True, rev=1):
    """Bark roots spiralling up the outside of a drum. Each end meets the next level's start."""
    rng = pc.rng
    for k in range(count):
        pts, rad = [], []
        n = 22
        for i in range(n + 1):
            t = i / n
            a = phase + rev * (k * TAU / count + (TAU / count) * t)
            r = R + 5 + thick * 0.3 + 4 * math.sin(t * 9 + k) + thick * 0.25 * math.sin(math.pi * t)
            pts.append((r * math.cos(a), r * math.sin(a), H * t))
            rad.append(thick * 0.55 + thick * 0.28 * math.sin(math.pi * t) + 1.2 * math.sin(t * 17 + k))
        rad[0] = rad[-1] = thick * 0.55
        tube(pc, pts, rad, seg=9)
        if leaves:
            for tt in (0.22, 0.55, 0.82):
                i = int(tt * n)
                p = Vector(pts[i])
                out = Vector((p.x, p.y, 0)).normalized()
                tw = Vector((-out.y, out.x, 0.2))
                tip = p + out * rng.uniform(40, 70) + Vector((0, 0, rng.uniform(-6, 24)))
                tube(pc, [p, p + out * 24 + tw * 8, tip], [thick * 0.3, thick * 0.22, thick * 0.1], seg=6)
                leaf_cluster(pc, tip, out * 0.8 + Vector((0, 0, 0.55)), count=16, size=24)


# ---------------------------------------------------------------- stone relief for flat walls (straight pieces)
def stone_relief(pc, x0, x1, z0, z1, y_face, direction, holes=(), res=11.0, depth=14.0, proud=5.0, margin=6.0, fine=True):
    rng = pc.rng
    z = z0
    for r, h in enumerate(course_heights(rng, z0, z1)):
        za, zb = z, z + h
        z = zb
        x = x0
        first = r % 2 == 1
        while x < x1 - 0.5:
            width = rng.uniform(46, 84) * (0.55 if first else 1.0)
            first = False
            xe = min(x + width, x1)
            if x1 - xe < 30:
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
                cy = y_face + direction * (proud - depth / 2 + rng.uniform(-0.6, 0.4))
                if fine:
                    block(pc, WALL, ((a + b) / 2, cy, (bz0 + bz1) / 2), (b - a, depth, bz1 - bz0), bevel=2.6, lump=0.6,
                          res=res, wonky=0.5, chips=1.4)
                else:
                    block(pc, WALL, ((a + b) / 2, cy, (bz0 + bz1) / 2), (b - a, depth, bz1 - bz0), bevel=2.0, lump=0.4, res=70)
            x = xe


def corbel(pc, x, y0, y1, z, drop=26.0, w=14.0):
    pts = [(x - w / 2, z), (x + w / 2, z), (x + w * 0.3, z - drop * 0.6), (x, z - drop), (x - w * 0.3, z - drop * 0.6)]
    poly_extrude(pc, pts, y0, y1, WALL)


# ---------------------------------------------------------------- straight wall pieces (marble, lancets, vines)
def wall_body(pc, W, H, T, kind="plain", res_out=11.0):
    hole = None
    sill = 110
    rng = pc.rng
    if kind == "window":
        hole = opening_outline(W / 2, 30, 190, sill, 1.8)
        box(pc, (0, -T / 2, 0), (W, T / 2, sill), WALL)
        poly_extrude(pc, [(0, sill)] + hole + [(W, sill), (W, H - 1), (0, H - 1)], -T / 2, T / 2, WALL)
    elif kind in ("door", "gate"):
        half, spring, rk = (55, 175, 1.5) if kind == "door" else (100, 170, 1.2)
        hole = opening_outline(W / 2, half, spring, 0, rk)
        poly_extrude(pc, [(0, 0)] + hole + [(W, 0), (W, H - 1), (0, H - 1)], -T / 2, T / 2, WALL)
    else:
        box(pc, (0, -T / 2, 0), (W, T / 2, H - 1), WALL)
    holes = [hole] if hole else []
    z_hi = H - 74
    stone_relief(pc, 0, W, 24, z_hi, -T / 2, -1, holes, res=res_out)
    stone_relief(pc, 0, W, 24, H - 24, T / 2, 1, holes, fine=False)
    x = 0.0
    while x < W - 0.5:
        xe = min(W, x + rng.uniform(46, 80))
        if W - xe < 30:
            xe = W
        a = x + (1.0 if x > 0 else 0.6)
        b = xe - (1.0 if xe < W else 0.6)
        block(pc, WALL, ((a + b) / 2, 0, 12), (b - a, T + 9, 24), bevel=3.4, lump=0.7, res=res_out + 4, wonky=0.4, chips=1.5)
        x = xe
    for zc, dd, hh in ((H - 14, T + 16, 14), (H - 28, T + 8, 13)):
        hx = 0.0
        while hx < W - 0.5:
            xe = min(W, hx + rng.uniform(80, 130))
            if W - xe < 50:
                xe = W
            block(pc, WALL, ((hx + xe) / 2, 0, zc), (xe - hx - 1.2, dd, hh - 1.2), bevel=2.6, lump=0.5, res=res_out + 6, wonky=0.3, chips=1.0)
            hx = xe
    k = 11.0
    while k < W:  # carved leaf frieze
        if not (hole and (inside(hole, (k, H - 56)) or dist_poly(hole, (k, H - 56)) < 22)):
            poly_extrude(pc, [(k + x_, H - 72 + z) for x_, z in leaf_poly(15, 38)], -T / 2 - 3.5, -T / 2 + 0.5, WALL)
        k += 21.0
    if hole:
        voussoirs(pc, hole, T + 9, ring=15, res=24)
    if kind == "window":
        block(pc, WALL, (W / 2, 0, sill - 6), (96, T + 14, 14), bevel=3.0, lump=0.5, res=14, wonky=0.4, chips=1.2)
        top = arch_top(0, 30, 190, 1.8)
        block(pc, METAL, (W / 2, 0, (sill + top - 20) / 2), (3.5, 5, top - 20 - sill), bevel=1.0, lump=0.1, res=60)
        poly_extrude(pc, [(W / 2 + x_, top - 62 + z) for x_, z in leaf_poly(20, 44)], -2, 2, METAL)
        pc.hull_box(0, W, -T / 2, T / 2, 0, sill)
        pc.hull_box(0, W / 2 - 30, -T / 2, T / 2, sill, H)
        pc.hull_box(W / 2 + 30, W, -T / 2, T / 2, sill, H)
        pc.hull_box(W / 2 - 30, W / 2 + 30, -T / 2, T / 2, 300, H)
    elif kind == "door":
        half = 55
        leaf_pts = [(W / 2 - half, 0)] + hole[1:-1] + [(W / 2 + half, 0)]
        poly_extrude(pc, leaf_pts, -3.5, 3.5, TIM)
        for kx in range(-4, 5):
            block(pc, TIM, (W / 2 + kx * half / 4.6, -4.8, 100), (2.2, 2.0, 160), bevel=0.6, lump=0.2, res=60)
        for zz in (45, 105, 165):
            block(pc, METAL, (W / 2, -5.4, zz), (2 * half - 4, 2.2, 8), bevel=1.0, lump=0.2, res=40)
        pc.hull_box(0, W / 2 - half, -T / 2, T / 2, 0, H)
        pc.hull_box(W / 2 + half, W, -T / 2, T / 2, 0, H)
        pc.hull_box(W / 2 - half, W / 2 + half, -T / 2, T / 2, 330, H)
    elif kind == "gate":
        for xx in range(-90, 100, 36):
            block(pc, METAL, (W / 2 + xx, 0, 100), (5, 5, 200), bevel=1.2, lump=0.2, res=40)
        for zz in (40, 110, 180):
            block(pc, METAL, (W / 2, 0, zz), (196, 5, 6), bevel=1.2, lump=0.2, res=40)
        pc.hull_box(0, W / 2 - 100, -T / 2, T / 2, 0, H)
        pc.hull_box(W / 2 + 100, W, -T / 2, T / 2, 0, H)
        pc.hull_box(W / 2 - 100, W / 2 + 100, -T / 2, T / 2, 340, H)
    else:
        pc.hull_box(0, W, -T / 2, T / 2, 0, H)
    if kind in ("plain", "window"):  # a vine woven across the wall, ends meet the next piece at the same height
        pts, rad = [], []
        for i in range(21):
            t = i / 20
            pts.append((W * t, -T / 2 - 8 + 3 * math.sin(t * 14), 105 + 44 * math.sin(TAU * t * 1.0) * math.sin(math.pi * t) ** 0.6 * 0.9))
            rad.append(5.2 + 1.6 * math.sin(math.pi * t) + 0.6 * math.sin(t * 23))
        rad[0] = rad[-1] = 5.2
        tube(pc, pts, rad, seg=7)
        for tt in (0.25, 0.5, 0.75):
            p = Vector(pts[int(tt * 20)])
            leaf_cluster(pc, p, Vector((rng.uniform(-0.3, 0.3), -1, rng.uniform(0.1, 0.8))), count=8, size=16)


def make_wall(name, kind, W=G, H=G, T=60):
    pc = Piece(name)
    wall_body(pc, W, H, T, kind)
    return pc.finish("Walls")


def make_corner_pier(name="SM_Elf_Wall_Pier"):
    """A slender round marble pier ringed with moulding and topped with a leaf bud."""
    pc = Piece(name)
    prof = [(0.1, 0), (38, 0), (38, 14), (30, 22), (26, 34), (22, 60), (21, 200), (22, 330), (26, 346), (31, 356), (33, 366), (27, 372), (25, 380), (0.1, 380)]
    lathe(pc, prof, 28, WALL, flute=(10, 0.08), twist=0.006)
    lathe(pc, [(0.1, 372), (27, 372), (20, 384), (12, 404), (16, 420), (9, 440), (3, 456), (0.1, 468)], 16, WALL)
    for k in range(10):
        a = TAU * k / 10
        pc.push(Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((22, 0, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z"))
        poly_extrude(pc, [(x, 322 + z) for x, z in leaf_poly(13, 52)], -2.5, 2.5, WALL)
        pc.pop()
    pc.hull_box(-38, 38, -38, 38, 0, G)
    return pc.finish("Walls")


# ---------------------------------------------------------------- columns
def column_profile(H):
    return [(0.1, 0), (28, 0), (28, 10), (23, 16), (21, 24), (18, 40), (17, H * 0.5), (15.5, H - 60), (18, H - 48), (20, H - 36), (24, H - 28), (26, H - 16), (30, H - 11), (30, H), (0.1, H)]


def column(pc, cx, cy, H):
    lathe(pc, column_profile(H), 28, WALL, cx=cx, cy=cy, flute=(9, 0.08), twist=0.0045)
    for k in range(9):  # carved leaf petals under the capital
        a = TAU * k / 9
        pc.push(Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((19.5, 0, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z"))
        poly_extrude(pc, [(x, H - 62 + z) for x, z in leaf_poly(14, 50)], -2.5, 2.5, WALL)
        pc.pop()


def make_column(name="SM_Elf_Column"):
    pc = Piece(name)
    column(pc, 0, 0, G)
    pc.hull_box(-28, 28, -28, 28, 0, G)
    return pc.finish("Walls")


def make_colonnade(name="SM_Elf_Colonnade_Arch"):
    pc = Piece(name)
    for cx in (30, G - 30):
        column(pc, cx, 0, 250)
    arch = opening_outline(G / 2, 150, 150, 250, 0.75)
    poly_extrude(pc, [(0, 250)] + arch[1:-1] + [(G, 250), (G, G - 1), (0, G - 1)], -22, 22, WALL)
    voussoirs(pc, arch[1:-1], 56, ring=16, res=26)
    k = 14.0
    while k < G:
        poly_extrude(pc, [(k + x_, 338 + z) for x_, z in leaf_poly(14, 40)], -26, -21, WALL)
        k += 24.0
    for zc, dd, hh in ((G - 14, 62, 14), (G - 28, 56, 13)):
        block(pc, WALL, (G / 2, 0, zc), (G - 1.2, dd, hh - 1.2), bevel=2.6, lump=0.5, res=40, wonky=0.3, chips=1.0)
    pts, rad = [], []
    for i in range(19):
        t = i / 18
        pts.append((G * t, -30, 262 + 22 * math.sin(TAU * t * 1.5) * math.sin(math.pi * t) ** 0.5))
        rad.append(5.0 + 1.2 * math.sin(math.pi * t))
    rad[0] = rad[-1] = 5.0
    tube(pc, pts, rad, seg=7)
    leaf_cluster(pc, pts[7], Vector((0, -1, 0.5)), count=8, size=15)
    leaf_cluster(pc, pts[13], Vector((0, -1, 0.5)), count=8, size=15)
    pc.hull_box(0, 60, -30, 30, 0, 250)
    pc.hull_box(G - 60, G, -30, 30, 0, 250)
    pc.hull_box(0, G, -22, 22, 250, G)
    return pc.finish("Walls")


# ---------------------------------------------------------------- rampart walk
def leaf_merlon_polys(W, n=4, h=70):
    out = []
    pitch = W / n
    for i in range(n):
        c = (i + 0.5) * pitch
        w = pitch * 0.34
        out.append([(c - w, 0), (c + w, 0), (c + w * 0.95, h * 0.5), (c + w * 0.4, h * 0.8), (c, h), (c - w * 0.4, h * 0.8), (c - w * 0.95, h * 0.5)])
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
            block(pc, WALL, ((x + xe) / 2, (y + yy) / 2, 12), (xe - x - 1.4, yy - y - 1.4, 16), bevel=2.2, lump=0.4, res=26, wonky=0.3, chips=1.0)
            x = xe
        y = yy
    for x in (30, 130, 230, 330):
        poly_extrude(pc, [(x - 8, 0), (x + 8, 0), (x + 6, -26), (x, -34), (x - 6, -26)], 90, 150, WALL)
    for pts in leaf_merlon_polys(G, 4, 80):
        poly_extrude(pc, [(x_, z + 34) for x_, z in pts], -30, -10, WALL)
    block(pc, WALL, (G / 2, -20, 31), (G - 1.2, 20, 14), bevel=2.6, lump=0.4, res=40, chips=1.0)
    stone_relief(pc, 0, G, 22, 54, -30, -1, (), res=14, proud=4.0)
    box(pc, (0, 140, 22), (G, 150, 62), WALL)
    stone_relief(pc, 0, G, 22, 62, 150, 1, (), fine=False, proud=4.0)
    pc.hull_box(0, G, -30, 150, 0, 22)
    pc.hull_box(0, G, -30, -10, 22, 114)
    return pc.finish("Walls")


# ---------------------------------------------------------------- domes (leaf-tiled petal roofs)
def dome_surface(a, b, z0, H, flick, power, bulge, lobes=(0, 0.0)):
    def P(th, s):
        rho = (1 - s) ** power * (1 + bulge * math.sin(math.pi * s))
        if lobes[0]:  # petal lobes round the eave, fading toward the tip
            rho *= 1 + lobes[1] * math.cos(lobes[0] * th) * (1 - s) ** 0.6
        z = z0 + H * s ** 1.12 + flick * max(0.0, 1 - s / 0.11) ** 2
        return Vector((a * rho * math.cos(th), b * rho * math.sin(th), z))
    return P


def dome_solid(pc, P, thick, K=96, M=34):
    top = [[pc.v(P(TAU * i / K, (j / M))) for j in range(M + 1)] for i in range(K)]
    bot = [[pc.v(P(TAU * i / K, (j / M)) - Vector((0, 0, thick))) for j in range(M + 1)] for i in range(K)]
    bm = pc.bm

    def F(vs):
        try:
            f = bm.faces.new(vs)
            f.material_index = ROOF
        except ValueError:
            pass

    for i in range(K):
        i2 = (i + 1) % K
        for j in range(M):
            F((top[i][j], top[i2][j], top[i2][j + 1], top[i][j + 1]))
            F((bot[i][j + 1], bot[i2][j + 1], bot[i2][j], bot[i][j]))
        F((top[i][0], bot[i][0], bot[i2][0], top[i2][0]))
    pc.fix_since_mark()


def dome_tiles(pc, P, a, b, row=20.0, cols=27.0):
    rng = pc.rng
    N = 240
    prof = [P(0.0, j / N) for j in range(N + 1)]
    cum = [0.0]
    for j in range(N):
        cum.append(cum[-1] + math.hypot(prof[j + 1].x - prof[j].x, prof[j + 1].z - prof[j].z))
    u = 8.0
    r = 0
    while u < cum[-1] - 14:
        s = bisect.bisect_left(cum, u) / N
        s = min(s, 0.995)
        rho = P(0.0, s).x / a if a else 0
        A, B = a * rho, b * rho
        C = math.pi * (3 * (A + B) - math.sqrt((3 * A + B) * (A + 3 * B)))
        count = int(C / (cols + 1.0))
        if count < 5:
            break
        width = C / count - 1.0
        for k in range(count):
            th = TAU * (k + 0.5 * (r % 2)) / count
            e = 0.01
            pt = P(th, s)
            tth = (P(th + e, s) - P(th - e, s)).normalized()
            ts = P(th, min(s + 0.004, 1.0)) - P(th, max(s - 0.004, 0.0))
            bxv = tth
            byv = (ts - bxv * ts.dot(bxv)).normalized()
            bzv = bxv.cross(byv)
            al = -0.10 + rng.uniform(-0.02, 0.02)
            by2 = byv * math.cos(al) + bzv * math.sin(al)
            bz2 = bzv * math.cos(al) - byv * math.sin(al)
            leaf_tile(pc, pt + bzv * 1.6, bxv, by2, bz2, width=min(cols * 1.05, width))
        u += row
        r += 1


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


def dome_ribs(pc, P, count, a, b):
    for k in range(count):
        th = TAU * (k + 0.5) / count
        prev = None
        for j in range(0, 13):
            s = min(0.985, j / 12)
            p = P(th, s) + Vector((0, 0, 2.2))
            if prev is not None:
                seg_block(pc, WALL, prev, p, 9, 8, bevel=2.2, lump=0.4, res=40, chips=0.8)
            prev = p


def dome_tails(pc, P, count):
    for k in range(count):
        th = TAU * (k + 0.5) / count
        p0 = P(th, 0.02)
        rot = Matrix.Rotation(th, 4, "Z")
        block(pc, WALL, (p0.x, p0.y, p0.z - 17), (40, 8, 9), bevel=1.6, lump=0.3, res=20, rotm=rot)


def finial(pc, z, r=14, tall=100):
    lathe(pc, [(0.1, z - 4), (r, z - 4), (r * 0.6, z + tall * 0.24), (r * 0.3, z + tall * 0.64), (0.1, z + tall)], 12, METAL)


def make_dome_roof(name, a, b, kind, z0=G):
    pc = Piece(name)
    over = 62
    A, B = a + over, b + over
    roof_body(pc, A, B, z0, kind)
    rng = pc.rng
    P = roof_shape(A, B, z0, kind)
    for _ in range(40 if A < 520 else 60):  # moss and small plants creeping over the slates
        th, sv = rng.uniform(0, TAU), rng.uniform(0.05, 0.75)
        q = P(th, sv)
        leaf_cluster(pc, q + Vector((0, 0, 3)), Vector((math.cos(th) * 0.5, math.sin(th) * 0.5, 1)), count=6, size=11, spread=1.4)
    top = P(0, 0.995).z
    finial(pc, top - 6, 16, 220)
    pc.hull_box(-A, A, -B, B, z0, z0 + 30)
    return pc.finish("Roofs")


def roof_shape(A, B, z0, kind):
    """Elegant elf roofs. swept: a slender bell spire with up-curled eaves. lotus: an ogee petal spire (swelling, then
    drawn to a needle) with eight petal lobes round the eave."""
    hk = max(1.0, (max(A, B) / 462.0) ** 0.8)
    if kind == "swept":
        return dome_surface(A, B, z0, 820 * hk, 58, 2.15, 0.0)
    return dome_surface(A, B, z0, 980 * hk, 46, 1.9, 0.34, lobes=(8, 0.07))


def roof_body(pc, A, B, z0, kind):
    P = roof_shape(A, B, z0, kind)
    dome_solid(pc, P, 12)
    dome_tiles(pc, P, A, B)
    dome_ribs(pc, P, 8 if A < 520 else 12, A, B)
    dome_tails(pc, P, 44 if A < 520 else 58)
    return P


def make_canopy(name, a, b, z0=G):
    """A living roof: branches arch from the middle over the house, thick with leaves."""
    pc = Piece(name)
    rng = pc.rng
    A, B = a + 60, b + 60
    N = 16
    for k in range(N):
        ang = TAU * (k + rng.uniform(-0.15, 0.15)) / N
        ca, sa = math.cos(ang), math.sin(ang)
        pts, rad = [], []
        for i in range(16):
            t = i / 15
            pts.append(((24 + (A - 24) * t) * ca, (24 + (B - 24) * t) * sa, z0 + 12 + 220 * (1 - t ** 2.2) ** 0.8 * (1 - 0.1 * math.sin(k))))
            rad.append(30 * (1 - t) ** 0.7 + 6.0)
        tube(pc, pts, rad, seg=8)
        for i in range(3, 15, 2):
            q = Vector(pts[i])
            out = Vector((ca, sa, 0.35))
            leaf_cluster(pc, q + Vector((0, 0, 8)), out, count=15, size=30, spread=1.3)
    for _ in range(26):  # dense leaf mass between the branches
        ang, t = rng.uniform(0, TAU), rng.uniform(0.0, 0.95)
        q = Vector((A * t * math.cos(ang), B * t * math.sin(ang), z0 + 22 + 215 * (1 - t ** 2.2) ** 0.8))
        leaf_cluster(pc, q, Vector((math.cos(ang) * 0.4, math.sin(ang) * 0.4, 1)), count=16, size=34, spread=1.4)
    lathe(pc, [(0.1, z0 + 180), (34, z0 + 180), (30, z0 + 200), (0.1, z0 + 250)], 14, TIM)
    pc.hull_box(-A, A, -B, B, z0, z0 + 30)
    return pc.finish("Roofs")


def make_terrace_roof(name, a, b, z0=G):
    """An open marble terrace: leaf-edged parapet and a living trellis of branches with leaves."""
    pc = Piece(name)
    rng = pc.rng
    loop = Loop(a + 12, b + 12)
    N = int(loop.L / 11.0)
    for i in range(N):
        wedge(pc, loop, loop.L * i / N, loop.L * (i + 1) / N, z0, z0 + 20, -14, 14, WALL)
    n = max(10, round(loop.L / 62))
    for k in range(n):
        sm = loop.L * (k + 0.5) / n
        p, nn = loop.pn(sm)
        Rm = Matrix.Rotation(math.atan2(nn[1], nn[0]) + math.pi / 2, 4, "Z")
        w = loop.L / n
        block(pc, WALL, (p[0], p[1], z0 + 36), (w - 1.6, 22, 32), bevel=3.0, lump=0.5, res=14, rotm=Rm, wonky=0.4, chips=1.2)
        pc.push(frame_matrix(p[0], p[1], nn[0], nn[1]))
        poly_extrude(pc, [(x_, z0 + 52 + z) for x_, z in leaf_poly(w * 0.6, 48)], -7, 7, WALL)
        pc.pop()
    rim = 0.86
    for k in range(9):  # branches arch over the terrace from the rim to a crown
        th = TAU * (k + rng.uniform(-0.2, 0.2)) / 9
        pts, rad = [], []
        for i in range(15):
            t = i / 14
            rr = rim * (1 - t) ** 0.9
            pts.append(((a - 10) * rr * math.cos(th + 0.6 * t), (b - 10) * rr * math.sin(th + 0.6 * t), z0 + 30 + 190 * math.sin(math.pi * t * 0.5) ** 1.1))
            rad.append(7.0 * (1 - 0.6 * t) + 1.0)
        tube(pc, pts, rad, seg=7)
        for tt in (4, 7, 10, 13):
            p = Vector(pts[tt])
            leaf_cluster(pc, p, Vector((math.cos(th), math.sin(th), 0.5)), count=9, size=17)
    pc.hull_box(-a - 20, a + 20, -b - 20, b + 20, z0, z0 + 22)
    return pc.finish("Roofs")


# ---------------------------------------------------------------- towers (marble drums, 400 across, stacking every 400)
def tower_openings(kind, loop):
    L = loop.L
    lancet = dict(half=28, spring=195, rk=1.9, sill=120)
    if kind == "base":
        return [dict(s=loop.s_of(-90), half=56, spring=175, rk=1.5, sill=0)] + [dict(lancet, s=loop.s_of(d)) for d in (-25, 40, 140, 215)]
    if kind == "mid":
        return [dict(lancet, s=loop.s_of(d)) for d in (-95, -22, 52, 128, 200)]
    return []


def make_tower(name, kind):
    pc = Piece(name)
    R, T, H = 200.0, 36.0, G
    loop = Loop(R, R, 720)
    openings = tower_openings(kind, loop)
    grown_wall(pc, loop, H, T, openings, core_mat=WALL, periodic=True, planters=(kind != "base"))
    drum_roots(pc, R + T / 2 + 4, H, count=2, phase=0.5, thick=20.0, leaves=(kind != "base"))
    if kind in ("base", "mid"):
        rr = (R - T / 2) - 4
        lathe(pc, [(0.1, H - 24), (rr, H - 24), (rr, H - 12), (0.1, H - 12)], 40, WALL)
    if kind == "base":  # buttress roots spreading over the ground
        rng = pc.rng
        for k in range(7):
            a = TAU * (k + rng.uniform(-0.25, 0.25)) / 7
            if abs((a + math.pi / 2 + math.pi) % TAU - math.pi) < 0.75:  # keep the doorway clear
                continue
            pts, rad = [], []
            for i in range(14):
                t = i / 13
                r = R + 4 + 90 * t ** 0.9
                aa = a + 0.18 * math.sin(t * 5 + k)
                pts.append((r * math.cos(aa), r * math.sin(aa), 78 * (1 - t) ** 1.9 - 8 * t))
                rad.append(20 * (1 - t) ** 0.8 + 4.0)
            tube(pc, pts, rad, seg=8)
    hull_ring(pc, loop, H, openings, T)
    return pc.finish("Towers")



# ---------------------------------------------------------------- braids: twisted living-wood pillars and arches
def braid(pc, pts, R, n=4, turns=1.5, sr=7.0, rfn=None, mat=TIM, core=True, phase=0.0, seg=8):
    """n strands twisted round a centre line (dense list of points). rfn(u) scales the twist radius along it."""
    P = [Vector(p) for p in pts]
    m = len(P)
    cum = [0.0]
    for i in range(1, m):
        cum.append(cum[-1] + (P[i] - P[i - 1]).length)
    Lt = max(cum[-1], 1e-6)
    t0 = (P[1] - P[0]).normalized()
    ref = Vector((1, 0, 0)) if abs(t0.x) < 0.9 else Vector((0, 1, 0))
    nrm = (ref - t0 * ref.dot(t0)).normalized()
    frames = []
    for i in range(m):
        t = (P[min(i + 1, m - 1)] - P[max(i - 1, 0)]).normalized()
        nrm = (nrm - t * nrm.dot(t)).normalized()
        frames.append((nrm.copy(), t.cross(nrm)))
    for k in range(n):
        sp, rr = [], []
        for i in range(m):
            u = cum[i] / Lt
            a = phase + TAU * k / n + TAU * turns * u
            sc = rfn(u) if rfn else 1.0
            nn, bb = frames[i]
            sp.append(P[i] + (nn * math.cos(a) + bb * math.sin(a)) * R * sc)
            rr.append(sr * (0.75 + 0.25 * sc) * (1 + 0.12 * math.sin(u * 23 + k)))
        tube(pc, sp, rr, seg=seg, mat=mat, wobble=0.12)
    if core:
        tube(pc, P, [R * 0.8 * (rfn(cum[i] / Lt) if rfn else 1.0) for i in range(m)], seg=10, mat=mat, wobble=0.05)


def line_pts(a, b, n=30):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / n) for i in range(n + 1)]


def arch_pts(x0, x1, z, rise_k=1.0, y=0.0, n=16):
    """Pointed arch centre line from (x0, z) to (x1, z), in the plane y."""
    half = (x1 - x0) / 2
    return [Vector((x, y, zz)) for x, zz in pointed_arch((x0 + x1) / 2, z, half, rise_k, n)]


def tree_pillar(pc, x, y, H, R=14.0, roots=True, strands=5, turns=1.3):
    def rf(u):
        return 1.0 + 1.1 * max(0.0, 1 - u / 0.12) ** 2 + 0.35 * max(0.0, (u - 0.9) / 0.1) ** 2
    braid(pc, line_pts((x, y, 0), (x, y, H), 40), R, n=strands, turns=turns, sr=R * 0.48, rfn=rf, phase=pc.rng.uniform(0, TAU))
    if roots:
        for k in range(5):
            a = TAU * (k + pc.rng.uniform(-0.2, 0.2)) / 5
            pts, rad = [], []
            for i in range(10):
                t = i / 9
                r = R * 1.6 + R * 4.5 * t
                pts.append((x + r * math.cos(a + 0.2 * t), y + r * math.sin(a + 0.2 * t), R * 3.2 * (1 - t) ** 1.6 + 2))
                rad.append(R * 0.6 * (1 - t) ** 0.8 + 2.0)
            tube(pc, pts, rad, seg=7)


def grown_arch(pc, x0, x1, z, rise_k=1.05, y=0.0, R=9.0, inner=True, curl=True, leaves=True):
    """A pointed arch of twisted strands springing at height z, with an inner tracery arch, an eye and a curling finial."""
    rng = pc.rng
    pts = arch_pts(x0, x1, z, rise_k, y, n=18)
    braid(pc, pts, R, n=3, turns=4.0, sr=R * 0.6, phase=rng.uniform(0, TAU))
    apex = max(pts, key=lambda p: p.z)
    half = (x1 - x0) / 2
    if inner and half > 120:  # two inner sub-arches and an eye, like stone tracery but grown
        cx = (x0 + x1) / 2
        ins = 0.16 * half
        for a0, a1 in ((x0 + ins, cx), (cx, x1 - ins)):
            tube(pc, arch_pts(a0, a1, z + 0.12 * half, rise_k, y, n=10), [R * 0.4] * 21, seg=7, wobble=0.1)
        sub_top = z + 0.12 * half + rise_k * (cx - x0 - ins) * math.sqrt(3) / 2 * 1.0
        ez = (sub_top + apex.z) / 2
        er = max(10.0, (apex.z - sub_top) / 2 - R * 1.6)
        tube(pc, [(cx + er * math.cos(TAU * i / 20), y, ez + er * math.sin(TAU * i / 20)) for i in range(21)], [R * 0.4] * 21, seg=7, wobble=0.1)
        tube(pc, [(cx, y, z + 0.12 * half), (cx, y, z - 0.1 * half)], [R * 0.45, R * 0.2], seg=7)  # hanging drop
    if curl:  # strands run on past the apex and curl back like a finial
        for side in (-1, 1):
            c = [apex, apex + Vector((side * 6, 0, 30)), apex + Vector((side * 24, 0, 62)), apex + Vector((side * 44, 0, 58)),
                 apex + Vector((side * 48, 0, 40)), apex + Vector((side * 38, 0, 32))]
            tube(pc, c, [R * 0.7, R * 0.6, R * 0.5, R * 0.4, R * 0.3, R * 0.2], seg=7, wobble=0.1)
    if leaves:
        for u in (0.18, 0.35, 0.65, 0.82):
            p = pts[int(u * (len(pts) - 1))]
            leaf_cluster(pc, p + Vector((0, -R, -R)), Vector((0, -0.3, -1)), count=8, size=16, spread=1.0)


def make_tree_pillar(name, H, vault=False):
    pc = Piece(name)
    tree_pillar(pc, 0, 0, H, R=16.0 if H <= G else 20.0)
    if vault:  # the top fans out into four ribs that meet the neighbouring pillars' ribs half-way (pillars every 400)
        for k in range(4):
            ang = TAU * k / 4
            d = Vector((math.cos(ang), math.sin(ang), 0))
            c = [Vector((0, 0, H - 60)) + d * 10]
            for i in range(1, 15):
                t = i / 14
                # quarter of a pointed arch: up and out to the midpoint, 180 above the pillar top
                phi = t * math.pi / 3  # equilateral pointed arch: centre 400 away, so ribs from neighbours meet in a point
                c.append(Vector((0, 0, H - 60)) + d * (400 - 400 * math.cos(phi)) + Vector((0, 0, 0.75 * 400 * math.sin(phi))))
            braid(pc, c, 6.0, n=2, turns=2.0, sr=5.0, core=True, phase=k)
            leaf_cluster(pc, c[7] + Vector((0, 0, -8)), Vector((d.x * 0.4, d.y * 0.4, -1)), count=8, size=16)
    pc.hull_box(-18, 18, -18, 18, 0, H)
    return pc.finish("Arches")


def make_grown_arch(name, span, rise_k):
    """Sits on top of two tree pillars (pivot on the spring line, feet at x = +-span/2)."""
    pc = Piece(name)
    grown_arch(pc, -span / 2, span / 2, 0, rise_k=rise_k, R=10.0 if span <= G else 13.0)
    return pc.finish("Arches")


def make_grown_gate(name="SM_Elf_Grown_Gate"):
    """A tall gateway: two great twisted trunks rising into a pointed arch with tracery, 800 wide."""
    pc = Piece(name)
    H = 600.0
    for x in (-320, 320):
        tree_pillar(pc, x, 0, H, R=30.0, strands=7, turns=1.1)
        pc.hull_box(x - 34, x + 34, -34, 34, 0, H)
    grown_arch(pc, -320, 320, H, rise_k=1.15, R=18.0)
    for x in (-320, 320):  # small side spires on the trunks
        braid(pc, line_pts((x, 0, H), (x, 0, H + 160), 16), 10.0, n=3, turns=1.5, sr=6.0, rfn=lambda u: 1 - 0.8 * u)
        leaf_cluster(pc, (x, 0, H + 150), (0, 0, 1), count=10, size=20)
    return pc.finish("Arches")


def make_tower_spire(name="SM_Elf_Tower_Spire"):
    """A tall slender slate needle on a tower drum, with grown ribs spiralling up to a gold finial."""
    pc = Piece(name)
    A = 200 + 46
    P = dome_surface(A, A, 0, 1000, 52, 2.1, 0.0)
    dome_solid(pc, P, 12, K=72, M=30)
    dome_tiles(pc, P, A, A)
    for k in range(4):
        c = []
        for i in range(30):
            sv = 0.02 + 0.95 * i / 29
            c.append(P(TAU * k / 4 + 1.6 * sv, sv) + Vector((0, 0, 6)))
        tube(pc, c, [8 - 6 * i / 29 for i in range(30)], seg=7)
        for sv_i in (8, 16, 23):
            leaf_cluster(pc, c[sv_i], Vector((math.cos(TAU * k / 4), math.sin(TAU * k / 4), 0.8)), count=6, size=14)
    finial(pc, P(0, 0.995).z - 6, 12, 150)
    pc.hull_box(-200, 200, -200, 200, 0, 30)
    return pc.finish("Towers")



# ---------------------------------------------------------------- v7: balconies, railings, walkways, straight grown walls
class Line:
    """A straight wall plan with the same interface as Loop. side=-1: outside faces -y; side=+1: the back face."""

    def __init__(self, W, side=-1):
        self.W, self.side, self.L = W, side, W

    def pn(self, s):
        if self.side < 0:
            return (s - self.W / 2, 0.0), (0.0, -1.0)
        return (self.W / 2 - s, 0.0), (0.0, 1.0)

    def dist(self, s0, s1):
        return abs(s0 - s1)

    def s_of(self, frac):
        return self.W * frac


def arch_between(p0, p1, z, rk=1.0, n=8):
    p0, p1 = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0))
    d = p1 - p0
    half = d.length / 2
    dn = d.normalized()
    return [p0 + dn * (u + half) + Vector((0, 0, zz)) for u, zz in pointed_arch(0, z, half, rk, n)]


def railing(pc, path, h=100.0, post_gap=90.0, z0=0.0):
    """Grown railing along a list of (x, y): twisted posts with leaf buds, a braided top rail and pointed-arch balusters."""
    rng = pc.rng
    pts = []
    for a, b in zip(path, path[1:]):
        a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
        n = max(1, round((b - a).length / post_gap))
        for i in range(n):
            pts.append(a.lerp(b, i / n))
    pts.append(Vector((path[-1][0], path[-1][1], 0)))
    for p in pts:
        braid(pc, line_pts((p.x, p.y, z0), (p.x, p.y, z0 + h + 6), 10), 3.2, n=3, turns=1.0, sr=2.6, phase=rng.uniform(0, TAU))
        leaf_cluster(pc, (p.x, p.y, z0 + h + 8), (0, 0, 1), count=3, size=10)
    dense = []
    for a, b in zip(pts, pts[1:]):
        for i in range(6):
            dense.append(a.lerp(b, i / 6) + Vector((0, 0, z0 + h)))
    dense.append(pts[-1] + Vector((0, 0, z0 + h)))
    braid(pc, dense, 3.0, n=2, turns=len(pts) * 1.5, sr=3.0, phase=0.3)
    tube(pc, [p + Vector((0, 0, z0 + 14)) for p in pts], [2.6] * len(pts), seg=6, wobble=0.1)
    for a, b in zip(pts, pts[1:]):
        if (b - a).length > 20:
            tube(pc, arch_between(a, b, z0 + 14 + 40, 1.0, 6), [2.0] * 13, seg=6, wobble=0.1)
            tube(pc, [(a + b) / 2 + Vector((0, 0, z0 + 14)), (a + b) / 2 + Vector((0, 0, z0 + 14 + 40 + (b - a).length * 0.75))], [1.8, 1.4], seg=6)


def plank_deck(pc, x0, x1, ymin_fn, ymax_fn, z=0.0, w=18.0, thick=9.0):
    """Planks running in y, laid across x; ymin_fn/ymax_fn give the deck edge at each plank's x."""
    rng = pc.rng
    x = x0
    while x < x1 - 2:
        xa, xb = x, min(x1, x + w)
        xc = (xa + xb) / 2
        y0, y1 = ymin_fn(xc), ymax_fn(xc)
        if y1 - y0 > 4:
            block(pc, TIM, (xc, (y0 + y1) / 2, z - thick / 2 + rng.uniform(-0.4, 0.4)), (xb - xa - 1.2, y1 - y0, thick),
                  bevel=1.4, lump=0.3, res=60, chips=0.3)
        x = xb


def root_bracket(pc, y_wall, y_out, x, depth=170.0, z=0.0):
    """A braided root growing out of the wall below a deck and curving up to hold its front edge."""
    c = []
    for i in range(14):
        t = i / 13
        c.append(Vector((x, y_wall + (y_out - y_wall) * (1 - math.cos(t * math.pi / 2)), z - depth * math.cos(t * math.pi / 2) - 10)))
    braid(pc, c, 5.0, n=3, turns=1.5, sr=4.5, phase=x)
    leaf_cluster(pc, c[5] + Vector((0, -6, -6)), (0, -0.3, -1), count=6, size=14)


def make_balcony_straight(name="SM_Elf_Balcony_Grown_400", W=400.0, D=160.0):
    """Pivot: on the wall face at deck height (deck top z=0), deck sticks out toward -y."""
    pc = Piece(name)
    plank_deck(pc, -W / 2, W / 2, lambda x: -D, lambda x: 0.0)
    tube(pc, [(-W / 2, -D, -6), (W / 2, -D, -6)], [7, 7], seg=8)
    for x in (-W / 2 + 40, 0, W / 2 - 40):
        root_bracket(pc, 0.0, -D + 10, x)
    railing(pc, [(-W / 2 + 4, -4), (-W / 2 + 4, -D + 4), (W / 2 - 4, -D + 4), (W / 2 - 4, -4)])
    for x in (-W / 2 + 60, W / 2 - 60):  # planters on the deck
        box(pc, (x - 30, -D + 14, 0), (x + 30, -D + 44, 26), TIM, wood=True)
        leaf_cluster(pc, (x, -D + 29, 26), (0, 0, 1), count=10, size=16, spread=1.3)
    pc.hull_box(-W / 2, W / 2, -D, 0, -10, 0)
    pc.hull_box(-W / 2, W / 2, -D, -D + 6, 0, 106)
    return pc.finish("Balconies")


def make_balcony_round(name="SM_Elf_Balcony_Grown_Round", R=180.0):
    """A half-round bay on a flat or house wall. Pivot on the wall face at deck height."""
    pc = Piece(name)

    def ymin(x):
        return -math.sqrt(max(0.0, R * R - x * x))
    plank_deck(pc, -R, R, ymin, lambda x: 0.0)
    edge = [(R * math.cos(math.pi + math.pi * i / 16), R * math.sin(math.pi + math.pi * i / 16)) for i in range(17)]
    tube(pc, [(x, y, -6) for x, y in edge], [7] * 17, seg=8)
    for ang in (-150, -90, -30):
        a = math.radians(ang)
        c = []
        for i in range(14):
            t = i / 13
            r = (R - 10) * (1 - math.cos(t * math.pi / 2))
            c.append(Vector((r * math.cos(a), r * math.sin(a), -180 * math.cos(t * math.pi / 2) - 10)))
        braid(pc, c, 5.0, n=3, turns=1.5, sr=4.5, phase=ang)
    railing(pc, [(x * 0.97, y * 0.97) for x, y in edge], post_gap=70)
    pc.hull_box(-R, R, -R, 0, -10, 0)
    return pc.finish("Balconies")


def make_balcony_tower(name="SM_Elf_Balcony_Grown_Tower"):
    """Wraps a quarter of a tower drum (R=200, wall 36). Pivot = tower centre at deck height; faces -y."""
    pc = Piece(name)
    r_in, depth = 218.0, 150.0
    loop = Loop(r_in, r_in, 720)
    a0, a1 = 225.0, 315.0
    n = 26
    for i in range(n):  # radial planks
        s0 = loop.L * math.radians(a0 + (a1 - a0) * i / n) / TAU
        s1 = loop.L * math.radians(a0 + (a1 - a0) * (i + 1) / n) / TAU
        wedge(pc, loop, s0 + 0.6, s1 - 0.6, -9, 0, 0, depth, TIM)
    rr = r_in + depth - 6
    edge = [(rr * math.cos(math.radians(a0 + (a1 - a0) * i / 12)), rr * math.sin(math.radians(a0 + (a1 - a0) * i / 12))) for i in range(13)]
    tube(pc, [(x * (r_in + depth) / rr, y * (r_in + depth) / rr, -6) for x, y in edge], [7] * 13, seg=8)
    for ang in (240, 270, 300):
        a = math.radians(ang)
        c = []
        for i in range(14):
            t = i / 13
            r = r_in + (depth - 10) * (1 - math.cos(t * math.pi / 2))
            c.append(Vector((r * math.cos(a), r * math.sin(a), -180 * math.cos(t * math.pi / 2) - 10)))
        braid(pc, c, 5.0, n=3, turns=1.5, sr=4.5, phase=ang)
    ends = [(r_in * math.cos(math.radians(a0)), r_in * math.sin(math.radians(a0)))]
    ende = [(r_in * math.cos(math.radians(a1)), r_in * math.sin(math.radians(a1)))]
    railing(pc, ends + edge + ende, post_gap=70)
    for i in range(4):
        a = math.radians(a0 + (a1 - a0) * (i + 0.5) / 4)
        pts = [(math.cos(a) * r_in, math.sin(a) * r_in, 0), (math.cos(a) * (r_in + depth), math.sin(a) * (r_in + depth), 0)]
        pc.hull_pts([(x + dx, y + dy, z) for x, y, _ in pts for dx in (-30, 30) for dy in (-30, 30) for z in (-9, 0)])
    return pc.finish("Balconies")


def make_railing(name="SM_Elf_Railing_Grown_400"):
    pc = Piece(name)
    railing(pc, [(-200, 0), (200, 0)])
    pc.hull_box(-200, 200, -6, 6, 0, 106)
    return pc.finish("Balconies")


def make_walkway_grown(name="SM_Elf_Walkway_Grown_400", W=400.0, D=170.0):
    """A tree walkway: deck on a braided beam, railings both sides. Pivot centre of the deck top, runs along x."""
    pc = Piece(name)
    plank_deck(pc, -W / 2, W / 2, lambda x: -D / 2, lambda x: D / 2)
    for y in (-D / 2 + 10, D / 2 - 10):
        braid(pc, line_pts((-W / 2, y, -18), (W / 2, y, -18), 30), 7.0, n=3, turns=3.0, sr=6.0, phase=y)
    for x in (-W / 2 + 30, W / 2 - 30):  # cross braces hanging under
        tube(pc, arch_between((x, -D / 2), (x, D / 2), -18, 0.25, 6), [6] * 13, seg=7)
    railing(pc, [(-W / 2, -D / 2 + 4), (W / 2, -D / 2 + 4)])
    railing(pc, [(-W / 2, D / 2 - 4), (W / 2, D / 2 - 4)])
    pc.hull_box(-W / 2, W / 2, -D / 2, D / 2, -10, 0)
    return pc.finish("Bridges")


def make_bridge_grown(name="SM_Elf_Bridge_Grown_800", W=800.0, D=200.0):
    """An arched grown bridge: two braided arches carry a gently humped deck. Pivot at the deck ends' top."""
    pc = Piece(name)
    hump = 50.0

    def dz(x):
        return hump * math.sin(math.pi * (x + W / 2) / W)
    rng = pc.rng
    x = -W / 2
    while x < W / 2 - 2:
        xb = min(W / 2, x + 18)
        xc = (x + xb) / 2
        block(pc, TIM, (xc, 0, dz(xc) - 4.5), (xb - x - 1.2, D, 9), bevel=1.4, lump=0.3, res=60, chips=0.3)
        x = xb
    for y in (-D / 2 + 14, D / 2 - 14):
        braid(pc, arch_pts(-W / 2, W / 2, -170, 0.28, y, n=20), 11.0, n=3, turns=6.0, sr=8.0, phase=y)
        for xx in (-280, -160, 160, 280):  # struts between arch and deck
            za = -170 + 0.28 * math.sqrt(max(0.0, (W) ** 2 - (abs(xx) + W / 2) ** 2))
            tube(pc, [(xx, y, za), (xx, y, dz(xx) - 9)], [4.5, 4.0], seg=7)
        path = [(xx, y * 0.94) for xx in range(-400, 401, 40)]
        rail_pts = []
        for xx, yy in path:
            rail_pts.append((xx, yy))
        for xx, yy in path[::2]:
            z0 = dz(xx)
            braid(pc, line_pts((xx, yy, z0), (xx, yy, z0 + 104), 10), 3.0, n=3, turns=1.0, sr=2.5, phase=xx)
        braid(pc, [Vector((xx, yy, dz(xx) + 100)) for xx, yy in path], 3.0, n=2, turns=14, sr=3.0)
        tube(pc, [(xx, yy, dz(xx) + 14) for xx, yy in path], [2.4] * len(path), seg=6)
        for i in range(0, len(path) - 2, 2):
            a, b = path[i], path[i + 2]
            ar = arch_between(a, b, 0, 1.0, 6)
            mid = (dz(a[0]) + dz(b[0])) / 2
            tube(pc, [p + Vector((0, 0, mid + 14)) for p in ar], [1.9] * len(ar), seg=6)
    for x0 in (-W / 2, W / 2):  # root feet at both ends
        for k in range(3):
            y = (k - 1) * D / 3
            sgn = 1 if x0 < 0 else -1
            tube(pc, [(x0 + sgn * 40, y, -60), (x0, y, -150), (x0 - sgn * 60, y, -200)], [16, 12, 6], seg=8)
    for i in range(8):
        xa, xb = -W / 2 + W * i / 8, -W / 2 + W * (i + 1) / 8
        pc.hull_pts([(x_, y_, dz(x_) + dzz) for x_ in (xa, xb) for y_ in (-D / 2, D / 2) for dzz in (-9, 0)])
    return pc.finish("Bridges")


def make_spiral_grown(name="SM_Elf_Stairs_Grown_Spiral"):
    """Root-shelf treads spiralling round a twisted trunk; 16 treads per 400, stacks every 400. Pivot = trunk centre."""
    pc = Piece(name)
    H, Rt, Ro = float(G), 30.0, 160.0
    braid(pc, line_pts((0, 0, 0), (0, 0, H), 40), Rt, n=6, turns=0.5, sr=13.0, phase=0.0)
    core = Loop(Rt, Rt, 360)
    n = 16
    for i in range(n):
        a = TAU * i / n
        s0, s1 = core.L * a / TAU, core.L * (a + TAU / n * 0.92) / TAU
        z = H * i / n
        wedge(pc, core, s0, s1, z - 8, z, -4, Ro - Rt, TIM)
        am = a + TAU / n * 0.46
        tube(pc, [(Rt * math.cos(am), Rt * math.sin(am), z - 50), ((Ro - 20) * math.cos(am), (Ro - 20) * math.sin(am), z - 10)], [7, 4], seg=7)
        pc.hull_pts([(r * math.cos(aa), r * math.sin(aa), zz) for r in (Rt, Ro) for aa in (a, a + TAU / n) for zz in (z - 8, z)])
    helix = [((Ro - 8) * math.cos(TAU * j / 48), (Ro - 8) * math.sin(TAU * j / 48), H * j / 48 + 96) for j in range(49)]
    braid(pc, helix, 3.0, n=2, turns=10, sr=3.0)
    for i in range(0, n, 2):
        a = TAU * (i + 0.5) / n
        z = H * i / n
        x, y = (Ro - 8) * math.cos(a), (Ro - 8) * math.sin(a)
        tube(pc, [(x, y, z), (x, y, z + 96 + H / n / 2)], [3, 2.5], seg=6)
    leaf_cluster(pc, (0, 0, H), (0, 0, 1), count=6, size=14)
    return pc.finish("Stairs")


def make_grown_wall(name, kind):
    """A straight 400 x 400 grown wall, 40 thick, strands on both faces. Pivot = bottom centre."""
    pc = Piece(name)
    W, H, T = float(G), float(G), 40.0
    front, back = Line(W, -1), Line(W, 1)
    lancet = dict(half=28, spring=195, rk=1.9, sill=120)
    if kind == "window":
        ops = [dict(lancet, s=W * 0.3), dict(lancet, s=W * 0.7)]
    elif kind == "door":
        ops = [dict(s=W / 2, half=56, spring=175, rk=1.5, sill=0)]
    else:
        ops = []
    grown_wall(pc, front, H, T, ops, core_mat=TIM, periodic=True, planters=True, portal=False)
    back_ops = [dict(o, s=W - o["s"]) for o in ops]
    grown_wall(pc, back, H, T, back_ops, core_mat=TIM, periodic=True, planters=False, portal=False, core=False, back=True)
    opn = make_open(front, ops)
    for i in range(16):
        s0, s1 = W * i / 16, W * (i + 1) / 16
        o = opn((s0 + s1) / 2)
        spans = [(0, H)] if not o else [(0, o[0]), (o[1], H)]
        for za, zb in spans:
            if zb - za > 2:
                pc.hull_box(s0 - W / 2, s1 - W / 2, -T / 2, T / 2, za, zb)
    return pc.finish("Walls")



def densify(pts, step=12.0):
    out = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
        for i in range(n):
            out.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
    out.append(pts[-1])
    return out


# ---------------------------------------------------------------- v8: gables, big gothic windows, glass, trunk platforms
def big_tracery(pc, half, sill, spring, rk, y=0.0, lights=3):
    """Gothic window tracery in pale stone: mullions, lancet heads, a rose of small eyes, transoms and diamond lattice."""
    w = half / lights
    cxs = [-half + w * (2 * i + 1) for i in range(lights)]
    for i in range(1, lights):
        x = -half + 2 * w * i
        tube(pc, [(x, y, sill), (x, y, spring)], [3.2, 3.2], seg=7, mat=WALL, wobble=0.0)
    for cx in cxs:
        tube(pc, [(x, y, z) for x, z in pointed_arch(cx, spring, w, rk, 8)], [2.6] * 17, seg=7, mat=WALL, wobble=0.0)
    top0 = arch_top(0, half, spring, rk)
    sub_top = spring + rk * math.sqrt(max(0.0, (2 * w) ** 2 - w * w))
    ez = (sub_top + top0) / 2
    er = max(8.0, (top0 - sub_top) / 2 - 5)
    tube(pc, [(er * math.cos(TAU * i / 24), y, ez + er * math.sin(TAU * i / 24)) for i in range(25)], [2.6] * 25, seg=7, mat=WALL, wobble=0.0)
    for k in range(6):
        a = TAU * k / 6 + math.pi / 2
        cx, cz, r = er * 0.52 * math.cos(a), ez + er * 0.52 * math.sin(a), er * 0.36
        tube(pc, [(cx + r * math.cos(TAU * i / 12), y, cz + r * math.sin(TAU * i / 12)) for i in range(13)], [1.6] * 13, seg=6, mat=WALL, wobble=0.0)
    for f in (0.36, 0.7):
        z = sill + (spring - sill) * f
        tube(pc, [(-half, y, z), (half, y, z)], [2.2, 2.2], seg=6, mat=WALL, wobble=0.0)
    gap = 22.0
    for cx in cxs:  # diamond lattice in each light
        x0, x1 = cx - w, cx + w
        for sgn in (1, -1):
            c = sill - (x1 - x0)
            while c < spring:
                pts = []
                for t in (0.0, 1.0):
                    x = x0 + (x1 - x0) * t
                    z = c + (x - x0 if sgn > 0 else x1 - x) * 1.0
                    pts.append((x, z))
                (xa, za), (xb, zb) = pts
                ta = max(0.0, (sill - za) / (zb - za)) if zb != za else 0.0
                tb = min(1.0, (spring - za) / (zb - za)) if zb != za else 1.0
                if tb > ta:
                    pa = (xa + (xb - xa) * ta, za + (zb - za) * ta)
                    pb = (xa + (xb - xa) * tb, za + (zb - za) * tb)
                    tube(pc, [(pa[0], y, pa[1]), (pb[0], y, pb[1])], [0.9, 0.9], seg=4, mat=METAL, wobble=0.0, cap=False)
                c += gap
    x = -half
    while x < half - 0.5:  # glass panes following the arch
        x1 = min(half, x + 8)
        t = arch_top((x + x1) / 2, half, spring, rk) or spring
        box(pc, (x, y + 1.5, sill), (x1, y + 2.5, t), GLASS)
        x = x1


def grown_facade(pc, W, top_fn, win, T=40.0, rake=False, style="big"):
    """A straight grown wall whose top follows top_fn(x) (flat or gabled), with one big gothic window."""
    rng = pc.rng
    half, sill, spring, rk = win["half"], win["sill"], win["spring"], win["rk"]
    x = -W / 2
    while x < W / 2 - 0.5:  # core in strips, cut by the window and the gable
        x1 = min(W / 2, x + 10)
        xc = (x + x1) / 2
        zt = top_fn(xc) - (6 if rake else 1)
        if abs(xc) < half:
            at = arch_top(xc, half, spring, rk) or spring
            spans = [(0, sill), (at, zt)]
        else:
            spans = [(0, zt)]
        for za, zb in spans:
            if zb - za > 1:
                box(pc, (x, -T / 2 + 4, za), (x1, T / 2 - 4, zb), TIM)
        x = x1
    clear = 34.0
    for side in (-1, 1):  # flowing strands on both faces, parting round the window, ending under the top
        ns = int(W / 17)
        for k in range(ns):
            xb = -W / 2 + W * (k + rng.uniform(0.2, 0.8)) / ns
            amp, ph, rad0 = rng.uniform(6, 22), rng.uniform(0, TAU), rng.uniform(5.5, 9.5)
            zmax = top_fn(xb) - 12
            rows = max(8, int(zmax / 14))
            zs = [zmax * j / rows for j in range(rows + 1)]
            xs = [xb + amp * math.sin(TAU * z / 400 + ph) - amp * math.sin(ph) for z in zs]

            def cl(xv, z):
                if abs(xv) < half + clear:
                    top = arch_top(min(abs(xv), half - 0.01), half, spring, rk)
                    if sill - clear < z < top + clear:
                        sg = 1 if xv >= 0 else -1
                        return sg * (half + clear + abs(xv) / half * 8)
                return min(max(xv, -W / 2 + rad0 + 2), W / 2 - rad0 - 2)
            for _ in range(3):
                xs = [cl(xv, z) for xv, z in zip(xs, zs)]
                xs = [xs[0]] + [(xs[j - 1] + 2 * xs[j] + xs[j + 1]) / 4 for j in range(1, rows)] + [xs[-1]]
            xs = [cl(xv, z) for xv, z in zip(xs, zs)]
            pts = [(xv, side * (T / 2 - 4 + rad0 * 0.75), min(z, top_fn(xv) - 10)) for xv, z in zip(xs, zs)]
            tube(pc, pts, [rad0 * (1 + 0.2 * math.sin(j * 0.4 + k)) for j in range(len(pts))], seg=9, wobble=0.18)
    for side in (-1, 1):  # the strands bundle into pillars that flow round the arch
        out = side * (T / 2 + 10)
        braid(pc, [Vector((x, out, z)) for x, z in densify(opening_outline(0, half + 16, spring, 0, rk), 12.0)],
              9.0, n=4, turns=spring / 35, sr=6.5, phase=rng.uniform(0, TAU))
        tube(pc, [(x, side * (T / 2 + 4), z) for x, z in opening_outline(0, half + 3, spring, sill, rk)] +
             [(-half - 3, side * (T / 2 + 4), sill)], [6.0] * (len(opening_outline(0, half + 3, spring, sill, rk)) + 1), seg=8, wobble=0.1)
    apex = (0.0, arch_top(0, half + 16, spring, rk))
    for sd in (-1, 1):
        cur = [(0, -(T / 2 + 10), apex[1]), (sd * 8, -(T / 2 + 12), apex[1] + 34), (sd * 30, -(T / 2 + 12), apex[1] + 58), (sd * 50, -(T / 2 + 10), apex[1] + 44)]
        tube(pc, cur, [7, 5.5, 4, 2.5], seg=7)
    if style == "big":
        big_tracery(pc, half, sill, spring, rk)
        box(pc, (-half - 6, -(T / 2 + 8), sill - 12), (half + 6, T / 2 + 8, sill), WALL)  # sill
    elif style == "door":  # planked double door, gold bands, and a fan of tracery in the head
        x = -half
        while x < half - 1:
            x1 = min(half, x + 14)
            t = arch_top((x + x1) / 2, half, spring, rk) or spring
            box(pc, (x + 0.6, -4, 0), (x1 - 0.6, 4, min(t - 2, spring)), TIM, wood=True)
            x = x1
        for bz in (50, 160):
            box(pc, (-half + 4, -6, bz), (half - 4, -4, bz + 7), METAL)
        box(pc, (-half, -3, spring - 4), (half, 3, spring + 4), WALL)
        top0 = arch_top(0, half, spring, rk)
        for k in range(7):  # sunburst spokes in the door head, glass behind
            a = math.pi * (k + 0.5) / 7
            tube(pc, [(0, 0, spring), (half * 0.95 * math.cos(a), 0, spring + (top0 - spring) * 0.92 * math.sin(a))], [2.0, 1.6], seg=6, mat=WALL, wobble=0)
        x = -half
        while x < half - 0.5:
            x1 = min(half, x + 8)
            t = arch_top((x + x1) / 2, half, spring, rk) or spring
            if t > spring + 4:
                box(pc, (x, 1.5, spring + 4), (x1, 2.5, t), GLASS)
            x = x1
    elif style == "knot":
        cz = (sill + arch_top(0, half, spring, rk)) / 2
        for sd in (-1, 1):
            knot_window(pc, 0, cz, half, sd * (T / 2), mirror=(sd > 0))
    if rake:  # thick braided bands along both rakes, crossing into a curl at the apex
        xs = [(-W / 2 - 24) + (W + 48) * i / 40 for i in range(41)]
        for sd in (-1, 1):
            seg_pts = [Vector((x, 0, top_fn(max(-W / 2, min(W / 2, x))) + 4)) for x in xs if sd * x <= 2]
            braid(pc, seg_pts, 13.0, n=2, turns=2.5, sr=11.0, phase=sd, core=False)
            tube(pc, seg_pts, [16.0] * len(seg_pts), seg=10, wobble=0.06)
        apz = top_fn(0)
        for sd in (-1, 1):
            tube(pc, [(0, 0, apz), (sd * 10, 0, apz + 44), (sd * 34, 0, apz + 76), (sd * 58, 0, apz + 62), (sd * 56, 0, apz + 40)], [11, 9, 7, 5, 3], seg=8)
            leaf_cluster(pc, (sd * 56, 0, apz + 40), (sd * 0.5, 0, -1), count=8, size=16)


def make_gable_wall(name="SM_Elf_Gable_Wall_400"):
    """Gable end: 400 wide, eaves at 400, apex at 920, one tall gothic window into the gable. Pivot bottom centre."""
    pc = Piece(name)
    W = float(G)
    top = lambda x: G + 520 * (1 - abs(x) / (W / 2))
    grown_facade(pc, W, top, dict(half=110, sill=80, spring=390, rk=1.3), rake=True)
    pc.hull_box(-W / 2, -112, -20, 20, 0, G)
    pc.hull_box(112, W / 2, -20, 20, 0, G)
    pc.hull_pts([(x, y, z) for x, z in ((-W / 2, G), (W / 2, G), (0, G + 520)) for y in (-20, 20)])
    return pc.finish("Walls")


def make_big_window_wall(name="SM_Elf_Wall_Grown_BigWindow"):
    pc = Piece(name)
    W = float(G)
    grown_facade(pc, W, lambda x: G, dict(half=100, sill=50, spring=228, rk=0.85))
    pc.hull_box(-W / 2, -102, -20, 20, 0, G)
    pc.hull_box(102, W / 2, -20, 20, 0, G)
    return pc.finish("Walls")


def make_gable_roof(name="SM_Elf_Roof_Gable_400", half=200.0, rise=520.0):
    """A steep slate wing roof, 400 along x (tiles every 400), walls at y = +-200. Pivot = wall top centre (z=0)."""
    pc = Piece(name)
    rng = pc.rng
    over = 34.0
    ang = math.atan2(rise, half)
    for side in (-1, 1):
        d = Vector((0, side * math.cos(ang), -math.sin(ang)))  # down the slope
        ex = Vector((1, 0, 0))
        nrm = ex.cross(d) * (-side)
        if nrm.z < 0:
            nrm = -nrm
        ridge = Vector((0, 0, rise))
        Lslope = math.hypot(half + over, (half + over) * math.tan(ang))
        a0, a1 = ridge + Vector((-G / 2 - 12, 0, 0)), ridge + Vector((G / 2 + 12, 0, 0))
        b0, b1 = a0 + d * Lslope, a1 + d * Lslope
        vs = [pc.v(p) for p in (a0, a1, b1, b0)] + [pc.v(p - nrm * 6) for p in (a0, a1, b1, b0)]
        for idx in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (0, 4, 5, 1), (3, 2, 6, 7)):
            try:
                pc.bm.faces.new([vs[i] for i in idx]).material_index = ROOF
            except ValueError:
                pass
        pc.fix_since_mark()
        rot = Matrix((ex, d, nrm)).transposed().to_4x4()
        rows = int(Lslope / 27)
        for r in range(rows):
            u = Lslope - (r + 0.5) * 27 - 4
            stag = 12 if r % 2 else 0
            x = -G / 2 - 12 + stag
            while x < G / 2 + 12 - 6:
                wdt = rng.uniform(20, 27)
                x1 = min(G / 2 + 12, x + wdt)
                c = ridge + d * u + Vector(((x + x1) / 2, 0, 0)) + nrm * (2.2 + rng.uniform(-0.4, 0.6))
                block(pc, ROOF, c, (x1 - x - 1.4, 32, 3.2), bevel=1.0, lump=0.25, res=40, rotm=rot @ Matrix.Rotation(rng.uniform(-0.04, 0.04), 4, "Z"), chips=0.6)
                x = x1
        for _ in range(26):  # moss and small plants
            c = ridge + d * rng.uniform(40, Lslope - 20) + Vector((rng.uniform(-G / 2, G / 2), 0, 0)) + nrm * 5
            leaf_cluster(pc, c, nrm + Vector((0, 0, 0.6)), count=5, size=11, spread=1.4)
        pc.hull_pts([tuple(p) for p in (a0, a1, b0, b1, a0 - nrm * 8, a1 - nrm * 8, b0 - nrm * 8, b1 - nrm * 8)])
    braid(pc, line_pts((-G / 2 - 20, 0, rise + 6), (G / 2 + 20, 0, rise + 6), 30), 8.0, n=3, turns=4, sr=6.0)  # ridge
    for k in range(3):
        x = -G / 2 + G * (k + 0.5) / 3
        leaf_cluster(pc, (x, 0, rise + 14), (0, 0, 1), count=8, size=14)
    return pc.finish("Roofs")


def make_dormer(name="SM_Elf_Dormer"):
    """A small gabled dormer with a gothic window; base is level so it sits on a roof slope or a ledge. Pivot bottom centre."""
    pc = Piece(name)
    W, D = 170.0, 150.0
    top = lambda x: 190 + 180 * (1 - abs(x) / (W / 2))
    grown_facade(pc, W, top, dict(half=44, sill=40, spring=160, rk=1.4), T=24.0, rake=True)
    for sx in (-1, 1):  # side cheeks
        box(pc, (sx * W / 2 - 6, 0, 0), (sx * W / 2 + 6, D, 190), TIM)
        for k in range(4):
            tube(pc, [(sx * (W / 2 + 7), 10 + 30 * k, 0), (sx * (W / 2 + 7), 20 + 30 * k, 95), (sx * (W / 2 + 7), 14 + 30 * k, 188)], [6, 5, 4], seg=7)
    ang = math.atan2(180, W / 2)
    for sx in (-1, 1):
        for r in range(9):
            z = 190 + 180 * (1 - (r + 0.5) / 9)
            xx = sx * (W / 2) * (r + 0.5) / 9
            for k in range(int(D / 24)):
                block(pc, ROOF, (xx, 12 + 24 * k + (8 if r % 2 else 0), z + 4), (W / 2 / 9 / math.cos(ang) + 6, 22, 3),
                      bevel=1.0, lump=0.25, res=40, rot=(0, sx * ang, 0), chips=0.5)
    pc.hull_box(-W / 2, W / 2, 0, D, 0, 190)
    return pc.finish("Roofs")


def make_trunk_platform(name="SM_Elf_Trunk_Platform"):
    """A trunk (400) of twisted fused strands that flares out into a round floor (R=420) at its top, held by braided
    branches. Sits on Trunk_Base/Trunk_Mid (strands line up); a house shell sits on its floor at +400."""
    pc = Piece(name)
    pc.marble = True
    rng = pc.rng
    R0, Rf = 170.0, 420.0
    strand_trunk(pc, 0, G - 14, lambda u: 1.0 + 0.75 * max(0.0, (u - 0.55) / 0.45) ** 2)
    for k in range(12):  # strands peel off the trunk and sweep out under the floor
        a = TAU * (k + rng.uniform(-0.2, 0.2)) / 12
        c = []
        for i in range(16):
            t = i / 15
            r = R0 * 0.95 + (Rf - 24 - R0 * 0.95) * t ** 1.2
            c.append(Vector((r * math.cos(a + 0.2 * t), r * math.sin(a + 0.2 * t), 170 + (G - 30 - 170) * math.sin(t * math.pi / 2))))
        braid(pc, c, 10.0 * (1.2 - 0.4 * (k % 2)), n=3, turns=1.6, sr=9.0, phase=a)
        if k % 2 == 0:
            leaf_cluster(pc, c[10] + Vector((0, 0, -12)), Vector((math.cos(a), math.sin(a), -0.6)), count=8, size=18)
    loop = Loop(Rf, Rf, 720)
    n = 120
    for i in range(n):
        wedge(pc, loop, loop.L * i / n + 0.5, loop.L * (i + 1) / n - 0.5, G - 14, G, -Rf + 2, 0, TIM)
    ring = [((Rf + 2) * math.cos(TAU * i / 60), (Rf + 2) * math.sin(TAU * i / 60), G - 8) for i in range(61)]
    braid(pc, ring, 7.0, n=3, turns=20, sr=6.0)
    pc.hull_box(-R0, R0, -R0, R0, 0, G - 14)
    for i in range(8):
        a0, a1 = TAU * i / 8, TAU * (i + 1) / 8
        pc.hull_pts([(r * math.cos(a), r * math.sin(a), z) for r in (1, Rf) for a in (a0, a1) for z in (G - 14, G)])
    return pc.finish("Trees")

# ---------------------------------------------------------------- hollow trees: giant living trunks that buildings fit onto
HR, HT = 400.0, 70.0   # same footprint as House_Small_Shell / Floor_800x800 / the 800x800 roofs, so those stack on top


def hollow_floor(pc, z, a_in, b_in=None, hole=175.0):
    """A plank floor inside the hollow (ellipse a_in x b_in) with its top at z and a round stair well of radius hole
    (fits Stairs_Grown_Spiral). Planks run along X, clipped to the wall."""
    b_in = b_in or a_in
    rng = pc.rng
    w = 26.0
    y = -b_in + 2
    while y < b_in - 2:
        y1 = min(b_in - 2, y + w - 1.2)
        yc = (y + y1) / 2
        hx = a_in * math.sqrt(max(0.0, 1 - (max(abs(y), abs(y1)) / b_in) ** 2)) - 2
        if hx > 6:
            spans = [(-hx, hx)]
            if hole > 0 and abs(yc) < hole + 6:
                hh = math.sqrt(max(0.0, (hole + 6) ** 2 - yc ** 2))
                spans = [(-hx, -hh), (hh, hx)]
            for x0, x1 in spans:
                if x1 - x0 > 4:
                    box(pc, (x0, y, z - 14 + rng.uniform(-0.6, 0.6)), (x1, y1, z), TIM, wood=True)
        y += w
    if hole > 0:
        ring = [((hole + 6) * math.cos(TAU * i / 40), (hole + 6) * math.sin(TAU * i / 40), z + 2) for i in range(41)]
        braid(pc, ring, 5.0, n=3, turns=12, sr=4.0)


def inner_fibres(pc, T, H, openings, loop, count=None):
    """Rough vertical fibres on the inside face of the hollow so the interior reads as living wood."""
    rng = pc.rng
    opn = make_open(loop, openings)
    count = count or int(loop.L / 55)
    for k in range(count):
        s = loop.L * (k + rng.uniform(-0.3, 0.3)) / count
        if opn(s, 30):
            continue
        pts = []
        for z in [H * j / 12 for j in range(13)]:
            p, nn = loop.pn(s + 20 * math.sin(z * 0.01 + k))
            off = -(T / 2 + 3 - 4 * math.sin(z * 0.02 + k))
            pts.append((p[0] + nn[0] * off, p[1] + nn[1] * off, z))
        tube(pc, pts, [rng.uniform(5, 9)] * 13, seg=7, wobble=0.2)


def trunk_ribs(pc, loop, H, openings, count=None, base=False, taper=False):
    """Great fused trunk strands standing proud of a hollow tree's wall, parting at the openings. Each one meets the
    same strand on the next 400 level; on the base they flare out into the roots."""
    count = count or max(16, int(loop.L / 157))
    for k in range(count):
        s0 = loop.L * ((k + 0.5) / count + 0.006 * math.sin(k * 2.3))
        rr0 = 26 + 10 * (k % 3) / 2
        if any(loop.dist(s0, o["s"]) < o["half"] + rr0 + 48 for o in openings):
            continue
        pts, rad = [], []
        for j in range(25):
            z = H * j / 24
            p, nn = loop.pn(s0 + 22 * math.sin(TAU * z / H + k))
            rr = rr0 + 5 * math.sin(TAU * z / H * 2 + k)
            off = HT / 2 + rr * 0.45
            zz = z
            if taper:  # crown: the strands thin out and lean outward into the limbs
                rr *= 1 - 0.75 * (z / H) ** 1.5
                off += 40 * (z / H) ** 2
            if base and z < 170:
                fl = (1 - z / 170) ** 2
                off += 70 * fl
                rr += 22 * fl
                zz = z - 30 * fl
            pts.append((p[0] + nn[0] * off, p[1] + nn[1] * off, zz))
            rad.append(rr)
        tube(pc, pts, rad, seg=12, wobble=0.16)
        if k % 3 == 1:  # it is still alive: small leafy shoots break out of the marble
            j = 6 + (k * 5) % 12
            p = Vector(pts[j])
            out = Vector((p.x, p.y, 0)).normalized()
            tip = p + out * 55 + Vector((0, 0, 30))
            tube(pc, [p, p + out * 22, tip], [rad[j] * 0.3, rad[j] * 0.2, 2.5], seg=6)
            leaf_cluster(pc, tip, out * 0.6 + Vector((0, 0, 0.8)), count=14, size=24)


def make_hollow_tree(name, kind, a=HR, b=HR):
    """A giant hollow tree trunk (default 800 across: R=400, wall 70), stacking every 400. Inside: a floor at the top
    with a stair well for Stairs_Grown_Spiral. Its plan matches a house shell (a x b), so that shell, its floor and its
    roofs sit straight on top: 400x400 = House_Small_Shell, 600x400 = House_Hall_Shell. Towers (R=200) fit inside."""
    pc = Piece(name)
    pc.marble = True
    H = float(G)
    loop = Loop(a, b, 1440)
    lancet = dict(half=34, spring=235, rk=1.8, sill=130)
    big = a > HR + 1
    if kind == "base":
        win = (-30, 20, 60, 140, 200) if big else (-20, 60, 140, 200)
        openings = [dict(s=loop.s_of(-90), half=95, spring=250, rk=1.45, sill=0)] + [dict(lancet, s=loop.s_of(d)) for d in win]
    elif kind == "door":  # a doorway at floor level to step out onto a walkway, bridge or Branch_Deck
        win = (-20, 20, 90, 160, 200) if big else (0, 90, 180)
        openings = [dict(s=loop.s_of(-90), half=80, spring=240, rk=1.45, sill=0)] + [dict(lancet, s=loop.s_of(d)) for d in win]
    else:
        win = (-90, -30, 10, 60, 120, 160, 210) if big else (-90, -10, 70, 150, 220)
        openings = [dict(lancet, s=loop.s_of(d)) for d in win]
    grown_wall(pc, loop, H, HT, openings, core_mat=TIM, strand_gap=17.0, periodic=True, planters=False)
    trunk_ribs(pc, loop, H, openings, base=(kind == "base"))
    inner_fibres(pc, HT, H, openings, loop)
    hollow_floor(pc, H, a - HT / 2 + 2, b - HT / 2 + 2)
    if kind == "base":
        hollow_floor(pc, 14.0, a - HT / 2 + 2, b - HT / 2 + 2, hole=0.0)  # ground floor inside
        ground_roots(pc, a, count=11 if not big else 14, h0=230.0, reach=(320, 560), start=0.97, thick=(0.11 * HR / a, 0.15 * HR / a), Rb=b,
                     clear=[(-math.pi / 2, openings[0]["half"] / b)])
    hull_ring(pc, loop, H, openings, HT)
    ai, bi = a - HT / 2, b - HT / 2
    for i in range(8):  # floor collision
        a0, a1 = TAU * i / 8, TAU * (i + 1) / 8
        pc.hull_pts([(f * ai * math.cos(t), f * bi * math.sin(t), z) for f in (175 / bi, 1.0) for t in (a0, a1) for z in (H - 14, H)])
    return pc.finish("Trees")


GR = 800.0  # giant house tree: 1600 across, the tree itself is the house


def inner_pillars(pc, ring_r, H, n=6, phase=0.0):
    """Slim tree pillars standing inside a giant tree, each branching into ribs that spread under the ceiling (like a
    grown vault), carrying the floor above."""
    rng = pc.rng
    for k in range(n):
        a = phase + TAU * k / n
        x, y = ring_r * math.cos(a), ring_r * math.sin(a)
        top = H - 40
        tree_pillar(pc, x, y, top, R=16.0, strands=5, turns=1.1)
        for j in range(5):  # branches fan out under the ceiling
            b = a + TAU * j / 5 + rng.uniform(-0.2, 0.2)
            ln = rng.uniform(170, 260)
            pts = []
            for i in range(9):
                t = i / 8
                pts.append((x + ln * t * math.cos(b + 0.25 * t), y + ln * t * math.sin(b + 0.25 * t), top - 60 + 46 * math.sin(t * math.pi / 2)))
            tube(pc, pts, [9.0 * (1 - t) + 2.5 for t in [i / 8 for i in range(9)]], seg=7, wobble=0.18)


def entry_balcony(pc, R, z=0.0, depth=230.0, half=260.0):
    """A grown balcony outside a doorway at angle -90 (in front, -Y): planks on a half-oval, a railing and branch
    brackets underneath."""
    y0 = -(R + HT / 2 - 6)
    w = 24.0
    x = -half
    while x < half - 1:
        x1 = min(half, x + w - 1.2)
        xc = (x + x1) / 2
        d = depth * math.sqrt(max(0.0, 1 - (max(abs(x), abs(x1)) / half) ** 2))
        if d > 8:
            box(pc, (x, y0 - d, z - 14), (x1, y0 + 20, z), TIM, wood=True)
        x += w
    path = [(half * math.cos(t), y0 - depth * math.sin(t)) for t in [math.pi * i / 16 for i in range(17)]]
    railing(pc, [(px * 0.96, y0 + (py - y0) * 0.96) for px, py in path], z0=z)
    for xb in (-half * 0.55, 0.0, half * 0.55):
        c = [Vector((xb * (0.6 + 0.4 * t), y0 + 10 - depth * 0.75 * t, z - 200 + 175 * math.sin(t * math.pi / 2))) for t in [i / 10 for i in range(11)]]
        braid(pc, c, 10.0, n=3, turns=1.2, sr=8.0, phase=xb)
    pc.hull_box(-half, half, y0 - depth, y0, z - 14, z)


def make_giant_tree(name, kind):
    """A giant living tree that IS the house: 1600 across (R=800), stacking every 400. Each level has a plank floor at
    its top (stair well in the middle for Stairs_Grown_Spiral), slim tree pillars inside branching under the ceiling,
    tall pointed windows, and room inside for the interior kit."""
    pc = Piece(name)
    pc.marble = True
    H = float(G)
    loop = Loop(GR, GR, 2160)
    lancet = dict(half=46, spring=280, rk=1.8, sill=100)
    if kind == "base":
        openings = [dict(s=loop.s_of(-90), half=130, spring=300, rk=1.4, sill=0)] + [dict(lancet, s=loop.s_of(d)) for d in (-50, -10, 30, 70, 110, 150, 190, 230)]
    elif kind == "door":  # a doorway onto a grown balcony
        openings = [dict(s=loop.s_of(-90), half=90, spring=260, rk=1.45, sill=0)] + [dict(lancet, s=loop.s_of(d)) for d in (-40, 0, 40, 90, 140, 180, 220)]
    else:
        openings = [dict(lancet, s=loop.s_of(d)) for d in range(-90, 270, 36)]
    grown_wall(pc, loop, H, HT, openings, core_mat=TIM, strand_gap=17.0, periodic=True, planters=True)
    trunk_ribs(pc, loop, H, openings, base=(kind == "base"))
    inner_fibres(pc, HT, H, openings, loop)
    hollow_floor(pc, H, GR - HT / 2 + 2)
    inner_pillars(pc, 430.0, H, n=6, phase=TAU / 12)
    if kind == "base":
        hollow_floor(pc, 14.0, GR - HT / 2 + 2, hole=0.0)
        ground_roots(pc, GR, count=16, h0=300.0, reach=(420, 760), start=0.98, thick=(0.06, 0.08),
                     clear=[(-math.pi / 2, openings[0]["half"] / GR)])
    if kind == "door":
        entry_balcony(pc, GR)
    hull_ring(pc, loop, H, openings, HT)
    ai = GR - HT / 2
    for i in range(12):
        a0, a1 = TAU * i / 12, TAU * (i + 1) / 12
        pc.hull_pts([(r * math.cos(t), r * math.sin(t), z) for r in (175, ai) for t in (a0, a1) for z in (H - 14, H)])
    return pc.finish("Trees")



# ---------------------------------------------------------------- high arches and living marble pillars
def marble_tree_pillar(pc, x, y, H, R=24.0):
    """A living marble pillar: a twisted marble trunk with a flared, rooted foot and a few leafy shoots."""
    rng = pc.rng
    tree_pillar(pc, x, y, H, R=R, strands=6, turns=1.0)
    for k in range(3):
        z = H * rng.uniform(0.3, 0.8)
        a = rng.uniform(0, TAU)
        d = Vector((math.cos(a), math.sin(a), 0))
        p = Vector((x, y, z)) + d * R * 1.1
        tip = p + d * 45 + Vector((0, 0, 35))
        tube(pc, [p, p + d * 18, tip], [5, 3.5, 1.5], seg=6)
        leaf_cluster(pc, tip, d * 0.5 + Vector((0, 0, 0.8)), count=10, size=20)


def branch_vault(pc, x, y, top, targets, R=8.0):
    """Ribs that branch out of a pillar's top and rise as pointed-arch quarters to the given (x, y, z) points."""
    rng = pc.rng
    for tx, ty, tz in targets:
        p0 = Vector((x, y, top))
        d = Vector((tx - x, ty - y, 0))
        L = d.length
        d.normalize()
        c = []
        for i in range(15):
            t = i / 14
            phi = t * math.pi / 2
            c.append(p0 + d * (L * (1 - math.cos(phi))) + Vector((0, 0, (tz - top) * math.sin(phi))))
        braid(pc, c, R, n=3, turns=1.5, sr=R * 0.75, phase=rng.uniform(0, TAU))
        for u in (0.35, 0.7):  # fine twigs lacing between the ribs, like the branching vault in the reference
            q = c[int(u * 14)]
            side = Vector((-d.y, d.x, 0)) * rng.choice((-1, 1))
            tube(pc, [q, q + side * 40 + Vector((0, 0, 30)), q + side * 80 + d * 30 + Vector((0, 0, 50))], [3.5, 2.5, 1.2], seg=6)


def make_nave(name="SM_Elf_Nave_High_800"):
    """A section of a high grown hall: two living marble pillars (x = +-360) rise 700 and branch into a pointed vault
    across the nave and halfway to the next section. 800 wide, 400 deep (+-200 along Y): line them up along Y for a
    long hall. Ridge at about 1330."""
    pc = Piece(name)
    pc.marble = True
    H, xs = 700.0, 360.0
    for x in (-xs, xs):
        marble_tree_pillar(pc, x, 0, H, R=28.0)
        pc.hull_box(x - 30, x + 30, -30, 30, 0, H)
    grown_arch(pc, -xs, xs, H, rise_k=1.0, R=16.0)
    apex = H + xs * math.sqrt(3) * 1.0 - 10
    for x in (-xs, xs):
        sgn = 1 if x < 0 else -1
        branch_vault(pc, x, 0, H - 30, [(x, -200, H + 230), (x, 200, H + 230), (0, -200, apex - 20), (0, 200, apex - 20)], R=8.0)
        for yy in (-200, 200):  # wall ribs along the sides meet the neighbour's
            tube(pc, [(x, yy, H + 230), (x + sgn * 30, yy, H + 300)], [7, 5], seg=7)
    braid(pc, line_pts((0, -200, apex - 18), (0, 200, apex - 18), 16), 7.0, n=3, turns=3, sr=6.0)  # ridge rib
    return pc.finish("Arches")


def make_arcade_high(name="SM_Elf_Arcade_High_400"):
    """One tall open bay, 400 wide along X, 800 high: slim living marble pillars at each side carry a high pointed
    arch with tracery, under a marble band at 760-800 that upper floors and walls stack on. Bays butt along X."""
    pc = Piece(name)
    pc.marble = True
    pc.marble_all = True
    H, x = 560.0, 182.0
    for xx in (-x, x):
        marble_tree_pillar(pc, xx, 0, H, R=17.0)
        pc.hull_box(xx - 18, xx + 18, -18, 18, 0, H)
    grown_arch(pc, -x, x, H, rise_k=0.62, R=11.0)
    for xx in (-x, x):  # spandrels: strands flowing from the pillar tops up into the band
        for k in range(3):
            c = [Vector((xx, 0, H - 20)), Vector((xx * (0.9 - 0.08 * k), 0, H + 60 + 30 * k)), Vector((xx * (0.75 - 0.15 * k), 0, 760))]
            bz = [c[0] * (1 - t) ** 2 + c[1] * 2 * t * (1 - t) + c[2] * t * t for t in [i / 10 for i in range(11)]]
            tube(pc, bz, [6.0 - k] * 11, seg=7)
    box(pc, (-200, -26, 760), (200, 26, 800), WALL)
    tube(pc, [(-200, -28, 765), (200, -28, 765)], [7, 7], seg=8, mat=WALL, wobble=0)
    pc.hull_box(-200, 200, -26, 26, 760, 800)
    return pc.finish("Arches")


def make_pavilion(name="SM_Elf_Pavilion_Round"):
    """A round open pavilion, R=400: eight living marble pillars carry high pointed arches to a marble ring at 760-800.
    The 800x800 roofs sit on it when placed at +400 (they carry their own 400 lift). Marble floor with a step."""
    pc = Piece(name)
    pc.marble = True
    pc.marble_all = True
    R, H = 370.0, 520.0
    n = 8
    lathe(pc, [(0.1, 0), (R + 60, 0), (R + 60, 12), (R + 30, 12), (R + 30, 24), (0.1, 24)], 64, WALL)
    for k in range(n):
        a = TAU * k / n
        marble_tree_pillar(pc, R * math.cos(a), R * math.sin(a), H, R=18.0)
        pc.hull_box(R * math.cos(a) - 20, R * math.cos(a) + 20, R * math.sin(a) - 20, R * math.sin(a) + 20, 0, H)
    for k in range(n):  # arches between neighbouring pillars (chord ~283)
        a0, a1 = TAU * k / n, TAU * (k + 1) / n
        p0 = Vector((R * math.cos(a0), R * math.sin(a0), 0))
        p1 = Vector((R * math.cos(a1), R * math.sin(a1), 0))
        mid = (p0 + p1) / 2
        d = (p1 - p0)
        half = d.length / 2
        d.normalize()
        pts = [mid + d * (xx - 0) + Vector((0, 0, zz)) for xx, zz in pointed_arch(0, H, half, 1.15, 12)]
        braid(pc, pts, 9.0, n=3, turns=3.0, sr=6.0, phase=k)
        apex = max(pts, key=lambda p: p.z)
        tube(pc, [apex, apex + Vector((0, 0, 760 - apex.z))], [6, 4], seg=7)
    lathe(pc, [(R - 30, 760), (R + 40, 760), (R + 40, 800), (R - 30, 800)], 64, WALL)
    tube(pc, [((R + 42) * math.cos(TAU * i / 64), (R + 42) * math.sin(TAU * i / 64), 768) for i in range(65)], [7] * 65, seg=8, mat=WALL, wobble=0)
    return pc.finish("Arches")


def make_grand_arch(name="SM_Elf_Grand_Arch_800"):
    """A grand high gateway: two great living marble trees 800 apart rise 900 and meet in a tall pointed arch with
    tracery (apex about 1500)."""
    pc = Piece(name)
    pc.marble = True
    H = 900.0
    for x in (-400, 400):
        marble_tree_pillar(pc, x, 0, H, R=40.0)
        pc.hull_box(x - 44, x + 44, -44, 44, 0, H)
    grown_arch(pc, -400, 400, H, rise_k=1.0, R=22.0)
    return pc.finish("Arches")


def make_wall_high_window(name="SM_Elf_Wall_High_Window"):
    """A 400 x 800 living marble wall with a tall pointed tracery window (two levels high)."""
    pc = Piece(name)
    pc.marble = True
    pc.marble_all = True
    W = float(G)
    grown_facade(pc, W, lambda x: 2 * G, dict(half=110, sill=60, spring=560, rk=0.9))
    pc.hull_box(-W / 2, -112, -20, 20, 0, 2 * G)
    pc.hull_box(112, W / 2, -20, 20, 0, 2 * G)
    return pc.finish("Walls")



# ---------------------------------------------------------------- more shapes: spire tower, pod house, crescent wing
class Arc(Line):
    """A curved wall plan (part of a circle of radius R round the origin), centred on angle mid (degrees), spanning
    span degrees. Same interface as Line/Loop; the outside faces away from the centre."""

    def __init__(self, R, mid_deg, span_deg):
        self.R = R
        self.a0 = math.radians(mid_deg - span_deg / 2)
        self.L = R * math.radians(span_deg)
        self.W, self.side = self.L, -1

    def pn(self, s):
        a = self.a0 + s / self.R
        return (self.R * math.cos(a), self.R * math.sin(a)), (math.cos(a), math.sin(a))


def lathe_house(pc, prof, z0, z1, windows=(), doors=(), ns=60, twist=0.35):
    """A round building whose radius follows prof(z): a marble core covered in living marble strands that part round
    pointed windows (glass) and doors (wood). windows/doors: dicts a (angle rad), sill, spring, half."""
    rng = pc.rng
    zs = [z0 + (z1 - z0) * j / 48 for j in range(49)]
    lathe(pc, [(max(1.0, prof(z) - 9), z) for z in zs], 72, WALL)
    holes = list(windows) + list(doors)

    def top_of(o):
        return o["spring"] + o["half"] * 0.95

    def inside(a, z, m):
        for o in holes:
            R = max(prof(min(max(z, z0), z1)), 1.0)
            d = abs((a - o["a"] + math.pi) % TAU - math.pi) * R
            if d < o["half"] + m and o["sill"] - m < z < top_of(o) + m:
                return True
        return False

    for k in range(ns):  # strands
        a0 = TAU * (k + rng.uniform(-0.3, 0.3)) / ns
        amp, ph = rng.uniform(0.01, 0.04), rng.uniform(0, TAU)
        rad0 = rng.uniform(6.0, 10.0)
        run = []
        for j in range(41):
            z = z0 + (z1 - z0) * j / 40
            a = a0 + twist * (z - z0) / (z1 - z0) + amp * math.sin(z * 0.012 + ph)
            R = prof(z)
            if R < 25 or inside(a, z, rad0 + 14):
                if len(run) > 2:
                    tube(pc, [p for p, _ in run], [r for _, r in run], seg=8, wobble=0.16)
                run = []
                continue
            r = rad0 * (0.6 + 0.4 * min(1.0, R / 200))
            run.append(((math.cos(a) * (R + r * 0.6), math.sin(a) * (R + r * 0.6), z), r))
        if len(run) > 2:
            tube(pc, [p for p, _ in run], [r for _, r in run], seg=8, wobble=0.16)
    for o in holes:  # frames and fills, laid onto the curved surface
        is_door = o in doors
        ol = opening_outline(0, o["half"], o["spring"], o["sill"], 1.5 if is_door else 1.8)

        def on(x, z, off):
            R = prof(min(max(z, z0), z1))
            a = o["a"] + x / max(R, 1.0)
            return ((R + off) * math.cos(a), (R + off) * math.sin(a), z)

        for g, (grow, off, rr) in enumerate(((0, 4, 6.0), (12, 9, 4.5), (24, 6, 3.5))):
            ol2 = opening_outline(0, o["half"] + grow, o["spring"], max(z0, o["sill"] - grow * 0.6), 1.5 if is_door else 1.8)
            pts = [on(x, z, off) for x, z in ol2]
            if not is_door:
                pts.append(pts[0])
            tube(pc, pts, [rr] * len(pts), seg=7, wobble=0.08, mat=WALL)
        cx, cz = 0.0, (o["sill"] + o["spring"]) / 2
        c = pc.v(on(cx, cz, -3))
        ring = [pc.v(on(x, z, -3)) for x, z in ol]
        for i in range(len(ring) - 1):
            try:
                fc = pc.bm.faces.new((c, ring[i], ring[i + 1]))
                fc.material_index = TIM if is_door else GLASS
            except ValueError:
                pass
        pc.fix_since_mark()
        if not is_door:
            tube(pc, [on(0, o["sill"], 0), on(0, o["spring"], 0)], [2.6, 2.6], seg=6, mat=WALL, wobble=0)


def octo_hulls(pc, prof, z0, z1, step=200.0):
    z = z0
    while z < z1 - 1:
        za, zb = z, min(z1, z + step)
        R = min(prof(za), prof(zb)) - 6
        if R > 30:
            for i in range(8):
                a0, a1 = TAU * i / 8, TAU * (i + 1) / 8
                pc.hull_pts([(r * math.cos(a), r * math.sin(a), zz) for r in (1, R) for a in (a0, a1) for zz in (za, zb)])
        z = zb


def make_spire_tower(name="SM_Elf_Spire_Tower"):
    """A slender swelling tower of living marble, 1300 to the eaves, with a ring balcony at 800 and a bell spire roof
    (about 2300 high). One piece; door at the front (-Y)."""
    pc = Piece(name)
    zt = 1300.0

    def prof(z):
        return 185 + 85 * math.sin(math.pi * z / 1500) + (60 * (1 - z / 160) ** 2 if z < 160 else 0)

    front = -math.pi / 2
    doors = [dict(a=front, sill=0, spring=170, half=52)]
    wins = [dict(a=front + d, sill=470, spring=640, half=26) for d in (0.0, 1.6, 3.14, -1.6)]
    wins += [dict(a=front + d, sill=900, spring=1080, half=24) for d in (0.8, 2.4, -0.8, -2.4)]
    lathe_house(pc, prof, 0, zt, wins, doors, ns=56, twist=0.5)
    Rb = prof(800)
    bl = Loop(Rb + 130, Rb + 130, 720)
    for i in range(72):
        wedge(pc, bl, bl.L * i / 72 + 0.4, bl.L * (i + 1) / 72 - 0.4, 786, 800, -150, 0, TIM)
    railing(pc, [((Rb + 120) * math.cos(TAU * i / 40), (Rb + 120) * math.sin(TAU * i / 40)) for i in range(41)], z0=800)
    for k in range(8):  # grown brackets under the balcony
        a = TAU * (k + 0.5) / 8
        c = [Vector(((Rb + 4 + 120 * t) * math.cos(a), (Rb + 4 + 120 * t) * math.sin(a), 640 + 150 * math.sin(t * math.pi / 2))) for t in [i / 10 for i in range(11)]]
        braid(pc, c, 6.0, n=3, turns=1.0, sr=5.0, phase=a)
    lathe(pc, [(prof(zt) - 9, zt - 4), (prof(zt) + 16, zt - 4), (prof(zt) + 16, zt + 14), (0.1, zt + 14)], 72, WALL)
    P = roof_body(pc, prof(zt) + 50, prof(zt) + 50, zt + 10, "swept")
    finial(pc, P(0, 0.995).z - 6, 16, 240)
    ground_roots(pc, prof(0), count=8, h0=110, reach=(160, 280), start=0.95, thick=(0.08, 0.11), clear=[(front, 0.3)])
    octo_hulls(pc, prof, 0, zt)
    return pc.finish("Towers")


def make_pod_house(name="SM_Elf_Pod_House"):
    """A teardrop pod house of living marble on a twisted stem: door and landing at +420 (a walkway or the bridge
    meets it there), a ring of windows, and a long drawn-out tip to about 1500."""
    pc = Piece(name)
    zb, zt = 420.0, 1450.0

    def prof(z):
        t = (z - zb) / (zt - zb)
        if t < 0.3:
            return 380 * math.sin(math.pi / 2 * (0.42 + 0.58 * t / 0.3))
        return max(0.0, 380 * (1 - (t - 0.3) / 0.7) ** 1.6)

    front = -math.pi / 2
    doors = [dict(a=front, sill=zb + 14, spring=zb + 190, half=50)]
    wins = [dict(a=front + d, sill=zb + 110, spring=zb + 250, half=24) for d in (1.0, 2.1, 3.14, -1.0, -2.1)]
    wins += [dict(a=front + d, sill=zb + 380, spring=zb + 480, half=16) for d in (0.5, 2.6, -0.5, -2.6)]
    lathe_house(pc, prof, zb, zt - 20, wins, doors, ns=50, twist=0.6)
    r0 = prof(zb)
    lathe(pc, [(0.1, zb - 130), (r0 * 0.25, zb - 120), (r0 * 0.6, zb - 80), (r0 * 0.9, zb - 30), (r0 - 9, zb)], 72, WALL)  # keel
    braid(pc, line_pts((0, 0, -40), (0, 0, zb - 90), 30), 46.0, n=6, turns=0.8, sr=26.0,
          rfn=lambda u: 1.0 + 0.9 * max(0.0, 1 - u / 0.25) ** 2 + 0.5 * max(0.0, (u - 0.8) / 0.2) ** 2)
    for k in range(10):  # strands from the stem spread up under the keel
        a = TAU * k / 10
        c = [Vector(((40 + (r0 * 0.85) * t) * math.cos(a), (40 + (r0 * 0.85) * t) * math.sin(a), zb - 160 + 150 * t ** 0.7)) for t in [i / 10 for i in range(11)]]
        tube(pc, c, [12 * (1 - t) + 5 for t in [i / 10 for i in range(11)]], seg=8)
    ground_roots(pc, 90.0, count=7, h0=90, reach=(150, 260), start=0.8, thick=(0.3, 0.4))
    tube(pc, [(0, 0, zt - 40), (0, 0, zt + 60)], [10, 2], seg=8, mat=WALL)  # drawn-out tip
    finial(pc, zt + 40, 10, 120)
    leaf_cluster(pc, (0, 0, zt - 60), (0, 0, 1), count=16, size=26)
    for x0, x1 in ((-90, 90),):  # landing in front of the door
        for i in range(8):
            y0 = -(r0 + 4) - i * 22
            block(pc, TIM, ((x0 + x1) / 2, y0 - 10, zb - 7), (x1 - x0, 20, 14), bevel=1.2, lump=0.3, res=30)
    octo_hulls(pc, prof, zb, zt - 200)
    pc.hull_box(-90, 90, -(r0 + 180), -r0, zb - 14, zb)
    pc.hull_box(-50, 50, -50, 50, 0, zb - 90)
    return pc.finish("Houses")


def make_crescent_wing(name="SM_Elf_Crescent_Wing_45"):
    """A curved wing: 45 degrees of a ring of radius 1000, 800 high, tall pointed windows and a marble band on top.
    Pivot at the ring's centre (the wing sits 1000 out along -Y): place copies at the same point turned 45 degrees
    apart to close a courtyard, or use a few for a curved terrace."""
    pc = Piece(name)
    R, H, T = 1000.0, 800.0, 60.0
    arc = Arc(R, -90, 45)
    L = arc.L
    openings = [dict(s=L * f, half=50, spring=560, rk=1.8, sill=90) for f in (1 / 6, 1 / 2, 5 / 6)]
    grown_wall(pc, arc, H - 40, T, openings, core_mat=WALL, periodic=True, planters=True, portal=False)
    band = Loop(R, R, 2880)
    s0 = band.s_of(-112.5)
    n = 24
    for i in range(n):
        wedge(pc, band, s0 + L * i / n, s0 + L * (i + 1) / n + 0.5, H - 40, H, -T / 2 - 8, T / 2 + 10, WALL)
    tube(pc, [((R + T / 2 + 12) * math.cos(math.radians(-112.5 + 45 * i / 30)), (R + T / 2 + 12) * math.sin(math.radians(-112.5 + 45 * i / 30)), H - 30)
              for i in range(31)], [7] * 31, seg=8, mat=WALL, wobble=0)
    for i in range(6):
        s_a, s_b = L * i / 6, L * (i + 1) / 6
        pts = []
        for sv in (s_a, s_b):
            p, nn = arc.pn(sv)
            for off in (-T / 2, T / 2):
                for z in (0, H):
                    pts.append((p[0] + nn[0] * off, p[1] + nn[1] * off, z))
        pc.hull_pts(pts)
    return pc.finish("Walls")



# ---------------------------------------------------------------- six-pointed star buildings
class PolyLoop:
    """A closed plan from a polygon (counter-clockwise), corners rounded, with the Loop interface (arc length s)."""

    def __init__(self, pts, n=1440, smooth=1):
        P = [tuple(p) for p in pts]
        for _ in range(smooth):  # Chaikin rounding of the corners
            Q = []
            for i in range(len(P)):
                a, b = P[i], P[(i + 1) % len(P)]
                Q.append((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]))
                Q.append((0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))
            P = Q
        cum = [0.0]
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        self.L = cum[-1]
        self.n = n
        self.pts = []
        j = 0
        for k in range(n):  # resample evenly by arc length
            sv = self.L * k / n
            while cum[j + 1] < sv:
                j += 1
            a, b = P[j], P[(j + 1) % len(P)]
            t = (sv - cum[j]) / max(1e-9, cum[j + 1] - cum[j])
            self.pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        self.nrm = []
        for k in range(n):
            a, b = self.pts[(k - 2) % n], self.pts[(k + 2) % n]
            tx, ty = b[0] - a[0], b[1] - a[1]
            m = math.hypot(tx, ty) or 1.0
            self.nrm.append((ty / m, -tx / m))
        self.ang = [math.atan2(p[1], p[0]) for p in self.pts]
        self.rad = [math.hypot(*p) for p in self.pts]

    def pn(self, s):
        f = (s % self.L) / self.L * self.n
        k = int(f) % self.n
        t = f - int(f)
        a, b = self.pts[k], self.pts[(k + 1) % self.n]
        na, nb = self.nrm[k], self.nrm[(k + 1) % self.n]
        nx, ny = na[0] + (nb[0] - na[0]) * t, na[1] + (nb[1] - na[1]) * t
        m = math.hypot(nx, ny) or 1.0
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), (nx / m, ny / m)

    def dist(self, s0, s1):
        d = abs(s0 - s1) % self.L
        return min(d, self.L - d)

    def s_of(self, deg):
        t = math.radians(deg)
        k = min(range(self.n), key=lambda i: abs((self.ang[i] - t + math.pi) % TAU - math.pi))
        return self.L * k / self.n

    def radius_at(self, th):
        """Distance from the centre to the outline along angle th (the star is star-shaped round its centre)."""
        k = min(range(0, self.n, 4), key=lambda i: abs((self.ang[i] - th + math.pi) % TAU - math.pi))
        return self.rad[k]


def star_pts(R, rot=0.0, k=0.52):
    """Hexagram outline: 6 tips at radius R (first tip at angle rot), notches at R*k (k=1/sqrt3 for a true star)."""
    pts = []
    for i in range(12):
        a = rot + TAU * i / 12
        r = R if i % 2 == 0 else R * k
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def star_pts_bay(R, rot=0.0, k=0.52, w=170.0, front=0.87):
    """Star outline with an entrance bay filling the front notch (-Y): the notch is replaced by a straight front
    face of half-width w at y = -front*R (in line with the two tips), joined to the star faces by short side walls.
    The front corners are doubled so the face stays straight (no rounding), so a door sits centred between the points."""
    pts = star_pts(R, rot, k)
    i = 9  # the notch at 270 degrees (tips at 0, 60, ...)
    t0, n0, t1 = pts[8], pts[9], pts[10]

    def on_face(a, b, x):
        u = (x - a[0]) / (b[0] - a[0])
        return (x, a[1] + (b[1] - a[1]) * u)

    yf = -front * R
    bay = [on_face(t0, n0, -w), (-w, yf), (-w, yf), (w, yf), (w, yf), on_face(n0, t1, w)]
    return pts[:i] + bay + pts[i + 1:]


def bay_hood(pc, w, yf, yb, z0, rise):
    """A steep slate hood over an entrance bay: ridge along y from the front gable (y = yf) back into the wall above
    (y = yb), marble gable end with a pointed trefoil light, braided marble ridge and a gold finial on the point."""
    rng = pc.rng
    over = 30.0
    half = w + over
    ang = math.atan2(rise, half)
    ey = Vector((0, 1, 0))
    y0, y1 = yf - over, yb
    for side in (-1, 1):
        d = Vector((side * math.cos(ang), 0, -math.sin(ang)))  # down the slope
        nrm = ey.cross(d) * side
        if nrm.z < 0:
            nrm = -nrm
        ridge = Vector((0, 0, z0 + rise))
        Ls = math.hypot(half, rise) + 8
        a0, a1 = ridge + Vector((0, y0, 0)), ridge + Vector((0, y1, 0))
        b0, b1 = a0 + d * Ls, a1 + d * Ls
        vs = [pc.v(p) for p in (a0, a1, b1, b0)] + [pc.v(p - nrm * 6) for p in (a0, a1, b1, b0)]
        for idx in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (0, 4, 5, 1), (3, 2, 6, 7)):
            try:
                pc.bm.faces.new([vs[i] for i in idx]).material_index = ROOF
            except ValueError:
                pass
        pc.fix_since_mark()
        rot = Matrix((ey, d, nrm)).transposed().to_4x4()
        rows = int(Ls / 27)
        for r in range(rows):
            u = Ls - (r + 0.5) * 27 - 4
            y = y0 + (12 if r % 2 else 0)
            while y < y1 - 6:
                wdt = rng.uniform(20, 27)
                yy = min(y1, y + wdt)
                c = ridge + d * u + Vector((0, (y + yy) / 2, 0)) + nrm * (2.2 + rng.uniform(-0.4, 0.6))
                block(pc, ROOF, c, (yy - y - 1.4, 32, 3.2), bevel=1.0, lump=0.25, res=40, rotm=rot @ Matrix.Rotation(rng.uniform(-0.04, 0.04), 4, "Z"), chips=0.6)
                y = yy
        for _ in range(6):  # a little moss
            c = ridge + d * rng.uniform(30, Ls - 20) + Vector((0, rng.uniform(y0 + 20, y1 - 20), 0)) + nrm * 5
            leaf_cluster(pc, c, nrm + Vector((0, 0, 0.6)), count=5, size=10, spread=1.4)
        pc.hull_pts([tuple(p) for p in (a0, a1, b0, b1, a0 - nrm * 8, a1 - nrm * 8, b0 - nrm * 8, b1 - nrm * 8)])
    # marble gable end, set just behind the eave, with a pointed light cut as a recess frame
    gy = yf + 4
    tri = [(-w - 6, z0 - 2), (w + 6, z0 - 2), (0, z0 + rise * (w + 6) / half - 2)]
    fv = [pc.v((x, gy - 14, z)) for x, z in tri] + [pc.v((x, gy + 30, z)) for x, z in tri]
    for idx in ((0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)):
        try:
            pc.bm.faces.new([fv[i] for i in idx]).material_index = WALL
        except ValueError:
            pass
    pc.fix_since_mark()
    lr = min(36.0, rise * 0.22)
    lc = z0 + rise * 0.36
    ring = [(lr * math.sin(TAU * j / 24), gy - 18, lc + lr * math.cos(TAU * j / 24)) for j in range(25)]
    tube(pc, ring, [5.0] * 25, seg=8, mat=WALL)
    for j in range(3):  # trefoil inside the round light
        a = TAU * j / 3
        c = (lr * 0.42 * math.sin(a), gy - 18, lc + lr * 0.42 * math.cos(a))
        tube(pc, [(c[0] + lr * 0.4 * math.sin(TAU * q / 16), c[1], c[2] + lr * 0.4 * math.cos(TAU * q / 16)) for q in range(17)], [2.6] * 17, seg=6, mat=WALL)
    braid(pc, line_pts((0, y0 - 6, z0 + rise + 5), (0, y1, z0 + rise + 5), 24), 7.0, n=3, turns=3, sr=5.0)  # ridge
    for side in (-1, 1):  # marble bargeboards down the gable edges, curling at the eaves
        e = Vector((side * half, y0 - 2, z0 - 2 - over * rise / half * 0))
        tip = Vector((0, y0 - 4, z0 + rise + 2))
        pts = [tip.lerp(e, t) for t in [j / 12 for j in range(13)]]
        pts.append(e + Vector((side * 14, -6, 10)))
        tube(pc, pts, [8.0] * 13 + [3.0], seg=8, mat=WALL)
    pc.push(Matrix.Translation((0, y0 - 6, 0)))
    finial(pc, z0 + rise + 2, 9, 130)
    pc.pop()


def star_face_mids(loop, R, rot):
    """Arc positions of the middle of each of the 12 straight faces: half-way along the outline between the
    corner (tip or notch) before it and the one after it, so every opening sits centred on its face."""
    vs = [loop.s_of(math.degrees(rot + TAU * i / 12)) for i in range(12)]
    out = []
    for i in range(12):
        s0, s1 = vs[i], vs[(i + 1) % 12]
        if s1 < s0:
            s1 += loop.L
        out.append(((s0 + s1) / 2) % loop.L)
    return out


def poly_slab(pc, loop, z0, z1, inset, mat, hole=0.0):
    """A floor slab following the plan (inset from the outline), as a fan round the centre (or a ring round a hole)."""
    N = 240
    rim = []
    for i in range(N):
        p, nn = loop.pn(loop.L * i / N)
        rim.append((p[0] - nn[0] * inset, p[1] - nn[1] * inset))
    bm = pc.bm
    for z in (z0, z1):
        pass
    top = [pc.v((x, y, z1)) for x, y in rim]
    bot = [pc.v((x, y, z0)) for x, y in rim]
    if hole > 0:
        it = [pc.v((hole * math.cos(TAU * i / N), hole * math.sin(TAU * i / N), z1)) for i in range(N)]
        ib = [pc.v((hole * math.cos(TAU * i / N), hole * math.sin(TAU * i / N), z0)) for i in range(N)]
    else:
        ct, cb = pc.v((0, 0, z1)), pc.v((0, 0, z0))
    for i in range(N):
        j = (i + 1) % N
        quads = [(bot[i], bot[j], top[j], top[i])]
        if hole > 0:
            quads += [(top[i], top[j], it[j], it[i]), (bot[j], bot[i], ib[i], ib[j]), (it[i], it[j], ib[j], ib[i])]
        else:
            quads += [(ct, top[i], top[j]), (cb, bot[j], bot[i])]
        for q in quads:
            try:
                fc = bm.faces.new(q)
                fc.material_index = mat
            except ValueError:
                pass
    pc.fix_since_mark()


def star_hulls(pc, R, z0, z1, rot):
    for i in range(12):
        a0, a1 = rot + TAU * i / 12, rot + TAU * (i + 1) / 12
        r0 = (R if i % 2 == 0 else R * 0.52) - 30
        r1 = (R if (i + 1) % 2 == 0 else R * 0.52) - 30
        pc.hull_pts([(0, 0, z0), (0, 0, z1)] + [(r * math.cos(a), r * math.sin(a), z) for r, a in ((r0, a0), (r1, a1)) for z in (z0, z1)])


STAR_ROT = 0.0  # tips at 0, 60, ... degrees; a notch faces the front (-Y)


def make_star_building(name, R, kind, H=G):
    """A six-pointed star building of living marble (tips at radius R), stacking every 400. kind: base (doorway in
    a front face, roots at the tips), mid (a window in every face), plain. Wood floor at the top with a stair well.
    Roof_Star_* of the same size sits on top."""
    pc = Piece(name)
    big = R > 450
    bw, bf = (170.0, 0.87) if big else (115.0, 0.92)
    bay = kind == "base"
    loop = PolyLoop(star_pts_bay(R, STAR_ROT, w=bw, front=bf) if bay else star_pts(R, STAR_ROT))
    mids = star_face_mids(loop, R, STAR_ROT)
    lancet = dict(half=40 if big else 26, spring=250 if big else 220, rk=1.8, sill=120)
    openings = []
    if bay:  # the door, centred on the entrance bay between the two front points
        openings.append(dict(s=loop.s_of(-90.0), half=70 if big else 52, spring=230 if big else 180, rk=1.45, sill=0))
    for i, sm in enumerate(mids):
        if bay and i in (8, 9):  # the two faces the bay cuts into
            continue
        if kind != "plain" or i % 2 == 0:
            openings.append(dict(lancet, s=sm))
    T = 60.0 if big else 44.0
    grown_wall(pc, loop, H, T, openings, core_mat=WALL, strand_gap=17.0, periodic=True, planters=big)
    for i in range(6):  # tip buttresses: twisted marble ribs up every point
        a = STAR_ROT + TAU * i / 6
        r = loop.radius_at(a) + T / 2 - 2
        c = [(r * math.cos(a), r * math.sin(a), z) for z in [H * j / 20 for j in range(21)]]
        braid(pc, c, 9.0 if big else 6.0, n=3, turns=1.0, sr=8.0 if big else 6.0, phase=i)
        if kind == "base":
            rr = []
            for j in range(10):
                t = j / 9
                rr.append(((r + 140 * t) * math.cos(a + 0.1 * math.sin(t * 3)), (r + 140 * t) * math.sin(a + 0.1 * math.sin(t * 3)), 70 * (1 - t) ** 2 - 4 * t))
            tube(pc, rr, [16 * (1 - t) + 3 for t in [j / 9 for j in range(10)]], seg=8)
    if kind == "base":
        poly_slab(pc, loop, 0, 14, T / 2 - 2, TIM)
    poly_slab(pc, loop, H - 14, H, T / 2 - 2, TIM, hole=150.0 if big else 0.0)
    hull_ring(pc, loop, H, openings, T, n=48)
    star_hulls(pc, R - T / 2, H - 14, H, STAR_ROT)
    if bay:
        yf = -bf * R
        pc.hull_box(-bw, bw, yf, -R * 0.4, H - 14, H)
        bay_hood(pc, bw, yf, -R * 0.52 + 20, H, (bw + 30) * 1.25)
    return pc.finish("Houses" if big else "Towers")


def make_star_roof(name, R, z0=G):
    """A star spire roof for the star buildings: six ridged points sweeping up to a slender needle, slate leaves,
    marble ridge ribs on the points and in the notches, gold finial. Carries its own 400 lift like the other roofs."""
    pc = Piece(name)
    loop = PolyLoop(star_pts(R + 40, STAR_ROT))
    Ro = R + 40
    hk = max(1.0, (Ro / 462.0) ** 0.8)
    table = [loop.radius_at(TAU * i / 360) / Ro for i in range(360)]

    def sf(th):
        f = (th % TAU) / TAU * 360
        i = int(f) % 360
        t = f - int(f)
        return table[i] * (1 - t) + table[(i + 1) % 360] * t

    base = dome_surface(Ro, Ro, z0, 900 * hk, 52, 2.0, 0.08)

    def P(th, sv):
        q = base(th, sv)
        k = sf(th) ** (1 - sv)  # the star shape fades into a round needle near the tip
        return Vector((q.x * k, q.y * k, q.z))

    dome_solid(pc, P, 12, K=240, M=40)
    dome_tiles(pc, P, Ro, Ro, cols=22.0)
    for i in range(12):  # ridge ribs up every point and every notch
        th = STAR_ROT + TAU * i / 12
        prev = None
        for j in range(0, 15):
            sv = min(0.985, j / 14)
            p = P(th, sv) + Vector((0, 0, 3))
            if prev is not None:
                seg_block(pc, WALL, prev, p, 11 if i % 2 == 0 else 7, 9, bevel=2.2, lump=0.4, res=40, chips=0.8)
            prev = p
        if i % 2 == 0:  # an up-curled leaf tip at each point
            p0 = P(th, 0.0)
            d = Vector((math.cos(th), math.sin(th), 0))
            tube(pc, [p0, p0 + d * 30 + Vector((0, 0, 20)), p0 + d * 44 + Vector((0, 0, 60))], [10, 7, 2], seg=8, mat=WALL)
            finial(pc, (p0 + d * 44).z + 50, 6, 60)
    finial(pc, P(0, 0.995).z - 6, 16, 240)
    pc.hull_box(-Ro * 0.6, Ro * 0.6, -Ro * 0.6, Ro * 0.6, z0, z0 + 30)
    return pc.finish("Roofs")



def make_hollow_platform(name="SM_Elf_Hollow_Tree_Platform"):
    """Top of a hollow tree that flares out into a big round deck (R=700) at +400, held by braided branches.
    House_Hall_Shell (1200x800) or House_Small_Shell sit on the deck; a railing runs round its edge."""
    pc = Piece(name)
    pc.marble = True
    rng = pc.rng
    H = float(G)
    Rf = 700.0
    loop = Loop(HR, HR, 1080)
    openings = [dict(half=34, spring=235, rk=1.8, sill=130, s=loop.s_of(d)) for d in (-60, 60, 180)]
    grown_wall(pc, loop, H - 14, HT, openings, core_mat=TIM, strand_gap=17.0, periodic=True, planters=False)
    trunk_ribs(pc, loop, H - 40, openings)
    inner_fibres(pc, HT, H - 14, openings, loop)
    for k in range(16):  # strands peel off the trunk and sweep out under the deck
        a = TAU * (k + rng.uniform(-0.2, 0.2)) / 16
        c = []
        for i in range(18):
            t = i / 17
            r = HR + 20 + (Rf - 40 - HR - 20) * t ** 1.1
            c.append(Vector((r * math.cos(a + 0.15 * t), r * math.sin(a + 0.15 * t), 60 + (H - 40 - 60) * math.sin(t * math.pi / 2))))
        braid(pc, c, 14.0 * (1.2 - 0.4 * (k % 2)), n=3, turns=1.8, sr=12.0, phase=a)
        if k % 2 == 0:
            leaf_cluster(pc, c[12] + Vector((0, 0, -14)), Vector((math.cos(a), math.sin(a), -0.6)), count=10, size=22)
    dl = Loop(Rf, Rf, 1080)
    n = 180
    for i in range(n):  # deck planks, radial, with a stair well in the middle
        wedge(pc, dl, dl.L * i / n + 0.5, dl.L * (i + 1) / n - 0.5, H - 14, H, -(Rf - 175), 0, TIM)
    ring = [((Rf + 2) * math.cos(TAU * i / 90), (Rf + 2) * math.sin(TAU * i / 90), H - 8) for i in range(91)]
    braid(pc, ring, 8.0, n=3, turns=30, sr=7.0)
    railing(pc, [((Rf - 12) * math.cos(TAU * i / 72), (Rf - 12) * math.sin(TAU * i / 72), 0) for i in range(73)], z0=H)
    hull_ring(pc, loop, H - 14, openings, HT)
    for i in range(12):
        a0, a1 = TAU * i / 12, TAU * (i + 1) / 12
        pc.hull_pts([(r * math.cos(a), r * math.sin(a), z) for r in (175, Rf) for a in (a0, a1) for z in (H - 14, H)])
    return pc.finish("Trees")


def make_hollow_crown(name="SM_Elf_Hollow_Tree_Crown", A=HR, B=HR):
    """Caps a hollow tree: the wall breaks up into great braided limbs that fork into a leafy canopy."""
    pc = Piece(name)
    rng = pc.rng
    loop = Loop(A, B, 1440)
    grown_wall(pc, loop, 160.0, HT, [], core_mat=TIM, strand_gap=17.0, periodic=False, planters=False)
    trunk_ribs(pc, loop, 190.0, [], taper=True)
    inner_fibres(pc, HT, 160.0, [], loop)
    nl = 10 if A <= HR + 1 else 14
    for k in range(nl):
        a = TAU * (k + rng.uniform(-0.2, 0.2)) / nl
        reach, rise = rng.uniform(380, 620), rng.uniform(380, 640)
        c = []
        for i in range(20):
            t = i / 19
            ex, ey = A - 10 + reach * t ** 1.3, B - 10 + reach * t ** 1.3
            c.append(Vector((ex * math.cos(a + 0.25 * t), ey * math.sin(a + 0.25 * t), 120 + rise * math.sin(t * math.pi * 0.6))))
        braid(pc, c, 34.0, n=4, turns=1.4, sr=27.0, rfn=lambda u: 1.0 - 0.6 * u, phase=a)
        for tt in (0.55, 0.8, 1.0):  # forks with leaf clusters
            q = c[int(tt * 19)]
            for side in (-1, 1):
                d = Vector((math.cos(a + side * 0.6), math.sin(a + side * 0.6), 0.5)).normalized()
                tip = q + d * rng.uniform(90, 170)
                tube(pc, [q, q + d * 50, tip], [16, 11, 4], seg=7)
                for _ in range(3):
                    leaf_cluster(pc, tip + Vector((rng.uniform(-70, 70), rng.uniform(-70, 70), rng.uniform(-20, 60))),
                                 Vector((d.x, d.y, 0.8)), count=40, size=42, spread=1.3)
    hull_ring(pc, loop, 160.0, [], HT)
    return pc.finish("Trees")


def make_hollow_branch_deck(name="SM_Elf_Hollow_Tree_Branch_Deck"):
    """A great limb growing out of a hollow tree, carrying a round deck (R=420) for a tree house. Pivot = trunk centre at
    a 400 level: drop it on any Hollow_Tree piece and turn it; the deck top is at +400, centred 880 out along +X.
    House_Small_Shell, Floor_800x800 and the 800x800 roofs fit on the deck (shell centre = deck centre)."""
    pc = Piece(name)
    pc.marble = True
    rng = pc.rng
    H = float(G)
    cx, Rd = 880.0, 420.0
    for k, (dy, z0, r0) in enumerate(((0, 120, 30.0), (-90, 40, 18.0), (90, 40, 18.0), (0, -120, 22.0))):
        c = []
        for i in range(18):
            t = i / 17
            x = HR + 10 + (cx - 120 - HR) * t
            c.append(Vector((x, dy * (1 - t) + 30 * math.sin(t * 3 + k), z0 + (H - 40 - z0) * math.sin(t * math.pi / 2) ** 1.4)))
        braid(pc, c, r0, n=4, turns=1.6, sr=r0 * 0.8, rfn=lambda u: 1.0 - 0.3 * u, phase=k)
    for k in range(10):  # branches spread out under the deck
        a = TAU * k / 10
        c = [Vector((cx + r * math.cos(a), r * math.sin(a), H - 40 - 70 * (1 - r / Rd) ** 2)) for r in [Rd * 0.95 * i / 9 for i in range(10)]]
        braid(pc, c, 9.0, n=3, turns=1.2, sr=8.0, phase=a)
        if k % 2:
            leaf_cluster(pc, c[-2] + Vector((0, 0, -10)), Vector((math.cos(a), math.sin(a), -0.5)), count=10, size=22)
    dl = Loop(Rd, Rd, 720)
    pc.push(Matrix.Translation((cx, 0, 0)))
    n = 120
    for i in range(n):
        wedge(pc, dl, dl.L * i / n + 0.5, dl.L * (i + 1) / n - 0.5, H - 14, H, -Rd + 2, 0, TIM)
    ring = [((Rd + 2) * math.cos(TAU * i / 60), (Rd + 2) * math.sin(TAU * i / 60), H - 8) for i in range(61)]
    braid(pc, ring, 7.0, n=3, turns=20, sr=6.0)
    pc.pop()
    for i in range(8):
        a0, a1 = TAU * i / 8, TAU * (i + 1) / 8
        pc.hull_pts([(cx + r * math.cos(a), r * math.sin(a), z) for r in (1, Rd) for a in (a0, a1) for z in (H - 14, H)])
    pc.hull_box(HR - 20, cx - Rd, -40, 40, H - 60, H)
    return pc.finish("Trees")


def make_knot_window(name="SM_Elf_Knot_Window"):
    """A round knot window grown into the wood: swirling rings of strands, tracery and glass. Stick it on any grown wall; faces -y."""
    pc = Piece(name)
    rng = pc.rng
    R = 62.0
    for k in range(5):
        rr = R + 10 + k * 9
        ph = rng.uniform(0, TAU)
        sweep = TAU * rng.uniform(0.9, 1.4)
        pts = [((rr + 6 * math.sin(4 * t)) * math.cos(ph + t), -(6 + k * 2), (rr + 6 * math.sin(4 * t)) * math.sin(ph + t) * 1.25)
               for t in [sweep * i / 40 for i in range(41)]]
        tube(pc, pts, [5.5 - k * 0.5] * 41, seg=8, wobble=0.12)
    tube(pc, [(R * math.cos(TAU * i / 30), -4, R * 1.25 * math.sin(TAU * i / 30)) for i in range(31)], [5] * 31, seg=8, mat=WALL, wobble=0)
    for k in range(6):  # spokes and an inner eye
        a = TAU * k / 6
        tube(pc, [(16 * math.cos(a), -2, 20 * math.sin(a)), (R * math.cos(a), -2, R * 1.25 * math.sin(a))], [2.2, 2.2], seg=6, mat=WALL, wobble=0)
    tube(pc, [(16 * math.cos(TAU * i / 16), -2, 20 * math.sin(TAU * i / 16)) for i in range(17)], [2.4] * 17, seg=6, mat=WALL, wobble=0)
    for i in range(16):  # glass disc in slices
        z0, z1 = -R * 1.25 + 2.5 * R * i / 16, -R * 1.25 + 2.5 * R * (i + 1) / 16
        zc = (z0 + z1) / 2
        hw = R * math.sqrt(max(0.0, 1 - (zc / (R * 1.25)) ** 2))
        if hw > 2:
            box(pc, (-hw, 0, z0), (hw, 1, z1), GLASS)
    return pc.finish("Walls")


def make_ivy(name="SM_Elf_Ivy_Drape"):
    """Ivy hanging from a ledge or eave (pivot at the top edge, hangs down toward -z, in front of -y)."""
    pc = Piece(name)
    rng = pc.rng
    for k in range(9):
        x = -160 + 320 * (k + rng.uniform(0.2, 0.8)) / 9
        L = rng.uniform(140, 320)
        pts = [(x + 10 * math.sin(i * 0.7 + k), -4 - 3 * math.sin(i * 0.5), -L * i / 16) for i in range(17)]
        tube(pc, pts, [2.2 - 1.6 * i / 16 for i in range(17)], seg=5, wobble=0.1)
        for i in range(1, 17, 2):
            leaf_cluster(pc, pts[i], (rng.uniform(-0.3, 0.3), -1, -0.4), count=4, size=13, spread=1.1)
    return pc.finish("Clutter")



def knot_window(pc, cx, cz, R, y=0.0, mirror=False):
    """Round window in a knot of swirling strands, with marble spokes and glass, centred (cx, cz), facing -y (or +y if mirror)."""
    rng = pc.rng
    f = 1 if mirror else -1
    zs = 1.18
    for k in range(5):
        rr = R + 10 + k * 9
        ph = rng.uniform(0, TAU)
        sweep = TAU * rng.uniform(0.9, 1.4)
        pts = [(cx + (rr + 6 * math.sin(4 * t)) * math.cos(ph + t), y + f * (6 + k * 2), cz + (rr + 6 * math.sin(4 * t)) * math.sin(ph + t) * zs)
               for t in [sweep * i / 40 for i in range(41)]]
        tube(pc, pts, [5.5 - k * 0.5] * 41, seg=8, wobble=0.12)
    tube(pc, [(cx + R * math.cos(TAU * i / 30), y + f * 4, cz + R * zs * math.sin(TAU * i / 30)) for i in range(31)], [5] * 31, seg=8, mat=WALL, wobble=0)
    for k in range(6):
        a = TAU * k / 6
        tube(pc, [(cx + 16 * math.cos(a), y + f * 2, cz + 19 * math.sin(a)), (cx + R * math.cos(a), y + f * 2, cz + R * zs * math.sin(a))], [2.2, 2.2], seg=6, mat=WALL, wobble=0)
    tube(pc, [(cx + 16 * math.cos(TAU * i / 16), y + f * 2, cz + 19 * math.sin(TAU * i / 16)) for i in range(17)], [2.4] * 17, seg=6, mat=WALL, wobble=0)
    for i in range(16):
        z0, z1 = cz - R * zs + 2 * R * zs * i / 16, cz - R * zs + 2 * R * zs * (i + 1) / 16
        zc = (z0 + z1) / 2
        hw = R * math.sqrt(max(0.0, 1 - ((zc - cz) / (R * zs)) ** 2))
        if hw > 2:
            box(pc, (cx - hw, -0.5, z0), (cx + hw, 0.5, z1), GLASS)


# ---------------------------------------------------------------- v9: more grown pieces
def make_gable_door(name="SM_Elf_Gable_Wall_Door_400"):
    """Entrance gable: 400 wide, apex 920, tall pointed double door with a sunburst head. Pivot bottom centre."""
    pc = Piece(name)
    W = float(G)
    top = lambda x: G + 520 * (1 - abs(x) / (W / 2))
    grown_facade(pc, W, top, dict(half=78, sill=0, spring=250, rk=1.25), rake=True, style="door")
    knot_window(pc, 0, 640, 44, -22)
    pc.hull_box(-W / 2, -80, -20, 20, 0, G)
    pc.hull_box(80, W / 2, -20, 20, 0, G)
    pc.hull_pts([(x, y, z) for x, z in ((-W / 2, G), (W / 2, G), (0, G + 520)) for y in (-20, 20)])
    return pc.finish("Walls")


def make_gable_800(name="SM_Elf_Gable_Wall_800"):
    """A great-hall gable: 800 wide, eaves at 400, apex 1300, a huge five-light gothic window."""
    pc = Piece(name)
    W = 2.0 * G
    top = lambda x: G + 900 * (1 - abs(x) / (W / 2))
    grown_facade(pc, W, top, dict(half=190, sill=90, spring=520, rk=1.2), rake=True, style="big")
    pc.hull_box(-W / 2, -192, -20, 20, 0, G)
    pc.hull_box(192, W / 2, -20, 20, 0, G)
    pc.hull_pts([(x, y, z) for x, z in ((-W / 2, G), (W / 2, G), (0, G + 900)) for y in (-20, 20)])
    return pc.finish("Walls")


def make_knot_wall(name="SM_Elf_Wall_Grown_Knot"):
    pc = Piece(name)
    grown_facade(pc, float(G), lambda x: G, dict(half=62, sill=110, spring=190, rk=0.6), style="knot")
    pc.hull_box(-G / 2, G / 2, -20, 20, 0, G)
    return pc.finish("Walls")


def make_gable_roof_800(name="SM_Elf_Roof_Gable_800"):
    """Great-hall wing roof: walls at y = +-400, ridge at 900, tiles every 400 along x. Pivot = wall top centre."""
    return make_gable_roof(name, half=400.0, rise=900.0)


def make_stairs_grown(name="SM_Elf_Stairs_Grown_200"):
    """Root-shelf steps (same footprint as Stairs_Narrow: 200 wide, 600 run, 400 rise, starts at x=0) with grown railings."""
    pc = Piece(name)
    rng = pc.rng
    steps, rise, run, wdt = 20, 20.0, 30.0, 200.0
    for i in range(steps):
        x0 = i * run
        block(pc, TIM, (x0 + run / 2 + 2, 0, (i + 1) * rise - 5), (run + 5, wdt - 20, 10), bevel=2.5, lump=0.5, res=20, wonky=0.6, chips=0.4)
    for sy in (-1, 1):  # two great roots carry the steps
        c = [Vector((t * steps * run, sy * (wdt / 2 - 14), t * steps * rise - 18 - 30 * math.sin(math.pi * t))) for t in [i / 30 for i in range(31)]]
        braid(pc, c, 12.0, n=3, turns=5, sr=10.0, phase=sy)
        yy = sy * (wdt / 2 - 6)
        posts = [i * run for i in range(0, steps + 1, 4)]
        for x in posts:
            zb = x / run * rise
            braid(pc, line_pts((x, yy, zb), (x, yy, zb + 100), 10), 3.2, n=3, turns=1.0, sr=2.6, phase=x)
            leaf_cluster(pc, (x, yy, zb + 102), (0, 0, 1), count=3, size=10)
        braid(pc, [Vector((x, yy, x / run * rise + 96)) for x in range(0, steps * int(run) + 1, 30)], 3.0, n=2, turns=8, sr=3.0)
        for a0, a1 in zip(posts, posts[1:]):
            m = (a0 + a1) / 2
            tube(pc, [(m - 40, yy, (m - 40) / run * rise + 40), (m, yy, m / run * rise + 75), (m + 40, yy, (m + 40) / run * rise + 40)], [2.0, 2.0, 2.0], seg=6)
    pc.hull_pts([(x, y, z) for x in (0, steps * run) for y in (-wdt / 2, wdt / 2) for z in (0, (x / run) * rise)])
    return pc.finish("Stairs")


def make_floor_grown(name="SM_Elf_Floor_Grown_400"):
    """A 400 x 400 plank floor on braided joists; tiles every 400. Pivot = centre of the top."""
    pc = Piece(name)
    plank_deck(pc, -G / 2, G / 2, lambda x: -G / 2, lambda x: G / 2)
    for y in (-150, 0, 150):
        braid(pc, line_pts((-G / 2, y, -22), (G / 2, y, -22), 24), 7.0, n=2, turns=2.5, sr=7.0, phase=y)
    pc.hull_box(-G / 2, G / 2, -G / 2, G / 2, -10, 0)
    return pc.finish("Houses")


def make_arbor(name="SM_Elf_Arbor_400"):
    """A walk-through arbor 400 long: three pointed arches of twisted wood joined by vines and leaves. Pivot ground centre."""
    pc = Piece(name)
    rng = pc.rng
    for x in (-180, 0, 180):
        for y in (-130, 130):
            tree_pillar(pc, x, y, 250, R=7.0, strands=3, roots=False)
        pts = [Vector((x, yy, zz)) for yy, zz in pointed_arch(0, 250, 130, 1.1, 12)]
        braid(pc, pts, 6.0, n=3, turns=3, sr=4.5)
    for y in (-130, -60, 0, 60, 130):  # vines along the top
        zz = 250 + (1.1 * math.sqrt(max(0.0, 260 ** 2 - (abs(y) + 130) ** 2)))
        tube(pc, [(x, y, zz + 6 + 8 * math.sin(x * 0.03)) for x in range(-200, 201, 25)], [3.0] * 17, seg=6)
        for x in range(-190, 191, 38):
            leaf_cluster(pc, (x + rng.uniform(-8, 8), y, zz + 8), (0, 0, 1), count=6, size=15, spread=1.4)
            if rng.random() < 0.3:
                block(pc, BAN, (x, y, zz + 2), (6, 6, 6), bevel=2.5, lump=0.5, res=4)
    for x in (-180, 0, 180):
        for y in (-130, 130):
            pc.hull_box(x - 9, x + 9, y - 9, y + 9, 0, 250)
    return pc.finish("Arches")


def make_lamp_grown(name="SM_Elf_Lamp_Grown"):
    """A curled sapling post holding a glass seed-pod lantern. Pivot ground."""
    pc = Piece(name)
    tree_pillar(pc, 0, 0, 260, R=6.0, strands=3)
    c = [Vector((0, 0, 255)), Vector((8, 0, 300)), Vector((40, 0, 330)), Vector((72, 0, 318)), Vector((80, 0, 292))]
    braid(pc, c, 4.0, n=2, turns=2, sr=3.5)
    pod = [(0.1, 0), (9, 4), (14, 16), (13, 30), (8, 40), (0.1, 44)]
    lathe(pc, [(r, 250 - z) for r, z in pod], 16, GLASS, cx=80)
    for k in range(6):  # wooden ribs cage the pod
        a = TAU * k / 6
        tube(pc, [(80 + r * 1.08 * math.cos(a), r * 1.08 * math.sin(a), 250 - z) for r, z in pod], [1.2] * 6, seg=5, wobble=0)
    tube(pc, [(80, 0, 292), (80, 0, 250)], [1.5, 1.5], seg=5)
    leaf_cluster(pc, (40, 0, 330), (0, 0, 1), count=6, size=14)
    pc.hull_box(-8, 8, -8, 8, 0, 260)
    return pc.finish("Clutter")


def make_bench_grown(name="SM_Elf_Bench_Grown"):
    """A bench grown from two root loops with a plank seat and a curling back. Pivot ground centre, faces -y."""
    pc = Piece(name)
    for x in (-80, 80):
        tube(pc, [(x, 30, 0), (x, 26, 30), (x, 0, 44), (x, -26, 30), (x, -30, 0)], [7, 6, 6, 6, 7], seg=8)
        tube(pc, [(x, 22, 44), (x, 30, 80), (x, 36, 110), (x + (12 if x < 0 else -12), 30, 122)], [5, 4.5, 4, 3], seg=7)
    plank_deck(pc, -100, 100, lambda x: -24, lambda x: 24, z=50, w=16, thick=6)
    braid(pc, line_pts((-100, 30, 100), (100, 30, 100), 20), 4.0, n=2, turns=4, sr=4.0)
    for x in range(-90, 91, 30):
        tube(pc, arch_between((x - 15, 30), (x + 15, 30), 50, 1.0, 5), [1.8] * 11, seg=5)
    pc.hull_box(-100, 100, -30, 30, 0, 50)
    return pc.finish("Clutter")


def make_planter_grown(name="SM_Elf_Planter_Grown"):
    """A woven root basket full of leaves and blossoms. Pivot ground centre."""
    pc = Piece(name)
    rng = pc.rng
    for k in range(10):  # woven ring rows
        z = 6 + k * 6
        r = 42 + k * 1.6
        ph = rng.uniform(0, TAU)
        tube(pc, [((r + 2.5 * math.sin(8 * TAU * i / 48 + k)) * math.cos(TAU * i / 48 + ph), (r + 2.5 * math.sin(8 * TAU * i / 48 + k)) * math.sin(TAU * i / 48 + ph), z)
                  for i in range(49)], [3.2] * 49, seg=6, wobble=0.08)
    lathe(pc, [(0.1, 2), (40, 2), (42, 58), (0.1, 58)], 24, TIM)
    for k in range(9):
        a, r = rng.uniform(0, TAU), rng.uniform(0, 34)
        leaf_cluster(pc, (r * math.cos(a), r * math.sin(a), 60), (math.cos(a) * 0.5, math.sin(a) * 0.5, 1), count=9, size=20, spread=1.3)
        for _ in range(3):
            block(pc, BAN, (r * math.cos(a) + rng.uniform(-12, 12), r * math.sin(a) + rng.uniform(-12, 12), 70 + rng.uniform(0, 20)), (6, 6, 6), bevel=2.5, lump=0.5, res=4)
    pc.hull_box(-50, 50, -50, 50, 0, 60)
    return pc.finish("Clutter")


def make_banner_grown(name="SM_Elf_Banner_Grown"):
    """A tall twisted sapling pole with a curling crossbar and a long pointed banner. Pivot ground."""
    pc = Piece(name)
    tree_pillar(pc, 0, 0, 420, R=6.0, strands=3)
    braid(pc, [Vector((x, 0, 400 + 10 * math.sin(x * 0.04))) for x in range(-10, 121, 10)], 3.0, n=2, turns=3, sr=3.0)
    for i in range(16):  # the banner as thin strips with a gentle wave and a pointed tail
        z0, z1 = 395 - i * 17, 395 - (i + 1) * 17
        w = 90 if i < 11 else 90 * (16 - i) / 5
        x0 = 18 + (90 - w) / 2
        box(pc, (x0, -1.2 + 3 * math.sin(i * 0.6), z1), (x0 + w, 1.2 + 3 * math.sin(i * 0.6), z0), BAN)
    pc.hull_box(-8, 8, -8, 8, 0, 420)
    return pc.finish("Clutter")



def bake_shade(bm):
    """Per-vertex shading baked into colour attribute "Shade" (exported to FBX as vertex colour):
    R = crevice light (low in hollows and near the ground), G = worn convex edges, B = moss/grime mask
    (up-facing, low, and hollow). An Unreal material can multiply by R, lighten by G and blend moss by B."""
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    n = len(bm.verts)
    curv = [0.0] * n
    for v in bm.verts:
        if not v.link_edges:
            continue
        acc = 0.0
        for e in v.link_edges:
            d = e.other_vert(v).co - v.co
            ln = d.length
            if ln > 1e-6:
                acc += v.normal.dot(d) / ln
        curv[v.index] = acc / len(v.link_edges)  # >0 concave, <0 convex
    for _ in range(2):
        nxt = curv[:]
        for v in bm.verts:
            if v.link_edges:
                nxt[v.index] = 0.5 * curv[v.index] + 0.5 * sum(curv[e.other_vert(v).index] for e in v.link_edges) / len(v.link_edges)
        curv = nxt
    zmin = min((v.co.z for v in bm.verts), default=0.0)
    lay = bm.loops.layers.color.new("Shade")
    vals = []
    for v in bm.verts:
        c = curv[v.index]
        h = v.co.z - zmin
        ground = max(0.0, 1 - h / 60.0)
        r = max(0.0, min(1.0, 1.0 - 2.2 * max(0.0, c) - 0.35 * ground))
        g = max(0.0, min(1.0, 2.5 * max(0.0, -c - 0.05)))
        up = max(0.0, v.normal.z)
        b = max(0.0, min(1.0, 0.55 * up ** 2 + 1.6 * max(0.0, c) + 0.5 * ground))
        vals.append((r, g, b, 1.0))
    for f in bm.faces:
        for lp in f.loops:
            lp[lay] = vals[lp.vert.index]


# ---------------------------------------------------------------- v10: wall styles
def wall_core(pc, W, H, T, mat=TIM):
    box(pc, (-W / 2, -T / 2 + 6, 0), (W / 2, T / 2 - 6, H - 2), mat)


def top_rope(pc, W, H, R=12.0):
    braid(pc, line_pts((-W / 2, 0, H - 8), (W / 2, 0, H - 8), 30), R, n=2, turns=5, sr=R * 0.9, core=False)


def make_wall_woven(name="SM_Elf_Wall_Grown_Woven"):
    """Wattle: living upright stakes with thick withies woven over and under them. 400 x 400 x 40."""
    pc = Piece(name)
    rng = pc.rng
    W, H = float(G), float(G)
    wall_core(pc, W, H, 14)
    posts = [-W / 2 + 12 + (W - 24) * i / 6 for i in range(7)]
    for x in posts:
        braid(pc, line_pts((x, 0, 0), (x, 0, H), 20), 7.0, n=3, turns=1.0, sr=6.0, phase=x)
    z = 10.0
    row = 0
    while z < H - 22:
        rad = rng.uniform(5.5, 7.5)
        pts = []
        for i in range(len(posts) * 6 + 1):
            u = i / 6
            x = -W / 2 + 12 + (W - 24) * u / (len(posts) - 1)
            y = (12 + rad) * math.cos(math.pi * u + math.pi * row)
            pts.append((x, y, z + 2 * math.sin(i * 0.7 + row)))
        tube(pc, pts, [rad] * len(pts), seg=8, wobble=0.15)
        z += rad * 2 + 1.0
        row += 1
    top_rope(pc, W, H)
    for _ in range(6):
        leaf_cluster(pc, (rng.uniform(-W / 2, W / 2), rng.choice((-24, 24)), rng.uniform(40, 360)), (0, rng.choice((-1, 1)), 0.4), count=5, size=14)
    pc.hull_box(-W / 2, W / 2, -20, 20, 0, H)
    return pc.finish("Walls")


def make_wall_lattice(name="SM_Elf_Wall_Grown_Lattice"):
    """An open diamond trellis of crossing branches in a twisted frame, flowering. See-through."""
    pc = Piece(name)
    rng = pc.rng
    W, H = float(G), float(G)
    for x in (-W / 2 + 12, W / 2 - 12):
        tree_pillar(pc, x, 0, H, R=10.0, strands=4, roots=False)
    for z in (14, H - 14):
        braid(pc, line_pts((-W / 2, 0, z), (W / 2, 0, z), 30), 7.0, n=3, turns=6, sr=6.0, phase=z)
    gap = 56.0
    x0, x1, z0, z1 = -W / 2 + 22, W / 2 - 22, 22, H - 22
    for sgn in (1, -1):
        c = -(x1 - x0)
        while c < (z1 - z0):
            pts = []
            for i in range(25):
                t = i / 24
                x = x0 + (x1 - x0) * t
                z = z0 + c + (x - x0 if sgn > 0 else x1 - x)
                if z0 <= z <= z1:
                    pts.append((x, sgn * 3.0, z + 3 * math.sin(i)))
            if len(pts) > 2:
                tube(pc, pts, [3.4] * len(pts), seg=7, wobble=0.15)
            c += gap
    for _ in range(16):
        p = (rng.uniform(x0, x1), rng.choice((-6, 6)), rng.uniform(z0, z1))
        leaf_cluster(pc, p, (0, p[1] / 6, 0.5), count=6, size=14)
        if rng.random() < 0.6:
            block(pc, BAN, (p[0], p[1] * 1.6, p[2] + 6), (6, 6, 6), bevel=2.5, lump=0.5, res=4)
    pc.hull_box(-W / 2, W / 2, -10, 10, 0, H)
    return pc.finish("Walls")


def make_wall_marble_inlay(name="SM_Elf_Wall_Grown_Marble"):
    """Marble ashlar panels held in a frame of living wood: ribs rise from the ground and meet in pointed arches."""
    pc = Piece(name)
    rng = pc.rng
    W, H, T = float(G), float(G), 40.0
    box(pc, (-W / 2, -T / 2 + 8, 0), (W / 2, T / 2 - 8, H - 2), WALL)
    for side in (-1, 1):  # ashlar on both faces
        z = 0.0
        row = 0
        while z < H - 10:
            hgt = rng.uniform(38, 50)
            x = -W / 2 + (0 if row % 2 else rng.uniform(20, 40))
            if x > -W / 2:
                block(pc, WALL, ((-W / 2 + x) / 2, side * (T / 2 - 6), z + hgt / 2), (x + W / 2 - 1.5, 6, hgt - 1.5), bevel=2.0, lump=0.5, res=14, chips=1.0)
            while x < W / 2 - 1:
                x1 = min(W / 2, x + rng.uniform(55, 85))
                block(pc, WALL, ((x + x1) / 2, side * (T / 2 - 6), z + min(hgt, H - 2 - z) / 2), (x1 - x - 1.5, 6, min(hgt, H - 2 - z) - 1.5),
                      bevel=2.0, lump=0.5, res=14, chips=1.0)
                x = x1
            z += hgt
            row += 1
        out = side * (T / 2 + 6)
        for xs in ((-W / 2 + 10, 0), (0, W / 2 - 10)):  # two pointed wood frames per face
            ol = [(-W / 2 + 10 if xs[0] < 0 else 10, 0)]
            ol = opening_outline((xs[0] + xs[1]) / 2, (xs[1] - xs[0]) / 2 - 8, 230, 0, 1.0)
            braid(pc, [Vector((x, out, z)) for x, z in densify(ol, 12)], 6.0, n=3, turns=6, sr=4.8, phase=xs[0] * side)
        tube(pc, [(x, out, H - 14 + 4 * math.sin(x * 0.05)) for x in range(-200, 201, 20)], [7.0] * 21, seg=8)
        for x in (-W / 2 + 10, 0, W / 2 - 10):
            leaf_cluster(pc, (x, out * 1.2, 300), (0, side, 0.6), count=6, size=14)
    pc.hull_box(-W / 2, W / 2, -T / 2, T / 2, 0, H)
    return pc.finish("Walls")


def make_wall_arcade(name="SM_Elf_Wall_Grown_Arcade"):
    """An open arcade: three pointed arches on twisted colonnettes with a grown spandrel wall above. Walk-through."""
    pc = Piece(name)
    rng = pc.rng
    W, H, T = float(G), float(G), 40.0
    xs = [-W / 2 + 14 + (W - 28) * i / 3 for i in range(4)]
    spring = 230.0
    for x in xs:
        tree_pillar(pc, x, 0, spring, R=9.0, strands=4, roots=False)
        lathe(pc, [(0.1, spring - 2), (18, spring - 2), (22, spring + 10), (0.1, spring + 10)], 16, WALL, cx=x)
    half = (xs[1] - xs[0]) / 2
    for a, b in zip(xs, xs[1:]):
        cx = (a + b) / 2
        x = a
        while x < b - 0.5:  # spandrel core above each arch
            x1 = min(b, x + 8)
            at = arch_top((x + x1) / 2 - cx, half, spring, 1.25) or spring
            box(pc, (x, -T / 2 + 6, at), (x1, T / 2 - 6, H - 2), TIM)
            x = x1
        for side in (-1, 1):
            braid(pc, [p + Vector((0, side * (T / 2 + 4), 0)) for p in arch_pts(a, b, spring, 1.25, 0, 14)], 5.0, n=3, turns=5, sr=4.0, phase=cx)
    for side in (-1, 1):  # flowing strands on the spandrels
        for k in range(14):
            x = -W / 2 + W * (k + 0.5) / 14
            lo = max((arch_top(x - (a + b) / 2, half, spring, 1.25) or spring) for a, b in zip(xs, xs[1:]) if a <= x <= b) if any(a <= x <= b for a, b in zip(xs, xs[1:])) else spring
            pts = [(x + 6 * math.sin(z * 0.04 + k), side * (T / 2 - 1), z) for z in [lo + 8 + (H - 20 - lo) * i / 8 for i in range(9)]]
            if pts[-1][2] - pts[0][2] > 20:
                tube(pc, pts, [6.5] * 9, seg=8)
    top_rope(pc, W, H)
    for x in xs:
        pc.hull_box(x - 10, x + 10, -10, 10, 0, spring)
    pc.hull_box(-W / 2, W / 2, -T / 2, T / 2, spring + 60, H)
    return pc.finish("Walls")


def make_wall_roots(name="SM_Elf_Wall_Grown_Roots"):
    """A massive wall of gnarled, knotted roots twisting over each other. 400 x 400, about 60 thick."""
    pc = Piece(name)
    rng = pc.rng
    W, H, T = float(G), float(G), 40.0
    wall_core(pc, W, H, T)
    for side in (-1, 1):
        for k in range(28):
            x0 = -W / 2 + W * (k + rng.uniform(0.1, 0.9)) / 28
            drift = rng.uniform(-120, 120)
            r0 = rng.uniform(14, 26)
            pts, rad = [], []
            for i in range(22):
                t = i / 21
                x = x0 + drift * t + 22 * math.sin(t * 6 + k)
                x = min(max(x, -W / 2 + r0 * 0.6), W / 2 - r0 * 0.6)
                pts.append((x, side * (T / 2 + r0 * 0.4 + 3 * math.sin(t * 9 + k)), H * t * 0.98 + 2))
                rad.append(r0 * (1.25 - 0.6 * t) * (1 + 0.18 * math.sin(t * 13 + k)))
            tube(pc, pts, rad, seg=10, wobble=0.22)
        for _ in range(4):
            leaf_cluster(pc, (rng.uniform(-W / 2, W / 2), side * (T / 2 + 20), rng.uniform(60, 380)), (0, side, 0.5), count=6, size=15)
    pc.hull_box(-W / 2, W / 2, -T / 2 - 20, T / 2 + 20, 0, H)
    return pc.finish("Walls")


def make_tower_top(name="SM_Elf_Tower_Top"):
    pc = Piece(name)
    rng = pc.rng
    R, T = 200.0, 36.0
    loop = Loop(R, R, 720)
    N = int(loop.L / 11.0)
    for i in range(N):  # balcony floor ring
        wedge(pc, loop, loop.L * i / N, loop.L * (i + 1) / N, 0, 24, -R + 1, 8, WALL)
    # colonnade: slender fluted columns carrying pointed arches
    cols = 8
    for k in range(cols):
        a = TAU * (k + 0.5) / cols
        cx, cy = (R - 24) * math.cos(a), (R - 24) * math.sin(a)
        lathe(pc, [(0.1, 24), (16, 24), (16, 34), (12, 44), (11, 210), (14, 226), (18, 238), (18, 250), (0.1, 250)], 20, WALL, cx=cx, cy=cy, flute=(7, 0.08))
        for kk in range(7):
            aa = TAU * kk / 7
            pc.push(Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(aa, 4, "Z") @ Matrix.Translation((11.5, 0, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z"))
            poly_extrude(pc, [(x, 196 + z) for x, z in leaf_poly(9, 36)], -1.6, 1.6, WALL)
            pc.pop()
    chord = 2 * (R - 24) * math.sin(math.pi / cols)
    half = chord / 2 - 14
    for k in range(cols):  # an arch between each pair of columns, built in a local frame
        a = TAU * (k + 1.0) / cols
        mx, my = (R - 24) * math.cos(a), (R - 24) * math.sin(a)
        nx, ny = math.cos(a), math.sin(a)
        pc.push(frame_matrix(mx, my, nx, ny))
        arch = opening_outline(0, half, 214, 214, 0.9)
        voussoirs(pc, arch[1:-1], 26, ring=13, res=24)
        pc.pop()
    # ring beam with a carved leaf frieze, then the dome
    for k in range(40):
        sm = loop.L * (k + 0.5) / 40
        p, nn = loop.pn(sm)
        Rm = Matrix.Rotation(math.atan2(nn[1], nn[0]) + math.pi / 2, 4, "Z")
        block(pc, WALL, (p[0] * (R - 24) / R, p[1] * (R - 24) / R, 262), (loop.L / 40 - 1.2, 36, 26), bevel=3.0, lump=0.4, res=22, rotm=Rm, wonky=0.3, chips=0.8)
    z0 = 276.0
    P = dome_surface(R + 52, R + 52, z0, 560, 44, 1.9, 0.3, lobes=(8, 0.07))
    dome_solid(pc, P, 12, K=72, M=28)
    dome_tiles(pc, P, R + 52, R + 52)
    dome_ribs(pc, P, 8, R + 52, R + 52)
    dome_tails(pc, P, 30)
    finial(pc, P(0, 0.995).z - 6, 12, 100)
    pc.hull_box(-200, 200, -200, 200, 0, 24)
    return pc.finish("Towers")


# ---------------------------------------------------------------- living trees
def strand_trunk(pc, z0, z1, rfn=None, R0=170.0):
    """A living trunk of 16 twisted, fused strands over a core, with a layer of fine bark fibres. The twist advances
    exactly 3 strands per 400, and phases are fixed, so trunk pieces stack with every strand continuing."""
    n = 16
    sink = 45.0 if z0 <= 0.0 else 0.0  # on the ground the strands start below the soil, so no cut ends show at the foot
    H0 = z1 - z0
    z0 -= sink
    H = z1 - z0
    k = H / G
    f = None
    if rfn:
        f = lambda u: rfn(max(0.0, (u * H - sink) / H0))
    p1 = -TAU * (3.0 / n) * sink / G      # keep the twist phase at z=0 (pieces stack with strands continuing)
    p2 = 0.21 - TAU * (2.0 / 11) * sink / G
    braid(pc, line_pts((0, 0, z0), (0, 0, z1), 46), R0 * 0.8, n=n, turns=3.0 / n * k, sr=R0 * 0.24, rfn=f, phase=p1, seg=10)
    braid(pc, line_pts((0, 0, z0), (0, 0, z1), 46), R0 * 0.97, n=11, turns=2.0 / 11 * k, sr=R0 * 0.07, rfn=f, phase=p2, core=False, seg=7)


def ground_roots(pc, R, count=9, h0=120.0, reach=(190, 320), start=0.6, thick=(0.17, 0.23), Rb=None, clear=()):
    """Roots that leave the trunk, bend down and run out along the ground, branching and sinking into the soil.
    clear: (angle, half-width) pairs in radians kept free of roots, e.g. in front of a doorway."""
    rng = pc.rng
    for k in range(count):
        a = TAU * (k + rng.uniform(-0.25, 0.25)) / count
        L = rng.uniform(*reach)
        h = h0 * rng.uniform(0.7, 1.15)
        r0 = R * rng.uniform(*thick)
        if any(abs((a - ca + math.pi) % TAU - math.pi) < cw + 0.55 for ca, cw in clear):
            continue
        pts, rad = [], []
        for i in range(18):
            t = i / 17
            rr = r0 * (1 - t) ** 1.25 + 3.0
            ang = a + 0.22 * math.sin(t * 3.2 + k)
            rx = R * start + L * t ** 0.9
            ry = (Rb or R) * start + L * t ** 0.9
            z = h * (1 - t) ** 2.3 - rr * 0.45 * t ** 0.5
            pts.append((rx * math.cos(ang), ry * math.sin(ang), z))
            rad.append(rr)
        tube(pc, pts, rad, seg=10, wobble=0.2)
        for i, sgn in ((7, 1), (11, -1), (14, 1)):  # side roots
            p = Vector(pts[i])
            d = Vector((p.x, p.y, 0)).normalized()
            side = Vector((-d.y, d.x, 0)) * sgn
            ln = L * rng.uniform(0.25, 0.45)
            sub = []
            for j in range(9):
                t = j / 8
                q = p + (d * 0.6 + side * 0.8).normalized() * ln * t + side * 10 * math.sin(t * 3)
                sub.append((q.x, q.y, p.z * (1 - t) ** 2 - rad[i] * 0.3 * t))
            tube(pc, sub, [rad[i] * 0.55 * (1 - t) + 2.0 for t in [j / 8 for j in range(9)]], seg=8, wobble=0.18)


def make_trunk(name, kind):
    pc = Piece(name)
    pc.marble = True
    rng = pc.rng
    R0 = 170.0
    if kind == "base":
        strand_trunk(pc, 0, G, lambda u: 1.0 + 0.6 * max(0.0, 1 - u / 0.32) ** 2)
        ground_roots(pc, R0 * 1.25, count=10)
        for _ in range(3):  # a few shoots
            a, z = rng.uniform(0, TAU), rng.uniform(220, 340)
            p = Vector(((R0 - 4) * math.cos(a), (R0 - 4) * math.sin(a), z))
            out = Vector((math.cos(a), math.sin(a), 0.0))
            tip = p + out * 110 + Vector((0, 0, 50))
            braid(pc, [p, p + out * 50 + Vector((0, 0, 14)), tip], 5.0, n=2, turns=1, sr=5.0)
            leaf_cluster(pc, tip, out + Vector((0, 0, 0.6)), count=16, size=30, spread=1.2)
    elif kind == "mid":
        strand_trunk(pc, 0, G)
        for k in range(4):  # limbs grow out of the strands
            a = TAU * (k + rng.uniform(-0.2, 0.2)) / 4
            z = 80 + 260 * ((k * 3) % 4) / 3
            out = Vector((math.cos(a), math.sin(a), 0.0))
            p = Vector(((R0 - 10) * math.cos(a), (R0 - 10) * math.sin(a), z))
            c = [p + out * (180 * t) + Vector((0, 0, 90 * t ** 1.4)) for t in [i / 10 for i in range(11)]]
            braid(pc, c, 12.0, n=3, turns=1.2, sr=10.0, rfn=lambda u: 1.0 - 0.7 * u, phase=a)
            leaf_cluster(pc, c[-1], out + Vector((0, 0, 0.6)), count=24, size=36, spread=1.2)
            leaf_cluster(pc, c[7], out + Vector((0, 0, 0.9)), count=12, size=28, spread=1.2)
    else:  # crown: the strands part into great branches under a canopy
        strand_trunk(pc, 0, 220, lambda u: 1.0 + 0.15 * u)
        for k in range(8):
            a = TAU * (k + rng.uniform(-0.15, 0.15)) / 8
            c = []
            for i in range(16):
                t = i / 15
                r = R0 * 0.75 + 260 * t ** 1.1
                c.append(Vector((r * math.cos(a + 0.25 * t), r * math.sin(a + 0.25 * t), 200 + 170 * math.sin(t * 1.3) + 20 * t)))
            braid(pc, c, 16.0, n=3, turns=1.6, sr=14.0, rfn=lambda u: 1.0 - 0.75 * u, phase=a)
            for tt in (8, 11, 14, 15):
                leaf_cluster(pc, c[tt] + Vector((0, 0, 6)), Vector((math.cos(a) * 0.4, math.sin(a) * 0.4, 1)), count=18, size=30, spread=1.3)
        for _ in range(18):
            a, r = rng.uniform(0, TAU), rng.uniform(0, 160)
            leaf_cluster(pc, Vector((r * math.cos(a), r * math.sin(a), rng.uniform(330, 400))), Vector((math.cos(a), math.sin(a), 1.2)), count=16, size=30, spread=1.3)
    pc.hull_box(-R0, R0, -R0, R0, 0, G if kind != "crown" else 240)
    return pc.finish("Trees")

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
                  bevel=3.0, lump=0.4, res=20, wonky=0.3, chips=1.0)
            y = ye
    for sy in (-1, 1):
        prof = [(0, 0), (steps * run, 0), (steps * run, steps * rise + 40), (0, 40)]
        y0, y1 = (sy * (width / 2 - 24), sy * width / 2) if sy > 0 else (sy * width / 2, sy * (width / 2 - 24))
        poly_extrude(pc, prof, y0, y1, WALL)
        pts, rad = [], []
        for i in range(21):  # a living root forms the handrail
            t = i / 20
            pts.append((t * steps * run, (y0 + y1) / 2, 40 + t * steps * rise + 10 + 6 * math.sin(t * 17)))
            rad.append(8.5 + 1.5 * math.sin(t * 11))
        tube(pc, pts, rad, seg=8)
        leaf_cluster(pc, pts[8], Vector((0, sy, 0.8)), count=9, size=15)
        leaf_cluster(pc, pts[16], Vector((0, sy, 0.8)), count=9, size=15)
    pc.hull_box(0, steps * run, -width / 2, width / 2, 0, 100)
    return pc.finish("Stairs")


def make_spiral_stairs(name="SM_Elf_Stairs_Spiral"):
    pc = Piece(name)
    rng = pc.rng
    n = 16
    lathe(pc, [(0.1, 0), (34, 0), (30, 12), (27, 40), (27, G - 40), (30, G - 12), (34, G), (0.1, G)], 20, WALL, flute=(8, 0.06))
    for i in range(n):
        a0 = TAU * i / n
        a1 = TAU * (i + 1) / n + 0.03
        am = (a0 + a1) / 2
        z = G / n * (i + 1)
        r0, r1 = 24, 158
        Rm = Matrix.Rotation(am, 4, "Z")
        block(pc, WALL, ((r0 + r1) / 2 * math.cos(am), (r0 + r1) / 2 * math.sin(am), z - 10), (r1 - r0, (r1 + r0) / 2 * (a1 - a0) + 2, 20), bevel=3.0, lump=0.4, res=26,
              rotm=Rm @ Matrix.Rotation(0, 4, "Z"), wonky=0.3, chips=1.0)
    # a root rail winds up the outside
    pts, rad = [], []
    for i in range(41):
        t = i / 40
        a = TAU * t
        pts.append((166 * math.cos(a), 166 * math.sin(a), G * t + 62 + 4 * math.sin(t * 20)))
        rad.append(7.0 + 1.2 * math.sin(t * 13))
    tube(pc, pts, rad, seg=8)
    for i in range(0, 40, 5):
        p = Vector(pts[i])
        leaf_cluster(pc, p, Vector((p.x, p.y, 0.0)) + Vector((0, 0, 40)), count=7, size=14)
    pc.hull_box(-30, 30, -30, 30, 0, G)
    pc.hull_pts([(166 * math.cos(TAU * i / 8), 166 * math.sin(TAU * i / 8), z) for i in range(8) for z in (0, 12)])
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
        strip = [(x, top(x)) for x in xs] + [(x, top(x) + 40) for x in reversed(xs)]
        y0, y1 = (sy * (width / 2 - 20), sy * width / 2) if sy > 0 else (sy * width / 2, sy * (width / 2 - 20))
        poly_extrude(pc, strip, y0, y1, WALL)
        for i in range(0, n, 2):
            a, b = (xs[i], bot(xs[i])), (xs[i + 2], bot(xs[i + 2]))
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            block(pc, WALL, (mid[0] + math.sin(ang) * 8, yc, mid[1] - math.cos(ang) * 8), (L - 1.4, 22, 20), bevel=3.0, lump=0.5,
                  res=22, rot=(0, -ang, 0), wonky=0.3, chips=1.0)
        # a living vine forms the parapet rail, rising between marble posts
        pts, rad = [], []
        for i in range(0, n + 1):
            x = xs[i]
            pts.append((x, yc, top(x) + 58 + 8 * math.sin(i * 0.9)))
            rad.append(7.0 + 1.5 * math.sin(i * 0.7))
        tube(pc, pts, rad, seg=8)
        for i in range(0, n + 1, 4):
            block(pc, WALL, (xs[i] if 0 < i < n else (6 if i == 0 else length - 6), yc, top(xs[i]) + 26), (13, 13, 52), bevel=3.0, lump=0.3, res=30)
        for i in (6, 14, 22, 28):
            leaf_cluster(pc, pts[i], Vector((0, sy, 0.8)), count=9, size=15)
    pc.hull_box(0, length, -width / 2, width / 2, 0, 100)
    return pc.finish("Bridges")


def make_walkway(name="SM_Elf_Walkway"):
    pc = Piece(name)
    z = 300
    for k in range(20):
        block(pc, TIM, (k * 20 + 10, 0, z + 10), (19, 200, 20), bevel=1.6, lump=0.6, res=30, chips=1.5, wonky=0.3)
    for sy in (-1, 1):
        pts, rad = [], []
        for i in range(21):
            t = i / 20
            pts.append((G * t, sy * 96, z + 20 + 74 + 7 * math.sin(t * TAU * 1.5)))
            rad.append(7.5 + 1.0 * math.sin(t * 17))
        rad[0] = rad[-1] = 7.5
        tube(pc, pts, rad, seg=8)
        pts2 = [(G * i / 20, sy * 94, z - 8 + 5 * math.sin(i * 0.8)) for i in range(21)]
        tube(pc, pts2, [10.0] * 21, seg=8)
        for x in (0, 100, 200, 300, 400):
            xc = min(max(x, 7), G - 7)
            tube(pc, [(xc, sy * 96, z + 18), (xc + 4, sy * 96, z + 52), (xc, sy * 96, z + 20 + 72)], [6.0, 5.0, 5.5], seg=7)
        leaf_cluster(pc, pts[6], Vector((0, sy, 0.9)), count=9, size=15)
        leaf_cluster(pc, pts[14], Vector((0, sy, 0.9)), count=9, size=15)
    for x in (0, G):
        for sy in (-1, 1):
            xc = 9 if x == 0 else G - 9
            tube(pc, [(xc, sy * 82, 0), (xc + (6 if x == 0 else -6), sy * 82, z / 2), (xc, sy * 82, z)], [15, 11, 10], seg=9)
    pc.hull_box(0, G, -100, 100, z, z + 20)
    return pc.finish("Bridges")


# ---------------------------------------------------------------- houses: round pods and an oval hall
def make_shell(name, a, b, openings_spec):
    pc = Piece(name)
    loop = Loop(a, b, 1080)
    T, H = 40.0, G
    lancet = dict(half=28, spring=195, rk=1.9, sill=120)
    openings = []
    for deg, kind in openings_spec:
        if kind == "door":
            openings.append(dict(s=loop.s_of(deg), half=56, spring=175, rk=1.5, sill=0))
        else:
            openings.append(dict(lancet, s=loop.s_of(deg)))
    grown_wall(pc, loop, H, T, openings, core_mat=TIM, periodic=False, top_rope=True)
    rng = pc.rng
    doors = [o for o in openings if o["sill"] <= 0]
    for k in range(6):  # big roots rise out of the ground and climb the pod, branching into leaves at the top
        sm = loop.L * (k + rng.uniform(0.0, 0.7)) / 6
        if any(loop.dist(sm, o["s"]) < o["half"] + 110 for o in doors):
            continue
        p, nn = loop.pn(sm)
        pts, rad = [], []
        for i in range(5):  # foot: the root runs out along the floor and tapers to a tip instead of ending in a cut
            t = i / 5
            pts.append((p[0] + nn[0] * (T / 2 + 50 + 90 * (1 - t)), p[1] + nn[1] * (T / 2 + 50 + 90 * (1 - t)), 2 + 3 * t))
            rad.append(3 + 33 * t ** 1.5)
        for i in range(20):
            t = i / 19
            off = T / 2 + 10 + 40 * (1 - t) ** 2
            side = 50 * math.sin(t * 3 + k)
            tx, ty = -nn[1], nn[0]
            pts.append((p[0] + nn[0] * off + tx * side, p[1] + nn[1] * off + ty * side, 5 + 200 * t))
            rad.append(30 * (1 - t) ** 0.8 + 6.0)
        tube(pc, pts, rad, seg=9)
        for tt in (0.45, 0.7, 0.95):
            q = Vector(pts[int(tt * 19)])
            out = Vector((nn[0], nn[1], 0.0))
            tip = q + out * rng.uniform(50, 90) + Vector((0, 0, rng.uniform(10, 40)))
            tube(pc, [q, q + out * 30, tip], [10, 7, 3], seg=6)
            leaf_cluster(pc, tip, out * 0.7 + Vector((0, 0, 0.7)), count=18, size=26)
    hull_ring(pc, loop, H, openings, T)
    return pc.finish("Houses")


def make_floor(name, a, b):
    pc = Piece(name)
    rng = pc.rng
    for i in range(int(2 * b // 34) + 1):
        y0 = -b + i * 34.0
        yc = y0 + 17
        if abs(yc) >= b - 2:
            continue
        half = a * math.sqrt(max(0.0, 1 - (min(abs(yc) + 17, b - 1) / b) ** 2))
        if half < 20:
            continue
        sp = rng.uniform(-half * 0.4, half * 0.4)
        for x0, x1 in ((-half, sp), (sp, half)):
            if x1 - x0 > 10:
                block(pc, TIM, ((x0 + x1) / 2, yc, 4), (x1 - x0 - 0.8, 33, 16), bevel=1.4, lump=0.4, res=34, chips=1.2, wonky=0.2)
    pc.hull_box(-a, a, -b, b, -8, 14)
    return pc.finish("Houses")


def make_balcony(name="SM_Elf_Balcony"):
    """A curved marble balcony that wraps a drum of radius 200 (centre on the pivot)."""
    pc = Piece(name)
    R0, R1 = 196.0, 262.0
    a0, a1 = math.radians(-150), math.radians(-30)
    n = 14
    for i in range(n):
        s0 = a0 + (a1 - a0) * i / n
        s1 = a0 + (a1 - a0) * (i + 1) / n
        sm = (s0 + s1) / 2
        rm = (R0 + R1) / 2
        block(pc, WALL, (rm * math.cos(sm), rm * math.sin(sm), 22), (R1 - R0, rm * (s1 - s0) + 1.4, 20), bevel=3.0, lump=0.4, res=24,
              rotm=Matrix.Rotation(sm, 4, "Z"), wonky=0.3, chips=1.0)
    for i in range(0, n + 1, 2):
        sm = a0 + (a1 - a0) * i / n
        tube(pc, [(R1 * math.cos(sm), R1 * math.sin(sm), 30), (R1 * math.cos(sm), R1 * math.sin(sm), 78), ((R1 - 2) * math.cos(sm), (R1 - 2) * math.sin(sm), 98)], [8, 6, 5.5], seg=7)
    pts = [((R1 - 2) * math.cos(a0 + (a1 - a0) * i / 28), (R1 - 2) * math.sin(a0 + (a1 - a0) * i / 28), 100 + 5 * math.sin(i * 0.6)) for i in range(29)]
    tube(pc, pts, [6.5] * 29, seg=8)
    leaf_cluster(pc, pts[9], Vector((math.cos(-1.5), math.sin(-1.5), 0.7)), count=9, size=15)
    leaf_cluster(pc, pts[20], Vector((math.cos(-1.5), math.sin(-1.5), 0.7)), count=9, size=15)
    pc.hull_pts([(R * math.cos(a), R * math.sin(a), z) for R in (R0, R1) for a in (a0, a1) for z in (12, 32)])
    return pc.finish("Houses")


# ---------------------------------------------------------------- clutter
def make_lamp_post(name="SM_Elf_Lamp_Post"):
    pc = Piece(name)
    lathe(pc, [(0.1, 0), (16, 0), (14, 10), (9, 24), (6.5, 40), (5, 200), (7, 226), (0.1, 230)], 16, WALL, flute=(6, 0.07), twist=0.01)
    tube(pc, [(0, 0, 214), (14, 0, 232), (34, 0, 236), (46, 0, 226)], [4.5, 3.8, 3.4, 3.0], seg=6, mat=METAL)
    lathe(pc, [(0.1, 196), (10, 200), (16, 214), (16, 228), (9, 246), (0.1, 262)], 12, METAL, cx=46)
    lathe(pc, [(0.1, 203), (9, 206), (14, 216), (14, 226), (7, 240), (0.1, 252)], 12, FOLI, cx=46)
    pc.hull_box(-15, 15, -15, 15, 0, 230)
    return pc.finish("Clutter")


def make_bench(name="SM_Elf_Bench"):
    pc = Piece(name)
    for k in range(3):
        block(pc, WALL, (0, -14 + k * 14, 45), (160, 12.5, 7), bevel=2.0, lump=0.3, res=26, chips=0.8)
    for ix in (-62, 62):
        lathe(pc, [(0.1, 0), (20, 0), (18, 10), (11, 24), (14, 40), (0.1, 42)], 14, WALL, cx=ix)
    for s in (-1, 1):
        tube(pc, [(s * 78, 22, 40), (s * 80, 24, 80), (s * 70, 26, 104)], [5.0, 4.5, 3.6], seg=7)
    tube(pc, [(-78, 24, 96), (-30, 28, 108), (30, 28, 108), (78, 24, 96)], [3.8] * 4, seg=7)
    pc.hull_box(-80, 80, -22, 26, 0, 100)
    return pc.finish("Clutter")


def make_planter(name="SM_Elf_Planter"):
    pc = Piece(name)
    rng = pc.rng
    lathe(pc, [(0.1, 0), (32, 0), (38, 8), (42, 30), (44, 52), (38, 58), (36, 52), (0.1, 50)], 28, WALL, flute=(10, 0.05))
    lathe(pc, [(34, 52), (36, 58), (22, 88), (4, 118), (0.1, 126)], 12, FOLI)
    for k in range(5):
        a = k * 72 + rng.uniform(-15, 15)
        lathe(pc, [(0.1, 58), (11, 70), (8, 100), (0.1, 140 + rng.uniform(-20, 25))], 5, FOLI, cx=18 * math.cos(math.radians(a)), cy=18 * math.sin(math.radians(a)))
    pc.hull_box(-44, 44, -44, 44, 0, 60)
    return pc.finish("Clutter")


def make_banner_pole(name="SM_Elf_Banner_Pole"):
    pc = Piece(name)
    tube(pc, [(0, 0, 0), (5, 0, 90), (-4, 0, 200), (0, 0, 312)], [12, 7, 5, 4], seg=8)
    tube(pc, [(0, 0, 296), (20, 0, 304), (50, 0, 300), (84, 0, 296)], [4, 3.6, 3.4, 3.0], seg=7)
    lathe(pc, [(0.1, 304), (6, 308), (0.1, 332)], 8, METAL)
    cols = 16
    prev = None
    for i in range(cols + 1):
        t = i / cols
        wd = 30 * (1 - (t ** 3) * 0.95)
        z = 292 - 190 * t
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
    leaf_cluster(pc, (4, 0, 120), Vector((1, 0, 0.5)), count=8, size=14)
    pc.hull_box(-10, 10, -10, 10, 0, 316)
    return pc.finish("Clutter")


def make_hanging_lantern(name="SM_Elf_Hanging_Lantern"):
    pc = Piece(name)
    tube(pc, [(0, 0, 70), (0, 0, 36), (0, 0, 6)], [2.6, 2.4, 2.2], seg=6, mat=METAL)
    lathe(pc, [(0.1, -60), (10, -56), (16, -40), (16, -20), (9, -2), (0.1, 6)], 12, METAL)
    lathe(pc, [(0.1, -52), (8, -48), (13, -38), (13, -22), (6, -8), (0.1, -2)], 12, FOLI)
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
        ("SM_Elf_Tower_Spire", make_tower_spire),
        ("SM_Elf_Tree_Pillar", lambda: make_tree_pillar("SM_Elf_Tree_Pillar", G)),
        ("SM_Elf_Tree_Pillar_Tall", lambda: make_tree_pillar("SM_Elf_Tree_Pillar_Tall", 2 * G)),
        ("SM_Elf_Tree_Pillar_Vault", lambda: make_tree_pillar("SM_Elf_Tree_Pillar_Vault", G, vault=True)),
        ("SM_Elf_Grown_Arch_400", lambda: make_grown_arch("SM_Elf_Grown_Arch_400", G, 1.1)),
        ("SM_Elf_Grown_Arch_800", lambda: make_grown_arch("SM_Elf_Grown_Arch_800", 2 * G, 1.0)),
        ("SM_Elf_Grown_Gate", make_grown_gate),
        ("SM_Elf_Gable_Wall_400", make_gable_wall),
        ("SM_Elf_Wall_Grown_BigWindow", make_big_window_wall),
        ("SM_Elf_Roof_Gable_400", make_gable_roof),
        ("SM_Elf_Dormer", make_dormer),
        ("SM_Elf_Gable_Wall_Door_400", make_gable_door),
        ("SM_Elf_Gable_Wall_800", make_gable_800),
        ("SM_Elf_Roof_Gable_800", make_gable_roof_800),
        ("SM_Elf_Wall_Grown_Knot", make_knot_wall),
        ("SM_Elf_Wall_Grown_Woven", make_wall_woven),
        ("SM_Elf_Wall_Grown_Lattice", make_wall_lattice),
        ("SM_Elf_Wall_Grown_Marble", make_wall_marble_inlay),
        ("SM_Elf_Wall_Grown_Arcade", make_wall_arcade),
        ("SM_Elf_Wall_Grown_Roots", make_wall_roots),
        ("SM_Elf_Stairs_Grown_200", make_stairs_grown),
        ("SM_Elf_Floor_Grown_400", make_floor_grown),
        ("SM_Elf_Arbor_400", make_arbor),
        ("SM_Elf_Lamp_Grown", make_lamp_grown),
        ("SM_Elf_Bench_Grown", make_bench_grown),
        ("SM_Elf_Planter_Grown", make_planter_grown),
        ("SM_Elf_Banner_Grown", make_banner_grown),
        ("SM_Elf_Trunk_Platform", make_trunk_platform),
        ("SM_Elf_Knot_Window", make_knot_window),
        ("SM_Elf_Ivy_Drape", make_ivy),
        ("SM_Elf_Balcony_Grown_400", make_balcony_straight),
        ("SM_Elf_Balcony_Grown_Round", make_balcony_round),
        ("SM_Elf_Balcony_Grown_Tower", make_balcony_tower),
        ("SM_Elf_Railing_Grown_400", make_railing),
        ("SM_Elf_Walkway_Grown_400", make_walkway_grown),
        ("SM_Elf_Bridge_Grown_800", make_bridge_grown),
        ("SM_Elf_Stairs_Grown_Spiral", make_spiral_grown),
        ("SM_Elf_Wall_Grown_Straight", lambda: make_grown_wall("SM_Elf_Wall_Grown_Straight", "plain")),
        ("SM_Elf_Wall_Grown_Window", lambda: make_grown_wall("SM_Elf_Wall_Grown_Window", "window")),
        ("SM_Elf_Wall_Grown_Door", lambda: make_grown_wall("SM_Elf_Wall_Grown_Door", "door")),
        ("SM_Elf_Trunk_Base", lambda: make_trunk("SM_Elf_Trunk_Base", "base")),
        ("SM_Elf_Trunk_Mid", lambda: make_trunk("SM_Elf_Trunk_Mid", "mid")),
        ("SM_Elf_Trunk_Crown", lambda: make_trunk("SM_Elf_Trunk_Crown", "crown")),
        ("SM_Elf_Stairs_Narrow", lambda: make_stairs("SM_Elf_Stairs_Narrow", 200)),
        ("SM_Elf_Stairs_Wide", lambda: make_stairs("SM_Elf_Stairs_Wide", 400)),
        ("SM_Elf_Stairs_Spiral", make_spiral_stairs),
        ("SM_Elf_Bridge_Arch", make_bridge_arch),
        ("SM_Elf_Walkway", make_walkway),
        ("SM_Elf_House_Small_Shell", lambda: make_shell("SM_Elf_House_Small_Shell", 400, 400,
                                                         [(-90, "door"), (-148, "w"), (-38, "w"), (18, "w"), (74, "w"), (128, "w"), (186, "w"), (236, "w")])),
        ("SM_Elf_House_Hall_Shell", lambda: make_shell("SM_Elf_House_Hall_Shell", 600, 400,
                                                        [(-90, "door"), (-132, "w"), (-52, "w"), (-14, "w"), (24, "w"), (62, "w"), (104, "w"), (142, "w"), (182, "w"), (222, "w")])),
        ("SM_Elf_Floor_800x800", lambda: make_floor("SM_Elf_Floor_800x800", 400, 400)),
        ("SM_Elf_Floor_1200x800", lambda: make_floor("SM_Elf_Floor_1200x800", 600, 400)),
        ("SM_Elf_Balcony", make_balcony),
        ("SM_Elf_Hollow_Tree_Base", lambda: make_hollow_tree("SM_Elf_Hollow_Tree_Base", "base")),
        ("SM_Elf_Hollow_Tree_Mid", lambda: make_hollow_tree("SM_Elf_Hollow_Tree_Mid", "mid")),
        ("SM_Elf_Hollow_Tree_Door", lambda: make_hollow_tree("SM_Elf_Hollow_Tree_Door", "door")),
        ("SM_Elf_Hollow_Tree_Platform", make_hollow_platform),
        ("SM_Elf_Hollow_Tree_Branch_Deck", make_hollow_branch_deck),
        ("SM_Elf_Hollow_Tree_Hall_Base", lambda: make_hollow_tree("SM_Elf_Hollow_Tree_Hall_Base", "base", 600.0, 400.0)),
        ("SM_Elf_Hollow_Tree_Hall_Mid", lambda: make_hollow_tree("SM_Elf_Hollow_Tree_Hall_Mid", "mid", 600.0, 400.0)),
        ("SM_Elf_Hollow_Tree_Hall_Door", lambda: make_hollow_tree("SM_Elf_Hollow_Tree_Hall_Door", "door", 600.0, 400.0)),
        ("SM_Elf_Giant_Tree_Base", lambda: make_giant_tree("SM_Elf_Giant_Tree_Base", "base")),
        ("SM_Elf_Giant_Tree_Mid", lambda: make_giant_tree("SM_Elf_Giant_Tree_Mid", "mid")),
        ("SM_Elf_Giant_Tree_Door", lambda: make_giant_tree("SM_Elf_Giant_Tree_Door", "door")),
        ("SM_Elf_Nave_High_800", make_nave),
        ("SM_Elf_Arcade_High_400", make_arcade_high),
        ("SM_Elf_Pavilion_Round", make_pavilion),
        ("SM_Elf_Grand_Arch_800", make_grand_arch),
        ("SM_Elf_Wall_High_Window", make_wall_high_window),
        ("SM_Elf_Spire_Tower", make_spire_tower),
        ("SM_Elf_Pod_House", make_pod_house),
        ("SM_Elf_Crescent_Wing_45", make_crescent_wing),
        ("SM_Elf_Star_Hall_Base", lambda: make_star_building("SM_Elf_Star_Hall_Base", 600.0, "base")),
        ("SM_Elf_Star_Hall_Mid", lambda: make_star_building("SM_Elf_Star_Hall_Mid", 600.0, "mid")),
        ("SM_Elf_Star_Tower_Base", lambda: make_star_building("SM_Elf_Star_Tower_Base", 320.0, "base")),
        ("SM_Elf_Star_Tower_Mid", lambda: make_star_building("SM_Elf_Star_Tower_Mid", 320.0, "mid")),
        ("SM_Elf_Roof_Star_1200", lambda: make_star_roof("SM_Elf_Roof_Star_1200", 600.0)),
        ("SM_Elf_Roof_Star_640", lambda: make_star_roof("SM_Elf_Roof_Star_640", 320.0)),
        ("SM_Elf_Roof_Swept_1600", lambda: make_dome_roof("SM_Elf_Roof_Swept_1600", GR, GR, "swept")),
        ("SM_Elf_Roof_LeafGable_1600", lambda: make_dome_roof("SM_Elf_Roof_LeafGable_1600", GR, GR, "lotus")),
    ]
    for label, a, b in (("800x800", 400, 400), ("1200x800", 600, 400)):
        jobs.append((f"SM_Elf_Roof_Swept_{label}", lambda l=label, a=a, b=b: make_dome_roof(f"SM_Elf_Roof_Swept_{l}", a, b, "swept")))
        jobs.append((f"SM_Elf_Roof_LeafGable_{label}", lambda l=label, a=a, b=b: make_dome_roof(f"SM_Elf_Roof_LeafGable_{l}", a, b, "lotus")))
        jobs.append((f"SM_Elf_Roof_Canopy_{label}", lambda l=label, a=a, b=b: make_canopy(f"SM_Elf_Roof_Canopy_{l}", a, b)))
        jobs.append((f"SM_Elf_Roof_Terrace_{label}", lambda l=label, a=a, b=b: make_terrace_roof(f"SM_Elf_Roof_Terrace_{l}", a, b)))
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
            filepath=os.path.join(fbx_dir, name + ".fbx"), use_selection=True, colors_type="SRGB",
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
    """layout: list of rows; each row: list of entries (name | [name, name stacked above, ...]). Rows go back along +Y."""
    sc = bpy.context.scene
    by = {n: ob for _, n, ob, _h in PIECES}
    for ob in by.values():
        sc.collection.objects.unlink(ob)
    sc_w = 0
    rowy = 0.0
    prev_deep = None
    for spec in layout:
        x = 0.0
        deep = 0.0
        for item in spec:
            nm0 = [n for n in (item if isinstance(item, (list, tuple)) else [item]) if n in by]
            if nm0:
                deep = max(deep, by[nm0[0]].dimensions.y)
        if prev_deep is not None:
            rowy += max(1250, prev_deep / 2 + deep / 2 + 250)
        prev_deep = deep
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
                z = G * k
                if src.name.startswith(("SM_Elf_Wall_Straight", "SM_Elf_Wall_Window", "SM_Elf_Wall_Door", "SM_Elf_Wall_Gate", "SM_Elf_Wall_Walk", "SM_Elf_Colonnade", "SM_Elf_Walkway")):
                    cp.location = (x - 200, rowy, 0)
                elif src.name.startswith(("SM_Elf_Stairs_Narrow", "SM_Elf_Stairs_Wide", "SM_Elf_Bridge")):
                    cp.location = (x - src.dimensions.x / 2, rowy, 0)
                else:
                    cp.location = (x, rowy, z)
                if "Roof" in src.name and "Roof_Gable" not in src.name:  # dome/canopy/terrace roofs carry their own 400 lift
                    cp.location.z = max(0, G * (k - 1))
                    if "Pavilion" in names[0]:  # the pavilion is 800 tall
                        cp.location.z += G
            x += wdt / 2
        sc_w = max(sc_w, x)
    rowy += max(1250, (prev_deep or 0) / 2 + 400)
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
    gl = gb.loops.layers.color.new("Shade")
    for f in gb.faces:
        for lp in f.loops:
            lp[gl] = (1.0, 0.0, 0.0, 1.0)
    gb.to_mesh(gm)
    gob = bpy.data.objects.new("ground", gm)
    gm.materials.append(material("Grass", [(0.36, (0.04, 0.09, 0.03)), (0.68, (0.16, 0.26, 0.08))], 1.4, 0.95, 0.3))
    sc.collection.objects.link(gob)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = float(os.environ.get("ELF_ZOOM", "1")) * 0.76 * max(sc_w + 300, (total_y * math.sin(math.radians(tilt)) + 1100) * res[0] / res[1])
    dist = 20000
    cx, cy = sc_w / 2, float(os.environ.get("ELF_CY", total_y / 2 + 250))
    cam.location = (cx, cy - dist * math.sin(math.radians(tilt)), dist * math.cos(math.radians(tilt)))
    cam.rotation_euler = (math.radians(tilt), 0, 0)
    focus = os.environ.get("ELF_FOCUS")  # close-up: aim at the first object whose name contains this
    if focus:
        ob = next(o for o in sc.objects if focus in o.name and o.type == "MESH")
        t = ob.location + Vector((0, 0, float(os.environ.get("ELF_FZ", 200))))
        cam.location = (t.x, t.y - dist * math.sin(math.radians(tilt)), t.z + dist * math.cos(math.radians(tilt)))
        cam.data.ortho_scale = float(os.environ.get("ELF_FSCALE", 900))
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
    only = os.environ.get("ELF_ONLY")
    build_all(only.split(",") if only else None)
    export_all(fbx_dir)
    if len(args) > 2 and args[2] == "norender":
        return
    N = lambda s: "SM_Elf_" + s
    layout = [
        [N("Lamp_Grown"), N("Bench_Grown"), N("Planter_Grown"), N("Banner_Grown"), N("Lamp_Post"), N("Bench"), N("Planter"), N("Banner_Pole"), N("Hanging_Lantern"), N("Balcony"), N("Floor_Grown_400"), N("Arbor_400"), N("Stairs_Grown_200")],
        [N("Wall_Straight"), N("Wall_Window"), N("Wall_Door"), N("Wall_Gate"), N("Wall_Pier"), N("Wall_Walk"), N("Column"), N("Colonnade_Arch")],
        [[N("Tree_Pillar"), N("Grown_Arch_400")], N("Tree_Pillar_Tall"), N("Tree_Pillar_Vault"), N("Tree_Pillar_Vault"), N("Grown_Arch_800"), N("Grown_Gate")],
        [N("Gable_Wall_Door_400"), N("Gable_Wall_800"), [N("Wall_Grown_Knot"), N("Roof_Gable_800")]],
        [N("Wall_Grown_Woven"), N("Wall_Grown_Lattice"), N("Wall_Grown_Marble"), N("Wall_Grown_Arcade"), N("Wall_Grown_Roots"), N("Wall_Grown_BigWindow")],
        [N("Gable_Wall_400"), [N("Wall_Grown_BigWindow"), N("Roof_Gable_400")], N("Dormer"), N("Knot_Window"), [N("Wall_Grown_Straight"), N("Ivy_Drape")],
         [N("Trunk_Base"), N("Trunk_Platform"), N("House_Small_Shell"), N("Roof_LeafGable_800x800")]],
        [N("Wall_Grown_Straight"), N("Wall_Grown_Window"), N("Wall_Grown_Door"), [N("Wall_Grown_Window"), N("Balcony_Grown_400")], [N("Wall_Grown_Straight"), N("Balcony_Grown_Round")], [N("Tower_Plain"), N("Balcony_Grown_Tower")],
         N("Railing_Grown_400"), N("Walkway_Grown_400"), N("Bridge_Grown_800"), [N("Stairs_Grown_Spiral"), N("Stairs_Grown_Spiral")]],
        [[N("Tower_Base"), N("Tower_Mid"), N("Tower_Spire")], [N("Tower_Base"), N("Tower_Mid"), N("Tower_Top")], [N("Trunk_Base"), N("Trunk_Mid"), N("Trunk_Crown")], N("Tower_Plain"), N("Stairs_Spiral"), N("Stairs_Narrow"), N("Bridge_Arch"), N("Walkway")],
        [[N("House_Small_Shell"), N("Roof_Swept_800x800")], [N("House_Small_Shell"), N("Roof_LeafGable_800x800")], [N("House_Small_Shell"), N("Roof_Canopy_800x800")],
         [N("House_Hall_Shell"), N("Roof_LeafGable_1200x800")]],
        [[N("Hollow_Tree_Base"), N("Hollow_Tree_Mid"), N("Roof_Swept_800x800")], [N("Hollow_Tree_Base"), N("House_Small_Shell"), N("Roof_LeafGable_800x800")],
         [N("Hollow_Tree_Base"), N("Hollow_Tree_Door"), N("Hollow_Tree_Platform"), N("House_Hall_Shell"), N("Roof_LeafGable_1200x800")],
         [N("Hollow_Tree_Base"), N("Hollow_Tree_Mid"), N("Hollow_Tree_Mid"), N("Roof_LeafGable_800x800")], [N("Hollow_Tree_Base"), N("Hollow_Tree_Branch_Deck")]],
        [[N("Hollow_Tree_Hall_Base"), N("Hollow_Tree_Hall_Mid"), N("Roof_Swept_1200x800")], [N("Hollow_Tree_Hall_Base"), N("Hollow_Tree_Hall_Door"), N("House_Hall_Shell"), N("Roof_LeafGable_1200x800")], [N("Hollow_Tree_Base"), N("Hollow_Tree_Door"), N("Roof_Canopy_800x800")]],
        [[N("Star_Hall_Base"), N("Star_Hall_Mid"), N("Roof_Star_1200")], [N("Star_Hall_Base"), N("Roof_Star_1200")], [N("Star_Tower_Base"), N("Star_Tower_Mid"), N("Star_Tower_Mid"), N("Roof_Star_640")], [N("Star_Tower_Base"), N("Roof_Star_640")]],
        [N("Spire_Tower"), N("Pod_House"), N("Crescent_Wing_45"), [N("House_Small_Shell"), N("Roof_Swept_800x800")], [N("House_Small_Shell"), N("Roof_LeafGable_800x800")], [N("Tower_Base"), N("Tower_Mid"), N("Tower_Spire")]],
        [N("Nave_High_800"), N("Nave_High_800"), N("Arcade_High_400"), N("Arcade_High_400"), N("Wall_High_Window"), [N("Pavilion_Round"), N("Roof_LeafGable_800x800")], N("Grand_Arch_800")],
        [[N("Giant_Tree_Base"), N("Giant_Tree_Mid"), N("Giant_Tree_Door"), N("Roof_LeafGable_1600")], [N("Giant_Tree_Base"), N("Giant_Tree_Door"), N("Roof_Swept_1600")]],
    ]
    render_layout(os.path.join(render_dir, os.environ.get("ELF_OUT", "elf_kit_sheet.png")), layout,
                  res=tuple(int(v) for v in os.environ.get("ELF_RES", "2600x2000").split("x")),
                  tilt=float(os.environ.get("ELF_TILT", 58)), samples=int(os.environ.get("ELF_SAMPLES", 32)))


if __name__ == "__main__":
    main()
