"""Orc tribal timber kit (v6): carved-timber houses, longhouse, watch tower and modular wall/post/roof pieces,
built in the style of the hero house. Run: python tribal_kit.py <fbx dir> <render dir>
Same units, material slots and pivots as orc_kit.py (1 Blender unit = 1 m; pivot at footprint centre on the ground).
Front of every building is -y."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orc_kit import *
from hero_house import laps, carved_post, frieze

ZB = 1.6          # rock base height


def tribal_house(name, W, D, tiers=(2.8, 2.6), windows=(0.0,), deck_tiers=1, long_roof=False):
    P = Piece(name)
    T = 0.9
    dw, dh = 1.2, 2.5
    z_levels = [ZB]
    for h in tiers:
        z_levels.append(z_levels[-1] + h)
    ztop = z_levels[-1]
    # rock base, front with a doorway
    def base_wall(length, holes, cx, cy, rot):
        Q = Piece('t', seed=int(cx * 3 + cy * 5 + length) + 5)
        Q.stone_wall(-length / 2, length / 2, 0, ZB, T, holes=holes)
        P.absorb(Q, cx, cy, rot)
    base_wall(W, [], 0, D / 2 - T / 2, 0)
    base_wall(W, [(-dw / 2, dw / 2, 0, ZB)], 0, -D / 2 + T / 2, 0)
    base_wall(D - 2 * T, [], -W / 2 + T / 2, 0, 90)
    base_wall(D - 2 * T, [], W / 2 - T / 2, 0, 90)
    for i, h in enumerate(tiers):
        z0, z1 = z_levels[i], z_levels[i + 1]
        ins = 0.0 if i == 0 else 0.25 + 0.15 * (i - 1)
        w_, d_ = W - 2 * ins, D - 2 * ins
        P.box(-w_ / 2 + 0.25, -d_ / 2 + 0.3, z0, w_ / 2 - 0.25, d_ / 2 - 0.25, z1, 'timber')   # core behind the siding
        laps(P, w_ - 0.4, z0, z1, 0, 0, d_ / 2 - 0.2)
        for sx in (-1, 1):
            laps(P, d_ - 0.8, z0, z1, 90, sx * (w_ / 2 - 0.2), 0)
        if i == 0:
            for sx in (-1, 1):
                laps(P, W / 2 - dw / 2 - 0.15, z0, z1, 0, sx * (W / 4 + dw / 4 + 0.075), -d_ / 2 + 0.2)
            for px in (-dw / 2 - 0.2, dw / 2 + 0.2):
                carved_post(P, px, -d_ / 2 + 0.2, z0, z1)
            P.blk((0, -d_ / 2 + 0.2, dh + 0.12), (dw + 0.7, 0.3, 0.26), 'timber', bevel=0.04, res=0.5, wonky=0.01)
        else:
            laps(P, w_ - 0.4, z0, z1, 0, 0, -d_ / 2 + 0.2)
            wy = -d_ / 2 + 0.14
            for wx in windows:
                P.blk((wx, wy, z0 + 1.45), (1.5, 0.2, 1.9), 'timber', bevel=0.04, res=0.6, wonky=0.006)
                P.blk((wx, wy - 0.03, z0 + 1.45), (1.2, 0.12, 1.6), 'iron', bevel=0.02, res=0.8)
                for k in range(-3, 4):
                    P.beam((wx + k * 0.17, wy - 0.1, z0 + 0.7), (wx + k * 0.17 + 0.28, wy - 0.1, z0 + 2.1), 0.04, 'timber')
                    P.beam((wx + k * 0.17 + 0.28, wy - 0.1, z0 + 0.7), (wx + k * 0.17, wy - 0.1, z0 + 2.1), 0.04, 'timber')
                for sx in (-1, 1):
                    P.blk((wx + sx * 1.0, wy - 0.06, z0 + 1.45), (0.55, 0.06, 1.8), 'hide', bevel=0.015, res=0.6, wonky=0.01)
        for (x, y) in ((-w_ / 2 + 0.2, -d_ / 2 + 0.2), (w_ / 2 - 0.2, -d_ / 2 + 0.2), (-w_ / 2 + 0.2, d_ / 2 - 0.2), (w_ / 2 - 0.2, d_ / 2 - 0.2)):
            carved_post(P, x, y, z0, z1)
        P.blk((0, -d_ / 2 + 0.15, z1 - 0.1), (w_ + 0.4, 0.3, 0.3), 'timber', bevel=0.05, lump=0.008, res=0.8, wonky=0.01)
        frieze(P, -w_ / 2, w_ / 2, -d_ / 2, z1 - 0.2)
        if i < deck_tiers:
            gallery_front(P, w_, d_, 0.0, dw, z1, depth=1.5)
            frieze(P, -w_ / 2 + 0.2, w_ / 2 - 0.2, -d_ / 2 - 1.6, z1 - 0.1)
            if i == deck_tiers - 1:
                for sx in (-1, 1):
                    P.beam((sx * 1.7, -d_ / 2 - 1.2, z1 + 0.1), (sx * 1.7, -d_ / 2 - 1.2, z1 + 2.6), 0.22, 'timber')
                R2 = roof_gable(3.4, 2.2, 'r2', oh=0.5, pitch=58)
                P.absorb(R2, 0, -d_ / 2 - 0.7, 90, z1 + 2.7)
    for sx in (-1, 1):
        for k in range(max(3, int(D // 1.6))):
            y = -D / 2 + 0.9 + k * 1.6
            if y > D / 2 - 0.5:
                break
            P.beam((sx * (W / 2 - 0.4), y, ztop - 0.1), (sx * (W / 2 + 0.7), y, ztop + 0.2), 0.16, 'timber')
            P.beam((sx * (W / 2 - 0.4), y, ztop - 1.0), (sx * (W / 2 + 0.5), y, ztop - 0.05), 0.12, 'timber')
    R = roof_gable(D, W - 0.0, 'r', oh=0.9, pitch=62 if not long_roof else 58)
    P.absorb(R, 0, 0, 90, ztop)
    return P


def watch_tower():
    P = Piece('SM_OrcT_Watch_Tower')
    S = 5.0
    T = 1.0
    ZB_ = 3.0
    z1, z2 = 6.0, 8.5
    for (L, cx, cy, rot, holes) in ((S, 0, S / 2 - T / 2, 0, []), (S, 0, -S / 2 + T / 2, 0, [(-0.6, 0.6, 0, 2.5)]),
                                    (S - 2 * T, -S / 2 + T / 2, 0, 90, []), (S - 2 * T, S / 2 - T / 2, 0, 90, [])):
        Q = Piece('t', seed=int(cx * 5 + cy * 3) + 12)
        Q.stone_wall(-L / 2, L / 2, 0, ZB_, T, holes=holes)
        P.absorb(Q, cx, cy, rot)
    for i, (z0, z1_, ins) in enumerate(((ZB_, z1, 0.0), (z1, z2, 0.5))):
        w_ = S - 2 * ins
        P.box(-w_ / 2 + 0.25, -w_ / 2 + 0.25, z0, w_ / 2 - 0.25, w_ / 2 - 0.25, z1_, 'timber')
        for (L, cx, cy, rot) in ((w_ - 0.4, 0, w_ / 2 - 0.2, 0), (w_ - 0.4, 0, -w_ / 2 + 0.2, 0), (w_ - 0.8, -w_ / 2 + 0.2, 0, 90), (w_ - 0.8, w_ / 2 - 0.2, 0, 90)):
            laps(P, L, z0, z1_, rot, cx, cy)
        for sx in (-1, 1):
            for sy in (-1, 1):
                carved_post(P, sx * (w_ / 2 - 0.2), sy * (w_ / 2 - 0.2), z0, z1_)
        for rot in (0, 90, 180, 270):
            Q = Piece('t', seed=rot + i * 7)
            frieze(Q, -w_ / 2, w_ / 2, -w_ / 2, z1_ - 0.2)
            P.absorb(Q, rot=rot)
    # a balcony ring around tier one with lattice rails and bracket posts
    for rot in (0, 90, 180, 270):
        Q = Piece('t', seed=rot + 3)
        x = -S / 2 - 0.8
        while x < S / 2 + 0.7:
            wd = P.r.uniform(0.28, 0.34)
            Q.blk((x + wd / 2, -S / 2 - 0.5, z1 + 0.06), (wd - 0.01, 1.0, 0.14), 'timber', bevel=0.02, res=0.5, wonky=0.006)
            x += wd
        lattice_rail(Q, -S / 2 - 0.8, S / 2 + 0.8, -S / 2 - 1.0, z1 + 0.13, h=1.0)
        for px in (-S / 2 - 0.6, 0, S / 2 + 0.6):
            Q.beam((px, -S / 2 - 0.9, z1 - 1.4), (px, -S / 2 - 0.9, z1 - 0.1), 0.18, 'timber')
            Q.beam((px, -S / 2 - 0.9, z1 - 1.4), (px, -S / 2 + 0.1, z1 - 0.1), 0.12, 'timber')
        P.absorb(Q, rot=rot)
    # slatted louver band on tier two and the first hip roof
    for rot in (0, 90, 180, 270):
        Q = Piece('t', seed=rot + 5)
        for k in range(8):
            Q.blk((0, -S / 2 + 0.5 - 0.05, z2 - 0.25 - k * 0.14), (2.2, 0.06, 0.1), 'timber', bevel=0.012, res=1.0, wonky=0.004)
        P.absorb(Q, rot=rot)
    R = Piece('r', seed=9)
    pyramid(R, 3.4, 1.9, 0.02)
    P.absorb(R, 0, 0, 0, z2 - 0.1)
    # a slatted drum rising from the roof, and the second, smaller roof with tusks
    zd = z2 + 0.9
    for rot in (0, 90, 180, 270):
        Q = Piece('t', seed=rot + 8)
        Q.box(-1.2, -1.2, 0, 1.2, -1.0, 1.5, 'timber', j=0.01)
        for k in range(-3, 4):
            Q.beam((k * 0.3, -1.25, 0.1), (k * 0.3 + 0.3, -1.25, 1.4), 0.05, 'timber')
            Q.beam((k * 0.3 + 0.3, -1.25, 0.1), (k * 0.3, -1.25, 1.4), 0.05, 'timber')
        P.absorb(Q, rot=rot, dz=zd)
    R = Piece('r', seed=10)
    pyramid(R, 2.1, 2.2, 0.02)
    P.absorb(R, 0, 0, 0, zd + 1.4)
    for sgn in (-1, 1):
        tusk(P, (0, 0, zd + 1.4 + 2.2), (sgn * 0.35, 0, 1), (sgn, 0, 0.3), 1.6, 0.2)
    for cx in (-1, 1):
        for cy in (-1, 1):
            tusk(P, (cx * 3.3, cy * 3.3, z2 - 0.05), (cx, cy, 0.5), (0, 0, 1), 1.3, 0.2)
    return P


def wall_lap(kind):
    """A 4 m x 3 m modular timber wall bay (outer face -y), pivot at the middle of its foot. kind: blank | door | window."""
    P = Piece('SM_OrcT_Wall_Lap_' + kind.capitalize())
    L, H = 4.0, 3.0
    gap = kind == 'door'
    if gap:
        P.box(-L / 2 + 0.1, -0.15, 0, -0.6, 0.15, H, 'timber')
        P.box(0.6, -0.15, 0, L / 2 - 0.1, 0.15, H, 'timber')
        P.box(-0.6, -0.15, 2.5, 0.6, 0.15, H, 'timber')
    else:
        P.box(-L / 2 + 0.1, -0.15, 0, L / 2 - 0.1, 0.15, H, 'timber')
    if gap:
        for sx in (-1, 1):
            laps(P, L / 2 - 0.75, 0, H, 0, sx * (L / 4 + 0.375), -0.2)
        P.blk((0, -0.15, 2.5), (1.5, 0.3, 0.26), 'timber', bevel=0.04, res=0.5, wonky=0.01)
    else:
        laps(P, L - 0.3, 0, H, 0, 0, -0.2)
    if kind == 'window':
        wy = -0.34
        P.blk((0, wy, 1.6), (1.5, 0.2, 1.7), 'timber', bevel=0.04, res=0.6, wonky=0.006)
        P.blk((0, wy - 0.03, 1.6), (1.2, 0.12, 1.4), 'iron', bevel=0.02, res=0.8)
        for k in range(-3, 4):
            P.beam((k * 0.17, wy - 0.1, 1.0), (k * 0.17 + 0.28, wy - 0.1, 2.2), 0.04, 'timber')
            P.beam((k * 0.17 + 0.28, wy - 0.1, 1.0), (k * 0.17, wy - 0.1, 2.2), 0.04, 'timber')
    for sx in (-1, 1):
        carved_post(P, sx * (L / 2 - 0.2), -0.2, 0, H)
    frieze(P, -L / 2, L / 2, -0.2, H - 0.2)
    return P


def post_piece():
    P = Piece('SM_OrcT_Post_Carved_3m')
    carved_post(P, 0, 0, 0, 3.0)
    return P


def roof_front_gable():
    """The hero roof on its own: 8 x 7 footprint, gable at the front (-y), pivot at the wall top."""
    P = Piece('SM_OrcT_Roof_Gable_8x7')
    R = roof_gable(8, 7, 'r', oh=0.9, pitch=62)
    P.absorb(R, 0, 0, 90, 0)
    return P



def tribal_wall():
    """4 m wall bay: rock base, timber hoarding tier with lattice slits and a thatch lean-to roof. Outer face +y like the orc walls."""
    P = Piece('SM_OrcT_Wall_Straight')
    T = 1.6
    P.stone_wall(-2, 2, 0, 3.2, T)
    z0, z1 = 3.2, 5.2
    P.box(-1.95, -0.2, z0, 1.95, 0.7, z1, 'timber')
    laps(P, 3.7, z0, z1, 180, 0, 0.75)            # siding on the outer (+y) face
    for x in (-1.85, 0.0, 1.85):
        carved_post(P, x, 0.75, z0, z1)
        P.blk((x, -0.75, (z0 + z1) / 2), (0.28, 0.28, z1 - z0), 'timber', bevel=0.05, res=0.5, wonky=0.008)
    P.blk((0, 0.95, z0 + 1.0), (1.3, 0.2, 0.7), 'timber', bevel=0.04, res=0.6, wonky=0.006)            # lattice slit
    for k in range(-3, 4):
        P.beam((k * 0.16, 1.07, z0 + 0.7), (k * 0.16 + 0.26, 1.07, z0 + 1.3), 0.035, 'timber')
        P.beam((k * 0.16 + 0.26, 1.07, z0 + 0.7), (k * 0.16, 1.07, z0 + 1.3), 0.035, 'timber')
    lattice_rail(P, -1.9, 1.9, -0.75, z0 + 0.0, h=1.0)                       # open inner side
    frieze(P, -2, 2, 0.98, z1 - 0.15, 1)
    d = Vector((0, -1.0, 0.45)).normalized()
    nrm = Vector((0, 0.45, 1.0)).normalized()
    for k in range(7):
        t = k / 6
        x = -2.1 + (0.1 if k % 2 else 0.0)
        while x < 2.1:
            x1 = min(x + P.r.uniform(0.1, 0.17), 2.1)
            c = Vector(((x + x1) / 2, 1.3 - t * 2.1, z1 + 0.15 + t * 0.95)) + nrm * 0.03
            P.shingle(c, (1, 0, 0), nrm, d, x1 - x + 0.03, 0.9, moss=0.06, thick=3.0)
            x = x1
    return P


def tribal_wall_corner():
    P = Piece('SM_OrcT_Wall_Corner')
    T = 1.6
    P.stone_wall(-0.8, 0.8, 0, 3.2, 1.6)
    for rot in (0, 90):
        Q = Piece('t', seed=rot + 2)
        Q.stone_wall(0.8, 2.0, 0, 3.2, T)
        P.absorb(Q, rot=rot)
    carved_post(P, 0, 0, 3.2, 6.4)
    tusk(P, (0, 0, 6.35), (0.2, 0.2, 1), (1, 1, 0.3), 1.4, 0.24)
    return P


def tribal_gate():
    """Gatehouse 8 wide x 4 deep: rock base with a corbelled passage, timber tier with a front gallery, A-frame roof."""
    P = Piece('SM_OrcT_Gatehouse')
    steps = [(0, 3.0, 1.8), (3.0, 3.6, 1.7), (3.6, 4.1, 1.4), (4.1, 4.5, 1.0)]
    holes = [(-hw, hw, a, b) for a, b, hw in steps]
    Q = Piece('t', seed=88)
    Q.stone_wall(-4, 4, 0, 4.6, 4.0, holes=holes)
    P.absorb(Q)
    z0, z1 = 4.6, 7.6
    P.box(-3.7, -1.6, z0, 3.7, 1.6, z1, 'timber')
    for (L, cx, cy, rot) in ((7.6, 0, 1.8, 0), (7.6, 0, -1.8, 0)):
        laps(P, L, z0, z1, rot, cx, cy)
    for (x, y) in ((-3.8, -1.8), (3.8, -1.8), (-3.8, 1.8), (3.8, 1.8)):
        carved_post(P, x, y, z0, z1)
    frieze(P, -3.8, 3.8, -2.0, z1 - 0.2)
    # a front gallery deck on top of the stone, posts to the ground (skipping the gateway)
    gallery_front(P, 8.0, 4.0, 0.0, 3.8, z0, depth=1.4)
    # window with lattice above the gateway
    for k in range(-3, 4):
        P.beam((k * 0.2, -2.1, z0 + 0.9), (k * 0.2 + 0.32, -2.1, z0 + 2.3), 0.045, 'timber')
        P.beam((k * 0.2 + 0.32, -2.1, z0 + 0.9), (k * 0.2, -2.1, z0 + 2.3), 0.045, 'timber')
    R = roof_gable(4.0, 8.0, 'r', oh=0.8, pitch=55)
    P.absorb(R, 0, 0, 90, z1)
    # spiked crest beam over the passage like the stone gate
    for s_ in (-1, 1):
        tusk(P, (s_ * 3.6, -2.4, 4.7), (s_, 0, 0.4), (0, 0, 1), 1.8, 0.28)
    return P


def bridge_tower():
    """Anchor tower for the rope bridge: 4x4 rock base, two timber tiers, a landing deck out of the +x side at z = 4.5."""
    P = Piece('SM_OrcT_Bridge_Tower')
    S = 4.0
    T = 1.0
    for (L, cx, cy, rot, holes) in ((S, 0, S / 2 - T / 2, 0, []), (S, 0, -S / 2 + T / 2, 0, [(-0.55, 0.55, 0, 2.3)]),
                                    (S - 2 * T, -S / 2 + T / 2, 0, 90, []), (S - 2 * T, S / 2 - T / 2, 0, 90, [])):
        Q = Piece('t', seed=int(cx * 5 + cy * 3) + 22)
        Q.stone_wall(-L / 2, L / 2, 0, 2.6, T, holes=holes)
        P.absorb(Q, cx, cy, rot)
    for i, (z0, z1, ins) in enumerate(((2.6, 5.2, 0.0), (5.2, 7.4, 0.3))):
        w_ = S - 2 * ins
        P.box(-w_ / 2 + 0.25, -w_ / 2 + 0.25, z0, w_ / 2 - 0.25, w_ / 2 - 0.25, z1, 'timber')
        for (L, cx, cy, rot) in ((w_ - 0.4, 0, w_ / 2 - 0.2, 0), (w_ - 0.4, 0, -w_ / 2 + 0.2, 0), (w_ - 0.8, -w_ / 2 + 0.2, 0, 90), (w_ - 0.8, w_ / 2 - 0.2, 0, 90)):
            laps(P, L, z0, z1, rot, cx, cy)
        for sx in (-1, 1):
            for sy in (-1, 1):
                carved_post(P, sx * (w_ / 2 - 0.2), sy * (w_ / 2 - 0.2), z0, z1)
        frieze(P, -w_ / 2, w_ / 2, -w_ / 2, z1 - 0.2)
    # landing deck and lattice rail on the +x side, tusk-topped bridge posts
    x = S / 2
    while x < S / 2 + 1.5:
        P.blk((x + 0.15, 0, 4.56), (0.3, 2.0, 0.14), 'timber', bevel=0.02, res=0.5, wonky=0.006)
        x += 0.31
    for sy in (-1, 1):
        P.blk((S / 2 + 0.7, sy * 1.0, 4.25), (1.6, 0.2, 0.26), 'timber', bevel=0.03, res=0.5)
        Q = Piece('t', seed=sy + 70)
        lattice_rail(Q, 0.0, 1.5, 0.0, 0.0, h=1.0)
        P.absorb(Q, S / 2, sy * 1.0, 0, 4.63)
        P.beam((S / 2 + 1.3, sy * 1.0, 0.0), (S / 2 + 1.3, sy * 1.0, 4.4), 0.24, 'timber')
        tusk(P, (S / 2 + 1.3, sy * 1.0, 5.6), (0, sy * 0.15, 1), (0, sy, 0.2), 0.9, 0.16)
        P.blk((S / 2 + 1.3, sy * 1.0, 5.15), (0.26, 0.26, 1.5), 'timber', bevel=0.03, res=0.5)
    R = Piece('r', seed=31)
    pyramid(R, 2.6, 2.6, 0.02)
    P.absorb(R, 0, 0, 0, 7.3)
    for sgn in (-1, 1):
        tusk(P, (0, 0, 9.8), (sgn * 0.35, 0, 1), (sgn, 0, 0.3), 1.5, 0.2)
    return P



def tribal_stair(rise, name):
    """Timber stair, run along +x (bottom at x = -run/2, top at +run/2), 1.6 m wide, with stringers, lattice rails and carved posts."""
    P = Piece(name)
    n = int(round(rise / 0.2667))
    rs = rise / n
    run = n * 0.46
    for k in range(n):
        x0 = -run / 2 + k * 0.46
        P.blk((x0 + 0.23, 0, (k + 1) * rs - 0.06), (0.5, 1.45, 0.12), 'timber', bevel=0.02, lump=0.004, res=0.5, wonky=0.006, shade=(P.r.uniform(0.75, 0.95),) * 3)
        P.blk((x0 + 0.02, 0, (k + 0.5) * rs - 0.06), (0.05, 1.4, rs), 'timber', bevel=0.01, res=0.6)
    for sy in (-1, 1):
        a = (-run / 2, sy * 0.78, 0.0)
        b = (run / 2, sy * 0.78, rise)
        P.beam((a[0], a[1], a[2] - 0.1), (b[0], b[1], b[2] - 0.1), 0.28, 'timber')
        for k in range(0, n + 1, 3):
            x = -run / 2 + k * 0.46
            z = k * rs
            P.blk((x, sy * 0.78, z + 0.55), (0.14, 0.14, 1.1), 'timber', bevel=0.02, res=0.6, wonky=0.004)
        P.beam((-run / 2, sy * 0.78, 1.05), (run / 2, sy * 0.78, rise + 1.05), 0.1, 'timber')
        P.beam((-run / 2, sy * 0.78, 0.55), (run / 2, sy * 0.78, rise + 0.55), 0.05, 'timber')
        carved_post(P, -run / 2, sy * 0.78, 0, 1.6)
        tusk(P, (-run / 2, sy * 0.78, 1.55), (0, sy * 0.1, 1), (-0.5, sy, 0.2), 0.7, 0.12)
    return P


def market_stall():
    P = Piece('SM_OrcT_Market_Stall')
    for sx in (-1, 1):
        for sy in (-1, 1):
            carved_post(P, sx * 1.4, sy * 0.9, 0, 2.6 if sy > 0 else 2.2)
    # counter with a plank front and a shelf behind
    P.blk((0, -0.9, 0.5), (2.6, 0.4, 1.0), 'timber', bevel=0.03, res=0.6, wonky=0.01)
    P.blk((0, -0.9, 1.06), (2.8, 0.6, 0.1), 'timber', bevel=0.03, res=0.6, wonky=0.006)
    P.blk((0, 0.8, 1.0), (2.6, 0.3, 0.08), 'timber', bevel=0.02, res=0.6)
    P.blk((0, 0.8, 1.7), (2.6, 0.3, 0.08), 'timber', bevel=0.02, res=0.6)
    # hide canopy sloping down to the front, scalloped fringe, tusks on the front posts
    d = Vector((0, -1.0, -0.22)).normalized()
    nrm = Vector((0, 0.22, 1.0)).normalized()
    P.blk((0, 0.0, 2.55), (3.2, 2.7, 0.06), 'hide', basis=((1, 0, 0), nrm, d), bevel=0.02, lump=0.02, res=0.5, wonky=0.02)
    x = -1.5
    while x < 1.55:
        P.blk((x, -1.38, 2.18), (0.22, 0.05, P.r.uniform(0.25, 0.45)), 'hide', bevel=0.015, res=0.5, wonky=0.01)
        x += 0.3
    P.beam((-1.6, -1.35, 2.2), (1.6, -1.35, 2.2), 0.1, 'timber', sag=0.04)
    for sx in (-1, 1):
        tusk(P, (sx * 1.4, -0.9, 2.15), (sx * 0.1, 0, 1), (sx, 0, 0.3), 0.9, 0.14)
    for k in range(5):                      # goods on the counter: sacks, a crate, hanging strips
        P.blk((-1.0 + k * 0.5, -0.9, 1.25), (0.32, 0.3, 0.3), 'hide', bevel=0.1, lump=0.02, res=0.5, wonky=0.03)
    return P


def market_table():
    P = Piece('SM_OrcT_Market_Table')
    P.blk((0, 0, 0.82), (2.0, 0.9, 0.1), 'timber', bevel=0.03, res=0.6, wonky=0.008)
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.blk((sx * 0.85, sy * 0.35, 0.4), (0.12, 0.12, 0.8), 'timber', bevel=0.02, res=0.6, wonky=0.006)
    P.blk((0, 0, 0.3), (1.7, 0.1, 0.1), 'timber', bevel=0.02, res=0.6)
    for k in range(4):
        P.blk((-0.6 + k * 0.4, 0.1 * (k % 2), 0.98), (0.26, 0.26, 0.26), 'hide' if k % 2 else 'bone', bevel=0.08, lump=0.02, res=0.5, wonky=0.02)
    return P


def lantern_post():
    P = Piece('SM_OrcT_Lantern_Post')
    P.blk((0, 0, 1.6), (0.26, 0.26, 3.2), 'timber', bevel=0.05, lump=0.008, res=0.5, wonky=0.01, chips=0.03)
    P.blk((0, 0, 0.15), (0.5, 0.5, 0.3), 'stone', bevel=0.05, lump=0.01, res=0.5, wonky=0.015, chips=0.05)
    sweep(P, [(0, 0, 3.0), (0.2, 0, 3.35), (0.65, 0, 3.55), (1.1, 0, 3.4)], 0.14, 0.08, 'timber')
    tusk(P, (0, 0, 3.15), (-0.3, 0, 1), (-1, 0, 0.3), 0.8, 0.12)
    P.blk((1.1, 0, 2.9), (0.3, 0.3, 0.45), 'iron', bevel=0.03, res=0.5)
    P.blk((1.1, 0, 2.9), (0.2, 0.2, 0.3), 'bone', bevel=0.03, res=0.5)
    P.blk((1.1, 0, 3.2), (0.4, 0.4, 0.08), 'iron', bevel=0.02, res=0.5)
    spike(P, (1.1, 0, 3.24), (1.1, 0, 3.5), 0.2, 'iron')
    return P


def banner_pole():
    P = Piece('SM_OrcT_Banner_Pole')
    P.blk((0, 0, 2.5), (0.2, 0.2, 5.0), 'timber', bevel=0.04, lump=0.008, res=0.5, wonky=0.01)
    P.blk((0, 0, 0.12), (0.7, 0.7, 0.24), 'stone', bevel=0.05, lump=0.01, res=0.5, wonky=0.015, chips=0.05)
    P.beam((-0.9, 0, 4.7), (0.9, 0, 4.7), 0.11, 'timber', sag=0.03)
    P.blk((0, 0.04, 3.7), (1.5, 0.03, 1.9), 'hide', bevel=0.01, lump=0.025, res=0.4, wonky=0.03)
    x = -0.7
    while x < 0.72:
        spike(P, (x, 0.04, 2.8), (x, 0.04, 2.35 - P.r.uniform(0, 0.2)), 0.2, 'hide')
        x += 0.28
    tusk(P, (0, 0, 5.0), (0.1, 0, 1), (1, 0, 0.3), 0.8, 0.14)
    return P


def totem_post():
    P = Piece('SM_OrcT_Totem_Post')
    for k, (w, h) in enumerate(((0.8, 0.9), (0.7, 0.8), (0.62, 0.8), (0.55, 0.7))):
        z = 0.1 + sum(hh for _, hh in ((0.8, 0.9), (0.7, 0.8), (0.62, 0.8), (0.55, 0.7))[:k]) + h / 2
        P.blk((0, 0, z), (w, w, h - 0.04), 'timber', bevel=0.07, lump=0.012, res=0.5, wonky=0.015, chips=0.05)
        P.blk((0, 0, z + h / 2 - 0.05), (w + 0.12, w + 0.12, 0.08), 'hide', bevel=0.02, res=0.5)
        for sx in (-1, 1):   # a pair of small tusk-brows on each block
            tusk(P, (sx * w / 2, -w / 2 - 0.02, z + 0.1), (sx * 0.4, -0.5, 0.3), (sx, 0, 0.8), 0.4 + 0.05 * k, 0.07)
    P.blk((0, 0, 0.12), (1.0, 1.0, 0.24), 'stone', bevel=0.06, lump=0.012, res=0.5, wonky=0.02, chips=0.06)
    for sx in (-1, 1):
        tusk(P, (sx * 0.15, 0, 3.4), (sx * 0.3, 0, 1), (sx, 0, 0.3), 1.2, 0.18)
    return P


def well():
    P = Piece('SM_OrcT_Well')
    n = 12
    for k in range(n):
        a = 2 * math.pi * k / n
        P.blk((1.0 * math.cos(a), 1.0 * math.sin(a), 0.5), (0.7, 0.45, 1.0), 'stone', basis=((-math.sin(a), math.cos(a), 0), (math.cos(a), math.sin(a), 0), (0, 0, 1)),
              bevel=0.08, lump=0.02, res=0.5, wonky=0.04, chips=0.08)
    for sx in (-1, 1):
        carved_post(P, sx * 1.05, 0, 1.0, 3.3)
    P.beam((-1.2, 0, 3.0), (1.2, 0, 3.0), 0.16, 'timber', sag=0.02)
    P.blk((0.0, 0, 3.0), (0.28, 0.28, 0.28), 'iron', bevel=0.06, res=0.5)
    R = roof_gable(2.6, 3.0, 'r', oh=0.4, pitch=55)
    P.absorb(R, 0, 0, 0, 3.3)
    return P


def tribal_fence():
    """4 m fence bay: carved posts, a lattice rail, and sharpened tips, like the balcony rails at ground level."""
    P = Piece('SM_OrcT_Fence_4')
    for x in (-1.95, 1.95):
        P.blk((x, 0, 0.8), (0.2, 0.2, 1.6), 'timber', bevel=0.04, lump=0.006, res=0.5, wonky=0.01, chips=0.03)
        spike(P, (x, 0, 1.55), (x, 0, 1.95), 0.2, 'timber')
    lattice_rail(P, -1.95, 1.95, 0.0, 0.1, h=1.2)
    return P


def bridge_pylon():
    """A tall open timber pylon (4x2) with crossbeams and tusk tops, to carry rope-bridge ends over a drop. Bridge deck height z = 5."""
    P = Piece('SM_OrcT_Bridge_Pylon')
    for sx in (-1, 1):
        for sy in (-1, 1):
            carved_post(P, sx * 1.7, sy * 0.8, 0, 6.2)
            tusk(P, (sx * 1.7, sy * 0.8, 6.1), (0, sy * 0.15, 1), (sx * 0.4, sy, 0.3), 1.0, 0.16)
        P.beam((sx * 1.7, -0.8, 0.4), (sx * 1.7, 0.8, 3.4), 0.18, 'timber')
        P.beam((sx * 1.7, 0.8, 0.4), (sx * 1.7, -0.8, 3.4), 0.18, 'timber')
    for z in (3.0, 5.0):
        P.beam((-1.7, -0.8, z), (1.7, -0.8, z), 0.24, 'timber')
        P.beam((-1.7, 0.8, z), (1.7, 0.8, z), 0.24, 'timber')
        for sx in (-1, 1):
            P.beam((sx * 1.7, -0.8, z), (sx * 1.7, 0.8, z), 0.24, 'timber')
    x = -1.8
    while x < 1.8:
        P.blk((x + 0.15, 0, 5.1), (0.3, 1.9, 0.12), 'timber', bevel=0.02, res=0.5, wonky=0.006)
        x += 0.31
    lattice_rail(P, -1.7, 1.7, -0.8, 5.17, h=1.0)
    lattice_rail(P, -1.7, 1.7, 0.8, 5.17, h=1.0)
    frieze(P, -1.7, 1.7, -0.95, 4.9)
    return P


def tribal_bridge(L, name, pier=False, hangers=True):
    """Rope-and-plank tribal bridge, L m long along x, 2.2 m wide, deck top z=0.1. Carved end posts with tusks, lattice hand rails, sagging ropes."""
    P = Piece(name)
    Wd = 2.2
    x = -L / 2 + 0.2
    while x < L / 2 - 0.15:
        wd = P.r.uniform(0.3, 0.38)
        P.blk((x + wd / 2, 0, 0.0), (wd - 0.04, Wd, 0.1), 'timber', bevel=0.02, lump=0.006, res=0.6, wonky=0.01, chips=0.03,
              shade=(P.r.uniform(0.7, 0.95),) * 3)
        x += wd
    for sy in (-1, 1):
        y = sy * (Wd / 2 + 0.02)
        P.blk((0, y, -0.22), (L, 0.2, 0.22), 'timber', bevel=0.03, lump=0.006, res=0.6, wonky=0.008)      # edge beam
        P.beam((-L / 2, y, -0.45), (L / 2, y, -0.45), 0.16, 'hide', sag=0.25 * L / 8)                     # deck rope
        for a in range(int(L // 4)):
            lattice_rail(P, -L / 2 + 0.3 + a * (L - 0.6) / (L // 4), -L / 2 + 0.3 + (a + 1) * (L - 0.6) / (L // 4), y, 0.1, h=1.1)
        P.beam((-L / 2, y, 1.4), (L / 2, y, 1.4), 0.12, 'hide', sag=0.1 * L / 8)                          # high hand rope
        n = int(L / 2)
        for k in range(n + 1):
            px = -L / 2 + 0.25 + k * (L - 0.5) / n
            P.blk((px, y, 0.6), (0.14, 0.14, 1.2), 'timber', bevel=0.02, res=0.6, wonky=0.006)
            P.beam((px, y, 1.2), (px, y, 0.1), 0.04, 'hide')
    # cross-beams under deck every 2 m
    for k in range(int(L / 2) + 1):
        px = -L / 2 + 0.25 + k * (L - 0.5) / int(L / 2)
        P.blk((px, 0, -0.2), (0.22, Wd + 0.3, 0.18), 'timber', bevel=0.03, res=0.5, wonky=0.008)
    for sx in (-1, 1):
        for sy in (-1, 1):
            carved_post(P, sx * (L / 2 - 0.05), sy * (Wd / 2 + 0.2), -0.4, 2.3)
            tusk(P, (sx * (L / 2 - 0.05), sy * (Wd / 2 + 0.2), 2.25), (0, sy * 0.15, 1), (sx * 0.3, sy, 0.3), 0.9, 0.15)
        P.blk((sx * (L / 2 - 0.05), 0, 2.0), (0.2, Wd + 0.6, 0.2), 'timber', bevel=0.03, res=0.5, wonky=0.008)  # gate beam
    if pier:  # mid pier: an A-frame under the deck
        for sy in (-1, 1):
            P.beam((0.0, sy * 1.5, -3.0), (0.0, sy * 0.9, -0.2), 0.25, 'timber')
        P.blk((0, 0, -1.5), (0.3, 3.0, 0.2), 'timber', bevel=0.03, res=0.5, wonky=0.008)
    return P


def build_all(mats):
    return [
        ('houses', tribal_house('SM_OrcT_House_Small', 7, 8, tiers=(2.8, 2.6), windows=(0.0,))),
        ('houses', tribal_house('SM_OrcT_House_Tall', 7, 8, tiers=(2.8, 2.6, 2.6), windows=(-1.3, 1.3), deck_tiers=2)),
        ('houses', tribal_house('SM_OrcT_Longhouse', 7, 16, tiers=(2.8, 2.6), windows=(-1.6, 1.6), long_roof=True)),
        ('towers', watch_tower()),
        ('modules', wall_lap('blank')), ('modules', wall_lap('door')), ('modules', wall_lap('window')),
        ('modules', post_piece()), ('modules', roof_front_gable()),
        ('stairs', tribal_stair(3.2, 'SM_OrcT_Stair_3m2')), ('stairs', tribal_stair(1.6, 'SM_OrcT_Stair_1m6')),
        ('props', market_stall()), ('props', market_table()), ('props', lantern_post()), ('props', banner_pole()), ('props', totem_post()),
        ('props', well()), ('props', tribal_fence()), ('defence', bridge_pylon()),
        ('bridges', tribal_bridge(8, 'SM_OrcT_Rope_Bridge_8m')), ('bridges', tribal_bridge(16, 'SM_OrcT_Rope_Bridge_16m')),
        ('bridges', tribal_bridge(12, 'SM_OrcT_Rope_Bridge_12m_Pier', pier=True)),
        ('defence', tribal_wall()), ('defence', tribal_wall_corner()), ('defence', tribal_gate()), ('defence', bridge_tower()),
    ]


def sheet(objs, outdir, w=2400, h=1500, name='tribal_kit_sheet.png', cam=None):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.samples = 24
    scn.cycles.device = 'CPU'
    scn.view_settings.view_transform = 'Standard'
    scn.render.resolution_x, scn.render.resolution_y = w, h
    scn.render.filepath = os.path.join(outdir, name)
    if 'sun' in bpy.data.objects:
        cam_loc, cam_tgt = cam if cam else ((30, -84, 32), (30, -6, 5))
        co = bpy.data.objects['cam']
        co.location = cam_loc
        co.rotation_euler = (Vector(cam_tgt) - co.location).to_track_quat('-Z', 'Y').to_euler()
        for o in bpy.data.objects:
            if o.name.startswith('Plane'):
                o.location = (cam_tgt[0], cam_tgt[1], -0.02)
        bpy.ops.render.render(write_still=True)
        return
    world = bpy.data.worlds.new('w')
    scn.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.66, 0.82, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = 0.8
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(55), math.radians(15), math.radians(-40))
    bpy.context.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=300, location=(20, 0, -0.02))
    g = bpy.context.object
    gm = bpy.data.materials.new('g')
    gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.12, 0.17, 0.08, 1)
    g.data.materials.append(gm)
    cam_o = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    bpy.context.collection.objects.link(cam_o)
    cam_loc, cam_tgt = cam if cam else ((30, -84, 32), (30, -6, 5))
    cam = cam_o
    cam.data.lens = 34
    cam.location = cam_loc
    tgt = Vector(cam_tgt)
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scn.camera = cam
    bpy.ops.render.render(write_still=True)


def main(fbxdir, rdir):
    os.makedirs(fbxdir, exist_ok=True)
    os.makedirs(rdir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = get_mats()
    objs = {}
    for grp, P in build_all(mats):
        objs[P.name] = (grp, P.build(mats))
    for name, (grp, ob) in objs.items():
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        d = os.path.join(fbxdir, grp)
        os.makedirs(d, exist_ok=True)
        bpy.ops.export_scene.fbx(filepath=os.path.join(d, name + '.fbx'), use_selection=True, axis_forward='-Y', axis_up='Z',
                                 mesh_smooth_type='FACE', add_leaf_bones=False, bake_space_transform=False)
    xs = {'SM_OrcT_House_Small': 0, 'SM_OrcT_House_Tall': 13, 'SM_OrcT_Longhouse': 27, 'SM_OrcT_Watch_Tower': 41}
    for n, x in xs.items():
        objs[n][1].location = (x, 0, 0)
    mx = 4
    for n in ('SM_OrcT_Wall_Lap_Blank', 'SM_OrcT_Wall_Lap_Door', 'SM_OrcT_Wall_Lap_Window', 'SM_OrcT_Post_Carved_3m'):
        objs[n][1].location = (mx - 2, -16, 0)
        mx += 6
    objs['SM_OrcT_Roof_Gable_8x7'][1].location = (-10, -17, 0)
    dx = 12
    for n in ('SM_OrcT_Wall_Straight', 'SM_OrcT_Wall_Corner', 'SM_OrcT_Gatehouse', 'SM_OrcT_Bridge_Tower'):
        objs[n][1].location = (dx + 14, -17, 0)
        dx += 12
    set_a = [n for n, (g, o) in objs.items() if g in ('houses', 'towers', 'modules') or n in ('SM_OrcT_Wall_Straight', 'SM_OrcT_Wall_Corner', 'SM_OrcT_Gatehouse', 'SM_OrcT_Bridge_Tower')]
    for n, (g, o) in objs.items():
        o.hide_render = n not in set_a and g in ('stairs', 'props', 'defence', 'bridges') and n not in ('SM_OrcT_Wall_Straight','SM_OrcT_Wall_Corner','SM_OrcT_Gatehouse','SM_OrcT_Bridge_Tower')
    sheet(objs, rdir)
    # second sheet: stairs, props and the pylon, laid out in a row
    for n, (g, o) in objs.items():
        o.hide_render = n in set_a or not (g in ('stairs', 'props') or n == 'SM_OrcT_Bridge_Pylon')
    x = 4
    for n in ('SM_OrcT_Stair_3m2', 'SM_OrcT_Stair_1m6', 'SM_OrcT_Market_Stall', 'SM_OrcT_Market_Table', 'SM_OrcT_Lantern_Post', 'SM_OrcT_Banner_Pole',
              'SM_OrcT_Totem_Post', 'SM_OrcT_Well', 'SM_OrcT_Fence_4', 'SM_OrcT_Bridge_Pylon'):
        o = objs[n][1]
        o.location = (x, -60, 0)
        x += 7 if 'Stair_3m2' in n else 5
    for n, (g, o) in objs.items():
        o.hide_render = g != 'bridges'
    by = -100
    for n in ('SM_OrcT_Rope_Bridge_8m', 'SM_OrcT_Rope_Bridge_12m_Pier', 'SM_OrcT_Rope_Bridge_16m'):
        objs[n][1].location = (0, by, 0)
        by -= 6
    sheet(objs, rdir, name='tribal_bridges_sheet.png', cam=((22, -112, 14), (0, -106, 1)))
    for n, (g, o) in objs.items():
        o.hide_render = g not in ('stairs', 'props') and n != 'SM_OrcT_Bridge_Pylon'
    sheet(objs, rdir, name='tribal_props_sheet.png', cam=((x / 2 - 3, -104, 18), (x / 2 - 3, -60, 3)))
    for n, (g, o) in objs.items():
        print('%-30s %7d faces' % (n, len(o.data.polygons)))


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    main(a[0], a[1])
