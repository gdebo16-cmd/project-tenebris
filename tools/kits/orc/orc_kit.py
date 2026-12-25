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
    'stone':  ('MI_Orc_Stone',  (0.05, 0.055, 0.05), (0.26, 0.27, 0.24), 2.6, 0.92, 1.1, 0.0),
    'roof':   ('MI_Orc_Roof',   (0.03, 0.02, 0.014), (0.20, 0.11, 0.06), 4.0, 0.8, 0.6, 0.0),
    'timber': ('MI_Orc_Timber', (0.03, 0.015, 0.007), (0.15, 0.08, 0.035), 5.0, 0.7, 0.8, 0.0),
    'hide':   ('MI_Orc_Hide',   (0.13, 0.08, 0.045), (0.36, 0.25, 0.15), 6.0, 0.9, 0.5, 0.0),
    'iron':   ('MI_Orc_Iron',   (0.015, 0.016, 0.018), (0.07, 0.07, 0.075), 9.0, 0.45, 0.3, 0.85),
}
MATS['bone'] = ('MI_Orc_Bone', (0.30, 0.26, 0.19), (0.78, 0.72, 0.60), 6.0, 0.7, 0.3, 0.0)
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

    def shingle(self, c, ax, nrm, d, w, l, mat='roof', moss=0.0, thick=1.0):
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
            out = (0.012 + 0.032 * t + curl * t * t + r.uniform(-0.004, 0.004)) * thick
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
    def stone_block(self, xa, xb, za, zb, T, mat='stone', edge=False):
        """One boulder of the wall: a plain core slab, and a big bevelled, lumpy, chipped facing stone on each side.
        The facing leans out at the foot (battered footing). `edge` keeps a stone square where the piece must butt flush."""
        r = self.r
        zc = (za + zb) / 2
        depth = min(0.42, T / 2 - 0.1)
        c = T / 2 - depth
        if xb - xa > 0.04:
            self.shade = (0.5, 0.5, 0.5)
            self.hexa([(xa, -c, za), (xb, -c, za), (xb, c, za), (xa, c, za), (xa, -c, zb), (xb, -c, zb), (xb, c, zb), (xa, c, zb)], mat)
        low = 0.55 + 0.45 * min(1.0, zc / 1.3)
        for s_ in (1, -1):
            k = r.uniform(0.75, 1.0) * low
            lean = batter(zc) + r.uniform(-0.03, 0.07)
            ww, hh = xb - xa - 0.03, zb - za - 0.03
            if ww < 0.1 or hh < 0.1:
                continue
            self.blk(((xa + xb) / 2, s_ * (T / 2 - depth / 2 + lean / 2), zc), (ww, depth + lean, hh), mat,
                     bevel=0.1, lump=0.03, res=0.5, wonky=0.012 if edge else 0.065, chips=0.12, shade=(k, k, k * r.uniform(0.95, 1.0)))

    def stone_wall(self, x0, x1, z0, z1, T, holes=(), mat='stone', bond=0.0):
        """Cyclopean masonry: big irregular boulders in wandering courses, small chinking stones in the gaps.
        holes = [(hx0, hx1, hz0, hz1)] left open (courses break on their edges)."""
        r = self.r
        zs = {z0, z1}
        hz = set()
        for hx0, hx1, hz0, hz1 in holes:
            zs |= {hz0, hz1}
            hz |= {hz0, hz1}
        zs = sorted(z for z in zs if z0 - 1e-6 <= z <= z1 + 1e-6)
        edges = [zs[0]]
        for z in zs[1:]:
            while z - edges[-1] > 1.1:
                edges.append(edges[-1] + r.uniform(0.6, 1.0) if z - edges[-1] > 1.6 else (edges[-1] + z) / 2)
            if z - edges[-1] > 1e-6:
                edges.append(z)
        for ci in range(len(edges) - 1):
            za, zb = edges[ci], edges[ci + 1]
            x = x0
            first = True
            while x < x1 - 1e-6:
                ln = r.uniform(0.9, 1.9) if not first else r.uniform(0.5, 1.2)
                first = False
                xb = min(x + ln, x1)
                if x1 - xb < 0.6:
                    xb = x1
                xa = x
                x = xb
                for hx0, hx1, hz0, hz1 in holes:
                    if hz0 - 1e-6 <= za and zb <= hz1 + 1e-6 and xb > hx0 and xa < hx1:
                        if (xa + xb) / 2 < (hx0 + hx1) / 2:
                            xb = min(xb, hx0)
                        else:
                            xa = max(xa, hx1)
                # boulders wander: overlap the course above/below a little unless that edge is a hole edge
                ba = za - (r.uniform(0.0, 0.12) if za > z0 + 1e-6 and not any(abs(za - h) < 1e-6 for h in hz) else 0)
                bb = zb + (r.uniform(0.0, 0.12) if zb < z1 - 1e-6 and not any(abs(zb - h) < 1e-6 for h in hz) else 0)
                if xb - xa > 0.25:
                    self.stone_block(xa, xb, ba, bb, T, mat, edge=(abs(xa - x0) < 1e-6 or abs(xb - x1) < 1e-6))
                    # a small chinking stone wedged in the joint above, now and then
                    if r.random() < 0.45 and xb - xa > 0.7 and bb < z1 - 0.3 and not any(abs(zb - h) < 1e-6 for h in hz):
                        cx = r.uniform(xa + 0.2, xb - 0.2)
                        self.stone_block(cx - 0.17, cx + 0.17, bb - 0.12, bb + 0.16, T, mat, edge=False)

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
WH = 5.2        # wall body height; merlons bring it to about 6 m
TH = 6.0        # one stacking step for towers (and the wall's total height)
HT = 0.9        # house wall thickness


def merl_top(P, x0, x1, T, outer=1):
    P.merlons(x0, x1, outer * (T / 2 - 0.5) if outer > 0 else -T / 2, T / 2 if outer > 0 else -(T / 2 - 0.5), WH)



