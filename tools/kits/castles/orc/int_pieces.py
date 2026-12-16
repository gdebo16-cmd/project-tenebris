"""Orc castle INTERIOR: war hall (two storeys, gallery), keep floors, and five different stairs. 4 m cell, 3 m storey, thick stone walls.
Room side is +y, weather side -y; a floor's top is z = 0 (an upper floor at z = 3, a hall gallery at z = 3).
Slots M_OrcCastleInt_{Stone,Timber,Wall,Floor,Metal,Fabric,Fur,Trim,Pottery,Glow,Foliage,Straw}. Call castle_lib.use('int') first."""
from castle_lib import *
from hero_house import carved_post
from carving import carve_post, carve_face, flagstone_floor, CARVE
import pieces_shell as S
import pieces_props as R

WT_I = 0.9          # castle interior stone wall thickness


def renamed(P, name):
    P.name = name
    return P


def stone_bay(name, holes=(), h=3.0, plate=True, door_frames=()):
    """A 4 m wide stone wall bay, hand-laid rubble 0.9 m thick, timber wall plate and tooth frieze at the top on the room face."""
    P = Piece(name)
    Q = Piece('s', seed=21 + len(holes) + int(h))
    rubble_wall(Q, -2.0, 2.0, 0, h, WT_I, holes=list(holes))
    P.absorb(Q)
    if plate:
        P.blk((0, WT_I / 2 + 0.06, h - 0.14), (4.0, 0.16, 0.28), 'timber', bevel=0.04, lump=0.006, res=0.4, wonky=0.008, chips=0.02)
        x = -1.8
        while x < 1.85:
            if not any(hh[0] - 0.1 < x < hh[1] + 0.1 and hh[3] > h - 0.7 for hh in holes):
                spike(P, (x, WT_I / 2 + 0.08, h - 0.28), (x, WT_I / 2 + 0.08, h - 0.62), 0.26, 'hide')
            x += 0.36
    for (x0, x1, z0, z1) in holes:
        lintel_beam(P, x0 - 0.3, x1 + 0.3, WT_I / 2 + 0.04, z1 + 0.12, depth=0.28, h=0.3)
        lintel_beam(P, x0 - 0.3, x1 + 0.3, -WT_I / 2 - 0.04, z1 + 0.12, depth=0.28, h=0.3) if False else None
    for (x0, x1, z0, z1) in door_frames:
        for sx in (x0, x1):
            carved_post(P, sx + (-0.14 if sx == x0 else 0.14), WT_I / 2 + 0.1, z0, z1 + 0.1)
    return P


def wall_plain():
    return stone_bay('SM_OrcCI_Wall_Stone_Plain')


def wall_door():
    return stone_bay('SM_OrcCI_Wall_Stone_Door', [(-0.85, 0.85, 0, 2.5)], door_frames=[(-0.85, 0.85, 0, 2.5)])


def wall_arch():
    """Wide corbelled archway (3 m) between halls: a stepped stone vault, carved posts and a tusked lintel."""
    P = Piece('SM_OrcCI_Wall_Stone_Arch_3m')
    n, hh = corbel_courses(3.0)
    zs = 1.5
    top = zs + hh
    Q = Piece('s', seed=33)
    rubble_wall(Q, -2.0, 2.0, 0, 3.0, WT_I, holes=[(-1.5, 1.5, 0, top)])
    P.absorb(Q)
    corbel_arch(P, -1.5, 1.5, zs, WT_I)
    for sx in (-1, 1):
        carved_post(P, sx * 1.62, WT_I / 2 + 0.12, 0, zs + 0.1)
    lintel_beam(P, -2.0, 2.0, WT_I / 2 + 0.1, zs + 0.3, depth=0.3, h=0.42)
    return P


def wall_slit():
    """Wall with three deep arrow-slit embrasures (the room side splays open)."""
    P = stone_bay('SM_OrcCI_Wall_Stone_Arrowslit', [(-1.4, -1.1, 1.0, 2.2), (-0.15, 0.15, 1.0, 2.2), (1.1, 1.4, 1.0, 2.2)])
    for cx in (-1.25, 0.0, 1.25):
        for sx in (-1, 1):
            P.blk((cx + sx * 0.32, WT_I / 2 - 0.12, 1.6), (0.3, 0.6, 1.4), 'stone', basis=((1, 0, 0), (0, 1, 0), (0, 0, 1)), bevel=0.05, lump=0.015, res=0.4, wonky=0.02)
    return P


