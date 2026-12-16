"""Multi-level pieces for the orc interior kit: unique orc staircases, stairwell and mezzanine floors, hatch, gallery brackets.
Same grid as the rest: 4 m cell, 3 m storey, floor tops at z = 0 (upper floor tiles go at z = 3). Stairs always start at z = 0 and end at z = 3."""
from lib import *
from carving import carve_post
from pieces_props import skull
from lib import rubble_wall


def _boards(P, x0, x1, y0, y1, z=-0.04, w=0.21, along='x', mat='timber'):
    """Plank run over a rectangle (clipped boards)."""
    if along == 'x':
        n = max(1, int(round((y1 - y0) / w)))
        bw = (y1 - y0) / n
        for i in range(n):
            k = P.r.uniform(0.7, 1.0)
            P.blk(((x0 + x1) / 2, y0 + (i + 0.5) * bw, z), (x1 - x0 - 0.004, bw - 0.012, 0.08), mat, bevel=0.012, lump=0.003, res=0.5, wonky=0.003, chips=0.008, shade=(k, k, k))
    else:
        n = max(1, int(round((x1 - x0) / w)))
        bw = (x1 - x0) / n
        for i in range(n):
            k = P.r.uniform(0.7, 1.0)
            P.blk((x0 + (i + 0.5) * bw, (y0 + y1) / 2, z), (bw - 0.012, y1 - y0 - 0.004, 0.08), mat, bevel=0.012, lump=0.003, res=0.5, wonky=0.003, chips=0.008, shade=(k, k, k))


def _joist(P, x, y, lx, ly):
    P.blk((x, y, -0.2), (lx, ly, 0.3), 'timber', bevel=0.03, lump=0.005, res=0.5, wonky=0.006, chips=0.02)


def _rail(P, a, b, h=1.05):
    """Orc rail between two floor points: carved posts at the ends, tusk caps, crossed slats, top and low rails."""
    a, b = Vector(a), Vector(b)
    for p in (a, b):
        carve_post_ = p
        carved_post(P, p.x, p.y, p.z, p.z + h + 0.15)
        tusk(P, (p.x, p.y, p.z + h + 0.1), (0, 0, 1), ((b - a).x * 0.0 + 0.0, 0.5, 0.35), 0.35, 0.07)
    P.beam((a.x, a.y, a.z + h), (b.x, b.y, b.z + h), 0.1, 'timber')
    P.beam((a.x, a.y, a.z + 0.2), (b.x, b.y, b.z + 0.2), 0.08, 'timber')
    n = max(2, int((b - a).length / 0.5))
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n
        p0, p1 = a.lerp(b, t0), a.lerp(b, t1)
        P.beam((p0.x, p0.y, p0.z + 0.22), (p1.x, p1.y, p1.z + h - 0.05), 0.04, 'timber')
        P.beam((p1.x, p1.y, p1.z + 0.22), (p0.x, p0.y, p0.z + h - 0.05), 0.04, 'timber')


