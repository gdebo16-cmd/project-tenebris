"""Orc building kit for TenebrisUE.

Run:  python orc_kit.py <fbx dir> <render dir>      (needs `pip install bpy`)
  or: blender -b -P orc_kit.py -- <fbx dir> <render dir>

Units: 1 Blender unit = 1 metre = 100 Unreal units. Grid cell = 4 m (400 uu).
Every piece sits on z = 0, pivot at the middle of its footprint (doors: at the hinge).
Material slots (map to Unreal material instances, tint with Custom Primitive Data):
  MI_Orc_Stone (0-2)  MI_Orc_Roof (3-5)  MI_Orc_Timber (6-8)  MI_Orc_Hide  MI_Orc_Iron
"""
import sys, math, random, os
import bpy, bmesh
from mathutils import Vector, Matrix, noise

CELL = 4.0

def mk_material(name, dark, light, scale, rough=0.85, bump=0.4, metal=0.0):
    """Preview material: noise-mottled colour + bump, times the 'Col' vertex colour (grime, moss).
    Unreal swaps in its own textured instances by slot name."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    bsdf = n["Principled BSDF"]
    coord = n.new("ShaderNodeNewGeometry")
    tex = n.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 9
    tex.inputs["Roughness"].default_value = 0.65
    link(coord.outputs["Position"], tex.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.36
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = (*light, 1)
    link(tex.outputs["Fac"], ramp.inputs["Fac"])
    vc = n.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    mix = n.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1.0
    link(ramp.outputs["Color"], mix.inputs[6])
    link(vc.outputs["Color"], mix.inputs[7])
    link(mix.outputs[2], bsdf.inputs["Base Color"])
    bp = n.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.02
    link(tex.outputs["Fac"], bp.inputs["Height"])
    link(bp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*light, 1)
    return m


# name, dark, light, noise scale, roughness, bump, metal   (slot names the Unreal import maps by)
MATS = {
    'stone':  ('MI_Orc_Stone',  (0.07, 0.065, 0.06), (0.30, 0.27, 0.23), 3.4, 0.9, 0.9, 0.0),
    'roof':   ('MI_Orc_Roof',   (0.03, 0.02, 0.014), (0.20, 0.11, 0.06), 4.0, 0.8, 0.6, 0.0),
    'timber': ('MI_Orc_Timber', (0.03, 0.015, 0.007), (0.15, 0.08, 0.035), 5.0, 0.7, 0.8, 0.0),
    'hide':   ('MI_Orc_Hide',   (0.13, 0.08, 0.045), (0.36, 0.25, 0.15), 6.0, 0.9, 0.5, 0.0),
    'iron':   ('MI_Orc_Iron',   (0.015, 0.016, 0.018), (0.07, 0.07, 0.075), 9.0, 0.45, 0.3, 0.85),
}
MAT_ORDER = list(MATS)


def get_mats():
    return [mk_material(MATS[k][0], *MATS[k][1:]) for k in MAT_ORDER]


def batter(z):
    """How far the foot of an orc wall kicks out: a sloped stone footing."""
    return 0.22 * max(0.0, 1 - z / 1.8) ** 1.6


class Piece:
    def __init__(self, name, seed=1):
        self.name = name
        self.v, self.f, self.m, self.s = [], [], [], []
        self.shade = (1.0, 1.0, 1.0)
        self.r = random.Random(seed + sum(map(ord, name)))

    def quad(self, pts, mat):
        i = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.f.append(tuple(range(i, i + len(pts))))
        self.m.append(MAT_ORDER.index(mat))
        self.s.append(self.shade)

    def hexa(self, p, mat):
        """p = 8 points: bottom 0-3 (ccw seen from above), top 4-7."""
        for idx in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.quad([p[i] for i in idx], mat)

    def absorb(self, Q, cx=0.0, cy=0.0, rot=0.0, dz=0.0):
        """Copy another piece in, turned `rot` degrees about z and moved."""
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        b = len(self.v)
        self.v += [(x * ca - y * sa + cx, x * sa + y * ca + cy, z + dz) for x, y, z in Q.v]
        self.f += [tuple(i + b for i in f) for f in Q.f]
        self.m += Q.m
        self.s += Q.s

    # ---- hand-worked solids (the human kit's block(): bevelled, lumpy, chipped) ----
    def blk(self, center, size, mat, basis=None, bevel=0.02, lump=0.005, res=0.12, wonky=0.0, chips=0.0, shade=None):
        r = self.r
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        if wonky:
            for v in bm.verts:
                v.co += Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * wonky
        rad = min(bevel, min(size) * 0.45)
        for axis in range(3):
            h = size[axis] / 2
            cuts = [-h + rad, h - rad, -h + rad * 0.35, h - rad * 0.35]
            n = int(size[axis] / res)
            cuts += [-h + size[axis] * i / (n + 1) for i in range(1, n + 1)]
            nrm = Vector([1 if i == axis else 0 for i in range(3)])
            for c in sorted(set(round(c, 4) for c in cuts)):
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=nrm * c, plane_no=nrm)
        half = Vector(size) / 2
        seed = Vector((r.uniform(0, 99), r.uniform(0, 99), r.uniform(0, 99)))
        bm.normal_update()
        moves = []
        for v in bm.verts:
            p = v.co.copy()
            inner = Vector([max(-half[i] + rad, min(half[i] - rad, p[i])) for i in range(3)])
            d = p - inner
            edge = sum(1 for i in range(3) if abs(p[i]) > half[i] - rad * 1.1)
            if d.length > rad:
                p = inner + d.normalized() * rad
            nn = d.normalized() if d.length > 1e-5 else v.normal.copy()
            wave = noise.noise(p * 4.0 + seed) + 0.45 * noise.noise(p * 13.0 + seed)
            chip = max(0.0, noise.noise(p * 8.0 + seed * 3) - 0.2) * chips if edge >= 2 else 0.0
            moves.append((v, p + nn * (wave * lump - chip)))
        for v, p in moves:
            v.co = p
        M = Matrix.Translation(Vector(center))
        if basis is not None:
            ax, ay, az = [Vector(a).normalized() for a in basis]
            M = M @ Matrix(((ax.x, ay.x, az.x, 0), (ax.y, ay.y, az.y, 0), (ax.z, ay.z, az.z, 0), (0, 0, 0, 1)))
        bm.transform(M)
        if shade is not None:
            self.shade = shade
        for f in bm.faces:
            self.quad([lv.co for lv in f.verts], mat)
        bm.free()

    def box(self, x0, y0, z0, x1, y1, z1, mat, j=0.0, topin=0.0):
        sz = (x1 - x0, y1 - y0, z1 - z0)
        if min(sz) < 0.02:
            self.hexa([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], mat)
            return
        rough = mat in ('stone',)
        self.blk(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), sz, mat, bevel=0.04 if rough else 0.02,
                 lump=0.012 if rough else 0.005, res=0.4 if rough else 0.3, wonky=max(j, 0.006) * 0.6, chips=0.06 if rough else 0.03,
                 shade=self.grime(z0, z1, rough))

    def grime(self, z0, z1, rough=False):
        r = self.r
        k = r.uniform(0.82, 1.0)
        low = 0.55 + 0.45 * min(1.0, ((z0 + z1) / 2) / 1.1)
        k *= low if rough else 1.0
        return (k, k, k)

    def obox(self, c, ax, ay, az, hx, hy, hz, mat, j=0.0):
        self.blk(c, (2 * hx, 2 * hy, 2 * hz), mat, basis=(ax, ay, az), bevel=0.02, lump=0.004, res=0.2, wonky=max(j, 0.004),
                 chips=0.02, shade=self.grime(c[2], c[2]))

    def beam(self, a, b, w, mat, up=(0, 0, 1), j=0.005, sag=0.0):
        """A hewn timber from a to b. sag > 0 lets it bow down in the middle (built from a few bent segments)."""
        a, b = Vector(a), Vector(b)
        n = 4 if sag else 1
        pts = []
        for i in range(n + 1):
            t = i / n
            p = a.lerp(b, t)
            p.z -= sag * 4 * t * (1 - t) + (self.r.uniform(-1, 1) * 0.004 if sag else 0)
            pts.append(p)
        for p, q in zip(pts, pts[1:]):
            d = q - p
            L = d.length
            ax = d / L
            upv = Vector(up)
            ay = ax.cross(upv)
            if ay.length < 1e-4:
                ay = ax.cross(Vector((0, 1, 0)))
            ay.normalize()
            az = ay.cross(ax).normalized()
            self.blk((p + q) / 2, (L + (0.02 if n > 1 else 0), w * self.r.uniform(0.94, 1.06), w * self.r.uniform(0.94, 1.06)), mat,
                     basis=(ax, ay, az), bevel=0.022, lump=0.006, res=0.16, wonky=0.006, chips=0.03, shade=self.grime(0, 0))

    def peg(self, x, y, z, axis='y', mat='iron'):
        s = (0.05, 0.05, 0.05)
        s = tuple(0.12 if 'xyz'[i] == axis else 0.045 for i in range(3))
        self.blk((x, y, z), s, mat, bevel=0.015, lump=0.002, res=0.2)

    def shingle(self, c, ax, nrm, d, w, l, mat='roof', moss=0.0):
        """One roof tab: chamfered lower corners, thin at the head, thicker and curled at the tip."""
        r = self.r
        c, ax, nrm, d = Vector(c), Vector(ax), Vector(nrm), Vector(d)
        hw, hl = w / 2, l / 2
        cut = r.uniform(0.04, 0.09)
        outline = [(-hw, hl), (hw, hl), (hw, -hl + cut), (hw - r.uniform(0.02, 0.06), -hl), (-hw + r.uniform(0.02, 0.06), -hl), (-hw, -hl + cut)]
        curl = r.uniform(0.0, 0.03)
        top, bot = [], []
        for u, v in outline:
            t = 0.5 - v / l                     # 0 at the head, 1 at the tip
            out = 0.012 + 0.032 * t + curl * t * t + r.uniform(-0.004, 0.004)
            base = c + ax * u + d * v
            top.append(base + nrm * out)
            bot.append(base - nrm * 0.012)
        sh = r.uniform(0.62, 1.0)
        self.shade = (sh, sh, sh) if r.random() > moss else (sh * 0.7, sh * 0.9, sh * 0.6)
        self.quad(top, mat)
        self.quad(bot[::-1], mat)
        n = len(top)
        for k in range(n):
            k2 = (k + 1) % n
            self.quad([top[k], bot[k], bot[k2], top[k2]], mat)

    def tri_prism(self, pts2, x0, x1, mat):
        """Prism along x of a polygon given as (y,z) list (ccw seen from +x)."""
        n = len(pts2)
        self.shade = (0.8, 0.8, 0.8)
        for k in range(n):
            a, b = pts2[k], pts2[(k + 1) % n]
            self.quad([(x0, *a), (x0, *b), (x1, *b), (x1, *a)], mat)
        self.quad([(x1, *p) for p in pts2], mat)
        self.quad([(x0, *p) for p in reversed(pts2)], mat)
        self.shade = (1, 1, 1)

    # --- stone -------------------------------------------------------
    def stone_block(self, xa, xb, za, zb, T, mat='stone'):
        """One course-stone: a plain core slab, and a bevelled, lumpy, chipped facing stone on each side
        (the facing leans out at the foot of a wall: the battered footing)."""
        r = self.r
        zc = (za + zb) / 2
        depth = min(0.34, T / 2 - 0.1)
        c = T / 2 - depth
        if xb - xa > 0.04:
            self.shade = (0.5, 0.5, 0.5)
            self.hexa([(xa, -c, za), (xb, -c, za), (xb, c, za), (xa, c, za), (xa, -c, zb), (xb, -c, zb), (xb, c, zb), (xa, c, zb)], mat)
        low = 0.55 + 0.45 * min(1.0, zc / 1.1)
        for s in (1, -1):
            k = r.uniform(0.8, 1.0) * low
            lean = batter(zc) + r.uniform(-0.015, 0.03)
            ww, hh = xb - xa - 0.02, zb - za - 0.02
            if ww < 0.07 or hh < 0.07:
                continue
            self.blk(((xa + xb) / 2, s * (T / 2 - depth / 2 + lean / 2), zc), (ww, depth + lean, hh), mat,
                     bevel=0.04, lump=0.013, res=0.4, wonky=0.01, chips=0.06, shade=(k, k, k * r.uniform(0.95, 1.0)))

    def stone_wall(self, x0, x1, z0, z1, T, holes=(), mat='stone', bond=0.0):
        """Courses of rough stone filling x0..x1 (flush at the ends), z0..z1, uneven in height and length.
        holes = [(hx0, hx1, hz0, hz1)] left open (courses break on their edges)."""
        r = self.r
        zs = {z0, z1}
        for hx0, hx1, hz0, hz1 in holes:
            zs |= {hz0, hz1}
        zs = sorted(z for z in zs if z0 - 1e-6 <= z <= z1 + 1e-6)
        edges = [zs[0]]
        for z in zs[1:]:
            while z - edges[-1] > 0.52:
                edges.append(edges[-1] + r.uniform(0.3, 0.5) if z - edges[-1] > 0.85 else (edges[-1] + z) / 2)
            if z - edges[-1] > 1e-6:
                edges.append(z)
        for ci in range(len(edges) - 1):
            za, zb = edges[ci], edges[ci + 1]
            x = x0
            first = True
            while x < x1 - 1e-6:
                ln = r.uniform(0.55, 1.15) if not first else r.uniform(0.3, 0.8)
                first = False
                xb = min(x + ln, x1)
                if x1 - xb < 0.4:
                    xb = x1
                xa = x
                x = xb
                for hx0, hx1, hz0, hz1 in holes:
                    if hz0 - 1e-6 <= za and zb <= hz1 + 1e-6 and xb > hx0 and xa < hx1:
                        if (xa + xb) / 2 < (hx0 + hx1) / 2:
                            xb = min(xb, hx0)
                        else:
                            xa = max(xa, hx1)
                if xb - xa > 0.15:
                    self.stone_block(xa, xb, za, zb, T, mat)

    # --- merlons / frames -------------------------------------------
    def merlons(self, x0, x1, y0, y1, z, h=0.75, w=0.9, gap=0.6, mat='stone'):
        r = self.r
        n = int((x1 - x0 + gap) // (w + gap))
        span = n * w + (n - 1) * gap
        s = (x1 - x0 - span) / 2 + x0
        for k in range(n):
            a = s + k * (w + gap)
            hh = h * r.uniform(0.85, 1.08)
            d = y1 - y0
            k1 = r.uniform(0.8, 1.0)
            self.blk((a + w / 2, (y0 + y1) / 2, z + hh * 0.3), (w * r.uniform(0.94, 1.0), d, hh * 0.6), mat, bevel=0.04, lump=0.012,
                     res=0.18, wonky=0.012, chips=0.07, shade=(k1, k1, k1))
            self.blk((a + w / 2, (y0 + y1) / 2 + r.uniform(-0.02, 0.02), z + hh * 0.78), (w * r.uniform(0.78, 0.9), d * 0.92, hh * 0.44), mat,
                     bevel=0.07, lump=0.014, res=0.18, wonky=0.015, chips=0.08, shade=(k1, k1, k1))

    def frame(self, x0, x1, z0, z1, T, mat='timber', t=0.2):
        """Timber surround for a rectangular opening (posts, lintel, pegs at the joints)."""
        h = T / 2
        for s in (1, -1):
            yy = h + 0.04 if s > 0 else -h - 0.04
            self.box(x0 - t, yy - 0.07, z0, x0, yy + 0.07, z1 + t, mat, j=0.006)
            self.box(x1, yy - 0.07, z0, x1 + t, yy + 0.07, z1 + t, mat, j=0.006)
            self.box(x0 - t, yy - 0.08, z1, x1 + t, yy + 0.08, z1 + t, mat, j=0.006)
            for px in (x0 - t / 2, x1 + t / 2):
                self.peg(px, yy + 0.07 * s, z1 + t / 2, 'y')

    # --- build -------------------------------------------------------
    def build(self, mats, shade_smooth=True):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.v, [], self.f)
        me.update()
        for m in mats:
            me.materials.append(m)
        for p, mi in zip(me.polygons, self.m):
            p.material_index = mi
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        uv = bm.loops.layers.uv.new('UVMap')
        col = bm.loops.layers.color.new('Col')
        for f, sh in zip(bm.faces, self.s):
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for l in f.loops:
                p = l.vert.co
                l[uv].uv = ((p.y, p.z) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y))
                l[col] = (*sh, 1.0)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = shade_smooth
        me.set_sharp_from_angle(angle=math.radians(50))
        return ob


# =====================================================================
# Pieces
# =====================================================================
WT = 1.6        # fortification wall thickness
WH = 3.3        # wall body height; merlons bring it to 4.05
HT = 0.9        # house wall thickness


def merl_top(P, x0, x1, T, outer=1):
    P.merlons(x0, x1, outer * (T / 2 - 0.5) if outer > 0 else -T / 2, T / 2 if outer > 0 else -(T / 2 - 0.5), WH)


def wall_straight(name='SM_Orc_Wall_Straight'):
    P = Piece(name)
    P.stone_wall(-2, 2, 0, WH, WT)
    P.merlons(-2, 2, WT / 2 - 0.5, WT / 2, WH)
    P.box(-2, -WT / 2 + 0.02, WH - 0.001, 2, WT / 2 - 0.55, WH + 0.04, 'timber', j=0.004)  # plank walk edge
    return P


def wall_corner():
    P = Piece('SM_Orc_Wall_Corner')
    # arm along +x (from centre), arm along +y, joined by a square pier
    h = WT / 2
    P.stone_wall(h, 2, 0, WH, WT)                      # +x arm
    P.merlons(h, 2, h - 0.5, h, WH, w=0.8, gap=0.5)
    Q = Piece('tmp', seed=7)
    Q.stone_wall(h, 2, 0, WH, WT)
    Q.merlons(h, 2, h - 0.5, h, WH, w=0.8, gap=0.5)
    P.absorb(Q, rot=90)
    # corner pier, taller with a heavy timber cap
    P.stone_wall(-h, h, 0, WH, 2 * h)
    P.box(-h - 0.05, -h - 0.05, WH, h + 0.05, h + 0.05, WH + 0.3, 'timber', j=0.01)
    P.box(-h + 0.1, -h + 0.1, WH + 0.3, h - 0.1, h - 0.1, WH + 0.55, 'roof', topin=0.2)
    return P


def wall_end():
    P = Piece('SM_Orc_Wall_End')
    P.stone_wall(-2, 2, 0, WH, WT)
    P.merlons(-2, 1.0, WT / 2 - 0.5, WT / 2, WH)
    for s in (-1, 1):
        P.box(1.0 + 0.0, s * 0.3 - 0.2, 0, 1.4, s * 0.3 + 0.2, 0.01, 'stone')
    # buttress pier at the free end
    P.box(1.4, -WT / 2 - 0.2, 0, 2.0, WT / 2 + 0.2, WH + 0.6, 'stone', j=0.015, topin=0.05)
    return P


def wall_hoarded():
    P = Piece('SM_Orc_Wall_Hoarded')
    P.stone_wall(-2, 2, 0, WH, WT)
    # timber gallery on top: posts, plates, boards, shingle shed roof
    for x in (-1.95, -0.65, 0.65, 1.95):
        x = max(min(x, 1.9), -1.9)
        P.box(x - 0.1, -0.7, WH, x + 0.1, -0.5, WH + 1.8, 'timber', j=0.01)
        P.box(x - 0.1, 0.5, WH, x + 0.1, 0.7, WH + 2.2, 'timber', j=0.01)
        P.beam((x, -0.6, WH + 1.8), (x, 0.6, WH + 2.2), 0.18, 'timber')
    P.box(-2, -0.75, WH + 1.55, 2, -0.45, WH + 1.8, 'timber', j=0.006)
    P.box(-2, 0.45, WH + 2.0, 2, 0.75, WH + 2.25, 'timber', j=0.006)
    for k in range(7):                                       # board wall, with firing slits
        zz = WH + 0.05 + k * 0.23
        if k in (3, 4):
            for a, b in ((-2, -1.3), (-0.7, 0.7), (1.3, 2)):
                P.box(a, 0.62, zz, b, 0.7, zz + 0.22, 'timber', j=0.004)
        else:
            P.box(-2, 0.62, zz, 2, 0.7, zz + 0.22, 'timber', j=0.004)
    slope = Vector((0, 0.7, 1.9 * 0 + 0.7)).normalized()   # placeholder, overwritten
    d = Vector((0, 1.9, 0.7)).normalized()
    nrm = Vector((0, -0.7, 1.9)).normalized()
    for k in range(9):                                      # shingle shed roof, tab by tab
        t = 0.2 + k * 0.4
        x = -2.05 + (0.13 if k % 2 else 0.0)
        while x < 2.05:
            x1 = min(x + P.r.uniform(0.27, 0.4), 2.05)
            c = Vector(((x + x1) / 2, -1.0 + t * 1.9 / 2.02 , WH + 1.62 + t * 0.7 / 2.02)) + nrm * 0.03
            P.shingle(c, (1, 0, 0), nrm, d, x1 - x + 0.02, 0.5, moss=0.05)
            x = x1
    for x in (-1.9, -0.65, 0.65, 1.9):
        P.beam((x, -0.72, WH + 1.78), (x, 0.0, WH + 2.1), 0.14, 'timber')
        P.peg(x, -0.8, WH + 1.72, 'y')
    return P


def stairs_straight(rise=2.0, name='SM_Orc_Stair_Straight'):
    P = Piece(name)
    n = int(rise / 0.25)
    run = CELL / n
    for k in range(n):
        P.stone_block(-2 + k * run, -2 + (k + 1) * run, 0, (k + 1) * rise / n, 1.6)
    # side checks
    for s in (-1, 1):
        P.box(-2, s * 0.8 - (0.0 if s < 0 else 0.15), 0, 2, s * 0.8 + (0.15 if s < 0 else 0.0), 0.3 + rise, 'stone', j=0.01, topin=0.02)
    return P


def landing(h=2.0):
    P = Piece('SM_Orc_Landing_4x4x2')
    P.stone_wall(-2, 2, 0, h, 4.0)
    P.box(-2, -2, h, 2, 2, h + 0.08, 'timber', j=0.002)
    return P


def add_rot(P, Q, cx, cy, rot, dz=0.0):
    """Copy piece Q into P, turned `rot` degrees about z and moved to (cx, cy)."""
    P.absorb(Q, cx, cy, rot, dz)


def tower_square(kind):
    names = {'base': 'SM_Orc_Tower_Base', 'door': 'SM_Orc_Tower_Base_Door', 'mid': 'SM_Orc_Tower_Mid', 'top': 'SM_Orc_Tower_Top'}
    P = Piece(names[kind])
    H = 4.0
    door = [(-0.9, 0.9, 0, 2.4), (-0.75, 0.75, 2.4, 2.9), (-0.55, 0.55, 2.9, 3.25)]   # corbelled arch
    slit = [(-0.12, 0.12, 1.2, 2.7)]
    front = door if kind == 'door' else slit if kind == 'mid' else []
    side = slit if kind in ('mid', 'top') else []
    # four 1 m thick walls forming a ring: front/back span the full width, sides fit between
    Q = Piece('t', seed=1); Q.stone_wall(-2, 2, 0, H, 1.0, holes=front); add_rot(P, Q, 0, -1.5, 0)
    Q = Piece('t', seed=2); Q.stone_wall(-2, 2, 0, H, 1.0, holes=[]);    add_rot(P, Q, 0, 1.5, 0)
    Q = Piece('t', seed=3); Q.stone_wall(-1, 1, 0, H, 1.0, holes=[]);    add_rot(P, Q, -1.5, 0, 90)
    Q = Piece('t', seed=4); Q.stone_wall(-1, 1, 0, H, 1.0, holes=[]);    add_rot(P, Q, 1.5, 0, 90)
    if kind == 'door':
        Q = Piece('t', seed=5); Q.frame(-0.9, 0.9, 0, 2.4, 1.0); add_rot(P, Q, 0, -1.5, 0)
    for k in range(4):   # tie beams under the floor above
        P.box(-1.0, -1.0 + k * 0.55 - 0.1, H - 0.4, 1.0, -1.0 + k * 0.55 + 0.1, H - 0.2, 'timber', j=0.006)
    if kind == 'top':
        P.box(-1.0, -1.0, H - 0.2, 1.0, 1.0, H, 'timber')
        Q = Piece('t', seed=6)
        Q.merlons(-2, 2, 1.5, 2.0, 0, h=0.8, w=0.8, gap=0.55)
        add_rot(P, Q, 0, 0, 0, H); add_rot(P, Q, 0, 0, 180, H)
        Q = Piece('t', seed=7)
        Q.merlons(-1.5, 1.5, 1.5, 2.0, 0, h=0.8, w=0.8, gap=0.55)
        add_rot(P, Q, 0, 0, 90, H); add_rot(P, Q, 0, 0, 270, H)
    return P


def tower_roof():
    P = Piece('SM_Orc_Tower_Roof_Hip')
    oh = 0.7
    half = 2 + oh
    ht = 3.6
    # shingle rows on four planes
    pyramid(P, half, ht, 0.02)
    # timber wall plate under the eaves
    P.box(-2.1, -2.1, 0, 2.1, -1.9, 0.3, 'timber', j=0.005)
    P.box(-2.1, 1.9, 0, 2.1, 2.1, 0.3, 'timber', j=0.005)
    P.box(-2.1, -1.9, 0, -1.9, 1.9, 0.3, 'timber', j=0.005)
    P.box(1.9, -1.9, 0, 2.1, 1.9, 0.3, 'timber', j=0.005)
    P.beam((0, 0, ht - 0.1), (0, 0, ht + 1.4), 0.18, 'timber')
    P.box(-0.35, -0.35, ht + 1.0, 0.35, 0.35, ht + 1.12, 'iron')
    return P


def pyramid(P, half, ht, z0):
    # solid volume
    apex = (0, 0, ht)
    c = [(-half, -half, z0), (half, -half, z0), (half, half, z0), (-half, half, z0)]
    for k in range(4):
        P.quad([c[k], c[(k + 1) % 4], apex], 'timber')
    P.quad(c[::-1], 'timber')
    S = math.hypot(half, ht)
    rows = int(S / 0.38)
    r = P.r
    for side in range(4):
        ang = side * math.pi / 2
        ca, sa = math.cos(ang), math.sin(ang)
        def rot(x, y):
            return (x * ca - y * sa, x * sa + y * ca)
        up = Vector((0, 0, 1))
        sdir = Vector((0, ht, half)).normalized() * -1  # placeholder (overwritten below)
        # in side-local frame: eave at y=-half going up toward +y,z
        d = Vector((0, half, ht)).normalized()                   # up-slope
        nrm = Vector((0, -ht, half)).normalized()                # outward normal
        for k in range(rows):
            t = k * 0.38 + 0.19
            frac = 1 - t / S
            w = half * frac
            if w < 0.2:
                continue
            x = -w
            while x < w - 0.05:
                sw = r.uniform(0.26, 0.4)
                x1 = min(x + sw, w)
                xm = (x + x1) / 2
                base = Vector((xm, -half * frac if False else -half + (half * t / S) * 1.0, 0))
                # point on slope
                y = -half + t * (half / S)
                z = z0 + t * (ht / S)
                cen = Vector((xm, y, z)) + nrm * 0.03
                ax = Vector((1, 0, 0))
                cw = rotv(cen, ca, sa)
                P.shingle(cw, rotv(ax, ca, sa), rotv(nrm, ca, sa), rotv(d, ca, sa), (x1 - x) + 0.02, 0.5, moss=0.05)
                x = x1


def rotv(v, ca, sa):
    return Vector((v[0] * ca - v[1] * sa, v[0] * sa + v[1] * ca, v[2]))


def roof_gable(W, D, name, oh=0.6, pitch=42, hall=False):
    """Roof on a W x D footprint (ridge along x). Pivot: centre, at the wall top."""
    P = Piece(name)
    r = P.r
    hd = D / 2 + oh
    hw = W / 2 + 0.4
    rise = (D / 2 + oh) * math.tan(math.radians(pitch))
    ht = rise - oh * math.tan(math.radians(pitch)) * 0
    ez = -0.3
    # solid roof volume
    poly = [(-hd, ez), (0, ez + rise), (hd, ez), (hd - 0.15, 0.0), (-hd + 0.15, 0.0)]
    poly = [(-hd, ez), (-hd + 0.0, ez), (-(D / 2), 0.0), (D / 2, 0.0), (hd, ez), (0, ez + rise)]
    P.tri_prism(poly[::-1] if False else [(-hd, ez), (0, ez + rise), (hd, ez), (D / 2, 0.0), (-D / 2, 0.0)], -hw, hw, 'timber')
    # shingles on both slopes
    S = math.hypot(hd, rise)
    d = Vector((0, hd, rise)).normalized()
    for side in (1, -1):
        dd = Vector((0, side * d.y, d.z))
        nn = Vector((0, -side * -d.z * -1, 0))
        nrm = Vector((0, side * rise, hd)).normalized()
        rows = int(S / 0.4)
        for k in range(rows):
            t = k * 0.4 + 0.2
            y = side * (hd - t * hd / S)
            z = ez + t * rise / S
            x = -hw
            off = 0.0 if k % 2 else 0.17
            x += off
            while x < hw - 0.05:
                sw = r.uniform(0.27, 0.4)
                x1 = min(x + sw, hw)
                if x1 - x > 0.08:
                    cen = Vector(((x + x1) / 2, y, z)) + nrm * 0.03
                    P.shingle(cen, (1, 0, 0), nrm, Vector((0, -side * hd, rise)).normalized(), (x1 - x) + 0.02, 0.52, moss=0.05)
                x = x1
    # rafter tails along both eaves, and curved brackets under them
    for s_ in (1, -1):
        x = -hw + 0.3
        while x < hw - 0.2:
            P.blk((x, s_ * (hd + 0.1), ez - 0.02), (0.1, 0.5, 0.14), 'timber', bevel=0.02, lump=0.004, res=0.2, wonky=0.006, chips=0.03)
            x += 0.62
        x = -hw + 0.9
        while x < hw - 0.5:
            P.beam((x, s_ * (D / 2 - 0.02), -0.5), (x, s_ * (hd - 0.05), ez + 0.02), 0.13, 'timber', sag=0.03 * 0)
            x += 1.8
    # ridge cap
    P.box(-hw - 0.1, -0.12, ez + rise - 0.05, hw + 0.1, 0.12, ez + rise + 0.2, 'timber', j=0.006)
    # eave fascia boards
    for s in (1, -1):
        P.box(-hw, s * hd - 0.05 if s > 0 else -hd - 0.05, ez - 0.14, hw, s * hd + 0.05 if s > 0 else -hd + 0.05, ez + 0.12, 'timber', j=0.004)
    # upswept ridge ends (bargeboard 'horns'), gentle curve
    for s in (1, -1):
        prev = Vector((s * (hw + 0.1), 0, ez + rise + 0.07))
        for k in range(1, 6):
            t = k / 5
            nxt = Vector((s * (hw + 0.1 + 0.55 * t), 0, ez + rise + 0.07 + 0.75 * t * t))
            P.beam(prev, nxt, 0.22 * (1 - 0.55 * t) + 0.06, 'timber')
            prev = nxt
    # smoke louver on halls
    if hall:
        z0 = ez + rise
        for dx in (-0.3, 0.3):
            P.box(dx - 0.06, -0.45, z0, dx + 0.06, 0.45, z0 + 0.5, 'timber', j=0.004)
        P.box(-0.55, -0.55, z0 + 0.5, 0.55, 0.55, z0 + 0.65, 'roof', topin=0.15)
    return P


def house_shell(W, D, name, door_x=0.0, windows=(), hall=False):
    """Hollow stone shell, 4 m tall, pivot centre, z=0. Door on the front (y = -D/2)."""
    P = Piece(name)
    H = 4.0
    T = HT
    dw = 1.0 if not hall else 1.6
    dh = 2.5 if not hall else 3.3
    front_holes = [(door_x - dw / 2, door_x + dw / 2, 0, dh * 0.8),
                   (door_x - dw / 2 + 0.15, door_x + dw / 2 - 0.15, dh * 0.8, dh)]
    for wx in windows:
        front_holes.append((wx - 0.35, wx + 0.35, 1.5, 2.5))
    back_holes = [(wx - 0.35, wx + 0.35, 1.5, 2.5) for wx in windows]
    def wall(length, holes, cx, cy, rot):
        Q = Piece('t', seed=int(cx * 3 + cy * 5 + length) + 9)
        Q.stone_wall(-length / 2, length / 2, 0, H, T, holes=holes)
        for hx0, hx1, hz0, hz1 in holes:
            pass
        P.absorb(Q, cx, cy, rot)
    wall(W, front_holes, 0, -D / 2 + T / 2, 0)
    wall(W, back_holes, 0, D / 2 - T / 2, 0)
    wall(D - 2 * T, [], -W / 2 + T / 2, 0, 90)
    wall(D - 2 * T, [], W / 2 - T / 2, 0, 90)
    # door frame and lintel beam in front; window shutters/sills
    yf = -D / 2
    P.box(door_x - dw / 2 - 0.2, yf - 0.1, 0, door_x - dw / 2, yf + T + 0.02, dh + 0.2, 'timber', j=0.006)
    P.box(door_x + dw / 2, yf - 0.1, 0, door_x + dw / 2 + 0.2, yf + T + 0.02, dh + 0.2, 'timber', j=0.006)
    P.box(door_x - dw / 2 - 0.2, yf - 0.12, dh, door_x + dw / 2 + 0.2, yf + T + 0.02, dh + 0.2, 'timber', j=0.006)
    for wx in windows:
        for yy in (yf, D / 2 - T):
            P.box(wx - 0.5, yy - 0.06, 1.4, wx + 0.5, yy + T + 0.06, 1.5, 'stone', j=0.01)    # sill
            P.box(wx - 0.45, yy - 0.08, 2.5, wx + 0.45, yy + T + 0.08, 2.75, 'timber', j=0.006)
    # top plate (the roof rests on it)
    P.box(-W / 2 - 0.05, -D / 2 - 0.05, H, W / 2 + 0.05, -D / 2 + 0.2, H + 0.18, 'timber', j=0.005)
    P.box(-W / 2 - 0.05, D / 2 - 0.2, H, W / 2 + 0.05, D / 2 + 0.05, H + 0.18, 'timber', j=0.005)
    if hall:  # buttress piers on the long walls
        for k in range(1, int(W // 4)):
            x = -W / 2 + k * 4
            for s in (-1, 1):
                y0, y1 = (-D / 2 - 0.5, -D / 2 + 0.05) if s < 0 else (D / 2 - 0.05, D / 2 + 0.5)
                P.box(x - 0.35, y0, 0, x + 0.35, y1, H - 0.4, 'stone', j=0.02, topin=0.12)
    return P


def floor_slab():
    P = Piece('SM_Orc_Floor_Plank_4x4')
    for k in range(10):
        w = 0.4
        P.box(-2 + k * w, -2, -0.02, -2 + (k + 1) * w - 0.012, 2, 0.12, 'timber', j=0.004)
    for y in (-1.2, 1.2):
        P.box(-2, y - 0.12, -0.3, 2, y + 0.12, -0.02, 'timber')
    return P


def hall_arch():
    """A timber bent for the great hall: two posts and a curved cruck-like arch across 8 m."""
    P = Piece('SM_Orc_Hall_Arch_8m')
    for s in (-1, 1):
        P.box(s * 3.8 - 0.25, -0.25, 0, s * 3.8 + 0.25, 0.25, 3.8, 'timber', j=0.01)
        P.box(s * 3.8 - 0.4, -0.4, 0, s * 3.8 + 0.4, 0.4, 0.5, 'stone', j=0.01, topin=0.06)
    prev = Vector((-3.8, 0, 3.7))
    for k in range(1, 13):
        t = k / 12
        x = -3.8 + 7.6 * t
        z = 3.7 + 1.9 * math.sin(math.pi * t) ** 0.85
        nxt = Vector((x, 0, z))
        P.beam(prev, nxt, 0.36, 'timber', up=(0, 1, 0))
        prev = nxt
    P.beam((-1.2, 0, 4.6), (1.2, 0, 4.6), 0.2, 'timber', sag=0.03)
    for t in (0.2, 0.5, 0.8):
        P.peg(-3.8 + 7.6 * t, -0.2, 3.7 + 1.9 * math.sin(math.pi * t) ** 0.85, 'y')
    return P


def gatehouse():
    """Gatehouse 8 wide x 4 deep x 4 tall with a corbelled-arch passage; set a wall-top on it."""
    P = Piece('SM_Orc_Gatehouse')
    holes = []
    z = 0.0
    wd = 1.7
    steps = [(0, 2.4, 1.7), (2.4, 2.9, 1.6), (2.9, 3.3, 1.35), (3.3, 3.65, 0.95)]
    for a, b, hw in steps:
        holes.append((-hw, hw, a, b))
    Q = Piece('t', seed=88)
    Q.stone_wall(-4, 4, 0, 4.0, 4.0, holes=holes)
    P.absorb(Q)
    for s in (-1, 1):                 # heavy timber frame at both faces
        y0, y1 = (2.0 - 0.02, 2.14) if s > 0 else (-2.14, -2.0 + 0.02)
        P.box(-1.9, y0, 0, -1.7, y1, 2.55, 'timber', j=0.006)
        P.box(1.7, y0, 0, 1.9, y1, 2.55, 'timber', j=0.006)
        P.box(-1.9, y0, 2.4, 1.9, y1, 2.6, 'timber', j=0.006)
    for k in range(7):                # ceiling beams across the passage
        P.box(-1.6, -2 + 0.3 + k * 0.55 - 0.12, 3.55, 1.6, -2 + 0.3 + k * 0.55 + 0.12, 3.75, 'timber', j=0.006)
    P.merlons(-4, 4, 1.5, 2.0, 4.0, h=0.75, w=1.0, gap=0.7)
    P.merlons(-4, 4, -2.0, -1.5, 4.0, h=0.75, w=1.0, gap=0.7)
    return P


def gate_doors():
    """Two leaves, pivot at the hinge line (middle of the opening, bottom). Closed."""
    P = Piece('SM_Orc_Gate_Doors')
    for s in (-1, 1):
        x0 = 0.02 if s > 0 else -1.62
        for k in range(8):
            xa = x0 + k * 0.2
            P.box(xa, -0.15, 0, xa + 0.19, 0.15, 2.35 + (0.0 if k % 2 else 0.04), 'timber', j=0.006)
        for z in (0.5, 1.2, 1.9):
            P.box(x0, -0.2, z, x0 + 1.6, 0.2, z + 0.16, 'iron', j=0.004)
        P.box(x0 + (1.2 if s > 0 else 0.25), -0.24, 1.1, x0 + (1.3 if s > 0 else 0.35), 0.24, 1.2, 'iron')
    return P


def barrel():
    P = Piece('SM_Orc_Barrel')
    n = 12
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        prof = [(0.0, 0.34), (0.2, 0.39), (0.45, 0.43), (0.7, 0.39), (0.9, 0.34)]
        for (z0, r0), (z1, r1) in zip(prof, prof[1:]):
            P.quad([(r0 * math.cos(a0), r0 * math.sin(a0), z0), (r0 * math.cos(a1), r0 * math.sin(a1), z0),
                    (r1 * math.cos(a1), r1 * math.sin(a1), z1), (r1 * math.cos(a0), r1 * math.sin(a0), z1)], 'timber')
        P.quad([(0.3 * math.cos(a1), 0.3 * math.sin(a1), 0.9), (0.3 * math.cos(a0), 0.3 * math.sin(a0), 0.9), (0, 0, 0.9)], 'timber')
    for z, rr in ((0.15, 0.4), (0.7, 0.4)):
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            P.quad([(rr * math.cos(a0), rr * math.sin(a0), z), (rr * math.cos(a1), rr * math.sin(a1), z),
                    (rr * math.cos(a1) * 1.02, rr * math.sin(a1) * 1.02, z + 0.07), (rr * math.cos(a0) * 1.02, rr * math.sin(a0) * 1.02, z + 0.07)], 'iron')
    return P


def crate():
    P = Piece('SM_Orc_Crate')
    P.box(-0.4, -0.4, 0, 0.4, 0.4, 0.8, 'timber', j=0.008)
    for x in (-0.42, 0.34):
        for y in (-0.42, 0.34):
            P.box(x, y, 0, x + 0.08, y + 0.08, 0.8, 'timber', j=0.004)
    P.box(-0.43, -0.43, 0.36, 0.43, 0.43, 0.44, 'iron')
    return P


def hide_rack():
    P = Piece('SM_Orc_Hide_Rack')
    for x in (-1.0, 1.0):
        P.box(x - 0.08, -0.08, 0, x + 0.08, 0.08, 2.1, 'timber', j=0.006)
        P.beam((x, -0.5, 0), (x, 0, 1.6), 0.08, 'timber')
        P.beam((x, 0.5, 0), (x, 0, 1.6), 0.08, 'timber')
    P.box(-1.1, -0.06, 1.95, 1.1, 0.06, 2.1, 'timber', j=0.005)
    for x0, x1, z0 in ((-0.85, -0.1, 0.55), (0.1, 0.85, 0.7)):
        P.box(x0, -0.015, z0, x1, 0.015, 1.95, 'hide', j=0.03)
    return P


def weapon_rack():
    P = Piece('SM_Orc_Weapon_Rack')
    for x in (-0.9, 0.9):
        P.box(x - 0.07, -0.25, 0, x + 0.07, -0.11, 1.6, 'timber', j=0.006)
        P.box(x - 0.07, 0.11, 0, x + 0.07, 0.25, 1.6, 'timber', j=0.006)
    for z in (0.6, 1.2):
        P.box(-0.95, -0.04, z, 0.95, 0.04, z + 0.07, 'timber', j=0.004)
    for k, x in enumerate((-0.6, -0.2, 0.2, 0.6)):
        P.beam((x, 0, 0.2), (x + 0.05, 0.0, 1.9), 0.05, 'timber', up=(0, 1, 0))
        P.box(x - 0.06, -0.02, 1.85, x + 0.07, 0.02, 2.05, 'iron')
    return P


def fire_pit():
    P = Piece('SM_Orc_Fire_Pit')
    n = 10
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = 0.9 * math.cos(a), 0.9 * math.sin(a)
        P.box(x - 0.2, y - 0.17, 0, x + 0.2, y + 0.17, 0.32, 'stone', j=0.04, topin=0.04)
    P.box(-0.5, -0.04, 0.05, 0.5, 0.04, 0.18, 'timber', j=0.01)
    P.box(-0.04, -0.5, 0.05, 0.04, 0.5, 0.18, 'timber', j=0.01)
    return P


def fence():
    P = Piece('SM_Orc_Fence_Timber_4')
    for x in (-1.95, 0.0, 1.95):
        P.box(x - 0.1, -0.1, 0, x + 0.1, 0.1, 1.45, 'timber', j=0.01, topin=0.03)
    for z in (0.45, 0.95):
        P.box(-2, -0.05, z, 2, 0.05, z + 0.14, 'timber', j=0.008)
    return P


def bench():
    P = Piece('SM_Orc_Bench')
    P.box(-0.9, -0.2, 0.45, 0.9, 0.2, 0.55, 'timber', j=0.005)
    for x in (-0.7, 0.7):
        P.box(x - 0.08, -0.14, 0, x + 0.08, 0.14, 0.45, 'timber', j=0.006)
    return P


def firewood():
    P = Piece('SM_Orc_Firewood_Stack')
    r = P.r
    for row in range(5):
        for k in range(7 - row // 2 * 0):
            x = -0.9 + k * 0.27 + (0.13 if row % 2 else 0)
            if x > 0.95:
                continue
            P.box(x - 0.12, -0.3, row * 0.22, x + 0.12, 0.3, row * 0.22 + 0.21, 'timber', j=0.01, topin=0.02)
    return P


# =====================================================================
def sheet(objs, outdir, w=2400, h=1500):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.samples = 24
    scn.cycles.device = 'CPU'
    scn.render.resolution_x, scn.render.resolution_y = w, h
    scn.render.filepath = os.path.join(outdir, 'orc_kit_sheet.png')
    world = bpy.data.worlds.new('w') if not scn.world else scn.world
    scn.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.62, 0.72, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = 0.45
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
    bpy.context.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=300, location=(30, 20, -0.02))
    g = bpy.context.object
    gm = bpy.data.materials.new('g')
    gm.diffuse_color = (0.25, 0.27, 0.2, 1)
    gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.25, 0.27, 0.2, 1)
    g.data.materials.append(gm)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    bpy.context.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 66
    cam.location = (31, -58, 60)
    cam.rotation_euler = (math.radians(55), 0, 0)
    scn.view_settings.view_transform = 'Standard'
    scn.camera = cam
    bpy.ops.render.render(write_still=True)


def main(fbxdir, rdir):
    os.makedirs(fbxdir, exist_ok=True)
    os.makedirs(rdir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = get_mats()
    pieces = [
        ('walls', wall_straight()), ('walls', wall_corner()), ('walls', wall_end()), ('walls', wall_hoarded()),
        ('walls', gatehouse()), ('walls', gate_doors()),
        ('stairs', stairs_straight()), ('stairs', landing()),
        ('towers', tower_square('base')), ('towers', tower_square('door')), ('towers', tower_square('mid')),
        ('towers', tower_square('top')), ('towers', tower_roof()),
        ('houses', house_shell(8, 4, 'SM_Orc_House_Small_8x4', 0.0, (-2.5, 2.5))),
        ('houses', house_shell(12, 4, 'SM_Orc_House_Long_12x4', -2.0, (-5, 1.5, 4.5))),
        ('houses', house_shell(16, 8, 'SM_Orc_Hall_Great_16x8', 0.0, (-6, -3, 3, 6), hall=True)),
        ('houses', roof_gable(8, 4, 'SM_Orc_Roof_Gable_8x4')),
        ('houses', roof_gable(12, 4, 'SM_Orc_Roof_Gable_12x4')),
        ('houses', roof_gable(16, 8, 'SM_Orc_Roof_Gable_Hall_16x8', oh=0.8, pitch=38, hall=True)),
        ('houses', hall_arch()), ('houses', floor_slab()),
        ('clutter', barrel()), ('clutter', crate()), ('clutter', hide_rack()), ('clutter', weapon_rack()),
        ('clutter', fire_pit()), ('clutter', fence()), ('clutter', bench()), ('clutter', firewood()),
    ]
    objs = {}
    for grp, P in pieces:
        objs[P.name] = (grp, P.build(mats))
    # export each piece as its own FBX (pivot & ground as built)
    for name, (grp, ob) in objs.items():
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        d = os.path.join(fbxdir, grp)
        os.makedirs(d, exist_ok=True)
        bpy.ops.export_scene.fbx(filepath=os.path.join(d, name + '.fbx'), use_selection=True,
                                 axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE',
                                 add_leaf_bones=False, bake_space_transform=False)
    # lay out the preview sheet (not exported): roofs sit on their shells
    rows = {'walls': 0, 'stairs': 7, 'towers': 16, 'houses': 30, 'clutter': 44}
    nxt = {k: 0.0 for k in rows}
    shell_of = {'SM_Orc_Roof_Gable_8x4': 'SM_Orc_House_Small_8x4', 'SM_Orc_Roof_Gable_12x4': 'SM_Orc_House_Long_12x4',
                'SM_Orc_Roof_Gable_Hall_16x8': 'SM_Orc_Hall_Great_16x8', 'SM_Orc_Tower_Roof_Hip': 'SM_Orc_Tower_Top'}
    for name, (grp, ob) in objs.items():
        if name in shell_of:
            continue
        bb = [Vector(c) for c in ob.bound_box]
        w = max(c.x for c in bb) - min(c.x for c in bb)
        ob.location = (nxt[grp] + w / 2, rows[grp], 0)
        nxt[grp] += w + 3
    for rn, sn in shell_of.items():
        objs[rn][1].location = objs[sn][1].location + Vector((0, 0, 4.0))
    sheet(objs, rdir)
    stats = {n: (len(o.data.polygons)) for n, (g, o) in objs.items()}
    for n, c in stats.items():
        print('%-34s %6d faces' % (n, c))


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    main(argv[0], argv[1])
