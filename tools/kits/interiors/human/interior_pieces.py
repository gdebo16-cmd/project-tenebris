"""Every piece of the human interior kit. Each builder takes a Piece and fills it.

Conventions (match the exterior human kit, 3 m grid):
  * Walls run along +X from the pivot, 3 m long, 3 m tall, centred on the grid line (y = 0).
  * Floors cover x 0..3, y 0..3 with their TOP at z = 0 (joists hang below).
  * Ceilings: z = 0 is the underside, placed at z = 3 (or 6, ...) of the room.
  * Stairs and furniture have the front facing +Y.
"""
import math

from interior_lib import (Piece, beam, box, ball, box_pts, cloth, cyl, fur, pointed_arch, rnd, solid, wall_panel)
from mathutils import Matrix, Vector
import interior_carve as carve

PL, TI, ST, RF, FL, IR, CL, RG, GL, CE, FI = ("Plaster", "Timber", "Stone", "Roof", "Flag", "Iron", "Cloth", "Rug",
                                              "Glass", "Ceramic", "Flame")
T = 0.095  # half thickness of the timber frame (plaster is +-0.055)


# ---------------------------------------------------------------- helpers
def carve_on(p, kind, center, ex, ey, n, w, h, seed=1, depth=0.9, slot=None):
    """Carved relief (plait or scroll) on a timber face. center/ex/ey/n in metres; w along ex, h along ey, standing out along n."""
    carve.relief_panel(p, slot or TI, carve.carving(kind, w, h, seed), center, ex, ey, n, w, h, depth=depth)


def slab(p, slot, outline_xy, z0, z1, bevel=0.012, lump=0.004, res=0.1, chips=0.0):
    """Extrude a flat (x, y) outline upward from z0 to z1."""
    rx = Matrix.Rotation(math.pi / 2, 4, "X")
    solid(p, slot, [(x, -y) for x, y in outline_xy], z0, z1, bevel, lump, res, chips, xform=rx)


def solid_yz(p, slot, outline_yz, x0, x1, bevel=0.01, lump=0.003, res=0.1):
    """Extrude a side-view (y, z) outline along X from x0 to x1."""
    rz = Matrix.Rotation(math.pi / 2, 4, "Z")
    solid(p, slot, outline_yz, -x1, -x0, bevel, lump, res, xform=rz)


def peg(p, x, z, y):
    box(p, TI, (x, y, z), (0.04, 0.03, 0.04), bevel=0.012, lump=0.001, res=0.04)


def default_collision(p):
    xs = [v.co.x for v in p.bm.verts]
    ys = [v.co.y for v in p.bm.verts]
    zs = [v.co.z for v in p.bm.verts]
    p.boxes.append((min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))


# ---------------------------------------------------------------- half-timbered partition walls
def half_timber(p, hole=None, panelled=False):
    """Plaster between hewn oak, both faces. hole = (x0, x1, sill, spring) for a pointed-arch opening."""
    wall_panel(p, PL, 0.07, 2.93, 0.14, 2.82, hole, -0.055, 0.055, lump=0.007)
    box(p, TI, (1.5, 0, 0.08), (3.0, 2 * T, 0.16), bevel=0.02, lump=0.004, chips=0.02)       # sole plate
    box(p, TI, (1.5, 0, 2.9), (3.0, 2 * T, 0.2), bevel=0.02, lump=0.005, chips=0.03)         # top plate
    for x in (0.035, 2.965):
        box(p, TI, (x, 0, 1.5), (0.07, 2 * T, 3.0), bevel=0.02, lump=0.004, chips=0.02)
    if hole is None:
        box(p, TI, (1.5, 0, 1.5), (0.14, 2 * T, 2.7), bevel=0.022, lump=0.005, chips=0.03)
        box(p, TI, (1.5, 0, 1.0), (2.86, 2 * T - 0.02, 0.13), bevel=0.02, lump=0.004, chips=0.03)
        for x0, x1 in ((0.07, 1.43), (1.57, 2.93)):
            beam(p, (x0, 0.16), (x1 - 0.2, 0.94), 0.11, 2 * T - 0.02)
            beam(p, (x1, 2.8), (x0 + 0.25, 1.07), 0.1, 2 * T - 0.02)
        for x in (0.07, 0.45, 1.43, 1.57, 2.93):
            for y in (-T, T):
                peg(p, x + (0.04 if x < 1.5 else -0.04), 1.0, y)
    else:
        hx0, hx1, sill, spring = hole
        pts, apex = pointed_arch(hx0, hx1, spring)
        for x in (hx0 - 0.07, hx1 + 0.07):
            box(p, TI, (x, 0, (0.14 + spring) / 2), (0.14, 2 * T, spring - 0.14), bevel=0.02, lump=0.005, chips=0.03)
        outer, _ = pointed_arch(hx0 - 0.14, hx1 + 0.14, spring, 10)
        for a, b in zip(outer, outer[1:]):
            beam(p, a, b, 0.13, 2 * T - 0.01)
        for a, b in zip(pts, pts[1:]):                                                       # inner reveal lip
            beam(p, a, b, 0.04, 0.2, bevel=0.01, lump=0.002, chips=0.0)
        beam(p, (0.07, 0.16), (hx0 - 0.14, 0.9), 0.1, 2 * T - 0.02)
        beam(p, (2.93, 0.16), (hx1 + 0.14, 0.9), 0.1, 2 * T - 0.02)
        beam(p, (0.07, 2.8), (hx0 - 0.14, 2.0), 0.1, 2 * T - 0.02)
        beam(p, (2.93, 2.8), (hx1 + 0.14, 2.0), 0.1, 2 * T - 0.02)
        return apex
    return None


def wall_plain(p):
    half_timber(p)
    p.boxes.append((0, 3, -0.095, 0.095, 0, 3))


def window_fill(p, hole):
    hx0, hx1, sill, spring = hole
    pts, apex = pointed_arch(hx0, hx1, spring)
    outline = [(hx0, sill)] + [(hx1, sill)] + pts[::-1][:-1] if False else [(hx0, sill), (hx1, sill), (hx1, spring)] + pts[::-1][1:-1] + [(hx0, spring)]
    solid(p, GL, outline, -0.008, 0.008, 0.0, 0.0, 0.2)
    xm = (hx0 + hx1) / 2
    box(p, TI, (xm, 0, (sill + apex) / 2), (0.07, 0.15, apex - sill), bevel=0.015, lump=0.003)            # mullion
    box(p, TI, (xm, 0, spring - 0.25), (hx1 - hx0, 0.15, 0.07), bevel=0.015, lump=0.003)                   # transom
    for k in range(1, 5):                                                                                   # lead cames
        z = sill + (spring - 0.25 - sill) * k / 5
        box(p, IR, (xm, 0.02, z), (hx1 - hx0 - 0.04, 0.012, 0.012), bevel=0.004, lump=0, res=0.2)
    for k in (-1, 1):
        x = xm + k * (hx1 - hx0) * 0.25
        box(p, IR, (x, 0.02, (sill + spring - 0.25) / 2), (0.012, 0.012, spring - 0.25 - sill), bevel=0.004, lump=0, res=0.2)
    box(p, TI, (xm, 0.0, sill - 0.04), (hx1 - hx0 + 0.34, 0.3, 0.08), bevel=0.02, lump=0.004, chips=0.02)  # sill
    for x in (hx0 + 0.1, hx1 - 0.1):
        box(p, TI, (x, 0.19, sill - 0.13), (0.07, 0.1, 0.16), bevel=0.02, lump=0.003)
        box(p, TI, (x, -0.19, sill - 0.13), (0.07, 0.1, 0.16), bevel=0.02, lump=0.003)


def wall_window(p):
    hole = (1.0, 2.0, 1.0, 1.75)
    half_timber(p, hole)
    window_fill(p, hole)
    p.boxes += [(0, 1.0, -0.095, 0.095, 0, 3), (2.0, 3, -0.095, 0.095, 0, 3), (1.0, 2.0, -0.095, 0.095, 0, 1.0),
                (1.0, 2.0, -0.095, 0.095, 2.5, 3)]


DOOR = (0.95, 2.05, 0.0, 1.9)


def wall_door(p):
    half_timber(p, DOOR)
    box(p, TI, (1.5, 0, 0.02), (1.3, 0.2, 0.05), bevel=0.012, lump=0.003)      # threshold
    p.boxes += [(0, 0.95, -0.095, 0.095, 0, 3), (2.05, 3, -0.095, 0.095, 0, 3), (0.95, 2.05, -0.095, 0.095, 2.55, 3)]


def door_leaf(p):
    """Pivot at the hinge edge, bottom. Place at x = 0.95 on a wall_door (swing it with Z rotation)."""
    W = 1.1
    pts, apex = pointed_arch(0.02, W - 0.02, 1.9)
    outline = [(0.02, 0.0), (W - 0.02, 0.0), (W - 0.02, 1.9)] + pts[::-1][1:-1] + [(0.02, 1.9)]
    solid(p, TI, outline, -0.035, 0.035, 0.012, 0.004, 0.09, chips=0.02)
    for i in range(1, 7):
        x = 0.02 + (W - 0.04) * i / 7
        box(p, TI, (x, 0.0, 0.93), (0.012, 0.075, 1.8), bevel=0.004, lump=0.002, res=0.2)
    for z in (0.35, 1.0, 1.65):
        box(p, IR, (0.5, 0.04, z), (1.0, 0.012, 0.09), bevel=0.004, lump=0.002)
        box(p, IR, (0.5, -0.04, z), (1.0, 0.012, 0.09), bevel=0.004, lump=0.002)
        box(p, IR, (0.03, 0.045, z), (0.1, 0.02, 0.1), bevel=0.006, lump=0)
    cyl(p, IR, (W - 0.15, 0.06, 1.0), 0.05, 0.012, rot=(math.pi / 2, 0, 0), segs=14)
    cyl(p, IR, (W - 0.15, -0.06, 1.0), 0.05, 0.012, rot=(math.pi / 2, 0, 0), segs=14)
    box(p, IR, (W - 0.15, 0.05, 1.08), (0.04, 0.03, 0.06), bevel=0.01, lump=0)
    p.boxes.append((0, W, -0.035, 0.035, 0, 1.95))


def wall_arch_stone(p):
    """Plaster wall with a dressed-stone pointed doorway (a stone surround for hall and cellar doors)."""
    hole = (0.9, 2.1, 0.0, 1.8)
    pts, apex = pointed_arch(*hole[:2], hole[3])
    wall_panel(p, PL, 0.07, 2.93, 0.14, 2.82, hole, -0.055, 0.055, lump=0.007)
    box(p, TI, (1.5, 0, 0.08), (3.0, 2 * T, 0.16), bevel=0.02, lump=0.004, chips=0.02)
    box(p, TI, (1.5, 0, 2.9), (3.0, 2 * T, 0.2), bevel=0.02, lump=0.005, chips=0.03)
    for x in (0.035, 2.965):
        box(p, TI, (x, 0, 1.5), (0.07, 2 * T, 3.0), bevel=0.02, lump=0.004, chips=0.02)
    for side, x in ((0, 0.9), (1, 2.1)):                    # jamb stones
        z = 0.0
        while z < 1.7:
            h = rnd.uniform(0.3, 0.42)
            box(p, ST, (x + (-0.09 if side == 0 else 0.09), 0, z + h / 2), (0.18, 0.24, h - 0.01),
                bevel=0.02, lump=0.006, chips=0.03, wonky=0.003)
            z += h
    outer, _ = pointed_arch(0.72, 2.28, 1.72, 12)
    inner, _ = pointed_arch(0.9, 2.1, 1.8, 12)
    for a, b, c, d in zip(outer, outer[1:], inner, inner[1:]):                  # voussoirs
        cx, cz = (a[0] + b[0] + c[0] + d[0]) / 4, (a[1] + b[1] + c[1] + d[1]) / 4
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        box(p, ST, (cx, 0, cz), (math.hypot(b[0] - a[0], b[1] - a[1]) - 0.015, 0.24, 0.2), rot=(0, -ang, 0),
            bevel=0.02, lump=0.005, chips=0.03)
    box(p, ST, (1.5, 0, 0.03), (1.3, 0.26, 0.06), bevel=0.02, lump=0.004, chips=0.03)   # worn threshold
    p.boxes += [(0, 0.9, -0.12, 0.12, 0, 3), (2.1, 3, -0.12, 0.12, 0, 3), (0.9, 2.1, -0.12, 0.12, 2.6, 3)]


def wall_panelled(p):
    """Oak linenfold-style wainscot below, plaster above. A dining or hall wall."""
    wall_panel(p, PL, 0.07, 2.93, 1.15, 2.82, None, -0.055, 0.055, lump=0.007)
    n = 14
    for i in range(n):
        x0 = 0.0 + 3.0 * i / n
        w = 3.0 / n - 0.012
        for y in (-0.07, 0.07):
            box(p, TI, (x0 + 3.0 / (2 * n), y, 0.62), (w, 0.04, 1.08), bevel=0.012, lump=0.004, res=0.1, chips=0.02)
        box(p, TI, (x0 + 3.0 / (2 * n), 0, 0.62), (w, 0.1, 1.08), bevel=0.01, lump=0.002, res=0.2)
    for y in (-1, 1):
        box(p, TI, (1.5, y * 0.09, 1.15), (3.0, 0.07, 0.1), bevel=0.02, lump=0.004, chips=0.02)     # cap rail
        box(p, TI, (1.5, y * 0.09, 0.07), (3.0, 0.07, 0.14), bevel=0.02, lump=0.004, chips=0.02)   # skirting
    box(p, TI, (1.5, 0, 2.9), (3.0, 2 * T, 0.2), bevel=0.02, lump=0.005, chips=0.03)
    for x in (0.035, 2.965):
        box(p, TI, (x, 0, 1.5), (0.07, 2 * T, 3.0), bevel=0.02, lump=0.004, chips=0.02)
    for i in range(1, 6):                                                                           # painted rosettes
        box(p, TI, (0.5 * i, 0.1, 1.55), (0.04, 0.03, 0.04), bevel=0.01, lump=0.001, res=0.05)
    p.boxes.append((0, 3, -0.095, 0.095, 0, 3))


def ashlar(p, x0, x1, z0, z1, hole=None, depth=0.11, rect=None, yc=0.0, big=False):
    z = z0
    row = 0
    while z < z1 - 0.01:
        h = min(rnd.choice((0.4, 0.46, 0.52) if big else (0.26, 0.3, 0.34, 0.38)), z1 - z)
        if z1 - z - h < 0.15:
            h = z1 - z
        x = x0 + (0.0 if row % 2 == 0 else -0.25)
        while x < x1 - 0.01:
            w = rnd.uniform(0.6, 1.1) if big else rnd.uniform(0.4, 0.75)
            a, b = max(x, x0), min(x + w, x1)
            x += w
            if b - a < 0.08:
                continue
            if rect and a < rect[1] and b > rect[0] and z < rect[3] and z + h > rect[2]:
                continue
            if hole and a < hole[1] and b > hole[0] and z < hole[3] - 0.01:
                if b <= hole[0] + 0.02 or a >= hole[1] - 0.02:
                    pass
                else:
                    if a < hole[0]:
                        b = min(b, hole[0])
                    elif b > hole[1]:
                        a = max(a, hole[1])
                    else:
                        continue
                    if b - a < 0.08:
                        continue
            box(p, ST, ((a + b) / 2, yc + rnd.uniform(-0.01, 0.01), z + h / 2), (b - a - 0.012, 2 * depth, h - 0.012),
                bevel=0.02, lump=0.007, res=0.08, chips=0.04, wonky=0.004)
        z += h
        row += 1


def wall_stone(p):
    ashlar(p, 0.0, 3.0, 0.0, 3.0)
    p.boxes.append((0, 3, -0.12, 0.12, 0, 3))


def wall_stone_door(p):
    hole = (1.0, 2.0, 0.0, 2.15)
    ashlar(p, 0.0, 3.0, 0.0, 3.0, hole)
    box(p, TI, (1.5, 0, 2.3), (1.4, 0.3, 0.26), bevel=0.03, lump=0.007, chips=0.04)             # oak lintel
    for x in (0.97, 2.03):
        box(p, TI, (x, 0, 1.08), (0.07, 0.26, 2.15), bevel=0.02, lump=0.004, chips=0.02)
    box(p, ST, (1.5, 0, 0.025), (1.1, 0.26, 0.05), bevel=0.015, lump=0.004)
    p.boxes += [(0, 1.0, -0.12, 0.12, 0, 3), (2.0, 3, -0.12, 0.12, 0, 3), (1.0, 2.0, -0.12, 0.12, 2.15, 3)]


def corner_post(p):
    """A free-standing 3 m oak post at a grid corner, on a stone foot, with a carved cap, to dress the join of partitions."""
    box(p, TI, (0, 0, 1.55), (0.22, 0.22, 2.9), bevel=0.03, lump=0.006, chips=0.04, wonky=0.003)
    box(p, ST, (0, 0, 0.06), (0.34, 0.34, 0.12), bevel=0.03, lump=0.006, chips=0.03)
    box(p, TI, (0, 0, 2.94), (0.3, 0.3, 0.12), bevel=0.03, lump=0.005, chips=0.03)
    box(p, TI, (0, 0, 2.82), (0.26, 0.26, 0.05), bevel=0.012, lump=0.002)
    p.boxes.append((-0.17, 0.17, -0.17, 0.17, 0, 3))


# ---------------------------------------------------------------- rubble (fieldstone) walls, like the references
def arch_inside(hole, ratio):
    hx0, hx1, sill, spring = hole
    pts, _ = pointed_arch(hx0, hx1, spring, 30, ratio)

    def f(x, z, pad=0.0):
        if x < hx0 - pad or x > hx1 + pad or z < sill - pad:
            return False
        if z <= spring:
            return True
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            if xa <= x <= xb:
                t = (x - xa) / max(xb - xa, 1e-6)
                return z <= za + t * (zb - za) + pad
        return False
    return f


def rubble(p, hole=None, ratio=0.75, depth=0.2, z1=3.0, **_):
    """Irregular fieldstone in running courses: course heights and stone lengths vary a lot, corners are cut and jittered,
    some stones stand proud, thin slivers chink the gaps, and about one stone in five is a second (darker or paler) rock."""
    inside = arch_inside(hole, ratio) if hole else (lambda x, z, pad=0.0: False)
    box(p, ST, (1.5, 0, z1 / 2), (3.0, depth * 0.55, z1), bevel=0.01, lump=0.012, res=0.12)          # mortar bed
    z = 0.0
    while z < z1 - 0.01:
        h = rnd.choice((0.16, 0.22, 0.28, 0.28, 0.34, 0.42, 0.52))
        if z1 - z - h < 0.14:
            h = z1 - z
        x = 0.0
        while x < 3.0 - 0.01:
            w = h * rnd.uniform(0.8, 2.6) + rnd.choice((0.0, 0.0, 0.12))
            if 3.0 - x - w < 0.18:
                w = 3.0 - x
            x0, x1 = x, x + w
            x = x1
            cx, cz = (x0 + x1) / 2, z + h / 2
            top = min(z + h, z1)
            if hole and (inside(cx, cz, 0.05) or (inside(x0, z, 0.0) and inside(x1, top, 0.0))):
                continue
            j = min(h, w) * 0.1
            c = [(x0 + rnd.uniform(0, j), z + rnd.uniform(0, j)), (x1 - rnd.uniform(0, j), z + rnd.uniform(0, j)),
                 (x1 - rnd.uniform(0, j), top - rnd.uniform(0, j)), (x0 + rnd.uniform(0, j), top - rnd.uniform(0, j))]
            if x0 < 0.001:
                c[0] = (0.0, c[0][1]); c[3] = (0.0, c[3][1])
            if x1 > 2.999:
                c[1] = (3.0, c[1][1]); c[2] = (3.0, c[2][1])
            if z < 0.001:
                c[0] = (c[0][0], 0.0); c[1] = (c[1][0], 0.0)
            if top > z1 - 0.001:
                c[2] = (c[2][0], z1); c[3] = (c[3][0], z1)
            ccx = sum(q[0] for q in c) / 4
            ccz = sum(q[1] for q in c) / 4
            pts = []
            for qx, qz in c:
                dx, dz = ccx - qx, ccz - qz
                L = math.hypot(dx, dz) or 1
                g = 0.012
                pts.append((qx + dx / L * g if 0.001 < qx < 2.999 else qx, qz + dz / L * g if 0.001 < qz < z1 - 0.001 else qz))
            k = rnd.randrange(4)
            q = pts[k]
            nxt, prv = pts[(k + 1) % 4], pts[k - 1]
            cut = rnd.uniform(0.1, 0.35)
            pts[k:k + 1] = [(q[0] + (prv[0] - q[0]) * cut, q[1] + (prv[1] - q[1]) * cut),
                            (q[0] + (nxt[0] - q[0]) * cut, q[1] + (nxt[1] - q[1]) * cut)]
            d = depth * rnd.uniform(0.6, 1.0) + (0.04 if rnd.random() < 0.12 else 0.0)
            slot = FL if rnd.random() < 0.2 else ST
            solid(p, slot, pts, -d / 2 + 0.01, d / 2 + rnd.uniform(0.0, 0.025), 0.03, 0.014, 0.07, chips=0.06, wonky=0.007)
        z += h
    return inside