def stair_spiral_totem():
    """Spiral stair around a carved totem post (bone-and-skull bands). 15 wedge treads, 3 m rise, outer radius 1.6, a hide-lashed log rail
    with horn posts. Goes up anticlockwise seen from above; the top step is at z = 3 at angle 0. Pair with Floor_Spiral_Cutout_4x4."""
    P = Piece('SM_OrcI_Stair_Spiral_Totem_3m')
    n = 15
    rs = H / n
    # totem post
    P.blk((0, 0, 1.7), (0.42, 0.42, 3.5), 'timber', bevel=0.07, lump=0.01, res=0.35, wonky=0.015, chips=0.03)
    for z in (0.3, 1.1, 1.9, 2.7):
        P.blk((0, 0, z), (0.62, 0.62, 0.16), 'timber', bevel=0.04, res=0.5, wonky=0.01)
        skull(P, (0, -0.27, z + 0.2), 1.0, scale=1.05, face=(0, -1, 0), tusks=True)
    for k in range(4):
        P.blk((0, 0, 0.7 + k * 0.8), (0.5, 0.5, 0.09), 'hide', bevel=0.02, res=0.5)
    P.blk((0, 0, 0.1), (1.0, 1.0, 0.2), 'stone', bevel=0.05, lump=0.012, res=0.4, wonky=0.02, chips=0.06)
    tusk(P, (0, 0, 3.45), (0.1, 0, 1), (1, 0, 0.3), 0.7, 0.13)
    tusk(P, (0, 0, 3.45), (-0.1, 0, 1), (-1, 0, 0.3), 0.7, 0.13)
    top = []
    for k in range(n):
        a = math.radians(-(n - 1 - k) * (360.0 / n) * 0.96)           # step k+1 sits at angle; last step at angle 0
        z = (k + 1) * rs
        c, s_ = math.cos(a), math.sin(a)
        t = (-s_, c, 0)
        r_ = (c, s_, 0)
        w = 2 * math.pi * 0.95 * (0.96 / n) + 0.16
        sh = P.r.uniform(0.75, 0.95)
        P.blk((0.95 * c, 0.95 * s_, z - 0.06), (1.4, w, 0.12), 'timber', basis=(r_, t, (0, 0, 1)), bevel=0.025, lump=0.005, res=0.4, wonky=0.006, chips=0.02, shade=(sh, sh, sh))
        P.blk((0.45 * c, 0.45 * s_, z - 0.3), (0.32, w * 0.55, 0.3), 'timber', basis=(r_, t, (0, 0, 1)), bevel=0.02, res=0.5, wonky=0.006)    # step block against the post
        if k % 3 == 2:
            rr = 1.55
            carved_post(P, rr * c, rr * s_, z, z + 1.0)
            top.append((rr * c, rr * s_, z + 0.95))
    # helical log rail through the posts
    for p, q in zip(top, top[1:]):
        P.beam(p, q, 0.1, 'timber')
    # a tooth frieze on the outer edge of the treads
    for k in range(0, n):
        a = math.radians(-(n - 1 - k) * (360.0 / n) * 0.96)
        z = (k + 1) * rs
        spike(P, (1.62 * math.cos(a), 1.62 * math.sin(a), z - 0.05), (1.62 * math.cos(a), 1.62 * math.sin(a), z - 0.35), 0.22, 'hide')
    return P