def log_ends(P, x0, x1, y_face, z, step=1.5, out=0.3, both=True):
    """Round log ends poking through a stone wall: tie beams made visible (orc trademark)."""
    x = x0 + step / 2
    while x < x1:
        for s in ((1, -1) if both else (1,)):
            P.blk((x + P.r.uniform(-0.05, 0.05), s * (y_face + out / 2 - 0.05), z + P.r.uniform(-0.04, 0.04)), (0.26, out + 0.1, 0.26), 'timber',
                  bevel=0.05, lump=0.006, res=0.3, wonky=0.012, chips=0.04)
        x += step


def sweep(P, pts, w0, w1, mat='bone', up=(0, 0, 1)):
    """A tapering curved solid through the points (a tusk, a crest, a stake)."""
    n = len(pts) - 1
    for i in range(n):
        p, q = Vector(pts[i]), Vector(pts[i + 1])
        d = q - p
        L = d.length
        ax = d / L
        ay = ax.cross(Vector(up))
        if ay.length < 1e-4:
            ay = ax.cross(Vector((0, 1, 0)))
        ay.normalize()
        az = ay.cross(ax).normalized()
        w = w0 + (w1 - w0) * (i + 0.5) / n
        P.blk((p + q) / 2, (L + 0.03, w, w * 0.9), mat, basis=(ax, ay, az), bevel=min(0.03, w * 0.3), lump=0.004, res=0.5, wonky=0.003, chips=0.01,
              shade=(P.r.uniform(0.85, 1.0),) * 3)


def tusk(P, base, d0, d1, L, w0, mat='bone', n=7):
    """A curved tusk: leaves `base` along d0 and bends towards d1."""
    base, d0, d1 = Vector(base), Vector(d0).normalized(), Vector(d1).normalized()
    pts = [base + d0 * L * (i / n) + d1 * L * 0.62 * (i / n) ** 2 for i in range(n + 1)]
    sweep(P, pts, w0, 0.03, mat)


