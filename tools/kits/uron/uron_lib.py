"""Building blocks for the Uron kit (Blender, scripted).

Units: centimetres (same as Unreal). Grid cell = 400. Pivot = ground, centre of the piece.
Every function adds geometry to a Piece; a Piece becomes one mesh (one movable actor in Unreal).
"""
import bmesh, bpy, math, random, zlib
from mathutils import Vector, Matrix

V = Vector
# Material slots (same order idea as the human kit: walls, roof, timber, ...).
# In Unreal: Custom Primitive Data 0-2 tints walls, 3-5 roof, 6-8 timber; 1 1 1 = original colour.
MATS = ["M_Uron_Wall", "M_Uron_Roof", "M_Uron_Timber", "M_Uron_Stone", "M_Uron_Iron"]
WALL, ROOF, TIMB, STONE, IRON = range(5)


class Piece:
    def __init__(s, name):
        s.name = name
        s.bm = bmesh.new()
        s.uv = s.bm.loops.layers.uv.verify()
        s.rnd = random.Random(zlib.crc32(name.encode()))
        s.recalc = True

    # ---------- raw helpers ----------
    def _face(s, verts, mat, uvs=None, smooth=False):
        try:
            f = s.bm.faces.new(verts)
        except ValueError:
            return None
        f.material_index = mat
        f.smooth = smooth
        if uvs:
            for lp, uv in zip(f.loops, uvs):
                lp[s.uv].uv = uv
            f.tag = True
        return f

    # ---------- tube / log ----------
    def tube(s, pts, radii, mat=WALL, seg=10, noise=0.05, caps=(True, True), uvscale=100.0, rough=0.02):
        pts = [V(p) for p in pts]
        n = len(pts)
        rr = s.rnd
        tang = (pts[-1] - pts[0]).normalized()
        ref = V((0, 0, 1)) if abs(tang.z) < 0.9 else V((1, 0, 0))
        rings, frames, arc = [], [], [0.0]
        for i in range(1, n):
            arc.append(arc[-1] + (pts[i] - pts[i - 1]).length)
        for i in range(n):
            a = pts[max(i - 1, 0)]
            b = pts[min(i + 1, n - 1)]
            t = (b - a).normalized()
            u = t.cross(ref)
            if u.length < 1e-4:
                u = t.cross(V((0, 1, 0)))
            u.normalize()
            v = t.cross(u).normalized()
            frames.append((t, u, v))
            wob = 1 + noise * rr.uniform(-1, 1) if 0 < i < n - 1 else 1.0
            ring = []
            for j in range(seg):
                ang = 2 * math.pi * j / seg
                r = radii[i] * wob * (1 + rough * rr.uniform(-1, 1))
                ring.append(s.bm.verts.new(pts[i] + (u * math.cos(ang) + v * math.sin(ang)) * r))
            rings.append(ring)
        for i in range(n - 1):
            circ = 2 * math.pi * radii[i] / uvscale
            for j in range(seg):
                j1 = (j + 1) % seg
                u0, u1 = j / seg * circ, (j + 1) / seg * circ
                s._face([rings[i][j], rings[i][j1], rings[i + 1][j1], rings[i + 1][j]], mat,
                        [(u0, arc[i] / uvscale), (u1, arc[i] / uvscale), (u1, arc[i + 1] / uvscale), (u0, arc[i + 1] / uvscale)],
                        smooth=True)
        for end, cap in ((0, caps[0]), (n - 1, caps[1])):
            if not cap or radii[end] < 1.0:
                continue
            c = s.bm.verts.new(pts[end])
            dup = [s.bm.verts.new(v.co) for v in rings[end]]
            for j in range(seg):
                j1 = (j + 1) % seg
                a0, a1 = 2 * math.pi * j / seg, 2 * math.pi * j1 / seg
                R = radii[end] / uvscale
                s._face([c, dup[j1], dup[j]] if end == 0 else [c, dup[j], dup[j1]], mat,
                        [(0.5, 0.5), (0.5 + R * math.cos(a1), 0.5 + R * math.sin(a1)), (0.5 + R * math.cos(a0), 0.5 + R * math.sin(a0))]
                        if end == 0 else
                        [(0.5, 0.5), (0.5 + R * math.cos(a0), 0.5 + R * math.sin(a0)), (0.5 + R * math.cos(a1), 0.5 + R * math.sin(a1))])

    def log(s, p0, p1, r0, r1=None, mat=WALL, seg=10, noise=0.05, tip=0.0, bend=0.0, spacing=55, caps=(True, True), rough=0.02):
        p0, p1 = V(p0), V(p1)
        r1 = r0 if r1 is None else r1
        ax = p1 - p0
        L = ax.length
        d = ax / L
        ref = V((0, 0, 1)) if abs(d.z) < 0.9 else V((1, 0, 0))
        u = d.cross(ref).normalized()
        v = d.cross(u).normalized()
        bd = s.rnd.uniform(0, 6.283)
        nr = max(2, int(L / spacing) + 1)
        ts = [k / (nr - 1) * (1 - tip) for k in range(nr)] if tip else [k / (nr - 1) for k in range(nr)]
        fac = [1.0] * len(ts)
        if tip:
            ts += [1 - tip * 0.4, 1.0]
            fac += [0.62, 0.08]
        pts, rad = [], []
        for t, f in zip(ts, fac):
            c = p0 + ax * t
            if bend:
                c += (u * math.cos(bd) + v * math.sin(bd)) * (math.sin(math.pi * t) * bend)
            pts.append(c)
            rad.append((r0 + (r1 - r0) * t) * f)
        s.tube(pts, rad, mat, seg, noise, caps, rough=rough)

    # ---------- boxes ----------
    def obox(s, c, size, basis=None, mat=TIMB, bevel=1.0, seg=1):
        ex, ey, ez = basis if basis else (V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)))
        c = V(c)
        ret = bmesh.ops.create_cube(s.bm, size=1.0)
        vs = ret["verts"]
        for v in vs:
            x, y, z = v.co
            v.co = c + ex * (x * size[0]) + ey * (y * size[1]) + ez * (z * size[2])
        for f in {f for v in vs for f in v.link_faces}:
            f.material_index = mat
        b = min(bevel, 0.35 * min(size))
        if b > 0.05:
            edges = list({e for v in vs for e in v.link_edges})
            bmesh.ops.bevel(s.bm, geom=edges, offset=b, offset_type="OFFSET", segments=seg, profile=0.5, affect="EDGES")

    def box(s, x0, x1, y0, y1, z0, z1, mat=TIMB, bevel=1.0, seg=1):
        s.obox(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), None, mat, bevel, seg)

    # ---------- prism from a profile in the y-z plane, extruded along x ----------
    def prism(s, pts_yz, x0, x1, mat=TIMB):
        a = [s.bm.verts.new((x0, y, z)) for y, z in pts_yz]
        b = [s.bm.verts.new((x1, y, z)) for y, z in pts_yz]
        n = len(a)
        for i in range(n):
            j = (i + 1) % n
            s._face([a[i], a[j], b[j], b[i]], mat)
        s._face(a, mat)
        s._face(b[::-1], mat)

    # ---------- rock / boulder ----------
    def blob(s, c, radii, mat=STONE, sub=2, noise=0.18, flat_bottom=None):
        c = V(c)
        ret = bmesh.ops.create_icosphere(s.bm, subdivisions=sub, radius=1.0)
        vs = ret["verts"]
        k = s.rnd.uniform(0, 100)
        for v in vs:
            d = v.co.copy().normalized()
            n = 1 + noise * math.sin(d.x * 3.1 + k) * math.cos(d.y * 2.7 + k * 1.3) + noise * 0.5 * math.sin(d.z * 4.3 + k * 0.7)
            v.co = c + V((d.x * radii[0] * n, d.y * radii[1] * n, d.z * radii[2] * n))
            if flat_bottom is not None and v.co.z < flat_bottom:
                v.co.z = flat_bottom
        for f in {f for v in vs for f in v.link_faces}:
            f.material_index = mat
            f.smooth = True

    # ---------- transforms ----------
    def transform(s, mat3=None, loc=(0, 0, 0)):
        m = Matrix.Translation(V(loc)) @ (mat3.to_4x4() if mat3 else Matrix.Identity(4))
        bmesh.ops.transform(s.bm, matrix=m, verts=s.bm.verts)

    def mirror_x(s):
        for v in s.bm.verts:
            v.co.x = -v.co.x

    def clamp_x(s, lo, hi):
        for v in s.bm.verts:
            v.co.x = min(max(v.co.x, lo), hi)

    # ---------- finish ----------
    def finish(s):
        bm = s.bm
        if s.recalc:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        for f in bm.faces:
            if f.tag:
                continue
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for lp in f.loops:
                p = lp.vert.co / 100.0
                lp[s.uv].uv = (p.y, p.z) if ax == 0 else ((p.x, p.z) if ax == 1 else (p.x, p.y))
        me = bpy.data.meshes.new("SM_Uron_" + s.name)
        bm.to_mesh(me)
        bm.free()
        for m in MATS:
            me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        return me


