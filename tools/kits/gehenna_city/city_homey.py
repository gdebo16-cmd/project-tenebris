"""Gehenna CITY 'homey' pieces: warm plaster and timber-frame walls, cottage doors, shutters, flower boxes, awnings, porch, fence.
Same 4 m bay, same pivots as the marble walls, so a town house can be marble below and timber-frame above."""
from glib import *
from pieces_wall import FRONT
from pieces_tower import lump
from pieces_roof import tile_plane
from city_walls import HC, lantern, door_fill

PF = Frame((0, -0.3, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))      # plaster front face at y = -0.3, depth into the room


def rect_sweep(P, a, b, w=0.12, d=0.07, mat='wood'):
    P.sweep([Vector(a), Vector(b)], [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], mat, cap=True)


def timber_frame(P, posts=(-0.9, 0.9), z0=0.0, z1=HC, braces=True, plaster_region=None, floor_beam=True):
    """Plaster infill with a proud timber frame. z0..z1 is the height this wall covers."""
    Wd = 4.0
    reg = plaster_region if plaster_region is not None else sbox(-Wd / 2, z0, Wd / 2, z1)
    for q in polys_of(reg, 1e-4):
        P._new_part(); P.prism(rings(q.simplify(0.003)), PF, 0.0, 0.6, 'plaster', bevel=0.0, shade=0.9)
    P.box(-2, -0.44, z0, 2, -0.28, z0 + 0.22, 'wood', bevel=0.02)
    P.box(-2, -0.44, z1 - 0.22, 2, -0.28, z1, 'wood', bevel=0.02)
    for x in (-1.9, 1.9) + tuple(posts):
        P.box(x - 0.1, -0.42, z0 + 0.22, x + 0.1, -0.28, z1 - 0.22, 'wood', bevel=0.018)
    if braces:
        for sgn in (-1, 1):
            xa = sgn * 1.9
            rect_sweep(P, (xa - sgn * 0.0, -0.36, z0 + 0.25), (xa - sgn * 0.8, -0.36, z0 + 1.15), 0.11, 0.08)
            rect_sweep(P, (xa - sgn * 0.0, -0.36, z1 - 0.25), (xa - sgn * 0.8, -0.36, z1 - 1.15), 0.11, 0.08)
    P.box(-2, 0.3, z0, 2, 0.38, z1, 'plaster', shade=0.8) if False else None


def casement(P, cx, z0, w=1.0, h=1.5, lit=True):
    """Pointed casement: timber surround, leaded glass, a warm lit pane behind, hinged shutters and a flower box."""
    O = pointed(cx - w / 2, cx + w / 2, z0, z0 + h, r=w * 0.8)
    return O


