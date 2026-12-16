"""Gehenna CITY streets and street furniture: setts, kerbs, lane steps, plaza inlay, lamps, fountain, well, stall, bench, barrels."""
from glib import *
from pieces_tower import masonry_box, lump
from pieces_int import lathe, floor_tile, newel
from pieces_roof import tile_plane, ridge_roll
from city_roofs import add_roof
from city_walls import lantern

FLAT = Frame((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))        # drawing plane: u = x, v = y, depth up


def setts(P, region, z=0.0, depth=0.16, mat='floor', courses=(0.2, 0.3), widths=(0.2, 0.36), tilt=0.005):
    """Rounded, hand-laid cobble setts filling a region in plan; their tops sit at z."""
    fr = Frame((0, 0, z), (1, 0, 0), (0, 1, 0), (0, 0, 1))
    P.masonry(region, fr, -depth, 0.0, mat, courses=courses, widths=widths, joint=0.026, bevel=0.022, tilt=tilt)


def street_paving():
    P = Piece('SM_GehC_Street_Paving_4x4', 401, 'street')
    setts(P, sbox(-2, -2, 2, 2))
    P.box(-2, -2, -0.55, 2, 2, -0.15, 'marble', shade=0.5)
    P.col_box(-2, -2, -0.55, 2, 2, 0.0)
    return P


def street_gutter():
    """Paving with a shallow carved runnel down the middle (along x) so rain runs off; the runnel is a polished trim channel."""
    P = Piece('SM_GehC_Street_Paving_Gutter_4x4', 402, 'street')
    setts(P, sbox(-2, -2, 2, -0.22))
    setts(P, sbox(-2, 0.22, 2, 2))
    for sgn in (-1, 1):
        ya, yb = (-0.22, -0.1) if sgn < 0 else (0.1, 0.22)
        P._new_part(); P.box(-2, ya, -0.14, 2, yb, 0.0, 'trim', bevel=0.02)
    P.box(-2, -0.1, -0.15, 2, 0.1, -0.08, 'trim', bevel=0.01)
    P.box(-2, -2, -0.55, 2, 2, -0.15, 'marble', shade=0.5)
    P.col_box(-2, -2, -0.55, 2, 2, 0.0)
    return P


def street_curb():
    """Road on the -y side, raised pavement (0.16 m) on the +y side with a kerb stone between. Pavement is laid with flagstones."""
    P = Piece('SM_GehC_Street_Curb_4x4', 403, 'street')
    setts(P, sbox(-2, -2, 2, -0.42))
    for i in range(2):
        x = -2 + i * 2.0
        P._new_part(); P.box(x + 0.01, -0.42, -0.45, x + 1.99, -0.1, 0.16, 'trim', bevel=0.03)
    fr = Frame((0, 0, 0.16), (1, 0, 0), (0, 1, 0), (0, 0, 1))
    P.masonry(sbox(-2, -0.1, 2, 2), fr, -0.16, 0.0, 'trim', courses=(0.55, 0.9), widths=(0.7, 1.3), joint=0.03, bevel=0.018, tilt=0.004)
    P.box(-2, -2, -0.55, 2, 2, -0.15, 'marble', shade=0.5)
    P.box(-2, -0.1, -0.15, 2, 2, 0.0, 'marble', shade=0.5)
    P.col_box(-2, -2, -0.55, 2, -0.42, 0.0)
    P.col_box(-2, -0.42, -0.55, 2, 2, 0.16)
    return P


def street_steps():
    """A lane that climbs: eight broad stone steps, 4 m wide, 4 m long, rising 1.2 m. Starts at y = -2 (z = 0), ends at y = 2 (z = 1.2)."""
    P = Piece('SM_GehC_Street_Steps_Lane_4x4', 404, 'street')
    n, run, rise = 8, 0.5, 0.15
    for i in range(n):
        y0 = -2 + i * run
        zt = rise * (i + 1)
        for k in range(3):
            xa = -2 + k * 4 / 3
            P._new_part()
            P.box(xa + 0.012, y0, zt - 0.2, xa + 4 / 3 - 0.012, y0 + run, zt, 'trim', bevel=0.03)
        P.box(-2, y0, -0.6, 2, y0 + run, zt - 0.2, 'marble', shade=0.55)
    for s in (-1, 1):                                              # low kerb walls with a rolled cap
        P.box(s * 1.93 - 0.07, -2, 0.0, s * 1.93 + 0.07, 2, 0.5, 'trim', bevel=0.02) if False else None
    for i in range(n):
        P.col_box(-2, -2 + i * run, -0.6, 2, -2 + (i + 1) * run, rise * (i + 1))
    return P


def street_plaza_inlay():
    P = floor_tile('SM_GehC_Street_Plaza_Inlay_4x4', seed=405)
    P.group = 'street'
    return P


