"""Shared helpers for the Gehenna gothic kit (TenebrisUE). Self-contained: bpy + shapely + numpy.

Units: 1 BU = 1 m. Bay 4 m, storey 5 m. Walls run along X, pivot at the middle of the foot,
weather side -y, room side +y. Floor tops at z = 0.
Vertex colour `Col`: R soot/grime, G worn edges, B ambient occlusion + cavity, A per-part random.
Collision: UCX_<name>_NN boxes/hulls exported with the piece.
"""
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
from shapely.geometry import Polygon, MultiPolygon, box as sbox, Point
from shapely.ops import unary_union
import numpy as np

# material slots (Unreal swaps by slot name): key -> (slot, dark, light, noise scale, rough, bump, metal)
MATS = {
    'marble': ('M_Gehenna_Marble', (0.004, 0.004, 0.006), (0.032, 0.032, 0.04), 3.0, 0.12, 0.25, 0.0),
    'trim':   ('M_Gehenna_Trim',   (0.008, 0.008, 0.01), (0.06, 0.058, 0.062), 4.0, 0.2, 0.3, 0.0),
    'floor':  ('M_Gehenna_Floor',  (0.004, 0.004, 0.006), (0.04, 0.04, 0.05), 2.0, 0.08, 0.1, 0.0),
    'tile':   ('M_Gehenna_Tile',   (0.008, 0.01, 0.012), (0.05, 0.065, 0.07), 6.0, 0.3, 0.3, 0.4),   # dark dragon-scale slate (same values as the city set)
    'metal':  ('M_Gehenna_Metal',  (0.03, 0.025, 0.02), (0.28, 0.14, 0.05), 9.0, 0.38, 0.3, 0.9),
    'wood':   ('M_Gehenna_Wood',   (0.012, 0.007, 0.004), (0.07, 0.035, 0.016), 5.0, 0.55, 0.6, 0.0),
    'glass':  ('M_Gehenna_Glass',  (0.12, 0.004, 0.006), (0.02, 0.02, 0.12), 4.0, 0.05, 0.0, 0.0),
    'glow':   ('M_Gehenna_Glow',   (0.9, 0.2, 0.02), (1.0, 0.65, 0.15), 5.0, 0.5, 0.0, 0.0),
    'fabric': ('M_Gehenna_Fabric', (0.08, 0.005, 0.01), (0.28, 0.02, 0.03), 22.0, 0.9, 0.5, 0.0),
}
MAT_ORDER = list(MATS)
DEG = math.pi / 180.0


class Frame:
    """A drawing plane: point (u, v, w) -> origin + ex*u + ey*v + ez*w."""
    def __init__(s, origin=(0, 0, 0), ex=(1, 0, 0), ey=(0, 0, 1), ez=(0, 1, 0)):
        s.o, s.ex, s.ey, s.ez = Vector(origin), Vector(ex), Vector(ey), Vector(ez)

    def __call__(s, u, v, w=0.0):
        return s.o + s.ex * u + s.ey * v + s.ez * w

    def moved(s, rot_deg=0.0, off=(0, 0, 0)):
        R = Matrix.Rotation(rot_deg * DEG, 3, 'Z')
        return Frame(R @ s.o + Vector(off), R @ s.ex, R @ s.ey, R @ s.ez)


XZ_FRONT = Frame((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0))     # wall plane at y=0, depth towards -y (weather side)
XZ_ROOM = Frame((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))       # depth towards +y (room side)


def rings(p):
    """Rings of ONE shapely polygon: [exterior, hole, hole ...], each a list of (u, v)."""
    return [list(p.exterior.coords)[:-1]] + [list(i.coords)[:-1] for i in p.interiors]


def polys_of(g, min_area=4e-4):
    if g.is_empty:
        return []
    ps = list(g.geoms) if hasattr(g, 'geoms') else [g]
    return [p for p in ps if p.geom_type == 'Polygon' and p.area > min_area]


