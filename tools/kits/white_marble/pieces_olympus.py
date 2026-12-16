"""Olympian pieces: colossal Doric and Ionic temple architecture on an 8 m bay. Open colonnades, plain monumental walls, no towers or spires.
Column height 8 m, bay 8 m, entablature 2.4 m, stylobate 2 m (five steps)."""
import math
import numpy as np
from lib import *
from walls import *
import pieces_ext as E
import greek as G

REG = []


def op(name, group):
    def deco(fn):
        REG.append((name, group, fn))
        return fn
    return deco


def doric(P, R=0.75, H=8.0, n=20):
    zs = np.unique(np.round(np.concatenate([np.linspace(0, 0.3, 6), np.linspace(0.3, H - 0.9, 160), np.linspace(H - 0.9, H - 0.5, 20)]), 4))
    t = zs / (H - 0.5)
    rs = R * (1 - 0.2 * t) + 0.012 * R * np.sin(math.pi * t)
    prof = [(0.0, 0.0)] + list(zip(rs, zs)) + [(0.0, zs[-1])]
    fl = E.flutes(n, 0.04 * R, 0.25, H - 0.75, arris=0.03)
    P.lathe(prof, 'column', seg=n * 8, rfn=lambda T, Z, Rr, *a: np.where(Rr < 1e-6, Rr, fl(T, Z, Rr)))
    top = rs[-1]
    # necking rings, echinus (curved cushion), abacus
    P.lathe([(0.0, H - 0.52), (top, H - 0.52), (top * 1.05, H - 0.5), (top * 1.05, H - 0.47), (top, H - 0.45), (0.0, H - 0.45)], 'column', seg=64)
    ech = [(0.0, H - 0.45)] + [(top * (1.0 + 0.42 * math.sin(a) ** 0.7), H - 0.45 + 0.3 * (1 - math.cos(a)) * 0.9 + 0.0) for a in np.linspace(0, math.pi / 2, 14)] + [(0.0, H - 0.15)]
    P.lathe(ech, 'column', seg=64)
    P.box(-R * 1.5, -R * 1.5, H - 0.15, R * 1.5, R * 1.5, H, 'column', bevel=0.02)
    P.hull([(math.cos(a) * R, math.sin(a) * R, z) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0, H)])


@op('SM_WM_Olympus_Column_Doric_8m', 'olympus')
def col_doric(P):
    doric(P)


@op('SM_WM_Olympus_Column_Ionic_8m', 'olympus')
def col_ionic(P):
    """Ionic column 8 m: Attic base, 24 flutes, egg-and-dart, two real rolled volutes with gold eyes, abacus top at z = 8."""
    G.ionic_column(P, R=0.5, H=8.0)
    P.hull([(math.cos(a) * 0.55, math.sin(a) * 0.55, z) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0, 8.0)])


@op('SM_WM_Olympus_Entablature_Doric_8m', 'olympus')
def ent_doric(P):
    """Doric entablature 8 m long, 2.4 m tall: plain architrave, triglyphs and gold-disc metopes, mutule cornice. Sits at z = 8 on columns 8 m apart."""
    Hh = 2.4
    us = samples(-4, 4, 0.03, fine=[(-4, 4, 0.02)])
    vs_ = samples(0, Hh, 0.05, fine=[(0.9, 2.4, 0.015)])
    pitch = 8 / 8.0 * 1.0

    def h(U, V):
        base = np.interp(V, [0, 0.9, 0.95, 1.0, 1.9, 1.95, 2.05, 2.15, 2.3, 2.4], [0, 0, 0.05, 0.0, 0.0, 0.1, 0.12, 0.5, 0.52, 0.45])
        ph = ((U + 4) / 1.0) % 1.0
        trig = smooth(0.12, 0.16, ph) * (1 - smooth(0.54, 0.58, ph)) * smooth(0.98, 1.02, V) * (1 - smooth(1.88, 1.92, V))
        grooves = 0.0
        g = ((ph - 0.12) / 0.42 * 3) % 1.0
        gr = np.where((ph > 0.15) & (ph < 0.55), np.sin(np.pi * g) ** 0.6, 0) * 0.03
        return base + 0.05 * trig - gr * trig * smooth(1.0, 1.1, V)
    sheet(P, us, vs_, lambda U, V: np.stack([U, -0.9 - h(U, V), V], -1), back=lambda U, V: np.stack([U, 0.9 + 0 * U, V], -1), mat='trim')
    for k in range(8):
        x = -3.5 + k
        P.push(rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), move=(x + 0.5 - 0.5 + 0.0 + 0.0, -0.93, 1.45))
        P.lathe([(0.0, 0.0), (0.26, 0.0), (0.28, 0.012), (0.24, 0.05), (0.12, 0.08), (0.0, 0.09)], 'gold', seg=28)
        P.pop()
    P.box(-3.998, -1.42, 2.1, 3.998, -1.38, 2.14, 'gold') if False else None
    P.hull_box(-4, -1.4, 0, 4, 0.9, Hh)