def stair_switchback():
    """U-shaped stair with a mid landing, 3 m rise inside one 4 x 4 cell. Lower flight at y = -1 runs +x from x = -2 (z 0 to 1.5), landing at
    x 0.4..2 (top z = 1.5), upper flight at y = +1 runs back to -x and ends at x = -2, z = 3. Horn newels, log stringers, hide-lashed rails.
    Use with Floor_Stairwell_Open_4x4 above."""
    P = Piece('SM_OrcI_Stair_Switchback_3m')
    n = 6
    rs, run = 1.5 / n, 0.4
    for k in range(n):                                   # lower flight
        x0 = -2 + k * run
        sh = P.r.uniform(0.75, 0.95)
        P.blk((x0 + run / 2, -1.0, (k + 1) * rs - 0.06), (run + 0.05, 1.5, 0.12), 'timber', bevel=0.02, lump=0.004, res=0.5, wonky=0.005, chips=0.02, shade=(sh, sh, sh))
        P.blk((x0 + 0.02, -1.0, k * rs + rs / 2), (0.05, 1.46, rs - 0.02), 'timber', bevel=0.012, res=0.6)
    for k in range(n):                                   # upper flight (rises towards -x)
        x0 = 0.4 - (k + 1) * run
        sh = P.r.uniform(0.75, 0.95)
        P.blk((x0 + run / 2, 1.0, 1.5 + (k + 1) * rs - 0.06), (run + 0.05, 1.5, 0.12), 'timber', bevel=0.02, lump=0.004, res=0.5, wonky=0.005, chips=0.02, shade=(sh, sh, sh))
        P.blk((x0 + run - 0.02, 1.0, 1.5 + k * rs + rs / 2), (0.05, 1.46, rs - 0.02), 'timber', bevel=0.012, res=0.6)
    # landing: log-framed platform on carved posts
    P.blk((1.2, 0.0, 1.46), (1.6, 3.5, 0.1), 'timber', bevel=0.03, lump=0.005, res=0.5, wonky=0.006, chips=0.02)
    for y in (-1.6, -0.8, 0.0, 0.8, 1.6):
        P.blk((1.2, y, 1.36), (1.6, 0.18, 0.2), 'timber', bevel=0.03, res=0.5, wonky=0.005)
    for (x, y) in ((0.55, -1.7), (1.85, -1.7), (0.55, 1.7), (1.85, 1.7)):
        carved_post(P, x, y, 0.0, 1.5)
        tusk(P, (x, y, 1.5), (0, 0, 1), (0.4 if x > 1 else -0.4, 0, 0.4), 0.4, 0.08)
    # log stringers under both flights
    P.beam((-2.05, -1.72, -0.1), (0.5, -1.72, 1.4), 0.26, 'timber')
    P.beam((-2.05, -0.28, -0.1), (0.5, -0.28, 1.4), 0.2, 'timber')
    P.beam((0.5, 1.72, 1.4), (-2.05, 1.72, 2.9), 0.26, 'timber')
    P.beam((0.5, 0.28, 1.4), (-2.05, 0.28, 2.9), 0.2, 'timber')
    # outer rails, landing rail, tooth frieze on the landing fascia
    _rail(P, (-2.0, -1.74, 0.0), (0.4, -1.74, 1.5))
    _rail(P, (0.4, 1.74, 1.5), (-2.0, 1.74, 3.0))
    _rail(P, (2.0, -1.74, 1.5), (2.0, 1.74, 1.5))
    _rail(P, (0.4, -1.74, 1.5), (2.0, -1.74, 1.5))
    _rail(P, (0.4, 1.74, 1.5), (2.0, 1.74, 1.5))
    x = 0.5
    while x < 1.95:
        spike(P, (x, -1.78, 1.38), (x, -1.78, 1.05), 0.22, 'hide')
        x += 0.3
    return P


def stair_log_steep():
    """Steep log stair: half-log treads on two big log stringers, rope-lashed rail posts with tusks. 3 m rise over 3 m run (x -1.5 to 1.5), 1.3 m wide.
    The rugged orc answer to a ladder (loft access)."""
    P = Piece('SM_OrcI_Stair_Log_Steep_3m')
    n = 12
    rs, run = H / n, 3.0 / n
    for sy in (-1, 1):
        P.beam((-1.6, sy * 0.62, -0.15), (1.5, sy * 0.62, H - 0.1), 0.3, 'timber', up=(0, 0, 1), sag=0.0)
        for k in range(0, n + 1, 3):
            x = -1.5 + k * run
            z = k * rs
            carved_post(P, x, sy * 0.72, z, z + 1.05) if k in (0, 12) else P.blk((x, sy * 0.72, z + 0.55), (0.14, 0.14, 1.1), 'timber', bevel=0.03, res=0.5, wonky=0.006)
            P.blk((x, sy * 0.72, z + 0.58), (0.18, 0.18, 0.14), 'hide', bevel=0.02, res=0.5)
        P.beam((-1.5, sy * 0.72, 1.05), (1.5, sy * 0.72, H + 1.05), 0.09, 'timber')
        tusk(P, (-1.5, sy * 0.72, 1.0), (-0.2, 0, 1), (-0.8, sy * 0.3, 0.4), 0.55, 0.1)
    for k in range(n):
        x = -1.5 + (k + 0.5) * run
        z = (k + 1) * rs - 0.09
        sh = P.r.uniform(0.75, 0.95)
        # a half-log tread: round underside built from three flat boards
        P.blk((x, 0, z), (run + 0.12, 1.3, 0.1), 'timber', bevel=0.04, lump=0.01, res=0.35, wonky=0.012, chips=0.03, shade=(sh, sh, sh))
        P.blk((x, 0, z - 0.07), (run + 0.02, 1.1, 0.08), 'timber', bevel=0.04, lump=0.008, res=0.35, wonky=0.01)
        P.blk((x, 0.66, z), (run + 0.12, 0.08, 0.14), 'hide', bevel=0.02, res=0.5)
        P.blk((x, -0.66, z), (run + 0.12, 0.08, 0.14), 'hide', bevel=0.02, res=0.5)
    return P


