"""Building blocks for the Uron kit (Blender, scripted).

Units: centimetres (same as Unreal). Grid cell = 400. Pivot = ground, centre of the piece.
Every function adds geometry to a Piece; a Piece becomes one mesh (one movable actor in Unreal).
"""
import bmesh, bpy, math, random, zlib
from mathutils import Vector, Matrix, noise as mnoise

V = Vector
# Material slots (same order idea as the human kit: walls, roof, timber, ...).
# In Unreal: Custom Primitive Data 0-2 tints walls, 3-5 roof, 6-8 timber; 1 1 1 = original colour.
MATS = ["M_Uron_Wall", "M_Uron_Roof", "M_Uron_Timber", "M_Uron_Stone", "M_Uron_Iron", "M_Uron_Paint", "M_Uron_Cloth"]
WALL, ROOF, TIMB, STONE, IRON, PAINT, CLOTH = range(7)
# PAINT = the Uron colours: deep red, ochre and jungle teal on carved trim, shield faces and roof bands.
# Slots 0-4 keep their old indexes so a reimport keeps working; slot 5 is new.


class Piece:
    def __init__(s, name):
        s.name = name
        s.bm = bmesh.new()
        s.uv = s.bm.loops.layers.uv.verify()
        s.rnd = random.Random(zlib.crc32(name.encode()))
        s.seed = (zlib.crc32(name.encode()) % 1000) / 7.0
        s.recalc = True
        s.warp_amp = 0.8
        s.sculpt = False
        s.keep = []   # faces whose facing is set by hand (relief sheets)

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
    def tube(s, pts, radii, mat=WALL, seg=10, noise=0.05, caps=(True, True), uvscale=100.0, rough=0.02, bark=0.025):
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
            wob = 1 + noise * (mnoise.noise(pts[i] * 0.035 + V((s.seed, 0, 0))) * 1.6) if 0 < i < n - 1 else 1.0
            ring = []
            for j in range(seg):
                ang = 2 * math.pi * j / seg
                r = radii[i] * wob * (1 + rough * rr.uniform(-1, 1) + bark * math.sin(ang * 5 + arc[i] / 38.0 + j * 0.0) + bark * 0.6 * math.sin(ang * 11 - arc[i] / 17.0))
                ring.append(s.bm.verts.new(pts[i] + (u * math.cos(ang) + v * math.sin(ang)) * r))
            rings.append(ring)
        for i in range(n - 1):
            circ = 2 * math.pi * radii[i] / uvscale
            for j in range(seg):
                j1 = (j + 1) % seg
                u0, u1 = j / seg * circ, (j + 1) / seg * circ
                s._face([rings[i][j], rings[i][j1], rings[i + 1][j1], rings[i + 1][j]], mat,
                        [(arc[i] / uvscale, u0), (arc[i] / uvscale, u1), (arc[i + 1] / uvscale, u1), (arc[i + 1] / uvscale, u0)],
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

    def log(s, p0, p1, r0, r1=None, mat=WALL, seg=10, noise=0.05, tip=0.0, bend=0.0, spacing=55, caps=(True, True), rough=0.02, bark=0.025, chamfer=True):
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
        if chamfer and L > 40:
            # hewn, slightly rounded end: a small ring just inside the end
            e = min(3.0 / L, 0.2)
            ts = [0.0, e] + [t for t in ts[1:] if t > e * 1.5]
            fac = [0.86, 1.0] + fac[len(fac) - len(ts) + 2:] if len(fac) >= len(ts) - 2 else fac
            if not tip:
                ts = ts[:-1] + [1 - e, 1.0]
                fac = fac[:len(ts) - 2] + [1.0, 0.86]
            fac = (fac + [1.0] * len(ts))[:len(ts)]
        for t, f in zip(ts, fac):
            c = p0 + ax * t
            if bend:
                c += (u * math.cos(bd) + v * math.sin(bd)) * (math.sin(math.pi * t) * bend)
            pts.append(c)
            rad.append((r0 + (r1 - r0) * t) * f)
        s.tube(pts, rad, mat, seg, noise, caps, rough=rough, bark=bark)

    # ---------- boxes ----------
    def obox(s, c, size, basis=None, mat=TIMB, bevel=1.0, seg=1, lump=None, wonky=None, chips=None, res=None, plain=False):
        """A hand-worked solid (same idea as the human kit's block()): rounded edges, uneven faces,
        slightly wonky corners and optional chipped edges."""
        ex, ey, ez = basis if basis else (V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)))
        c = V(c)
        rr = s.rnd
        size = [max(float(a), 0.3) for a in size]
        r = min(bevel * (1.4 if seg > 1 else 1.0), 0.45 * min(size)) if bevel > 0.05 else 0.0
        if lump is None:
            lump = min(0.5, 0.012 * min(size) + 0.05) if bevel > 0.05 else 0.0
        if wonky is None:
            wonky = min(0.45, 0.004 * max(size)) if bevel > 0.05 else 0.0
        if chips is None:
            chips = 0.0
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=V(size), verts=bm.verts)
        for v in bm.verts:
            v.co += V((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-1, 1))) * wonky
        half = V(size) / 2
        longi = max(range(3), key=lambda i: size[i])
        if plain:
            lump = 0.1
        if s.sculpt and res is None and not plain:
            res = 3.5 if mat in (WALL, TIMB, STONE) else None
        if r > 0.05 or lump > 0.01:
            rcut = max(r, 0.4)
            for axis in range(3):
                h = half[axis]
                cuts = [-h + rcut, h - rcut, -h + rcut * 0.35, h - rcut * 0.35]
                step = (min(res, 3.5) if s.sculpt and not plain and mat in (WALL, TIMB, STONE) else res) if res else max(10.0, size[axis] / 7.0)
                n = int(size[axis] / step)
                cuts += [-h + size[axis] * i / (n + 1) for i in range(1, n + 1)]
                nrm = V([1 if i == axis else 0 for i in range(3)])
                for cc in sorted(set(round(x, 3) for x in cuts)):
                    if abs(cc) < h - 0.01:
                        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=nrm * cc, plane_no=nrm)
            seed = V((rr.uniform(0, 99), rr.uniform(0, 99), rr.uniform(0, 99)))
            bm.normal_update()
            moves = []
            for v in bm.verts:
                pnt = v.co.copy()
                inner = V([max(-half[i] + r, min(half[i] - r, pnt[i])) for i in range(3)])
                d = pnt - inner
                edge = sum(1 for i in range(3) if abs(pnt[i]) > half[i] - r * 1.1)
                if r > 0.05 and d.length > r:
                    pnt = inner + d.normalized() * r
                nn = d.normalized() if d.length > 1e-5 else v.normal.copy()
                f = 0.07
                wave = mnoise.noise(pnt * f * 4 + seed) + 0.45 * mnoise.noise(pnt * f * 13 + seed)
                chip = max(0.0, mnoise.noise(pnt * f * 8 + seed * 3) - 0.2) * chips if edge >= 2 else 0.0
                extra = 0.0
                if plain:
                    extra = 0.0
                elif s.sculpt and mat in (WALL, TIMB, ROOF):
                    # sculpted grain: streaks and the odd split along the length of the timber
                    pa = pnt.copy()
                    pa[longi] *= 0.1
                    g = mnoise.noise(pa * 1.6 + seed) * 0.12 + mnoise.noise(pa * 4.0 + seed * 2) * 0.05
                    ck = abs(mnoise.noise(pa * 0.3 + seed * 5))
                    crack = max(0.0, 0.035 - ck) / 0.035 * 0.7
                    extra = g - crack
                elif s.sculpt and mat == STONE:
                    extra = -max(0.0, mnoise.noise(pnt * 0.09 + seed) - 0.25) * 1.6 + mnoise.noise(pnt * 0.6 + seed) * 0.25
                moves.append((v, pnt + nn * (wave * lump - chip + extra)))
            for v, q in moves:
                v.co = q
        uvl = bm.loops.layers.uv.verify()
        ou, ov = rr.uniform(0, 5), rr.uniform(0, 5)
        for f in bm.faces:
            f.material_index = mat
            nax = max(range(3), key=lambda i: abs(f.normal[i]))
            others = [i for i in range(3) if i != nax]
            if longi in others:
                others = [longi] + [i for i in others if i != longi]
            for lp in f.loops:
                lp[uvl].uv = (lp.vert.co[others[0]] / 100 + ou, lp.vert.co[others[1]] / 100 + ov)
        m = Matrix.Translation(c) @ Matrix((ex, ey, ez)).transposed().to_4x4()
        bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
        # copy into the piece
        mp = {}
        for v in bm.verts:
            mp[v] = s.bm.verts.new(v.co)
        for f in bm.faces:
            nf = s._face([mp[v] for v in f.verts], mat, [tuple(lp[uvl].uv) for lp in f.loops], smooth=False)
        bm.free()

    def box(s, x0, x1, y0, y1, z0, z1, mat=TIMB, bevel=1.0, seg=1, **kw):
        s.obox(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), None, mat, bevel, seg, **kw)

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

    def warp(s, amp=0.7, freq=0.018, pin=None):
        """Low, slow bend so nothing is dead straight. Pinned points (flush edges) stay put."""
        k = s.rnd.uniform(0, 50)
        for v in s.bm.verts:
            c = v.co
            if pin and pin(c):
                continue
            v.co = c + V((math.sin(c.y * freq + k) * math.cos(c.z * freq * 1.3), math.sin(c.z * freq * 0.9 + k * 2) * math.cos(c.x * freq),
                          math.sin(c.x * freq * 1.1 + k) * math.cos(c.y * freq * 0.8))) * amp

    def mirror_x(s):
        for v in s.bm.verts:
            v.co.x = -v.co.x

    def clamp_x(s, lo, hi):
        for v in s.bm.verts:
            v.co.x = min(max(v.co.x, lo), hi)

    # ---------- finish ----------
    def finish(s):
        bm = s.bm
        if s.name.endswith('_400') and s.warp_amp:
            s.warp(s.warp_amp, pin=lambda c: abs(c.x) >= 199.4 or abs(c.y) >= 199.4)
        elif s.warp_amp:
            s.warp(s.warp_amp * 0.7)
        if s.recalc:
            keep = set(s.keep)
            bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f not in keep])
        for f in bm.faces:
            if f.tag:
                continue
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for lp in f.loops:
                p = lp.vert.co / 100.0
                lp[s.uv].uv = (p.y, p.z) if ax == 0 else ((p.x, p.z) if ax == 1 else (p.x, p.y))
        # vertex colour: R = grime (low and in crevices), G = random wear, B = edge-ness 0 for now
        col = bm.loops.layers.float_color.new("Col") if hasattr(bm.loops.layers, "float_color") else None
        if col is not None:
            for f in bm.faces:
                for lp in f.loops:
                    z = lp.vert.co.z
                    g = max(0.0, min(1.0, 0.65 - z / 260.0)) * 0.7 + 0.3 * (0.5 + 0.5 * mnoise.noise(lp.vert.co * 0.03 + V((s.seed, 3, 1))))
                    w = 0.5 + 0.5 * mnoise.noise(lp.vert.co * 0.11 + V((1, s.seed, 7)))
                    lp[col] = (g, w, 0.0, 1.0)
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
            s.obox(c, ((b - a) * rr.uniform(0.9, 0.97), l2, 1.5), (ex, es2, n2), mat, bevel=0.0, wonky=0.5)
        sd += course
        row += 1


