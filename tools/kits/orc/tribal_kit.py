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


def build_all(mats):
    return [
        ('houses', tribal_house('SM_OrcT_House_Small', 7, 8, tiers=(2.8, 2.6), windows=(0.0,))),
        ('houses', tribal_house('SM_OrcT_House_Tall', 7, 8, tiers=(2.8, 2.6, 2.6), windows=(-1.3, 1.3), deck_tiers=2)),
        ('houses', tribal_house('SM_OrcT_Longhouse', 7, 16, tiers=(2.8, 2.6), windows=(-1.6, 1.6), long_roof=True)),
        ('towers', watch_tower()),
        ('modules', wall_lap('blank')), ('modules', wall_lap('door')), ('modules', wall_lap('window')),
        ('modules', post_piece()), ('modules', roof_front_gable()),
        ('defence', tribal_wall()), ('defence', tribal_wall_corner()), ('defence', tribal_gate()), ('defence', bridge_tower()),
    ]


def sheet(objs, outdir, w=2400, h=1500):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.samples = 24
    scn.cycles.device = 'CPU'
    scn.view_settings.view_transform = 'Standard'
    scn.render.resolution_x, scn.render.resolution_y = w, h
    scn.render.filepath = os.path.join(outdir, 'tribal_kit_sheet.png')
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
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    bpy.context.collection.objects.link(cam)
    cam.data.lens = 34
    cam.location = (30, -84, 32)
    tgt = Vector((30, -6, 5))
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
    sheet(objs, rdir)
    for n, (g, o) in objs.items():
        print('%-30s %7d faces' % (n, len(o.data.polygons)))


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    main(a[0], a[1])