def stair_dais_hall():
    """Wide ceremonial stair to a chieftain's dais: 6 stone steps, 1.2 m rise, 3.2 m wide, along +x from x = -2.0 to 0.4. Timber risers carved with
    tooth bands, stone cheeks, horn newels. Leaves a 1.6 m deep stone platform (top z = 1.2) from x 0.4 to 2."""
    P = Piece('SM_OrcI_Stair_Dais_Hall_1m2')
    n = 6
    rs, run = 1.2 / n, 0.4
    for k in range(n):
        x0 = -2 + k * run
        Q = Piece('s%d' % k, seed=90 + k)
        Q.stone_block(0.0, 3.2, 0.0, (k + 1) * rs, run + 0.0 + 0.45 * 0 + 0.05) if False else None
        P.blk((x0 + run / 2, 0, (k + 1) * rs - 0.1), (run + 0.04, 3.1, 0.2), 'stone', bevel=0.06, lump=0.012, res=0.4, wonky=0.025, chips=0.07, shade=(0.8, 0.8, 0.8))
        P.blk((x0 + 0.01, 0, k * rs + rs / 2), (0.06, 3.0, rs), 'timber', bevel=0.012, lump=0.003, res=0.5, wonky=0.004)
        for y in [-1.2 + 0.4 * i for i in range(7)]:
            spike(P, (x0 - 0.01, y, k * rs + rs * 0.82), (x0 - 0.01, y, k * rs + rs * 0.1), 0.16, 'hide')
    Q = Piece('p', seed=5)
    rubble_wall(Q, -1.6, 1.6, 0, 1.15, 1.6, mat='stone')
    P.absorb(Q, 1.2, 0, 90)                                                         # stone platform core under the dais
    P.blk((1.2, 0, 1.17), (1.6, 3.4, 0.08), 'timber', bevel=0.03, lump=0.005, res=0.5, wonky=0.006)
    for sy in (-1, 1):
        P.blk((-0.8, sy * 1.7, 0.45), (2.4, 0.24, 0.9), 'stone', bevel=0.06, lump=0.012, res=0.4, wonky=0.03, chips=0.07)
        carved_post(P, -1.95, sy * 1.7, 0.0, 1.5)
        tusk(P, (-1.95, sy * 1.7, 1.45), (0, 0, 1), (-0.6, sy * 0.3, 0.3), 0.6, 0.11)
    return P


def floor_stairwell_open():
    """4 x 4 floor frame with an open 3.5 x 4 stairwell (the whole cell except 0.25 m strips along the two long edges), railed on its far (+x) end.
    Goes with Stair_Switchback_3m: its upper flight arrives at the -x edge, where the neighbouring floor tile continues."""
    P = Piece('SM_OrcI_Floor_Stairwell_Open_4x4')
    with alias(timber='floor'):
        for sy in (-1, 1):
            _boards(P, -2, 2, sy * 1.75, sy * 2.0, along='x')
            _joist(P, 0, sy * 1.88, 4.0, 0.2)
        P.blk((0, 1.9, 0.04), (4.0, 0.08, 0.12), 'timber', bevel=0.03, res=0.5)
        P.blk((0, -1.9, 0.04), (4.0, 0.08, 0.12), 'timber', bevel=0.03, res=0.5)
    _rail(P, (1.95, -1.75, 0.0), (1.95, 1.75, 0.0))
    return P


