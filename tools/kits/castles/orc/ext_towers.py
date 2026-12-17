"""Exterior castle: square towers (6 x 6, stack every 6 m), gatehouse, war keep, tower stair. Grid: 6 m tower storeys, wall deck at z = 6."""
from castle_lib import *
from hero_house import carved_post
from ext_walls import WT, WALK, parapet, walk_deck, dressing

TT = 1.4        # tower / keep wall thickness


def face(P, length, h, T, holes, cx, cy, rot, z0=0.0, seed=1):
    Q = Piece('f', seed=seed)
    Q.stone_wall(-length / 2, length / 2, 0, h, T, holes=list(holes))
    P.absorb(Q, cx, cy, rot, z0)


def shell(P, w, d, h, T=TT, holes=None, z0=0.0, seed=1):
    """Hollow rectangular stone box, outer side of each face outwards. holes[face] = [(u0, u1, zlo, zhi)] with u measured along the face:
    '-y' (south) and '+y' faces: u = x (the +y face is turned, so u runs -x); '-x' faces u runs -y; '+x' faces u runs +y."""
    holes = holes or {}
    face(P, w, h, T, holes.get('-y', ()), 0, -(d / 2 - T / 2), 0, z0, seed)
    face(P, w, h, T, holes.get('+y', ()), 0, d / 2 - T / 2, 180, z0, seed + 1)
    face(P, d - 2 * T, h, T, holes.get('-x', ()), -(w / 2 - T / 2), 0, -90, z0, seed + 2)
    face(P, d - 2 * T, h, T, holes.get('+x', ()), w / 2 - T / 2, 0, 90, z0, seed + 3)


def door_frame(P, cx, cy, rot, w, h, side=1):
    """Carved timber jambs + tusked lintel on one face. (cx, cy) the face centre line, rot as the face."""
    Q = Piece('d', seed=3)
    for sx in (-1, 1):
        carved_post(Q, sx * (w / 2 + 0.14), 0, 0, h + 0.1)
    lintel_beam(Q, -w / 2 - 0.5, w / 2 + 0.5, 0, h + 0.3, depth=0.34, h=0.46)
    P.absorb(Q, cx, cy, rot)


def tower_base(door=False):
    P = Piece('SM_OrcC_Tower_Base_Door' if door else 'SM_OrcC_Tower_Base')
    holes = {'+y': [(-0.6, 0.6, 3.0, 4.6)], '-x': [(-0.6, 0.6, 3.0, 4.6)], '+x': [(-0.6, 0.6, 3.0, 4.6)]}
    holes['-y'] = [(-1.1, 1.1, 0, 2.8)] if door else [(-0.6, 0.6, 3.0, 4.6)]
    shell(P, 6, 6, 6.0, holes=holes)
    if door:
        door_frame(P, 0, -3.0 - 0.12, 0, 2.2, 2.8)
        door_frame(P, 0, -3.0 + TT + 0.12, 180, 2.2, 2.8) if False else None
    log_ends_tower(P, 4.5)
    return P


def log_ends_tower(P, z):
    for s in (-1, 1):
        for k in (-1, 1):
            for (x, y, o) in ((k * 1.5, s * 3.0, 0), (s * 3.0, k * 1.5, 1)):
                dx, dy = (0.0, s * 0.18) if o == 0 else (s * 0.18, 0.0)
                P.blk((x + dx, y + dy, z), (0.26, 0.5, 0.26) if o == 0 else (0.5, 0.26, 0.26), 'timber', bevel=0.05, lump=0.006, res=0.3, wonky=0.012, chips=0.04)