def wall_rubble(p):
    rubble(p)
    box(p, TI, (1.5, 0, 2.95), (3.0, 0.3, 0.1), bevel=0.02, lump=0.005, chips=0.03)      # wall plate
    p.boxes.append((0, 3, -0.12, 0.12, 0, 3))


def plaster_blob(p, cx, cz, rx, rz, y_face=0.1):
    """A thick, soft-edged flake of lime plaster on each face (flattened ellipsoid, chipped by the detail pass)."""
    for sgn in (1, -1):
        ball(p, PL, (cx, sgn * (y_face - 0.012), cz), (rx, 0.04, rz), segs=22, lump=0.006, res=0.05, detail_slot="Plaster")


def wall_rubble_plastered(p):
    """Fieldstone below, lime plaster above with a scalloped broken lower edge: the plastered-stone mix."""
    rubble(p)
    for sgn in (1, -1):
        box(p, PL, (1.5, sgn * 0.0875, 2.4), (3.0, 0.045, 1.12), bevel=0.015, lump=0.008, res=0.07, chips=0.03)
    x = 0.0
    while x < 3.1:
        r = rnd.uniform(0.22, 0.36)
        plaster_blob(p, min(max(x, 0.1), 2.9), 1.78 + rnd.uniform(-0.08, 0.08), r, rnd.uniform(0.16, 0.26))
        x += r * 1.2
    for cx, cz in ((0.6, 1.5), (1.9, 1.45), (2.6, 1.55)):
        plaster_blob(p, cx, cz, rnd.uniform(0.1, 0.18), rnd.uniform(0.08, 0.14))
    box(p, TI, (1.5, 0, 2.95), (3.0, 0.3, 0.1), bevel=0.02, lump=0.005, chips=0.03)
    p.boxes.append((0, 3, -0.12, 0.12, 0, 3))


def wall_rubble_patched(p):
    """Rubble with big flaking patches of plaster and the stones showing through."""
    rubble(p)
    for cx, cz, rx, rz in ((0.7, 2.0, 0.65, 0.6), (2.1, 1.0, 0.7, 0.5), (2.5, 2.3, 0.4, 0.4), (1.2, 0.5, 0.45, 0.3), (1.3, 1.4, 0.3, 0.25)):
        plaster_blob(p, cx, cz, rx, rz)
        plaster_blob(p, cx + rx * 0.5, cz - rz * 0.4, rx * 0.5, rz * 0.5)
    box(p, TI, (1.5, 0, 2.95), (3.0, 0.3, 0.1), bevel=0.02, lump=0.005, chips=0.03)
    p.boxes.append((0, 3, -0.12, 0.12, 0, 3))


def wall_rubble_window(p):
    hole = (1.05, 1.95, 1.0, 1.75)
    rubble(p, hole, 0.75)
    pts, apex = pointed_arch(hole[0], hole[1], hole[3], 12)
    outer, _ = pointed_arch(hole[0] - 0.14, hole[1] + 0.14, hole[3] - 0.02, 12)
    for a, b, c, d in zip(outer, outer[1:], pts, pts[1:]):                        # dressed arch stones
        cx, cz = (a[0] + b[0] + c[0] + d[0]) / 4, (a[1] + b[1] + c[1] + d[1]) / 4
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        box(p, ST, (cx, 0, cz), (math.hypot(b[0] - a[0], b[1] - a[1]) - 0.012, 0.26, 0.17), rot=(0, -ang, 0),
            bevel=0.02, lump=0.004, chips=0.03)
    for x in (hole[0] - 0.07, hole[1] + 0.07):
        box(p, ST, (x, 0, (hole[2] + hole[3]) / 2), (0.14, 0.26, hole[3] - hole[2]), bevel=0.02, lump=0.005, chips=0.03)
    box(p, ST, (1.5, 0.04, hole[2] - 0.05), (1.3, 0.34, 0.1), bevel=0.025, lump=0.005, chips=0.03)       # deep sill
    window_fill(p, hole)
    p.boxes += [(0, 1.05, -0.12, 0.12, 0, 3), (1.95, 3, -0.12, 0.12, 0, 3), (1.05, 1.95, -0.12, 0.12, 0, 1.0), (1.05, 1.95, -0.12, 0.12, 2.5, 3)]


def wall_rubble_arch(p):
    """Wide round-headed arch of cut stone in a rubble wall, to open one room into the next."""
    hole = (0.5, 2.5, 0.0, 1.55)
    rubble(p, hole, 0.55)
    inner, apex = pointed_arch(hole[0], hole[1], hole[3], 18, 0.55)
    outer, _ = pointed_arch(hole[0] - 0.22, hole[1] + 0.22, hole[3] - 0.03, 18, 0.55)
    for a, b, c, d in zip(outer, outer[1:], inner, inner[1:]):
        cx, cz = (a[0] + b[0] + c[0] + d[0]) / 4, (a[1] + b[1] + c[1] + d[1]) / 4
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        box(p, ST, (cx, 0, cz), (math.hypot(b[0] - a[0], b[1] - a[1]) - 0.012, 0.3, 0.21), rot=(0, -ang, 0),
            bevel=0.025, lump=0.004, chips=0.03)
    for x in (hole[0] - 0.11, hole[1] + 0.11):
        z = 0.0
        while z < hole[3] - 0.05:
            h = rnd.choice((0.3, 0.38, 0.45))
            box(p, ST, (x, 0, z + h / 2), (0.22, 0.3, h - 0.012), bevel=0.025, lump=0.004, chips=0.03)
            z += h
    box(p, ST, (1.5, 0, 0.03), (2.1, 0.3, 0.06), bevel=0.02, lump=0.004, chips=0.03)
    p.boxes += [(0, 0.5, -0.12, 0.12, 0, 3), (2.5, 3, -0.12, 0.12, 0, 3), (0.5, 2.5, -0.12, 0.12, 2.4, 3)]


def floor_worn(p):
    """Old warped planks: uneven heights, gaps, split ends, nails, and grass pushing up through the gaps."""
    y = 0.0
    while y < 3.0 - 0.02:
        w = min(rnd.uniform(0.17, 0.28), 3.0 - y)
        if 3.0 - y - w < 0.12:
            w = 3.0 - y
        cut = rnd.uniform(0.9, 2.1) if rnd.random() < 0.7 else None
        segs = [(0.0, cut), (cut, 3.0)] if cut else [(0.0, 3.0)]
        for a, b in segs:
            h = rnd.uniform(-0.009, 0.004)
            box(p, TI, ((a + b) / 2, y + w / 2, -0.03 + h), (b - a - 0.012, w - 0.012, 0.06), bevel=0.012, lump=0.004,
                res=0.1, chips=0.03, wonky=0.0025, rot=(rnd.uniform(-0.012, 0.012), rnd.uniform(-0.006, 0.006), 0))
            for nx in (a + 0.12, b - 0.12):
                box(p, IR, (nx, y + w / 2 + rnd.uniform(-0.04, 0.04), 0.0 + h), (0.014, 0.014, 0.01), bevel=0.003, lump=0, res=0.1)
        y += w
        if rnd.random() < 0.6 and y < 2.95:
            for k in range(3):
                x = rnd.uniform(0.1, 2.9)
                for _ in range(5):
                    cyl(p, "Leaf", (x + rnd.uniform(-0.03, 0.03), y, 0.045), 0.004, rnd.uniform(0.07, 0.14), r2=0.001, segs=4,
                        rot=(rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), 0), bevel=0, lump=0)
    for x in (0.07, 0.8, 1.5, 2.2, 2.93):
        box(p, TI, (x, 1.5, -0.18), (0.13, 3.0, 0.24), bevel=0.02, lump=0.005, chips=0.03)
    p.boxes.append((0, 3, 0, 3, -0.3, 0))


def shield_wall(p):
    """Round shield hung on the wall; pivot at the wall face, centre."""
    cyl(p, TI, (0, 0.04, 0), 0.4, 0.05, segs=28, rot=(math.pi / 2, 0, 0), bevel=0.015, lump=0.004, res=0.05)
    ball(p, IR, (0, 0.09, 0), (0.09, 0.05, 0.09), segs=12, lump=0.003)
    cyl(p, IR, (0, 0.07, 0), 0.4, 0.02, segs=28, rot=(math.pi / 2, 0, 0), bevel=0.006, lump=0.001) if False else None
    for k in range(8):
        a = math.tau * k / 8
        box(p, IR, (0.2 * math.cos(a), 0.075, 0.2 * math.sin(a)), (0.2, 0.012, 0.03), rot=(0, -a, 0), bevel=0.004, lump=0)
    cyl(p, IR, (0, 0.075, 0), 0.4, 0.012, r2=0.395, segs=28, rot=(math.pi / 2, 0, 0), bevel=0.003, lump=0, caps=False)
    cyl(p, RG, (0, 0.065, 0), 0.31, 0.008, segs=28, rot=(math.pi / 2, 0, 0), bevel=0.002, lump=0.001)
    p.boxes.append((-0.41, 0.41, 0, 0.12, -0.41, 0.41))


def banner_hanging(p):
    """Long red banner on a rod; pivot at the wall face, top centre. Hangs 1.4 m."""
    box(p, TI, (0, 0.04, 0.0), (0.7, 0.04, 0.04), bevel=0.01, lump=0.002)
    for s in (-1, 1):
        ball(p, IR, (s * 0.36, 0.04, 0.0), (0.03, 0.03, 0.03), segs=8, lump=0)
    cloth(p, RG, (0, 0.06, -0.72), (0.62, 1.4), lambda u, v: 0.02 * math.sin(u * 14 + v * 2) * (0.4 + 0.6 * (0.5 - v)) + 0.03, 0.012, 0.05,
          rot=(math.pi / 2, 0, 0))
    cloth(p, CL, (0, 0.075, -0.8), (0.34, 0.9), lambda u, v: 0.012 * math.sin(u * 12 + v * 2) + 0.02, 0.008, 0.05, rot=(math.pi / 2, 0, 0))
    for i in range(7):
        cyl(p, CL, (-0.27 + i * 0.09, 0.06, -1.46), 0.012, 0.1, r2=0.006, segs=6, bevel=0, lump=0)
    p.boxes.append((-0.36, 0.36, 0, 0.12, -1.45, 0.03))


def onion_string(p):
    """A braid of onions and garlic hung to dry; pivot at the hanging point."""
    cyl(p, CL, (0, 0, -0.5), 0.012, 1.0, segs=6, bevel=0, lump=0)
    for i in range(9):
        z = -0.18 - i * 0.1
        a = i * 2.4
        ball(p, "Straw", (math.cos(a) * 0.05, math.sin(a) * 0.05, z), (0.055, 0.055, 0.06), segs=10, lump=0.006)
        cyl(p, "Leaf", (math.cos(a) * 0.04, math.sin(a) * 0.04, z + 0.08), 0.006, 0.08, r2=0.002, segs=5, bevel=0, lump=0)
    p.boxes.append((-0.12, 0.12, -0.12, 0.12, -1.0, 0.0))


def fruit_bowl(p):
    ball(p, CE, (0, 0, 0.1), (0.2, 0.2, 0.1), cut_z=0.05, segs=18, lump=0.002)
    cyl(p, CE, (0, 0, 0.02), 0.08, 0.04, r2=0.1, segs=14, bevel=0.005)
    for i in range(7):
        a = i * 0.9
        r = 0.09 if i else 0.0
        ball(p, "Fur" if i % 2 else "Straw", (r * math.cos(a), r * math.sin(a), 0.17 + (0.04 if i == 0 else 0.0)), (0.04, 0.04, 0.04), segs=10, lump=0.004)
    p.boxes.append((-0.21, 0.21, -0.21, 0.21, 0, 0.24))


def candle_cluster(p):
    for x, y, h in ((0, 0, 0.18), (0.07, 0.03, 0.1), (-0.06, 0.05, 0.13), (0.02, -0.07, 0.08)):
        cyl(p, CE, (x, y, h / 2), 0.022, h, segs=10, bevel=0.004, lump=0.004)
        ball(p, FI, (x, y, h + 0.02), (0.011, 0.011, 0.03), segs=8)
    ball(p, CE, (0, 0, 0.012), (0.14, 0.12, 0.012), segs=12, lump=0.006)
    p.boxes.append((-0.12, 0.12, -0.12, 0.12, 0, 0.25))


# ---------------------------------------------------------------- floors, ceilings, beams
def floor_plank(p, hole=None):
    n = 14
    w = 3.0 / n
    for i in range(n):
        y = w * (i + 0.5)
        if hole and hole[2] - 0.02 < y < hole[3] + 0.02:
            xs = [(hole[1], 3.0)]
            xs = [(0.0, hole[0]), (hole[1], 3.0)]
        else:
            xs = [(0.0, 3.0)]
        for a, b in xs:
            if b - a < 0.05:
                continue
            box(p, TI, ((a + b) / 2, y, -0.03 + rnd.uniform(-0.002, 0.002)), (b - a - 0.003, w - 0.006, 0.06),
                bevel=0.008, lump=0.0025, res=0.12, chips=0.01, wonky=0.0008)
    for x in (0.07, 0.8, 1.5, 2.2, 2.93):                                    # joists
        if hole and hole[0] < x < hole[1]:
            for a, b in ((0, hole[2]), (hole[3], 3.0)):
                box(p, TI, (x, (a + b) / 2, -0.18), (0.13, b - a, 0.24), bevel=0.02, lump=0.005, chips=0.03)
        else:
            box(p, TI, (x, 1.5, -0.18), (0.13, 3.0, 0.24), bevel=0.02, lump=0.005, chips=0.03)
    if hole:
        for y in (hole[2] + 0.06 if hole[2] > 0 else None, hole[3] - 0.06 if hole[3] < 3.0 else hole[3] - 0.06):
            if y is not None:
                box(p, TI, ((hole[0] + hole[1]) / 2 + 0.05, y, -0.18), (hole[1] - hole[0] - 0.1, 0.12, 0.26), bevel=0.02, lump=0.004)
        p.boxes += [(0, hole[0], 0, 3, -0.3, 0), (hole[1], 3, 0, 3, -0.3, 0), (hole[0], hole[1], 0, hole[2], -0.3, 0),
                    (hole[0], hole[1], hole[3], 3, -0.3, 0)]
    else:
        p.boxes.append((0, 3, 0, 3, -0.3, 0))


def floor_stairwell(p):
    floor_plank(p, hole=(0.0, 1.3, 0.0, 3.0)) if False else floor_plank(p, hole=(0.0, 1.3, 0.45, 3.0))


def floor_flagstone(p):
    N = 5
    xs = [0.0] + [3.0 * i / N + rnd.uniform(-0.12, 0.12) for i in range(1, N)] + [3.0]
    grid = [[(xs[i], xs[j]) for i in range(N + 1)] for j in range(N + 1)]
    for j in range(1, N):
        for i in range(1, N):
            grid[j][i] = (xs[i] + rnd.uniform(-0.12, 0.12), xs[j] + rnd.uniform(-0.12, 0.12))
    slab(p, ST, [(0, 0), (3, 0), (3, 3), (0, 3)], -0.28, -0.1, 0.0, 0.0, 0.3)
    for j in range(N):
        for i in range(N):
            c = [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]]
            cx = sum(q[0] for q in c) / 4
            cy = sum(q[1] for q in c) / 4
            pts = []
            for k, (x, y) in enumerate(c):
                dx, dy = cx - x, cy - y
                L = math.hypot(dx, dy)
                g = 0.012 if (0.001 < x < 2.999 or True) else 0.0
                # keep outer edges flush with the grid so neighbours butt without a visible gap
                nx = x + dx / L * g if 0.001 < x < 2.999 else x
                ny = y + dy / L * g if 0.001 < y < 2.999 else y
                pts.append((nx, ny))
            # a cut corner makes it read as a worked flag, not a tile
            q = pts[2]
            pts.insert(3, (q[0] + (pts[3][0] - q[0]) * 0.18, q[1] + (pts[3][1] - q[1]) * 0.18))
            pts[2] = (q[0] + (pts[1][0] - q[0]) * 0.18, q[1] + (pts[1][1] - q[1]) * 0.18)
            slab(p, FL, pts, -0.12 - rnd.uniform(0, 0.02), -0.004 + rnd.uniform(-0.006, 0.0), 0.014, 0.005, 0.1, chips=0.03)
    p.boxes.append((0, 3, 0, 3, -0.3, 0))


def rug_large(p):
    box(p, RG, (1.2, 0, 0.012), (2.4, 1.6, 0.024), bevel=0.01, lump=0.004, res=0.1) if False else None
    slab(p, RG, [(0, 0), (2.4, 0), (2.4, 1.6), (0, 1.6)], 0.0, 0.022, 0.008, 0.004, 0.08)
    slab(p, CL, [(0.14, 0.14), (2.26, 0.14), (2.26, 1.46), (0.14, 1.46)], 0.02, 0.028, 0.004, 0.002, 0.12)
    slab(p, RG, [(0.3, 0.3), (2.1, 0.3), (2.1, 1.3), (0.3, 1.3)], 0.026, 0.034, 0.004, 0.003, 0.1)
    for i in range(24):
        for y0, y1 in ((-0.07, 0.0), (1.6, 1.67)):
            x = 0.05 + i * 0.1
            slab(p, CL, [(x, y0), (x + 0.04, y0), (x + 0.04, y1), (x, y1)], 0.0, 0.012, 0.002, 0.0, 0.1)
    p.boxes.append((0, 2.4, 0, 1.6, 0, 0.04))


def ceiling_beams(p):
    """Underside at z = 0: oak boards over three heavy beams. Place at z = 3, 6, ..."""
    n = 14
    w = 3.0 / n
    for i in range(n):
        box(p, TI, (1.5, w * (i + 0.5), 0.03), (2.995, w - 0.006, 0.05), bevel=0.008, lump=0.0025, res=0.12, chips=0.01)
    for x, wd in ((0.05, 0.1), (1.5, 0.28), (2.95, 0.1)):
        box(p, TI, (x, 1.5, -0.12), (wd, 3.0, 0.26), bevel=0.025, lump=0.006, chips=0.04, wonky=0.002)
    for y in (0.0, 3.0):
        pass
    for k in (0.3, 1.2, 1.8, 2.7):                                          # chamfered braces at the middle beam
        beam(p, (1.36, -0.2 - 0.0), (1.1, 0.0), 0.08, 0.12, y=k, bevel=0.015) if False else None
    p.boxes.append((0, 3, 0, 3, -0.26, 0.06))


def truss_open(p):
    """King-post truss for an open hall: z = 0 is the top of the wall plate, spans x 0..3."""
    box(p, TI, (1.5, 0, 0.14), (3.0, 0.24, 0.28), bevel=0.03, lump=0.007, chips=0.04, wonky=0.003)
    box(p, TI, (1.5, 0, 0.9), (0.24, 0.24, 1.5), bevel=0.03, lump=0.006, chips=0.04)
    for s in (-1, 1):
        beam(p, (1.5 + s * 0.1, 0.6), (1.5 + s * 1.15, 0.28), 0.18, 0.22, bevel=0.025)
        beam(p, (1.5 + s * 0.08, 1.55), (1.5 + s * 1.42, 0.3), 0.17, 0.2, bevel=0.025)
    box(p, TI, (1.5, 0, 1.0), (1.3, 0.2, 0.14), bevel=0.025, lump=0.005, chips=0.03)
    for s in (-1, 1):
        box(p, ST, (1.5 + s * 1.37, 0, -0.06), (0.26, 0.3, 0.2), bevel=0.03, lump=0.006, chips=0.03)   # corbels
    p.boxes.append((0, 3, -0.12, 0.12, -0.1, 0.28))


def beam_tie(p):
    box(p, TI, (1.5, 0, 0.0), (3.0, 0.24, 0.26), bevel=0.03, lump=0.007, chips=0.05, wonky=0.003)
    for x in (0.4, 2.6):
        beam(p, (x, -0.13), (x + (0.28 if x < 1.5 else -0.28), -0.38), 0.14, 0.2, bevel=0.025)
    p.boxes.append((0, 3, -0.12, 0.12, -0.13, 0.13))


def post_3m(p):
    box(p, TI, (0, 0, 1.5), (0.24, 0.24, 3.0), bevel=0.04, lump=0.006, chips=0.05, wonky=0.003)
    box(p, ST, (0, 0, 0.1), (0.36, 0.36, 0.2), bevel=0.04, lump=0.008, chips=0.04)
    for s in (-1, 1):
        beam(p, (0.1 * s, 2.55), (0.45 * s, 2.95), 0.12, 0.16, bevel=0.02)
        beam(p, (0.1 * s, 2.55), (0.45 * s, 2.95), 0.12, 0.16, y=0, bevel=0.02) if False else None
    box(p, TI, (0, 0, 2.97), (0.4, 0.3, 0.12), bevel=0.025, lump=0.004)
    p.boxes.append((-0.18, 0.18, -0.18, 0.18, 0, 3))


# ---------------------------------------------------------------- vaulted timber ceiling and gallery (reference: great hall)
def vault_profile(n=12, span=3.0, ratio=0.78):
    return pointed_arch(0.0, span, 0.0, n, ratio)[0]