def floor_spiral_cutout():
    """4 x 4 plank floor with a round 1.8 m radius hole for Stair_Spiral_Totem_3m and a rail ring round it (open where the stair arrives, at +x)."""
    P = Piece('SM_OrcI_Floor_Spiral_Cutout_4x4')
    R = 1.78
    with alias(timber='floor'):
        n = 19
        w = 4.0 / n
        for i in range(n):
            yy = -2.0 + (i + 0.5) * w
            if abs(yy) < R:
                hx = math.sqrt(R * R - yy * yy)
                for xa, xb in ((-2.0, -hx), (hx, 2.0)):
                    if xb - xa > 0.15:
                        k = P.r.uniform(0.7, 1.0)
                        P.blk(((xa + xb) / 2, yy, -0.04), (xb - xa - 0.004, w - 0.012, 0.08), 'timber', bevel=0.012, lump=0.003, res=0.5, wonky=0.003, chips=0.008, shade=(k, k, k))
            else:
                P.blk((0, yy, -0.04), (3.99, w - 0.012, 0.08), 'timber', bevel=0.012, lump=0.003, res=0.5, wonky=0.003, chips=0.008)
        for y in (-1.8, -0.9, 0.0, 0.9, 1.8):
            _joist(P, 0, y, 4.0, 0.2)
    m = 18
    for k in range(m):
        a0, a1 = 2 * math.pi * k / m, 2 * math.pi * (k + 1) / m
        if abs(a0 - 0) < 0.4 or abs(a0 - 2 * math.pi) < 0.4:
            continue
        p0 = (R * math.cos(a0), R * math.sin(a0)); p1 = (R * math.cos(a1), R * math.sin(a1))
        P.beam((p0[0], p0[1], 1.05), (p1[0], p1[1], 1.05), 0.1, 'timber')
        if k % 4 == 0:
            carved_post(P, p0[0], p0[1], 0.0, 1.15)
    return P


def floor_mezzanine_half():
    """Half-floor gallery: planks over y 0..2 only, open to the hall below along y < 0. Carved fascia beam on the open edge with a railing and
    two curved corbel brackets under it. Back (+y) against a wall. Use between posts for a hall gallery."""
    P = Piece('SM_OrcI_Floor_Mezzanine_Half_4x4')
    with alias(timber='floor'):
        _boards(P, -2, 2, 0.0, 2.0, along='x')
        for x in (-1.8, -0.9, 0.0, 0.9, 1.8):
            P.blk((x, 1.0, -0.2), (0.2, 2.0, 0.3), 'timber', bevel=0.03, lump=0.005, res=0.5, wonky=0.006, chips=0.02)
    P.blk((0, 0.0, -0.25), (4.0, 0.34, 0.45), 'timber', bevel=0.06, lump=0.008, res=0.4, wonky=0.012, chips=0.03)
    dentils(P, (-1.9, 0.0, -0.49), (1.9, 0.0, -0.49), w=0.34, gap=0.2, drop=0.1)
    for sx in (-1.4, 1.4):
        sweep(P, [(sx, 0.17, -0.45), (sx, 0.5, -0.5), (sx, 0.95, -0.2), (sx, 1.0, 0.0)], 0.28, 0.18, 'timber', up=(1, 0, 0))
        sweep(P, [(sx, 0.17, -0.5), (sx, 0.15, -1.0), (sx, 0.18, -1.5)], 0.18, 0.13, 'timber', up=(1, 0, 0))
        tusk(P, (sx, 0.17, -1.5), (0, -0.2, -0.3), (0, -1, 0.1), 0.35, 0.07)
    _rail(P, (-1.9, -0.05, 0.0), (1.9, -0.05, 0.0))
    return P


