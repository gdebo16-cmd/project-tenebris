"""Shared helpers for the castle interior kit: the Piece builder (adapted from the orc kit's Piece, so this kit stands alone),
materials, hand-worked solids, and the vertex-colour bake.

Vertex colour `Col` (RGBA): R soot/grime, G worn edges, B ambient occlusion + cavity, A per-part random.
Units: 1 BU = 1 m. Cell 4 m, storey 3 m (square human-castle towers stack every 3 m). Walls run along X, room side +y.
"""
import sys, os, math, random
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree

H = 3.0           # storey height (floor top to next floor top); matches the human castle tower stack of 300 uu
CELL = 4.0
WT = 0.8          # castle wall thickness

# slot key -> (Unreal slot, dark, light, noise scale, roughness, bump, metal)
MATS = {
    'stone':   ('M_CastleInt_Stone',   (0.13, 0.125, 0.11), (0.37, 0.34, 0.29), 2.2, 0.9, 0.8, 0.0),
    'wall':    ('M_CastleInt_Wall',    (0.38, 0.32, 0.24), (0.70, 0.63, 0.50), 6.0, 0.92, 0.4, 0.0),
    'floor':   ('M_CastleInt_Floor',   (0.07, 0.065, 0.06), (0.26, 0.24, 0.21), 2.2, 0.7, 0.6, 0.0),
    'timber':  ('M_CastleInt_Timber',  (0.04, 0.022, 0.01), (0.20, 0.11, 0.05), 5.0, 0.62, 0.8, 0.0),
    'iron':    ('M_CastleInt_Metal',   (0.02, 0.02, 0.022), (0.10, 0.10, 0.11), 9.0, 0.42, 0.3, 0.9),
    'fabric':  ('M_CastleInt_Fabric',  (0.07, 0.015, 0.02), (0.30, 0.06, 0.06), 22.0, 0.9, 0.5, 0.0),
    'fur':     ('M_CastleInt_Fur',     (0.12, 0.07, 0.04), (0.50, 0.36, 0.21), 14.0, 0.95, 0.9, 0.0),
    'pottery': ('M_CastleInt_Pottery', (0.12, 0.06, 0.03), (0.42, 0.22, 0.12), 6.0, 0.6, 0.3, 0.0),
    'glow':    ('M_CastleInt_Glow',    (0.9, 0.35, 0.05), (1.0, 0.75, 0.3), 5.0, 0.5, 0.0, 0.0),
    'foliage': ('M_CastleInt_Foliage', (0.04, 0.08, 0.02), (0.16, 0.26, 0.07), 12.0, 0.8, 0.5, 0.0),
    'straw':   ('M_CastleInt_Straw',   (0.25, 0.18, 0.06), (0.62, 0.5, 0.2), 25.0, 0.9, 0.6, 0.0),
    'trim':    ('M_CastleInt_Trim',    (0.55, 0.42, 0.14), (0.95, 0.78, 0.35), 8.0, 0.35, 0.2, 0.8),   # gilt, brass, polished marble inlay
}
MAT_ORDER = list(MATS)


def batter(z):
    return 0.0


class Piece:
    def __init__(self, name, seed=1):
        self.name = name
        self.v, self.f, self.m, self.s = [], [], [], []
        self.shade = (1.0, 1.0, 1.0)
        self.hulls = []                 # collision: convex hulls, each a list of points (exported as UCX_<name>_NN)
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
        self.hulls += [[(x * ca - y * sa + cx, x * sa + y * ca + cy, z + dz) for x, y, z in h] for h in Q.hulls]

    def col(self, x0, y0, z0, x1, y1, z1):
        """A box collision hull."""
        if x1 - x0 > 0.01 and y1 - y0 > 0.01 and z1 - z0 > 0.01:
            self.hulls.append([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])

    def colhull(self, pts):
        self.hulls.append([tuple(p) for p in pts])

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

    # --- build -------------------------------------------------------
    def build(self, mats, shade_smooth=True, weld=2e-5):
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
        col = bm.loops.layers.color.new('Col')
        for f, sh in zip(bm.faces, self.s):         # shade first (faces are still in build order), then weld
            for l in f.loops:
                l[col] = (*sh, 1.0)
        if weld:                                   # share vertices, so sculpted surfaces shade smooth instead of faceted
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        uv = bm.loops.layers.uv.new('UVMap')
        for f in bm.faces:
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for l in f.loops:
                p = l.vert.co
                l[uv].uv = ((p.y, p.z) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y))
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = shade_smooth
        me.set_sharp_from_angle(angle=math.radians(40))
        return ob
