"""Dressed (cut) stone for the castle interior kit.

A masonry face is a HEIGHT FIELD: a fine grid whose height comes from a coursed ashlar layout. Every stone has its own
height, tilt and pillow, edges are rounded, joints are cut about 2 cm deep and are always closed (there are no gaps: the
core is the same mesh). Joints wobble a little so the courses read as hand-cut, not as a tessellated texture.
Arches are real voussoir rings; jambs are alternating quoins; openings are cut out of the grid and dressed over.
"""
from lib import *


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def vnoise(U, V, seed, scales=((6, .006), (19, .003), (47, .0016), (95, .0007))):
    rng = np.random.default_rng(seed)
    out = 0
    for sc, am in scales:
        ph = rng.uniform(0, 6.28, 4)
        out = out + am * (np.sin(U * sc + ph[0]) * np.sin(V * sc * 1.13 + ph[1]) + 0.6 * np.sin((U + V) * sc * 0.7 + ph[2]))
    return out


def layout(Umax, Vmax, rng, hr=(0.27, 0.5), lr=(0.45, 0.95), long_rate=0.1):
    """Courses of dressed blocks: [(v0, v1, [u edges])], blocks never shorter than 0.3, rows never aligned."""
    courses = []
    v = 0.0
    while v < Vmax - 1e-6:
        h = float(rng.uniform(*hr))
        if Vmax - (v + h) < hr[0] * 0.8:
            h = Vmax - v
        edges = [0.0]
        u = float(rng.uniform(0.0, 0.45))
        if u < 0.3:
            u = 0.0
        while True:
            ln = float(rng.uniform(*lr)) if rng.random() > long_rate else float(rng.uniform(1.2, 1.7))
            nxt = (u + ln) if u > 0 else ln * float(rng.uniform(0.45, 1.0))
            if nxt > edges[-1] + 1e-6 and u > 0:
                edges.append(nxt)
            elif u == 0:
                edges.append(nxt)
            u = nxt
            if u >= Umax - 0.3:
                break
        edges = [e for e in edges if e < Umax - 0.3]
        edges.append(Umax)
        courses.append((v, v + h, sorted(set(edges))))
        v += h
    return courses


def ashlar_field(U, V, seed=1, hr=(0.27, 0.5), lr=(0.45, 0.95), joint=0.016, wob=1.0, long_rate=0.1, dome=0.007, ew=(0.02, 0.04)):
    """Height (m, <= ~0) and per-stone shade for grids U, V (metres, 0..Umax / 0..Vmax). Returns (d, shade, edge)."""
    rng = np.random.default_rng(seed)
    Umax, Vmax = float(U.max()), float(V.max())
    courses = layout(Umax, Vmax, rng, hr, lr, long_rate)
    # joints wander a little: hand-cut
    ph = rng.uniform(0, 6.28, 4)
    Uw = U + wob * 0.010 * np.sin(V * 8.3 + ph[0]) + wob * 0.005 * np.sin(V * 21 + ph[1])
    Vw = V + wob * 0.006 * np.sin(U * 6.1 + ph[2]) + wob * 0.003 * np.sin(U * 17 + ph[3])
    vedges = np.array([c[0] for c in courses] + [courses[-1][1]])
    ci = np.clip(np.searchsorted(vedges, Vw, side='right') - 1, 0, len(courses) - 1)
    ids = np.zeros(U.shape, np.int32)
    du = np.zeros(U.shape)
    cu0 = np.zeros(U.shape)
    cu1 = np.zeros(U.shape)
    base = 0
    for k, (v0, v1, edges) in enumerate(courses):
        m = ci == k
        if m.any():
            ed = np.array(edges)
            bi = np.clip(np.searchsorted(ed, Uw[m], side='right') - 1, 0, len(ed) - 2)
            ids[m] = base + bi
            cu0[m] = ed[bi]
            cu1[m] = ed[bi + 1]
        base += len(edges) - 1
    n = base + 1
    cv0 = vedges[ci]
    cv1 = vedges[ci + 1]
    du = np.minimum(Uw - cu0, cu1 - Uw)
    dv = np.minimum(Vw - cv0, cv1 - Vw)
    e = np.minimum(du, dv)
    ewid = (ew[0] + (ew[1] - ew[0]) * rng.random(n))[ids]
    t = smooth(e / ewid)
    off = rng.uniform(-0.007, 0.004, n)[ids]
    tx = rng.normal(0, 0.012, n)[ids]
    ty = rng.normal(0, 0.012, n)[ids]
    uc, vc = (cu0 + cu1) / 2, (cv0 + cv1) / 2
    pillow = (rng.uniform(0.3, 1.0, n) * dome)[ids] * smooth(e / 0.18)
    top = off + tx * (Uw - uc) + ty * (Vw - vc) + pillow + vnoise(U, V, seed + 7)
    d = -joint * (1 - t) ** 1.25 + top * t
    k = rng.uniform(0.74, 1.0, n)[ids] * (0.88 + 0.12 * np.sin(U * 1.7 + V * 1.3 + seed))
    return d, k, e