# ---------------------------------------------------------------------------------
# Uron signature motifs
# ---------------------------------------------------------------------------------
def knot_band(s, a, b, fixed, z, axis="x", amp=7.0, lam=30.0, r=2.3, side=-1, mat=TIMB, phase=0.0):
    """Two woven strands (over, under) along a wall: Uron interlace carving.
    axis 'x': runs along x at y=fixed; side says which way is out (-1 = towards -y)."""
    n = max(int((b - a) / 3), 4)
    for k in range(2):
        pts = []
        for i in range(n + 1):
            t = a + (b - a) * i / n
            ang = 2 * math.pi * (t - a) / lam + phase + k * math.pi
            zz = z + amp * math.sin(ang)
            dd = fixed + side * (2.2 + 2.2 * math.cos(ang))
            pts.append(V((t, dd, zz)) if axis == "x" else V((dd, t, zz)))
        s.tube(pts, [r] * len(pts), mat, seg=6, noise=0.0, caps=(True, True), bark=0.0, rough=0.0)


def bear_head(s, c, k=1.0, mat=TIMB, face=(0, -1, 0)):
    """A stylised carved bear head facing `face` (a horizontal direction). Size ~60 cm at k=1."""
    f = V(face).normalized()
    side = V((-f.y, f.x, 0))
    up = V((0, 0, 1))
    c = V(c)

    def at(df, ds, du):
        return c + f * (df * k) + side * (ds * k) + up * (du * k)
    s.blob(at(0, 0, 0), (28 * k, 26 * k, 25 * k), mat, sub=3, noise=0.05)
    s.blob(at(26, 0, -9), (15 * k, 13 * k, 11 * k), mat, sub=2, noise=0.05)
    s.blob(at(40, 0, -4), (4.5 * k, 5.5 * k, 4 * k), IRON, sub=1, noise=0.0)
    for sg in (-1, 1):
        s.blob(at(-4, sg * 21, 23), (9 * k, 9 * k, 9 * k), mat, sub=2, noise=0.06)
        s.blob(at(-3, sg * 21, 23), (4.5 * k, 5 * k, 5 * k), PAINT, sub=1, noise=0.0)
        s.blob(at(18, sg * 12, 9), (3.4 * k, 3.4 * k, 3.4 * k), IRON, sub=1, noise=0.0)
        s.blob(at(16, sg * 13, 14), (9 * k, 5 * k, 3 * k), mat, sub=1, noise=0.1)
    s.blob(at(34, 0, -17), (11 * k, 9 * k, 3 * k), PAINT, sub=1, noise=0.05)   # painted mouth line