@op('SM_WM_Olympus_Pediment_24m', 'olympus')
def ped24(P):
    """Temple pediment for a three-bay (24 m) front: 24 m wide, 3.6 m high. Gold sunburst."""
    E.pediment(P, 24.0, 3.6)


@op('SM_WM_Olympus_Stylobate_8m', 'olympus')
def stylo(P):
    """Colossal base of the temple: five 0.4 m steps along 8 m, top z = 2.0 and 3 m of top tread (ends at y = 1.0)."""
    st = [(-2.5 + 0.0 * i - 0.0, 0) for i in range(0)]
    st = [(-5.0 + i * 0.9, 0.4 * (i + 1)) for i in range(5)]
    E.nosed_steps_simple(P, -4.0, 4.0, st, 1.0)
    P.hull([(-4, -5.0, 0), (4, -5.0, 0), (-4, -0.5, 2.0), (4, -0.5, 2.0), (-4, 1.0, 2.0), (4, 1.0, 2.0), (-4, 1.0, 0), (4, 1.0, 0)])


@op('SM_WM_Olympus_Stairs_Colossal_16m', 'olympus')
def stairs16(P):
    """Mount-Olympus stair: 16 m wide, 20 steps of 0.2 m, 0.5 m tread, 4 m rise, 10 m run. Starts at y = 0, climbs +y."""
    E.flight_with_cheeks(P, 15.0, 20, 0.2, 0.5, cheek=0.5, rail_h=1.1)
    P.hull([(-7.5, 0, 0), (7.5, 0, 0), (-7.5, 10, 4), (7.5, 10, 4), (-7.5, 10, 0), (7.5, 10, 0)])


TERRACE_EDGE = [(0.0, -1.2), (0.0, -0.32), (-0.06, -0.3), (-0.1, -0.24), (-0.1, -0.2), (-0.06, -0.17), (-0.06, -0.13), (-0.12, -0.1),
                (-0.14, -0.06), (-0.14, 0.0), (0.4, 0.0), (0.4, -1.2)]


@op('SM_WM_Olympus_Terrace_8x8', 'olympus')
def terrace(P):
    """Raised marble terrace slab, 8 x 8 m, 1.2 m thick, top at z = 0. Moulded edge mitred round all four corners, gold fillet."""
    P.box(-3.6, -3.6, -1.2, 3.6, 3.6, 0.0, 'wall')
    sq = [(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)]
    # anticlockwise loop: +a points inside, so the profile's negative a is the projecting moulding
    P.sweep([(a + 0.0, b) for a, b in TERRACE_EDGE][::-1], sq, 'trim', up=(0, 0, 1), miter=True, closed=True)
    P.sweep([(-0.105, -0.205), (-0.105, -0.235), (-0.07, -0.235), (-0.07, -0.205)], [(x, y, 0) for x, y, _ in sq], 'gold', up=(0, 0, 1), miter=True, closed=True)
    P.hull_box(-4.14, -4.14, -1.2, 4.14, 4.14, 0)


def stylobate_steps(P, path, legs_hull):
    st = [(-5.0 + i * 0.9, 0.4 * (i + 1)) for i in range(5)]
    prof = [(st[0][0] + 0.03, 0.0)]
    z_prev = 0.0
    for yf, zt in st:
        prof.append((yf, z_prev))
        prof.append((yf, zt - 0.03))
        for a in np.linspace(math.pi, math.pi / 2, 5)[1:]:
            prof.append((yf + 0.03 + 0.03 * math.cos(a), zt - 0.03 + 0.03 * math.sin(a)))
        z_prev = zt
    prof.append((1.0, 2.0))
    prof.append((1.0, 0.0))
    P.sweep(prof, path, 'wall', up=(0, 0, 1), miter=True)
    for h in legs_hull:
        P.hull(h)


@op('SM_WM_Olympus_Stylobate_Corner_Out', 'olympus')
def stylo_corner_out(P):
    """Outer corner of the colossal stylobate: the five steps turn the corner on a true mitre. Pivot = the corner of the two
    stylobate centre lines (each leg reaches 4 m along +x and +y, so the next Stylobate_8m sits 8 m away); steps face -x and -y."""
    stylobate_steps(P, [(0, 4, 0), (0, 0, 0), (4, 0, 0)],
                    [[(x, y, z) for x in (-5, 4) for y in (-5, 1) for z in (0, 0.4)], [(x, y, z) for x in (-0.5, 4) for y in (-0.5, 1) for z in (0, 2)],
                     [(x, y, z) for x in (-0.5, 1) for y in (-0.5, 4) for z in (0, 2)], [(x, y, z) for x in (-5, 1) for y in (-5, 4) for z in (0, 0.4)]])