# ------------------------------------------------------------------ arches
def pointed_pts(x0, x1, zs, r=None, n=22, z0=None):
    """Outline of a pointed (gothic) arch opening: straight jambs from z0 to the springline zs, two arcs meeting at the apex.
    r = arc radius (width = equilateral; larger = more lancet)."""
    w = x1 - x0
    r = r or w
    r = max(r, w / 2 + 1e-4)
    ap = math.sqrt(r * r - (r - w / 2) ** 2)
    cL, cR = x0 + r, x1 - r
    pts = []
    if z0 is not None:
        pts += [(x0, z0), (x1, z0)]
    a_end = math.atan2(ap, (x0 + x1) / 2 - cL)          # apex angle seen from left arc centre
    for i in range(n + 1):                              # right jamb up the right arc towards the apex
        a = 0 + (math.atan2(ap, (x0 + x1) / 2 - cR) - 0) * i / n
        pts.append((cR + r * math.cos(a), zs + r * math.sin(a)))
    for i in range(1, n + 1):                           # then down the left arc
        a = math.atan2(ap, (x0 + x1) / 2 - cL) + (math.pi - math.atan2(ap, (x0 + x1) / 2 - cL)) * i / n
        pts.append((cL + r * math.cos(a), zs + r * math.sin(a)))
    return pts


def pointed(x0, x1, z0, zs, r=None):
    return Polygon(pointed_pts(x0, x1, zs, r, z0=z0)).buffer(0)


def arch_height(w, r=None):
    r = r or w
    return math.sqrt(r * r - (r - w / 2) ** 2)


