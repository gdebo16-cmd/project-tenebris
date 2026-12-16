"""Carved relief and sculpted flagstones for the orc interior kit.
Relief: a height map (knotwork plait or scrollwork, from hmap.py) pushed out of a timber face as a dense grid, so posts and beams carry real cut wood.
Flagstones: a seamless Voronoi stone floor, every stone tilted, rounded at its edges, joints cut deep, chisel marks on top."""
from lib import *
import numpy as np
from hmap import plait, scroll_panel, HMap


def relief(P, hm, origin, ex, ey, n, w, h, mat='timber', res=0.012, scale=0.012):
    """Lay a carved panel w x h metres: grid from `origin` along ex (width) and ey (height), pushed along n by the height map (cm * scale)."""
    origin, ex, ey, n = Vector(origin), Vector(ex).normalized(), Vector(ey).normalized(), Vector(n).normalized()
    nx, ny = max(1, int(w / res)), max(1, int(h / res))
    rows = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            d = hm.sample(w * 100 * i / nx, h * 100 * j / ny) * scale
            e = min(w * i / nx, w - w * i / nx, h * j / ny, h - h * j / ny) / 0.03      # fade to the surface over the last 3 cm: no steep lip at the sheet edge
            e = max(0.0, min(1.0, e)); e = e * e * (3 - 2 * e); d = d * e - 0.02 * (1 - e)      # border sinks 2 cm into the body, so no lip shows
            row.append(origin + ex * (w * i / nx) + ey * (h * j / ny) + n * (0.004 + d))
        rows.append(row)
    P._keep = True                       # an open sheet: keep the outward winding it is built with
    for j in range(ny):
        for i in range(nx):
            q = [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]]
            dep = (rows[j][i] - origin).dot(n) / 0.03
            k = 0.6 + 0.4 * max(0.0, min(1.0, dep))
            P.shade = (k, k, k)
            nrm = (q[1] - q[0]).cross(q[3] - q[0])
            P.quad(q if nrm.dot(n) > 0 else q[::-1], mat)
    P._keep = False


def carve_face(P, kind, center, up, across, n, length, width, seed=1, strands=3, mat='timber'):
    """Carve one panel centred at `center` on a face with outward normal n; `up` runs along the panel's length, `across` along its width."""
    hm = plait(length * 100, width * 100, strands=strands, seed=seed) if kind == 'plait' else scroll_panel(length * 100, width * 100, seed=seed)
    up, across = Vector(up).normalized(), Vector(across).normalized()
    origin = Vector(center) - up * (length / 2) - across * (width / 2)
    # hm x runs along the panel's length, hm y across it
    relief(P, hm, origin, up, across, n, length, width, mat)


def carve_post(P, x, y, z0, z1, half, kind='plait', width=0.2, seed=1, strands=3):
    """Carve all four faces of a square post centred at (x, y), `half` is its half width."""
    zc = (z0 + z1) / 2
    for k, (nx_, ny_) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
        n = Vector((nx_, ny_, 0))
        across = Vector((-ny_, nx_, 0))
        carve_face(P, kind, (x + nx_ * half, y + ny_ * half, zc), (0, 0, 1), across, n, z1 - z0, width, seed + k, strands)


def carve_beam_x(P, x0, x1, y, zc, ysign, h, seed=1, kind='scroll'):
    """Carve a face of a beam running along x; the face is at y, facing ysign."""
    carve_face(P, kind, ((x0 + x1) / 2, y, zc), (1, 0, 0), (0, 0, 1), (0, ysign, 0), x1 - x0, h, seed)


def carve_beam_y(P, y0, y1, x, zc, xsign, h, seed=1, kind='scroll'):
    carve_face(P, kind, (x, (y0 + y1) / 2, zc), (0, 1, 0), (0, 0, 1), (xsign, 0, 0), y1 - y0, h, seed)


# ---- which pieces get which carving (applied after the piece is built) ----
def carve_post_braced(P):
    carve_post(P, 0, 0, 0.82, 1.44, 0.29, 'plait', 0.3, 11, 3)
    carve_post(P, 0, 0, 1.66, 2.5, 0.29, 'scroll', 0.3, 5)
    for s in (-1, 1):
        carve_beam_x(P, -1.4, 1.4, s * 0.21, H + 0.2, s, 0.34, 21 + s)


def carve_pillar(P):
    carve_post(P, 0, 0, 0.5, 1.5, 0.16, 'plait', 0.2, 31, 2)


def carve_corner(P):
    carve_post(P, 0, 0, 0.5, 1.25, 0.25, 'plait', 0.34, 41, 3)
    carve_post(P, 0, 0, 1.5, 2.2, 0.25, 'scroll', 0.34, 43)


def carve_beam(P):
    for s in (-1, 1):
        carve_beam_x(P, -1.75, 1.75, s * 0.18, H - 0.25, s, 0.36, 51 + s)


def carve_ceiling(P):
    for x in (-1.0, 1.0):
        for s in (-1, 1):
            carve_beam_y(P, -1.75, 1.75, x + s * 0.2, H - 0.5, s, 0.36, 61 + s)


def carve_truss(P, span):
    hs = span / 2
    for s in (-1, 1):
        carve_beam_y(P, -hs + 0.5, hs - 0.5, s * 0.17, 0.0, s, 0.32, 71 + s)


def carve_hearth(P):
    carve_beam_x(P, -1.3, 1.3, 1.025, 1.38, 1, 0.16, 81)