def spike(P, base, tip, w=0.14, mat='timber'):
    """A sharpened stake / spike: four-sided taper from `base` to a point at `tip`."""
    base, tip = Vector(base), Vector(tip)
    ax = (tip - base).normalized()
    p1 = ax.cross(Vector((0, 0, 1)))
    if p1.length < 1e-4:
        p1 = ax.cross(Vector((0, 1, 0)))
    p1.normalize()
    p2 = ax.cross(p1).normalized()
    bot = [base + p1 * (sx * w / 2) + p2 * (sy * w / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    top = [tip + p1 * (sx * 0.012) + p2 * (sy * 0.012) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    P.shade = (P.r.uniform(0.8, 1.0),) * 3
    P.hexa(bot + top, mat)


def stakes(P, x0, x1, y, z, out=1.2, rise=0.8, step=0.8):
    """A row of sharpened logs leaning out from a wall face (y is the face, out is the direction +1/-1)."""
    x = x0 + step / 2
    while x < x1:
        j = P.r.uniform(-0.1, 0.1)
        spike(P, (x + j, y - out * 0.1, z), (x + j + P.r.uniform(-0.08, 0.08), y + out * out_len(out, 1.2), z + rise * P.r.uniform(0.8, 1.2)), 0.2)
        x += step


def out_len(o, l):
    return l


def horn_post(P, x, y, h, lean=1.0, face='y'):
    """A carved door post: hewn shaft, iron ring, a hide-lashed band, and a bone tusk curving off the top."""
    P.blk((x, y, h / 2), (0.34, 0.34, h), 'timber', bevel=0.04, lump=0.008, res=0.4, wonky=0.012, chips=0.04)
    P.blk((x, y, h * 0.55), (0.42, 0.42, 0.09), 'iron', bevel=0.02, res=0.4)
    P.blk((x, y, h * 0.78), (0.4, 0.4, 0.28), 'hide', bevel=0.03, lump=0.01, res=0.4, wonky=0.01)
    tusk(P, (x, y, h - 0.05), (lean * 0.15, 0, 1), (lean, 0, 0.25), 1.5, 0.22)


def awning(P, x, y, w, z, depth=1.0):
    """A hide hood over a door, stretched on two sloped poles, with a ragged fringe."""
    d = Vector((0, 1.0, 0.45)).normalized()
    nrm = Vector((0, -0.45, 1.0)).normalized()
    P.blk((x, y - depth / 2 + 0.1, z + 0.1 + depth * 0.2), (w, 0.07, depth * 1.1), 'hide', basis=((1, 0, 0), nrm, d), bevel=0.02, lump=0.012,
          res=0.4, wonky=0.015)
    xx = x - w / 2 + 0.1
    while xx < x + w / 2 - 0.1:
        P.blk((xx, y - depth - 0.1, z - 0.1), (0.16, 0.05, P.r.uniform(0.22, 0.45)), 'hide', bevel=0.015, res=0.4, wonky=0.01)
        xx += 0.26
    for sx in (-1, 1):
        P.beam((x + sx * (w / 2 - 0.1), y + 0.1, z - 0.9), (x + sx * (w / 2 - 0.1), y - depth + 0.1, z - 0.05), 0.14, 'timber', sag=0.0)
    for sx in (-1, 1):
        spike(P, (x + sx * (w / 2 - 0.1), y - depth + 0.1, z - 0.05), (x + sx * (w / 2 - 0.1), y - depth - 0.3, z + 0.35), 0.12, 'bone')


def wall_straight(name='SM_Orc_Wall_Straight'):
    P = Piece(name)
    P.stone_wall(-2, 2, 0, WH, WT)
    P.merlons(-2, 2, WT / 2 - 0.5, WT / 2, WH)
    P.box(-2, -WT / 2 + 0.02, WH - 0.001, 2, WT / 2 - 0.55, WH + 0.04, 'timber', j=0.004)  # plank walk edge
    log_ends(P, -2, 2, WT / 2, WH - 0.9, step=2.0)
    # sharpened stakes leaning out below the parapet, hide trophy strips hanging between them
    x = -1.6
    while x < 2.0:
        j = P.r.uniform(-0.06, 0.06)
        spike(P, (x + j, WT / 2 - 0.1, WH - 0.9), (x + j, WT / 2 + 1.3, WH - 0.1), 0.2)
        x += 0.8
    for xs in (-1.2, 1.2):
        P.blk((xs, WT / 2 + 0.05, WH - 1.9), (0.5, 0.05, 1.3), 'hide', bevel=0.02, lump=0.012, res=0.4, wonky=0.02)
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
    spike(P, (0, 0, WH + 0.5), (0, 0, WH + 1.9), 0.26, 'bone')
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
    H = TH
    door = [(-1.0, 1.0, 0, 2.9), (-0.85, 0.85, 2.9, 3.5), (-0.65, 0.65, 3.5, 3.95)]   # corbelled arch
    slit = [(-0.13, 0.13, 1.8, 4.2)]
    front = door if kind == 'door' else slit if kind == 'mid' else []
    # four 1 m thick walls forming a ring: front/back span the full width, sides fit between
    Q = Piece('t', seed=1); Q.stone_wall(-2, 2, 0, H, 1.0, holes=front); add_rot(P, Q, 0, -1.5, 0)
    Q = Piece('t', seed=2); Q.stone_wall(-2, 2, 0, H, 1.0, holes=[]);    add_rot(P, Q, 0, 1.5, 0)
    Q = Piece('t', seed=3); Q.stone_wall(-1, 1, 0, H, 1.0, holes=[]);    add_rot(P, Q, -1.5, 0, 90)
    Q = Piece('t', seed=4); Q.stone_wall(-1, 1, 0, H, 1.0, holes=[]);    add_rot(P, Q, 1.5, 0, 90)
    if kind == 'door':
        Q = Piece('t', seed=5); Q.frame(-1.0, 1.0, 0, 2.9, 1.0); add_rot(P, Q, 0, -1.5, 0)
        horn_post(P, -1.55, -2.15, 3.6, lean=-1)
        horn_post(P, 1.55, -2.15, 3.6, lean=1)
    for k in range(4):   # tie beams under the floor above
        P.box(-1.0, -1.0 + k * 0.55 - 0.1, H - 0.4, 1.0, -1.0 + k * 0.55 + 0.1, H - 0.2, 'timber', j=0.006)
    # log ends through the stone on every face, one band per tower
    for rot in (0, 90, 180, 270):
        Q = Piece('t', seed=rot + 11)
        log_ends(Q, -1.6, 1.6, 2.0, 3.2 if kind != 'mid' else 1.1, step=1.6, out=0.28, both=False)
        add_rot(P, Q, 0, 0, rot)
    if kind == 'mid':    # a shuttered upper window on each wall, in carved timber
        for rot in (0, 90, 180, 270):
            Q = Piece('t', seed=rot + 21)
            Q.box(-0.5, 2.0, 4.6, 0.5, 2.12, 4.7, 'timber')
            Q.box(-0.5, 2.0, 5.5, 0.5, 2.12, 5.6, 'timber')
            Q.box(-0.5, 2.0, 4.6, -0.4, 2.12, 5.6, 'timber')
            Q.box(0.4, 2.0, 4.6, 0.5, 2.12, 5.6, 'timber')
            add_rot(P, Q, 0, 0, rot)
    if kind == 'top':
        P.box(-1.0, -1.0, H - 0.2, 1.0, 1.0, H, 'timber')
        # a corbel ring under the parapet: stone brackets stepping out
        for rot in (0, 90, 180, 270):
            Q = Piece('t', seed=rot + 31)
            x = -1.7
            while x < 1.8:
                Q.blk((x, 2.0 + 0.22, H - 0.55), (0.55, 0.5, 0.7), 'stone', bevel=0.05, lump=0.012, res=0.4, wonky=0.012, chips=0.07)
                Q.blk((x, 2.0 + 0.3, H - 0.12), (0.7, 0.62, 0.24), 'stone', bevel=0.04, lump=0.012, res=0.4, wonky=0.012, chips=0.07)
                x += 0.9
            add_rot(P, Q, 0, 0, rot)
        for rot in (0, 90, 180, 270):
            Q = Piece('t', seed=rot + 41)
            x = -1.5
            while x < 1.6:
                spike(Q, (x + 0.45, 2.1, H - 0.5), (x + 0.45, 3.3, H + 0.3), 0.2)
                x += 0.9
            add_rot(P, Q, 0, 0, rot)
        Q = Piece('t', seed=6)
        Q.merlons(-2, 2, 1.5, 2.0, 0, h=0.9, w=0.8, gap=0.55)
        add_rot(P, Q, 0, 0, 0, H); add_rot(P, Q, 0, 0, 180, H)
        Q = Piece('t', seed=7)
        Q.merlons(-1.5, 1.5, 1.5, 2.0, 0, h=0.9, w=0.8, gap=0.55)
        add_rot(P, Q, 0, 0, 90, H); add_rot(P, Q, 0, 0, 270, H)
    return P


def tower_roof():
    P = Piece('SM_Orc_Tower_Roof_Hip')
    oh = 0.7
    half = 2 + oh
    ht = 5.4
    # shingle rows on four planes
    pyramid(P, half, ht, 0.02)
    # timber wall plate under the eaves
    P.box(-2.1, -2.1, 0, 2.1, -1.9, 0.3, 'timber', j=0.005)
    P.box(-2.1, 1.9, 0, 2.1, 2.1, 0.3, 'timber', j=0.005)
    P.box(-2.1, -1.9, 0, -1.9, 1.9, 0.3, 'timber', j=0.005)
    P.box(1.9, -1.9, 0, 2.1, 1.9, 0.3, 'timber', j=0.005)
    P.beam((0, 0, ht - 0.1), (0, 0, ht + 1.0), 0.2, 'timber')
    for sgn in (-1, 1):   # two tusks off the apex, four more at the eave corners
        tusk(P, (0, 0, ht + 0.8), (sgn * 0.35, 0, 1), (sgn, 0, 0.3), 1.6, 0.2)
    for cx in (-1, 1):
        for cy in (-1, 1):
            tusk(P, (cx * 2.55, cy * 2.55, 0.15), (cx, cy, 0.5), (0, 0, 1), 1.3, 0.2)
    P.blk((0, 0, ht + 0.45), (0.38, 0.38, 0.09), 'iron', bevel=0.02, res=0.4)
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


def roof_gable(W, D, name, oh=0.9, pitch=60, hall=False, thatch=True):
    """Steep roof on a W x D footprint (ridge along x), eaves flicked up at the foot. Pivot: centre, at the wall top."""
    P = Piece(name)
    r = P.r
    hd = D / 2 + oh
    hw = W / 2 + 0.5
    rise = hd * math.tan(math.radians(pitch))
    ez = -0.4
    # profile (y, z) from the eave to the ridge; the lower 30% is flatter (the flick)
    prof = [(hd, ez), (hd * 0.68, ez + rise * 0.20), (0.0, ez + rise)]
    poly = [(-hd, ez), (-hd * 0.68, ez + rise * 0.20), (0, ez + rise), (hd * 0.68, ez + rise * 0.20), (hd, ez), (D / 2, 0.0), (-D / 2, 0.0)]
    P.tri_prism(poly, -hw, hw, 'timber')
    for side in (1, -1):
        for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
            dvec = Vector((0, -side * (y0 - y1), z1 - z0))
            S = dvec.length
            d = dvec.normalized()
            nrm = Vector((0, side * (z1 - z0), (y0 - y1))).normalized()
            rows = max(1, int(S / (0.4 if thatch else 0.4)))
            for k in range(rows):
                t = (k + 0.5) * S / rows
                y = side * y0 + (-side * (y0 - y1)) * (t / S)
                z = z0 + (z1 - z0) * (t / S)
                x = -hw + (0.0 if k % 2 else 0.1)
                while x < hw - 0.05:
                    x1 = min(x + (r.uniform(0.09, 0.16) if thatch else r.uniform(0.27, 0.4)), hw)
                    if x1 - x > 0.08:
                        cen = Vector(((x + x1) / 2, y, z)) + nrm * 0.03
                        P.shingle(cen, (1, 0, 0), nrm, d, (x1 - x) + 0.03, 0.95 if thatch else 0.56, moss=0.08, thick=3.0 if thatch else 1.0)
                    x = x1
    # rafter tails along both eaves, and curved brackets under them
    for s_ in (1, -1):
        x = -hw + 0.3
        while x < hw - 0.2:
            P.blk((x, s_ * (hd + 0.1), ez - 0.02), (0.1, 0.5, 0.14), 'timber', bevel=0.02, lump=0.004, res=0.2, wonky=0.006, chips=0.03)
            x += 0.62
        x = -hw + 0.9
        while x < hw - 0.5:
            P.beam((x, s_ * (D / 2 - 0.02), -0.6), (x, s_ * (hd - 0.05), ez + 0.02), 0.15, 'timber', sag=0.0)
            P.beam((x, s_ * (D / 2 - 0.02), -1.4), (x, s_ * (D / 2 + 0.55), -0.4), 0.12, 'timber')
            x += 1.8
    # gable ends: a framed double-layer diamond lattice, a painted barge-board with a scalloped fringe,
    # a pendant finial under the apex
    for s_ in (1, -1):
        xg = s_ * (hw - 0.05)
        zt = ez + rise
        for layer, (off, wd) in enumerate(((0.0, 0.07), (0.05, 0.05))):
            for sgn in (1, -1):
                for c in [i * 0.42 for i in range(-14, 15)]:
                    pts = []
                    z = ez + 0.25
                    while z < zt - 0.35:
                        y = sgn * (z - ez) + c
                        if abs(y) < (hd * 0.6) * (1 - (z - ez) / rise) - 0.12:
                            pts.append((xg + s_ * (0.04 + off), y, z))
                        z += 0.06
                    if len(pts) > 3:
                        P.beam(pts[0], pts[-1], wd, 'timber')
        # lattice frame: a horizontal sill and mid rail, and a centre post
        P.beam((xg + s_ * 0.06, -hd * 0.6, ez + 0.2), (xg + s_ * 0.06, hd * 0.6, ez + 0.2), 0.16, 'timber')
        P.beam((xg + s_ * 0.06, 0, ez + 0.2), (xg + s_ * 0.06, 0, zt - 0.3), 0.14, 'timber')
        for sy in (1, -1):
            for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
                P.beam((xg + s_ * 0.12, sy * y0, z0 + 0.02), (xg + s_ * 0.12, sy * y1, z1 + 0.02), 0.22, 'hide')
                P.beam((xg + s_ * 0.2, sy * y0, z0 + 0.12), (xg + s_ * 0.2, sy * y1, z1 + 0.12), 0.16, 'timber')
                n_t = max(2, int(math.hypot(y0 - y1, z1 - z0) / 0.45))
                for k in range(n_t):                      # scalloped fringe hanging off the barge-board
                    t = (k + 0.5) / n_t
                    yy = y0 + (y1 - y0) * t
                    zz = z0 + (z1 - z0) * t
                    spike(P, (xg + s_ * 0.2, sy * yy, zz - 0.1), (xg + s_ * 0.2, sy * yy, zz - 0.42), 0.16, 'timber')
        P.blk((xg + s_ * 0.22, 0, zt - 0.55), (0.12, 0.12, 0.7), 'timber', bevel=0.03, res=0.5)
        P.blk((xg + s_ * 0.22, 0, zt - 0.95), (0.3, 0.3, 0.3), 'hide', bevel=0.1, lump=0.01, res=0.5)
    # ridge cap: a thick thatch roll with timber crossing-blocks
    P.blk((0, 0, ez + rise + 0.08), (2 * hw + 0.2, 0.55, 0.36), 'roof', bevel=0.16, lump=0.03, res=0.6, wonky=0.02, chips=0.02, shade=(0.8, 0.8, 0.8))
    for k in range(int(2 * hw // 1.1)):
        P.blk((-hw + 0.5 + k * 1.1, 0, ez + rise + 0.3), (0.12, 0.62, 0.14), 'timber', bevel=0.03, res=0.5)
    for s in (1, -1):    # eave fascia
        P.box(-hw, s * hd - 0.05 if s > 0 else -hd - 0.05, ez - 0.14, hw, s * hd + 0.05 if s > 0 else -hd + 0.05, ez + 0.12, 'timber', j=0.004)
    # tusks sweeping off both ridge ends; a carved cross-beam under each gable
    for s in (1, -1):
        tusk(P, (s * (hw + 0.1), 0, ez + rise + 0.1), (s, 0, 0.3), (0, 0, 1), 1.9, 0.26)
        P.beam((s * (hw - 0.05), -D / 2 + 0.3, ez + rise * 0.28), (s * (hw - 0.05), D / 2 - 0.3, ez + rise * 0.28), 0.2, 'timber', sag=0.04)
        P.beam((s * (hw - 0.05), 0, ez + rise * 0.28), (s * (hw - 0.05), 0, ez + rise * 0.9), 0.17, 'timber')
        for sy in (-1, 1):   # bone spikes at the eave corners
            spike(P, (s * (hw + 0.05), sy * hd, ez + 0.05), (s * (hw + 0.35), sy * (hd + 0.45), ez + 0.9), 0.2, 'bone')
    if hall:
        z0 = ez + rise
        for dx in (-0.3, 0.3):
            P.box(dx - 0.06, -0.45, z0, dx + 0.06, 0.45, z0 + 0.6, 'timber', j=0.004)
        P.box(-0.65, -0.65, z0 + 0.6, 0.65, 0.65, z0 + 0.78, 'roof', topin=0.15)
        for sx in (-1, 1):
            horn = Vector((sx * 0.65, 0, z0 + 0.78))
            P.beam(horn, horn + Vector((sx * 0.4, 0, 0.5)), 0.12, 'timber')
    return P


def lattice_rail(P, x0, x1, y, z, h=1.0, jet=0.0):
    """A railing with a top rail, posts and criss-cross lattice (like the cliff-village balconies)."""
    P.blk(((x0 + x1) / 2, y, z + h), (x1 - x0, 0.14, 0.12), 'timber', bevel=0.02, lump=0.004, res=0.5, wonky=0.006)
    P.blk(((x0 + x1) / 2, y, z + 0.1), (x1 - x0, 0.1, 0.1), 'timber', bevel=0.02, res=0.5)
    n = max(2, int((x1 - x0) / 0.8))
    st = (x1 - x0) / n
    for k in range(n + 1):
        P.blk((x0 + k * st, y, z + h / 2), (0.12, 0.12, h), 'timber', bevel=0.02, res=0.5, wonky=0.004)
    for k in range(n):
        xa, xb = x0 + k * st, x0 + (k + 1) * st
        P.beam((xa, y, z + 0.1), (xb, y, z + h), 0.05, 'timber')
        P.beam((xa, y, z + h), (xb, y, z + 0.1), 0.05, 'timber')


def gallery_front(P, W, D, door_x, dw, zs, depth=1.1):
    """A deck jutting out of the front of the upper storey, on timber posts with pointed arches under it, with a lattice rail."""
    yf = -D / 2
    x = -W / 2 + 0.1
    while x < W / 2 - 0.1:
        wd = min(P.r.uniform(0.28, 0.34), W / 2 - x)
        P.blk((x + wd / 2, yf - depth / 2 - 0.15, zs + 0.06), (wd - 0.01, depth + 0.3, 0.14), 'timber', bevel=0.02, lump=0.004, res=0.5, wonky=0.006,
              shade=(P.r.uniform(0.75, 0.95),) * 3)
        x += wd
    P.blk((0, yf - depth - 0.12, zs - 0.08), (W + 0.2, 0.26, 0.26), 'timber', bevel=0.03, lump=0.006, res=0.5, wonky=0.008)
    nb = max(2, round(W / 2.0))
    stp = W / nb
    py = yf - depth - 0.12
    for k in range(nb + 1):
        px = -W / 2 + k * stp
        px = min(max(px, -W / 2 + 0.15), W / 2 - 0.15)
        if abs(px - door_x) < dw / 2 + 0.7:
            continue
        P.blk((px, py, (zs - 0.1) / 2), (0.3, 0.3, zs - 0.1), 'timber', bevel=0.03, lump=0.006, res=0.5, wonky=0.008, chips=0.03)
    for k in range(nb):          # pointed timber arches between the posts
        xa, xb = -W / 2 + k * stp + 0.15, -W / 2 + (k + 1) * stp - 0.15
        if xa < door_x + dw / 2 + 0.7 and xb > door_x - dw / 2 - 0.7:
            continue
        # simple pointed arch: sweep up from each post to the middle
        mid = (xa + xb) / 2
        left = [(xa + (mid - xa) * (i / 6), py, zs - 0.55 + 0.7 * (i / 6) ** 1.7) for i in range(7)]
        right = [(xb - (xb - mid) * (i / 6), py, zs - 0.55 + 0.7 * (i / 6) ** 1.7) for i in range(7)]
        sweep(P, left, 0.16, 0.12, 'timber')
        sweep(P, right, 0.16, 0.12, 'timber')
    lattice_rail(P, -W / 2 + 0.1, W / 2 - 0.1, py, zs + 0.13, h=1.0)
    for sx in (-1, 1):           # side rails
        Q = Piece('t', seed=sx + 9)
        lattice_rail(Q, 0.0, depth + 0.2, 0.0, 0.0, h=1.0)
        # side rail runs along y: rotate and place
        P.absorb(Q, sx * (W / 2 - 0.1), py, 90, zs + 0.13)


def house_shell(W, D, name, door_x=0.0, windows=(), hall=False, H=8.0):
    """Hollow shell, pivot centre, z=0. Stone storey with a heavy timber-framed upper storey (jettied on the front),
    door on the front (y = -D/2) with carved posts and a hood. H is the wall height (roof pivots there)."""
    P = Piece(name)
    T = HT
    dw = 1.1 if not hall else 1.8
    dh = 2.6 if not hall else 3.4
    zs = 3.0 if not hall else 3.8           # top of the rock base
    front_holes = [(door_x - dw / 2, door_x + dw / 2, 0, dh * 0.8),
                   (door_x - dw / 2 + 0.15, door_x + dw / 2 - 0.15, dh * 0.8, dh)]
    for wx in windows:
        front_holes.append((wx - 0.35, wx + 0.35, 1.3, 2.3))
    back_holes = [(wx - 0.35, wx + 0.35, 1.3, 2.3) for wx in windows]

    def wall(length, holes, cx, cy, rot):
        Q = Piece('t', seed=int(cx * 3 + cy * 5 + length) + 9)
        Q.stone_wall(-length / 2, length / 2, 0, zs, T, holes=holes)
        P.absorb(Q, cx, cy, rot)
    wall(W, front_holes, 0, -D / 2 + T / 2, 0)
    wall(W, back_holes, 0, D / 2 - T / 2, 0)
    wall(D - 2 * T, [], -W / 2 + T / 2, 0, 90)
    wall(D - 2 * T, [], W / 2 - T / 2, 0, 90)
    # timber-framed upper storey: plank infill, posts every ~2 m, rails, and diagonal braces
    def upper(length, cx, cy, rot, jet, z0=None, z1=None):
        Q = Piece('u', seed=int(cx * 7 + cy * 3 + length) + 4)
        n = max(2, round(length / 2.0))
        step = length / n
        z0 = zs if z0 is None else z0
        z1 = H if z1 is None else z1
        x = -length / 2
        while x < length / 2 - 0.02:
            wd = min(Q.r.uniform(0.18, 0.28), length / 2 - x)
            Q.blk((x + wd / 2, jet * 1.0, (z0 + z1) / 2), (wd - 0.012, 0.16, z1 - z0 - 0.02 - Q.r.uniform(0, 0.03)), 'timber', bevel=0.02, lump=0.006,
                  res=0.5, wonky=0.004, chips=0.02, shade=(0.8, 0.8, 0.8))
            x += wd
        for k in range(n + 1):
            px = -length / 2 + k * step
            px = min(max(px, -length / 2 + 0.12), length / 2 - 0.12)
            Q.blk((px, jet * 1.0 + 0.06, (z0 + z1) / 2), (0.24, 0.3, z1 - z0), 'timber', bevel=0.03, lump=0.006, res=0.5, wonky=0.008, chips=0.03)
        for zz in (z0 + 0.12, z1 - 0.12):
            Q.blk((0, jet * 1.0 + 0.06, zz), (length, 0.3, 0.24), 'timber', bevel=0.03, lump=0.006, res=0.5, wonky=0.008, chips=0.03)
        for k in range(n):
            xa, xb = -length / 2 + k * step + 0.2, -length / 2 + (k + 1) * step - 0.2
            if k % 2:
                xa, xb = xb, xa
            Q.beam((xa, jet * 1.0 + 0.1, z0 + 0.25), (xb, jet * 1.0 + 0.1, z1 - 0.25), 0.15, 'timber')
            Q.peg(xa, jet * 1.0 + 0.27, z0 + 0.25, 'y')
        # a small shuttered window in the middle bay (not on the end walls)
        P.absorb(Q, cx, cy, rot)
    zm = (zs + H) / 2
    for z0_, z1_ in ((zs, zm), (zm, H)):
        upper(W, 0, -D / 2 + T / 2, 0, -0.3, z0_, z1_)
        upper(W, 0, D / 2 - T / 2, 0, 0.0, z0_, z1_)
        upper(D - 2 * T, -W / 2 + T / 2, 0, 90, 0.0, z0_, z1_)
        upper(D - 2 * T, W / 2 - T / 2, 0, 90, 0.0, z0_, z1_)
    gallery_front(P, W, D, door_x, dw, zs, depth=1.1)
    # a jetty beam course where the timber storey starts on the front, with joist ends
    P.blk((0, -D / 2 - 0.12, zs - 0.12), (W + 0.1, 0.36, 0.26), 'timber', bevel=0.04, lump=0.008, res=0.5, wonky=0.01, chips=0.04)
    x = -W / 2 + 0.2
    while x < W / 2:
        P.blk((x, -D / 2 - 0.34, zs - 0.12), (0.14, 0.2, 0.18), 'timber', bevel=0.03, lump=0.004, res=0.5, wonky=0.006)
        x += 0.5
    # door frame, carved posts and hood
    yf = -D / 2
    Q = Piece('t', seed=3)
    Q.frame(door_x - dw / 2, door_x + dw / 2, 0, dh, T)
    P.absorb(Q, 0, yf + T / 2)
    horn_post(P, door_x - dw / 2 - 0.65, yf - 0.35, dh + 0.9, lean=-1)
    horn_post(P, door_x + dw / 2 + 0.65, yf - 0.35, dh + 0.9, lean=1)
    for wx in windows:
        for yy in (yf, D / 2 - T):
            P.box(wx - 0.5, yy - 0.06, 1.6, wx + 0.5, yy + T + 0.06, 1.7, 'stone', j=0.01)    # sill
            P.box(wx - 0.45, yy - 0.08, 2.7, wx + 0.45, yy + T + 0.08, 2.95, 'timber', j=0.006)
    # top plate (the roof rests on it)
    P.box(-W / 2 - 0.05, -D / 2 - 0.05, H, W / 2 + 0.05, -D / 2 + 0.25, H + 0.2, 'timber', j=0.005)
    P.box(-W / 2 - 0.05, D / 2 - 0.25, H, W / 2 + 0.05, D / 2 + 0.05, H + 0.2, 'timber', j=0.005)
    if hall:  # buttress piers on the long walls, stepped
        for k in range(1, int(W // 4)):
            x = -W / 2 + k * 4
            for s in (-1, 1):
                if s < 0 and abs(x - door_x) < dw / 2 + 1.4:
                    continue          # never block the door
                y0, y1 = (-D / 2 - 0.55, -D / 2 + 0.05) if s < 0 else (D / 2 - 0.05, D / 2 + 0.55)
                P.box(x - 0.4, y0, 0, x + 0.4, y1, zs - 0.4, 'stone', j=0.02, topin=0.12)
                P.box(x - 0.3, y0 + 0.1 * (1 if s < 0 else 0), zs - 0.4, x + 0.3, y1 - 0.1 * (1 if s > 0 else 0), zs + 0.1, 'stone', j=0.02)
    return P


def rope_bridge():
    """An 8 m rope-and-plank bridge: deck top at z = 0.1, ropes slung between big end posts, V-truss rails like the cliff villages."""
    P = Piece('SM_Orc_Rope_Bridge_8m')
    L, Wd = 8.0, 2.0
    x = -L / 2 + 0.2
    while x < L / 2 - 0.15:
        wd = P.r.uniform(0.3, 0.38)
        P.blk((x + wd / 2, 0, 0.0), (wd - 0.04, Wd, 0.1), 'timber', bevel=0.02, lump=0.006, res=0.6, wonky=0.01, chips=0.03,
              shade=(P.r.uniform(0.7, 0.95),) * 3)
        x += wd
    for sy in (-1, 1):
        y = sy * (Wd / 2 - 0.05)
        P.beam((-L / 2, y, -0.12), (L / 2, y, -0.12), 0.1, 'hide', sag=0.18)              # deck rope
        P.beam((-L / 2, y, 1.15), (L / 2, y, 1.15), 0.07, 'hide', sag=0.12)               # hand rope
        n = 8
        for k in range(n + 1):
            px = -L / 2 + 0.25 + k * (L - 0.5) / n
            P.blk((px, y, 0.55), (0.1, 0.1, 1.1), 'timber', bevel=0.02, res=0.6, wonky=0.006)
            if k < n:
                nx = px + (L - 0.5) / n
                a_, b_ = ((px, y, 0.05), (nx, y, 1.12)) if k % 2 == 0 else ((px, y, 1.12), (nx, y, 0.05))
                P.beam(a_, b_, 0.06, 'timber')
    for sx in (-1, 1):                                            # heavy end posts with a tusk each
        for sy in (-1, 1):
            P.blk((sx * (L / 2 - 0.05), sy * (Wd / 2 + 0.05), 0.9), (0.38, 0.38, 1.9), 'timber', bevel=0.04, lump=0.008, res=0.5, wonky=0.012, chips=0.04)
            tusk(P, (sx * (L / 2 - 0.05), sy * (Wd / 2 + 0.05), 1.85), (0, sy * 0.15, 1), (0, sy, 0.2), 0.9, 0.16)
    return P


def gallery_walkway():
    """A 4 m timber walkway bay (deck top at z = 0.14) with lattice rails and curved brackets; snaps end to end."""
    P = Piece('SM_Orc_Gallery_Walkway_4')
    x = -2.0
    while x < 1.98:
        wd = min(P.r.uniform(0.28, 0.34), 2.0 - x)
        P.blk((x + wd / 2, 0, 0.0), (wd - 0.01, 2.0, 0.14), 'timber', bevel=0.02, lump=0.004, res=0.5, wonky=0.006, shade=(P.r.uniform(0.75, 0.95),) * 3)
        x += wd
    for sy in (-1, 1):
        P.blk((0, sy * 0.95, -0.2), (4.0, 0.22, 0.26), 'timber', bevel=0.03, lump=0.006, res=0.5, wonky=0.008)
        lattice_rail(P, -2.0, 2.0, sy * 0.95, 0.07, h=1.0)
    for sx in (-1.9, 0.0, 1.9):
        for sy in (-1, 1):
            P.beam((sx, sy * 0.95, -1.1), (sx, sy * 0.95, -0.1), 0.24, 'timber')
    return P


def arcade_bay():
    """One 4 m arcade bay: two posts, a pointed timber arch between them and a deck beam on top (stack/repeat along x)."""
    P = Piece('SM_Orc_Arcade_Bay_4')
    for sx in (-1, 1):
        P.blk((sx * 1.88, 0, 1.75), (0.3, 0.3, 3.5), 'timber', bevel=0.03, lump=0.006, res=0.5, wonky=0.008, chips=0.03)
        P.blk((sx * 1.88, 0, 0.12), (0.5, 0.5, 0.24), 'stone', bevel=0.05, lump=0.01, res=0.5, wonky=0.015, chips=0.06)
    left = [(-1.88 + 1.88 * (i / 8), 0, 2.4 + 1.0 * (i / 8) ** 1.7) for i in range(9)]
    right = [(1.88 - 1.88 * (i / 8), 0, 2.4 + 1.0 * (i / 8) ** 1.7) for i in range(9)]
    sweep(P, left, 0.2, 0.14, 'timber')
    sweep(P, right, 0.2, 0.14, 'timber')
    P.blk((0, 0, 3.6), (4.0, 0.34, 0.3), 'timber', bevel=0.03, lump=0.006, res=0.5, wonky=0.01, chips=0.03)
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
    for s_ in (-1, 1):
        P.box(s_ * 3.8 - 0.28, -0.28, 0, s_ * 3.8 + 0.28, 0.28, 5.8, 'timber', j=0.01)
        P.box(s_ * 3.8 - 0.45, -0.45, 0, s_ * 3.8 + 0.45, 0.45, 0.55, 'stone', j=0.01, topin=0.06)
    prev = Vector((-3.8, 0, 5.7))
    for k in range(1, 13):
        t = k / 12
        nxt = Vector((-3.8 + 7.6 * t, 0, 5.7 + 2.6 * math.sin(math.pi * t) ** 0.85))
        P.beam(prev, nxt, 0.4, 'timber', up=(0, 1, 0))
        prev = nxt
    P.beam((-1.4, 0, 7.2), (1.4, 0, 7.2), 0.22, 'timber', sag=0.04)
    for t in (0.2, 0.5, 0.8):
        P.peg(-3.8 + 7.6 * t, -0.22, 5.7 + 2.6 * math.sin(math.pi * t) ** 0.85, 'y')
    return P


def gatehouse():
    """Gatehouse 8 wide x 4 deep x 6 tall with a corbelled-arch passage; carved beam and posts on the front."""
    P = Piece('SM_Orc_Gatehouse')
    steps = [(0, 3.0, 1.8), (3.0, 3.6, 1.7), (3.6, 4.1, 1.4), (4.1, 4.5, 1.0)]
    holes = [(-hw, hw, a, b) for a, b, hw in steps]
    Q = Piece('t', seed=88)
    Q.stone_wall(-4, 4, 0, TH, 4.0, holes=holes)
    P.absorb(Q)
    for s_ in (-1, 1):                # heavy timber frame at both faces
        y0, y1 = (2.0 - 0.02, 2.16) if s_ > 0 else (-2.16, -2.0 + 0.02)
        P.box(-2.0, y0, 0, -1.8, y1, 3.15, 'timber', j=0.006)
        P.box(1.8, y0, 0, 2.0, y1, 3.15, 'timber', j=0.006)
        P.box(-2.0, y0, 3.0, 2.0, y1, 3.2, 'timber', j=0.006)
    for k in range(7):                # ceiling beams across the passage
        P.box(-1.7, -2 + 0.3 + k * 0.55 - 0.12, 4.45, 1.7, -2 + 0.3 + k * 0.55 + 0.12, 4.65, 'timber', j=0.006)
    # a carved crest beam over the arch, swept up at both ends, with log ends under it
    P.beam((-2.3, -2.25, 5.0), (2.3, -2.25, 5.0), 0.34, 'timber', sag=0.05)
    for s_ in (-1, 1):
        tusk(P, (s_ * 2.3, -2.25, 5.0), (s_, 0, 0.4), (0, 0, 1), 2.1, 0.3)
    for k in range(-3, 4):   # iron-tipped spikes along the crest beam
        spike(P, (k * 0.55, -2.3, 5.15), (k * 0.55, -2.4, 5.75), 0.13, 'iron')
    horn_post(P, -2.9, -2.4, 3.2, lean=-1)
    horn_post(P, 2.9, -2.4, 3.2, lean=1)
    Q = Piece('t', seed=5)
    log_ends(Q, -3.5, 3.5, 2.0, 5.2, step=1.75, out=0.3, both=False)
    P.absorb(Q)
    P.merlons(-4, 4, 1.5, 2.0, TH, h=0.8, w=1.0, gap=0.7)
    P.merlons(-4, 4, -2.0, -1.5, TH, h=0.8, w=1.0, gap=0.7)
    return P


def gate_doors():
    """Two leaves, pivot at the hinge line (middle of the opening, bottom). Closed."""
    P = Piece('SM_Orc_Gate_Doors')
    for s in (-1, 1):
        x0 = 0.02 if s > 0 else -1.62
        for k in range(8):
            xa = x0 + k * 0.2
            P.box(xa, -0.15, 0, xa + 0.19, 0.15, 3.2 + (0.0 if k % 2 else 0.05), 'timber', j=0.006)
        for z in (0.6, 1.6, 2.6):
            P.box(x0, -0.2, z, x0 + 1.6, 0.2, z + 0.16, 'iron', j=0.004)
        P.box(x0 + (1.2 if s > 0 else 0.25), -0.24, 1.1, x0 + (1.3 if s > 0 else 0.35), 0.24, 1.2, 'iron')
        for ix in range(4):
            for iz in range(6):
                spike(P, (x0 + 0.2 + ix * 0.4, -0.15, 0.45 + iz * 0.48), (x0 + 0.2 + ix * 0.4, -0.5, 0.45 + iz * 0.48), 0.1, 'iron')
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
    cam.data.ortho_scale = 92
    cam.location = (31, -70, 80)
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
        ('houses', house_shell(8, 4, 'SM_Orc_House_Small_8x4', 0.0, (-2.5, 2.5), H=8.0)),
        ('houses', house_shell(12, 4, 'SM_Orc_House_Long_12x4', -2.0, (-5, 1.5, 4.5), H=8.0)),
        ('houses', house_shell(16, 8, 'SM_Orc_Hall_Great_16x8', 0.0, (-6, -3, 3, 6), hall=True, H=10.0)),
        ('houses', roof_gable(8, 4, 'SM_Orc_Roof_Gable_8x4')),
        ('houses', roof_gable(12, 4, 'SM_Orc_Roof_Gable_12x4')),
        ('houses', roof_gable(16, 8, 'SM_Orc_Roof_Gable_Hall_16x8', oh=1.1, pitch=56, hall=True)),
        ('houses', hall_arch()), ('houses', floor_slab()),
        ('bridges', rope_bridge()), ('bridges', gallery_walkway()), ('bridges', arcade_bay()),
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
    rows = {'walls': 0, 'stairs': 7, 'towers': 16, 'houses': 38, 'bridges': 60, 'clutter': 70}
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
        objs[rn][1].location = objs[sn][1].location + Vector((0, 0, {'SM_Orc_Hall_Great_16x8': 10.0, 'SM_Orc_Tower_Top': TH}.get(sn, 8.0)))
    sheet(objs, rdir)
    stats = {n: (len(o.data.polygons)) for n, (g, o) in objs.items()}
    for n, c in stats.items():
        print('%-34s %6d faces' % (n, c))


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    main(argv[0], argv[1])