def tower_mid(balcony=False):
    P = Piece('SM_OrcC_Tower_Mid_Balcony' if balcony else 'SM_OrcC_Tower_Mid')
    holes = {'-y': [(-0.2, 0.2, 2.6, 4.4)], '+y': [(-0.2, 0.2, 2.6, 4.4)], '-x': [(-0.9, 0.9, 0, 2.5)], '+x': [(-0.9, 0.9, 0, 2.5)]}   # walk doors on +-x
    if balcony:
        holes['-y'] = [(-0.9, 0.9, 2.2, 4.6)]
    shell(P, 6, 6, 6.0, holes=holes)
    for sx in (-1, 1):
        door_frame(P, sx * (3.0 + 0.12), 0, sx * 90 if False else (90 if sx > 0 else -90), 1.8, 2.5)
    if balcony:                                               # an outward timber balcony on the -y face, hide awning, tusk rail
        P.blk((0, -3.7, 2.1), (3.2, 1.5, 0.22), 'timber', bevel=0.04, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
        for sx in (-1, 1):
            P.beam((sx * 1.4, -3.0, 1.2), (sx * 1.4, -4.2, 2.0), 0.22, 'timber')
            carved_post(P, sx * 1.55, -4.35, 2.2, 3.4)
        P.blk((0, -4.35, 3.3), (3.2, 0.1, 0.12), 'timber', bevel=0.03, res=0.5, wonky=0.004)
        for k in range(7):
            x = -1.35 + k * 0.45
            P.beam((x, -4.35, 2.4), (x + 0.45, -4.35, 3.3), 0.05, 'timber'); P.beam((x + 0.45, -4.35, 2.4), (x, -4.35, 3.3), 0.05, 'timber')
        P.blk((0, -3.9, 4.25), (3.4, 1.9, 0.07), 'hide', basis=((1, 0, 0), (0, 0.97, -0.25), (0, 0.25, 0.97)), bevel=0.02, lump=0.012, res=0.4, wonky=0.015)
    log_ends_tower(P, 4.9)
    return P


def hoarding(P, half, z0, z1, out=0.9, slits=True):
    """A timber war-gallery ring round a square tower top: floor, board walls with firing slits, carved posts, tusks at the corners.
    `half` is the stone's half width; the gallery reaches out to half+out."""
    R = half + out
    for k in range(4):
        Q = Piece('h', seed=10 + k)
        for i in range(8):                                    # board wall, lower half solid, upper half slitted
            zz = z0 + 0.15 + i * (z1 - z0 - 0.3) / 8
            hh = (z1 - z0 - 0.3) / 8 - 0.02
            sl = slits and i in (4, 5)
            segs = ((-R, -R * 0.5), (-R * 0.15, R * 0.15), (R * 0.5, R)) if sl else ((-R, R),)
            for a, b in segs:
                Q.blk(((a + b) / 2, -R, zz + hh / 2), (b - a, 0.09, hh), 'timber', bevel=0.012, lump=0.004, res=0.5, wonky=0.004, shade=(Q.r.uniform(0.7, 1),) * 3)
        for x in (-R + 0.12, 0, R - 0.12):
            carved_post(Q, x, -R + 0.1, z0, z1 - 0.1)
        Q.blk((0, -R + 0.05, z0 + 0.06), (2 * R, 0.5, 0.2), 'timber', bevel=0.03, res=0.5, wonky=0.005)        # sill
        Q.blk((0, -R + 0.05, z1), (2 * R + 0.2, 0.3, 0.26), 'timber', bevel=0.04, lump=0.006, res=0.5, wonky=0.008, chips=0.02)   # plate
        for x in (-R * 0.5, R * 0.5):                         # underside brackets back to the stone
            Q.beam((x, -R, z0), (x, -half, z0 - 0.7), 0.24, 'timber')
        skull(Q, (0, -R - 0.08, z0 + (z1 - z0) * 0.55), 0.22, (0, -1, 0)) if k % 2 == 0 else None
        P.absorb(Q, 0, 0, 90 * k)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        tusk(P, (sx * R, sy * R, z1 + 0.05), (sx * 0.3, sy * 0.3, 1), (sx, sy, 0.3), 1.4, 0.2)
    P.blk((0, 0, z0 - 0.05), (2 * R, 2 * R, 0.12), 'timber', bevel=0.02, res=0.5) if False else None


def tower_top():
    P = Piece('SM_OrcC_Tower_Top')
    holes = {'-y': [(-0.2, 0.2, 1.4, 2.4)], '+y': [(-0.2, 0.2, 1.4, 2.4)], '-x': [(-0.2, 0.2, 1.4, 2.4)], '+x': [(-0.2, 0.2, 1.4, 2.4)]}
    shell(P, 6, 6, 2.6, holes=holes)
    for k in range(2):                                        # stepped corbel ring carrying the gallery
        s = 3.0 + 0.18 * (k + 1)
        P.blk((0, 0, 2.7 + k * 0.28), (2 * s, 2 * s, 0.3), 'stone', bevel=0.06, lump=0.015, res=0.5, wonky=0.015, chips=0.06) if False else None
        for sgn in (-1, 1):
            P.blk((0, sgn * (s - 0.35), 2.72 + k * 0.28), (2 * s, 0.7, 0.28), 'stone', bevel=0.05, lump=0.012, res=0.4, wonky=0.012, chips=0.05)
            P.blk((sgn * (s - 0.35), 0, 2.72 + k * 0.28), (0.7, 2 * s - 1.4, 0.28), 'stone', bevel=0.05, lump=0.012, res=0.4, wonky=0.012, chips=0.05)
    P.blk((0, 0, 2.62), (6.2, 6.2, 0.12), 'timber', bevel=0.02, res=0.5) if False else None
    hoarding(P, 3.0, 3.1, 5.9)
    return P


def hip_roof(P, half, ht, z0, mat='roof', rowstep=0.42):
    L = math.hypot(half, ht)
    up = Vector((0, half, ht)).normalized()
    nrm = Vector((0, -ht, half)).normalized()
    Q = Piece('r', seed=4)
    rows = int(L / rowstep)
    for r in range(rows):
        s = 0.1 + r * rowstep
        t = s / L
        w = 2 * half * (1 - t) + 0.5
        yc = -half + t * half
        zc = z0 + t * ht
        c = Vector((0, yc, zc)) + nrm * 0.05
        x = -w / 2 + (0.14 if r % 2 else 0.0)
        while x < w / 2 - 0.05:
            x1 = min(x + Q.r.uniform(0.3, 0.42), w / 2)
            Q.shingle(Vector(((x + x1) / 2, yc, zc)) + nrm * 0.03, (1, 0, 0), nrm, up, x1 - x + 0.02, 0.62, mat, moss=0.1)
            x = x1
    for k in range(4):
        P.absorb(Q, 0, 0, 90 * k)


def tower_roof():
    P = Piece('SM_OrcC_Tower_Roof_Hip')
    half, ht = 4.5, 3.2
    hip_roof(P, half, ht, 0.0)
    # timber rafters/eaves ring, ridge crest, tusk finial
    for k in range(4):
        Q = Piece('e', seed=20 + k)
        Q.blk((0, -half, 0.0), (2 * half + 0.1, 0.34, 0.3), 'timber', bevel=0.05, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
        for x in (-3.3, -1.7, 0, 1.7, 3.3):
            tusk(Q, (x, -half - 0.1, 0.1), (0, -0.3, 0.1), (0, -1, 0.5), 0.55, 0.12)
        P.absorb(Q, 0, 0, 90 * k)
    P.blk((0, 0, ht - 0.1), (0.5, 0.5, 0.5), 'timber', bevel=0.06, res=0.4, wonky=0.01)
    spike(P, (0, 0, ht), (0, 0, ht + 2.2), 0.34, 'timber')
    for k in range(4):
        a = math.radians(90 * k + 45)
        tusk(P, (0, 0, ht + 0.5), (math.cos(a) * 0.3, math.sin(a) * 0.3, 1), (math.cos(a), math.sin(a), 0.3), 1.3, 0.2)
    return P


def tower_floor():
    """Timber floor for the tower inside (3.2 x 3.2 hole): joists, planks, a square hatch with a ladder. Top at z = 0 (place at 6, 12...)."""
    P = Piece('SM_OrcC_Tower_Floor_Hatch')
    n = 15
    w = 3.2 / n
    for i in range(n):
        y = -1.6 + (i + 0.5) * w
        k = P.r.uniform(0.7, 1.0)
        segs = ((-1.6, 1.6),) if abs(y - 0.7) > 0.62 else ((-1.6, -0.5), (0.5, 1.6))
        for a, b in segs:
            P.blk(((a + b) / 2, y, -0.04), (b - a, w - 0.012, 0.08), 'timber', bevel=0.012, lump=0.003, res=0.5, wonky=0.003, shade=(k, k, k))
    for y in (-1.3, 0.0, 1.3):
        P.blk((0, y, -0.28), (3.3, 0.22, 0.3), 'timber', bevel=0.03, lump=0.006, res=0.5, wonky=0.006, chips=0.02)
    for sx in (-1, 1):
        P.blk((sx * 0.5, 0.7, -0.1), (0.1, 1.3, 0.2), 'timber', bevel=0.02, res=0.5)
    return P
