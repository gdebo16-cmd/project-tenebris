"""Small solids used by the props and the stairs: lathe-turned shapes, cloth, tubes along a path, ellipsoids."""
from lib import *


def lathe(P, c, prof, mat, seg=20, wob=0.0, shade=None, flat=False):
    """Solid of revolution about a vertical axis at c. prof = [(radius, z)] from bottom to top; closed with flat ends."""
    if shade is not None:
        P.shade = shade
    cx, cy, cz = c
    ring = []
    for rr, z in prof:
        ph = P.r.uniform(0, 6.28) if wob else 0
        ring.append([(cx + rr * (1 + wob * math.sin(k * 3 + ph)) * math.cos(2 * math.pi * k / seg),
                      cy + rr * (1 + wob * math.sin(k * 3 + ph)) * math.sin(2 * math.pi * k / seg), cz + z) for k in range(seg)])
    for a, b in zip(ring, ring[1:]):
        for k in range(seg):
            k2 = (k + 1) % seg
            P.quad([a[k], a[k2], b[k2], b[k]][::-1] if False else [a[k], a[k2], b[k2], b[k]], mat)
    if prof[0][0] > 1e-6:
        P.quad(ring[0][::-1], mat)
    if prof[-1][0] > 1e-6:
        P.quad(ring[-1], mat)


def ell(P, c, r, mat, n=(14, 9), amp=0.0, shade=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=n[0], v_segments=n[1], radius=1.0)
    seed = Vector((P.r.uniform(0, 50),) * 3)
    for v in bm.verts:
        p = v.co.copy()
        w = noise.noise(p * 2.2 + seed) * amp
        v.co = Vector((p.x * r[0] * (1 + w), p.y * r[1] * (1 + w), p.z * r[2] * (1 + w)))
    bm.transform(Matrix.Translation(Vector(c)))
    if shade is not None:
        P.shade = shade
    for f in bm.faces:
        P.quad([lv.co for lv in f.verts], mat)
    bm.free()


