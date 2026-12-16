"""Shared helpers for the Uron castle kit: hand-laid rubble stone, wall cores, carved frames and posts,
flagstone floors, stair parts. Units are cm like the Uron village kit. Grid cell = 400.

Stone method (same idea that Gabe approved on the orc interior): many small irregular stones in wandering
courses laid on a solid dark core, so there are no see-through joints, with a few long through-stones, every
stone rounded, chipped and pitted by the sculpt step. A hole never cuts a stone: courses are snapped to the
hole's edges and the stones either side of it are shortened.
"""
import math, random
import numpy as np
import bpy
from mathutils import Vector as V, Matrix
from uron_lib import *
import uron_lib
import uron_sculpt as SC
import uron_pieces as UP

GLOW = 7   # extra slot used for embers and candle flames


def new(name, warp=None):
    s = Piece(name)
    s.sculpt = True
    if warp is not None:
        s.warp_amp = warp
    return s


# ------------------------------------------------------------------ stone
def rubble(s, x0, x1, z0, z1, y, side, holes=(), depth=13.0, seed=3, ch=(26, 44), ln=(34, 84), mat=STONE, coarse=False, clip=None):
    """Rubble stonework on the plane y, growing towards `side` (-1 = -y, +1 = +y)."""
    r = random.Random(seed * 131 + int(x0 * 3) + int(z0 * 7) + int(y * 5) + side)
    keep_sc = s.sculpt
    if coarse:
        s.sculpt = False      # inside faces: rounded stones, no pitting (keeps the file size sane)
    zb = sorted({h[2] for h in holes if z0 < h[2] < z1} | {h[3] for h in holes if z0 < h[3] < z1})
    z = z0
    while z < z1 - 1:
        nz = min(z + r.uniform(*ch), z1)
        if z1 - nz < 16:
            nz = z1
        for b in zb:
            if z + 2 < b < nz:
                nz = b
        x = x0
        while x < x1 - 1:
            L = r.uniform(*ln) if r.random() > 0.12 else r.uniform(ln[1], ln[1] * 1.5)
            xe = min(x + L, x1)
            if x1 - xe < 26:
                xe = x1
            xa, xb = x, xe
            x = xe
            for hx0, hx1, hz0, hz1 in holes:
                if z >= hz0 - 0.01 and nz <= hz1 + 0.01 and xb > hx0 and xa < hx1:
                    if (xa + xb) / 2 < (hx0 + hx1) / 2:
                        xb = min(xb, hx0)
                    else:
                        xa = max(xa, hx1)
            if clip:
                lo_c, hi_c = clip(z, nz)
                xa, xb = max(xa, lo_c), min(xb, hi_c)
            if xb - xa > 14:
                ya = y - side * 3
                yb = y + side * (depth - r.uniform(0, 4))
                lo, hi = min(ya, yb), max(ya, yb)
                zlo = z - (r.uniform(0, 3) if z > z0 + 0.1 else 0)
                zhi = nz + (r.uniform(0, 3) if nz < z1 - 0.1 else 0)
                s.box(xa + 0.7, xb - 0.7, lo, hi, zlo + 0.7, zhi - 0.7, mat, 3.0, seg=2, chips=0.5, res=(7 if coarse else 110), lump=0.8)
        z = nz
    s.sculpt = keep_sc


def core(s, x0, x1, z0, z1, ya, yb, holes=(), mat=STONE):
    """The solid dark body behind the stones (so no joint ever shows through)."""
    xs = sorted({x0, x1} | {h[0] for h in holes} | {h[1] for h in holes})
    for a, b in zip(xs, xs[1:]):
        hs = [h for h in holes if h[0] <= a + 0.01 and h[1] >= b - 0.01]
        if not hs:
            s.box(a, b, ya, yb, z0, z1, mat, 0.6, plain=True)
        else:
            h = hs[0]
            if h[2] > z0 + 0.1:
                s.box(a, b, ya, yb, z0, h[2], mat, 0.6, plain=True)
            if h[3] < z1 - 0.1:
                s.box(a, b, ya, yb, h[3], z1, mat, 0.6, plain=True)


def stone_wall(s, x0, x1, z0, z1, tc, holes=(), depth=13.0, seed=3, inner=True, inner_depth=9.0):
    """A wall on the centre line y=0: core half-thickness tc, rubble outside (-y) and (optionally) inside (+y)."""
    core(s, x0, x1, z0, z1, -tc, tc, holes)
    rubble(s, x0, x1, z0, z1, -tc, -1, holes, depth, seed)
    if inner:
        rubble(s, x0, x1, z0, z1, tc, +1, holes, inner_depth, seed + 7, coarse=True)