def wall_window():
    """Tall barred window (1.1 x 1.5) in an iron-strapped timber frame."""
    P = stone_bay('SM_OrcCI_Wall_Stone_Window_Barred', [(-0.55, 0.55, 1.0, 2.5)])
    for k in range(-2, 3):
        P.blk((k * 0.22, 0.0, 1.75), (0.045, 0.05, 1.5), 'iron', bevel=0.012, res=0.5, wonky=0.003)
    for z in (1.4, 2.1):
        P.blk((0, 0.0, z), (1.1, 0.05, 0.05), 'iron', bevel=0.012, res=0.5)
    return P


def hall_wall(kind):
    """4 m x 6 m two-storey hall wall. kinds: plain, window (tall, high), gallery (door out onto the gallery at z 3)."""
    holes = {'plain': [], 'window': [(-0.8, 0.8, 2.0, 5.3)], 'gallery': [(-0.9, 0.9, 3.0, 5.2)]}[kind]
    P = stone_bay('SM_OrcCI_Hall_Wall_6m_' + kind.capitalize(), holes, h=6.0, plate=False)
    for z in (3.0, 6.0):
        P.blk((0, WT_I / 2 + 0.08, z - 0.15), (4.0, 0.18, 0.3), 'timber', bevel=0.04, lump=0.006, res=0.4, wonky=0.008, chips=0.02)
    for z in (0.0, 3.0):                                    # tooth frieze under each plate
        x = -1.8
        while x < 1.85:
            if not (kind != 'plain' and any(hh[0] - 0.1 < x < hh[1] + 0.1 for hh in holes) and z + 3.0 > holes[0][2]):
                spike(P, (x, WT_I / 2 + 0.1, z + 2.85 - 0.15), (x, WT_I / 2 + 0.1, z + 2.85 - 0.5), 0.26, 'hide')
            x += 0.36
    for sx in (-1.9, 1.9):
        P.blk((sx, WT_I / 2 + 0.12, 1.5), (0.26, 0.24, 3.0), 'timber', bevel=0.04, lump=0.006, res=0.5, wonky=0.01, chips=0.02)
    return P


def hall_pillar():
    """Carved heavy pillar, 6 m: knotwork plait low, scrollwork above, hide lashings, tusk corbels to the gallery and the roof beams."""
    P = Piece('SM_OrcCI_Hall_Pillar_Carved_6m')
    P.blk((0, 0, 3.0), (0.62, 0.62, 6.0), 'timber', bevel=0.07, lump=0.01, res=0.4, wonky=0.012, chips=0.03)
    P.blk((0, 0, 0.12), (0.9, 0.9, 0.24), 'stone', bevel=0.06, lump=0.012, res=0.5, wonky=0.012, chips=0.04)
    carve_post(P, 0, 0, 0.5, 2.6, 0.31, 'plait', 0.5, 31, 3)
    carve_post(P, 0, 0, 3.3, 5.5, 0.31, 'scroll', 0.5, 32)
    for z in (0.35, 2.9, 3.2, 5.7):
        P.blk((0, 0, z), (0.78, 0.78, 0.12), 'timber', bevel=0.03, res=0.5)
        P.blk((0, 0, z + 0.1), (0.7, 0.7, 0.08), 'hide', bevel=0.02, res=0.5)
    for k in range(4):
        a = math.radians(90 * k)
        tusk(P, (math.cos(a) * 0.3, math.sin(a) * 0.3, 5.7), (math.cos(a) * 0.4, math.sin(a) * 0.4, 1), (math.cos(a), math.sin(a), 0.35), 1.1, 0.2)
        tusk(P, (math.cos(a) * 0.3, math.sin(a) * 0.3, 2.85), (math.cos(a) * 0.4, math.sin(a) * 0.4, 1), (math.cos(a), math.sin(a), 0.3), 0.8, 0.16)
    return P