def floor_hatch():
    """4 x 4 plank floor with a 0.9 m square hatch (open, leaf swung up on iron hinges, rope ring) for Ladder_3m."""
    P = Piece('SM_OrcI_Floor_Hatch_4x4')
    with alias(timber='floor'):
        n = 19
        w = 4.0 / n
        for i in range(n):
            yy = -2.0 + (i + 0.5) * w
            if abs(yy) < 0.5:
                for xa, xb in ((-2.0, -0.5), (0.5, 2.0)):
                    k = P.r.uniform(0.7, 1.0)
                    P.blk(((xa + xb) / 2, yy, -0.04), (xb - xa - 0.004, w - 0.012, 0.08), 'timber', bevel=0.012, lump=0.003, res=0.5, wonky=0.003, shade=(k, k, k))
            else:
                P.blk((0, yy, -0.04), (3.99, w - 0.012, 0.08), 'timber', bevel=0.012, lump=0.003, res=0.5, wonky=0.003)
        for y in (-1.8, -0.9, 0.9, 1.8):
            _joist(P, 0, y, 4.0, 0.2)
    P.blk((0, 0.52, -0.1), (1.1, 0.08, 0.18), 'timber', bevel=0.02, res=0.5)     # hatch frame
    P.blk((0, -0.52, -0.1), (1.1, 0.08, 0.18), 'timber', bevel=0.02, res=0.5)
    # the leaf, hinged on the +x side, swung up 100 degrees
    ang = math.radians(100)
    c, s_ = math.cos(ang), math.sin(ang)
    for i in range(4):
        yy = -0.375 + i * 0.25
        P.blk((0.5 - 0.45 * c + 0.0, yy, 0.45 * s_ + 0.0), (0.9, 0.23, 0.07), 'timber', basis=((c, 0, s_), (0, 1, 0), (-s_, 0, c)), bevel=0.012, lump=0.003, res=0.5, wonky=0.004)
    P.blk((0.5 - 0.45 * c - 0.02 * s_, 0.0, 0.45 * s_ - 0.02 * c), (0.1, 0.9, 0.05), 'iron', basis=((c, 0, s_), (0, 1, 0), (-s_, 0, c)), bevel=0.01, res=0.5)
    ring_beam(P, (0.5 - 0.8 * c, 0.0), 0.05, 0.8 * s_, 0.015, 'iron', n=8, hh=0.02)
    for yy in (-0.35, 0.35):
        P.blk((0.5, yy, 0.0), (0.14, 0.1, 0.06), 'iron', bevel=0.01, res=0.5)
    return P


def gallery_bracket():
    """Wall-mounted carved bracket row, 4 m: a plate beam on five curved corbels with tusk tips and tooth frieze. Carries a gallery or upper floor edge at
    z = 3 (back at y = 0, faces +y)."""
    P = Piece('SM_OrcI_Gallery_Bracket_4m')
    P.blk((0, 0.2, 2.72), (4.0, 0.42, 0.32), 'timber', bevel=0.05, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
    dentils(P, (-1.9, 0.2, 2.56), (1.9, 0.2, 2.56), w=0.36, gap=0.2, drop=0.09)
    for x in (-1.6, -0.8, 0.0, 0.8, 1.6):
        sweep(P, [(x, 0.02, 1.9), (x, 0.1, 2.25), (x, 0.3, 2.5), (x, 0.42, 2.58)], 0.24, 0.16, 'timber', up=(1, 0, 0))
        tusk(P, (x, 0.04, 1.95), (0, 0.3, -0.5), (0, 1, 0.2), 0.3, 0.06)
        P.blk((x, 0.04, 1.85), (0.28, 0.08, 0.26), 'hide', bevel=0.02, lump=0.006, res=0.5)
    x = -1.85
    while x < 1.95:
        spike(P, (x, 0.43, 2.56), (x, 0.43, 2.28), 0.22, 'hide')
        x += 0.36
    return P
