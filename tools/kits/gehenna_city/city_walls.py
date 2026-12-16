"""Gehenna CITY walls: 4 m wide house fronts, one storey (4 m) tall, in black marble. Same grid and pivot as the castle kit:
walls run along X, pivot at the middle of the foot, weather side -y, room side +y, so houses and castle pieces butt together."""
from glib import *
from pieces_wall import shell, arch_ring, lancet_window, window_fill, FRONT, ROOM, CORE
from pieces_tower import masonry_box, lump
from pieces_roof import ridge_roll

HC = 4.0                                   # storey height of a town house
F0 = Frame((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))      # plane in the wall middle, depth towards the room


def solid(P, Wd=4.0, Ht=HC):
    P.col_box(-Wd / 2, -0.5, 0, Wd / 2, 0.4, Ht)


def lantern(P, x, y, z, arm=None):
    """Iron wall lantern with a glowing core; (x, y, z) is where the arm leaves the wall."""
    ay = y - (arm if arm is not None else 0.38)
    P.box(x - 0.04, y - 0.02, z - 0.1, x + 0.04, y + 0.06, z + 0.4, 'metal', bevel=0.01)
    P.sweep([Vector((x, y, z + 0.18)), Vector((x, y - 0.2, z + 0.26)), Vector((x, ay, z + 0.22))],
            [(0.022 * math.cos(2 * math.pi * k / 5), 0.022 * math.sin(2 * math.pi * k / 5)) for k in range(5)], 'metal')
    P.box(x - 0.1, ay - 0.1, z + 0.0, x + 0.1, ay + 0.1, z + 0.04, 'metal', bevel=0.01)
    P.box(x - 0.075, ay - 0.075, z + 0.04, x + 0.075, ay + 0.075, z + 0.3, 'glow', bevel=0.005)
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.box(x + sx * 0.09 - 0.012, ay + sy * 0.09 - 0.012, z + 0.04, x + sx * 0.09 + 0.012, ay + sy * 0.09 + 0.012, z + 0.32, 'metal')
    P.cone((x, ay), 0.15, z + 0.32, z + 0.5, 'metal', n=4)
    P.spike((x, ay, z + 0.49), (x, ay, z + 0.62), 0.02, 'metal', 0.0, n=4)


def door_fill(P, O, inset=0.0):
    """Plank door in a pointed opening with iron straps and studs."""
    shape = O.buffer(-0.035)
    x0, z0, x1, z1 = shape.bounds
    fr = Frame((0, -0.03 + inset, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))
    n = int((x1 - x0) / 0.2)
    wb = (x1 - x0) / n
    for i in range(n):
        for q in polys_of(shape.intersection(sbox(x0 + i * wb + 0.006, 0, x0 + (i + 1) * wb - 0.006, 9)), 1e-3):
            P._new_part()
            P.prism(rings(q.simplify(0.003)), fr, 0, 0.09 + P.r.uniform(0, 0.012), 'wood', bevel=0.008)
    for zz in (0.45, 1.25, 2.0):
        if zz < z1 - 0.3:
            P.box(x0 + 0.02, -0.08, zz, x1 - 0.02, -0.055, zz + 0.12, 'metal', bevel=0.008)
            for k in range(6):
                P.spike((x0 + 0.12 + k * (x1 - x0 - 0.24) / 5, -0.08, zz + 0.06), (x0 + 0.12 + k * (x1 - x0 - 0.24) / 5, -0.105, zz + 0.06), 0.022, 'metal', 0.012, n=5)
    P.cyl((0, -0.07), 0.001, 0, 0.001, 'metal', n=3) if False else None
    ring_c = ((x0 + x1) / 2 + (x1 - x0) * 0.28, -0.1, 1.15)
    P.cyl((ring_c[0], ring_c[1]), 0.06, ring_c[2] - 0.06, ring_c[2] + 0.06, 'metal', n=8)