def spans(H_, W_, res):
    nx = max(2, int(round(W_ / res)))
    nz = max(2, int(round(H_ / res)))
    return nx, nz


class Opening:
    """A hole in a wall: pointed (or round) arched, or a plain rectangle. x0..x1 wide, bottom z0, springing zs, rise above zs."""

    def __init__(s, x0, x1, z0, zs, rise=None, ztop=None, kind='pointed'):
        s.x0, s.x1, s.z0, s.zs, s.kind = x0, x1, z0, zs, kind
        s.cx, s.W = (x0 + x1) / 2, x1 - x0
        if kind == 'rect':
            s.top = ztop
            s.rise = 0
        else:
            s.rise = rise if rise is not None else s.W * 0.75
            s.c = (s.rise ** 2 - s.W ** 2 / 4) / s.W
            s.R = s.c + s.W / 2
            s.top = zs + s.rise

    def inside(s, X, Z, e=0.0):
        """True where (X, Z) is in the opening grown by e."""
        if s.kind == 'rect':
            return (X > s.x0 - e) & (X < s.x1 + e) & (Z > s.z0 - e) & (Z < s.top + e)
        body = (X > s.x0 - e) & (X < s.x1 + e) & (Z > s.z0 - e) & (Z <= s.zs)
        cl = np.where(X < s.cx, s.cx + s.c, s.cx - s.c)
        arch = ((X - cl) ** 2 + (Z - s.zs) ** 2 < (s.R + e) ** 2) & (Z > s.zs)
        return body | arch


def surface(P, X, Y, Z, mask, shade, mat, flip):
    """Emit the kept cells of a grid surface. X, Y, Z are (nz+1, nx+1) vertex arrays; mask (nz, nx); shade (nz, nx)."""
    nz, nx = mask.shape
    for j in range(nz):
        row = mask[j]
        if not row.any():
            continue
        for i in np.nonzero(row)[0]:
            q = [(X[j, i], Y[j, i], Z[j, i]), (X[j, i + 1], Y[j, i + 1], Z[j, i + 1]),
                 (X[j + 1, i + 1], Y[j + 1, i + 1], Z[j + 1, i + 1]), (X[j + 1, i], Y[j + 1, i], Z[j + 1, i])]
            k = float(shade[j, i])
            P.shade = (k, k, k)
            P.quad(q[::-1] if flip else q, mat)


def strip(P, A, B, mat, shade=0.55):
    """Close the gap between two matching polylines A, B (lists of 3D points) with quads."""
    P.shade = (shade, shade, shade)
    for k in range(len(A) - 1):
        P.quad([A[k], A[k + 1], B[k + 1], B[k]], mat)