def vault_bay(p, span=3.0):
    """One 3 m bay of a pointed timber vault. Plates at z = 0 (x 0..3), ribs on the bay lines (y 0 and 3), boarded between,
    purlins and carved corbels. Place on top of walls at z = 3, then repeat along Y; use a Beam_Tie low across as collar."""
    pts = vault_profile(14 if span > 4 else 12, span)
    for yy, sgn in ((0.05, 1), (2.95, -1)):                                      # half-thickness ribs: two bays butt into one
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            beam(p, (xa, za), (xb, zb), 0.26 if span < 4 else 0.34, 0.1, y=yy, bevel=0.025, lump=0.005, chips=0.04)
    for i, ((xa, za), (xb, zb)) in enumerate(zip(pts, pts[1:])):
        ang = math.atan2(zb - za, xb - xa)
        L = math.hypot(xb - xa, zb - za)
        nx, nz = -math.sin(ang), math.cos(ang)
        inset = 0.13
        box(p, TI, ((xa + xb) / 2 + nx * 0.055, 1.5, (za + zb) / 2 + nz * 0.055), (L + 0.03, 3.0, 0.03), rot=(0, -ang, 0), bevel=0.003, lump=0.0, res=0.3)
        for k in range(14):
            y = 3.0 * (k + 0.5) / 14
            box(p, TI, ((xa + xb) / 2 + nx * -inset * -0.0, y, (za + zb) / 2 + 0.0), (L + 0.03, 3.0 / 14 - 0.008, 0.04), rot=(0, -ang, 0),
                bevel=0.008, lump=0.003, res=0.1, chips=0.015) if False else \
                box(p, TI, ((xa + xb) / 2 + nx * 0.02, y, (za + zb) / 2 + nz * 0.02), (L + 0.03, 3.0 / 14 - 0.008, 0.04), rot=(0, -ang, 0),
                    bevel=0.008, lump=0.003, res=0.1, chips=0.015)
    sd = 0
    for yy, face in ((0.05, 1), (2.95, -1)):                                    # carved faces, the ones seen from inside the bay
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            L = math.hypot(xb - xa, zb - za)
            if L < 0.2:
                continue
            ex = Vector(((xb - xa) / L, 0, (zb - za) / L))
            ey = Vector((-(zb - za) / L, 0, (xb - xa) / L))
            depth_w = 0.26 if span < 4 else 0.34
            carve_on(p, "plait" if sd % 2 == 0 else "scroll", Vector(((xa + xb) / 2, yy + face * 0.05, (za + zb) / 2)), ex, ey,
                     Vector((0, face, 0)), L - 0.03, depth_w - 0.05, seed=sd % 4 + 1, depth=0.8)
            sd += 1
    for yy in (1.0, 2.0):                                                       # intermediate rafters, proud of the boards
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            beam(p, (xa, za), (xb, zb), 0.15 if span < 4 else 0.2, 0.09, y=yy, bevel=0.02, lump=0.004, chips=0.03)
    for yy in (0.05, 2.95):                                                     # collar beam and king struts tie the ribs
        xm = span / 2
        zc = pts[len(pts) // 2 - 3][1]
        xc0 = pts[3][0]
        box(p, TI, (xm, yy, zc), (span - 2 * xc0, 0.1, 0.22), bevel=0.025, lump=0.005, chips=0.04)
    for j in (3, 6, 9):                                                         # purlins along Y
        for mirror in (0,):
            xa, za = pts[j]
            box(p, TI, (xa, 1.5, za - 0.08), (0.12, 3.0, 0.14), bevel=0.02, lump=0.004, chips=0.03)
    for xx, sx in ((0.0, 1), (span, -1)):                                        # carved corbel under each rib foot
        for yy in (0.05, 2.95):
            box(p, TI, (xx + sx * 0.13, yy, -0.28), (0.3, 0.12, 0.5), bevel=0.03, lump=0.008, chips=0.05)
            beam(p, (xx + sx * 0.0, -0.05), (xx + sx * 0.3, -0.5), 0.12, 0.12, y=yy)
            ball(p, TI, (xx + sx * 0.28, yy, -0.52), (0.07, 0.06, 0.07), segs=10, lump=0.004)
            carve_on(p, "scroll", Vector((xx + sx * 0.13, yy + (0.06 if yy < 1 else -0.06), -0.28)), Vector((1, 0, 0)), Vector((0, 0, 1)),
                     Vector((0, 1 if yy < 1 else -1, 0)), 0.26, 0.44, seed=3, depth=0.7)
    p.boxes.append((0, span, 0, 3, 0, 0.7 * span))


def vault_bay_6m(p):
    vault_bay(p, 6.0)


def balcony(p, corner=False):
    """Gallery along a wall: deck 1.2 m deep projecting +Y from the wall face, top of deck at z = 0,
    carved arcaded balustrade, corbelled from below. 3 m along X."""
    D = 1.2
    for k in range(10):
        x = 3.0 * (k + 0.5) / 10
        box(p, TI, (x, D / 2, -0.03), (0.3 - 0.008, D, 0.06), bevel=0.008, lump=0.003, res=0.1, chips=0.02)
    for x in (0.1, 1.0, 2.0, 2.9):
        box(p, TI, (x, D / 2 - 0.05, -0.2), (0.13, D + 0.1, 0.2), bevel=0.02, lump=0.005, chips=0.03)
    box(p, TI, (1.5, D, -0.16), (3.0, 0.16, 0.28), bevel=0.025, lump=0.005, chips=0.04)           # fascia
    carve_on(p, "plait", Vector((1.5, D + 0.08, -0.16)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)), 2.9, 0.22, seed=2, depth=0.8)
    for x in (0.4, 1.5, 2.6):                                                                    # carved brackets
        beam(p, (x, -0.28), (x, -0.9), 0.16, 0.2, y=D - 0.05, bevel=0.02)
        beam(p, (x, -0.28), (x, -0.9), 0.0001, 0.0001, y=0) if False else None
        beam(p, (x, -0.9), (x, -0.3), 0.01, 0.01) if False else None
        box(p, TI, (x, D - 0.08, -0.45), (0.14, 0.4, 0.14), rot=(0.9, 0, 0), bevel=0.02, lump=0.004, chips=0.03)
        ball(p, TI, (x, D - 0.02, -0.82), (0.08, 0.08, 0.1), segs=10, lump=0.005)
    # arcaded balustrade 1.0 m high, with turned posts and pointed-arch panels
    for x in [0.08] + [3.0 * i / 6 for i in range(1, 6)] + [2.92]:
        box(p, TI, (x, D - 0.1, 0.52), (0.1, 0.1, 1.0), bevel=0.02, lump=0.004, chips=0.02)
        ball(p, TI, (x, D - 0.1, 1.04), (0.06, 0.06, 0.05), segs=10, lump=0.004)
    for i in range(6):
        x0, x1 = 3.0 * i / 6 + 0.07, 3.0 * (i + 1) / 6 - 0.07
        pts, apex = pointed_arch(x0, x1, 0.62, 8, 0.7)
        for a, b in zip(pts, pts[1:]):
            beam(p, (a[0], a[1]), (b[0], b[1]), 0.05, 0.06, y=D - 0.1, bevel=0.01, lump=0.002, chips=0.01)
        for x in (x0, (x0 + x1) / 2, x1):
            box(p, TI, (x, D - 0.1, 0.34), (0.04, 0.05, 0.56), bevel=0.01, lump=0.002)
        box(p, TI, ((x0 + x1) / 2, D - 0.1, 0.08), (x1 - x0, 0.07, 0.12), bevel=0.015, lump=0.003)
        box(p, TI, ((x0 + x1) / 2, D - 0.11, 0.38), (x1 - x0 - 0.05, 0.02, 0.5), bevel=0.004, lump=0.001, res=0.1)   # panel behind the arch
        carve_on(p, "scroll", Vector(((x0 + x1) / 2, D - 0.095, 0.4)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)),
                 x1 - x0 - 0.08, 0.4, seed=i % 3 + 1, depth=0.7)
        ball(p, TI, ((x0 + x1) / 2, D - 0.1, 0.84), (0.03, 0.03, 0.03), segs=8, lump=0.002)
    box(p, TI, (1.5, D - 0.1, 1.07), (3.0, 0.16, 0.07), bevel=0.025, lump=0.004, chips=0.02)       # handrail
    p.boxes += [(0, 3, 0, D, -0.3, 0), (0, 3, D - 0.18, D, 0, 1.08)]


def balcony_corner(p):
    """Inside corner of a gallery (turns from X to Y): 1.2 x 1.2 deck, pivot at the corner of the walls."""
    D = 1.2
    for k in range(4):
        x = D * (k + 0.5) / 4
        box(p, TI, (x, D / 2, -0.03), (D / 4 - 0.008, D, 0.06), bevel=0.008, lump=0.003, res=0.1, chips=0.02)
    for x in (0.1, 1.1):
        box(p, TI, (x, D / 2, -0.2), (0.13, D, 0.2), bevel=0.02, lump=0.005, chips=0.03)
    box(p, TI, (D - 0.1, D - 0.1, 0.52), (0.14, 0.14, 1.0), bevel=0.03, lump=0.005, chips=0.03)
    ball(p, TI, (D - 0.1, D - 0.1, 1.08), (0.09, 0.09, 0.08), segs=12, lump=0.004)
    for side in (0, 1):
        pass
    box(p, TI, (D / 2, D - 0.1, 1.07), (D, 0.1, 0.07), bevel=0.02, lump=0.004)
    box(p, TI, (D - 0.1, D / 2, 1.07), (0.1, D, 0.07), bevel=0.02, lump=0.004)
    for t in (0.2, 0.5, 0.8):
        cyl(p, TI, (t * D, D - 0.1, 0.5), 0.022, 0.95, segs=10, bevel=0.004, lump=0.001)
        cyl(p, TI, (D - 0.1, t * D, 0.5), 0.022, 0.95, segs=10, bevel=0.004, lump=0.001)
    p.boxes.append((0, D, 0, D, -0.3, 0))