def circle(cx, cz, rad, n=40):
    return Point(cx, cz).buffer(rad, resolution=max(4, n // 4))


def cusped_quatrefoil(cx, cz, R, lobes=4):
    """Quatrefoil/trefoil opening: overlapping circles."""
    rr = R * 0.5
    ps = [Point(cx + math.cos(2 * math.pi * k / lobes + math.pi / 2) * R * 0.52, cz + math.sin(2 * math.pi * k / lobes + math.pi / 2) * R * 0.52).buffer(rr, 8)
          for k in range(lobes)]
    return unary_union(ps + [Point(cx, cz).buffer(R * 0.32, 8)])


# ------------------------------------------------------------------ the piece
class Piece:
    def __init__(s, name, seed=1, group='ext'):
        s.name, s.group = name, group
        s.r = random.Random(seed)
        s.bm = bmesh.new()
        s.lm = s.bm.faces.layers.int.new('m')
        s.lk = s.bm.faces.layers.float.new('k')
        s.la = s.bm.faces.layers.float.new('a')
        s.boxes = []
        s.hull = False
        s.shade = 1.0
        s.part = 0.5
        s.once = False
        s.uv_sets = []        # [(faces, origin, ex, ey)]: faces that get UVs laid along a roof slope (1 UV = 1 m)

    # -- low level
    def _new_part(s):
        s.part = s.r.random()

    def merge(s, tmp, mat, shade=None, part=None):
        mi = MAT_ORDER.index(mat)
        k = s.shade if shade is None else shade
        a = s.part if part is None else part
        vm = {v: s.bm.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            try:
                nf = s.bm.faces.new([vm[v] for v in f.verts])
            except ValueError:
                continue
            nf[s.lm] = mi
            nf[s.lk] = k
            nf[s.la] = a

    def quad(s, pts, mat, shade=None):
        mi = MAT_ORDER.index(mat)
        vs = [s.bm.verts.new(Vector(p)) for p in pts]
        try:
            f = s.bm.faces.new(vs)
        except ValueError:
            return
        f[s.lm] = mi
        f[s.lk] = s.shade if shade is None else shade
        f[s.la] = s.part

    # -- prisms
    def prism(s, rs, fr, w0, w1, mat, bevel=0.0, bevel_back=False, tilt=0.0, jit=0.0, shade=None, part=None):
        """Extrude a polygon (list of rings, 2D in the frame's u,v) from depth w0 to w1. Front cap (w1) can be tilted/jittered and bevelled."""
        tmp = bmesh.new()
        flat = []
        ringv = []
        for ring in rs:
            top, bot = [], []
            for (u, v) in ring:
                wt = w1
                if tilt or jit:
                    wt += s.r.uniform(-jit, jit) + tilt * (u * 0.7 + v * 0.3 + s.r.uniform(-0.3, 0.3)) * 0.0
                top.append(tmp.verts.new(fr(u, v, wt)))
                bot.append(tmp.verts.new(fr(u, v, w0)))
            ringv.append((top, bot))
            flat.append([Vector((u, v, 0)) for u, v in ring])
        if tilt:                                         # one plane tilt per block face (looks hand-cut)
            tu, tv = s.r.uniform(-tilt, tilt), s.r.uniform(-tilt, tilt)
            c = Vector(ringv[0][0][0].co)
            for top, _ in ringv:
                for vt in top:
                    d = vt.co - c
                    vt.co += fr.ez * (d.dot(fr.ex) * tu + d.dot(fr.ey) * tv)
        for top, bot in ringv:
            n = len(top)
            for i in range(n):
                j = (i + 1) % n
                try:
                    tmp.faces.new([top[i], top[j], bot[j], bot[i]])
                except ValueError:
                    pass
        tris = tessellate_polygon(flat)
        tv_ = [v for t, b in ringv for v in t]
        bv_ = [v for t, b in ringv for v in b]
        for a, b, c in tris:
            try:
                tmp.faces.new([tv_[a], tv_[b], tv_[c]])
                tmp.faces.new([bv_[c], bv_[b], bv_[a]])
            except ValueError:
                pass
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces[:])
        if bevel > 0:
            edges = []
            for top, bot in ringv:
                n = len(top)
                for i in range(n):
                    e = tmp.edges.get((top[i], top[(i + 1) % n]))
                    if e:
                        edges.append(e)
                    if bevel_back:
                        e = tmp.edges.get((bot[i], bot[(i + 1) % n]))
                        if e:
                            edges.append(e)
            try:
                bmesh.ops.bevel(tmp, geom=edges, offset=bevel, offset_type='OFFSET', segments=1, profile=0.5, affect='EDGES')
            except Exception:
                pass
        s.merge(tmp, mat, shade, part)
        tmp.free()

    def blk(s, c, size, mat, basis=None, bevel=0.015, shade=None):
        """A bevelled box centred at c with size (sx, sy, sz) along basis axes."""
        ax, ay, az = [Vector(a).normalized() for a in (basis or ((1, 0, 0), (0, 1, 0), (0, 0, 1)))]
        fr = Frame(Vector(c) - ax * size[0] / 2 - ay * size[2] / 2 - az * size[1] / 2, ax * 1.0, az * 1.0, ay * 1.0)
        # frame: u along ax, v along az (local z), w along ay (local y)
        fr = Frame(Vector(c) - ax * size[0] / 2 - az * size[2] / 2 - ay * size[1] / 2, ax, az, ay)
        rect = [(0, 0), (size[0], 0), (size[0], size[2]), (0, size[2])]
        s.prism([rect], fr, 0, size[1], mat, bevel=min(bevel, min(size) * 0.3), bevel_back=True, shade=shade)

    def box(s, x0, y0, z0, x1, y1, z1, mat, bevel=0.0, shade=None):
        fr = Frame((x0, y0, z0), (1, 0, 0), (0, 0, 1), (0, 1, 0))
        s.prism([[(0, 0), (x1 - x0, 0), (x1 - x0, z1 - z0), (0, z1 - z0)]], fr, 0, y1 - y0, mat, bevel=bevel, bevel_back=bevel > 0, shade=shade)

    def cyl(s, c, r, z0, z1, mat, n=12, r1=None, bevel=0.0, shade=None):
        """Vertical (tapered) cylinder/cone-frustum centred at c=(x, y)."""
        r1 = r if r1 is None else r1
        tmp = bmesh.new()
        bot = [tmp.verts.new((c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n), z0)) for i in range(n)]
        top = [tmp.verts.new((c[0] + r1 * math.cos(2 * math.pi * i / n), c[1] + r1 * math.sin(2 * math.pi * i / n), z1)) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            tmp.faces.new([bot[i], bot[j], top[j], top[i]])
        tmp.faces.new(bot[::-1])
        if r1 > 1e-4:
            tmp.faces.new(top)
        else:
            tmp.verts.remove(top[0]) if False else None
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces[:])
        s.merge(tmp, mat, shade)
        tmp.free()

    def cone(s, c, r, z0, z1, mat, n=8, shade=None):
        tmp = bmesh.new()
        apex = tmp.verts.new((c[0], c[1], z1))
        bot = [tmp.verts.new((c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n), z0)) for i in range(n)]
        for i in range(n):
            tmp.faces.new([bot[i], bot[(i + 1) % n], apex])
        tmp.faces.new(bot[::-1])
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces[:])
        s.merge(tmp, mat, shade)
        tmp.free()

    def spike(s, a, b, r0, mat, r1=0.0, n=6, shade=None):
        """Tapered round spike from a (radius r0) to b (radius r1)."""
        a, b = Vector(a), Vector(b)
        ax = (b - a)
        L = ax.length
        if L < 1e-6:
            return
        ax /= L
        t1 = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.95 else Vector((1, 0, 0))).normalized()
        t2 = ax.cross(t1)
        tmp = bmesh.new()
        A = [tmp.verts.new(a + (t1 * math.cos(2 * math.pi * i / n) + t2 * math.sin(2 * math.pi * i / n)) * r0) for i in range(n)]
        if r1 > 1e-4:
            B = [tmp.verts.new(b + (t1 * math.cos(2 * math.pi * i / n) + t2 * math.sin(2 * math.pi * i / n)) * r1) for i in range(n)]
            for i in range(n):
                j = (i + 1) % n
                tmp.faces.new([A[i], A[j], B[j], B[i]])
            tmp.faces.new(B)
        else:
            ap = tmp.verts.new(b)
            for i in range(n):
                tmp.faces.new([A[i], A[(i + 1) % n], ap])
        tmp.faces.new(A[::-1])
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces[:])
        s.merge(tmp, mat, shade)
        tmp.free()

    def sweep(s, pts, prof, mat, scales=None, up=(0, 0, 1), cap=True, shade=None, twist=0.0):
        """Sweep a closed 2D profile (list of (a, b)) along a polyline; scales = per-point (sa, sb) multipliers."""
        pts = [Vector(p) for p in pts]
        n = len(pts)
        tmp = bmesh.new()
        rows = []
        prev_n = None
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            upv = Vector(up)
            if abs(t.dot(upv)) > 0.97:
                upv = Vector((1, 0, 0))
            nx_ = upv.cross(t).normalized()
            ny_ = t.cross(nx_).normalized()
            sa, sb = (scales[i] if scales else (1, 1))
            ang = twist * i / max(1, n - 1)
            ca, sn = math.cos(ang), math.sin(ang)
            row = []
            for (a, b) in prof:
                a2, b2 = a * ca - b * sn, a * sn + b * ca
                row.append(tmp.verts.new(p + nx_ * a2 * sa + ny_ * b2 * sb))
            rows.append(row)
        m = len(prof)
        for i in range(n - 1):
            for k in range(m):
                k2 = (k + 1) % m
                try:
                    tmp.faces.new([rows[i][k], rows[i][k2], rows[i + 1][k2], rows[i + 1][k]])
                except ValueError:
                    pass
        if cap:
            tmp.faces.new(rows[0][::-1])
            tmp.faces.new(rows[-1])
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces[:])
        s.merge(tmp, mat, shade)
        tmp.free()

    def slab(s, front, back, mat, shade=None, part=None):
        """A thin closed solid from two matching rings of 3D points (front ring, back ring); caps are n-gons (convex rings only)."""
        n = len(front)
        mi = MAT_ORDER.index(mat)
        F = [s.bm.verts.new(p) for p in front]
        B = [s.bm.verts.new(p) for p in back]
        faces = [F, B[::-1]] + [[F[i], B[i], B[(i + 1) % n], F[(i + 1) % n]] for i in range(n)]
        for vs in faces:
            try:
                f = s.bm.faces.new(vs)
            except ValueError:
                continue
            f[s.lm] = mi
            f[s.lk] = s.shade if shade is None else shade
            f[s.la] = s.part if part is None else part

    def col_box(s, x0, y0, z0, x1, y1, z1):
        s.boxes.append((x0, y0, z0, x1, y1, z1))

    # -- masonry
    def masonry(s, region, fr, w0, w1, mat='marble', courses=(0.34, 0.5), widths=(0.6, 1.15), joint=0.014, bevel=0.012, tilt=0.012,
                bounds=None, rowshift=0.0):
        """Fill `region` (shapely, in frame u,v) with a running-bond of tight-jointed blocks, each clipped to the region so courses
        butt exactly against every opening. Each block is a bevelled, slightly tilted prism from w0 to w1."""
        x0, z0, x1, z1 = bounds or region.bounds
        z = z0
        row = 0
        while z < z1 - 1e-6:
            h = s.r.uniform(*courses)
            if z1 - (z + h) < courses[0] * 0.7:
                h = z1 - z
            u = x0 - s.r.uniform(0, widths[0] * 0.8)
            while u < x1 - 1e-6:
                w = s.r.uniform(*widths)
                cell = sbox(u, z, u + w, z + h)
                pc = cell.intersection(region)
                for p in polys_of(pc):
                    p = p.buffer(-joint / 2, join_style=2).simplify(0.004)
                    for q in polys_of(p):
                        s._new_part()
                        s.prism(rings(q), fr, w0, w1, mat, bevel=bevel, tilt=tilt, jit=0.003)
                u += w
            z += h
            row += 1