# ------------------------------------------------------------------ carving
def rel(s, kind, x0, x1, z0, z1, yface, side, seed=1, strands=2, mat=TIMB):
    """Carved panel on a wall face (plane y=yface), facing -y (side -1) or +y (side +1)."""
    seed = abs(int(seed))
    w, h = x1 - x0, z1 - z0
    hm = SC.plait(w, h, strands, seed=seed) if kind == "plait" else SC.scroll_panel(w, h, seed=seed)
    if side < 0:
        SC.relief(s, hm, (x0, yface, z0), (1, 0, 0), (0, 0, 1), (0, -1, 0), w, h, mat)
    else:
        SC.relief(s, hm, (x1, yface, z0), (-1, 0, 0), (0, 0, 1), (0, 1, 0), w, h, mat)


def carved_beam_x(s, x0, x1, y, zc, hgt=26, thick=26, seed=1, kind="plait", faces=(-1, 1), bevel=3.0):
    """A heavy timber along x, carved on its faces (centre line y, height zc)."""
    s.box(x0, x1, y - thick / 2, y + thick / 2, zc - hgt / 2, zc + hgt / 2, TIMB, bevel, seg=2, chips=0.3, res=120, plain=True)
    for fs in faces:
        rel(s, kind, x0 + 1, x1 - 1, zc - hgt / 2 + 2.5, zc + hgt / 2 - 2.5, y + fs * thick / 2, fs, seed + fs, 1 if hgt < 24 else 2)


def carved_beam_y(s, y0, y1, x, zc, hgt=26, thick=26, seed=1, kind="plait", bevel=3.0):
    s.box(x - thick / 2, x + thick / 2, y0, y1, zc - hgt / 2, zc + hgt / 2, TIMB, bevel, seg=2, chips=0.3, res=120, plain=True)
    w, h = y1 - y0 - 2, hgt - 5
    hm = SC.plait(w, h, 1 if hgt < 24 else 2, seed=abs(int(seed)))
    SC.relief(s, hm, (x - thick / 2, y0 + 1, zc - hgt / 2 + 2.5), (0, 1, 0), (0, 0, 1), (-1, 0, 0), w, h, TIMB)
    SC.relief(s, hm, (x + thick / 2, y1 - 1, zc - hgt / 2 + 2.5), (0, -1, 0), (0, 0, 1), (1, 0, 0), w, h, TIMB)


def carved_post(s, cx, cy, z0, z1, half=17, seed=11, kind="plait", collars=True, cap=True):
    """Square hewn post with a carved panel on each face, collars and a bud cap."""
    s.box(cx - half, cx + half, cy - half, cy + half, z0, z1, TIMB, 3.0, seg=2, chips=0.4, res=100, plain=True)
    seed = abs(int(seed))
    h = z1 - z0 - 70
    if h > 30:
        hm = SC.plait(h, 2 * half - 5, 2, seed=seed) if kind == "plait" else SC.scroll_panel(h, 2 * half - 5, seed=seed)
        for k in range(4):
            a = k * math.pi / 2
            n = V((math.sin(a), -math.cos(a), 0))
            sd = V((math.cos(a), math.sin(a), 0))
            SC.relief(s, hm, V((cx, cy, z0 + 40)) + n * half - sd * (half - 2.5), (0, 0, 1), sd, n, h, 2 * half - 5, TIMB)
    if collars:
        for z in (z0 + 22, z1 - 26):
            s.box(cx - half - 4, cx + half + 4, cy - half - 4, cy + half + 4, z, z + 11, TIMB, 2.4, seg=2, chips=0.3)
    if cap:
        E = SC._chain([V((cx, cy, z1)), V((cx, cy, z1 + 10)), V((cx, cy, z1 + 22)), V((cx, cy, z1 + 38))],
                      [half * 0.9, half * 1.05, half * 0.7, 4])
        SC.meta_add(s, E, TIMB, carve=0.5, seed=int(cx + cy) % 90)