def shingle_field(s, origin, ex, es, n, length, width_fn, course=26.0, w=17.4, mat=ROOF, seed=1):
    """Overlapping wooden shingles on a plane. origin = lowest centre point, ex across, es up the slope,
    n = outward normal. width_fn(s) = total width at distance s up the slope (centred on origin)."""
    rr = random.Random(seed)
    row = 0
    sd = 0.0
    while sd < length - 4:
        W = width_fn(sd)
        if W < 8:
            break
        edges = [-W / 2]
        x = -W / 2 + (w * 0.5 if row % 2 else w)
        while x < W / 2 - w * 0.3:
            edges.append(x)
            x += w
        edges.append(W / 2)
        ln = min(course * 1.75, length - sd)
        for a, b in zip(edges[:-1], edges[1:]):
            if b - a < 3:
                continue
            l2 = ln * rr.uniform(0.92, 1.04)
            cx = (a + b) / 2
            lift = rr.uniform(0.0, 0.8) + row * 0.0
            # tilt: lower edge lifts away from the roof a little (like real shingles)
            tilt = math.radians(rr.uniform(3, 6))
            es2 = (es * math.cos(tilt) + n * math.sin(tilt)).normalized()
            n2 = (n * math.cos(tilt) - es * math.sin(tilt)).normalized()
            c = origin + ex * cx + es * (sd + l2 / 2) + n * (1.2 + row * 0.04 + lift)
            s.obox(c, ((b - a) * rr.uniform(0.9, 0.97), l2, 1.4), (ex, es2, n2), mat, bevel=0.0)
        sd += course
        row += 1
