"""Gehenna CITY skyline pieces: the dense, tall, terraced gothic city. Arched viaducts, terrace walls with planting, hedges,
a tall lit gothic wall, and spires. Same 4 m grid as the rest."""
from glib import *
from pieces_wall import shell, arch_ring, lancet_window, window_fill, FRONT, ROOM, CORE
from pieces_tower import masonry_box, lump
from city_walls import lantern, lit_fill


def _fb(y):
    return Frame((0, y, 0), (1, 0, 0), (0, 0, 1), (0, -1 if y < 0 else 1, 0))


def viaduct_span():
    """Pointed-arch viaduct, 8 m long, 3 m wide, deck at z = 7.4 with a pierced parapet and lamps. Pivot at the middle of the foot (y = 0 is the deck centre line)."""
    P = Piece('SM_GehC_Viaduct_Span_8m', 801, 'sky')
    O = pointed(-2.6, 2.6, 0, 3.6, r=3.4)
    top = 7.4
    reg = sbox(-4, 0, 4, top).difference(O)
    for q in polys_of(reg, 1e-3):
        P._new_part(); P.prism(rings(q), Frame((0, -1.2, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), 0, 2.4, 'marble', shade=0.55)
    for y in (-1.2, 1.2):
        fr = Frame((0, y, 0), (1, 0, 0), (0, 0, 1), (0, -1 if y < 0 else 1, 0))
        P.masonry(reg, fr, 0, 0.14, 'marble', courses=(0.3, 0.46), widths=(0.5, 0.95))
        ring = O.buffer(0.3, join_style=1, resolution=6).difference(O).intersection(sbox(-4, 0, 4, top - 0.1))
        for q in polys_of(ring, 1e-3):
            P._new_part(); P.prism(rings(q.simplify(0.003)), fr, 0.1, 0.27, 'trim', bevel=0.02)
        P.box(-4, y - 0.18 if y > 0 else y - 0.2, top - 0.18, 4, y + 0.2 if y > 0 else y + 0.18, top + 0.12, 'trim', bevel=0.03)
        n = 16
        wc = 8.0 / n
        pr = sbox(0, 0, 8.0, 0.95)
        for i in range(n):
            pr = pr.difference(pointed(i * wc + 0.1, (i + 1) * wc - 0.1, 0.2, 0.5, r=wc * 0.5))
        frp = Frame((-4, y, top + 0.12), (1, 0, 0), (0, 0, 1), (0, -1 if y < 0 else 1, 0))
        for q in polys_of(pr, 1e-3):
            P._new_part(); P.prism(rings(q.simplify(0.004)), Frame((-4, y + (0.06 if y < 0 else -0.06) * 0, top + 0.12), (1, 0, 0), (0, 0, 1), (0, 1, 0)), -0.06, 0.06, 'trim', bevel=0.012)
        for x in np.linspace(-4, 4, 5):
            P.box(x - 0.12, y - 0.12, top + 0.12, x + 0.12, y + 0.12, top + 1.2, 'trim', bevel=0.02)
            P.spike((x, y, top + 1.2), (x, y, top + 1.65), 0.1, 'trim', 0.0, n=4)
    P.box(-4, -1.0, top + 0.0, 4, 1.0, top + 0.05, 'floor', bevel=0.005)
    for x in (-3.9, 3.9):
        lantern(P, x * 0.0 + (-3.6 if x < 0 else 3.6), -1.2, top + 0.7, arm=0.0)
    P.col_box(-4, -1.3, 0, -2.6, 1.3, top + 1); P.col_box(2.6, -1.3, 0, 4, 1.3, top + 1)
    P.col_box(-2.6, -1.3, 3.8, 2.6, 1.3, top + 1)
    return P


def terrace_arcade():
    """Retaining wall 6 m high with three blind pointed arches and a planted terrace edge on top. Wall faces -y like the house walls."""
    P = Piece('SM_GehC_Terrace_Arcade_4m', 802, 'sky')
    arcs = [pointed(x - 0.55, x + 0.55, 1.2, 3.6, r=1.3) for x in (-1.25, 0, 1.25)]
    shell(P, arcs, Wd=4.0, Ht=6.0, ring=False)
    for a in arcs:
        for q in polys_of(a.buffer(0.1).difference(a), 1e-4):
            P._new_part(); P.prism(rings(q.simplify(0.003)), FRONT, 0.28, 0.36, 'trim', bevel=0.012)
    P.box(-2, 0.4, 5.95, 2, 2.4, 6.1, 'foliage', shade=0.6)
    for i in range(9):
        lump(P, (-1.8 + i * 0.45 + P.r.uniform(-0.1, 0.1), -0.15 + P.r.uniform(-0.05, 0.05), 6.2 + P.r.uniform(0, 0.15)), (0.3, 0.26, 0.28), mat='foliage', amp=0.35, n=(9, 7))
    for i in range(4):
        x = -1.5 + i
        P.spike((x, -0.25, 6.0), (x + P.r.uniform(-0.1, 0.1), -0.45, 5.0 - P.r.uniform(0, 0.6)), 0.05, 'foliage', 0.015, n=4)
    P.col_box(-2, -0.5, 0, 2, 0.4, 6.0)
    return P


def hedge_4m():
    P = Piece('SM_GehC_Hedge_Clipped_4m', 803, 'sky')
    P.box(-2, -0.4, 0, 2, 0.4, 0.15, 'trim', bevel=0.03)
    for i in range(11):
        lump(P, (-1.85 + i * 0.37, 0, 0.62), (0.28, 0.4, 0.5), mat='foliage', amp=0.22, n=(10, 8))
    P.col_box(-2, -0.45, 0, 2, 0.45, 1.1)
    return P


def gothic_wall_tall():
    """A tall lit window wall, 8 m high: three-light traceried window under a rose, string courses and gablets."""
    P = Piece('SM_GehC_Wall_Gothic_Tall_4m', 804, 'sky')
    O, lights = lancet_window(P, 0, 1.5, 3, 0.5, 0.2, zs=4.4, quatrefoil=True)
    shell(P, [O], Wd=4.0, Ht=8.0)
    lit_fill(P, O, lights)
    P.col_box(-2, -0.5, 0, 2, 0.4, 8.0)
    return P