def gallery():
    """4 m of hall gallery: a timber deck 2 m deep at z = 0 (put at z = 3), carved rail along the open edge (y = +2), stone corbels below.
    Back edge at y = 0 meets the wall's room face."""
    P = Piece('SM_OrcCI_Gallery_4m')
    n = 16
    for i in range(n):
        x = -2 + (i + 0.5) * 4.0 / n
        k = P.r.uniform(0.7, 1.0)
        P.blk((x, 1.0, -0.04), (4.0 / n - 0.012, 2.0, 0.08), 'floor', bevel=0.012, lump=0.003, res=0.5, wonky=0.003, shade=(k, k, k))
    for y in (0.5, 1.5):
        P.blk((0, y, -0.28), (4.0, 0.22, 0.3), 'timber', bevel=0.03, lump=0.006, res=0.5, wonky=0.006, chips=0.02)
    for x in (-1.0, 1.0):
        P.blk((x, 1.0, -0.28), (0.3, 2.0, 0.3), 'timber', bevel=0.04, lump=0.006, res=0.5, wonky=0.008, chips=0.02)
        P.beam((x, 2.0, -0.3), (x, 0.4, -1.3), 0.22, 'timber')                         # knee brace down into the wall
        tusk(P, (x, 2.02, -0.2), (0, 0.3, -0.3), (0, 1, -0.9), 0.5, 0.12)
    P.blk((0, 2.0, -0.28), (4.0, 0.3, 0.38), 'timber', bevel=0.05, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
    for sx in (-1, 1):
        carved_post(P, sx * 1.9, 1.95, 0, 1.2)
        tusk(P, (sx * 1.9, 1.95, 1.15), (0, 0.2, 1), (0, 1, 0.35), 0.5, 0.1)
    carved_post(P, 0, 1.95, 0, 1.2)
    for yy in (0.2, 1.1):
        P.blk((0, 1.95, yy + 0.0), (3.9, 0.1, 0.1), 'timber', bevel=0.03, res=0.5, wonky=0.004)
    for k in range(8):
        x0 = -1.8 + k * 0.45
        P.beam((x0, 1.95, 0.25), (x0 + 0.45, 1.95, 1.1), 0.05, 'timber'); P.beam((x0 + 0.45, 1.95, 0.25), (x0, 1.95, 1.1), 0.05, 'timber')
    return P


def floor_flag():
    return renamed(flagstone_floor('SM_OrcCI_Floor_Flagstone_4x4', seed=9), 'SM_OrcCI_Floor_Flagstone_4x4')


def floor_plank_():
    return renamed(S.floor_plank(), 'SM_OrcCI_Floor_Plank_4x4')


def floor_hole_():
    """Upper floor with a 2 x 4 m stairwell hole (an 2 m wide cut along the whole y length at x 0..2), planks + joists."""
    P = Piece('SM_OrcCI_Floor_Stairwell_4x4')
    n = 18
    for i in range(n):
        y = -2 + (i + 0.5) * 4.0 / n
        k = P.r.uniform(0.7, 1.0)
        P.blk((-1.0, y, -0.04), (2.0, 4.0 / n - 0.012, 0.08), 'floor', bevel=0.012, lump=0.003, res=0.5, wonky=0.003, shade=(k, k, k))
    for k2 in range(2):
        P.blk((-2.0 + 4.0 * 0.0 + 1.0, -1.9 + k2 * 3.8, -0.3), (2.0, 0.3, 0.4), 'timber', bevel=0.04, lump=0.006, res=0.5, wonky=0.008, chips=0.02)
    for y in (-1.2, 0.0, 1.2):
        P.blk((-1.0, y, -0.26), (2.0, 0.2, 0.3), 'timber', bevel=0.03, lump=0.006, res=0.5, wonky=0.006)
    P.blk((0.0, 0.0, -0.1), (0.2, 4.0, 0.22), 'timber', bevel=0.03, lump=0.006, res=0.5, wonky=0.006, chips=0.02)
    for y in (-1.8, 1.8):
        carved_post(P, 0.05, y, 0, 1.1)
    P.blk((0.05, 0.0, 1.05), (0.1, 3.6, 0.1), 'timber', bevel=0.03, res=0.5)
    return P


def ceiling_():
    return renamed(S.ceiling_beamed(), 'SM_OrcCI_Ceiling_Beamed_4x4')


def truss_(span):
    return renamed(S.truss(span, 'x'), 'SM_OrcCI_Truss_Open_%dm' % span)


# ------------------------------------------------------------------------------------------------ the five staircases
def stair_switchback():
    """Stone dog-leg stair in a 4 x 4 cell, rise 3 m: a lower flight along the -y side going +x, a landing at z = 1.5 across the far end, an upper
    flight back along the +y side. Solid stepped stone (nothing floats), timber tread caps, carved newel posts, tusk finials.
    Bottom of the lower flight at x = -2 (z = 0); the upper flight tops out at x = -2 (z = 3)."""
    P = Piece('SM_OrcCI_Stair_Switchback_4x4_3m')
    n = 8
    rs = 1.5 / n
    run = 2.6 / n
    for f, (y, direction, z0) in enumerate(((-1.2, 1, 0.0), (1.2, -1, 1.5))):
        for k in range(n):
            x = (-2.0 + k * run + run / 2) if direction > 0 else (2.0 - 1.4 - k * run - run / 2 + 0.0)
            if direction < 0:
                x = -2.0 + 2.6 - k * run - run / 2 + 0.0 - 0.0
            top = z0 + (k + 1) * rs
            sh = P.r.uniform(0.8, 1.0)
            P.blk((x, y, top / 2), (run, 1.5, top), 'stone', bevel=0.03, lump=0.01, res=0.4, wonky=0.008, chips=0.04, shade=(sh, sh, sh))
            P.blk((x, y, top + 0.02), (run + 0.02, 1.56, 0.06), 'timber', bevel=0.015, lump=0.003, res=0.5, wonky=0.004, shade=(sh, sh, sh))
    P.blk((1.35, 0.0, 0.75), (1.3, 4.0, 1.5), 'stone', bevel=0.05, lump=0.012, res=0.4, wonky=0.012, chips=0.05)      # landing mass
    P.blk((1.35, 0.0, 1.53), (1.34, 4.04, 0.06), 'timber', bevel=0.015, res=0.5, wonky=0.004)
    P.blk((0.0, 0.0, 0.75), (2.6, 0.9, 1.5), 'stone', bevel=0.05, lump=0.012, res=0.4, wonky=0.012, chips=0.05)         # spine between the flights
    for (x, y, z) in ((-1.95, -2.0, 0.0), (1.95, -2.0, 1.5), (1.95, 2.0, 1.5), (-1.95, 2.0, 3.0), (-1.95, -0.4, 0.0), (-1.95, 0.4, 3.0)):
        carved_post(P, x, y + (0.0), z, z + 1.2)
    tusk(P, (1.95, 2.0, 2.65), (0, 0, 1), (-0.4, 0.2, 0.2), 0.7, 0.14)
    tusk(P, (-1.95, -2.0, 1.15), (0, 0, 1), (0.4, -0.2, 0.2), 0.7, 0.14)
    return P


def stair_spiral():
    """Square spiral round a carved newel in a 4 x 4 shaft: 3 m rise, 24 timber treads, hide-lashed newel with tusk crown."""
    from ext_keep import square_spiral
    P = square_spiral('SM_OrcCI_Stair_Spiral_Newel_4x4_3m', 3.6, 3.0, 6, 1.2)
    carve_post(P, 0, 0, 0.2, 2.8, 0.25, 'plait', 0.35, 47, 3)
    return P


def stair_stone_wide():
    """Broad stone stair, 3 m rise over 4 m run (x -2..2), 2.4 m wide, stone cheek walls with tusked carved newel posts. Bottom z = 0 at x = -2."""
    P = Piece('SM_OrcCI_Stair_Stone_Wide_3m')
    n = 16
    rs, run = 3.0 / n, 4.0 / n
    for k in range(n):
        sh = P.r.uniform(0.8, 1.0)
        P.blk((-2 + k * run + run / 2, 0, (k + 1) * rs / 2), (run, 2.4, (k + 1) * rs), 'stone', bevel=0.03, lump=0.01, res=0.4, wonky=0.01, chips=0.05, shade=(sh, sh, sh))
        P.blk((-2 + k * run + run / 2, 0, (k + 1) * rs + 0.0), (run + 0.01, 2.0, 0.05), 'floor', bevel=0.01, res=0.5, wonky=0.003) if False else None
    for s in (-1, 1):
        for k in range(0, n, 2):
            P.blk((-2 + (k + 1) * run, s * 1.35, (k + 2) * rs / 2 + 0.45), (run * 2 + 0.06, 0.3, (k + 2) * rs + 0.9), 'stone', bevel=0.04, lump=0.01, res=0.4, wonky=0.006, chips=0.03)
        carved_post(P, -1.9, s * 1.35, 0.0, 1.5)
        carved_post(P, 1.9, s * 1.35, 3.0, 4.5)
        tusk(P, (-1.9, s * 1.35, 1.45), (0, s * 0.2, 1), (0, s, 0.3), 0.6, 0.12)
        tusk(P, (1.9, s * 1.35, 4.45), (0, s * 0.2, 1), (0, s, 0.3), 0.6, 0.12)
    return P


def stair_grand_y():
    """Grand hall stair, solid stone: a central flight 3.2 m wide up to a landing at z = 1.5, then it splits left and right; each half climbs along
    x to a turning landing and then up along y to the gallery at z = 3. Footprint 8 (x) x 6 (y); the central flight starts at y = -3; the two top
    treads meet the gallery edge at y = +2.5 (x = +-3.5, z = 3). Timber tread caps, carved newels with tusks."""
    P = Piece('SM_OrcCI_Stair_Grand_Y_8x6_3m')
    n = 8
    rs = 1.5 / n
    def step(cx, cy, w, d, top, shade=1.0):
        sh = P.r.uniform(0.8, 1.0) * shade
        P.blk((cx, cy, top / 2), (w, d, top), 'stone', bevel=0.03, lump=0.01, res=0.4, wonky=0.008, chips=0.04, shade=(sh, sh, sh))
        P.blk((cx, cy, top + 0.02), (w + 0.02, d + 0.02, 0.06), 'timber', bevel=0.015, lump=0.003, res=0.5, wonky=0.004, shade=(sh, sh, sh))
    run = 2.0 / n
    for k in range(n):                                       # central flight, y -3 .. -1
        step(0, -3.0 + k * run + run / 2, 3.2, run, (k + 1) * rs)
    P.blk((0, -0.0, 0.75), (3.4, 2.0, 1.5), 'stone', bevel=0.06, lump=0.015, res=0.4, wonky=0.015, chips=0.06)           # landing mass y -1 .. 1
    P.blk((0, 0.0, 1.53), (3.44, 2.04, 0.06), 'timber', bevel=0.02, res=0.5, wonky=0.004)
    for s in (-1, 1):
        for k in range(n):                                   # side flight going out along x, z 1.5 -> 3.0? no: rises to 2.25 over x 1.7..3.1
            x = s * (1.7 + k * (1.6 / n) + (1.6 / n) / 2)
            step(x, 0.0, 1.6 / n, 2.0, 1.5 + (k + 1) * rs / 2)
        step(s * 3.5, 0.0, 1.0, 2.0, 2.25)                   # turning landing at z = 2.25
        for k in range(n // 2):                              # last half-flight up along +y to the gallery edge, z 2.25 -> 3.0
            step(s * 3.5, 1.0 + 0.0 + k * 0.4 + 0.2 + 0.0, 1.0, 0.4, 2.25 + (k + 1) * (0.75 / (n // 2)))
        P.blk((s * 2.6, 0.0, 0.75), (1.8, 2.0, 1.5), 'stone', bevel=0.05, lump=0.012, res=0.4, wonky=0.012, chips=0.05)
        carved_post(P, s * 1.7, -3.0, 0.0, 1.3); carved_post(P, s * 1.7, 1.0, 1.5, 2.8) if False else None
        carved_post(P, s * 4.0, -0.9, 2.25, 3.4)
        tusk(P, (s * 1.7, -3.0, 1.25), (0, -0.2, 1), (0, -1, 0.3), 0.8, 0.16)
        tusk(P, (s * 4.0, -0.9, 3.35), (0, 0.2, 1), (s * 0.3, -1, 0.3), 0.6, 0.12)
    return P


def ladder_hatch():
    """Ladder with a trapdoor hatch for a loft, 3 m rise. Ladder at the origin along y; the hatch frame is on top (z = 3)."""
    P = renamed(S.ladder(), 'SM_OrcCI_Ladder_Hatch_3m')
    P.blk((0, 0.5, 3.0), (1.0, 1.2, 0.06), 'timber', bevel=0.015, lump=0.003, res=0.5, wonky=0.004, shade=(0.8,) * 3)
    for sx in (-1, 1):
        P.blk((sx * 0.55, 0.5, 3.05), (0.12, 1.4, 0.18), 'timber', bevel=0.03, res=0.5, wonky=0.005)
    P.blk((0.0, 1.15, 3.05), (1.2, 0.12, 0.18), 'timber', bevel=0.03, res=0.5, wonky=0.005)
    return P


# ------------------------------------------------------------------------------------------------ doors, bars, big furniture
def door_iron():
    """Interior door leaf 1.5 x 2.4 m: planks, iron straps and studs, skull knocker; hinge at x = 0, swings to +x."""
    P = Piece('SM_OrcCI_Door_Iron_Leaf')
    for i in range(8):
        x = 0.09 + i * 0.185
        k = P.r.uniform(0.7, 1.0)
        P.blk((x, 0, 1.2), (0.18, 0.12, 2.4), 'timber', bevel=0.015, lump=0.005, res=0.4, wonky=0.005, chips=0.02, shade=(k, k, k))
    for z in (0.45, 1.2, 1.95):
        P.blk((0.75, 0.08, z), (1.5, 0.05, 0.13), 'iron', bevel=0.012, lump=0.003, res=0.4, wonky=0.004)
        stud_row(P, 0.12, 1.4, 0.115, z, 0.27)
    skull(P, (1.0, 0.18, 1.2), 0.15, (0, 1, 0))
    return P


def cell_bars():
    """Prison bars filling a 4 m bay: iron uprights with cross bands in a stone frame; a 1 m door gap with its own bars. Room side +y."""
    P = Piece('SM_OrcCI_Cell_Bars_4m')
    P.blk((0, 0, 2.95), (4.0, 0.5, 0.2), 'stone', bevel=0.05, lump=0.012, res=0.4, wonky=0.012, chips=0.04)
    P.blk((0, 0, 0.1), (4.0, 0.5, 0.2), 'stone', bevel=0.05, lump=0.012, res=0.4, wonky=0.012, chips=0.04)
    for sx in (-1, 1):
        P.blk((sx * 1.92, 0, 1.5), (0.22, 0.45, 3.0), 'timber', bevel=0.04, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
    for i in range(18):
        x = -1.7 + i * 0.2
        P.blk((x, 0, 1.55), (0.05, 0.05, 2.7), 'iron', bevel=0.012, res=0.5, wonky=0.003)
    for z in (0.7, 1.55, 2.4):
        P.blk((0, 0.04, z), (3.7, 0.05, 0.08), 'iron', bevel=0.012, lump=0.002, res=0.4, wonky=0.003)
    P.blk((0.9, 0.12, 1.3), (0.2, 0.12, 0.3), 'iron', bevel=0.02, res=0.5)
    return P


def dais_throne():
    """Chieftain's dais, 4 x 4 (steps on -y, throne at the back, +y): three 0.3 m stone steps, a giant throne of timber and tusks with skulls and a fur seat."""
    P = Piece('SM_OrcCI_Dais_Throne_4x4')
    for k in range(3):
        w = 4.0 - 0.0
        P.blk((0, -1.4 + k * 0.9 + 0.8, (k + 1) * 0.3 / 2), (w, 1.8 - k * 0.0 + (0 if k < 2 else 0.4), (k + 1) * 0.3), 'stone', bevel=0.05, lump=0.012, res=0.4, wonky=0.012, chips=0.06) if False else None
    for k in range(3):
        P.blk((0, -1.3 + k * 0.75 + (3 - k) * 0.0 + (2.0 - k * 0.75) / 2 + 0.0, (k + 1) * 0.3 / 2), (3.9 - k * 0.2, 2.0 - k * 0.75, (k + 1) * 0.3), 'stone', bevel=0.05, lump=0.012, res=0.4, wonky=0.012, chips=0.06, shade=(0.85 + 0.05 * k,) * 3) if False else None
    for k in range(3):
        y0 = -2.0 + k * 0.75
        P.blk((0, (y0 + 2.0) / 2, (k + 1) * 0.15), (4.0 - k * 0.1, 2.0 - y0, (k + 1) * 0.3), 'stone', bevel=0.05, lump=0.012, res=0.4, wonky=0.012, chips=0.06, shade=(0.85 + 0.05 * k,) * 3)
    z0 = 0.9
    P.blk((0, 1.3, z0 + 1.7), (1.5, 0.3, 3.4), 'timber', bevel=0.07, lump=0.01, res=0.4, wonky=0.015, chips=0.03)
    carve_face(P, 'scroll', (0, 1.14, z0 + 1.7), (0, 0, 1), (1, 0, 0), (0, -1, 0), 3.0, 1.2, 61)
    for sx in (-1, 1):
        P.blk((sx * 0.95, 0.5, z0 + 0.55), (0.3, 1.4, 1.1), 'timber', bevel=0.06, lump=0.01, res=0.4, wonky=0.012, chips=0.03)
        tusk(P, (sx * 0.95, 1.3, z0 + 3.0), (sx * 0.3, 0.2, 1), (sx, 0.0, 0.2), 1.6, 0.26)
        tusk(P, (sx * 0.95, 0.5, z0 + 1.1), (sx * 0.1, -0.2, 1), (sx * 0.6, -1, 0.3), 0.6, 0.14)
        skull(P, (sx * 0.95, 1.1, z0 + 3.5), 0.25, (0, -1, 0))
    P.blk((0, 0.5, z0 + 0.55), (1.4, 1.2, 0.2), 'timber', bevel=0.04, res=0.5, wonky=0.006)
    fur_surface(P, 0, 0.5, z0 + 0.66, 0.65, 0.55, h=0.07, rings=14, segs=40, mat='fur')
    skull(P, (0, 1.12, z0 + 3.55), 0.42, (0, -1, 0))
    return P


def war_table():
    """War table 3.2 x 1.8: a thick carved top, trestle legs, a hide map with skull and spike markers, a hanging lamp hook."""
    P = Piece('SM_OrcCI_Table_War_Map_3m')
    P.blk((0, 0, 0.88), (3.2, 1.8, 0.16), 'timber', bevel=0.04, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
    P.blk((0, 0, 0.97), (3.0, 1.6, 0.03), 'fabric', bevel=0.01, lump=0.01, res=0.3, wonky=0.01)
    for sx in (-1, 1):
        P.blk((sx * 1.2, 0, 0.42), (0.34, 1.5, 0.8), 'timber', bevel=0.05, lump=0.008, res=0.4, wonky=0.012, chips=0.03)
        P.beam((sx * 1.2, -0.7, 0.05), (sx * 1.2, 0.7, 0.05), 0.2, 'timber')
    P.blk((0, 0, 0.35), (2.5, 0.2, 0.18), 'timber', bevel=0.03, lump=0.006, res=0.5, wonky=0.008)
    rr = random.Random(5)
    for k in range(9):
        x, y = rr.uniform(-1.2, 1.2), rr.uniform(-0.6, 0.6)
        if k % 3 == 0:
            skull(P, (x, y, 1.08), 0.07, (0, -1, 0))
        else:
            spike(P, (x, y, 0.98), (x, y, 1.18), 0.05, 'timber' if k % 2 else 'iron')
    carve_face(P, 'scroll', (0, -0.905, 0.88), (1, 0, 0), (0, 0, 1), (0, -1, 0), 3.1, 0.15, 71)
    return P


def weapon_rack_wall():
    """Wall rack, 3 m wide on the room face (back at y = 0, faces +y): two rails holding axes, spears, a round shield and a great cleaver."""
    P = Piece('SM_OrcCI_Armory_Rack_Wall_3m')
    for z in (1.0, 1.9):
        P.blk((0, 0.12, z), (3.0, 0.14, 0.14), 'timber', bevel=0.03, lump=0.005, res=0.4, wonky=0.006, chips=0.02)
    for sx in (-1, 1):
        P.blk((sx * 1.45, 0.1, 1.45), (0.14, 0.12, 1.4), 'timber', bevel=0.03, res=0.5, wonky=0.006)
    rr = random.Random(9)
    for k in range(5):
        x = -1.2 + k * 0.6
        if k % 2 == 0:
            P.blk((x, 0.22, 1.5), (0.06, 0.06, 2.3), 'timber', bevel=0.012, res=0.4, wonky=0.004)
            spike(P, (x, 0.22, 2.62), (x, 0.22, 3.0), 0.12, 'iron')
        else:
            P.blk((x, 0.22, 1.4), (0.07, 0.07, 1.5), 'timber', bevel=0.015, res=0.4, wonky=0.004)
            P.blk((x + 0.12, 0.22, 2.0), (0.34, 0.05, 0.36), 'iron', bevel=0.02, lump=0.004, res=0.4, wonky=0.006)
    ell(P, (0.0, 0.2, 1.45), (0.5, 0.06, 0.5), 'timber', amp=0.02, n=(18, 9))
    P.blk((0.0, 0.27, 1.45), (0.18, 0.1, 0.18), 'iron', bevel=0.04, res=0.4)
    return P


def banner_long():
    """Long banner hung from a beam, 1.4 x 4 m, ragged lower edge, tusk-capped rail. Back at y = 0."""
    P = renamed(R.banner_wall(), 'SM_OrcCI_Banner_Hall_Long')
    return P