def scale_shingle(s, c, ex, es, n, w, l, shape, mat, t=1.7):
    if shape == "sq":
        pts = [(-w / 2, l / 2), (w / 2, l / 2), (w / 2, -l / 2), (-w / 2, -l / 2)]
    elif shape == "rd":
        cy = -l / 2 + w / 2
        pts = [(-w / 2, l / 2), (w / 2, l / 2), (w / 2, cy)] + [(math.cos(-a * math.pi / 6) * w / 2, cy + math.sin(-a * math.pi / 6) * w / 2) for a in range(1, 6)] + [(-w / 2, cy)]
    else:
        pts = [(-w / 2, l / 2), (w / 2, l / 2), (w / 2, -l / 2 + w * 0.65), (0, -l / 2), (-w / 2, -l / 2 + w * 0.65)]
    front = [s.bm.verts.new(V(c) + ex * x + es * y + n * (t / 2)) for x, y in pts]
    back = [s.bm.verts.new(V(c) + ex * x + es * y - n * (t / 2)) for x, y in pts]
    m = len(pts)
    ou, ov = s.rnd.uniform(0, 9), s.rnd.uniform(0, 9)
    uv = [(y / 100 + ou, x / 100 + ov) for x, y in pts]
    for i in range(m):
        j = (i + 1) % m
        s._face([front[i], front[j], back[j], back[i]], mat, [uv[i], uv[j], uv[j], uv[i]])
    s._face(front, mat, uv)
    s._face(back[::-1], mat, uv[::-1])


