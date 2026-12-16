"""Gehenna furniture and fittings: hearth, doors, light fittings, throne, tables, bed, tomb, banner."""
from glib import *
from pieces_wall import shell, FRONT
from pieces_tower import lump, masonry_box
from pieces_int import relief, lathe, newel
from hmap import tracery_panel


def candle(P, p, h=0.28, r=0.025, flame=True):
    p = Vector(p)
    P.cyl((p.x, p.y), r, p.z, p.z + h, 'trim', n=6)
    if flame:
        lump(P, (p.x, p.y, p.z + h + 0.05), (0.02, 0.02, 0.05), mat='glow', amp=0.0, n=(6, 5))


def fireplace():
    """Great hellmouth hearth, 4 m wide, against a wall at y = 0 (room towards -y here: faces -y). Pointed maw ringed with fangs, glowing eyes, embers."""
    P = Piece('SM_GehI_Fireplace_Hellmouth_4m', 151, 'int')
    # structure: breast of masonry 4 x 5, opening in it
    O = pointed(-1.1, 1.1, 0, 1.4, r=2.4)
    FR = Frame((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0))        # faces -y (into the room), depth into +y
    P.masonry(sbox(-2, 0, 2, 5).difference(O), FR, 0, 0.3, 'marble')
    for p in polys_of(sbox(-2, 0, 2, 5).difference(O)):
        P._new_part(); P.prism(rings(p), Frame((0, 0.3, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 0.3, 'marble', shade=0.55)
    # projecting hood: a tapering chimney breast
    for (x0, x1, y1, z0, z1) in ((-1.7, 1.7, 0.95, 2.2, 2.55), (-1.45, 1.45, 0.7, 2.55, 3.4), (-1.0, 1.0, 0.45, 3.4, 5.0)):
        masonry_box(P, x0, -y1, z0, x1, 0.0, z1, faces='NWE', bevel=0.02, depth=0.2)
    # mantel / jamb piers
    for s in (-1, 1):
        masonry_box(P, s * 1.35 - 0.3, -0.95, 0.0, s * 1.35 + 0.3, 0.0, 2.2, faces='NWE', depth=0.2)
        P.box(s * 1.35 - 0.4, -1.05, 0, s * 1.35 + 0.4, 0.05, 0.3, 'trim', bevel=0.03)
    P.box(-1.8, -1.1, 2.15, 1.8, 0.0, 2.3, 'trim', bevel=0.04)
    # fangs ring the pointed opening: spikes along the arch, long on top, short below
    pts = pointed_pts(-1.1, 1.1, 1.4, r=2.4, n=24)
    for i, (x, z) in enumerate(pts):
        if i % 2 == 0 and z > 0.35:
            inward = Vector((-x, 0, 1.4 - z + (0.0 if z > 1.4 else 0))).normalized() if z > 1.4 else Vector((-math.copysign(1, x), 0, 0))
            ln = 0.5 + 0.2 * ((i // 2) % 2)
            base = Vector((x, -0.34, z))
            P.spike(base, base + inward * ln + Vector((0, -0.12, 0)), 0.07, 'trim', 0.0, n=5)
    for k in range(7):                                     # lower teeth
        x = -0.85 + k * 0.28
        P.spike((x, -0.34, 0.0), (x, -0.4, 0.34 + 0.07 * (k % 2)), 0.06, 'trim', 0.0, n=5)
    # horns and brows above
    for s in (-1, 1):
        pts_ = [Vector((s * 1.1, -0.4, 2.6)), Vector((s * 1.45, -0.62, 3.2)), Vector((s * 1.35, -0.7, 3.8)), Vector((s * 1.0, -0.55, 4.3))]
        P.sweep(pts_, [(0.16 * math.cos(2 * math.pi * k / 7), 0.16 * math.sin(2 * math.pi * k / 7)) for k in range(7)], 'trim', scales=[(1, 1), (0.8, 0.8), (0.5, 0.5), (0.08, 0.08)])
        lump(P, (s * 0.55, -0.62, 2.55), (0.3, 0.2, 0.09), amp=0.07)
        lump(P, (s * 0.52, -0.7, 2.7), (0.1, 0.05, 0.05), mat='glow', amp=0.0, n=(8, 6))      # eyes
    # relief frieze under the hood
    hm = tracery_panel(340, 36, seed=7)
    relief(P, hm, (-1.7, -1.0, 2.25), (1, 0, 0), (0, 0, 1), (0, -1, 0), 3.4, 0.36, 'trim')
    # firebox: dark floor, coals
    P.box(-1.0, -0.2, 0.0, 1.0, 0.9, 0.12, 'trim', bevel=0.02)
    for i in range(40):
        c = (P.r.uniform(-0.8, 0.8), P.r.uniform(-0.1, 0.7), 0.15)
        lump(P, c, (P.r.uniform(0.06, 0.12),) * 2 + (0.07,), mat='glow' if i % 3 else 'trim', amp=0.2, n=(7, 5))
    for k in range(2):
        P.spike((-0.7, 0.2 + k * 0.35, 0.28), (0.7, 0.2 + k * 0.35, 0.28), 0.045, 'metal', 0.045, n=6)    # iron fire dogs / grate
    P.col_box(-2, -1.1, 0, -1.0, 0.6, 5.0); P.col_box(1.0, -1.1, 0, 2, 0.6, 5.0); P.col_box(-1.0, -1.1, 1.4, 1.0, 0.6, 5.0)
    return P


def door_leaf():
    """Pointed double door, 2 m wide, fills a Portal opening (SM_Geh_Wall_Portal_4m). Pivot at the foot, door plane at y = 0."""
    P = Piece('SM_GehI_Door_Double_Pointed_2m', 152, 'int')
    O = pointed(-0.98, 0.98, 0, 2.0, r=2.2)
    fr = Frame((0, -0.05, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))
    n = 13
    for i in range(n):
        x0, x1 = -0.98 + 1.96 * i / n, -0.98 + 1.96 * (i + 1) / n
        for p in polys_of(O.intersection(sbox(x0 + 0.004, 0, x1 - 0.004, 5)), 1e-4):
            P._new_part(); P.prism(rings(p), fr, 0, 0.1, 'wood', bevel=0.008, tilt=0.004)
    for z in (0.5, 1.45, 2.4):
        w = 0.98 if z < 2.0 else 0.8
        for s in (-1, 1):
            pg = Polygon([(s * 0.02, z - 0.07), (s * (w - 0.03), z - 0.05), (s * (w - 0.03), z + 0.05), (s * 0.02, z + 0.07)])
            P._new_part(); P.prism(rings(pg), fr, -0.02, 0.0, 'metal', bevel=0.006)
            for t in np.linspace(0.15, w - 0.1, 4):
                P.cyl((s * t, -0.055), 0.022, z - 0.02, z + 0.025, 'metal', n=6) if False else None
                P.spike((s * t, -0.06, z), (s * t, -0.095, z), 0.022, 'metal', 0.005, n=5)
    for s in (-1, 1):
        lathe(P, (s * 0.14, -0.06, 1.1), [(0.08, 0), (0.09, 0.01), (0.04, 0.02)], 'metal', seg=14)
    P.col_box(-1.0, -0.06, 0, 1.0, 0.06, 3.8)
    return P


def chandelier():
    """Wrought-iron wheel chandelier, 1.6 m across with 12 candles; hangs from the chain top at z = 0 down to -2.4."""
    P = Piece('SM_GehI_Chandelier_Iron_Wheel', 153, 'int')
    R = 0.8
    ring = [(R + 0.05 * math.cos(2 * math.pi * k / 6), -1.7 + 0.05 * math.sin(2 * math.pi * k / 6)) for k in range(6)]
    pts = [Vector((math.cos(a) * R, math.sin(a) * R, -1.7)) for a in np.linspace(0, 2 * math.pi, 48)]
    P.sweep(pts, [(0.045 * math.cos(2 * math.pi * k / 6), 0.045 * math.sin(2 * math.pi * k / 6)) for k in range(6)], 'metal', cap=False)
    for k in range(3):
        a = k * 2 * math.pi / 3
        P.spike((0, 0, -0.1), (math.cos(a) * R, math.sin(a) * R, -1.7), 0.02, 'metal', 0.02, n=5)
    for i in range(14):                                         # chain links
        P.blk((0, 0, -0.1 - i * 0.1), (0.05, 0.12 if i % 2 else 0.05, 0.1), 'metal', bevel=0.012) if False else P.spike((0, 0, -0.05 - i * 0.1), (0, 0, -0.14 - i * 0.1), 0.03 if i % 2 else 0.02, 'metal', 0.03 if i % 2 else 0.02, n=5)
    for k in range(12):
        a = k * math.pi / 6
        p = Vector((math.cos(a) * R, math.sin(a) * R, -1.7))
        P.spike(p, p + Vector((0, 0, 0.15)), 0.05, 'metal', 0.03, n=6)
        candle(P, p + Vector((0, 0, 0.14)))
        P.spike(p + Vector((0, 0, -0.04)), p + Vector((math.cos(a) * 0.0, math.sin(a) * 0.0, -0.4)), 0.04, 'metal', 0.0, n=5)
    P.spike((0, 0, -1.7), (0, 0, -2.4), 0.12, 'metal', 0.0, n=6)
    P.col_box(-0.9, -0.9, -2.4, 0.9, 0.9, 0)
    return P


def candelabra():
    P = Piece('SM_GehI_Candelabra_Standing_Iron', 154, 'int')
    for k in range(3):
        a = k * 2 * math.pi / 3
        P.spike((0, 0, 0.3), (math.cos(a) * 0.38, math.sin(a) * 0.38, 0.0), 0.04, 'metal', 0.025, n=5)
    lathe(P, (0, 0, 0), [(0.1, 0.25), (0.05, 0.4), (0.05, 1.2), (0.09, 1.3), (0.04, 1.4)], 'metal', seg=10)
    for k in range(5):
        a = (k - 2) * 0.55
        top = Vector((math.sin(a) * 0.5, 0, 1.55 + abs(a) * -0.22 + 0.3))
        P.sweep([Vector((0, 0, 1.3)), Vector((math.sin(a) * 0.3, 0, 1.28 + 0.1)), top - Vector((0, 0, 0.05))], [(0.02 * math.cos(2 * math.pi * i / 5), 0.02 * math.sin(2 * math.pi * i / 5)) for i in range(5)], 'metal')
        candle(P, top)
    P.col_box(-0.45, -0.45, 0, 0.45, 0.45, 1.9)
    return P


def brazier():
    """Standing hell-fire brazier on spiked legs with an ember bowl."""
    P = Piece('SM_GehI_Brazier_Hellfire', 155, 'int')
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.5
        P.spike((math.cos(a) * 0.42, math.sin(a) * 0.42, 0.0), (math.cos(a) * 0.12, math.sin(a) * 0.12, 0.85), 0.06, 'metal', 0.04, n=5)
    lathe(P, (0, 0, 0.85), [(0.1, 0), (0.45, 0.14), (0.62, 0.38), (0.64, 0.46), (0.56, 0.46), (0.5, 0.36), (0.38, 0.17), (0.0, 0.1)], 'metal', seg=20)
    for k in range(10):
        a = k * 2 * math.pi / 10
        P.spike((math.cos(a) * 0.64, math.sin(a) * 0.64, 1.3), (math.cos(a) * 0.7, math.sin(a) * 0.7, 1.55), 0.04, 'metal', 0.0, n=4)
    for i in range(24):
        a = P.r.uniform(0, 6.28); rr = P.r.uniform(0, 0.4)
        lump(P, (math.cos(a) * rr, math.sin(a) * rr, 1.3 + P.r.uniform(0, 0.08)), (0.09, 0.09, 0.07), mat='glow', amp=0.25, n=(7, 5))
    P.col_box(-0.65, -0.65, 0, 0.65, 0.65, 1.35)
    return P


def sconce():
    P = Piece('SM_GehI_Sconce_Wall_Iron', 156, 'int')
    P.box(-0.06, -0.03, 0, 0.06, 0.02, 0.5, 'metal', bevel=0.01)
    P.sweep([Vector((0, 0, 0.1)), Vector((0, -0.18, 0.12)), Vector((0, -0.3, 0.22))], [(0.025 * math.cos(2 * math.pi * i / 5), 0.025 * math.sin(2 * math.pi * i / 5)) for i in range(5)], 'metal')
    lathe(P, (0, -0.3, 0.2), [(0.0, 0), (0.08, 0.0), (0.09, 0.05), (0.04, 0.05)], 'metal', seg=10)
    candle(P, (0, -0.3, 0.25), 0.3)
    P.col_box(-0.1, -0.4, 0, 0.1, 0.05, 0.9)
    return P


def throne():
    """Spired black-marble throne on a three-step dais. Faces -y. Dais 3.2 x 3.0."""
    P = Piece('SM_GehI_Throne_Spired_Dais', 157, 'int')
    for i in range(3):
        P.box(-1.6 + i * 0.0, -1.5 + 0.0, i * 0.2, 1.6, 1.5 - i * 0.25, (i + 1) * 0.2, 'trim' if i != 1 else 'marble', bevel=0.03) if False else P.box(-1.6 + i * 0.25, -1.5 + i * 0.45, i * 0.2, 1.6 - i * 0.25, 1.5, (i + 1) * 0.2, 'trim' if i != 1 else 'marble', bevel=0.03)
    z0 = 0.6
    P.box(-0.55, -0.35, z0, 0.55, 0.45, z0 + 0.5, 'marble', bevel=0.03)
    for s in (-1, 1):
        P.box(s * 0.62 - 0.1, -0.35, z0, s * 0.62 + 0.1, 0.45, z0 + 0.82, 'marble', bevel=0.03)
        lump(P, (s * 0.62, -0.36, z0 + 0.9), (0.13, 0.14, 0.12), amp=0.1)                   # demon-head arm ends
        P.spike((s * 0.62, -0.42, z0 + 0.95), (s * 0.62, -0.54, z0 + 0.88), 0.03, 'trim', 0.0, n=4)
    # tall pointed back with tracery
    back = pointed(-0.8, 0.8, 0.5, 2.0, r=1.9)
    hole = pointed(-0.4, 0.4, 1.0, 2.0, r=0.9)
    fr = Frame((0, 0.38, z0), (1, 0, 0), (0, 0, 1), (0, 1, 0))
    P._new_part(); P.prism(rings(back.difference(hole.difference(circle(0, 2.7, 0.0)))), fr, 0, 0.18, 'marble', bevel=0.02) if False else None
    for p in polys_of(back.difference(hole), 1e-3):
        P._new_part(); P.prism(rings(p), fr, 0, 0.2, 'marble', bevel=0.025)
    for p in polys_of(hole.buffer(0.0).difference(hole.buffer(-0.07, join_style=2)), 1e-3):
        P._new_part(); P.prism(rings(p), Frame((0, 0.36, z0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), -0.2, 0.05, 'trim', bevel=0.015)
    for s in (-1, 1):
        P.spike((s * 0.78, 0.45, z0 + 1.5), (s * 0.82, 0.45, z0 + 2.7), 0.13, 'trim', 0.0, n=5)
    P.spike((0, 0.45, z0 + 2.8), (0, 0.45, z0 + 3.9), 0.2, 'trim', 0.0, n=6)
    P.spike((0, 0.45, z0 + 3.9), (0, 0.45, z0 + 4.4), 0.05, 'metal', 0.0, n=5)
    for k in range(8):
        P.spike((0.0, 0.45, z0 + 2.9 + k * 0.1), (0.0, 0.45 - 0.2, z0 + 3.0 + k * 0.1), 0.03, 'trim', 0.0, n=4)
    P.box(-0.5, -0.3, z0 + 0.5, 0.5, 0.4, z0 + 0.56, 'fabric', bevel=0.02)
    P.col_box(-1.6, -1.5, 0, 1.6, 1.5, 0.6); P.col_box(-0.8, -0.35, 0.6, 0.8, 0.5, 3.0)
    return P


def table_long():
    P = Piece('SM_GehI_Table_Long_Carved_3m', 158, 'int')
    P.box(-1.5, -0.55, 0.78, 1.5, 0.55, 0.9, 'wood', bevel=0.03)
    P.box(-1.46, -0.5, 0.72, 1.46, 0.5, 0.78, 'metal', bevel=0.01)
    for s in (-1, 1):
        a = pointed(-0.35, 0.35, 0.0, 0.45, r=0.6)
        hole = pointed(-0.25, 0.25, 0.04, 0.4, r=0.5)
        for p in polys_of(Polygon([(-0.4, 0), (0.4, 0), (0.4, 0.78), (-0.4, 0.78)]).difference(hole), 1e-3):
            P._new_part(); P.prism(rings(p), Frame((s * 1.2, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), -0.06, 0.06, 'wood', bevel=0.012) if False else None
        for p in polys_of(Polygon([(-0.45, 0), (0.45, 0), (0.45, 0.78), (-0.45, 0.78)]).difference(hole), 1e-3):
            P._new_part(); P.prism(rings(p), Frame((s * 1.2 - 0.07, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0, 0.14, 'wood', bevel=0.012)
    P.box(-1.2, -0.04, 0.12, 1.2, 0.04, 0.2, 'wood', bevel=0.015)
    P.col_box(-1.5, -0.55, 0, 1.5, 0.55, 0.92)
    return P


def chair():
    P = Piece('SM_GehI_Chair_Tall_Carved', 159, 'int')
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.box(sx * 0.22 - 0.03, sy * 0.22 - 0.03, 0, sx * 0.22 + 0.03, sy * 0.22 + 0.03, 0.46, 'wood', bevel=0.008)
    P.box(-0.25, -0.25, 0.46, 0.25, 0.25, 0.52, 'wood', bevel=0.012)
    back = pointed(-0.24, 0.24, 0.52, 1.0, r=0.5)
    for p in polys_of(back.difference(pointed(-0.14, 0.14, 0.62, 1.0, r=0.3)), 1e-3):
        P._new_part(); P.prism(rings(p), Frame((0, 0.22, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 0.05, 'wood', bevel=0.008)
    P.spike((0, 0.24, 1.37), (0, 0.24, 1.6), 0.04, 'metal', 0.0, n=4)
    P.col_box(-0.28, -0.28, 0, 0.28, 0.28, 1.0)
    return P


def bed():
    P = Piece('SM_GehI_Bed_Canopy_Gothic', 160, 'int')
    P.box(-0.9, -1.1, 0.3, 0.9, 1.1, 0.5, 'wood', bevel=0.03)
    P.box(-0.86, -1.05, 0.5, 0.86, 1.05, 0.68, 'fabric', bevel=0.06)
    P.box(-0.6, 0.55, 0.68, 0.6, 1.0, 0.8, 'fabric', bevel=0.05)
    head = pointed(-0.9, 0.9, 0.3, 1.2, r=1.4)
    fr = Frame((0, 1.05, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))
    for p in polys_of(head.difference(pointed(-0.7, 0.7, 0.8, 1.2, r=0.9)).difference(circle(0, 1.75, 0.0)), 1e-3):
        P._new_part(); P.prism(rings(p), fr, 0, 0.1, 'wood', bevel=0.012)
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.box(sx * 0.95 - 0.05, sy * 1.15 - 0.05, 0.0, sx * 0.95 + 0.05, sy * 1.15 + 0.05, 2.2, 'wood', bevel=0.012)
            P.spike((sx * 0.95, sy * 1.15, 2.2), (sx * 0.95, sy * 1.15, 2.55), 0.07, 'metal', 0.0, n=5)
    P.box(-1.0, -1.2, 2.2, 1.0, 1.2, 2.26, 'wood', bevel=0.01)
    for sx in (-1, 1):
        P.slab([Vector((sx * 0.96, -1.15, 2.2)), Vector((sx * 0.96, -0.5, 2.2)), Vector((sx * 0.96, -0.5, 0.5)), Vector((sx * 0.96, -1.15, 0.7))],
               [Vector((sx * 0.98, -1.15, 2.2)), Vector((sx * 0.98, -0.5, 2.2)), Vector((sx * 0.98, -0.5, 0.5)), Vector((sx * 0.98, -1.15, 0.7))], 'fabric') if False else None
        P.quad([(sx * 0.97, -1.15, 2.2), (sx * 0.97, -0.3, 2.2), (sx * 0.97, -0.2, 0.4), (sx * 0.97, -1.15, 0.4)], 'fabric')
        P.quad([(sx * 0.97, -1.15, 0.4), (sx * 0.97, -0.2, 0.4), (sx * 0.97, -0.3, 2.2), (sx * 0.97, -1.15, 2.2)], 'fabric')
    P.col_box(-1.0, -1.2, 0, 1.0, 1.2, 0.8); P.col_box(-1.0, 1.0, 0, 1.0, 1.2, 2.2)
    return P


def bookcase():
    P = Piece('SM_GehI_Bookcase_Gothic_2m', 161, 'int')
    P.box(-1.0, 0.0, 0, 1.0, 0.45, 0.2, 'trim', bevel=0.02)
    for s in (-1, 1):
        P.box(s * 0.95 - 0.05, 0.0, 0.2, s * 0.95 + 0.05, 0.45, 2.7, 'wood', bevel=0.012)
    P.box(-1.0, 0.0, 2.7, 1.0, 0.5, 2.8, 'wood', bevel=0.02)
    for k in range(6):
        z = 0.35 + k * 0.4
        P.box(-0.95, 0.02, z, 0.95, 0.44, z + 0.04, 'wood', bevel=0.005)
        x = -0.9
        while x < 0.85:
            w = P.r.uniform(0.03, 0.07); h = P.r.uniform(0.22, 0.34)
            P.part = P.r.random()
            P.box(x, 0.08, z + 0.04, x + w, 0.38, z + 0.04 + h, 'fabric' if P.r.random() < 0.6 else 'wood', bevel=0.004)
            x += w + 0.004
            if P.r.random() < 0.06:
                x += 0.12
    for x in (-0.5, 0.5):
        P.spike((x, 0.25, 2.8), (x, 0.25, 3.1), 0.06, 'trim', 0.0, n=4)
    P.col_box(-1, 0, 0, 1, 0.5, 2.8)
    return P


def altar():
    """Black-marble altar block with a carved tracery front, steps and two spiked candle stands."""
    P = Piece('SM_GehI_Altar_Block_Carved', 162, 'int')
    P.box(-1.4, -0.9, 0, 1.4, 0.9, 0.18, 'trim', bevel=0.03)
    P.box(-1.2, -0.7, 0.18, 1.2, 0.7, 0.36, 'trim', bevel=0.03)
    P.box(-1.0, -0.5, 0.36, 1.0, 0.5, 1.1, 'marble', bevel=0.02)
    P.box(-1.12, -0.6, 1.1, 1.12, 0.6, 1.22, 'trim', bevel=0.03)
    hm = tracery_panel(190, 60, seed=9)
    relief(P, hm, (-0.95, -0.5, 0.45), (1, 0, 0), (0, 0, 1), (0, -1, 0), 1.9, 0.6, 'trim')
    for s in (-1, 1):
        P.cyl((s * 0.95, 0.0), 0.05, 1.22, 1.9, 'metal', n=8)
        P.cyl((s * 0.95, 0.0), 0.12, 1.22, 1.3, 'metal', n=8)
        for k in range(3):
            a = k * 2 * math.pi / 3
            P.spike((s * 0.95, 0, 1.8), (s * 0.95 + math.cos(a) * 0.14, math.sin(a) * 0.14, 1.95), 0.02, 'metal', 0.02, n=4)
            candle(P, (s * 0.95 + math.cos(a) * 0.14, math.sin(a) * 0.14, 1.95), 0.22)
    P.col_box(-1.4, -0.9, 0, 1.4, 0.9, 1.25)
    return P


def sarcophagus():
    P = Piece('SM_GehI_Sarcophagus_Carved', 163, 'int')
    P.box(-1.05, -0.5, 0, 1.05, 0.5, 0.2, 'trim', bevel=0.03)
    P.box(-1.0, -0.45, 0.2, 1.0, 0.45, 0.8, 'marble', bevel=0.03)
    hm = tracery_panel(190, 46, seed=11)
    relief(P, hm, (-0.95, -0.45, 0.28), (1, 0, 0), (0, 0, 1), (0, -1, 0), 1.9, 0.46, 'trim')
    relief(P, hm, (0.95, 0.45, 0.28), (-1, 0, 0), (0, 0, 1), (0, 1, 0), 1.9, 0.46, 'trim')
    # lid: a ridged lid with a stylised sleeping effigy (lumps) and spiked corners
    P.box(-1.08, -0.52, 0.8, 1.08, 0.52, 0.92, 'trim', bevel=0.04)
    lump(P, (0.0, 0.0, 1.0), (0.95, 0.3, 0.14), amp=0.03)
    lump(P, (-0.7, 0.0, 1.08), (0.17, 0.15, 0.13), amp=0.05)
    lump(P, (-0.1, 0.0, 1.1), (0.5, 0.24, 0.12), amp=0.05)
    for s in (-1, 1):
        lump(P, (0.12, s * 0.16, 1.14), (0.3, 0.07, 0.06), amp=0.05)
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.spike((sx * 1.0, sy * 0.46, 0.92), (sx * 1.0, sy * 0.46, 1.25), 0.07, 'trim', 0.0, n=5)
    P.col_box(-1.08, -0.52, 0, 1.08, 0.52, 1.25)
    return P


def banner():
    P = Piece('SM_GehI_Banner_Wall_Long', 164, 'int')
    P.box(-0.55, -0.06, 3.0, 0.55, 0.04, 3.08, 'metal', bevel=0.01)
    for s in (-1, 1):
        P.spike((s * 0.55, -0.02, 3.04), (s * 0.7, -0.02, 3.04), 0.04, 'metal', 0.05, n=5)
    nx_, nz = 12, 24
    seed = P.r.uniform(0, 40)
    pts = lambda i, j, side: Vector((-0.45 + 0.9 * i / nx_, -0.04 - side * 0.01 - 0.03 * math.sin(i * 0.9 + seed) * (1 - j / nz) - 0.02 * noise.noise(Vector((i * 0.3, j * 0.2, seed))),
                                    3.0 - 2.6 * j / nz + (0.0 if True else 0)))
    for j in range(nz):
        for i in range(nx_):
            lo = abs(i - nx_ / 2 + 0.5) / (nx_ / 2)
            vis = (j / nz) <= 1.0 - 0.55 * lo * 1.0 + 0.0
            if not vis:
                continue
            q = [pts(i, j, 0), pts(i + 1, j, 0), pts(i + 1, j + 1, 0), pts(i, j + 1, 0)]
            P.shade = 0.8
            P.quad(q, 'fabric'); P.quad(q[::-1], 'fabric')
    # gold-thread emblem: a spiked flame glyph
    for k in range(5):
        a = (k - 2) * 0.3
        P.spike((math.sin(a) * 0.05, -0.075, 2.1), (math.sin(a) * 0.28, -0.075, 2.1 + 0.5 * math.cos(a)), 0.03, 'metal', 0.0, n=4)
    P.shade = 1.0
    P.col_box(-0.6, -0.1, 0.4, 0.6, 0.05, 3.1)
    return P