def ashlar_slab(P, x0, x1, z0, z1, T, openings=(), seed=1, res=0.025, mat='stone', ring=0.28, faces=(1, -1), core_mat='stone', **fk):
    """A 4 x 3 style masonry wall bay. Faces at y = +-T/2 (displaced by the stone field), openings cut through the grid,
    the cut edges closed by a tunnel, then dressed by the caller (arch rings, quoins).
    Grid vertices of both faces coincide in x, z, so the whole thing is one watertight solid."""
    W_, H_ = x1 - x0, z1 - z0
    nx, nz = spans(H_, W_, res)
    xs = np.linspace(x0, x1, nx + 1)
    zs = np.linspace(z0, z1, nz + 1)
    X, Z = np.meshgrid(xs, zs)
    cxm = (X[:-1, :-1] + X[1:, 1:]) / 2
    czm = (Z[:-1, :-1] + Z[1:, 1:]) / 2
    keep = np.ones(cxm.shape, bool)
    for o in openings:
        keep &= ~o.inside(cxm, czm, e=ring - 0.13)
    fronts = {}
    for sgn in (1, -1):
        d, k, _ = ashlar_field(X - x0, Z - z0, seed + (0 if sgn > 0 else 91), **fk)
        Y = sgn * (T / 2) + sgn * d
        fronts[sgn] = (Y, d)
        kc = (k[:-1, :-1] + k[1:, 1:]) / 2
        surface(P, X, Y, Z, keep, kc, mat, flip=(sgn > 0))
    Yf, Yb = fronts[1][0], fronts[-1][0]
    # edges of the kept region: every boundary between a kept cell and a removed cell (or the slab's rim) gets a wall of quads
    kp = np.pad(keep, 1, constant_values=False)
    P.shade = (0.5, 0.5, 0.5)
    for j in range(nz):
        for i in range(nx):
            if not keep[j, i]:
                continue
            # left (i-1), right (i+1), bottom (j-1), top (j+1)
            for (dj, di, a, b) in ((0, -1, (j, i), (j + 1, i)), (0, 1, (j + 1, i + 1), (j, i + 1)),
                                   (-1, 0, (j, i + 1), (j, i)), (1, 0, (j + 1, i), (j + 1, i + 1))):
                if not kp[j + 1 + dj, i + 1 + di]:
                    pa = [(X[a], Yf[a], Z[a]), (X[b], Yf[b], Z[b]), (X[b], Yb[b], Z[b]), (X[a], Yb[a], Z[a])]
                    P.quad(pa, core_mat)