def chandelier_grand(p):
    """A big tiered iron-and-brass chandelier with 2 x 12 candles; pivot at the hanging point, drops 1.6 m."""
    cyl(p, IR, (0, 0, -0.55), 0.012, 1.1, segs=6, bevel=0, lump=0)
    for z, r, n in ((-1.1, 0.5, 12), (-1.38, 0.34, 8)):
        cyl(p, IR, (0, 0, z), r, 0.03, segs=32, bevel=0.006, caps=False)
        for i in range(n):
            a = math.tau * i / n
            x, y = r * math.cos(a), r * math.sin(a)
            ball(p, IR, (x, y, z + 0.0), (0.03, 0.03, 0.03), segs=8, lump=0)
            cyl(p, IR, (x, y, z + 0.03), 0.032, 0.02, segs=10, bevel=0.004)
            cyl(p, CE, (x, y, z + 0.12), 0.021, 0.2, segs=10, bevel=0.004, lump=0.003)
            ball(p, FI, (x, y, z + 0.24), (0.011, 0.011, 0.03), segs=8)
        for i in range(n // 2):
            a = math.tau * i / (n // 2)
            box(p, IR, (r * math.cos(a) / 2, r * math.sin(a) / 2, z - 0.01), (r, 0.018, 0.018), rot=(0, 0, a), bevel=0.004, lump=0)
    ball(p, IR, (0, 0, -1.1), (0.08, 0.08, 0.08), segs=10, lump=0)
    ball(p, IR, (0, 0, -1.58), (0.06, 0.06, 0.1), segs=10, lump=0)
    p.boxes.append((-0.55, 0.55, -0.55, 0.55, -1.7, -0.9))


# ---------------------------------------------------------------- open timber roof trusses (great hall), tracery, piers
def arch_brace_pts(x0, z0, x1, z1, n=6):
    return [(x0 + (x1 - x0) * t, z0 + (z1 - z0) * (1 - (1 - t) ** 2)) for t in [i / n for i in range(n + 1)]]


def truss_bay(p, span=6.0, rise=None):
    """One 3 m bay of an open timber roof, steep pitch: plates at z = 0 on x = 0 and x = span, ridge at the middle.
    Principal rafters with carved faces on both bay lines, common rafters, ridge, purlins, a collar tied by arched braces
    that spring from carved stone corbels, king strut with a turned pendant, and boarding above."""
    H = rise or span * 0.6
    xm = span / 2
    for side in (0, 1):
        sgn = 1 if side == 0 else -1
        x0 = 0.0 if side == 0 else span
        a, b = (x0, 0.0), (xm, H)
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, nz = -uz * sgn, ux * sgn          # up and outward
        for yy, face in ((0.05, 1), (2.95, -1)):                                  # principal rafters
            beam(p, a, b, 0.3 if span > 4 else 0.22, 0.1, y=yy, bevel=0.025, lump=0.005, chips=0.04)
            nseg = max(4, int(L / 0.55))
            for k in range(nseg):
                t0, t1 = k / nseg, (k + 1) / nseg
                pa = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
                pb = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
                carve_on(p, "plait" if k % 2 == 0 else "scroll", Vector(((pa[0] + pb[0]) / 2, yy + face * 0.05, (pa[1] + pb[1]) / 2)),
                         Vector((ux * sgn, 0, uz * sgn)), Vector((-uz, 0, ux)) * (1 if sgn > 0 else -1), Vector((0, face, 0)),
                         L / nseg - 0.03, (0.3 if span > 4 else 0.22) - 0.06, seed=(k + side) % 4 + 1, depth=0.8)
        for yy in (0.75, 1.5, 2.25):                                              # common rafters
            beam(p, a, b, 0.13, 0.1, y=yy, bevel=0.02, lump=0.004, chips=0.03)
        for f in (0.33, 0.66):                                                    # purlins
            px, pz = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
            box(p, TI, (px + nx * 0.1, 1.5, pz + nz * 0.1), (0.15, 3.0, 0.15), rot=(0, -math.atan2(uz, ux) * sgn if False else 0, 0),
                bevel=0.02, lump=0.004, chips=0.03)
        for k in range(14):                                                       # boarding over the rafters
            y = 3.0 * (k + 0.5) / 14
            box(p, TI, ((a[0] + b[0]) / 2 + nx * 0.13, y, (a[1] + b[1]) / 2 + nz * 0.13), (L + 0.1, 3.0 / 14 - 0.002, 0.035),
                rot=(0, -math.atan2(uz, ux) if side == 0 else math.atan2(uz, -ux) * -1 if False else (-math.atan2(uz, ux) if side == 0 else math.atan2(uz, -ux)), 0),
                bevel=0.006, lump=0.003, res=0.1, chips=0.015)
        # wall plate and carved stone corbel
        box(p, TI, (x0 + sgn * 0.12, 1.5, 0.04), (0.28, 3.0, 0.16), bevel=0.025, lump=0.005, chips=0.03)
        for yy in (0.05, 2.95):
            box(p, ST, (x0 + sgn * 0.16, yy, -0.3), (0.36, 0.2, 0.5), bevel=0.04, lump=0.008, chips=0.05)
            carve_on(p, "scroll", Vector((x0 + sgn * 0.16, yy + (0.1 if yy < 1 else -0.1), -0.3)), Vector((1, 0, 0)), Vector((0, 0, 1)),
                     Vector((0, 1 if yy < 1 else -1, 0)), 0.3, 0.44, seed=2, depth=0.6, slot=ST)
            zc = H * 0.58
            xc = xm - sgn * (xm * 0.0) + (-sgn) * (xm * 0.0)
            col_x = (x0 + sgn * (xm * 0.58))
            for (qa, qb) in zip(arch_brace_pts(x0 + sgn * 0.2, -0.05, col_x, zc - 0.1), arch_brace_pts(x0 + sgn * 0.2, -0.05, col_x, zc - 0.1)[1:]):
                beam(p, qa, qb, 0.2, 0.1, y=yy, bevel=0.025, lump=0.005, chips=0.04)
                cx, cz = (qa[0] + qb[0]) / 2, (qa[1] + qb[1]) / 2
                d = (qb[0] - qa[0], qb[1] - qa[1])
                dl = math.hypot(*d)
                carve_on(p, "plait", Vector((cx, yy + (0.05 if yy < 1 else -0.05), cz)), Vector((d[0] / dl, 0, d[1] / dl)),
                         Vector((-d[1] / dl, 0, d[0] / dl)), Vector((0, 1 if yy < 1 else -1, 0)), dl - 0.02, 0.15, seed=1, depth=0.7)
    for yy in (0.05, 2.95):                                                       # collar, king strut, pendant
        zc = H * 0.58
        cx0 = xm * 0.42
        box(p, TI, (xm, yy, zc), (span - 2 * cx0 + 0.1, 0.1, 0.24), bevel=0.025, lump=0.005, chips=0.04)
        carve_on(p, "plait", Vector((xm, yy + (0.05 if yy < 1 else -0.05), zc)), Vector((1, 0, 0)), Vector((0, 0, 1)),
                 Vector((0, 1 if yy < 1 else -1, 0)), span - 2 * cx0 - 0.1, 0.16, seed=3, depth=0.8)
        box(p, TI, (xm, yy, (zc + H) / 2 - 0.1), (0.15, 0.1, H - zc - 0.2), bevel=0.025, lump=0.004, chips=0.03)
        cyl(p, TI, (xm, yy, zc - 0.22), 0.06, 0.2, r2=0.035, segs=12, bevel=0.01, lump=0.004)
        ball(p, TI, (xm, yy, zc - 0.36), (0.055, 0.055, 0.075), segs=10, lump=0.004)
    box(p, TI, (xm, 1.5, H - 0.04), (0.22, 3.0, 0.22), bevel=0.03, lump=0.006, chips=0.04)    # ridge
    p.boxes.append((0, span, 0, 3, 0, H))


def truss_6m(p):
    truss_bay(p, 6.0)


def truss_3m(p):
    truss_bay(p, 3.0, 1.9)


def string_course(p):
    """Moulded stone string course with dentils, 3 m along X, projects +Y and -Y by 0.12 about the wall; z = 0 is its base."""
    for k, (z, w, d) in enumerate(((0.04, 0.34, 0.12), (0.1, 0.38, 0.17), (0.17, 0.42, 0.22), (0.25, 0.45, 0.27))):
        box(p, ST, (1.5, 0, z), (3.0, w + 0.0, 0.07), bevel=0.02, lump=0.004, chips=0.03) if False else \
            box(p, ST, (1.5, 0, z), (3.0, 0.24 + (k * 0.06), 0.07), bevel=0.02, lump=0.004, chips=0.03)
    for i in range(30):
        x = 0.05 + i * 0.1
        for sgn in (1, -1):
            box(p, ST, (x, sgn * 0.17, 0.02), (0.06, 0.05, 0.06), bevel=0.01, lump=0.002, chips=0.01)
    carve_on(p, "plait", Vector((1.5, 0.19, 0.27)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)), 2.9, 0.09, seed=2, depth=0.6, slot=ST)
    carve_on(p, "plait", Vector((1.5, -0.19, 0.27)), Vector((-1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)), 2.9, 0.09, seed=3, depth=0.6, slot=ST)
    p.boxes.append((0, 3, -0.17, 0.17, 0, 0.3))


def pier_stone(p):
    """Square dressed-stone pier, 0.55 m, 3 m tall, stepped base and a carved capital. Pivot at floor centre."""
    for k, (z, w) in enumerate(((0.06, 0.74), (0.18, 0.66), (0.28, 0.6))):
        box(p, ST, (0, 0, z), (w, w, 0.12), bevel=0.025, lump=0.005, chips=0.04)
    z = 0.34
    while z < 2.55:
        h = rnd.choice((0.3, 0.36, 0.42))
        box(p, ST, (0, 0, z + h / 2), (0.54 + rnd.uniform(-0.01, 0.01), 0.54, h - 0.01), bevel=0.025, lump=0.006, chips=0.05, wonky=0.003)
        z += h
    zc = z + 0.02
    for k, (dz, w) in enumerate(((0.06, 0.62), (0.18, 0.72), (0.3, 0.82))):
        box(p, ST, (0, 0, zc + dz), (w, w, 0.12), bevel=0.03, lump=0.006, chips=0.04)
    for ex, n in (((1, 0, 0), (0, 1, 0)), ((1, 0, 0), (0, -1, 0)), ((0, 1, 0), (1, 0, 0)), ((0, 1, 0), (-1, 0, 0))):
        nn = Vector(n)
        carve_on(p, "scroll", nn * 0.28 + Vector((0, 0, zc + 0.1)), Vector(ex), Vector((0, 0, 1)), nn, 0.5, 0.15, seed=1, depth=0.7, slot=ST)
    p.boxes.append((-0.4, 0.4, -0.4, 0.4, 0, zc + 0.4))


def wall_rubble_window_tall(p):
    """Tall two-light traceried window in a rubble wall: stone mullion, two lancets, a ring of tracery, glass behind."""
    hole = (0.75, 2.25, 0.7, 1.75)
    rubble(p, hole, 0.7)
    xm = 1.5
    pts, apex = pointed_arch(hole[0], hole[1], hole[3], 14, 0.7)
    outer, _ = pointed_arch(hole[0] - 0.16, hole[1] + 0.16, hole[3] - 0.02, 14, 0.7)
    for a, b, c, d in zip(outer, outer[1:], pts, pts[1:]):
        cx, cz = (a[0] + b[0] + c[0] + d[0]) / 4, (a[1] + b[1] + c[1] + d[1]) / 4
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        box(p, ST, (cx, 0, cz), (math.hypot(b[0] - a[0], b[1] - a[1]) - 0.012, 0.28, 0.19), rot=(0, -ang, 0), bevel=0.02, lump=0.004, chips=0.03)
    for x in (hole[0] - 0.08, hole[1] + 0.08):
        z = hole[2]
        while z < hole[3] - 0.05:
            h = rnd.choice((0.3, 0.38, 0.45))
            box(p, ST, (x, 0, z + h / 2), (0.17, 0.28, h - 0.012), bevel=0.02, lump=0.004, chips=0.03)
            z += h
    box(p, ST, (xm, 0.04, hole[2] - 0.05), (1.7, 0.36, 0.1), bevel=0.025, lump=0.005, chips=0.03)
    box(p, ST, (xm, 0, (hole[2] + 2.3) / 2), (0.12, 0.2, 2.3 - hole[2]), bevel=0.02, lump=0.003, chips=0.02)   # mullion
    for x0, x1 in ((hole[0] + 0.06, xm - 0.06), (xm + 0.06, hole[1] - 0.06)):
        lp, _ = pointed_arch(x0, x1, 1.75, 8, 0.8)
        for a, b in zip(lp, lp[1:]):
            beam(p, a, b, 0.075, 0.18, slot=ST, bevel=0.015, lump=0.002, chips=0.02)
    cz = 2.42
    for i in range(14):                                                           # oculus ring
        ang = math.tau * i / 14
        box(p, ST, (xm + 0.27 * math.cos(ang), 0, cz + 0.27 * math.sin(ang)), (0.17, 0.18, 0.06), rot=(0, -ang - math.pi / 2, 0),
            bevel=0.012, lump=0.002, chips=0.01)
    for k in range(4):
        ang = math.pi * k / 4
        box(p, ST, (xm, 0, cz), (0.5, 0.14, 0.04), rot=(0, ang, 0), bevel=0.008, lump=0.001)
    pts2, _ = pointed_arch(hole[0], hole[1], hole[3], 14, 0.7)
    outline = [(hole[0], hole[2]), (hole[1], hole[2]), (hole[1], hole[3])] + pts2[::-1][1:-1] + [(hole[0], hole[3])]
    solid(p, GL, outline, -0.01, 0.01, 0.0, 0.0, 0.25)
    p.boxes += [(0, 0.75, -0.12, 0.12, 0, 3), (2.25, 3, -0.12, 0.12, 0, 3), (0.75, 2.25, -0.12, 0.12, 0, 0.7), (0.75, 2.25, -0.12, 0.12, 2.75, 3)]


# ---------------------------------------------------------------- unique staircases, multi-level pieces, castle
def tread(p, x, y, z, w, d, slot=TI, thick=0.06):
    box(p, slot, (x, y, z - thick / 2), (w, d, thick), bevel=0.012, lump=0.003, res=0.1, chips=0.02)


def stair_l_turn(p):
    """Timber stair with a quarter landing: flight 1 up +Y (x 0..1.2), landing at the corner, flight 2 up +X to x = 3. Climbs 3 m."""
    rise = 0.1875
    for i in range(8):                                   # flight 1, tops at 0.1875 .. 1.5 (the 8th riser lands on the landing)
        y = 0.26 * i
        z = rise * (i + 1)
        tread(p, 0.6, y + 0.15, z, 1.14, 0.3)
        box(p, TI, (0.6, y + 0.02, z - rise / 2 - 0.03), (1.12, 0.035, rise), bevel=0.008, lump=0.002, res=0.12)
    for i in range(8):                                   # flight 2 along +X
        x = 1.2 + 0.225 * i
        z = 1.5 + rise * (i + 1)
        tread(p, x + 0.14, 2.4, z, 0.3, 1.14)
        box(p, TI, (x + 0.02, 2.4, z - rise / 2 - 0.03), (0.035, 1.12, rise), bevel=0.008, lump=0.002, res=0.12)
    for k in range(6):                                   # landing deck
        box(p, TI, (0.6, 2.1 + 0.2 * k - 0.1 + 0.0, 1.47), (1.2, 0.195, 0.06), bevel=0.008, lump=0.002, res=0.12) if False else \
            box(p, TI, (0.6, 1.85 + 0.2 * k, 1.47), (1.2, 0.195, 0.06), bevel=0.008, lump=0.002, res=0.12)
    for x, y in ((0.05, 1.9), (1.15, 1.9), (0.05, 2.95), (1.15, 2.95)):                 # landing posts
        box(p, TI, (x, y, 0.7), (0.12, 0.12, 1.4), bevel=0.02, lump=0.004, chips=0.03)
    solid_yz(p, TI, [(-0.05, 0.0), (1.9, 1.5), (1.9, 1.78), (-0.05, 0.3)], 0.0, 0.1, 0.015, 0.004, 0.1)      # carriages
    solid_yz(p, TI, [(-0.05, 0.0), (1.9, 1.5), (1.9, 1.78), (-0.05, 0.3)], 1.1, 1.2, 0.015, 0.004, 0.1)
    for i in range(0, 8, 2):                                                                               # balusters, outer side
        box(p, TI, (1.17, 0.26 * i + 0.15, 0.1875 * (i + 1) + 0.5), (0.05, 0.05, 0.95), bevel=0.012, lump=0.002, res=0.1)
    ang = math.atan2(1.5, 2.08)
    box(p, TI, (1.17, 1.0, 1.1 + 0.45), (0.07, math.hypot(2.08, 1.5) + 0.1, 0.07), rot=(ang, 0, 0), bevel=0.02, lump=0.003, res=0.1)
    box(p, TI, (2.1, 2.95, 2.3), (1.9, 0.07, 0.07), rot=(0, -math.atan2(1.5, 1.8), 0), bevel=0.02, lump=0.003, res=0.1)
    box(p, TI, (1.17, 1.95, 1.95), (0.1, 0.1, 1.0), bevel=0.02, lump=0.004)
    p.hulls += [[(0, 0, 0), (1.2, 0, 0), (1.2, 1.9, 1.5), (0, 1.9, 1.5), (0, 1.9, 0), (1.2, 1.9, 0)],
                [(1.2, 1.8, 0), (3, 1.8, 0), (3, 3, 0), (1.2, 3, 0), (3, 1.8, 3.0), (3, 3, 3.0), (1.2, 1.8, 1.5), (1.2, 3, 1.5)]]


def stair_spiral_stone(p):
    """Castle newel stair: 16 solid stone steps, 3 m climb, stone newel, iron rail. Pivot at the middle of the newel; step 1 starts at +X."""
    n = 16
    ro, ri = 1.28, 0.2
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n + 0.04
        zt = 0.1875 * (i + 1)
        pts = []
        for r, a in ((ri, a0), (ro, a0), (ro, a1), (ri, a1)):
            pts.append((r * math.cos(a), r * math.sin(a)))
        ang = (a0 + a1) / 2
        mid = [(0.55 * math.cos(a), 0.55 * math.sin(a)) for a in (a0, (a0 + a1) / 2, a1)]
        outer = [(ro * math.cos(a), ro * math.sin(a)) for a in (a1, (a0 + a1) / 2, a0)]
        poly = [(ri * math.cos(a0), ri * math.sin(a0))] + [(ro * math.cos(a0), ro * math.sin(a0))] + outer[1:2] + [(ro * math.cos(a1), ro * math.sin(a1)), (ri * math.cos(a1), ri * math.sin(a1))]
        slab(p, ST, poly, zt - 0.34, zt, 0.025, 0.006, 0.08, chips=0.05)
    cyl(p, ST, (0, 0, 1.7), ri + 0.02, 3.4, segs=18, bevel=0.02, lump=0.006, res=0.08)
    for i in range(0, n, 1):                                                        # iron rail posts and rail on the open edge
        a = math.tau * (i + 0.5) / n
        z = 0.1875 * (i + 1)
        box(p, IR, (1.2 * math.cos(a), 1.2 * math.sin(a), z + 0.45), (0.03, 0.03, 0.9), bevel=0.006, lump=0.001, res=0.15)
        a2 = math.tau * (i + 1.5) / n
        z2 = z + 0.1875
        x1, y1, x2, y2 = 1.2 * math.cos(a), 1.2 * math.sin(a), 1.2 * math.cos(a2), 1.2 * math.sin(a2)
        L = math.hypot(x2 - x1, y2 - y1)
        box(p, IR, ((x1 + x2) / 2, (y1 + y2) / 2, (z + z2) / 2 + 0.88), (L + 0.02, 0.03, 0.03), rot=(0, -math.atan2(z2 - z, L), math.atan2(y2 - y1, x2 - x1) * 0 + 0), bevel=0.006, lump=0.0) if False else None
    p.boxes.append((-1.3, 1.3, -1.3, 1.3, 0, 3.0))


def stair_grand(p):
    """Grand hall stair: 2.4 m wide, 16 steps over 3 m, carved side strings, turned newels with finials, arcaded balustrades both sides.
    x 0.3..2.7, rising along +Y."""
    n = 16
    run, rise = 3.0 / n, 3.0 / n
    for i in range(n):
        tread(p, 1.5, run * i + run / 2 + 0.02, rise * (i + 1), 2.36, run + 0.06, thick=0.07)
        box(p, TI, (1.5, run * i + 0.02, rise * i + rise / 2 - 0.02), (2.34, 0.04, rise), bevel=0.008, lump=0.002, res=0.12)
    ang = math.atan2(3.0, 3.0)
    L = math.hypot(3.0, 3.0)
    for xs in (0.28, 2.72):
        solid_yz(p, TI, [(-0.05, 0.0), (3.1, 3.0), (3.1, 3.4), (-0.05, 0.4)], xs - 0.07, xs + 0.07, 0.02, 0.004, 0.08)
        face = -1 if xs < 1.5 else 1
        carve_on(p, "plait", Vector((xs + face * 0.07, 1.5, 1.5 + 0.2)), Vector((0, 1, 1)) / 1.0, Vector((0, -1, 1)), Vector((face, 0, 0)), L - 0.5, 0.2, seed=2, depth=0.7)
        for i in range(0, n, 1):
            y = run * i + run / 2
            cyl(p, TI, (xs, y, rise * (i + 1) + 0.46), 0.022, 0.84, segs=10, bevel=0.004, lump=0.001)
        box(p, TI, (xs, 1.5, 1.5 + 0.95 + 0.0), (0.09, L + 0.2, 0.08), rot=(ang, 0, 0), bevel=0.025, lump=0.004, res=0.1)
        for yy, zz in ((0.12, 0.0), (3.0, 3.0)):
            box(p, TI, (xs, yy, zz + 0.55), (0.16, 0.16, 1.1), bevel=0.03, lump=0.005, chips=0.04)
            ball(p, TI, (xs, yy, zz + 1.18), (0.1, 0.1, 0.12), segs=12, lump=0.004)
    p.hulls.append([(0.3, 0, 0), (2.7, 0, 0), (2.7, 3.0, 3.0), (0.3, 3.0, 3.0), (0.3, 3.0, 0), (2.7, 3.0, 0)])


def stair_castle(p):
    """Solid stone stair, 1.4 m wide, 3 m climb over 3 m, with a low parapet and moulded coping on one side; no railing (castle)."""
    n = 16
    run, rise = 3.0 / n, 3.0 / n
    for i in range(n):
        box(p, ST, (0.7, run * i + run / 2, rise * i + rise / 2 - 0.0), (1.4, run - 0.012, rise * (i + 1) - 0.0 if False else rise - 0.012 + rise * i * 0.0),
            bevel=0.02, lump=0.005, chips=0.04, res=0.08) if False else \
            box(p, ST, (0.7, run * i + run / 2, (rise * (i + 1)) / 2), (1.4, run - 0.012, rise * (i + 1) - 0.012), bevel=0.02, lump=0.005, chips=0.045, res=0.08)
    for i in range(0, n):
        box(p, ST, (1.5, run * i + run / 2, rise * (i + 1) / 2 + 0.3), (0.2, run - 0.012, rise * (i + 1) + 0.6), bevel=0.02, lump=0.005, chips=0.04, res=0.08)
    solid_yz(p, ST, [(-0.02, 0.62), (3.06, 3.64), (3.06, 3.72), (-0.02, 0.7)], 1.38, 1.62, 0.02, 0.004, 0.08)
    p.hulls.append([(0, 0, 0), (1.6, 0, 0), (1.6, 3.0, 3.0), (0, 3.0, 3.0), (0, 3.0, 0), (1.6, 3.0, 0)])


def floor_opening_grand(p):
    floor_plank(p, hole=(0.3, 2.7, 0.2, 3.0))
    for x in (0.3, 2.7):
        box(p, TI, (x, 1.6, -0.16), (0.1, 2.8, 0.22), bevel=0.02, lump=0.004)


def floor_opening_l(p):
    """Upper floor over Stair_L_Turn: open above the second flight."""
    floor_plank(p, hole=(1.4, 3.0, 1.8, 3.0))


def floor_spiral_opening(p):
    """Floor with a round 2.7 m hole for Stair_Spiral_Stone (centre at 1.5, 1.5) ringed by an iron rail."""
    R = 1.35
    n = 14
    w = 3.0 / n
    for i in range(n):
        y = w * (i + 0.5)
        d = abs(y - 1.5)
        segs = [(0.0, 3.0)]
        if d < R:
            c = math.sqrt(R * R - d * d)
            segs = [(0.0, 1.5 - c), (1.5 + c, 3.0)]
        for a, b in segs:
            if b - a > 0.05:
                box(p, TI, ((a + b) / 2, y, -0.03), (b - a - 0.003, w - 0.006, 0.06), bevel=0.008, lump=0.0025, res=0.12, chips=0.01)
    for k in range(24):
        a = math.tau * k / 24
        box(p, TI, (1.5 + (R + 0.03) * math.cos(a), 1.5 + (R + 0.03) * math.sin(a), -0.15), (0.2, 0.22, 0.2), rot=(0, 0, a + math.pi / 2), bevel=0.02, lump=0.004)
        if k % 2 == 0:
            box(p, IR, (1.5 + (R + 0.0) * math.cos(a), 1.5 + (R + 0.0) * math.sin(a), 0.45), (0.03, 0.03, 0.9), bevel=0.006, lump=0.001, res=0.15)
    for k in range(24):
        a0, a1 = math.tau * k / 24, math.tau * (k + 1) / 24
        x0, y0, x1, y1 = R * math.cos(a0), R * math.sin(a0), R * math.cos(a1), R * math.sin(a1)
        box(p, IR, (1.5 + (x0 + x1) / 2, 1.5 + (y0 + y1) / 2, 0.9), (math.hypot(x1 - x0, y1 - y0) + 0.01, 0.03, 0.03),
            rot=(0, 0, math.atan2(y1 - y0, x1 - x0)), bevel=0.006, lump=0)
    for x in (0.07, 2.93):
        box(p, TI, (x, 1.5, -0.18), (0.13, 3.0, 0.24), bevel=0.02, lump=0.005, chips=0.03)
    p.boxes.append((0, 3, 0, 3, -0.3, 0))


def loft_half_floor(p):
    """A half-depth loft against a wall (x 0..3, y 0..1.5), deck top at z = 0, posts, front beam, railing; ladder goes beside it."""
    for k in range(7):
        box(p, TI, (1.5, 0.108 + 0.214 * k, -0.03), (2.995, 0.208, 0.06), bevel=0.008, lump=0.003, res=0.1, chips=0.02)
    for x in (0.15, 1.5, 2.85):
        box(p, TI, (x, 0.75, -0.2), (0.14, 1.5, 0.24), bevel=0.02, lump=0.005, chips=0.03)
    box(p, TI, (1.5, 1.45, -0.2), (3.0, 0.16, 0.3), bevel=0.025, lump=0.005, chips=0.04)
    carve_on(p, "plait", Vector((1.5, 1.54, -0.2)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)), 2.9, 0.22, seed=3, depth=0.7)
    for x in (0.12, 1.5, 2.88):
        box(p, TI, (x, 1.45, -1.3), (0.2, 0.2, 2.2), bevel=0.03, lump=0.005, chips=0.04)
    for i in range(13):
        box(p, TI, (0.2 + 0.2 * i, 1.45, 0.42), (0.035, 0.035, 0.8), bevel=0.008, lump=0.001, res=0.15)
    box(p, TI, (1.5, 1.45, 0.86), (3.0, 0.08, 0.07), bevel=0.02, lump=0.003)
    p.boxes += [(0, 3, 0, 1.5, -0.35, 0), (0, 3, 1.4, 1.5, 0, 0.9)]


def wall_castle_thick(p):
    """Castle wall: 0.7 m thick, big dressed ashlar both faces."""
    ashlar(p, 0.0, 3.0, 0.0, 3.0, None, depth=0.35, big=True)
    p.boxes.append((0, 3, -0.36, 0.36, 0, 3))


def wall_castle_arrow_slit(p):
    """Thick wall with a splayed arrow slit: 0.1 m outside (-Y), 0.9 m wide inside (+Y), pointed head."""
    ashlar(p, 0.0, 3.0, 0.0, 3.0, None, depth=0.17, rect=(1.45, 1.55, 0.9, 2.2), yc=-0.18)           # outer leaf
    ashlar(p, 0.0, 3.0, 0.0, 3.0, None, depth=0.17, rect=(0.95, 2.05, 0.75, 2.4), yc=0.18, big=False)  # inner leaf, wide opening
    for sgn in (-1, 1):                                                                              # splayed reveals
        box(p, ST, (1.5 + sgn * 0.3, 0.0, 1.57), (0.55, 0.4, 1.62), rot=(0, 0, sgn * 0.5), bevel=0.02, lump=0.005, chips=0.03)
    box(p, TI, (1.5, 0.3, 2.45), (1.3, 0.3, 0.16), bevel=0.025, lump=0.005, chips=0.04)             # inner lintel
    box(p, ST, (1.5, 0.2, 0.72), (1.2, 0.5, 0.1), bevel=0.02, lump=0.004, chips=0.03)                # deep sill
    box(p, IR, (1.5, -0.3, 1.55), (0.02, 0.02, 1.25), bevel=0.004, lump=0)
    box(p, IR, (1.5, -0.3, 1.55), (0.1, 0.02, 0.02), bevel=0.004, lump=0)
    p.boxes += [(0, 0.95, -0.36, 0.36, 0, 3), (2.05, 3, -0.36, 0.36, 0, 3), (0.95, 2.05, -0.36, 0.36, 0, 0.75), (0.95, 2.05, -0.36, 0.36, 2.4, 3)]


def wall_castle_portcullis(p):
    """Gate wall: wide pointed arch of cut stone with a raised iron portcullis grating."""
    hole = (0.45, 2.55, 0.0, 1.85)
    ashlar(p, 0.0, 3.0, 0.0, 3.0, hole=None, depth=0.35, rect=(0.45, 2.55, 0.0, 2.2), big=True)
    pts, apex = pointed_arch(hole[0], hole[1], hole[3], 18, 0.62)
    outer, _ = pointed_arch(hole[0] - 0.24, hole[1] + 0.24, hole[3] - 0.04, 18, 0.62)
    for a, b, c, d in zip(outer, outer[1:], pts, pts[1:]):
        cx, cz = (a[0] + b[0] + c[0] + d[0]) / 4, (a[1] + b[1] + c[1] + d[1]) / 4
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        box(p, ST, (cx, 0, cz), (math.hypot(b[0] - a[0], b[1] - a[1]) - 0.01, 0.7, 0.23), rot=(0, -ang, 0), bevel=0.025, lump=0.005, chips=0.04)
    for x in (hole[0] - 0.12, hole[1] + 0.12):
        z = 0.0
        while z < hole[3] - 0.05:
            h = rnd.choice((0.34, 0.42, 0.5))
            box(p, ST, (x, 0, z + h / 2), (0.24, 0.7, h - 0.012), bevel=0.025, lump=0.005, chips=0.04)
            z += h
    zb = 1.2                                                                          # raised grating, bottom spikes at z = 1.2
    for i in range(11):
        x = 0.62 + i * 0.176
        box(p, IR, (x, 0.0, (zb + 2.7) / 2), (0.05, 0.05, 2.7 - zb), bevel=0.01, lump=0.002, res=0.12)
        cyl(p, IR, (x, 0.0, zb - 0.1), 0.026, 0.22, r2=0.002, segs=6, bevel=0, lump=0, rot=(math.pi, 0, 0))
    for z in (1.6, 2.0, 2.4):
        box(p, IR, (1.5, 0.0, z), (1.95, 0.06, 0.06), bevel=0.01, lump=0.002, res=0.12)
    p.boxes += [(0, 0.45, -0.36, 0.36, 0, 3), (2.55, 3, -0.36, 0.36, 0, 3), (0.45, 2.55, -0.36, 0.36, 2.2, 3)]