@op('SM_WM_Olympus_Stylobate_Corner_In', 'olympus')
def stylo_corner_in(P):
    """Inner (re-entrant) corner of the stylobate: the steps fold inwards on a true mitre. Pivot = the corner of the centre lines;
    legs 4 m along -y and +x; steps face +x and -y."""
    stylobate_steps(P, [(0, -4, 0), (0, 0, 0), (4, 0, 0)],
                    [[(x, y, z) for x in (-1, 5) for y in (-4, 1) for z in (0, 2)], [(x, y, z) for x in (-1, 4) for y in (-5, 1) for z in (0, 2)]])


@op('SM_WM_Olympus_Wall_Cella_8m', 'olympus')
def cella(P):
    """Plain monumental wall of the inner temple: 8 m wide, 8 m tall (storeys of 4 m coursing), 1 m thick, with a gold frieze line."""
    ashlar_wall(P, width=8.0, storeys=2, thick=1.0, seed=51, frame=False)
    wall_collision(P, width=8.0, thick=1.0, storeys=2)


@op('SM_WM_Olympus_Tholos', 'olympus')
def tholos(P):
    """Round temple (tholos): 12 Doric columns on a circular base of 6.5 m radius, cella cylinder, ring entablature, low gilded cone roof. 13.5 m tall."""
    Rc = 6.0
    P.lathe([(0.0, 0.0), (7.6, 0.0), (7.6, 0.4), (7.2, 0.4), (7.2, 0.8), (6.8, 0.8), (6.8, 1.2), (0.0, 1.2)], 'wall', seg=96)
    for i in range(12):
        a = 2 * math.pi * i / 12
        with P.at(move=(Rc * math.cos(a), Rc * math.sin(a), 1.2)):
            doric(P, R=0.6, H=7.0, n=20)
    z = 8.2
    P.lathe([(5.6, z), (6.8, z), (6.8, z + 1.0), (6.9, z + 1.2), (7.0, z + 1.5), (5.6, z + 1.5)], 'trim', seg=96, loop=True)
    P.lathe([(6.82, z + 0.3), (6.9, z + 0.3), (6.9, z + 0.36), (6.82, z + 0.36)], 'gold', seg=96, loop=True)
    P.lathe([(3.6, 1.2), (4.2, 1.2), (4.2, z), (3.6, z)], 'wall', seg=64, loop=True)
    roof = [(7.0, z + 1.5), (7.0, z + 1.7), (5.6, z + 2.4), (3.0, z + 3.4), (1.2, z + 4.2), (0.35, z + 4.5), (0.0, z + 4.7)]
    P.lathe([(0.0, z + 1.5)] + roof, 'trim', seg=96)
    for k in range(24):
        a = 2 * math.pi * k / 24
        P.tube([(r * math.cos(a), r * math.sin(a), zz + 0.04) for r, zz in [(6.95, z + 1.75), (5.6, z + 2.4), (3.0, z + 3.4), (1.2, z + 4.2), (0.4, z + 4.5)]], 0.04, 'gold', seg=6)
    P.lathe([(0.0, z + 4.5), (0.3, z + 4.5), (0.25, z + 5.0), (0.0, z + 5.6)], 'gold', seg=16)
    P.hull([(7.6 * math.cos(a), 7.6 * math.sin(a), zz) for a in np.linspace(0, 2 * math.pi, 25)[:-1] for zz in (0, 1.2)])
    P.hull([(4.2 * math.cos(a), 4.2 * math.sin(a), zz) for a in np.linspace(0, 2 * math.pi, 17)[:-1] for zz in (1.2, z)])


@op('SM_WM_Olympus_Brazier_Gold', 'olympus')
def brazier(P):
    """Great gold tripod brazier, 2.4 m tall, with a flame cone (glass slot)."""
    for k in range(3):
        a = 2 * math.pi * k / 3
        P.tube([(0.9 * math.cos(a), 0.9 * math.sin(a), 0.0), (0.55 * math.cos(a), 0.55 * math.sin(a), 0.8), (0.3 * math.cos(a), 0.3 * math.sin(a), 1.5)], 0.07, 'gold', seg=8)
    P.lathe([(0.0, 1.4), (0.3, 1.4), (0.7, 1.7), (0.8, 2.0), (0.7, 2.0), (0.0, 1.8)], 'gold', seg=40)
    P.lathe([(0.0, 1.85), (0.5, 1.9), (0.3, 2.4), (0.1, 3.0), (0.0, 3.3)], 'glass', seg=24)
    P.hull_box(-0.9, -0.9, 0, 0.9, 0.9, 2.0)