def arch_ring(P, o, T, t=0.28, mat='stone', proud=0.02, depth=None, rng=None, label=False):
    """Voussoirs round the head of opening `o`, full wall depth, wedge-sized blocks, every other one a little proud."""
    rng = rng or P.r
    depth = depth or T
    if o.kind == 'rect':
        # a flat lintel with a relieving band
        P.blk((o.cx, 0, o.top + t / 2), (o.W + 2 * t, depth + proud, t), mat, bevel=0.025, lump=0.004, res=0.3, wonky=0.003, chips=0.01)
        return
    for s in (-1, 1):
        cx_c = o.cx + (o.c if s < 0 else -o.c)         # centre of the arc that forms this half
        th_a = math.atan2(o.rise, -o.c) if s < 0 else math.atan2(o.rise, o.c)
        a0, a1 = (math.pi, th_a) if s < 0 else (0.0, th_a)       # from the springing up to the apex
        n = max(3, int(round(abs(a1 - a0) * (o.R + t / 2) / 0.42)))
        for k in range(n):
            f0, f1 = k / n, (k + 1) / n
            ang = a0 + (a1 - a0) * (f0 + f1) / 2
            dth = abs(a1 - a0) / n
            rr = o.R + t / 2
            cxp = cx_c + rr * math.cos(ang)
            czp = o.zs + rr * math.sin(ang)
            ax = Vector((-math.sin(ang), 0, math.cos(ang)))          # tangent
            az = Vector((math.cos(ang), 0, math.sin(ang)))           # radial
            ay = az.cross(ax)
            tt = t * rng.uniform(0.96, 1.08)
            pr = proud * (1 if k % 2 == 0 else 0.3)
            sh = rng.uniform(0.78, 1.0)
            P.blk((cxp, 0, czp), ((o.R + t) * dth * 1.03, depth + pr, tt), mat, basis=(ax, ay, az), bevel=0.02, lump=0.005, res=0.32,
                  wonky=0.003, chips=0.012, shade=(sh, sh, sh))
        if s == 1 and o.kind != 'rect':              # keystone, sits proud over the point
            P.blk((o.cx, 0, o.top + t * 0.55), (0.2, depth + proud * 2, t * 1.15), mat, bevel=0.025, lump=0.004, res=0.3, wonky=0.003, chips=0.01)
        if label:                                   # hood mould: a thin proud band a little outside the ring, both faces
            n2 = n * 2
            for k in range(n2):
                f0, f1 = k / n2, (k + 1) / n2
                ang = a0 + (a1 - a0) * (f0 + f1) / 2
                rr = o.R + t + 0.045
                cxp = cx_c + rr * math.cos(ang)
                czp = o.zs + rr * math.sin(ang)
                ax = Vector((-math.sin(ang), 0, math.cos(ang)))
                az = Vector((math.cos(ang), 0, math.sin(ang)))
                ay = az.cross(ax)
                for side in (-1, 1):
                    P.blk((cxp, side * (depth / 2 + 0.012), czp), (rr * abs(a1 - a0) / n2 * 1.01, 0.05, 0.1), mat, basis=(ax, ay, az),
                          bevel=0.018, lump=0.002, res=0.4, wonky=0.0015)


def quoins(P, o, T, t=0.3, mat='stone', rng=None, sill=True):
    """Alternating long and short jamb stones up both sides, and a sill/threshold block."""
    rng = rng or P.r
    for sx in (-1, 1):
        xe = o.x0 if sx < 0 else o.x1
        z = o.z0
        top = o.zs if o.kind != 'rect' else o.top
        i = 0
        while z < top - 0.05:
            h = min(rng.uniform(0.3, 0.46), top - z)
            if top - (z + h) < 0.22:
                h = top - z
            wd = t + (0.14 if i % 2 == 0 else -0.02) * rng.uniform(0.8, 1.1)
            cx = xe + sx * (wd / 2 - 0.06)
            sh = rng.uniform(0.82, 1.0)
            P.blk((cx, 0, z + h / 2), (wd, T + (0.018 if i % 2 == 0 else 0.0), h - 0.012), mat, bevel=0.02, lump=0.004, res=0.35,
                  wonky=0.003, chips=0.012, shade=(sh, sh, sh))
            z += h
            i += 1
    if sill and o.z0 > 0.05:
        P.blk((o.cx, 0, o.z0 - 0.08), (o.W + 0.5, T + 0.12, 0.16), mat, bevel=0.025, lump=0.004, res=0.3, wonky=0.003, chips=0.015)


def plinth(P, x0, x1, T, h=0.34, mat='stone', both=True):
    """Chamfered plinth course all along the foot of a wall, proud of the face by 4 cm."""
    for s in ((1, -1) if both else (1,)):
        P.blk(((x0 + x1) / 2, s * (T / 2 + 0.005), h / 2), (x1 - x0, 0.1, h), mat, bevel=0.035, lump=0.003, res=0.5, wonky=0.002, chips=0.01,
              shade=(0.85, 0.85, 0.85))


def string_course(P, x0, x1, T, z, h=0.12, mat='stone'):
    for s in (1, -1):
        P.blk(((x0 + x1) / 2, s * (T / 2 + 0.01), z), (x1 - x0, 0.1, h), mat, bevel=0.03, lump=0.002, res=0.5, wonky=0.0015,
              shade=(0.9, 0.9, 0.9))
