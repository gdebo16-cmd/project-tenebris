"""Gehenna CITY roofs: steep fish-scale tile (every scale is real geometry), front gables, dormers, chimneys, turret roofs.
Eave at z = 0. Gable roofs: ridge along X, 4 m long; the front-gable piece has its ridge along Y and its marble gable wall facing -y."""
from glib import *
from pieces_roof import tile_plane, ridge_roll, roof_pyramid
from pieces_tower import masonry_box
from pieces_wall import FRONT, CORE, arch_ring

PITCH = 58.0


def xform(P, rot, dx=0.0, dy=0.0, dz=0.0):
    """Rotate a finished piece about Z (multiples of 90 degrees) and move it. Collision boxes follow."""
    R = Matrix.Rotation(math.radians(rot), 4, 'Z')
    T = Matrix.Translation((dx, dy, dz))
    bmesh.ops.transform(P.bm, matrix=T @ R, verts=P.bm.verts)
    nb = []
    for b in P.boxes:
        c1 = T @ R @ Vector((b[0], b[1], b[2]))
        c2 = T @ R @ Vector((b[3], b[4], b[5]))
        nb.append((min(c1.x, c2.x), min(c1.y, c2.y), min(c1.z, c2.z), max(c1.x, c2.x), max(c1.y, c2.y), max(c1.z, c2.z)))
    P.boxes = nb