def timber_frame(s, hole, y, sides=(-1, 1), jamb=14.0, depth=10.0, seed=5, sill=False):
    """Carved timber surround of an opening on the wall faces (face planes y=y*side)."""
    x0, x1, z0, z1 = hole
    for fs in sides:
        yf = fs * y
        ya, yb = yf - fs * 2, yf + fs * depth
        lo, hi = min(ya, yb), max(ya, yb)
        s.box(x0 - jamb, x0, lo, hi, z0, z1 + 24, TIMB, 2.4, seg=2, chips=0.3, res=100, plain=True)
        s.box(x1, x1 + jamb, lo, hi, z0, z1 + 24, TIMB, 2.4, seg=2, chips=0.3, res=100, plain=True)
        s.box(x0 - jamb, x1 + jamb, lo, hi, z1, z1 + 24, TIMB, 2.6, seg=2, chips=0.3, res=110, plain=True)
        rel(s, "plait", x0 - jamb + 1, x1 + jamb - 1, z1 + 3, z1 + 21, yf + fs * depth, fs, seed + fs, 1)
        for xx, sx in ((x0 - jamb, -1), (x1, 1)):
            rel(s, "plait", xx + 2, xx + jamb - 2, z0 + 3, z1 - 3, yf + fs * depth, fs, seed + 3 + fs, 1)
        if sill:
            s.box(x0 - jamb - 3, x1 + jamb + 3, min(yf - fs * 2, yf + fs * (depth + 6)), max(yf - fs * 2, yf + fs * (depth + 6)), z0 - 8, z0, TIMB, 2.0, seg=2, plain=True)


def dragon(s, foot, facing_deg, k=1.0, mat=TIMB):
    UP._dragon(s, foot, facing_deg, k, mat)


# ------------------------------------------------------------------ floors
def flagstone(s, x0, x1, y0, y1, ztop=0.0, res=2.0, seed=4, cells=6, slab=24.0):
    """Seamless sculpted flagstone over a 400 x 400 area (periodic Voronoi: every stone has its own height and tilt,
    rounded edges and deep joints, so two tiles butt flush and still read as one floor)."""
    rng = np.random.default_rng(seed)
    g = cells
    pts = np.array([[(i + 0.15 + 0.7 * rng.random()) / g, (j + 0.15 + 0.7 * rng.random()) / g] for i in range(g) for j in range(g)])
    off = rng.uniform(-1.2, 0.0, len(pts))
    tilt = rng.normal(0, 1.2, (len(pts), 2))
    N = int(400 / res)
    xs = np.arange(N + 1) / N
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
    edge = (d2 - d1) * 400.0 / 2.0
    t = np.clip(edge / 5.0, 0, 1)
    rd = t * t * (3 - 2 * t)
    nz = np.zeros_like(X)
    for sc, am in ((6, 0.6), (19, 0.3), (47, 0.15)):
        ph = rng.uniform(0, 6.28, 4)
        nz += am * (np.sin(X * sc * 6.28 + ph[0]) * np.sin(Y * sc * 6.28 + ph[1]) + np.sin((X + Y) * sc * 4.1 + ph[2]) * 0.6)
    ddx = X - pts[cell, 0]; ddx -= np.round(ddx)
    ddy = Y - pts[cell, 1]; ddy -= np.round(ddy)
    top = off[cell] + tilt[cell, 0] * ddx * 4 + tilt[cell, 1] * ddy * 4 + nz
    Z = -7.0 * (1 - rd) ** 1.5 + top * rd - 2.0 * (1 - rd)
    Z = np.minimum(Z, 0.0)
    Z[-1, :] = Z[0, :]
    Z[:, -1] = Z[:, 0]
    s.box(-200, 200, -200, 200, ztop - slab - 12, ztop - 9, STONE, 0.6, plain=True)
    for j in range(N):
        for i in range(N):
            xa, xb = -200 + 400 * xs[i], -200 + 400 * xs[i + 1]
            ya, yb = -200 + 400 * xs[j], -200 + 400 * xs[j + 1]
            q = [s.bm.verts.new((xa, ya, ztop + Z[j, i])), s.bm.verts.new((xb, ya, ztop + Z[j, i + 1])),
                 s.bm.verts.new((xb, yb, ztop + Z[j + 1, i + 1])), s.bm.verts.new((xa, yb, ztop + Z[j + 1, i]))]
            s._face(q[::-1], STONE, [(xa / 100, ya / 100), (xb / 100, ya / 100), (xb / 100, yb / 100), (xa / 100, yb / 100)][::-1], smooth=True)
    s.warp_amp = 0.0


# ------------------------------------------------------------------ planks
def planks_floor(s, x0, x1, y0, y1, ztop, thick=9.0, along="x", w=20.0, mat=ROOF, joists=True, jz=None):
    """Floor boards laid one by one, each a little different in height and wear."""
    rr = s.rnd
    if along == "x":
        n = max(1, int((y1 - y0) / w))
        bw = (y1 - y0) / n
        for i in range(n):
            ya = y0 + i * bw
            s.box(x0, x1, ya + 0.35, ya + bw - 0.35, ztop - thick + rr.uniform(-0.3, 0.3), ztop + rr.uniform(-0.25, 0.1), mat, 0.9, res=150, chips=0.15, lump=0.2)
    else:
        n = max(1, int((x1 - x0) / w))
        bw = (x1 - x0) / n
        for i in range(n):
            xa = x0 + i * bw
            s.box(xa + 0.35, xa + bw - 0.35, y0, y1, ztop - thick + rr.uniform(-0.3, 0.3), ztop + rr.uniform(-0.25, 0.1), mat, 0.9, res=150, chips=0.15, lump=0.2)