def throne_dais(p):
    """Three stone steps (3 m wide, 1.8 deep) with a carved oak throne, fur seat and two banner poles; front faces +Y."""
    for k, (d, h) in enumerate(((1.8, 0.16), (1.4, 0.32), (1.0, 0.48))):
        box(p, ST, (1.5, -0.9 + d / 2 + 0.0 - (1.8 - d) / 2 * 0 - 0.9 + 0.9 - d / 2 + d / 2 - 0.0, h / 2) if False else (1.5, 0.9 - (1.8 - d) / 2 * 0 - (1.8 - d), h / 2), (3.0, d - 0.01, h - 0.01), bevel=0.025, lump=0.006, chips=0.05, res=0.08)
    zt = 0.48
    box(p, TI, (1.5, 0.35, zt + 0.35), (0.8, 0.7, 0.7), bevel=0.03, lump=0.005, chips=0.04)
    box(p, TI, (1.5, 0.0, zt + 1.05), (0.84, 0.12, 1.9), bevel=0.04, lump=0.006, chips=0.04)
    carve_on(p, "scroll", Vector((1.5, 0.07, zt + 1.05)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)), 0.7, 1.6, seed=2, depth=0.8)
    for x in (1.07, 1.93):
        box(p, TI, (x, 0.3, zt + 0.62), (0.1, 0.5, 0.1), bevel=0.02, lump=0.003)
        ball(p, TI, (x, 0.5, zt + 0.7), (0.07, 0.07, 0.07), segs=10, lump=0.003)
        box(p, TI, (x, 0.0, zt + 2.06), (0.12, 0.14, 0.2), bevel=0.03, lump=0.004)
    ball(p, "Fur", (1.5, 0.38, zt + 0.75), (0.34, 0.3, 0.06), segs=14, lump=0.01, res=0.05)
    fur(p, (1.5, 0.38, zt + 0.77), (0.34, 0.3, 0.05), count=500, length=0.05, seed=5)
    for x in (0.2, 2.8):
        cyl(p, TI, (x, 0.2, 1.7), 0.04, 3.4, segs=10, bevel=0.01, lump=0.003)
        ball(p, IR, (x, 0.2, 3.45), (0.06, 0.06, 0.1), segs=10, lump=0)
    p.boxes += [(0, 3, -0.9, 0.9, 0, 0.16), (0.2, 2.8, -0.7, 0.9, 0, 0.32), (0.5, 2.5, -0.5, 0.9, 0, 0.48), (1.05, 1.95, -0.1, 0.7, 0.48, 3)]


def torch_sconce(p):
    """Iron wall cradle holding a burning torch; pivot at the wall face."""
    box(p, IR, (0, 0.02, 0.0), (0.14, 0.04, 0.5), bevel=0.01, lump=0)
    cyl(p, IR, (0, 0.12, 0.05), 0.07, 0.22, r2=0.05, segs=10, bevel=0.008, caps=False, rot=(0, 0, 0))
    cyl(p, TI, (0, 0.16, 0.32), 0.035, 0.6, segs=8, bevel=0.005, lump=0.003, rot=(-0.3, 0, 0))
    ball(p, FI, (0, 0.24, 0.68), (0.06, 0.06, 0.12), segs=10)
    ball(p, FI, (0.02, 0.24, 0.62), (0.04, 0.04, 0.08), segs=8)
    p.boxes.append((-0.08, 0.08, 0, 0.3, -0.25, 0.8))


def floor_castle_slab(p):
    """Large dressed slabs, 1 m, laid in a running bond with deep joints and a carved border band inlaid on one edge."""
    slab(p, ST, [(0, 0), (3, 0), (3, 3), (0, 3)], -0.3, -0.12, 0.0, 0.0, 0.3)
    for r in range(3):
        for c in range(3):
            off = 0.0 if r % 2 == 0 else 0.0
            x0, x1 = c * 1.0 + 0.007, (c + 1) * 1.0 - 0.007
            y0, y1 = r * 1.0 + 0.007, (r + 1) * 1.0 - 0.007
            slab(p, FL if (r + c) % 2 else ST, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], -0.14 - rnd.uniform(0, 0.01), -0.004 + rnd.uniform(-0.004, 0), 0.02, 0.006, 0.09, chips=0.04)
    p.boxes.append((0, 3, 0, 3, -0.3, 0))


# ---------------------------------------------------------------- stairs and ladders
def stair_straight(p):
    """Steep oak stair, 1.2 m wide (x 0..1.2), climbing 3 m over 3 m of +Y."""
    n = 16
    rise = 3.0 / n
    run = 3.0 / n
    for i in range(n):
        y = run * i
        box(p, TI, (0.6, y + run / 2 + 0.02, rise * (i + 1) - 0.03), (1.14, run + 0.06, 0.06),
            bevel=0.012, lump=0.003, res=0.1, chips=0.015)
        box(p, TI, (0.6, y + 0.02, rise * i + rise / 2 - 0.01), (1.12, 0.035, rise), bevel=0.008, lump=0.002, res=0.12)
    out = [(0.0, 0.0)]
    for i in range(n):
        out += [(run * i, rise * (i + 1)), (run * (i + 1), rise * (i + 1))]
    out = [(0, -0.2)] + [(0, 0)] if False else out
    prof = [(3.0, 0.0), (3.0, 3.0)]
    for i in range(n - 1, -1, -1):
        prof += [(run * (i + 1) - run, rise * (i + 1)) if False else (run * i, rise * (i + 1))]
    prof = [(0.0, 0.0), (3.0, 0.0), (3.0, 2.78)]
    for i in range(n - 1, -1, -1):
        prof += [(run * (i + 1) if i == n - 1 else run * (i + 1), rise * i + 0.0)]
    # stringer: a plank that follows the slope, 0.3 deep
    ang = math.atan2(3.0, 3.0)
    L = math.hypot(3.0, 3.0)
    for x in (0.06, 1.14):
        box(p, TI, (x, 1.5, 1.5 - 0.1), (0.12, L + 0.1, 0.3), rot=(-ang, 0, 0), bevel=0.02, lump=0.005, chips=0.03) if False else None
        beam_yz(p, x)
    # handrail on the open side
    for i in range(0, n, 2):
        y = run * i + run / 2
        box(p, TI, (1.17, y, rise * i + 0.55 + 0.03), (0.05, 0.05, 0.95), bevel=0.012, lump=0.002, res=0.1)
    ang2 = math.atan2(3.0, 3.0)
    box(p, TI, (1.17, 1.5, 2.0 - 0.0), (0.07, math.hypot(3.0, 3.0) + 0.1, 0.07), rot=(ang2, 0, 0), bevel=0.02, lump=0.003, res=0.1)
    box(p, TI, (1.17, 0.1, 0.5), (0.1, 0.1, 1.0), bevel=0.02, lump=0.004)
    p.hulls.append([(0, 0, 0), (1.2, 0, 0), (1.2, 3.0, 3.0), (0, 3.0, 3.0), (0, 3.0, 0), (1.2, 3.0, 0)])


def beam_yz(p, x):
    solid_yz(p, TI, [(-0.05, 0.0), (3.15, 2.98), (3.15, 3.2 - 0.02), (-0.05, 0.3)], x - 0.06, x + 0.06, 0.015, 0.004, 0.1)


def stair_landing(p):
    """A 1.2 x 1.2 landing deck at floor level with posts, to turn a stair."""
    box(p, TI, (0.6, 0.6, -0.03), (1.2, 1.2, 0.06), bevel=0.012, lump=0.003, chips=0.015)
    for x in (0.05, 1.15):
        for y in (0.05, 1.15):
            box(p, TI, (x, y, -0.45), (0.1, 0.1, 0.9), bevel=0.02, lump=0.004)
    for x in (0.0, 1.2):
        box(p, TI, (x, 0.6, -0.08), (0.1, 1.2, 0.16), bevel=0.02, lump=0.004)
    p.boxes.append((0, 1.2, 0, 1.2, -0.9, 0))


def ladder(p):
    for x in (-0.22, 0.22):
        box(p, TI, (x, 0, 1.5), (0.07, 0.09, 3.0), bevel=0.018, lump=0.004, chips=0.02)
    for i in range(10):
        box(p, TI, (0, 0, 0.25 + i * 0.28), (0.4, 0.05, 0.05), bevel=0.012, lump=0.002)
    p.boxes.append((-0.26, 0.26, -0.05, 0.05, 0, 3))


def banister(p):
    """Open-edge railing along X, 3 m long, 1.0 m high (stairwell edges, galleries)."""
    for x in (0.06, 2.94):
        box(p, TI, (x, 0, 0.5), (0.12, 0.12, 1.0), bevel=0.02, lump=0.004, chips=0.02)
        box(p, TI, (x, 0, 1.03), (0.16, 0.16, 0.08), bevel=0.025, lump=0.003)
    for i in range(1, 12):
        cyl(p, TI, (3.0 * i / 12, 0, 0.45), 0.022, 0.8, segs=10, bevel=0.005, lump=0.002)
    box(p, TI, (1.5, 0, 1.0), (3.0, 0.1, 0.08), bevel=0.025, lump=0.004, chips=0.02)
    box(p, TI, (1.5, 0, 0.1), (3.0, 0.08, 0.07), bevel=0.02, lump=0.003)
    p.boxes.append((0, 3, -0.08, 0.08, 0, 1.05))


# ---------------------------------------------------------------- hearths
def logs_and_fire(p, y, x=0.0, spread=0.35):
    for dx, ang in ((-0.18, 0.12), (0.12, -0.18), (0.0, 1.55)):
        cyl(p, TI, (x + dx, y, 0.12 + (0.08 if ang == 1.55 else 0)), 0.065, 0.62, rot=(0, math.pi / 2 if ang != 1.55 else 0, 0 if ang != 1.55 else 0),
            segs=10, bevel=0.01, lump=0.004)
    for s in (-1, 1):
        box(p, IR, (x + s * 0.34, y, 0.2), (0.05, 0.05, 0.4), bevel=0.012, lump=0)
        box(p, IR, (x + s * 0.34, y, 0.42), (0.08, 0.08, 0.06), bevel=0.02, lump=0)
        box(p, IR, (x + s * 0.34, y - 0.2, 0.06), (0.05, 0.4, 0.05), bevel=0.012, lump=0)
    box(p, FI, (x, y, 0.1), (0.5, 0.3, 0.05), bevel=0.02, lump=0.01)
    for k, (dx, h) in enumerate(((-0.12, 0.42), (0.04, 0.55), (0.18, 0.36))):
        ball(p, FI, (x + dx, y, 0.2 + h / 2), (0.07, 0.07, h / 2), segs=10)


def in_hole(x, z, hole, pad=0.03):
    """Is (x, z) inside the pointed-arch fireplace opening (grown by pad)?"""
    hx0, hx1, _, spring = hole
    if x < hx0 - pad or x > hx1 + pad:
        return False
    if z < spring:
        return True
    pts, _ = pointed_arch(hx0 - pad, hx1 + pad, spring, 24)
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        if xa <= x <= xb:
            t = (x - xa) / max(xb - xa, 1e-6)
            return z <= za + t * (zb - za)
    return False


def courses(p, x_of, z0, z1, y, rows=(0.26, 0.3, 0.34), skip=None, depth=0.07):
    """Dressed stone courses on a face at depth y. x_of(z) gives the half-width available at height z."""
    z = z0
    row = 0
    while z < z1 - 0.02:
        h = min(rnd.choice(rows), z1 - z)
        if z1 - z - h < 0.12:
            h = z1 - z
        half = x_of(z + h / 2)
        x = -half - (0.0 if row % 2 == 0 else 0.22)
        while x < half - 0.01:
            w = rnd.uniform(0.3, 0.55)
            a, b = max(x, -half), min(x + w, half)
            x += w
            if b - a < 0.08:
                continue
            cx, cz = (a + b) / 2, z + h / 2
            if skip and any(skip(xx, zz) for xx in (a, cx, b) for zz in (z, cz, z + h)):
                continue
            box(p, ST, (cx, y, cz), (b - a - 0.014, depth, h - 0.014), bevel=0.016, lump=0.006, chips=0.035, res=0.08, wonky=0.003)
        z += h
        row += 1


def hearth(p, wide=2.2, open_w=1.1, cook=False):
    hw, ow, D = wide / 2, open_w / 2, 0.6
    spring = 0.55 if not cook else 0.6
    hole = (-ow, ow, 0.0, spring)
    _, apex = pointed_arch(-ow, ow, spring)
    mz = apex + 0.32                                    # underside of the mantel
    col = 0.62 if not cook else 0.95                    # half-width of the chimney column above the mantel
    # lower breast: solid stone slab with the opening, faced with courses and a ring of voussoirs
    wall_panel(p, ST, -hw, hw, 0.0, mz, hole, D - 0.22, D - 0.02, lump=0.01)
    courses(p, lambda z: hw - 0.02, 0.0, mz, D, skip=lambda x, z: in_hole(x, z, hole, 0.1))
    outer, _ = pointed_arch(-ow - 0.16, ow + 0.16, spring, 12)
    inner, _ = pointed_arch(-ow, ow, spring, 12)
    for a, b, c, d in zip(outer, outer[1:], inner, inner[1:]):
        cx, cz = (a[0] + b[0] + c[0] + d[0]) / 4, (a[1] + b[1] + c[1] + d[1]) / 4
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        box(p, ST, (cx, D, cz), (math.hypot(b[0] - a[0], b[1] - a[1]) - 0.012, 0.09, 0.17), rot=(0, -ang, 0),
            bevel=0.018, lump=0.004, chips=0.03)
    # chimney column: a short corbelled shoulder, then straight up to the ceiling
    top0 = mz + 0.14
    solid(p, ST, [(-hw + 0.1, top0), (hw - 0.1, top0), (col, top0 + 0.4), (-col, top0 + 0.4)], 0.0, D - 0.05, 0.02, 0.01, 0.1)
    box(p, ST, (0, (D - 0.05) / 2, (top0 + 0.4 + 3.0) / 2), (2 * col, D - 0.05, 3.0 - top0 - 0.4), bevel=0.025, lump=0.01, chips=0.03)
    courses(p, lambda z: hw - 0.12 - (hw - 0.12 - col) * min(1.0, max(0.0, (z - top0) / 0.4)), top0, 3.0, D - 0.04)
    # sides of the firebox
    for s in (-1, 1):
        box(p, ST, (s * (ow + 0.09), 0.3, spring * 0.8), (0.2, 0.6, spring * 1.6 + 0.2), bevel=0.02, lump=0.007, chips=0.03)
    box(p, ST, (0, 0.05, apex * 0.5 + 0.1), (2 * ow, 0.1, apex + 0.2), bevel=0.02, lump=0.01)
    box(p, IR, (0, 0.11, apex * 0.5), (2 * ow - 0.12, 0.03, apex - 0.1), bevel=0.01, lump=0.008, res=0.08)   # fire-back
    # mantel and corbels
    box(p, TI, (0, D + 0.04, mz + 0.07), (wide + 0.3, 0.34, 0.15), bevel=0.03, lump=0.006, chips=0.05, wonky=0.003)
    carve_on(p, "plait", Vector((0, D + 0.21, mz + 0.07)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)), wide + 0.2, 0.11, seed=1, depth=0.7)
    for s in (-1, 1):
        box(p, ST, (s * (hw - 0.12), D, mz - 0.1), (0.26, 0.26, 0.28), bevel=0.04, lump=0.008, chips=0.04)
    # hearthstone apron
    slab(p, FL, [(-hw - 0.2, D - 0.2), (hw + 0.2, D - 0.2), (hw + 0.2, D + 0.75), (-hw - 0.2, D + 0.75)], 0.0, 0.07, 0.02, 0.006, 0.1, chips=0.04)
    logs_and_fire(p, 0.32, spread=ow)
    if cook:
        px = ow - 0.12
        box(p, IR, (px, 0.2, 1.1), (0.07, 0.07, 2.0), bevel=0.015, lump=0.002)                          # crane post
        box(p, IR, (px - 0.5, 0.2, 1.98), (1.0, 0.05, 0.05), bevel=0.01, lump=0.002)                    # arm
        beam(p, (px - 0.05, 1.3), (px - 0.85, 1.95), 0.04, 0.05, y=0.2, slot=IR, bevel=0.01, lump=0.002, chips=0.0)
        y = 0.28
        cyl(p, IR, (px - 0.85, y if False else 0.2, 1.7), 0.012, 0.52, segs=6, bevel=0, lump=0)
        ball(p, IR, (px - 0.85, 0.2, 1.1), (0.3, 0.3, 0.28), cut_z=0.06, segs=20, lump=0.006)
        cyl(p, IR, (px - 0.85, 0.2, 1.24), 0.31, 0.04, r2=0.29, segs=20, bevel=0.01)
    p.boxes += [(-hw, hw, 0, D, 0, mz), (-col, col, 0, D, mz, 3.0), (-hw - 0.2, hw + 0.2, D, D + 0.75, 0, 0.08)]


def hearth_stone(p):
    hearth(p, 2.2, 1.1, False)


def hearth_cooking(p):
    hearth(p, 3.0, 1.9, True)


# ---------------------------------------------------------------- furniture and clutter
def table_long(p):
    for i in range(5):
        box(p, TI, (0, -0.32 + i * 0.16, 0.76), (2.2, 0.155, 0.06), bevel=0.012, lump=0.003, chips=0.02)
    for s in (-1, 1):
        box(p, TI, (s * 0.85, 0, 0.36), (0.12, 0.62, 0.72), bevel=0.02, lump=0.004, chips=0.03)
        box(p, TI, (s * 0.85, 0, 0.04), (0.14, 0.85, 0.1), bevel=0.02, lump=0.004)
    box(p, TI, (0, 0, 0.46), (1.8, 0.1, 0.1), bevel=0.02, lump=0.004, chips=0.02)
    for s in (-1, 1):
        box(p, TI, (s * 0.85, 0, 0.72), (0.14, 0.7, 0.06), bevel=0.02, lump=0.003)
    p.boxes.append((-1.1, 1.1, -0.4, 0.4, 0, 0.8))


def table_round(p):
    cyl(p, TI, (0, 0, 0.74), 0.55, 0.05, segs=24, bevel=0.012, lump=0.003)
    cyl(p, TI, (0, 0, 0.7), 0.5, 0.04, segs=24, bevel=0.01, lump=0.003)
    cyl(p, TI, (0, 0, 0.36), 0.07, 0.7, r2=0.1, segs=12, bevel=0.01)
    for a in range(3):
        beam(p, (0.0, 0.05), (0.34, 0.0), 0.09, 0.12, y=0)
    for a in range(3):
        r = math.radians(120 * a)
        box(p, TI, (0.22 * math.cos(r), 0.22 * math.sin(r), 0.05), (0.5, 0.1, 0.1), rot=(0, 0, r), bevel=0.02, lump=0.004)
    p.boxes.append((-0.55, 0.55, -0.55, 0.55, 0, 0.78))


def bench(p):
    box(p, TI, (0, 0, 0.44), (1.8, 0.3, 0.05), bevel=0.012, lump=0.003, chips=0.02)
    for s in (-1, 1):
        box(p, TI, (s * 0.7, 0, 0.21), (0.08, 0.26, 0.42), bevel=0.015, lump=0.003, chips=0.02)
    box(p, TI, (0, 0, 0.16), (1.4, 0.05, 0.05), bevel=0.01, lump=0.002)
    p.boxes.append((-0.9, 0.9, -0.15, 0.15, 0, 0.47))


def stool(p):
    cyl(p, TI, (0, 0, 0.44), 0.18, 0.05, segs=16, bevel=0.012, lump=0.003)
    for a in range(3):
        r = math.radians(120 * a + 20)
        x, y = 0.12 * math.cos(r), 0.12 * math.sin(r)
        box(p, TI, (x, y, 0.21), (0.05, 0.05, 0.42), rot=(0.12 * math.sin(r), -0.12 * math.cos(r), 0), bevel=0.01, lump=0.002)
    p.boxes.append((-0.2, 0.2, -0.2, 0.2, 0, 0.47))


def chair(p, arm=False):
    s = 1.35 if arm else 1.0
    box(p, TI, (0, 0, 0.45), (0.46 * s, 0.44 * s, 0.05), bevel=0.012, lump=0.003, chips=0.02)
    for x in (-1, 1):
        for y in (-1, 1):
            box(p, TI, (x * 0.2 * s, y * 0.19 * s, 0.22), (0.05, 0.05, 0.44), bevel=0.01, lump=0.002)
    for x in (-1, 1):
        box(p, TI, (x * 0.2 * s, -0.19 * s, 0.75 if not arm else 0.95), (0.05, 0.05, 0.62 if not arm else 1.0),
            rot=(-0.08, 0, 0), bevel=0.01, lump=0.002)
    box(p, TI, (0, -0.21 * s, 0.7 if not arm else 0.95), (0.4 * s, 0.04, 0.34 if not arm else 0.6), rot=(-0.08, 0, 0), bevel=0.012, lump=0.003, chips=0.02)
    if arm:
        for x in (-1, 1):
            box(p, TI, (x * 0.25 * s, 0, 0.72), (0.05, 0.4, 0.05), bevel=0.01, lump=0.002)
            box(p, TI, (x * 0.25 * s, 0.16, 0.58), (0.05, 0.05, 0.28), bevel=0.01, lump=0.002)
        box(p, CL, (0, 0.0, 0.5), (0.44, 0.4, 0.07), bevel=0.03, lump=0.006)
        fur_throw_at(p, (0, 0.0, 0.52), 0.24)
        cloth(p, RG, (0, -0.19, 0.97), (0.36, 0.5), lambda u, v: 0.012 * math.sin(v * 9 + u * 3), 0.02, 0.05, rot=(math.pi / 2 - 0.08, 0, 0))
    p.boxes.append((-0.28, 0.28, -0.26, 0.26, 0, 1.1 if arm else 0.95))


def armchair(p):
    chair(p, arm=True)


def draped(sx, over, fold, drop=2.4, seed=0.0):
    """Height function for a blanket lying on a bed: sags over the sides, rippled by folds."""
    def h(u, v):
        x = u * sx
        o = max(0.0, abs(x) - over)
        z = -min(0.38, o * drop) * (1.0 + 0.4 * math.sin(v * 14 + seed))
        z += fold * (math.sin(x * 9.0 + v * 3.0 + seed) * math.cos(v * 6.0) + 0.5 * math.sin(v * 17.0 + x * 4.0))
        return z
    return h


