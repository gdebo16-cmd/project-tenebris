"""Gehenna CITY furnishing that is new for town houses: cottage hearth, shop counter, shelf wall, stool. The rest is reused from the castle kit."""
from glib import *
from pieces_int import lathe
from pieces_tower import lump


def hearth_cottage():
    """Pointed stone hearth with a chimney breast to the ceiling, 2.8 m wide, 0.6 m deep. Back on y = 0, opens towards +y."""
    P = Piece('SM_GehC_Hearth_Cottage_3m', 601, 'furniture')
    op = pointed(-0.8, 0.8, 0.0, 0.8, r=0.95)
    reg = sbox(-1.4, 0, 1.4, 4.0).difference(op)
    fr = Frame((0, 0.0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))
    P.masonry(reg, fr, 0.02, 0.6, 'trim', courses=(0.3, 0.45), widths=(0.5, 0.9), tilt=0.006)
    for q in polys_of(op.buffer(0.14).difference(op).intersection(sbox(-1.4, 0, 1.4, 2.4)), 1e-4):
        P._new_part(); P.prism(rings(q.simplify(0.003)), fr, 0.55, 0.68, 'marble', bevel=0.02)
    P.box(-1.55, 0.0, 1.3, 1.55, 0.78, 1.46, 'marble', bevel=0.03)                              # mantel
    for s in (-1, 1):
        P.spike((s * 1.2, 0.5, 1.3), (s * 1.2, 0.62, 0.95), 0.1, 'trim', 0.03, n=4)
    P.box(-1.2, 0.0, 0.0, 1.2, 0.95, 0.12, 'marble', bevel=0.02)                                 # hearth stone
    P.box(-0.75, 0.02, 0.12, 0.75, 0.3, 0.2, 'metal', bevel=0.01)
    for sx in (-0.5, 0.5):                                                                      # fire dogs
        P.box(sx - 0.03, 0.12, 0.12, sx + 0.03, 0.5, 0.36, 'metal', bevel=0.008)
        P.spike((sx, 0.12, 0.36), (sx, 0.12, 0.52), 0.04, 'metal', 0.0, n=4)
    for i in range(12):
        lump(P, (P.r.uniform(-0.45, 0.45), P.r.uniform(0.15, 0.35), 0.2), (0.1, 0.07, 0.05), mat='glow', amp=0.25, n=(7, 5))
    P.box(-0.35, 0.12, 0.2, 0.35, 0.18, 0.7, 'wood') if False else None
    for k in range(3):
        P.spike((-0.5 + k * 0.5, 0.2, 0.2), (-0.35 + k * 0.4, 0.3, 0.55), 0.05, 'wood', 0.03, n=5)
    P.col_box(-1.4, 0, 0, 1.4, 0.6, 4.0)
    return P


def shop_counter():
    P = Piece('SM_GehC_Counter_Shop_3m', 602, 'furniture')
    P.box(-1.5, -0.4, 0.0, 1.5, 0.4, 0.88, 'wood', bevel=0.02)
    for i in range(5):
        x = -1.45 + i * 0.58
        for q in polys_of(pointed(x + 0.05, x + 0.5, 0.1, 0.55, r=0.3).buffer(0), 1e-4):
            P._new_part(); P.prism(rings(q), Frame((0, -0.4, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)), 0, 0.03, 'trim', bevel=0.008)
    P.box(-1.58, -0.46, 0.88, 1.58, 0.46, 0.97, 'marble', bevel=0.025)
    P.box(-0.8, 0.5, 0.0, 0.8, 0.52, 0.01, 'wood') if False else None
    for k in range(4):                                             # scales, jars and a ledger on top
        lump(P, (-1.1 + k * 0.28, 0.0, 1.05), (0.1, 0.1, 0.1), mat='glass' if k % 2 else 'trim', amp=0.1, n=(10, 7))
    P.box(0.5, -0.2, 0.97, 1.0, 0.2, 1.02, 'fabric', bevel=0.01)
    P.spike((1.2, 0.0, 0.97), (1.2, 0.0, 1.5), 0.02, 'metal', 0.02, n=5)
    P.spike((0.95, 0.0, 1.5), (1.45, 0.0, 1.5), 0.015, 'metal', 0.015, n=5)
    P.col_box(-1.6, -0.46, 0, 1.6, 0.46, 0.97)
    return P


def shelf_wall():
    P = Piece('SM_GehC_Shelf_Wall_2m', 603, 'furniture')
    for z in (0.8, 1.45, 2.1):
        P.box(-1.0, 0.0, z, 1.0, 0.3, z + 0.045, 'wood', bevel=0.01)
        for i in range(8):
            x = -0.85 + i * 0.24 + P.r.uniform(-0.03, 0.03)
            kind = P.r.choice(('trim', 'glass', 'fabric', 'metal'))
            lump(P, (x, 0.15, z + 0.045 + 0.08), (0.07, 0.07, 0.09 + P.r.uniform(0, 0.05)), mat=kind, amp=0.08, n=(8, 6))
    for s in (-1, 1):
        P.spike((s * 0.9, 0.0, 0.7), (s * 0.9, 0.3, 0.9), 0.04, 'metal', 0.02, n=4)
    P.col_box(-1.0, 0.0, 0.7, 1.0, 0.32, 2.3)
    return P


def stool():
    P = Piece('SM_GehC_Stool_Round', 604, 'furniture')
    P.cyl((0, 0), 0.22, 0.44, 0.5, 'wood', n=12)
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.3
        P.spike((math.cos(a) * 0.17, math.sin(a) * 0.17, 0.46), (math.cos(a) * 0.26, math.sin(a) * 0.26, 0.0), 0.03, 'wood', 0.025, n=5)
    P.col_box(-0.28, -0.28, 0, 0.28, 0.28, 0.5)
    return P