# ------------------------------------------------------------------ finishing
def finish(P, mats, uv_scale=0.5, rays=8, reach=1.4):
    """Build the Blender object: recalc normals, UVs, vertex colours, materials."""
    bm = P.bm
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5) if False else None
    # UVs: planar per face on the dominant axis, 2 m per unit (continuous across a piece, tiles in Unreal)
    uvl = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for l in f.loops:
            p = l.vert.co
            if az >= ax and az >= ay:
                uv = (p.x, p.y)
            elif ay >= ax:
                uv = (p.x, p.z)
            else:
                uv = (p.y, p.z)
            l[uvl].uv = (uv[0] * uv_scale, uv[1] * uv_scale)
    for faces, o, ex, ey in P.uv_sets:          # slope decks: U along the eave, V up the slope, 1 UV per metre
        for f in faces:
            if not f.is_valid:
                continue
            for l in f.loops:
                d = l.vert.co - o
                l[uvl].uv = (d.dot(ex), d.dot(ey))
    me = bpy.data.meshes.new(P.name)
    # vertex-colour bake needs vertex indices
    bm.verts.index_update()
    bm.verts.ensure_lookup_table()
    tree = BVHTree.FromBMesh(bm)
    zs = [v.co.z for v in bm.verts] or [1.0]
    zmax = max(zs)
    nv = len(bm.verts)
    ao = np.zeros(nv)
    for v in bm.verts:
        n = v.normal
        if n.length < 1e-6:
            n = Vector((0, 0, 1))
        t1 = n.cross(Vector((0.3, 0.7, 0.2)) if abs(n.z) < 0.9 else Vector((1, 0, 0))).normalized()
        t2 = n.cross(t1)
        o = v.co + n * 0.04
        hit = 0.0
        for i in range(rays):
            a = 2 * math.pi * i / rays + 0.4
            e = 0.25 + 0.7 * ((i % 4) / 3.0)
            d = (t1 * math.cos(a) + t2 * math.sin(a)) * math.sqrt(1 - e * e) + n * e
            loc, _, _, dist = tree.ray_cast(o, d.normalized(), reach)
            if loc is not None:
                hit += 1 - dist / reach
        ao[v.index] = 1.0 - hit / rays
    # convexity from vertex normals vs neighbours (cheap edge-wear)
    cav = np.zeros(nv)
    for v in bm.verts:
        nb = [e.other_vert(v).co for e in v.link_edges]
        if nb:
            mean = sum(nb, Vector()) / len(nb)
            cav[v.index] = (mean - v.co).dot(v.normal)
    col = bm.loops.layers.color.new('Col')
    for f in bm.faces:
        m = f[P.lm]
        f.material_index = m
        k = f[P.lk]
        a = f[P.la]
        for l in f.loops:
            i = l.vert.index
            soot = min(1.0, 0.1 + 0.35 * max(0.0, 1 - l.vert.co.z / max(zmax, 1.0)) + 0.25 * (1 - ao[i]))
            wear = max(0.0, min(1.0, cav[i] * 20.0))
            l[col] = (soot, wear, (0.25 + 0.75 * ao[i]) * min(1.0, k), a)
    bm.to_mesh(me)
    ob = bpy.data.objects.new(P.name, me)
    bpy.context.collection.objects.link(ob)
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = False
    # collision
    ucx = []
    if P.boxes:
        for i, b in enumerate(P.boxes):
            bb = bmesh.new()
            bmesh.ops.create_cube(bb, size=1.0)
            for v in bb.verts:
                v.co = Vector(((b[0] + b[3]) / 2 + v.co.x * (b[3] - b[0]), (b[1] + b[4]) / 2 + v.co.y * (b[4] - b[1]), (b[2] + b[5]) / 2 + v.co.z * (b[5] - b[2])))
            ucx.append(('UCX_%s_%02d' % (P.name, i + 1), bb))
    else:
        bb = bmesh.new()
        for v in bm.verts:
            bb.verts.new(v.co)
        res = bmesh.ops.convex_hull(bb, input=bb.verts[:], use_existing_faces=False)
        for g in res['geom_interior'] + res['geom_unused']:
            if isinstance(g, bmesh.types.BMVert) and g.is_valid:
                bb.verts.remove(g)
        try:
            bmesh.ops.dissolve_limit(bb, angle_limit=0.08, verts=bb.verts[:], edges=bb.edges[:])
        except Exception:
            pass
        if len(bb.verts) > 60:                                   # too fiddly for a collision hull: use the bounding box
            lo = Vector((min(v.co.x for v in bb.verts), min(v.co.y for v in bb.verts), min(v.co.z for v in bb.verts)))
            hi = Vector((max(v.co.x for v in bb.verts), max(v.co.y for v in bb.verts), max(v.co.z for v in bb.verts)))
            bb.free()
            bb = bmesh.new()
            bmesh.ops.create_cube(bb, size=1.0)
            for v in bb.verts:
                v.co = Vector(((lo.x + hi.x) / 2 + v.co.x * (hi.x - lo.x), (lo.y + hi.y) / 2 + v.co.y * (hi.y - lo.y), (lo.z + hi.z) / 2 + v.co.z * (hi.z - lo.z)))
        ucx.append(('UCX_%s_01' % P.name, bb))
    cols = []
    for name, bb in ucx:
        m2 = bpy.data.meshes.new(name)
        bb.to_mesh(m2)
        bb.free()
        o2 = bpy.data.objects.new(name, m2)
        bpy.context.collection.objects.link(o2)
        o2.display_type = 'WIRE'
        o2.hide_render = True
        cols.append(o2)
    bm.free()
    return ob, cols