def bedding(p, w, l, z, fur_throw=True, seed=0.0):
    """Straw tick, linen sheet, wool blanket with folds, pinched pillows, and a pelt throw at the foot."""
    box(p, "Straw", (0, 0, z - 0.07), (w - 0.04, l - 0.08, 0.14), bevel=0.05, lump=0.02, res=0.05)
    for i in range(70):                                         # straw poking out at the seams
        x = rnd.uniform(-w / 2 + 0.05, w / 2 - 0.05)
        y = rnd.choice((-1, 1)) * (l / 2 - 0.05) if rnd.random() < 0.5 else rnd.uniform(-l / 2 + 0.1, l / 2 - 0.1)
        side = x if abs(x) > w / 2 - 0.08 else 0.0
        cyl(p, "Straw", (x, y, z - 0.03), 0.004, rnd.uniform(0.08, 0.16), segs=4, rot=(rnd.uniform(-1.2, 1.2), rnd.uniform(-1.2, 1.2), 0), bevel=0, lump=0)
    cloth(p, CL, (0, 0.0, z + 0.005), (w + 0.12, l - 0.1), draped(w + 0.12, w / 2 - 0.03, 0.006, 3.0, seed), 0.012, 0.05)
    cloth(p, RG, (0, 0.2, z + 0.045), (w + 0.22, l * 0.62), draped(w + 0.22, w / 2 - 0.02, 0.016, 2.0, seed + 1.3), 0.03, 0.05)
    for x in ((-1, 1) if w > 1.0 else (0,)):
        c = x * w * 0.24 if w > 1.0 else 0.0
        ball(p, CL, (c, -l / 2 + 0.3, z + 0.1), (0.25 if w > 1.0 else 0.2, 0.17, 0.09), segs=14, lump=0.012, res=0.05)
        for sx in (-1, 1):                                       # pinched corners
            ball(p, CL, (c + sx * (0.24 if w > 1.0 else 0.19), -l / 2 + 0.3, z + 0.095), (0.04, 0.045, 0.04), segs=8, lump=0.004)
    if fur_throw:
        fur_throw_at(p, (0, l / 2 - 0.35, z + 0.085), 0.72 if w > 1.0 else 0.4)


def fur_throw_at(p, c, half):
    ball(p, "Fur", c, (half, 0.34, 0.035), segs=18, lump=0.012, res=0.05)
    fur(p, c, (half, 0.34, 0.05), count=int(half * 1100), length=0.05, seed=3)


def bed_double(p):
    box(p, TI, (0, 0, 0.3), (1.5, 2.0, 0.08), bevel=0.02, lump=0.004, chips=0.02)
    for x in (-1, 1):
        box(p, TI, (x * 0.74, 0, 0.18), (0.08, 2.0, 0.36), bevel=0.02, lump=0.004, chips=0.03)
    for y in (-1, 1):
        box(p, TI, (0, y * 0.99, 0.2), (1.5, 0.08, 0.4), bevel=0.02, lump=0.004, chips=0.03)
    for x in (-1, 1):
        box(p, TI, (x * 0.74, -0.99, 0.65), (0.1, 0.1, 1.3), bevel=0.025, lump=0.004, chips=0.03)
        box(p, TI, (x * 0.74, 0.99, 0.33), (0.1, 0.1, 0.66), bevel=0.025, lump=0.004, chips=0.03)
        ball(p, TI, (x * 0.74, -0.99, 1.33), (0.07, 0.07, 0.07), segs=10, lump=0.003)
    box(p, TI, (0, -0.99, 0.95), (1.5, 0.08, 0.7), bevel=0.02, lump=0.004, chips=0.03)
    box(p, TI, (0, -0.99, 0.52), (1.5, 0.1, 0.07), bevel=0.02, lump=0.003)
    bedding(p, 1.42, 1.94, 0.5, True, 0.4)
    p.boxes.append((-0.78, 0.78, -1.04, 1.04, 0, 1.3))


def bed_cot(p):
    box(p, TI, (0, 0, 0.28), (0.85, 1.9, 0.06), bevel=0.015, lump=0.003)
    for x in (-1, 1):
        box(p, TI, (x * 0.42, 0, 0.17), (0.06, 1.9, 0.34), bevel=0.015, lump=0.003, chips=0.02)
    for y in (-1, 1):
        box(p, TI, (0, y * 0.94, 0.25), (0.85, 0.06, 0.5), bevel=0.015, lump=0.003)
    bedding(p, 0.78, 1.8, 0.4, True, 2.0)
    p.boxes.append((-0.46, 0.46, -0.97, 0.97, 0, 0.5))


def chest(p):
    box(p, TI, (0, 0, 0.23), (1.0, 0.5, 0.42), bevel=0.02, lump=0.004, chips=0.03)
    solid_chest_lid(p)
    for x in (-0.33, 0.33):
        box(p, IR, (x, 0.0, 0.3), (0.07, 0.53, 0.72), bevel=0.008, lump=0.002, res=0.08)
    box(p, IR, (0, 0.27, 0.38), (0.08, 0.03, 0.12), bevel=0.01, lump=0)
    for x in (-0.46, 0.46):
        box(p, TI, (x, 0, 0.03), (0.08, 0.5, 0.06), bevel=0.015, lump=0.002)
    p.boxes.append((-0.52, 0.52, -0.27, 0.27, 0, 0.62))


def solid_chest_lid(p):
    solid_yz(p, TI, [(-0.26, 0.44), (0.26, 0.44), (0.26, 0.5), (0.2, 0.58), (-0.2, 0.58), (-0.26, 0.5)], -0.51, 0.51, 0.02, 0.004, 0.08)


def wardrobe(p):
    box(p, TI, (0, 0, 0.95), (1.1, 0.55, 1.8), bevel=0.02, lump=0.004, chips=0.03)
    box(p, TI, (0, 0, 1.91), (1.2, 0.62, 0.1), bevel=0.025, lump=0.004, chips=0.03)
    box(p, TI, (0, 0, 0.05), (1.2, 0.62, 0.1), bevel=0.025, lump=0.004, chips=0.03)
    for x in (-1, 1):
        box(p, TI, (x * 0.27, 0.285, 0.95), (0.5, 0.04, 1.6), bevel=0.015, lump=0.003, chips=0.02)
        box(p, TI, (x * 0.27, 0.31, 0.95), (0.34, 0.025, 1.3), bevel=0.012, lump=0.002)
        box(p, IR, (x * 0.06, 0.32, 0.95), (0.03, 0.03, 0.2), bevel=0.01, lump=0)
    p.boxes.append((-0.6, 0.6, -0.31, 0.31, 0, 1.97))


def dresser(p):
    box(p, TI, (0, -0.07, 0.95), (1.4, 0.08, 1.8), bevel=0.012, lump=0.003)
    for x in (-1, 1):
        box(p, TI, (x * 0.68, 0, 0.95), (0.06, 0.45, 1.9), bevel=0.015, lump=0.003, chips=0.02)
    for z in (0.35, 0.82, 1.28, 1.75):
        box(p, TI, (0, 0.03, z), (1.4, 0.4, 0.05), bevel=0.012, lump=0.003)
    box(p, TI, (0, 0.22, 0.3), (1.4, 0.04, 0.58), bevel=0.012, lump=0.003)
    for x in (-1, 1):
        box(p, IR, (x * 0.15, 0.25, 0.3), (0.04, 0.03, 0.04), bevel=0.01, lump=0)
    for z in (0.855, 1.305):
        for k in range(5):
            x = -0.55 + 0.275 * k
            cyl(p, CE, (x, -0.0, z + 0.14), 0.12, 0.016, rot=(1.25, 0, 0), segs=16, bevel=0.004, lump=0.002) if k % 2 == 0 else \
                cyl(p, CE, (x, 0.02, z + 0.06), 0.06, 0.12, r2=0.045, segs=12, bevel=0.005, lump=0.002)
    p.boxes.append((-0.72, 0.72, -0.11, 0.25, 0, 1.9))


def bookshelf(p):
    for x in (-1, 1):
        box(p, TI, (x * 0.58, 0, 0.95), (0.05, 0.3, 1.9), bevel=0.012, lump=0.003)
    box(p, TI, (0, -0.13, 0.95), (1.2, 0.03, 1.9), bevel=0.01, lump=0.002)
    for z in (0.03, 0.5, 0.95, 1.4, 1.87):
        box(p, TI, (0, 0, z), (1.2, 0.3, 0.04), bevel=0.01, lump=0.002)
    for z in (0.52, 0.97, 1.42):
        x = -0.52
        while x < 0.5:
            w = rnd.uniform(0.04, 0.09)
            h = rnd.uniform(0.28, 0.4)
            box(p, RG, (x + w / 2, 0, z + h / 2 + 0.02), (w, 0.2, h), rot=(0, 0, 0) if rnd.random() > 0.15 else (0, 0.2, 0),
                bevel=0.008, lump=0.002, res=0.06)
            x += w + 0.004
    p.boxes.append((-0.6, 0.6, -0.15, 0.15, 0, 1.9))


def shelf_wall(p):
    box(p, TI, (0, 0, 0.0), (1.2, 0.26, 0.04), bevel=0.01, lump=0.002)
    for x in (-0.5, 0.5):
        beam(p, (x, -0.2), (x, 0.0), 0.05, 0.06)
        beam(p, (x, -0.2), (x + 0.0, -0.02), 0.05, 0.05)
    for k, (x, h) in enumerate(((-0.4, 0.18), (-0.1, 0.12), (0.3, 0.2))):
        cyl(p, CE, (x, 0.0, 0.02 + h / 2), 0.07 if k != 1 else 0.05, h, r2=0.05, segs=14, bevel=0.01, lump=0.002)
    p.boxes.append((-0.6, 0.6, -0.14, 0.14, -0.2, 0.3))


def desk(p):
    box(p, TI, (0, 0, 0.74), (1.3, 0.7, 0.06), bevel=0.015, lump=0.003, chips=0.02)
    for x in (-1, 1):
        box(p, TI, (x * 0.58, 0, 0.36), (0.08, 0.6, 0.72), bevel=0.015, lump=0.003)
    box(p, TI, (0.3, 0, 0.45), (0.5, 0.5, 0.35), bevel=0.015, lump=0.003)
    solid_yz(p, TI, [(-0.2, 0.77), (0.2, 0.77), (0.2, 0.95), (-0.2, 0.84)], -0.2, 0.2, 0.01, 0.002, 0.08)
    box(p, CL, (-0.0, 0.04, 0.94), (0.28, 0.3, 0.012), rot=(0.25, 0, 0), bevel=0.004, lump=0.002) if False else None
    box(p, CL, (-0.3, 0.05, 0.9), (0.3, 0.38, 0.02), rot=(-0.25, 0, 0), bevel=0.006, lump=0.003)
    box(p, RG, (0.3, 0.1, 0.8), (0.18, 0.26, 0.06), bevel=0.01, lump=0.002)
    cyl(p, CE, (0.5, -0.15, 0.82), 0.025, 0.1, segs=10, bevel=0.004, lump=0.001)
    ball(p, FI, (0.5, -0.15, 0.89), (0.012, 0.012, 0.025), segs=8)
    p.boxes.append((-0.65, 0.65, -0.35, 0.35, 0, 0.8))


def barrel(p):
    prof = [(0.0, 0.0), (0.25, 0.0), (0.31, 0.14), (0.33, 0.36), (0.31, 0.58), (0.25, 0.72), (0.0, 0.72)]
    for i in range(18):
        a0, a1 = math.tau * i / 18, math.tau * (i + 1) / 18
        for z0, z1 in ((0.0, 0.36), (0.36, 0.72)):
            pass
    cyl(p, TI, (0, 0, 0.36), 0.31, 0.72, r2=0.31, segs=22, bevel=0.012, lump=0.004, res=0.08)
    ball(p, TI, (0, 0, 0.36), (0.34, 0.34, 0.4), segs=22, lump=0.004) if False else None
    for z in (0.1, 0.24, 0.5, 0.62):
        cyl(p, IR, (0, 0, z), 0.325 if z in (0.24, 0.5) else 0.3, 0.035, segs=22, bevel=0.006, lump=0.0015)
    cyl(p, TI, (0, 0, 0.72), 0.27, 0.03, segs=22, bevel=0.008, lump=0.003)
    p.boxes.append((-0.34, 0.34, -0.34, 0.34, 0, 0.74))


def crate(p):
    box(p, TI, (0, 0, 0.25), (0.55, 0.55, 0.5), bevel=0.015, lump=0.004, chips=0.03)
    for z in (0.02, 0.48):
        box(p, TI, (0, 0, z), (0.6, 0.6, 0.05), bevel=0.012, lump=0.003)
    for x in (-1, 1):
        for y in (-1, 1):
            box(p, TI, (x * 0.27, y * 0.27, 0.25), (0.07, 0.07, 0.5), bevel=0.012, lump=0.002)
    p.boxes.append((-0.3, 0.3, -0.3, 0.3, 0, 0.5))


def sack(p):
    ball(p, CL, (0, 0, 0.28), (0.26, 0.2, 0.33), cut_z=0.3, segs=18, lump=0.014, res=0.06)
    ball(p, CL, (0, 0, 0.3), (0.12, 0.1, 0.1), segs=10, lump=0.008)
    cyl(p, CL, (0, 0, 0.36), 0.07, 0.07, r2=0.05, segs=12, bevel=0.01, lump=0.006)
    cyl(p, RG, (0, 0, 0.34), 0.085, 0.02, segs=12, bevel=0.005)
    p.boxes.append((-0.26, 0.26, -0.22, 0.22, 0, 0.4))


def basket(p):
    cyl(p, TI, (0, 0, 0.14), 0.22, 0.28, r2=0.28, segs=20, bevel=0.01, lump=0.004, caps=False)
    cyl(p, TI, (0, 0, 0.01), 0.21, 0.02, segs=20, bevel=0.005)
    for z in (0.05, 0.1, 0.16, 0.22, 0.27):
        cyl(p, TI, (0, 0, z), 0.22 + 0.06 * z / 0.28 + 0.008, 0.02, segs=20, bevel=0.005, lump=0.002)
    p.boxes.append((-0.29, 0.29, -0.29, 0.29, 0, 0.3))


def candle_stand(p):
    cyl(p, IR, (0, 0, 0.03), 0.13, 0.05, r2=0.1, segs=14, bevel=0.01)
    cyl(p, IR, (0, 0, 0.7), 0.017, 1.4, segs=8, bevel=0.003, lump=0.001)
    for z in (0.35, 0.95):
        ball(p, IR, (0, 0, z), (0.04, 0.04, 0.04), segs=8, lump=0)
    cyl(p, IR, (0, 0, 1.43), 0.06, 0.02, segs=12, bevel=0.004)
    cyl(p, CE, (0, 0, 1.52), 0.025, 0.16, segs=10, bevel=0.004, lump=0.003)
    ball(p, FI, (0, 0, 1.64), (0.012, 0.012, 0.035), segs=8)
    p.boxes.append((-0.13, 0.13, -0.13, 0.13, 0, 1.68))


def chandelier(p):
    """Pivot at the hanging point (ceiling), drops 1.1 m."""
    cyl(p, IR, (0, 0, -0.25), 0.012, 0.5, segs=6, bevel=0, lump=0)
    for i in range(6):
        ball(p, IR, (0, 0, -0.04 - i * 0.08), (0.02, 0.012, 0.045), segs=8, lump=0) if False else None
    ball(p, IR, (0, 0, 0.0), (0.05, 0.05, 0.05), segs=8, lump=0)
    n = 8
    for i in range(n):
        a = math.tau * i / n
        x, y = 0.45 * math.cos(a), 0.45 * math.sin(a)
        box(p, IR, (x / 2, y / 2, -0.62), (0.45, 0.025, 0.025), rot=(0, 0, a), bevel=0.006, lump=0)
        cyl(p, IR, (x, y, -0.66), 0.035, 0.02, segs=10, bevel=0.004)
        cyl(p, CE, (x, y, -0.58), 0.022, 0.12, segs=10, bevel=0.004, lump=0.003)
        ball(p, FI, (x, y, -0.5), (0.011, 0.011, 0.03), segs=8)
    for i in range(3):
        a = math.tau * i / 3
        beam(p, (0, -0.1), (0.45, -0.62), 0.02, 0.02, slot=IR, bevel=0.004, lump=0, chips=0) if False else None
    for k in range(3):
        a = math.tau * k / 3
        cyl(p, IR, (0.22 * math.cos(a), 0.22 * math.sin(a), -0.35), 0.008, 0.62, segs=6, rot=(0.0, 0.0, 0.0), bevel=0, lump=0) if False else None
    cyl(p, IR, (0, 0, -0.62), 0.46, 0.03, r2=0.46, segs=32, bevel=0.006, caps=False)
    p.boxes.append((-0.5, 0.5, -0.5, 0.5, -0.8, 0.05))


def sconce(p):
    """Wall bracket with candle; pivot at the wall face, centre."""
    box(p, IR, (0, 0.01, 0.0), (0.12, 0.02, 0.22), bevel=0.01, lump=0)
    box(p, IR, (0, 0.1, -0.05), (0.025, 0.2, 0.025), bevel=0.006, lump=0)
    cyl(p, IR, (0, 0.2, -0.02), 0.04, 0.025, segs=10, bevel=0.004)
    cyl(p, CE, (0, 0.2, 0.06), 0.022, 0.14, segs=10, bevel=0.004, lump=0.003)
    ball(p, FI, (0, 0.2, 0.15), (0.011, 0.011, 0.03), segs=8)
    p.boxes.append((-0.07, 0.07, 0, 0.24, -0.12, 0.2))


def lantern(p):
    cyl(p, IR, (0, 0, 0.0), 0.09, 0.025, segs=8, bevel=0.004)
    cyl(p, IR, (0, 0, 0.19), 0.07, 0.02, r2=0.03, segs=8, bevel=0.004)
    for k in range(4):
        a = math.tau * k / 4 + math.pi / 4
        cyl(p, IR, (0.08 * math.cos(a), 0.08 * math.sin(a), 0.1), 0.007, 0.19, segs=6, bevel=0, lump=0)
    cyl(p, GL, (0, 0, 0.1), 0.075, 0.16, segs=8, bevel=0.0, lump=0, caps=False)
    cyl(p, CE, (0, 0, 0.04), 0.02, 0.07, segs=8, bevel=0.003)
    ball(p, FI, (0, 0, 0.1), (0.015, 0.015, 0.04), segs=8)
    ball(p, IR, (0, 0, 0.25), (0.02, 0.02, 0.02), segs=6, lump=0)
    p.boxes.append((-0.1, 0.1, -0.1, 0.1, -0.02, 0.27))


def cauldron(p):
    ball(p, IR, (0, 0, 0.32), (0.34, 0.34, 0.3), cut_z=0.08, segs=20, lump=0.006)
    cyl(p, IR, (0, 0, 0.4), 0.36, 0.04, r2=0.33, segs=20, bevel=0.01, lump=0.003)
    for s in (-1, 1):
        for z in (0.09, 0.04):
            box(p, IR, (s * 0.15, 0.15, z), (0.06, 0.06, 0.12), bevel=0.012, lump=0.003)
    ball(p, FI, (0, 0, 0.0), (0.001, 0.001, 0.001), segs=6) if False else None
    p.boxes.append((-0.38, 0.38, -0.38, 0.38, 0, 0.45))


def tableware(p):
    """A tray's worth of table clutter: jug, cups, plates, loaf and a candle."""
    cyl(p, TI, (0, 0, 0.01), 0.42, 0.02, segs=22, bevel=0.005)
    cyl(p, CE, (-0.15, 0.05, 0.1), 0.06, 0.18, r2=0.048, segs=16, bevel=0.01, lump=0.002)
    ball(p, CE, (-0.15, 0.05, 0.22), (0.05, 0.05, 0.03), cut_z=0.0, segs=12, lump=0.001) if False else None
    for dx, dy in ((0.08, 0.1), (0.2, -0.04)):
        cyl(p, CE, (dx, dy, 0.065), 0.03, 0.09, r2=0.04, segs=12, bevel=0.005, lump=0.001)
    for dx, dy, z in ((0.0, -0.18, 0.03), (0.0, -0.18, 0.04)):
        cyl(p, CE, (dx, dy, z), 0.11, 0.015, r2=0.09, segs=18, bevel=0.004, lump=0.001)
    ball(p, CL, (0.25, 0.2, 0.06), (0.1, 0.07, 0.05), cut_z=0.02, segs=12, lump=0.006)
    cyl(p, CE, (-0.22, -0.15, 0.06), 0.02, 0.09, segs=10, bevel=0.004, lump=0.002)
    ball(p, FI, (-0.22, -0.15, 0.13), (0.01, 0.01, 0.03), segs=8)
    p.boxes.append((-0.43, 0.43, -0.43, 0.43, 0, 0.17))