def window_parts(P, O, lit=True, shutters=True, flowers=True):
    x0, z0, x1, z1 = O.bounds
    cx = (x0 + x1) / 2
    for q in polys_of(O.buffer(0.1).difference(O), 1e-4):
        P._new_part(); P.prism(rings(q.simplify(0.003)), Frame((0, -0.46, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 0.18, 'wood', bevel=0.015)
    for q in polys_of(O.buffer(-0.03), 1e-4):
        P._new_part(); P.prism(rings(q.simplify(0.003)), Frame((0, -0.12, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), -0.01, 0.01, 'glass')
        if lit:
            P.prism(rings(q.simplify(0.003)), Frame((0, 0.05, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 0.02, 'glow', shade=0.5)
    for x in (cx - (x1 - x0) / 6, cx + (x1 - x0) / 6):
        P.box(x - 0.012, -0.16, z0 + 0.04, x + 0.012, -0.1, z1 - 0.15, 'metal')
    for zz in np.linspace(z0 + 0.3, z1 - 0.45, 3):
        P.box(x0 + 0.04, -0.16, zz - 0.012, x1 - 0.04, -0.1, zz + 0.012, 'metal')
    P.box(cx - 0.02, -0.18, z0 + 0.04, cx + 0.02, -0.1, z1 - 0.1, 'wood')
    P.box(x0 - 0.18, -0.58, z0 - 0.1, x1 + 0.18, -0.4, z0 - 0.02, 'trim', bevel=0.02)       # stone sill
    if shutters:
        for s in (-1, 1):
            xa = (x1 + 0.12) if s > 0 else (x0 - 0.12 - 0.5)
            for k in range(3):
                P.box(xa + k * 0.165, -0.5, z0 + 0.0, xa + k * 0.165 + 0.15, -0.42, z1 - 0.1 - 0.0, 'wood', bevel=0.008)
            for zz in (z0 + 0.3, z1 - 0.5):
                P.box(xa - 0.01, -0.52, zz, xa + 0.5, -0.5, zz + 0.07, 'metal', bevel=0.005)
    if flowers:
        flower_box(P, cx, -0.62, z0 - 0.38, min(1.5, (x1 - x0) + 0.3))


def flower_box(P, x, y, z, w=1.2):
    P.box(x - w / 2, y - 0.12, z, x + w / 2, y + 0.12, z + 0.22, 'wood', bevel=0.012)
    P.box(x - w / 2 - 0.02, y - 0.13, z + 0.18, x + w / 2 + 0.02, y + 0.13, z + 0.22, 'wood', bevel=0.008)
    n = int(w / 0.14)
    for i in range(n):
        xx = x - w / 2 + 0.07 + i * (w - 0.14) / max(1, n - 1)
        lump(P, (xx, y + P.r.uniform(-0.04, 0.04), z + 0.3), (0.09, 0.09, 0.1), mat='foliage', amp=0.35, n=(8, 6))
        if i % 2 == 0:
            lump(P, (xx, y - 0.03, z + 0.4), (0.05, 0.05, 0.04), mat='fabric', amp=0.2, n=(6, 4))
    for i in range(3):
        xx = x - w / 2 + 0.2 + i * (w - 0.4) / 2
        P.spike((xx, y, z + 0.22), (xx + 0.1, y - 0.12, z - 0.12), 0.012, 'foliage', 0.008, n=4)


def timber_wall_plain():
    P = Piece('SM_GehC_Wall_Timber_Plain_4m', 701)
    timber_frame(P, posts=(-0.7, 0.7))
    P.col_box(-2, -0.45, 0, 2, 0.4, HC)
    return P


def timber_wall_window():
    """Timber-frame upper storey with a lit pointed casement, shutters and a flower box."""
    P = Piece('SM_GehC_Wall_Timber_Window_4m', 702)
    O = pointed(-0.55, 0.55, 0.9, 1.8, r=0.9)
    timber_frame(P, posts=(-1.15, 1.15), plaster_region=sbox(-2, 0, 2, HC).difference(O.buffer(0.1)))
    window_parts(P, O)
    P.col_box(-2, -0.62, 0, 2, 0.4, HC)
    return P


def timber_wall_window_twin():
    P = Piece('SM_GehC_Wall_Timber_Window_Twin_4m', 703)
    O1 = pointed(-1.25, -0.35, 0.9, 1.75, r=0.8)
    O2 = pointed(0.35, 1.25, 0.9, 1.75, r=0.8)
    timber_frame(P, posts=(0.0,), plaster_region=sbox(-2, 0, 2, HC).difference(O1.buffer(0.1)).difference(O2.buffer(0.1)), braces=False)
    window_parts(P, O1, shutters=False); window_parts(P, O2, shutters=False)
    P.col_box(-2, -0.62, 0, 2, 0.4, HC)
    return P


def cottage_base(P, O, plinth=0.9):
    """Marble plinth below, plaster and timber above. Opening O is cut through both."""
    reg = sbox(-2, 0, 2, plinth).difference(O)
    P.masonry(reg, FRONT, 0, 0.3, 'marble', courses=(0.3, 0.45), widths=(0.5, 0.9))
    for q in polys_of(reg, 1e-3):
        P._new_part(); P.prism(rings(q), Frame((0, -0.1, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 0.2, 'marble', shade=0.6)
    P.box(-2, -0.44, plinth - 0.12, 2, -0.3, plinth + 0.05, 'trim', bevel=0.02)
    timber_frame(P, posts=(-1.15, 1.15), z0=plinth, plaster_region=sbox(-2, plinth, 2, HC).difference(O.buffer(0.1)))


def cottage_door():
    P = Piece('SM_GehC_Wall_Cottage_Door_4m', 704)
    O = pointed(-0.65, 0.65, 0.0, 1.6, r=0.95)
    cottage_base(P, O)
    for q in polys_of(O.buffer(0.1).difference(O), 1e-4):
        P._new_part(); P.prism(rings(q.simplify(0.003)), Frame((0, -0.46, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 0.2, 'wood', bevel=0.015)
    door_fill(P, O)
    P.box(-0.85, -0.95, 0.0, 0.85, -0.4, 0.14, 'trim', bevel=0.02)                 # doorstep
    P.box(-0.7, -0.72, 0.0, 0.7, -0.4, 0.06, 'trim', bevel=0.02) if False else None
    lantern(P, 1.35, -0.3, 2.0, arm=0.3)
    flower_box(P, -1.35, -0.55, 0.8, 0.9)
    P.col_box(-2, -0.5, 0, -0.65, 0.4, HC); P.col_box(0.65, -0.5, 0, 2, 0.4, HC); P.col_box(-0.65, -0.5, 2.5, 0.65, 0.4, HC)
    P.col_box(-0.65, -0.2, 0, 0.65, 0.1, 2.5)
    return P


def cottage_window():
    P = Piece('SM_GehC_Wall_Cottage_Window_4m', 705)
    O = pointed(-0.6, 0.6, 1.1, 2.0, r=0.95)
    cottage_base(P, O)
    window_parts(P, O)
    P.col_box(-2, -0.62, 0, 2, 0.4, HC)
    return P


def awning():
    """Striped canvas shop awning on iron arms, 4 m wide. Attaches to a wall at y = -0.4, z = 3.0 (arms), falling to z = 2.45 at the lip."""
    P = Piece('SM_GehC_Awning_Shop_4m', 711)
    n = 10
    sw = 4.0 / n
    for i in range(n):
        x0, x1 = -2 + i * sw, -2 + (i + 1) * sw
        mat = 'fabric' if i % 2 == 0 else 'plaster'
        a = [(x0, -0.42, 3.05), (x1, -0.42, 3.05), (x1, -1.55, 2.55), (x0, -1.55, 2.55)]
        b = [(x0, -0.42, 3.02), (x1, -0.42, 3.02), (x1, -1.55, 2.52), (x0, -1.55, 2.52)]
        P._new_part(); P.slab(a, b, mat, shade=1.0)
        v = [(x0, -1.55, 2.55), (x1, -1.55, 2.55), ((x0 + x1) / 2, -1.55, 2.33)]
        P.slab([(x0 + 0.005, -1.55, 2.55), (x1 - 0.005, -1.55, 2.55), ((x0 + x1) / 2, -1.58, 2.34)], [(x0 + 0.005, -1.52, 2.55), (x1 - 0.005, -1.52, 2.55), ((x0 + x1) / 2, -1.52, 2.34)], mat)
    for x in (-1.9, 0.0, 1.9):
        P.sweep([Vector((x, -0.4, 3.2)), Vector((x, -1.0, 2.9)), Vector((x, -1.58, 2.5))], [(0.018 * math.cos(2 * math.pi * k / 5), 0.018 * math.sin(2 * math.pi * k / 5)) for k in range(5)], 'metal')
    P.box(-2, -1.6, 2.5, 2, -1.54, 2.55, 'metal') if False else None
    P.col_box(-2, -1.6, 2.3, 2, -0.4, 3.1)
    return P


def flower_box_piece():
    P = Piece('SM_GehC_Flower_Box_2m', 712)
    flower_box(P, 0, 0, 0, 2.0)
    P.col_box(-1, -0.14, 0, 1, 0.14, 0.4)
    return P


def shutters():
    P = Piece('SM_GehC_Shutters_Pair', 713)
    for s in (-1, 1):
        xa = 0.55 if s > 0 else -1.05
        for k in range(3):
            P.box(xa + k * 0.165, -0.08, 0, xa + k * 0.165 + 0.15, 0.0, 1.5, 'wood', bevel=0.008)
        for zz in (0.25, 1.1):
            P.box(xa - 0.01, -0.1, zz, xa + 0.5, -0.08, zz + 0.07, 'metal', bevel=0.005)
    P.col_box(-1.05, -0.1, 0, 1.05, 0.0, 1.5)
    return P


def porch_canopy():
    """Small tiled lean-to over a cottage door on two carved posts. Back on the wall at y = -0.4."""
    P = Piece('SM_GehC_Porch_Canopy_2m', 714)
    th = 34 * DEG
    run = 1.3
    fr = Frame((0, -0.4 - run, 2.6), (1, 0, 0), (0, math.cos(th), math.sin(th)), (0, -math.sin(th), math.cos(th)))
    tile_plane(P, fr, 1.2, run / math.cos(th), tw_n=10, L=0.26, ds=0.095, lift=0.04)
    P.box(-1.25, -0.4 - run - 0.08, 2.5, 1.25, -0.4 - run + 0.1, 2.72, 'wood', bevel=0.02)
    P.box(-1.25, -0.5, 2.55 + run * math.tan(th) - 0.1, 1.25, -0.38, 2.55 + run * math.tan(th) + 0.12, 'wood', bevel=0.02)
    for s in (-1, 1):
        P.box(s * 1.1 - 0.07, -0.4 - run + 0.02, 0.0, s * 1.1 + 0.07, -0.4 - run + 0.16, 2.55, 'wood', bevel=0.015)
        P.spike((s * 1.1, -0.4 - run + 0.09, 2.5), (s * 0.5, -0.4 - run + 0.09, 2.5 - 0.0), 0.0, 'wood', 0.0, n=3) if False else None
        rect_sweep(P, (s * 1.1, -0.4 - run + 0.09, 2.0), (s * 0.7, -0.4 - run + 0.09, 2.5), 0.1, 0.1)
    P.col_box(-1.3, -0.4 - run - 0.1, 2.5, 1.3, -0.3, 3.4)
    return P


def fence_picket():
    P = Piece('SM_GehC_Fence_Picket_4m', 715)
    for i in range(16):
        x = -1.9 + i * 0.253
        P.box(x - 0.04, -0.03, 0, x + 0.04, 0.03, 0.8, 'wood', bevel=0.006)
        P.spike((x, 0, 0.8), (x, 0, 0.92), 0.04, 'wood', 0.0, n=4)
    for z in (0.2, 0.55):
        P.box(-2, 0.03, z, 2, 0.08, z + 0.07, 'wood', bevel=0.008)
    for x in (-2, 0, 2):
        P.box(x - 0.06, -0.06, 0, x + 0.06, 0.1, 1.0, 'wood', bevel=0.01)
    P.col_box(-2, -0.06, 0, 2, 0.1, 0.95)
    return P


def planter_pot():
    P = Piece('SM_GehC_Planter_Pot', 716)
    from pieces_int import lathe
    lathe(P, (0, 0, 0), [(0.18, 0), (0.28, 0.15), (0.32, 0.45), (0.3, 0.5), (0.26, 0.5), (0.0, 0.42)], 'trim', seg=12)
    for i in range(10):
        a = P.r.uniform(0, 6.28); rr = P.r.uniform(0.0, 0.22)
        lump(P, (math.cos(a) * rr, math.sin(a) * rr, 0.6 + P.r.uniform(0, 0.2)), (0.12, 0.12, 0.13), mat='foliage', amp=0.35, n=(8, 6))
    P.col_box(-0.32, -0.32, 0, 0.32, 0.32, 0.9)
    return P


def roof_gable_front_timber():
    """Street-facing gable with a plaster infill and a timber frame (rake beams, collar, king post, braces) and a lit attic casement."""
    from city_roofs import add_roof, xform
    P = Piece('SM_GehC_Roof_Gable_Front_Timber_4m', 717)
    span = 4.6
    h, hh = add_roof(P, span, -2.0, 2.0)
    xe = 2.0
    fr = Frame((xe, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
    tri = Polygon([(-hh + 0.15, 0.0), (hh - 0.15, 0.0), (0, h - 0.45)])
    op = pointed(-0.3, 0.3, 0.8, 1.35, r=0.45)
    for q in polys_of(tri.difference(op.buffer(0.08)), 1e-3):
        P._new_part(); P.prism(rings(q), fr, 0.0, 0.14, 'plaster', shade=0.9)
    X = xe + 0.14
    def beam(a, b, w=0.13):
        rect_sweep(P, (X, a[0], a[1]), (X, b[0], b[1]), w, 0.12)
    tipz = h - 0.45
    for sgn in (-1, 1):
        beam((sgn * (hh - 0.15), 0.0), (0.0, tipz), 0.16)
        beam((sgn * (hh - 0.15), 0.0), (sgn * (hh - 0.15), 0.0 + 0.01))
    beam((-hh + 0.15, 0.06), (hh - 0.15, 0.06), 0.14)
    beam((-hh * 0.62, h * 0.52), (hh * 0.62, h * 0.52), 0.13)
    beam((0, 0.0), (0, tipz), 0.13)
    for sgn in (-1, 1):
        beam((sgn * 0.0, 0.06), (sgn * hh * 0.62, h * 0.5), 0.11)
    for q in polys_of(op.buffer(0.08).difference(op), 1e-4):
        P._new_part(); P.prism(rings(q.simplify(0.003)), Frame((X, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 0.07, 'wood', bevel=0.012)
    for q in polys_of(op.buffer(-0.01), 1e-4):
        P.prism(rings(q.simplify(0.003)), Frame((xe + 0.05, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), -0.01, 0.01, 'glass')
        P.prism(rings(q.simplify(0.003)), Frame((xe - 0.1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 0.02, 'glow', shade=0.5)
    for sgn in (1, -1):
        ridge_roll_edge(P, X, sgn, hh, h)
    P.spike((X, 0, h), (X, 0, h + 0.9), 0.1, 'wood', 0.0, n=5)
    P.col_box(-2, -hh, -0.2, 2, hh, 1.2)
    P.col_box(-2, -hh * 0.7, 1.2, 2, hh * 0.7, h * 0.55)
    P.col_box(-2, -hh * 0.3, h * 0.55, 2, hh * 0.3, h)
    xform(P, -90, 0, 1.9)
    return P


def ridge_roll_edge(P, X, sgn, hh, h):
    from pieces_roof import ridge_roll
    ridge_roll(P, Vector((X + 0.05, sgn * hh, 0.04)), Vector((X + 0.05, 0, h)), r=0.12, crest=False)