def lit_fill(P, O, lights, lit=True):
    """window_fill plus a warm lit pane a little behind the glass (people are home)."""
    window_fill(P, O, lights)
    if lit:
        for q in polys_of(lights.buffer(0.0), 1e-4):
            P.prism(rings(q.simplify(0.003)), Frame((0, 0.12, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 0.02, 'glow', shade=0.55)


def hall_wall(P, Wd, Ht, openings, **kw):
    return shell(P, openings, Wd=Wd, Ht=Ht, **kw)


# ---------------------------------------------------------------- house fronts
def wall_plain():
    P = Piece('SM_GehC_Wall_Plain_4m', 201)
    shell(P, Wd=4.0, Ht=HC)
    solid(P)
    return P


def wall_portal():
    P = Piece('SM_GehC_Wall_Portal_4m', 202)
    O = pointed(-0.75, 0.75, 0, 1.5, r=1.6)
    shell(P, [O], Wd=4.0, Ht=HC)
    door_fill(P, O)
    for s in (-1, 1):
        P.cyl((s * 1.0, -0.5), 0.07, 0.3, 2.45, 'trim', n=10)
        P.cyl((s * 1.0, -0.5), 0.11, 0.0, 0.3, 'trim', n=10)
        P.cyl((s * 1.0, -0.5), 0.1, 2.45, 2.58, 'trim', n=10)
    lantern(P, 1.5, -0.4, 2.1)
    P.col_box(-2, -0.5, 0, -0.75, 0.4, HC)
    P.col_box(0.75, -0.5, 0, 2, 0.4, HC)
    P.col_box(-0.75, -0.5, 2.7, 0.75, 0.4, HC)
    P.col_box(-0.75, -0.2, 0, 0.75, 0.1, 2.7)
    return P


def wall_window_twin():
    P = Piece('SM_GehC_Wall_Window_Twin_4m', 203)
    O, lights = lancet_window(P, 0, 0.8, 2, 0.45, 0.2, zs=1.6)
    shell(P, [O], Wd=4.0, Ht=HC)
    lit_fill(P, O, lights)
    P.box(-0.95, -0.55, 0.7, 0.95, -0.38, 0.8, 'trim', bevel=0.02)
    for s in (-1, 1):                                              # little corbels under the sill
        P.spike((s * 0.7, -0.4, 0.7), (s * 0.7, -0.52, 0.5), 0.07, 'trim', 0.03, n=4)
    solid(P)
    return P


def wall_window_tall():
    P = Piece('SM_GehC_Wall_Window_Tall_4m', 204)
    O, lights = lancet_window(P, 0, 0.5, 1, 0.8, 0.0, zs=1.8)
    shell(P, [O], Wd=4.0, Ht=HC)
    lit_fill(P, O, lights)
    for s in (-1, 1):                                              # iron shutter hooks and a folded timber shutter each side
        P.box(s * 0.78 - 0.02, -0.46, 0.6, s * 0.78 + 0.02, -0.4, 2.0, 'metal', bevel=0.005)
        P.box(s * 0.92 - 0.05, -0.5, 0.5, s * 0.92 + 0.05, -0.4, 2.2, 'wood', bevel=0.01)
    solid(P)
    return P


def wall_shopfront():
    """A broad arched shop window with bulkhead panels, timber glazing, display board, sign bracket and a lamp."""
    P = Piece('SM_GehC_Wall_Shopfront_4m', 205)
    O = pointed(-1.2, 1.2, 0.0, 1.4, r=1.3)
    shell(P, [O], Wd=4.0, Ht=HC)
    for i in range(4):                                             # bulkhead panels
        x = -1.15 + i * 0.58
        P.box(x, -0.06, 0.04, x + 0.54, 0.04, 0.84, 'wood', bevel=0.012)
        P.box(x + 0.07, -0.085, 0.12, x + 0.47, -0.06, 0.76, 'wood', bevel=0.01)
    for x in (-1.2, -0.04, 1.12):
        P.box(x, -0.08, 0.0, x + 0.08, 0.08, 1.45, 'wood', bevel=0.01)
    P.box(-1.2, -0.08, 1.4, 1.2, 0.08, 1.5, 'wood', bevel=0.01)
    glass = O.buffer(-0.02).intersection(sbox(-2, 0.88, 2, 9))
    for q in polys_of(glass, 1e-3):
        P._new_part(); P.prism(rings(q.simplify(0.003)), Frame((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), -0.01, 0.01, 'glass')
    for x in (-0.6, 0.6):
        P.box(x - 0.015, -0.06, 0.88, x + 0.015, 0.06, 1.4, 'wood')
    for k in range(1, 5):                                          # fan of glazing bars in the arch
        a = math.pi * k / 5
        P.spike((0, 0.0, 1.5), (math.cos(a) * 1.15, 0.0, 1.5 + math.sin(a) * 1.15), 0.014, 'wood', 0.014, n=5)
    P.box(-1.4, -0.62, 0.88, 1.4, -0.4, 0.98, 'wood', bevel=0.02)                 # display board
    for s in (-1, 1):
        P.spike((s * 1.25, -0.4, 0.88), (s * 1.25, -0.6, 0.55), 0.045, 'metal', 0.02, n=5)
    # hanging sign on an iron bracket
    P.sweep([Vector((1.84, -0.4, 3.0)), Vector((1.84, -0.7, 3.12)), Vector((1.84, -1.05, 3.05))],
            [(0.025 * math.cos(2 * math.pi * k / 5), 0.025 * math.sin(2 * math.pi * k / 5)) for k in range(5)], 'metal')
    P.box(1.8, -1.0, 2.35, 1.88, -0.45, 2.95, 'wood', bevel=0.02)
    P.box(1.795, -0.99, 2.82, 1.885, -0.46, 2.84, 'metal')
    lantern(P, -1.75, -0.4, 2.4, arm=0.3)
    P.col_box(-2, -0.5, 0, -1.2, 0.4, HC); P.col_box(1.2, -0.5, 0, 2, 0.4, HC); P.col_box(-1.2, -0.5, 2.7, 1.2, 0.4, HC)
    P.col_box(-1.2, -0.2, 0, 1.2, 0.1, 2.7)
    return P


def _face(P, p0, p1, z0, h, openings, ex_open=0.3):
    """One face of a bay: masonry panel standing on the segment p0->p1 (plan), height h, with openings given in local (u, v)."""
    d = (Vector(p1) - Vector(p0))
    L = d.length
    d /= L
    nrm = Vector((d.y, -d.x, 0))
    fr = Frame((p0[0], p0[1], z0), Vector((d.x, d.y, 0)), (0, 0, 1), nrm)
    region = sbox(0, 0, L, h)
    for o in openings(L):
        region = region.difference(o)
    P.masonry(region, fr, 0, ex_open, 'marble', courses=(0.3, 0.45), widths=(0.45, 0.8), tilt=0.008)
    return fr, L


def wall_oriel():
    """A bay window in a wall: three corbelled faces with lancet lights, a stepped underside and a pierced cap."""
    P = Piece('SM_GehC_Wall_Oriel_4m', 206)
    O = sbox(-0.85, 0.7, 0.85, 2.9)
    shell(P, [O], Wd=4.0, Ht=HC, ring=False)
    A, B, C, D = (-0.95, -0.4), (-0.6, -1.2), (0.6, -1.2), (0.95, -0.4)
    zb, hb = 0.75, 2.45
    for (p0, p1) in ((A, B), (B, C), (C, D)):
        def ops(L, p0=p0):
            w = min(0.55, L * 0.55)
            return [pointed(L / 2 - w / 2, L / 2 + w / 2, 0.45, 1.35, r=w * 0.9)]
        fr, L = _face(P, p0, p1, zb, hb, ops)
        w = min(0.55, L * 0.55)
        lo = ops(L)[0]
        for q in polys_of(lo.buffer(0.01), 1e-4):
            P._new_part(); P.prism(rings(q.simplify(0.003)), Frame(fr(0, 0, 0.12), fr.ex, fr.ey, fr.ez), -0.02, 0.02, 'glass')
        for q in polys_of(lo.buffer(0.06).difference(lo), 1e-4):
            P._new_part(); P.prism(rings(q.simplify(0.003)), fr, 0.28, 0.36, 'trim', bevel=0.012)
    plan = Polygon([A, B, C, D, (0.95, -0.2), (-0.95, -0.2)])
    for i in range(4):                                             # stepped, tapering underside
        q = plan.buffer(0.0 - 0.0).buffer(-0.07 * i, join_style=2)
        if q.is_empty:
            continue
        for p in polys_of(q, 1e-3):
            P._new_part(); P.prism(rings(p), Frame((0, 0, zb - 0.1 * (i + 1)), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, 0.1, 'trim', bevel=0.012)
    P.spike((0, -0.9, zb - 0.4), (0, -1.0, zb - 0.9), 0.1, 'trim', 0.0, n=6)
    top = zb + hb
    for p in polys_of(plan.buffer(0.08, join_style=2), 1e-3):
        P._new_part(); P.prism(rings(p), Frame((0, 0, top), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, 0.14, 'trim', bevel=0.02)
    for i, pt in enumerate((A, B, C, D)):                          # crenel pinnacles
        P.spike((pt[0], pt[1], top + 0.14), (pt[0], pt[1], top + 0.62), 0.07, 'trim', 0.0, n=4)
    P.col_box(-0.95, -1.25, 0.7, 0.95, -0.3, 3.25)
    solid(P)
    return P


def wall_balcony():
    """Door onto a corbelled stone balcony with a pierced balustrade. The floor of the room is at z = 0 on this storey."""
    P = Piece('SM_GehC_Wall_Balcony_4m', 207)
    O = pointed(-0.7, 0.7, 0.0, 1.55, r=1.5)
    shell(P, [O], Wd=4.0, Ht=HC, plinth=False)
    for q in polys_of(O.buffer(-0.02), 1e-3):
        P._new_part(); P.prism(rings(q.simplify(0.003)), Frame((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), -0.01, 0.01, 'glass')
    P.box(-0.025, -0.06, 0.0, 0.025, 0.06, 2.9, 'wood')
    for zz in (0.8, 1.6):
        P.box(-0.7, -0.05, zz, 0.7, 0.05, zz + 0.045, 'wood')
    D = 1.0
    slab = Polygon([(-1.4, -0.4), (1.4, -0.4), (1.4, -0.4 - D + 0.35), (1.05, -0.4 - D), (-1.05, -0.4 - D), (-1.4, -0.4 - D + 0.35)])
    P._new_part(); P.prism(rings(slab), Frame((0, 0, -0.25), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, 0.25, 'trim', bevel=0.025)
    for k in range(4):
        q = slab.buffer(-0.05 * (k + 1), join_style=2)
        if not q.is_empty:
            P._new_part(); P.prism(rings(q.simplify(0.005)), Frame((0, 0, -0.25 - 0.1 * (k + 1)), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, 0.1, 'trim', bevel=0.012)
    P.spike((0, -0.4 - D + 0.05, -0.75), (0, -0.4 - D + 0.05, -1.35), 0.12, 'trim', 0.0, n=6)
    pts = [(-1.4, -0.4), (-1.4, -0.4 - D + 0.35), (-1.05, -0.4 - D), (1.05, -0.4 - D), (1.4, -0.4 - D + 0.35), (1.4, -0.4)]
    for (a, b) in zip(pts, pts[1:]):                               # balustrade: pierced tracery panels between posts
        a, b = Vector(a), Vector(b)
        d = (b - a); L = d.length; d /= L
        nrm = Vector((d.y, -d.x, 0))
        fr = Frame((a.x, a.y, 0), Vector((d.x, d.y, 0)), (0, 0, 1), nrm)
        n = max(1, int(L / 0.45))
        wcell = L / n
        reg = sbox(0.0, 0.0, L, 0.92)
        for i in range(n):
            reg = reg.difference(pointed(i * wcell + 0.07, (i + 1) * wcell - 0.07, 0.18, 0.5, r=wcell * 0.5))
        for q in polys_of(reg, 1e-3):
            P._new_part(); P.prism(rings(q.simplify(0.004)), fr, -0.06, 0.06, 'trim', bevel=0.012)
    for p in pts:
        P.box(p[0] - 0.09, p[1] - 0.09, 0.0, p[0] + 0.09, p[1] + 0.09, 1.1, 'trim', bevel=0.02)
        P.spike((p[0], p[1], 1.1), (p[0], p[1], 1.4), 0.07, 'trim', 0.0, n=4)
    P.col_box(-1.4, -1.4, -0.3, 1.4, -0.4, 0.05)
    P.col_box(-1.4, -1.4, 0.05, 1.4, -1.3, 1.1)
    P.col_box(-2, -0.5, 0, -0.7, 0.4, HC); P.col_box(0.7, -0.5, 0, 2, 0.4, HC); P.col_box(-0.7, -0.5, 2.9, 0.7, 0.4, HC)
    return P


# ---------------------------------------------------------------- corners, bartizan, arches
def corner_pier():
    """Square quoin pier that hides the seam where two house walls meet at a corner. Node at the middle."""
    P = Piece('SM_GehC_Corner_Pier_4m', 211)
    masonry_box(P, -0.6, -0.6, 0, 0.6, 0.6, 0.9, depth=0.3)
    P.box(-0.68, -0.68, 0.0, 0.68, 0.68, 0.45, 'trim', bevel=0.04)
    masonry_box(P, -0.58, -0.58, 0.9, 0.58, 0.58, 3.55)
    P.box(-0.7, -0.7, 2.46, 0.7, 0.7, 2.58, 'trim', bevel=0.025)
    P.box(-0.72, -0.72, 3.55, 0.72, 0.72, 4.0, 'trim', bevel=0.04)
    P.box(-0.66, -0.66, 3.4, 0.66, 0.66, 3.55, 'marble', bevel=0.02)
    P.col_box(-0.72, -0.72, 0, 0.72, 0.72, HC)
    return P


def bartizan():
    """A square corner turret on a stepped corbel; node at the wall corner, it hangs out towards (+x, -y). Put a Roof_Hip_Turret on top."""
    P = Piece('SM_GehC_Bartizan_Corner', 212)
    cx, cy, hw = 0.45, -0.45, 0.8
    for k in range(5):                                            # corbel: five tapering steps
        a = hw - 0.12 * (4 - k) - 0.0
        P.box(cx - a, cy - a, 0.0 + 0.16 * k, cx + a, cy + a, 0.16 * (k + 1), 'trim', bevel=0.02)
    P.spike((cx + 0.35, cy - 0.35, 0.0), (cx + 0.05, cy - 0.05, 0.7), 0.12, 'trim', 0.12, n=4)
    masonry_box(P, cx - hw, cy - hw, 0.8, cx + hw, cy + hw, 3.2, depth=0.28, skin=0.1)
    for s in (-1, 1):                                             # lancet slits on the two outer faces
        P.box(cx + hw - 0.02, cy - 0.07, 1.7, cx + hw + 0.04, cy + 0.07, 2.7, 'glow', bevel=0.005)
        P.box(cx - 0.07, cy - hw - 0.04, 1.7, cx + 0.07, cy - hw + 0.02, 2.7, 'glow', bevel=0.005)
        break
    P.box(cx - hw - 0.1, cy - hw - 0.1, 3.2, cx + hw + 0.1, cy + hw + 0.1, 3.45, 'trim', bevel=0.03)
    P.col_box(cx - hw, cy - hw, 0, cx + hw, cy + hw, 3.45)
    return P


def arch_lane(name, Wd, Ht, ow, zs, r, seed, lamp=True):
    P = Piece(name, seed)
    O = pointed(-ow / 2, ow / 2, 0, zs, r=r)
    shell(P, [O], Wd=Wd, Ht=Ht)
    top = zs + arch_height(ow, r)
    P.spike((0, -0.45, top + 0.22), (0, -0.55, top + 0.5), 0.1, 'trim', 0.0, n=4)      # keystone drop
    for s in (-1, 1):                                             # hood-mould stops: little carved demon heads
        lump(P, (s * (ow / 2 + 0.1), -0.45, zs + 0.2), (0.12, 0.12, 0.14), mat='trim', amp=0.3, n=(8, 6))
    if lamp:
        lantern(P, ow / 2 + 0.55, -0.4, 1.9)
    P.col_box(-Wd / 2, -0.5, 0, -ow / 2, 0.4, Ht); P.col_box(ow / 2, -0.5, 0, Wd / 2, 0.4, Ht)
    P.col_box(-ow / 2, -0.5, top - 0.3, ow / 2, 0.4, Ht)
    return P


def lane_arch():
    return arch_lane('SM_GehC_Arch_Lane_6m', 6.0, 6.0, 4.0, 2.8, 2.2, 221)


def alley_arch():
    return arch_lane('SM_GehC_Arch_Alley_4m', 4.0, HC, 2.4, 1.7, 1.4, 222)


# ---------------------------------------------------------------- chapel
def chapel_facade():
    """Gabled chapel front, 8 m wide: great portal, rose window, flanking lancets, bell-gable with a bell and an iron cross."""
    P = Piece('SM_GehC_Chapel_Facade_8m', 231)
    Wd, Ht = 8.0, 7.5
    portal = pointed(-1.1, 1.1, 0, 2.6, r=2.3)
    rose = circle(0, 5.9, 0.85)
    side = []
    for s in (-1, 1):
        O, lights = lancet_window(P, s * 2.95, 0.9, 1, 0.55, 0.0, zs=2.5, oculus=False)
        side.append((O, lights))
    shell(P, [portal, rose] + [o for o, _ in side], Wd=Wd, Ht=Ht, ring=False)
    arch_ring(P, portal, 0.34)
    for O, lights in side:
        arch_ring(P, O)
        window_fill(P, O, lights)
    for q in polys_of(rose.buffer(0.1).difference(rose), 1e-4):
        P._new_part(); P.prism(rings(q), FRONT, 0.28, 0.4, 'trim', bevel=0.02)
    spokes = cusped_quatrefoil(0, 5.9, 0.75, 6)
    for q in polys_of(rose.difference(spokes), 1e-4):
        P._new_part(); P.prism(rings(q.simplify(0.003)), FRONT, -0.1, 0.22, 'trim', bevel=0.018)
    for q in polys_of(spokes, 1e-4):
        P._new_part(); P.prism(rings(q.simplify(0.003)), Frame((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), -0.015, 0.015, 'glass')
    door_fill(P, portal)
    # gable above the cornice
    h = 4.2 * math.tan(52 * DEG)
    tri = Polygon([(-Wd / 2 - 0.05, Ht - 0.02), (Wd / 2 + 0.05, Ht - 0.02), (0, Ht + h - 0.3)])
    bell = pointed(-0.45, 0.45, Ht + 1.0, Ht + 1.8, r=0.6)
    reg = tri.difference(bell)
    P.masonry(reg, FRONT, 0, 0.3, 'marble', courses=(0.3, 0.45), widths=(0.5, 0.9))
    for q in polys_of(tri, 1e-3):
        P._new_part(); P.prism(rings(q), CORE, 0, 0.2, 'marble', shade=0.6)
    arch_ring(P, bell, 0.16, 0.05) if False else None
    P.cyl((0, -0.1), 0.34, Ht + 1.15, Ht + 1.3, 'metal', n=12) if False else None
    lathe_bell(P, (0, -0.1, Ht + 1.9))
    P.box(-0.5, -0.2, Ht + 1.9, 0.5, 0.0, Ht + 1.96, 'metal')
    for sgn in (1, -1):
        ridge_roll(P, Vector((sgn * (Wd / 2 + 0.05), -0.32, Ht + 0.02)), Vector((0, -0.32, Ht + h - 0.3)), r=0.14, crest=False)
    P.spike((0, -0.3, Ht + h - 0.3), (0, -0.3, Ht + h + 1.1), 0.12, 'metal', 0.0, n=5)
    P.box(-0.35, -0.34, Ht + h + 0.4, 0.35, -0.26, Ht + h + 0.5, 'metal')
    P.col_box(-4, -0.5, 0, -1.1, 0.4, Ht); P.col_box(1.1, -0.5, 0, 4, 0.4, Ht); P.col_box(-1.1, -0.5, 3.8, 1.1, 0.4, Ht)
    P.col_box(-2.5, -0.5, Ht, 2.5, 0.4, Ht + 2.5)
    return P


def lathe_bell(P, c):
    cx, cy, cz = c
    prof = [(0.34, 0.0), (0.3, 0.1), (0.2, 0.35), (0.16, 0.55), (0.08, 0.6), (0.0, 0.62)]
    seg = 12
    rr = [[(cx + r * math.cos(2 * math.pi * k / seg), cy + r * math.sin(2 * math.pi * k / seg), cz - z) for k in range(seg)] for r, z in prof]
    for a, b in zip(rr, rr[1:]):
        for k in range(seg):
            P.quad([a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]], 'metal')
    P.quad(rr[0][::-1], 'metal')


def chapel_bay():
    """Chapel nave wall: tall two-light window with a rose, 7.5 m high. Pair with Chapel_Buttress between bays."""
    P = Piece('SM_GehC_Chapel_Bay_4m', 232)
    O, lights = lancet_window(P, 0, 1.8, 2, 0.6, 0.25, zs=3.3, quatrefoil=True)
    shell(P, [O], Wd=4.0, Ht=7.5)
    lit_fill(P, O, lights)
    P.col_box(-2, -0.5, 0, 2, 0.4, 7.5)
    return P


def chapel_buttress():
    P = Piece('SM_GehC_Chapel_Buttress_8m', 233)
    masonry_box(P, -0.5, -1.4, 0, 0.5, -0.4, 2.6, faces='NEW', depth=0.28)
    P.box(-0.58, -1.48, 0, 0.58, -0.4, 0.4, 'trim', bevel=0.04)
    masonry_box(P, -0.45, -1.0, 2.6, 0.45, -0.4, 5.0, faces='NEW', depth=0.26)
    P.box(-0.55, -1.12, 2.55, 0.55, -0.4, 2.68, 'trim', bevel=0.03)
    masonry_box(P, -0.4, -0.7, 5.0, 0.4, -0.4, 7.2, faces='NEW', depth=0.24)
    P.box(-0.5, -0.82, 4.95, 0.5, -0.4, 5.08, 'trim', bevel=0.03)
    P.box(-0.5, -0.8, 7.2, 0.5, -0.38, 7.35, 'trim', bevel=0.03)
    P.spike((0, -0.6, 7.35), (0, -0.6, 8.4), 0.34, 'trim', 0.0, n=4)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        P.spike((math.cos(a) * 0.3, -0.6 + math.sin(a) * 0.3, 7.6), (math.cos(a) * 0.5, -0.6 + math.sin(a) * 0.5, 7.9), 0.05, 'trim', 0.012, n=4)
    P.col_box(-0.55, -1.5, 0, 0.55, -0.4, 7.4)
    return P