def tube(P, pts, w0, w1, mat, round_=True, up=(0, 0, 1), sides=8):
    """A tapering tube along a polyline (iron bars, rope, a curved brace)."""
    pts = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        upv = Vector(up)
        a = d.cross(upv)
        if a.length < 1e-4:
            a = d.cross(Vector((0, 1, 0)))
        a.normalize()
        b = a.cross(d).normalized()
        w = (w0 + (w1 - w0) * i / max(1, len(pts) - 1)) / 2
        rings.append([p + (a * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * w for k in range(sides)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(sides):
            k2 = (k + 1) % sides
            P.quad([r0[k], r0[k2], r1[k2], r1[k]], mat)
    P.quad(rings[0][::-1], mat)
    P.quad(rings[-1], mat)


def cloth(P, c, w, h, mat='fabric', amp=0.03, nx=14, ny=18, thick=0.012, shade=(1, 1, 1), flare=0.0, hem=0.0):
    """A hanging cloth in the x-z plane (width w, height h, top edge at z = c.z + h/2) facing +y, soft vertical folds, thin."""
    cx, cy, cz = c
    seed = P.r.uniform(0, 40)
    def pt(i, j, side):
        u = i / nx
        v = j / ny
        x = cx + (u - 0.5) * w
        z = cz + (v - 0.5) * h
        fold = math.sin(u * 6.28 * 3.0 + seed) * amp + noise.noise(Vector((u * 4, v * 2, seed))) * amp * 0.8
        fold *= (0.35 + 0.65 * (1 - v))                       # pinned at the top, free below
        return (x, cy + fold + side * thick, z - (hem if (j == 0 and 0.2 < u < 0.8) else 0) * 0)
    for side, rev in ((1, False), (-1, True)):
        for i in range(nx):
            for j in range(ny):
                q = [pt(i, j, side), pt(i + 1, j, side), pt(i + 1, j + 1, side), pt(i, j + 1, side)]
                k = shade[0] * (0.82 + 0.18 * math.sin(i * 0.9 + seed))
                P.shade = (k, k, k)
                P.quad(q[::-1] if rev else q, mat)
    for i in range(nx):
        P.quad([pt(i, 0, 1), pt(i + 1, 0, 1), pt(i + 1, 0, -1), pt(i, 0, -1)], mat)
        P.quad([pt(i, ny, -1), pt(i + 1, ny, -1), pt(i + 1, ny, 1), pt(i, ny, 1)], mat)
    for j in range(ny):
        P.quad([pt(0, j, -1), pt(0, j + 1, -1), pt(0, j + 1, 1), pt(0, j, 1)], mat)
        P.quad([pt(nx, j, 1), pt(nx, j + 1, 1), pt(nx, j + 1, -1), pt(nx, j, -1)], mat)


def ring_beam(P, c, R, z, w, mat='iron', n=18, hh=None):
    hh = hh or w
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        t = (-math.sin(a), math.cos(a), 0)
        P.blk((c[0] + R * math.cos(a), c[1] + R * math.sin(a), z), (2 * math.pi * R / n + 0.015, w, hh), mat,
              basis=(t, (math.cos(a), math.sin(a), 0), (0, 0, 1)), bevel=0.012, lump=0.002, res=0.3, wonky=0.002)


def wedge_step(P, r0, r1, a0, a1, z0, z1, mat='stone', shade=0.9, c=(0, 0)):
    """A spiral-stair tread: a wedge between radii r0..r1 and angles a0..a1, underside z0, top z1, with a rounded nosing."""
    def p(r, a, z):
        return (c[0] + r * math.cos(a), c[1] + r * math.sin(a), z)
    P.shade = (shade, shade, shade)
    pts = [p(r0, a0, z0), p(r1, a0, z0), p(r1, a1, z0), p(r0, a1, z0), p(r0, a0, z1), p(r1, a0, z1), p(r1, a1, z1), p(r0, a1, z1)]
    P.hexa(pts, mat)
    P.colhull(pts)


# ------------------------------------------------------------------ second look pass: stone cladding, boards, rivets, staves
def _field_panel(P, origin, ex, ey, n, w, h, seed, res=0.025, mat='stone', hr=(0.2, 0.36), lr=(0.35, 0.8), joint=0.014):
    """A coursed-ashlar height-field panel w x h on a face: from `origin` along ex (width) and ey (height), pushed along n by the stone field."""
    from stone import ashlar_field
    nx, ny = max(2, int(round(w / res))), max(2, int(round(h / res)))
    U, V = np.meshgrid(np.linspace(0, w, nx + 1), np.linspace(0, h, ny + 1))
    d, k, _ = ashlar_field(U, V, seed, hr=hr, lr=lr, joint=joint, wob=1.0, dome=0.006, ew=(0.016, 0.03))
    d = np.minimum(d, 0.0)
    origin, ex, ey, n = Vector(origin), Vector(ex).normalized(), Vector(ey).normalized(), Vector(n).normalized()
    flip = ex.cross(ey).dot(n) < 0
    for j in range(ny):
        for i in range(nx):
            q = [origin + ex * U[j, i] + ey * V[j, i] + n * d[j, i], origin + ex * U[j, i + 1] + ey * V[j, i + 1] + n * d[j, i + 1],
                 origin + ex * U[j + 1, i + 1] + ey * V[j + 1, i + 1] + n * d[j + 1, i + 1], origin + ex * U[j + 1, i] + ey * V[j + 1, i] + n * d[j + 1, i]]
            kk = float((k[j, i] + k[j + 1, i + 1]) / 2)
            P.shade = (kk, kk, kk)
            P.quad(q if not flip else q[::-1], mat)


def clad(P, x0, y0, z0, x1, y1, z1, seed=1, faces='xXyYZ', mat='stone', **kw):
    """A stone block with dressed ashlar faces: a core 3.5 cm inside the box, ashlar panels on the chosen faces (x- X=x+ y- Y=y+ z- Z=z+).
    Joints run back to the core, so no gap shows, and the tops and corners keep a hand-cut look."""
    s = 0.035
    P.col(x0, y0, z0, x1, y1, z1)
    P.blk(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0 - 2 * s, y1 - y0 - 2 * s, z1 - z0 - 2 * s), mat, bevel=0.02, lump=0.002, res=0.5)
    sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
    spec = {'x': ((x0, y0, z0), (0, 1, 0), (0, 0, 1), (-1, 0, 0), sy, sz), 'X': ((x1, y0, z0), (0, 1, 0), (0, 0, 1), (1, 0, 0), sy, sz),
            'y': ((x0, y0, z0), (1, 0, 0), (0, 0, 1), (0, -1, 0), sx, sz), 'Y': ((x0, y1, z0), (1, 0, 0), (0, 0, 1), (0, 1, 0), sx, sz),
            'z': ((x0, y0, z0), (1, 0, 0), (0, 1, 0), (0, 0, -1), sx, sy), 'Z': ((x0, y0, z1), (1, 0, 0), (0, 1, 0), (0, 0, 1), sx, sy)}
    for f in faces:
        o, ex, ey, n, w, h = spec[f]
        top = f in 'zZ'
        _field_panel(P, o, ex, ey, n, w, h, seed + ord(f), hr=(0.4, 0.8) if top else (0.2, 0.36), lr=(0.6, 1.2) if top else (0.35, 0.8), **kw)


def boards(P, x0, x1, y0, y1, zc, thick, n, along='x', mat='timber', seed=1, gap=0.004):
    """A top made of n separate boards, each with its own grain lump, bevel and shade: tables, benches, desks, chest lids."""
    r = random.Random(seed)
    for i in range(n):
        if along == 'x':
            w = (y1 - y0) / n
            c = ((x0 + x1) / 2, y0 + (i + 0.5) * w, zc)
            sz = (x1 - x0 - r.uniform(0, 0.01), w - gap, thick)
        else:
            w = (x1 - x0) / n
            c = (x0 + (i + 0.5) * w, (y0 + y1) / 2, zc)
            sz = (w - gap, y1 - y0 - r.uniform(0, 0.01), thick)
        k = r.uniform(0.74, 1.0)
        P.blk(c, sz, mat, bevel=0.012, lump=0.003, res=0.2, wonky=0.0015, chips=0.006, shade=(k, k, k))


def rivets(P, pts, r=0.013, mat='iron'):
    for p in pts:
        ell(P, p, (r, r, r * 0.7), mat, n=(6, 4))