def drain_grate():
    P = Piece('SM_GehC_Street_Drain_Grate', 406, 'street')
    P.box(-0.4, -0.25, -0.06, 0.4, 0.25, 0.0, 'trim', bevel=0.02)
    for i in range(7):
        x = -0.32 + i * 0.107
        P.box(x - 0.018, -0.2, -0.05, x + 0.018, 0.2, 0.01, 'metal', bevel=0.005)
    P.col_box(-0.4, -0.25, -0.06, 0.4, 0.25, 0.0)
    return P


# ------------------------------------------------------------- street furniture
def lamp_post():
    P = Piece('SM_GehC_Lamp_Post_Iron', 411, 'props')
    lathe(P, (0, 0, 0), [(0.32, 0), (0.3, 0.1), (0.2, 0.3), (0.12, 0.55), (0.1, 0.9), (0.075, 1.0)], 'metal', seg=10)
    P.cyl((0, 0), 0.07, 1.0, 3.3, 'metal', n=8, r1=0.055)
    for z in (1.3, 2.4, 3.2):
        P.cyl((0, 0), 0.1, z, z + 0.07, 'metal', n=8)
    for k in range(2):                                            # scrolled arms with a hanging spike
        a = k * math.pi
        pts = [Vector((math.cos(a) * 0.06, math.sin(a) * 0.06, 2.9)), Vector((math.cos(a) * 0.3, math.sin(a) * 0.3, 3.1)), Vector((math.cos(a) * 0.45, math.sin(a) * 0.45, 2.85))]
        P.sweep(pts, [(0.02 * math.cos(2 * math.pi * j / 5), 0.02 * math.sin(2 * math.pi * j / 5)) for j in range(5)], 'metal')
    P.box(-0.17, -0.17, 3.3, 0.17, 0.17, 3.38, 'metal', bevel=0.01)
    P.box(-0.14, -0.14, 3.38, 0.14, 0.14, 3.8, 'glow', bevel=0.005)
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.spike((sx * 0.15, sy * 0.15, 3.38), (sx * 0.12, sy * 0.12, 3.82), 0.016, 'metal', 0.016, n=4)
    P.cone((0, 0), 0.26, 3.82, 4.15, 'metal', n=4)
    P.spike((0, 0, 4.14), (0, 0, 4.5), 0.03, 'metal', 0.0, n=5)
    P.col_box(-0.3, -0.3, 0, 0.3, 0.3, 3.4)
    return P


def lamp_wall():
    P = Piece('SM_GehC_Lamp_Wall_Bracket', 412, 'props')
    lantern(P, 0, 0, 0, arm=0.5)
    P.col_box(-0.15, -0.65, -0.1, 0.15, 0.05, 0.62)
    return P


def fountain():
    """Plaza fountain: stepped basin, tiered bowls, four demon-head spouts and a pinnacled spire. 4.4 m across."""
    P = Piece('SM_GehC_Fountain_Plaza', 413, 'props')
    lathe(P, (0, 0, 0), [(0.0, 0.0), (2.15, 0.0), (2.2, 0.12), (2.2, 0.22), (2.08, 0.26), (2.08, 0.62), (2.18, 0.74), (2.18, 0.86), (1.92, 0.86),
                          (1.86, 0.7), (1.84, 0.3), (0.0, 0.3)], 'trim', seg=32)
    for k in range(16):                                            # carved panels round the basin wall
        a = (k + 0.5) * 2 * math.pi / 16
        P.box(-0.03, 2.2, 0.35, 0.03, 2.25, 0.62, 'marble') if False else None
        P.blk((math.cos(a) * 2.14, math.sin(a) * 2.14, 0.48), (0.5, 0.05, 0.3), 'marble', basis=((-math.sin(a), math.cos(a), 0), (math.cos(a), math.sin(a), 0), (0, 0, 1)), bevel=0.01)
    lathe(P, (0, 0, 0.6), [(0.0, 0), (1.85, 0), (1.85, 0.02)], 'glass', seg=32)
    lathe(P, (0, 0, 0.3), [(0.0, 0.0), (0.7, 0.0), (0.6, 0.12), (0.4, 0.5), (0.3, 1.0), (0.27, 1.5), (0.45, 1.65), (0.9, 1.75), (1.05, 1.92), (1.1, 2.1), (0.98, 2.1),
                            (0.92, 1.95), (0.5, 1.9), (0.0, 1.9)], 'trim', seg=24)
    lathe(P, (0, 0, 2.3), [(0.0, 0.0), (0.9, 0.0)], 'glass', seg=24)
    lathe(P, (0, 0, 0.3), [(0.0, 1.9), (0.22, 1.95), (0.2, 2.5), (0.3, 2.7), (0.45, 2.85), (0.3, 3.0), (0.15, 3.0), (0.2, 3.5), (0.12, 3.5), (0.09, 4.1), (0.0, 4.5)], 'trim', seg=14)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        p = Vector((math.cos(a) * 0.45, math.sin(a) * 0.45, 2.7))
        P.spike(p, p + Vector((math.cos(a) * 0.25, math.sin(a) * 0.25, 0.35)), 0.04, 'trim', 0.0, n=4)
        lump(P, (math.cos(a) * 2.18, math.sin(a) * 2.18, 0.62), (0.2, 0.18, 0.18), mat='trim', amp=0.3, n=(10, 7))
        P.spike((math.cos(a) * 1.0, math.sin(a) * 1.0, 2.0), (math.cos(a) * 1.0, math.sin(a) * 1.0, 2.9), 0.1, 'trim', 0.0, n=4) if False else None
        P.spike((math.cos(a) * 0.9, math.sin(a) * 0.9, 2.4), (math.cos(a) * 0.9, math.sin(a) * 0.9, 3.0), 0.05, 'trim', 0.0, n=4)
    P.col_box(-2.2, -2.2, 0, 2.2, 2.2, 0.9)
    P.col_box(-0.5, -0.5, 0.9, 0.5, 0.5, 4.8)
    return P