CARVE = {
    'SM_OrcI_Post_Braced_Heavy_3m': carve_post_braced, 'SM_OrcI_Pillar_Carved_3m': carve_pillar, 'SM_OrcI_Corner_Post_3m': carve_corner,
    'SM_OrcI_Beam_Carved_4m': carve_beam, 'SM_OrcI_Ceiling_Beamed_4x4': carve_ceiling,
    'SM_OrcI_Truss_Open_8m': lambda P: carve_truss(P, 8.0), 'SM_OrcI_Truss_Open_6m': lambda P: carve_truss(P, 6.0),
    'SM_OrcI_War_Hearth_Wall_3m': carve_hearth,
}


# ---------------------------------------------------------------- flagstones
def flagstone_floor(name='SM_OrcI_Floor_Stone_4x4', seed=4, res=0.02, cells=6):
    """4 x 4 m seamless flagstone floor, top at z = 0. A periodic Voronoi: every stone has its own height and tilt, rounded edges,
    deep joints and chisel noise, so two tiles butt flush and still look like one floor."""
    P = Piece(name, seed)
    rng = np.random.default_rng(seed)
    g = cells
    pts = np.array([[(i + 0.15 + 0.7 * rng.random()) / g, (j + 0.15 + 0.7 * rng.random()) / g] for i in range(g) for j in range(g)])
    off = rng.uniform(-0.012, 0.0, len(pts))
    tilt = rng.normal(0, 0.012, (len(pts), 2))
    N = int(4.0 / res)
    xs = (np.arange(N + 1) / N)
    X, Y = np.meshgrid(xs, xs)
    D = np.full((N + 1, N + 1, len(pts)), 9.0)
    for k, (px, py) in enumerate(pts):
        dx = np.abs(X - px); dx = np.minimum(dx, 1 - dx)
        dy = np.abs(Y - py); dy = np.minimum(dy, 1 - dy)
        D[:, :, k] = np.sqrt(dx * dx + dy * dy)
    order = np.argsort(D, axis=2)
    d1 = np.take_along_axis(D, order[:, :, :1], 2)[:, :, 0]
    d2 = np.take_along_axis(D, order[:, :, 1:2], 2)[:, :, 0]
    cell = order[:, :, 0]
    edge = (d2 - d1) * 4.0                                   # metres from the joint (approx.)
    t = np.clip(edge / 0.05, 0, 1)
    round_ = t * t * (3 - 2 * t)
    nz = np.zeros_like(X)
    for sc, am in ((6, 0.006), (19, 0.003), (47, 0.0015)):
        ph = rng.uniform(0, 6.28, 4)
        nz += am * (np.sin(X * sc * 6.28 + ph[0]) * np.sin(Y * sc * 6.28 + ph[1]) + np.sin((X + Y) * sc * 4.1 + ph[2]) * 0.6)
    ddx = X - pts[cell, 0]; ddx = ddx - np.round(ddx)
    ddy = Y - pts[cell, 1]; ddy = ddy - np.round(ddy)
    top = off[cell] + tilt[cell, 0] * ddx * 4 + tilt[cell, 1] * ddy * 4 + nz
    Z = -0.07 * (1 - round_) ** 1.5 + top * round_ - 0.02 * (1 - round_)
    Z = np.minimum(Z, 0.0)
    Z[0, :] = Z[0, :] * 0 + np.minimum(Z[0, :], Z[-1, :]) * 0 + 0.0 if False else Z[0, :]
    # make opposite edges identical so tiles butt flush
    Z[-1, :] = Z[0, :]; Z[:, -1] = Z[:, 0]
    # slab under it
    P.shade = (0.5, 0.5, 0.5)
    P.box(-2, -2, -0.35, 2, 2, -0.11, 'stone')
    stride = 1
    P._keep = True
    for j in range(N):
        for i in range(N):
            q = [(-2 + 4 * xs[i], -2 + 4 * xs[j], Z[j, i]), (-2 + 4 * xs[i + 1], -2 + 4 * xs[j], Z[j, i + 1]),
                 (-2 + 4 * xs[i + 1], -2 + 4 * xs[j + 1], Z[j + 1, i + 1]), (-2 + 4 * xs[i], -2 + 4 * xs[j + 1], Z[j + 1, i])]
            k = 0.55 + 0.45 * float(round_[j, i]) * (0.82 + 0.18 * ((cell[j, i] * 37) % 7) / 6)
            P.shade = (k, k, k * 0.97)
            P.quad(q, 'stone')           # ccw seen from above = normal up (the interior kit had it reversed)
    # skirt: close the gap between the stones' edge and the slab below, so no back of the top sheet shows from the side
    def skirt(a, b, n):
        a, b = Vector(a), Vector(b)
        q = [a, b, Vector((b.x, b.y, -0.32)), Vector((a.x, a.y, -0.32))]
        nrm = (q[1] - q[0]).cross(q[3] - q[0])
        P.shade = (0.45, 0.45, 0.45)
        P.quad(q if nrm.dot(Vector(n)) > 0 else q[::-1], 'stone')
    for i in range(N):
        X0, X1 = -2 + 4 * xs[i], -2 + 4 * xs[i + 1]
        skirt((X0, -2, Z[0, i]), (X1, -2, Z[0, i + 1]), (0, -1, 0))
        skirt((X0, 2, Z[N, i]), (X1, 2, Z[N, i + 1]), (0, 1, 0))
        skirt((-2, X0, Z[i, 0]), (-2, X1, Z[i + 1, 0]), (-1, 0, 0))
        skirt((2, X0, Z[i, N]), (2, X1, Z[i + 1, N]), (1, 0, 0))
    P._keep = False
    return P