def scale_field(s, origin, ex, es, n, length, width_fn, course=14.0, w=26.0, mat=ROOF, paint_every=6, seed=1, style="scale"):
    """Fish-scale and pointed-scale shingles in bands, with a painted row now and then: the Uron roof."""
    rr = random.Random(seed)
    row, sd = 0, 0.0
    while sd < length - 3:
        W = width_fn(sd)
        if W < 10:
            break
        if style == "plank":
            shape = "pt" if row < 3 else ("rd" if row % 14 in (11, 12) else "sq")
        else:
            shape = "pt" if (row // 5) % 2 else "rd"
        painted = paint_every and row % paint_every == paint_every - 1
        x = -W / 2 - (w * 0.5 if row % 2 else 0)
        while x < W / 2 - 2:
            a, b = max(x, -W / 2), min(x + w, W / 2)
            x += w
            if b - a < 6:
                continue
            ww = b - a
            ln = min(w * 1.15 + course, length - sd + w * 0.4) if style != "plank" else min(course * 2.3, length - sd + 6)
            tilt = math.radians(rr.uniform(2.5, 6))
            es2 = (es * math.cos(tilt) + n * math.sin(tilt)).normalized()
            n2 = (n * math.cos(tilt) - es * math.sin(tilt)).normalized()
            cc = V(origin) + ex * ((a + b) / 2) + es * (sd + ln / 2) + n * (1.0 + row * 0.05 + rr.uniform(0, 0.6))
            scale_shingle(s, cc, ex, es2, n2, ww * 0.97, ln, shape if ww > w * 0.8 else ("sq" if style == "plank" else "rd"), PAINT if painted else mat)
        sd += course
        row += 1


def xz_prism(s, pts, y0, y1, mat):
    """Polygon in the x-z plane, extruded along y."""
    a = [s.bm.verts.new((x, y0, z)) for x, z in pts]
    b = [s.bm.verts.new((x, y1, z)) for x, z in pts]
    n = len(a)
    for i in range(n):
        j = (i + 1) % n
        s._face([a[i], a[j], b[j], b[i]], mat)
    s._face(a, mat)
    s._face(b[::-1], mat)


def scroll(s, cx, cz, y, R, sx=1, r=2.4, turns=1.35, mat=TIMB, tail=0.0, flip=1.0, plane="x"):
    """A carved C-scroll (spiral) in the wall plane, facing -y (flip=1) or +y (flip=-1).
    sx mirrors it left/right; tail adds a straight lead-in."""
    pts, rad = [], []
    n = 28
    for i in range(n + 1):
        t = i / n
        a = math.pi * 0.5 + sx * t * turns * 2 * math.pi
        rr = R * (1 - 0.82 * t)
        x = cx + sx * (-1) * 0 + math.cos(a) * rr * 1.0
        z = cz + math.sin(a) * rr
        pts.append(V((x, y, z)) if plane == "x" else V((y, x, z)))
        rad.append(r * (1.0 - 0.45 * t) if r else 2.0)
    if tail:
        a0 = math.pi * 0.5
        base = V((cx + math.cos(a0) * R, y, cz + math.sin(a0) * R)) if plane == "x" else V((y, cx + math.cos(a0) * R, cz + math.sin(a0) * R))
        pts = [base + V((sx * -tail, 0, 0)) if plane == "x" else base + V((0, sx * -tail, 0))] + pts
        rad = [rad[0]] + rad
    s.tube(pts, rad, mat, seg=6, noise=0.0, bark=0.0, rough=0.0)


def scroll_pair(s, cx, cz, y, R=14, r=2.4, flip=1.0, mat=TIMB, plane="x"):
    """Two mirrored scrolls joined at the centre: the lyre-like carving seen on Norse gables."""
    scroll(s, cx - R * 0.95, cz, y, R, 1, r, mat=mat, flip=flip, plane=plane)
    scroll(s, cx + R * 0.95, cz, y, R, -1, r, mat=mat, flip=flip, plane=plane)
    s.blob((cx, y, cz - R * 0.2), (r * 1.4, r * 1.6, r * 1.4), mat, sub=1, noise=0.05) if plane == "x" else None