def well():
    """Round stone well with a tiled gabled roof, windlass and bucket."""
    P = Piece('SM_GehC_Well_Roofed', 414, 'props')
    seg = 12
    for k in range(seg):
        a0, a1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
        for lvl in range(4):
            z = lvl * 0.28
            sh = (lvl % 2) * 0.5
            ra = [(math.cos(a0 + 0.012) * 0.7, math.sin(a0 + 0.012) * 0.7), (math.cos(a1 - 0.012) * 0.7, math.sin(a1 - 0.012) * 0.7),
                  (math.cos(a1 - 0.012) * 1.0, math.sin(a1 - 0.012) * 1.0), (math.cos(a0 + 0.012) * 1.0, math.sin(a0 + 0.012) * 1.0)]
            P._new_part(); P.prism([ra], Frame((0, 0, z), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, 0.26, 'marble', bevel=0.012)
    P.cyl((0, 0), 0.74, 1.1, 1.15, 'trim', n=24) if False else None
    for k in range(seg):
        a0, a1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
        ra = [(math.cos(a0) * 0.66, math.sin(a0) * 0.66), (math.cos(a1) * 0.66, math.sin(a1) * 0.66), (math.cos(a1) * 1.08, math.sin(a1) * 1.08), (math.cos(a0) * 1.08, math.sin(a0) * 1.08)]
        P._new_part(); P.prism([ra], Frame((0, 0, 1.12), (1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, 0.12, 'trim', bevel=0.02)
    lathe(P, (0, 0, 0.3), [(0.0, 0.0), (0.66, 0.0)], 'glass', seg=16)
    for s in (-1, 1):
        P.box(s * 0.95 - 0.07, -0.07, 1.2, s * 0.95 + 0.07, 0.07, 3.0, 'wood', bevel=0.015)
        P.spike((s * 0.95, 0, 3.0), (s * 0.95, 0, 3.25), 0.06, 'metal', 0.0, n=4)
    P.cyl((0, 0), 0.001, 0, 0.001, 'wood', n=3) if False else None
    P.sweep([Vector((-1.0, 0, 2.2)), Vector((1.0, 0, 2.2))], [(0.07 * math.cos(2 * math.pi * k / 8), 0.07 * math.sin(2 * math.pi * k / 8)) for k in range(8)], 'wood')
    P.spike((0.0, 0, 2.1), (0.0, 0, 1.5), 0.01, 'metal', 0.01, n=4)
    P.cyl((0, 0.0), 0.15, 1.35, 1.7, 'wood', n=8, r1=0.13)
    h, hh = add_roof(P, 2.7, -1.15, 1.15, z0=3.0, pitch=50.0, L=0.24, ds=0.09, lift=0.035, shell_th=0.12, hip_r=0.09, crest=False)
    P.col_box(-1.0, -1.0, 0, 1.0, 1.0, 1.3)
    P.col_box(-1.1, -0.1, 1.3, 1.1, 0.1, 3.0)
    return P


def bench():
    P = Piece('SM_GehC_Bench_Stone', 415, 'props')
    for s in (-1, 1):
        a = pointed(-0.28, 0.28, 0.0, 0.3, r=0.4)
        pts = [Vector((s * 0.6, y, 0)) for y in ()]
        P.box(s * 0.62 - 0.08, -0.26, 0.0, s * 0.62 + 0.08, 0.26, 0.5, 'trim', bevel=0.02)
        P.box(s * 0.62 - 0.12, -0.3, 0.0, s * 0.62 + 0.12, 0.3, 0.1, 'trim', bevel=0.02)
        P.spike((s * 0.62, 0, 0.5), (s * 0.62, 0, 0.9), 0.1, 'trim', 0.0, n=4)
    P.box(-0.85, -0.28, 0.46, 0.85, 0.28, 0.56, 'marble', bevel=0.025)
    P.col_box(-0.85, -0.3, 0, 0.85, 0.3, 0.56)
    return P


def barrel():
    P = Piece('SM_GehC_Barrel_Iron_Bound', 416, 'props')
    prof = [(0.34, 0.0), (0.4, 0.2), (0.45, 0.45), (0.46, 0.6), (0.45, 0.75), (0.4, 1.0), (0.34, 1.1)]
    seg = 14
    rr = [[(r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z) for k in range(seg)] for r, z in prof]
    for a, b in zip(rr, rr[1:]):
        for k in range(seg):
            P.quad([a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]], 'wood')
    P.quad(rr[0][::-1], 'wood'); P.quad(rr[-1], 'wood')
    for r, z in ((0.355, 0.05), (0.43, 0.3), (0.465, 0.62), (0.43, 0.88), (0.355, 1.05)):
        lathe(P, (0, 0, z), [(r + 0.0, -0.025), (r + 0.02, -0.02), (r + 0.02, 0.03), (r, 0.035)], 'metal', seg=seg)
    P.col_box(-0.46, -0.46, 0, 0.46, 0.46, 1.1)
    return P


def crates():
    P = Piece('SM_GehC_Crates_Stack', 417, 'props')
    for (x, y, z, s, rot) in ((0, 0, 0, 0.8, 0), (0.9, 0.1, 0, 0.7, 12), (0.35, 0.05, 0.8, 0.65, 25), (-0.9, 0.2, 0, 0.6, -10)):
        P.blk((x, y, z + s / 2), (s, s, s), 'wood', basis=((math.cos(rot * DEG), math.sin(rot * DEG), 0), (-math.sin(rot * DEG), math.cos(rot * DEG), 0), (0, 0, 1)), bevel=0.02)
        for k in range(3):
            pass
        P.blk((x, y, z + s / 2), (s + 0.04, s * 0.12, s * 0.9), 'metal', basis=((math.cos(rot * DEG), math.sin(rot * DEG), 0), (-math.sin(rot * DEG), math.cos(rot * DEG), 0), (0, 0, 1)), bevel=0.005) if False else None
    P.col_box(-1.3, -0.5, 0, 1.3, 0.6, 1.5)
    return P


def market_stall():
    """Timber stall with a tiled lean-to roof, counter, and a hanging sign board."""
    P = Piece('SM_GehC_Market_Stall_Roofed', 418, 'props')
    for sx in (-1.4, 1.4):
        P.box(sx - 0.07, -0.07, 0, sx + 0.07, 0.07, 2.6, 'wood', bevel=0.015)
        P.box(sx - 0.07, 1.0 - 0.07, 0, sx + 0.07, 1.0 + 0.07, 2.0, 'wood', bevel=0.015)
    P.box(-1.5, -0.1, 2.5, 1.5, 0.1, 2.65, 'wood', bevel=0.02)
    P.box(-1.5, 0.9, 1.9, 1.5, 1.1, 2.05, 'wood', bevel=0.02)
    th = math.atan2(0.6, 1.1)
    fr = Frame((0, 1.1, 2.0), (1, 0, 0), (0, -math.cos(th), math.sin(th)), (0, math.sin(th), math.cos(th)))
    tile_plane(P, fr, 1.55, 1.25, tw_n=13, L=0.28, ds=0.1, lift=0.04)
    P.box(-1.4, 0.08, 0.0, 1.4, 0.7, 0.9, 'wood', bevel=0.02)
    P.box(-1.5, 0.0, 0.88, 1.5, 0.8, 0.96, 'trim', bevel=0.02)
    for x in (-0.9, 0.0, 0.9):
        P.blk((x, 0.42, 1.05), (0.4, 0.4, 0.2), 'fabric', bevel=0.03)
    P.box(0.5, -0.02, 2.0, 0.54, 0.03, 2.5, 'metal')
    P.box(-0.6, -0.04, 2.0, 0.6, 0.0, 2.3, 'wood', bevel=0.01) if False else None
    P.col_box(-1.5, -0.1, 0, 1.5, 1.1, 2.7)
    return P


def bollard():
    P = Piece('SM_GehC_Bollard_Carved', 419, 'props')
    lathe(P, (0, 0, 0), [(0.22, 0.0), (0.2, 0.1), (0.14, 0.25), (0.12, 0.7), (0.17, 0.78), (0.17, 0.9), (0.1, 0.96), (0.0, 1.0)], 'trim', seg=10)
    P.col_box(-0.22, -0.22, 0, 0.22, 0.22, 1.0)
    return P