def books_pile(p):
    z = 0.0
    for i in range(5):
        w, d, h = rnd.uniform(0.2, 0.3), rnd.uniform(0.15, 0.22), rnd.uniform(0.03, 0.06)
        box(p, RG, (rnd.uniform(-0.01, 0.01), 0, z + h / 2), (w, d, h), rot=(0, 0, rnd.uniform(-0.25, 0.25)),
            bevel=0.008, lump=0.002, res=0.06)
        box(p, CL, (rnd.uniform(-0.01, 0.01), d / 2 - 0.01, z + h / 2), (w - 0.02, 0.012, h - 0.01), bevel=0.003, lump=0.001, res=0.2) if False else None
        z += h
    p.boxes.append((-0.17, 0.17, -0.13, 0.13, 0, z))


def broom(p):
    cyl(p, TI, (0, 0, 0.85), 0.014, 1.7, segs=8, bevel=0.003, lump=0.002, rot=(0.08, 0, 0))
    ball(p, "Straw", (0, -0.07, 0.18), (0.1, 0.07, 0.23), segs=12, lump=0.01)
    for i in range(40):
        cyl(p, "Straw", (rnd.uniform(-0.08, 0.08), -0.07 + rnd.uniform(-0.05, 0.05), 0.0), 0.004, 0.14, segs=4, rot=(rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), 0), bevel=0, lump=0)
    cyl(p, IR, (0, -0.06, 0.4), 0.05, 0.03, segs=10, bevel=0.004)
    p.boxes.append((-0.12, 0.12, -0.16, 0.04, 0, 1.7))


def bucket(p):
    cyl(p, TI, (0, 0, 0.15), 0.15, 0.3, r2=0.18, segs=16, bevel=0.008, lump=0.003, caps=False)
    cyl(p, TI, (0, 0, 0.01), 0.15, 0.02, segs=16, bevel=0.004)
    for z in (0.06, 0.24):
        cyl(p, IR, (0, 0, z), 0.158 + 0.03 * z / 0.3, 0.025, segs=16, bevel=0.004, lump=0.001)
    ball(p, GL, (0, 0, 0.24), (0.15, 0.15, 0.01), segs=14, lump=0.0) if False else None
    p.boxes.append((-0.19, 0.19, -0.19, 0.19, 0, 0.31))


def tapestry(p):
    """Wall hanging; pivot at the wall face, bottom centre, 1.6 m tall."""
    slab_x = 1.0
    box(p, TI, (0, 0.03, 1.62), (1.15, 0.05, 0.05), bevel=0.012, lump=0.002)
    for s in (-1, 1):
        ball(p, IR, (s * 0.58, 0.03, 1.62), (0.035, 0.035, 0.035), segs=8, lump=0)
    box(p, RG, (0, 0.025, 0.8), (1.0, 0.03, 1.6), bevel=0.01, lump=0.008, res=0.05)
    box(p, CL, (0, 0.045, 0.85), (0.74, 0.02, 1.2), bevel=0.01, lump=0.006, res=0.05)
    box(p, RG, (0, 0.055, 0.9), (0.34, 0.02, 0.6), bevel=0.01, lump=0.004, res=0.05)
    for i in range(10):
        box(p, CL, (-0.46 + i * 0.1, 0.03, 0.01), (0.05, 0.02, 0.07), bevel=0.005, lump=0.002, res=0.1)
    p.boxes.append((-0.52, 0.52, 0, 0.08, 0, 1.65))


def rug_round(p):
    slab(p, RG, [(math.cos(math.tau * i / 28) * 0.9 + 0.9, math.sin(math.tau * i / 28) * 0.9 + 0.9) for i in range(28)], 0.0, 0.02, 0.006, 0.004, 0.1)
    slab(p, CL, [(math.cos(math.tau * i / 28) * 0.72 + 0.9, math.sin(math.tau * i / 28) * 0.72 + 0.9) for i in range(28)], 0.018, 0.026, 0.003, 0.002, 0.1)
    slab(p, RG, [(math.cos(math.tau * i / 28) * 0.45 + 0.9, math.sin(math.tau * i / 28) * 0.45 + 0.9) for i in range(28)], 0.024, 0.032, 0.003, 0.002, 0.1)
    p.boxes.append((0, 1.8, 0, 1.8, 0, 0.035))


def hearth_rug_pelt(p):
    """A bearskin: skin shell with real hair clumps, head, ears, claws. About 1.7 m nose to tail."""
    parts = [((0, 0, 0), (0.62, 0.5, 0.05), 1400)]
    for sx in (-1, 1):
        parts += [((sx * 0.62, 0.4, 0), (0.2, 0.34, 0.04), 260), ((sx * 0.58, -0.42, 0), (0.18, 0.3, 0.04), 240)]
    parts += [((0, -0.7, 0.0), (0.2, 0.22, 0.07), 220), ((0, 0.62, 0), (0.09, 0.16, 0.03), 60)]
    for c, r, n in parts:
        ball(p, "Fur", (c[0], c[1], 0.0), (r[0], r[1], r[2]), cut_z=0.0, segs=20, lump=0.01, res=0.05)
        fur(p, c, (r[0], r[1], r[2] + 0.02), count=n, length=0.055, seed=int(abs(c[0] * 10 + c[1] * 7)) + n)
    for sx in (-1, 1):
        ball(p, "Fur", (sx * 0.14, -0.84, 0.06), (0.05, 0.04, 0.05), segs=8, lump=0.004)
        for k in range(3):
            for sy, cx in ((0.64, sx * 0.62), (-0.67, sx * 0.58)):
                cyl(p, "Trim", (cx + (k - 1) * 0.045, sy * 1.0 + (0.0), 0.02), 0.01, 0.06, r2=0.002, segs=5, rot=(math.pi / 2, 0, 0), bevel=0, lump=0) if False else None
    for sx in (-1, 1):
        ball(p, "Fur", (sx * 0.13, -0.58, 0.06), (0.06, 0.05, 0.06), segs=8, lump=0.004)    # ears
    ball(p, "Fur", (0, -0.93, 0.05), (0.05, 0.04, 0.035), segs=8, lump=0.004)               # nose
    p.boxes.append((-0.85, 0.85, -0.95, 0.85, 0, 0.12))


def herb_bundle(p):
    """Herbs hung to dry; pivot at the hanging point."""
    cyl(p, CL, (0, 0, -0.01), 0.025, 0.03, segs=8, bevel=0.004, lump=0.002)
    for i in range(34):
        a = rnd.uniform(0, math.tau)
        tilt = rnd.uniform(0.0, 0.35)
        L = rnd.uniform(0.22, 0.36)
        cyl(p, "Leaf", (math.cos(a) * math.sin(tilt) * L / 2, math.sin(a) * math.sin(tilt) * L / 2, -0.03 - L / 2),
            0.006, L, r2=0.0015, segs=4, rot=(math.sin(a) * tilt, -math.cos(a) * tilt, 0), bevel=0, lump=0)
        ball(p, "Leaf", (math.cos(a) * math.sin(tilt) * L, math.sin(a) * math.sin(tilt) * L, -0.03 - L * 0.95),
             (0.02, 0.012, 0.035), segs=6, lump=0.004)
    p.boxes.append((-0.1, 0.1, -0.1, 0.1, -0.4, 0.0))


def straw_bale(p):
    box(p, "Straw", (0, 0, 0.2), (0.9, 0.45, 0.4), bevel=0.05, lump=0.025, res=0.05)
    for i in range(140):
        x, y = rnd.uniform(-0.44, 0.44), rnd.uniform(-0.22, 0.22)
        z = 0.4 if rnd.random() < 0.6 else rnd.uniform(0.02, 0.38)
        if z < 0.4:
            x, y = rnd.choice((-0.45, 0.45)), rnd.uniform(-0.22, 0.22)
        cyl(p, "Straw", (x, y, z), 0.004, rnd.uniform(0.08, 0.18), segs=4, rot=(rnd.uniform(-1.4, 1.4), rnd.uniform(-1.4, 1.4), 0), bevel=0, lump=0)
    for y in (-0.12, 0.12):
        box(p, "Straw", (0, y, 0.2), (0.95, 0.012, 0.42), bevel=0.004, lump=0.003, res=0.1) if False else box(p, CL, (0, y, 0.2), (0.93, 0.014, 0.41), bevel=0.004, lump=0.002, res=0.1)
    p.boxes.append((-0.46, 0.46, -0.24, 0.24, 0, 0.42))


def plant_pot(p):
    cyl(p, CE, (0, 0, 0.14), 0.13, 0.28, r2=0.1, segs=16, bevel=0.01, lump=0.003)
    cyl(p, CE, (0, 0, 0.29), 0.14, 0.03, segs=16, bevel=0.008)
    for i in range(18):
        a = math.tau * i / 18
        L = rnd.uniform(0.25, 0.4)
        cyl(p, "Leaf", (math.cos(a) * 0.1, math.sin(a) * 0.1, 0.3 + L * 0.4), 0.007, L, r2=0.002, segs=4,
            rot=(math.sin(a) * 0.5, -math.cos(a) * 0.5, 0), bevel=0, lump=0)
        ball(p, "Leaf", (math.cos(a) * (0.1 + L * 0.35), math.sin(a) * (0.1 + L * 0.35), 0.3 + L * 0.85), (0.045, 0.02, 0.012),
             segs=6, lump=0.003)
    p.boxes.append((-0.28, 0.28, -0.28, 0.28, 0, 0.7))


# ---------------------------------------------------------------- registry
# ---------------------------------------------------------------- v7 additions
def wall_rubble_door(p):
    """Fieldstone wall with a narrow pointed stone doorway (door leaf not included; use Door_Leaf)."""
    hole = (1.0, 2.0, 0.0, 2.0)
    rubble(p, hole, 0.55)
    inner, _ = pointed_arch(hole[0], hole[1], hole[3], 16, 0.6)
    outer, _ = pointed_arch(hole[0] - 0.2, hole[1] + 0.2, hole[3] - 0.03, 16, 0.6)
    for a, b, c, d in zip(outer, outer[1:], inner, inner[1:]):
        cx, cz = (a[0] + b[0] + c[0] + d[0]) / 4, (a[1] + b[1] + c[1] + d[1]) / 4
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        box(p, ST, (cx, 0, cz), (math.hypot(b[0] - a[0], b[1] - a[1]) - 0.012, 0.3, 0.19), rot=(0, -ang, 0),
            bevel=0.025, lump=0.004, chips=0.03)
    for x in (hole[0] - 0.1, hole[1] + 0.1):
        z = 0.0
        while z < hole[3] - 0.05:
            h = rnd.choice((0.3, 0.4, 0.5))
            box(p, ST, (x, 0, z + h / 2), (0.2, 0.3, h - 0.012), bevel=0.025, lump=0.004, chips=0.03)
            z += h
    box(p, ST, (1.5, 0, 0.03), (1.0, 0.3, 0.06), bevel=0.02, lump=0.004, chips=0.03)
    p.boxes += [(0, 1.0, -0.12, 0.12, 0, 3), (2.0, 3, -0.12, 0.12, 0, 3), (1.0, 2.0, -0.12, 0.12, 2.1, 3)]


def weapon_rack(p):
    """Standing oak rack with spears, a sword and a shield; front +Y."""
    for x in (-0.55, 0.55):
        box(p, TI, (x, 0, 0.85), (0.1, 0.1, 1.7), bevel=0.02, lump=0.004, chips=0.03)
        box(p, TI, (x, 0, 0.03), (0.1, 0.5, 0.06), bevel=0.015, lump=0.003)
    for z in (0.5, 1.3):
        box(p, TI, (0, 0, z), (1.2, 0.08, 0.08), bevel=0.02, lump=0.004, chips=0.02)
    for i, x in enumerate((-0.4, -0.2, 0.0)):
        cyl(p, TI, (x, 0.06, 0.95), 0.016, 1.9, segs=8, bevel=0.004, lump=0.002, rot=(0.05 * (i - 1), 0, 0))
        ball(p, IR, (x, 0.06, 1.95), (0.025, 0.012, 0.07), segs=8, lump=0)
    box(p, IR, (0.25, 0.07, 1.0), (0.05, 0.015, 0.8), bevel=0.006, lump=0.001, res=0.05)
    box(p, IR, (0.25, 0.07, 0.62), (0.22, 0.03, 0.03), bevel=0.006, lump=0.001)
    cyl(p, TI, (0.42, 0.08, 0.9), 0.24, 0.05, segs=18, bevel=0.01, lump=0.003, rot=(math.pi / 2, 0, 0))
    ball(p, IR, (0.42, 0.115, 0.9), (0.06, 0.03, 0.06), segs=10, lump=0)
    p.boxes.append((-0.65, 0.65, -0.25, 0.25, 0, 2.0))


def armour_stand(p):
    """Wooden stand with a mail shirt, iron helm and a belt; front +Y."""
    box(p, TI, (0, 0, 0.03), (0.6, 0.45, 0.06), bevel=0.015, lump=0.003, chips=0.02)
    cyl(p, TI, (0, 0, 0.85), 0.03, 1.6, segs=10, bevel=0.005, lump=0.002)
    box(p, TI, (0, 0, 1.45), (0.62, 0.05, 0.05), bevel=0.012, lump=0.002)
    ball(p, IR, (0, 0, 1.2), (0.22, 0.13, 0.32), segs=16, lump=0.004, detail_slot=IR)
    for x in (-0.3, 0.3):
        ball(p, IR, (x, 0, 1.36), (0.1, 0.1, 0.1), segs=10, lump=0.003)
    ball(p, IR, (0, 0, 1.62), (0.11, 0.12, 0.13), segs=14, lump=0.003, detail_slot=IR)
    box(p, CL, (0, 0, 1.0), (0.46, 0.28, 0.05), bevel=0.012, lump=0.003)
    p.boxes.append((-0.3, 0.3, -0.22, 0.22, 0, 1.8))


def lectern(p):
    """Carved oak reading stand with an open book; front +Y."""
    box(p, TI, (0, 0, 0.03), (0.5, 0.4, 0.06), bevel=0.015, lump=0.003, chips=0.02)
    cyl(p, TI, (0, 0, 0.55), 0.06, 1.0, r2=0.045, segs=10, bevel=0.01, lump=0.003)
    box(p, TI, (0, 0.02, 1.08), (0.5, 0.38, 0.04), bevel=0.012, lump=0.003, rot=(-0.45, 0, 0))
    box(p, TI, (0, 0.14, 1.02), (0.5, 0.04, 0.05), bevel=0.01, lump=0.002)
    box(p, CL, (0, 0.03, 1.11), (0.36, 0.26, 0.03), bevel=0.008, lump=0.003, rot=(-0.45, 0, 0))
    p.boxes.append((-0.25, 0.25, -0.2, 0.2, 0, 1.25))


def wine_rack(p):
    """Wall-standing timber rack with bottles and a small cask on top; front +Y."""
    for x in (-0.6, 0.6):
        box(p, TI, (x, 0, 0.7), (0.06, 0.3, 1.4), bevel=0.015, lump=0.003, chips=0.02)
    for z in (0.02, 0.5, 0.95, 1.4):
        box(p, TI, (0, 0, z), (1.26, 0.3, 0.05), bevel=0.012, lump=0.003)
    for r, z in enumerate((0.18, 0.66, 1.1)):
        for i in range(5):
            x = -0.48 + 0.24 * i
            cyl(p, GL, (x, 0.02, z), 0.045, 0.28, segs=10, bevel=0.005, lump=0.002, rot=(math.pi / 2, 0, 0))
            cyl(p, GL, (x, 0.19, z), 0.02, 0.07, segs=8, bevel=0.003, lump=0, rot=(math.pi / 2, 0, 0))
    ball(p, TI, (0, 0, 1.64), (0.3, 0.24, 0.2), segs=14, lump=0.004, detail_slot=TI)
    p.boxes.append((-0.65, 0.65, -0.17, 0.17, 0, 1.85))


# ---------------------------------------------------------------- v8 sets: carved, bedroom, library, kitchen, tavern, shop
V = Vector
def _folds(folds, amp, seed):
    ph = seed * 1.7
    return lambda u, v: amp * (math.sin(u * folds * 3.1 + ph) * 0.6 + math.sin(v * folds * 2.3 + ph * 2) * 0.4)

def _carve_front(p, kind, c, w, h, seed, depth=2.6):
    carve_on(p, kind, V(c), V((1, 0, 0)), V((0, 0, 1)), V((0, 1, 0)), w, h, seed=seed, depth=depth)


def wardrobe_carved(p):
    wardrobe(p)
    for x in (-1, 1):
        _carve_front(p, "scroll", (x * 0.27, 0.325, 1.05), 0.22, 0.5, 5 + x, 2.0)
    _carve_front(p, "plait", (0, 0.315, 1.91), 1.1, 0.08, 9, 1.4)


def chest_carved(p):
    chest(p)
    _carve_front(p, "scroll", (0, 0.27, 0.22), 0.55, 0.28, 4)


def dresser_carved(p):
    dresser(p)
    _carve_front(p, "plait", (0, 0.24, 1.88), 1.3, 0.07, 3, 0.6)


def bed_four_poster(p):
    """Carved four-poster with canopy rails, curtains, straw tick, sheet, wool blanket and pillows; foot +Y."""
    for x in (-0.6, 0.6):
        for y in (-1.0, 1.0):
            cyl(p, TI, (x, y, 1.1), 0.05, 2.2, segs=10, bevel=0.01, lump=0.003)
            ball(p, TI, (x, y, 2.25), (0.06, 0.06, 0.07), segs=10, lump=0.002)
    box(p, TI, (0, 0, 0.35), (1.3, 2.1, 0.12), bevel=0.02, lump=0.004, chips=0.03)
    box(p, TI, (0, -1.02, 1.0), (1.3, 0.09, 1.7), bevel=0.02, lump=0.004, chips=0.03)
    box(p, TI, (0, 1.02, 0.55), (1.3, 0.08, 0.4), bevel=0.02, lump=0.004, chips=0.03)
    carve_on(p, "scroll", V((0, -0.96, 1.15)), V((1, 0, 0)), V((0, 0, 1)), V((0, 1, 0)), 1.0, 1.0, seed=2, depth=2.6)
    for y in (-1.0, 1.0):
        box(p, TI, (0, y, 2.15), (1.3, 0.06, 0.06), bevel=0.012, lump=0.002)
    for x in (-0.6, 0.6):
        box(p, TI, (x, 0, 2.15), (0.06, 2.1, 0.06), bevel=0.012, lump=0.002)
    for x in (-0.62, 0.62):
        cloth(p, CL, (x, 0, 1.3), (1.9, 1.7), lambda u, v: 0.05 * math.sin(u * 44 + v * 3) + 0.02 * math.sin(u * 15 + 1.0), 0.015, 0.04, rot=(math.pi / 2, 0, math.pi / 2))
    box(p, CL, (0, 0.05, 0.48), (1.2, 1.9, 0.1), bevel=0.04, lump=0.01)
    cloth(p, CL, (0, 0.35, 0.56), (1.25, 1.3), _folds(5, 0.035, 8), 0.04)
    for x in (-0.3, 0.3):
        ball(p, CL, (x, -0.7, 0.62), (0.28, 0.2, 0.09), segs=12, lump=0.01)
    p.boxes.append((-0.7, 0.7, -1.1, 1.1, 0, 2.3))


def nightstand(p):
    box(p, TI, (0, 0, 0.3), (0.45, 0.38, 0.6), bevel=0.02, lump=0.004, chips=0.03)
    box(p, TI, (0, 0.2, 0.42), (0.36, 0.03, 0.2), bevel=0.01, lump=0.002)
    box(p, IR, (0, 0.23, 0.42), (0.05, 0.02, 0.03), bevel=0.008, lump=0)
    cyl(p, CE, (0, 0, 0.66), 0.045, 0.1, segs=10, bevel=0.005, lump=0.002)
    ball(p, FI, (0, 0, 0.77), (0.02, 0.02, 0.04), segs=8)
    p.boxes.append((-0.23, 0.23, -0.2, 0.2, 0, 0.8))


def washstand(p):
    box(p, TI, (0, 0, 0.8), (0.7, 0.45, 0.05), bevel=0.01, lump=0.003)
    for x in (-0.3, 0.3):
        for y in (-0.18, 0.18):
            box(p, TI, (x, y, 0.4), (0.05, 0.05, 0.8), bevel=0.01, lump=0.003)
    box(p, TI, (0, 0, 0.2), (0.62, 0.38, 0.04), bevel=0.01, lump=0.002)
    cyl(p, CE, (-0.12, 0, 0.88), 0.17, 0.12, r2=0.2, segs=18, bevel=0.01, lump=0.003)
    ball(p, CE, (0.22, 0.05, 0.93), (0.07, 0.07, 0.1), segs=12, lump=0.003)
    p.boxes.append((-0.36, 0.36, -0.24, 0.24, 0, 1.0))


def mirror_standing(p):
    box(p, TI, (0, 0, 0.9), (0.62, 0.05, 1.5), bevel=0.02, lump=0.004, chips=0.02)
    box(p, GL, (0, 0.03, 0.9), (0.48, 0.01, 1.36), bevel=0.003, lump=0)
    for x in (-0.28, 0.28):
        box(p, TI, (x, 0, 0.1), (0.06, 0.45, 0.2), bevel=0.015, lump=0.003)
    p.boxes.append((-0.33, 0.33, -0.23, 0.23, 0, 1.65))