def add_roof(P, span, x0, x1, z0=0.0, pitch=PITCH, L=0.34, ds=0.125, lift=0.05, shell_th=0.2, hip_r=0.17, crest=True):
    """Gable roof with the ridge along x from x0 to x1, eave line at z0, span across y. Returns (height, half span)."""
    hh = span / 2
    th = pitch * DEG
    h = hh * math.tan(th)
    xm = (x0 + x1) / 2
    hw = (x1 - x0) / 2
    outer = Polygon([(-hh, 0), (hh, 0), (0, h)])
    ring = outer.difference(outer.buffer(-shell_th, join_style=2))
    frs = Frame((x0, 0, z0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
    for q in polys_of(ring):
        P._new_part(); P.prism(rings(q), frs, 0, x1 - x0, 'trim', shade=0.6)
    slen = hh / math.cos(th)
    tw_n = max(5, int(round((x1 - x0) / (0.235 * L / 0.34))))
    for sgn in (1, -1):
        fr = Frame((xm, sgn * hh, z0), (1, 0, 0), (0, -sgn * math.cos(th), math.sin(th)), (0, sgn * math.sin(th), math.cos(th)))
        tile_plane(P, fr, hw, slen, tw_n=tw_n, L=L, ds=ds, lift=lift)
    ridge_roll(P, (x0, 0, z0 + h + 0.02), (x1, 0, z0 + h + 0.02), r=hip_r, crest=crest)
    for sgn in (1, -1):                                            # eaves board
        P.box(x0, sgn * hh - 0.12, z0 - 0.22, x1, sgn * hh + 0.12, z0 + 0.08, 'trim', bevel=0.03)
    return h, hh


def gable_end(P, span, xe, z0, h, hh, window=True, outward=1):
    """Marble gable wall at x = xe closing a roof; coping rolls along the rake; a pointed attic light."""
    tri = Polygon([(-hh + 0.15, 0.0), (hh - 0.15, 0.0), (0, h - 0.5)])
    op = pointed(-0.35, 0.35, 0.7, 1.15, r=0.5) if window else None
    reg = tri.difference(op) if op is not None else tri
    fr = Frame((xe, 0, z0), (0, 1, 0), (0, 0, 1), (outward, 0, 0))
    P.masonry(reg, fr, 0, 0.3, 'marble', courses=(0.3, 0.42), widths=(0.5, 0.9))
    for q in polys_of(tri, 1e-3):
        P._new_part(); P.prism(rings(q), fr, 0, 0.14, 'marble', shade=0.6)
    if op is not None:
        for q in polys_of(op.buffer(0.07).difference(op), 1e-4):
            P._new_part(); P.prism(rings(q.simplify(0.003)), fr, 0.28, 0.36, 'trim', bevel=0.015)
        for q in polys_of(op.buffer(0.01), 1e-4):
            P._new_part(); P.prism(rings(q.simplify(0.003)), Frame((xe + outward * 0.1, 0, z0), (0, 1, 0), (0, 0, 1), (outward, 0, 0)), -0.02, 0.02, 'glass')
    for sgn in (1, -1):
        a = Vector((xe + outward * 0.15, sgn * hh, z0 + 0.04)); b = Vector((xe + outward * 0.15, 0, z0 + h))
        ridge_roll(P, a, b, r=0.15, crest=False)
    P.spike((xe + outward * 0.15, 0, z0 + h), (xe + outward * 0.15, 0, z0 + h + 1.0), 0.14, 'metal', 0.0, n=5)
    P.box(xe + outward * 0.15 - 0.01, -0.35, z0 + h + 0.4, xe + outward * 0.15 + 0.01, 0.35, z0 + h + 0.5, 'metal')


def roof_run(name, span, seed, pitch=PITCH):
    P = Piece(name, seed)
    h, hh = add_roof(P, span, -2.0, 2.0, pitch=pitch)
    P.col_box(-2, -hh, -0.2, 2, hh, 1.2)
    P.col_box(-2, -hh * 0.7, 1.2, 2, hh * 0.7, h * 0.55)
    P.col_box(-2, -hh * 0.3, h * 0.55, 2, hh * 0.3, h)
    return P


def roof_run_4m():
    return roof_run('SM_GehC_Roof_Gable_Run_4m', 4.6, 301)


def roof_run_wide():
    return roof_run('SM_GehC_Roof_Gable_Wide_4m', 8.4, 302, pitch=52.0)


def roof_front_gable():
    """The signature townhouse roof: steep gable facing the street (-y), marble gable wall with an attic lancet, 4 m deep."""
    P = Piece('SM_GehC_Roof_Gable_Front_4m', 303)
    span = 4.6
    h, hh = add_roof(P, span, -2.0, 2.0)
    gable_end(P, span, 2.0, 0.0, h, hh)
    P.col_box(-2, -hh, -0.2, 2, hh, 1.2)
    P.col_box(-2, -hh * 0.7, 1.2, 2, hh * 0.7, h * 0.55)
    P.col_box(-2, -hh * 0.3, h * 0.55, 2, hh * 0.3, h)
    xform(P, -90, 0, 1.9)                                         # ridge along y, gable wall at y = -0.1 .. -0.4
    return P


def roof_front_gable_stepped():
    """Same roof with a crow-stepped (stair-edged) gable wall: little marble steps with a pinnacle on each."""
    P = Piece('SM_GehC_Roof_Gable_Front_Stepped_4m', 304)
    span, th = 4.6, PITCH * DEG
    h, hh = add_roof(P, span, -2.0, 2.0)
    fr = Frame((2.0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
    steps = 6
    tri = Polygon([(-hh + 0.15, 0.0), (hh - 0.15, 0.0), (0, h - 0.5)])
    stair_pts = []
    sw = (hh - 0.15) / steps
    for i in range(steps + 1):
        yy = -(hh - 0.15) + i * sw
        zz = (hh - 0.15 - abs(yy)) * math.tan(th) + 0.3
        stair_pts.append((yy, zz))
    prof = []
    for i in range(steps):
        a, b = stair_pts[i], stair_pts[i + 1]
        prof.append((a[0], min(a[1], b[1])))
        prof.append((b[0], min(a[1], b[1])))
    box = Polygon([(-hh + 0.15, 0)] + [(a, b) for a, b in prof] + [(hh - 0.15, 0)]).buffer(0)
    reg = box.intersection(Polygon([(-hh, 0), (hh, 0), (0, h + 0.4)]))
    op = pointed(-0.35, 0.35, 0.7, 1.15, r=0.5)
    P.masonry(reg.difference(op), fr, 0, 0.3, 'marble', courses=(0.3, 0.42), widths=(0.5, 0.9))
    for q in polys_of(reg, 1e-3):
        P._new_part(); P.prism(rings(q), fr, 0, 0.14, 'marble', shade=0.6)
    for q in polys_of(op.buffer(0.07).difference(op), 1e-4):
        P._new_part(); P.prism(rings(q.simplify(0.003)), fr, 0.28, 0.36, 'trim', bevel=0.015)
    for q in polys_of(op.buffer(0.01), 1e-4):
        P._new_part(); P.prism(rings(q.simplify(0.003)), Frame((2.1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), -0.02, 0.02, 'glass')
    for i in range(steps + 1):
        yy, zz = stair_pts[i]
        if abs(yy) > hh - 0.2:
            continue
        P.spike((2.15, yy, zz), (2.15, yy, zz + 0.5), 0.07, 'trim', 0.0, n=4)
    P.spike((2.15, 0, h + 0.3), (2.15, 0, h + 1.3), 0.13, 'metal', 0.0, n=5)
    P.col_box(-2, -hh, -0.2, 2, hh, 1.2)
    P.col_box(-2, -hh * 0.7, 1.2, 2, hh * 0.7, h * 0.55)
    P.col_box(-2, -hh * 0.3, h * 0.55, 2, hh * 0.3, h)
    xform(P, -90, 0, 1.9)
    return P


def roof_hip_turret():
    return roof_pyramid('SM_GehC_Roof_Hip_Turret_2m', 2.6, 4.4, 10, 311, finial=1.2, L=0.26, ds=0.095, hip_r=0.1, lift=0.04)


def roof_hip_square():
    return roof_pyramid('SM_GehC_Roof_Hip_Square_4m', 4.8, 4.8, 17, 312, finial=1.6, hip_r=0.15)


def roof_lean():
    """Single-slope tile roof for a shop awning or a lean-to against a wall: eave at y = -2.4, rises to the wall at y = 0, z = 1.9."""
    P = Piece('SM_GehC_Roof_Lean_4m', 313)
    th = 38 * DEG
    run = 2.4
    hgt = run * math.tan(th)
    slen = run / math.cos(th)
    fr = Frame((0, -run, 0), (1, 0, 0), (0, math.cos(th), math.sin(th)), (0, -math.sin(th), math.cos(th)))
    tile_plane(P, fr, 2.0, slen, tw_n=17)
    tri = Polygon([(0, 0), (run, 0), (run, hgt)])
    for sgn in (-1, 1):                                            # rafters under the tiles and a stone wall-plate
        P._new_part(); P.prism(rings(tri), Frame((sgn * 1.9, 0, 0), (0, -1, 0), (0, 0, 1), (1, 0, 0)), -0.05, 0.05, 'wood') if False else None
    P.box(-2, -run - 0.1, -0.2, 2, -run + 0.12, 0.1, 'trim', bevel=0.03)
    P.box(-2, -0.1, hgt - 0.1, 2, 0.1, hgt + 0.3, 'trim', bevel=0.03)
    for sx in (-1.8, 0, 1.8):
        P.spike((sx, -run + 0.05, -0.1), (sx, -0.3, hgt - 0.5), 0.05, 'wood', 0.05, n=4)
    for sx in (-1.8, 1.8):                                         # posts and bracing
        P.box(sx - 0.08, -run + 0.08, -2.4, sx + 0.08, -run + 0.24, 0.0, 'wood', bevel=0.012)
        P.spike((sx, -run + 0.16, -1.4), (sx, -run + 0.9, -0.1), 0.045, 'wood', 0.045, n=4)
    P.col_box(-2, -run, -0.1, 2, 0, hgt)
    return P


def dormer():
    """A gabled dormer window with its own scaled roof. Base is buried 0.6 m so it sits on a roof slope; place it on the roof tile plane."""
    P = Piece('SM_GehC_Dormer_Gable', 321)
    hh = 0.95
    # roof first, ridge along x, then built front wall at x = +0.9
    h, _ = add_roof(P, hh * 2, -0.9, 0.9, z0=1.35, pitch=52.0, L=0.2, ds=0.075, lift=0.03, shell_th=0.12, hip_r=0.07, crest=False)
    op = pointed(-0.28, 0.28, 0.2, 0.8, r=0.34)
    reg = sbox(-hh + 0.05, -0.6, hh - 0.05, 1.35).difference(op)
    fr = Frame((0.9, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
    P.masonry(reg, fr, 0, 0.22, 'marble', courses=(0.24, 0.36), widths=(0.35, 0.6), tilt=0.006)
    P.masonry(Polygon([(-hh + 0.05, 1.35), (hh - 0.05, 1.35), (0, 1.35 + h - 0.35)]), fr, 0, 0.22, 'marble', courses=(0.24, 0.36), widths=(0.35, 0.6), tilt=0.006)
    for q in polys_of(op.buffer(0.06).difference(op), 1e-4):
        P._new_part(); P.prism(rings(q.simplify(0.003)), fr, 0.2, 0.26, 'trim', bevel=0.012)
    for q in polys_of(op.buffer(0.01), 1e-4):
        P._new_part(); P.prism(rings(q.simplify(0.003)), Frame((0.98, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), -0.015, 0.015, 'glass')
    for sgn in (1, -1):                                            # cheek walls
        P.masonry(sbox(-0.9, -0.6, 0.9, 1.35), Frame((0, sgn * (hh - 0.1), 0), (1, 0, 0), (0, 0, 1), (0, sgn, 0)), 0, 0.2, 'marble', courses=(0.24, 0.36), widths=(0.35, 0.6), tilt=0.006)
    P.spike((1.05, 0, 1.35 + h - 0.3), (1.05, 0, 1.35 + h + 0.4), 0.06, 'metal', 0.0, n=4)
    P.col_box(-0.9, -hh, -0.6, 0.9, hh, 1.35)
    P.col_box(-0.9, -hh * 0.6, 1.35, 0.9, hh * 0.6, 1.35 + h * 0.6)
    xform(P, -90, 0, 0)                                           # window faces -y
    return P


def chimney(name, seed, twin=False):
    """Marble chimney stack with a corbelled cap and iron-capped pots. Base is 1.2 m below z = 0 so it sits through a roof slope."""
    P = Piece(name, seed)
    w = 0.95 if not twin else 1.9
    d = 0.95
    masonry_box(P, -w / 2, -d / 2, -1.2, w / 2, d / 2, 1.9, depth=0.26, skin=0.1)
    P.box(-w / 2 - 0.08, -d / 2 - 0.08, 1.9, w / 2 + 0.08, d / 2 + 0.08, 2.05, 'trim', bevel=0.025)
    P.box(-w / 2 - 0.15, -d / 2 - 0.15, 2.05, w / 2 + 0.15, d / 2 + 0.15, 2.2, 'trim', bevel=0.03)
    P.box(-w / 2 - 0.02, -d / 2 - 0.02, 0.9, w / 2 + 0.02, d / 2 + 0.02, 1.0, 'trim', bevel=0.02)
    xs = (0,) if not twin else (-0.5, 0.5)
    for x in xs:
        for k, (px, py) in enumerate(((-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2), (0.2, 0.2))):
            P.cyl((x + px, py), 0.11, 2.2, 2.7, 'trim', n=8, r1=0.09)
            P.cone((x + px, py), 0.14, 2.7, 2.95, 'metal', n=6)
    P.col_box(-w / 2, -d / 2, -1.2, w / 2, d / 2, 2.7)
    return P


def chimney_stack():
    return chimney('SM_GehC_Chimney_Stack', 331)


def chimney_twin():
    return chimney('SM_GehC_Chimney_Twin', 332, twin=True)


def chapel_roof():
    P = Piece('SM_GehC_Chapel_Roof_Run_4m', 341)
    h, hh = add_roof(P, 8.4, -2.0, 2.0, pitch=52.0, L=0.4, ds=0.15)
    P.col_box(-2, -hh, -0.2, 2, hh, 1.5)
    P.col_box(-2, -hh * 0.6, 1.5, 2, hh * 0.6, h * 0.6)
    P.col_box(-2, -hh * 0.25, h * 0.6, 2, hh * 0.25, h)
    return P