def steps_box(s, c, size, mat=STONE, bevel=2.4, yaw=0.0):
    ex = V((math.cos(yaw), math.sin(yaw), 0))
    ey = V((-math.sin(yaw), math.cos(yaw), 0))
    s.obox(c, size, (ex, ey, V((0, 0, 1))), mat, bevel, seg=2, chips=0.35, res=100)


def rot(s, deg, fn):
    """Build with fn() on the -y face, then turn what it made about z (so one face recipe makes all four)."""
    s.bm.verts.ensure_lookup_table()
    n = len(s.bm.verts)
    fn()
    s.bm.verts.ensure_lookup_table()
    M = Matrix.Rotation(math.radians(deg), 3, "Z")
    for v in list(s.bm.verts)[n:]:
        v.co = M @ v.co


def stair_body(s, axis, u0, run, n, w0, w1, rise=20.0, seed=3, side_lo=True, side_hi=True, depth=12.0, wood=False):
    """Solid stone mass under a stair: a sloped core, a stone riser block under every tread nose, and the two open sides laid
    in rubble that follows the slope (so the sides read as stone walls, not a grid of blocks).
    axis 'y': climbs along +y from y=u0, width between x=w0 and x=w1. axis 'x': climbs along +x, width between y=w0 and y=w1.
    Step i has its tread top at (i+1)*rise over [u0+i*run, u0+(i+1)*run]. The caller lays the treads."""
    slope = rise / run
    u1 = u0 + n * run
    ztop = n * rise
    pts = [(u0 + 18.0 / slope, 0.5), (u1, 0.5), (u1, ztop - 18.0)]
    bm_ = TIMB if wood else STONE
    if axis == "y":
        s.prism(pts, w0 + 2, w1 - 2, bm_)
    else:
        xz_prism(s, pts, w0 + 2, w1 - 2, bm_)
    r = s.rnd
    for i in range(n):
        ua = u0 + i * run
        top = (i + 1) * rise
        a, b = ua + 0.5, ua + run - 0.5
        rm = WALL if wood else STONE
        if axis == "y":
            s.box(w0 + 1, w1 - 1, a, b, top - 46, top - 16, rm, 2.4 if not wood else 1.4, seg=2, chips=0.4, res=100, lump=0.5)
        else:
            s.box(a, b, w0 + 1, w1 - 1, top - 46, top - 16, rm, 2.4 if not wood else 1.4, seg=2, chips=0.4, res=100, lump=0.5)

    def umin(nz):
        return (nz + 18.0) / slope + u0

    if wood:
        # open sides closed with upright staves cut to the slope of the stair
        k = 0
        uu = u0
        while uu < u1 - 1:
            wd = min(19.0, u1 - uu)
            top = (uu + wd / 2 - u0) * slope - 18.0
            if top > 6:
                for on, plane, sd in ((side_lo, w0, -1), (side_hi, w1, +1)):
                    if not on:
                        continue
                    pa, pb = (plane - 4, plane + 9) if sd > 0 else (plane - 9, plane + 4)
                    if axis == "y":
                        s.box(pa, pb, uu + 0.4, uu + wd - 0.4, 0, top, WALL, 1.4, seg=2, chips=0.3, res=100)
                    else:
                        s.box(uu + 0.4, uu + wd - 0.4, pa, pb, 0, top, WALL, 1.4, seg=2, chips=0.3, res=100)
            uu += wd
        return

    if axis == "x":
        for plane, side, on in ((w0, -1, side_lo), (w1, +1, side_hi)):
            if on:
                rubble(s, u0, u1, 0, ztop, plane, side, (), depth, seed + side, clip=lambda z, nz: (umin(nz), u1))
    else:
        if side_hi:      # plane x=w1 facing +x: built on y=w1 facing +y, turned -90 (local x = -world y)
            rot(s, -90, lambda: rubble(s, -u1, -u0, 0, ztop, w1, +1, (), depth, seed + 1, clip=lambda z, nz: (-u1, -umin(nz))))
        if side_lo:      # plane x=w0 facing -x: built on y=-w0 facing +y, turned +90 (local x = world y)
            rot(s, 90, lambda: rubble(s, u0, u1, 0, ztop, -w0, +1, (), depth, seed - 1, clip=lambda z, nz: (umin(nz), u1)))