def cradle(p):
    box(p, TI, (0, 0, 0.16), (0.55, 0.9, 0.22), bevel=0.03, lump=0.004, chips=0.02)
    cloth(p, CL, (0, 0, 0.27), (0.46, 0.8), _folds(4, 0.03, 2), 0.04)
    for y in (-0.4, 0.4):
        box(p, TI, (0, y, 0.35), (0.55, 0.04, 0.4), bevel=0.012, lump=0.003)
    for x in (-0.28, 0.28):
        box(p, TI, (x, 0, 0.03), (0.04, 1.0, 0.06), bevel=0.02, lump=0.003)
    p.boxes.append((-0.3, 0.3, -0.5, 0.5, 0, 0.55))


def bookcase_ladder(p):
    """Floor-to-ceiling oak bookcase, 3 m wide, full of books, with a rolling ladder; front +Y."""
    box(p, TI, (0, -0.05, 1.45), (3.0, 0.06, 2.9), bevel=0.01, lump=0.003)
    for x in (-1.5, -0.5, 0.5, 1.5):
        box(p, TI, (x if abs(x) < 1.5 else x * 0.99, 0.15, 1.45), (0.06, 0.4, 2.9), bevel=0.012, lump=0.003, chips=0.02)
    for z in (0.02, 0.5, 0.98, 1.46, 1.94, 2.42, 2.9):
        box(p, TI, (0, 0.15, z), (3.0, 0.4, 0.05), bevel=0.012, lump=0.003)
    for z in (0.5, 0.98, 1.46, 1.94, 2.42):
        x = -1.44
        while x < 1.35:
            w = rnd.uniform(0.03, 0.07); h = rnd.uniform(0.28, 0.42)
            box(p, CL if rnd.random() < 0.7 else RG, (x + w / 2, 0.16, z - 0.025 + h / 2 + 0.0), (w, 0.26, h), bevel=0.006, lump=0.003, res=0.05)
            x += w + rnd.uniform(0, 0.012)
            if rnd.random() < 0.05:
                x += 0.25
    _carve_front(p, "plait", (0, 0.36, 2.9), 2.9, 0.14, 6, 1.8)
    for x in (0.9, 1.1):
        box(p, TI, (x, 0.5, 1.3), (0.04, 0.05, 2.6), bevel=0.01, lump=0.002, rot=(0.12, 0, 0))
    for z in (0.5, 1.0, 1.5, 2.0):
        box(p, TI, (1.0, 0.5 - (z - 1.3) * 0.12, z), (0.22, 0.07, 0.03), bevel=0.006, lump=0.001)
    p.boxes.append((-1.5, 1.5, -0.1, 0.4, 0, 3.0))


def reading_table(p):
    box(p, TI, (0, 0, 0.78), (1.3, 0.7, 0.06), bevel=0.015, lump=0.003, chips=0.02)
    for x in (-0.55, 0.55):
        box(p, TI, (x, 0, 0.38), (0.08, 0.6, 0.76), bevel=0.02, lump=0.004, chips=0.03)
    box(p, TI, (0, 0, 0.2), (1.1, 0.06, 0.06), bevel=0.012, lump=0.002)
    box(p, CL, (0.2, 0.05, 0.83), (0.3, 0.22, 0.04), bevel=0.008, lump=0.003)
    box(p, CL, (0.2, 0.05, 0.87), (0.28, 0.2, 0.04), bevel=0.008, lump=0.003, rot=(0, 0, 0.2))
    cyl(p, IR, (-0.4, 0.1, 0.83), 0.03, 0.12, segs=8, bevel=0.004, lump=0.001)
    ball(p, FI, (-0.4, 0.1, 0.92), (0.014, 0.014, 0.03), segs=8)
    p.boxes.append((-0.65, 0.65, -0.35, 0.35, 0, 0.82))


def globe(p):
    cyl(p, TI, (0, 0, 0.55), 0.04, 1.1, segs=10, bevel=0.008, lump=0.002)
    for a in (0, 2.1, 4.2):
        box(p, TI, (0.16 * math.cos(a), 0.16 * math.sin(a), 0.04), (0.3, 0.05, 0.08), rot=(0, 0, a), bevel=0.012, lump=0.002)
    ball(p, CL, (0, 0, 1.3), (0.3, 0.3, 0.3), segs=20, lump=0.01, detail_slot=CL)
    cyl(p, IR, (0, 0, 1.3), 0.31, 0.012, segs=28, bevel=0.003, lump=0, rot=(math.pi / 2, 0, 0))
    p.boxes.append((-0.32, 0.32, -0.32, 0.32, 0, 1.62))


def scroll_rack(p):
    box(p, TI, (0, 0, 0.55), (0.9, 0.3, 1.1), bevel=0.02, lump=0.004, chips=0.03)
    for r in range(4):
        for c in range(5):
            cyl(p, CL, (-0.34 + 0.17 * c, 0.15, 0.2 + 0.24 * r), 0.045, 0.28, segs=10, bevel=0.004, lump=0.002, rot=(math.pi / 2, 0, 0))
    p.boxes.append((-0.46, 0.46, -0.16, 0.2, 0, 1.12))


def kitchen_table(p):
    box(p, TI, (0, 0, 0.8), (1.8, 0.9, 0.07), bevel=0.02, lump=0.004, chips=0.04)
    for x in (-0.8, 0.8):
        for y in (-0.38, 0.38):
            box(p, TI, (x, y, 0.38), (0.1, 0.1, 0.76), bevel=0.02, lump=0.004, chips=0.03)
    box(p, TI, (0, 0, 0.25), (1.6, 0.06, 0.06), bevel=0.012, lump=0.002)
    ball(p, CL, (-0.4, 0.1, 0.88), (0.2, 0.17, 0.05), segs=12, lump=0.01)
    cyl(p, TI, (0.1, -0.1, 0.87), 0.025, 0.4, segs=8, bevel=0.004, lump=0.002, rot=(0, math.pi / 2, 0.2))
    for i in range(4):
        ball(p, CL, (0.5 + 0.06 * i, 0.15, 0.86), (0.04, 0.04, 0.04), segs=8, lump=0.003)
    p.boxes.append((-0.95, 0.95, -0.48, 0.48, 0, 0.85))


def pot_rack(p):
    """Hanging iron ring with pots and ladles; pivot at ceiling hook, drops 1.0 m."""
    cyl(p, IR, (0, 0, -0.5), 0.015, 1.0, segs=6, bevel=0.002, lump=0)
    cyl(p, IR, (0, 0, -1.0), 0.42, 0.025, segs=28, bevel=0.004, lump=0, rot=(0, 0, 0))
    for i in range(6):
        a = math.tau * i / 6
        x, y = 0.4 * math.cos(a), 0.4 * math.sin(a)
        cyl(p, IR, (x, y, -1.12), 0.07, 0.14, r2=0.09, segs=12, bevel=0.006, lump=0.002)
        cyl(p, IR, (x, y, -1.03), 0.01, 0.08, segs=6, bevel=0.002, lump=0)
    p.boxes.append((-0.5, 0.5, -0.5, 0.5, -1.25, 0))


def cupboard_dish(p):
    box(p, TI, (0, 0, 0.9), (1.2, 0.45, 1.8), bevel=0.02, lump=0.004, chips=0.03)
    for z in (0.5, 1.0, 1.5):
        box(p, TI, (0, 0.05, z), (1.12, 0.36, 0.03), bevel=0.008, lump=0.002)
    for z in (0.58, 1.08, 1.58):
        for i in range(5):
            cyl(p, CE, (-0.4 + 0.2 * i, 0.2, z), 0.08, 0.02, segs=14, bevel=0.003, lump=0.001, rot=(math.pi / 2 - 0.2, 0, 0))
    box(p, TI, (0, 0.24, 0.25), (1.12, 0.03, 0.46), bevel=0.01, lump=0.002)
    p.boxes.append((-0.62, 0.62, -0.24, 0.26, 0, 1.85))


def butter_churn(p):
    cyl(p, TI, (0, 0, 0.35), 0.19, 0.7, r2=0.14, segs=16, bevel=0.01, lump=0.003)
    for z in (0.1, 0.4, 0.6):
        cyl(p, IR, (0, 0, z), 0.19 - z * 0.07, 0.03, segs=16, bevel=0.005, lump=0.001)
    cyl(p, TI, (0, 0, 0.9), 0.02, 0.8, segs=8, bevel=0.004, lump=0.002)
    cyl(p, TI, (0, 0, 1.28), 0.04, 0.12, segs=8, rot=(0, math.pi / 2, 0))
    p.boxes.append((-0.2, 0.2, -0.2, 0.2, 0, 1.3))


def spit_roast(p):
    """Iron spit with a roast on it, for Hearth_Cooking; pivot at floor centre, spans x -0.6..0.6."""
    for x in (-0.6, 0.6):
        box(p, IR, (x, 0, 0.4), (0.04, 0.04, 0.8), bevel=0.008, lump=0.001)
        box(p, IR, (x, 0, 0.02), (0.04, 0.3, 0.04), bevel=0.008, lump=0.001)
    cyl(p, IR, (0, 0, 0.7), 0.015, 1.3, segs=8, bevel=0.002, lump=0, rot=(0, math.pi / 2, 0))
    ball(p, CL, (0, 0, 0.7), (0.3, 0.14, 0.13), segs=14, lump=0.012, detail_slot=CL)
    cyl(p, IR, (0.6, 0.1, 0.7), 0.02, 0.18, segs=6, rot=(0, 0, 0))
    p.boxes.append((-0.65, 0.65, -0.16, 0.16, 0, 0.85))


def bar_counter(p):
    """Tavern bar, 3 m long, 1.1 m high, carved front and a brass foot rail; customers on +Y."""
    box(p, TI, (0, -0.1, 0.55), (3.0, 0.7, 1.1), bevel=0.025, lump=0.005, chips=0.04)
    box(p, TI, (0, -0.1, 1.12), (3.1, 0.85, 0.07), bevel=0.02, lump=0.004, chips=0.03)
    for x in (-0.75, 0.75):
        _carve_front(p, "scroll", (x, 0.26, 0.58), 1.3, 0.8, 7 + int(x * 2))
    cyl(p, IR, (0, 0.4, 0.15), 0.03, 3.0, segs=10, bevel=0.004, lump=0.001, rot=(0, math.pi / 2, 0))
    for x in (-1.4, 1.4):
        box(p, IR, (x, 0.35, 0.1), (0.04, 0.12, 0.2), bevel=0.006, lump=0)
    for i in range(5):
        cyl(p, CE, (-1.0 + 0.5 * i, -0.2, 1.2), 0.04, 0.1, segs=10, bevel=0.004, lump=0.001)
    p.boxes.append((-1.55, 1.55, -0.55, 0.38, 0, 1.17))


def barstool(p):
    cyl(p, TI, (0, 0, 0.62), 0.17, 0.06, segs=16, bevel=0.012, lump=0.003)
    for a in (0.3, 2.4, 4.5):
        cyl(p, TI, (0.1 * math.cos(a), 0.1 * math.sin(a), 0.3), 0.022, 0.62, segs=8, bevel=0.004, lump=0.002)
    cyl(p, IR, (0, 0, 0.22), 0.14, 0.015, segs=16, bevel=0.003, lump=0)
    p.boxes.append((-0.18, 0.18, -0.18, 0.18, 0, 0.67))


def keg_rack(p):
    """Timber rack stacking four casks with taps; front +Y."""
    for x in (-0.5, 0.5):
        box(p, TI, (x, 0, 0.7), (0.08, 0.7, 1.4), bevel=0.02, lump=0.004, chips=0.03)
    for z in (0.02, 0.7, 1.4):
        box(p, TI, (0, 0, z), (1.1, 0.7, 0.06), bevel=0.012, lump=0.003)
    for r, z in enumerate((0.33, 1.05)):
        for x in (-0.25, 0.25):
            ball(p, TI, (x, 0, z + 0.05), (0.2, 0.3, 0.21), segs=16, lump=0.004, detail_slot=TI)
            cyl(p, IR, (x, 0.2, z), 0.02, 0.1, segs=8, bevel=0.003, lump=0, rot=(math.pi / 2, 0, 0))
            for yy in (-0.14, 0.14):
                cyl(p, IR, (x, yy, z + 0.05), 0.205 - abs(yy) * 0.1, 0.02, segs=14, bevel=0.003, lump=0, rot=(math.pi / 2, 0, 0))
    p.boxes.append((-0.56, 0.56, -0.36, 0.36, 0, 1.45))


def tavern_sign(p):
    """Painted board on an iron bracket; pivot at the wall face."""
    box(p, IR, (0, 0.45, 0.0), (0.04, 0.9, 0.04), bevel=0.008, lump=0.001)
    box(p, IR, (0, 0.2, -0.2), (0.03, 0.03, 0.4), bevel=0.006, lump=0, rot=(0.6, 0, 0))
    for y in (0.25, 0.75):
        cyl(p, IR, (0, y, -0.04), 0.012, 0.1, segs=6, bevel=0.002, lump=0)
    box(p, TI, (0, 0.5, -0.38), (0.05, 0.6, 0.45), bevel=0.012, lump=0.003, chips=0.02)
    ball(p, GL, (0, 0.54, -0.38), (0.03, 0.2, 0.2), segs=14, lump=0.003)
    p.boxes.append((-0.05, 0.05, 0, 0.85, -0.65, 0.05))


def shop_counter(p):
    """Shop counter, 2 m wide, 1 m high, with a shelf behind and a hatch; customers on +Y."""
    box(p, TI, (0, 0, 0.5), (2.0, 0.6, 1.0), bevel=0.02, lump=0.004, chips=0.04)
    box(p, TI, (0, 0.02, 1.03), (2.1, 0.7, 0.06), bevel=0.015, lump=0.003, chips=0.03)
    _carve_front(p, "plait", (0, 0.31, 0.9), 1.9, 0.08, 4, 0.6)
    for x in (-0.5, 0.5):
        box(p, TI, (x, 0.31, 0.45), (0.8, 0.03, 0.6), bevel=0.01, lump=0.002)
    p.boxes.append((-1.05, 1.05, -0.33, 0.35, 0, 1.07))


def scales_balance(p):
    cyl(p, IR, (0, 0, 0.16), 0.02, 0.32, segs=8, bevel=0.003, lump=0)
    box(p, IR, (0, 0, 0.32), (0.4, 0.015, 0.015), bevel=0.003, lump=0)
    for x in (-0.2, 0.2):
        cyl(p, IR, (x, 0, 0.2), 0.08, 0.012, segs=14, r2=0.1, bevel=0.002, lump=0, rot=(0, 0, 0))
        cyl(p, IR, (x, 0, 0.26), 0.002, 0.12, segs=4, bevel=0, lump=0)
    box(p, IR, (0, 0, 0.01), (0.14, 0.1, 0.02), bevel=0.004, lump=0)
    p.boxes.append((-0.25, 0.25, -0.1, 0.1, 0, 0.35))


def cloth_bolts(p):
    """Rack of fabric rolls on a stand; front +Y."""
    for x in (-0.45, 0.45):
        box(p, TI, (x, 0, 0.7), (0.06, 0.4, 1.4), bevel=0.012, lump=0.003)
    for r in range(3):
        for c in range(3):
            cyl(p, CL if (r + c) % 2 else RG, (-0.28 + 0.28 * c, 0.0, 0.25 + 0.4 * r), 0.1, 0.8, segs=14, bevel=0.01, lump=0.004, rot=(0, math.pi / 2, 0)) if False else \
            cyl(p, CL if (r + c) % 2 else RG, (-0.28 + 0.28 * c, 0.0, 0.3 + 0.38 * r), 0.1, 0.18, segs=14, bevel=0.01, lump=0.004, rot=(math.pi / 2, 0, 0))
    p.boxes.append((-0.5, 0.5, -0.22, 0.22, 0, 1.45))


def display_table(p):
    box(p, TI, (0, 0, 0.72), (1.2, 0.8, 0.05), bevel=0.012, lump=0.003, chips=0.02)
    box(p, TI, (0, 0, 0.84), (1.2, 0.8, 0.02), bevel=0.01, lump=0.002, rot=(0, 0, 0)) if False else None
    for x in (-0.55, 0.55):
        for y in (-0.33, 0.33):
            box(p, TI, (x, y, 0.35), (0.06, 0.06, 0.7), bevel=0.012, lump=0.003)
    for i in range(5):
        ball(p, CE, (-0.4 + 0.2 * i, 0.0, 0.8), (0.07, 0.07, 0.1), segs=10, lump=0.004)
    cyl(p, IR, (0.0, 0.25, 0.77), 0.1, 0.03, segs=12, bevel=0.004, lump=0.001)
    p.boxes.append((-0.62, 0.62, -0.42, 0.42, 0, 0.8))


PIECES = {
    # walls
    "Wall_Plain": wall_plain, "Wall_Window": wall_window, "Wall_Door": wall_door, "Door_Leaf": door_leaf,
    "Wall_Arch_Stone": wall_arch_stone, "Wall_Panelled": wall_panelled,
    "Wall_Stone": wall_stone, "Vault_Bay_3m": vault_bay, "Truss_Bay_6m": truss_6m, "Truss_Bay_3m": truss_3m, "String_Course_3m": string_course, "Pier_Stone": pier_stone, "Wall_Rubble_Window_Tall": wall_rubble_window_tall, "Vault_Bay_6m": vault_bay_6m, "Balcony_3m": balcony, "Balcony_Corner": balcony_corner, "Wall_Rubble": wall_rubble, "Wall_Rubble_Plastered": wall_rubble_plastered, "Wall_Rubble_Patched": wall_rubble_patched, "Wall_Rubble_Window": wall_rubble_window, "Wall_Rubble_Arch": wall_rubble_arch, "Floor_Plank_Worn": floor_worn, "Wall_Stone_Door": wall_stone_door, "Post_Corner": corner_post,
    # floors, ceilings, beams
    "Floor_Plank": floor_plank, "Floor_Stairwell": floor_stairwell, "Floor_Flagstone": floor_flagstone,
    "Ceiling_Beams": ceiling_beams, "Truss_Open": truss_open, "Beam_Tie": beam_tie, "Post_3m": post_3m,
    # stairs
    "Stair_Straight": stair_straight, "Stair_L_Turn": stair_l_turn, "Stair_Spiral_Stone": stair_spiral_stone, "Stair_Grand": stair_grand, "Stair_Castle": stair_castle, "Floor_Opening_Grand": floor_opening_grand, "Floor_Opening_L": floor_opening_l, "Floor_Spiral_Opening": floor_spiral_opening, "Loft_Half_Floor": loft_half_floor, "Wall_Castle_Thick": wall_castle_thick, "Wall_Castle_Arrow_Slit": wall_castle_arrow_slit, "Wall_Castle_Portcullis": wall_castle_portcullis, "Throne_Dais": throne_dais, "Torch_Sconce": torch_sconce, "Floor_Castle_Slab": floor_castle_slab, "Stair_Landing": stair_landing, "Ladder_3m": ladder, "Banister_3m": banister,
    "Wall_Rubble_Door": wall_rubble_door, "Weapon_Rack": weapon_rack, "Armour_Stand": armour_stand, "Lectern": lectern, "Wine_Rack": wine_rack,
    "Wardrobe_Carved": wardrobe_carved, "Chest_Carved": chest_carved, "Dresser_Carved": dresser_carved, "Bed_Four_Poster": bed_four_poster, "Nightstand": nightstand, "Washstand": washstand, "Mirror_Standing": mirror_standing, "Cradle": cradle, "Bookcase_Ladder": bookcase_ladder, "Reading_Table": reading_table, "Globe": globe, "Scroll_Rack": scroll_rack, "Kitchen_Table": kitchen_table, "Pot_Rack": pot_rack, "Cupboard_Dish": cupboard_dish, "Butter_Churn": butter_churn, "Spit_Roast": spit_roast, "Bar_Counter": bar_counter, "Barstool": barstool, "Keg_Rack": keg_rack, "Tavern_Sign": tavern_sign, "Shop_Counter": shop_counter, "Scales_Balance": scales_balance, "Cloth_Bolts": cloth_bolts, "Display_Table": display_table,
    # hearths
    "Hearth_Stone": hearth_stone, "Hearth_Cooking": hearth_cooking,
    # furniture
    "Table_Long": table_long, "Table_Round": table_round, "Bench_Long": bench, "Stool": stool, "Chair": chair,
    "Chair_Lord": armchair, "Bed_Double": bed_double, "Bed_Cot": bed_cot, "Chest": chest, "Wardrobe": wardrobe,
    "Dresser": dresser, "Bookshelf": bookshelf, "Shelf_Wall": shelf_wall, "Desk_Writing": desk,
    # clutter and lighting
    "Barrel": barrel, "Crate": crate, "Sack": sack, "Basket": basket, "Bucket": bucket, "Broom": broom,
    "Cauldron": cauldron, "Tableware_Tray": tableware, "Books_Pile": books_pile,
    "Candle_Stand": candle_stand, "Chandelier_Wheel": chandelier, "Sconce_Wall": sconce, "Lantern_Hanging": lantern,
    "Tapestry_Wall": tapestry, "Rug_Large": rug_large, "Rug_Round": rug_round, "Pelt_Rug": hearth_rug_pelt, "Chandelier_Grand": chandelier_grand, "Shield_Wall": shield_wall, "Banner_Hanging": banner_hanging, "Onion_String": onion_string, "Fruit_Bowl": fruit_bowl, "Candle_Cluster": candle_cluster, "Herb_Bundle": herb_bundle, "Straw_Bale": straw_bale, "Plant_Pot": plant_pot,
}
