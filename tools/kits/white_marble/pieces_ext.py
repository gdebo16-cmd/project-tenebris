"""Exterior pieces of the white marble kit: walls, piers, columns, entablature, pediment, balustrade, stairs, domes, towers."""
import math
import numpy as np
from lib import *
import walls as Wl
from walls import *

REG = []          # (name, group, builder)


def piece(name, group):
    def deco(fn):
        REG.append((name, group, fn))
        return fn
    return deco


# ------------------------------------------------------------------ walls
HOLE_DOOR = dict(cx=0.0, w=2.2, vb=-0.2, vs=3.0)
HOLE_WIN = dict(cx=0.0, w=1.3, vb=1.25, vs=3.0)
HOLE_ARCADE = dict(cx=0.0, w=2.4, vb=-0.2, vs=3.0)


@piece('SM_WM_Wall_Plain_4m', 'walls')
def wall_plain(P):
    ashlar_wall(P, seed=11)
    wall_collision(P)


@piece('SM_WM_Wall_Door_4m', 'walls')
def wall_door(P):
    ashlar_wall(P, hole=HOLE_DOOR, seed=12)
    wall_collision(P, HOLE_DOOR)


@piece('SM_WM_Wall_Window_4m', 'walls')
def wall_window(P):
    ashlar_wall(P, hole=HOLE_WIN, seed=13, glass=True, sill=True)
    wall_collision(P, HOLE_WIN)


@piece('SM_WM_Wall_Arcade_4m', 'walls')
def wall_arcade(P):
    ashlar_wall(P, hole=HOLE_ARCADE, seed=14)
    wall_collision(P, HOLE_ARCADE)


@piece('SM_WM_Wall_Relief_4m', 'walls')
def wall_relief(P):
    ashlar_wall(P, panels=[dict(kind='roundel', c=(0.0, 2.55), r=1.05),
                           dict(kind='scroll_v', rect=(-1.85, -1.3, 0.9, 4.0)),
                           dict(kind='scroll_v', rect=(1.3, 1.85, 0.9, 4.0))], seed=15)
    wall_collision(P)


@piece('SM_WM_Wall_Window_Tall_4m', 'walls')
def wall_window_tall(P):
    h = dict(cx=0.0, w=1.1, vb=1.6, vs=3.2)
    ashlar_wall(P, hole=h, seed=16, glass=True, sill=True)
    wall_collision(P, h)


@piece('SM_WM_Wall_Grand_Arch_8m', 'walls')
def grand_arch(P):
    """Triumphal bay: 8 m wide, two storeys (10 m) tall, a 5 m wide round arch, gilded keystone."""
    h = dict(cx=0.0, w=5.0, vb=-0.2, vs=5.6)
    ashlar_wall(P, width=8.0, storeys=2, hole=h, seed=17)
    wall_collision(P, h, width=8.0, storeys=2)


# ------------------------------------------------------------------ plinth steps
@piece('SM_WM_Steps_Stylobate_4m', 'base')
def stylobate(P):
    """Three wide steps, 4 m along the front. Top tread z = 0.6; the wall's foot sits on it (wall front face at y = -0.3)."""
    st = [(-1.8, 0.2), (-1.3, 0.4), (-0.8, 0.6)]
    nosed_steps_simple(P, -2.0, 2.0, st, 0.5)
    P.hull([(-2, -1.8, 0), (2, -1.8, 0), (-2, -0.8, 0.6), (2, -0.8, 0.6), (-2, 0.5, 0.6), (2, 0.5, 0.6), (-2, 0.5, 0), (2, 0.5, 0)])


def nosed_steps_simple(P, x0, x1, st, y_end, mat='wall'):
    prof = [(st[0][0] + 0.03, 0.0)]
    z_prev = 0.0
    for i, (yf, zt) in enumerate(st):
        prof.append((yf, z_prev))
        prof.append((yf, zt - 0.03))
        for a in np.linspace(math.pi, math.pi / 2, 5)[1:]:
            prof.append((yf + 0.03 + 0.03 * math.cos(a), zt - 0.03 + 0.03 * math.sin(a)))
        z_prev = zt
    prof.append((y_end, st[-1][1]))
    prof.append((y_end, 0.0))
    P.sweep(prof, [(x0, 0, 0), (x1, 0, 0)], mat, up=(0, 0, 1))


@piece('SM_WM_Steps_Stylobate_Corner', 'base')
def stylobate_corner(P):
    """Outer corner of the steps: three stacked squares, bevelled. Meets two stylobate bays at a right angle (corner at origin)."""
    for i, (y, z) in enumerate([(1.8, 0.2), (1.3, 0.4), (0.8, 0.6)]):
        P.box(-y, -y, 0, 0.5, 0.5, z, 'wall', bevel=0.02)
    P.hull_box(-1.8, -1.8, 0, 0.5, 0.5, 0.6)


# ------------------------------------------------------------------ corner and mid piers
def pier(P, size=1.2, height=5.0, fluted=True):
    """Square pier of stacked bevelled blocks with a moulded base and capital. Pivot at the middle of its foot."""
    h = size / 2
    vb = course_bounds()
    P.box(-h - 0.06, -h - 0.06, 0, h + 0.06, h + 0.06, 0.3, 'wall', bevel=0.02)
    P.box(-h - 0.03, -h - 0.03, 0.3, h + 0.03, h + 0.03, 0.55, 'wall', bevel=0.015)
    for i in range(1, len(vb) - 2):
        z0, z1 = vb[i], vb[i + 1]
        P.box(-h, -h, z0, h, h, z1, 'wall', bevel=0.012)
    P.box(-h - 0.04, -h - 0.04, 4.45, h + 0.04, h + 0.04, 4.62, 'trim', bevel=0.02)
    P.box(-h - 0.12, -h - 0.12, 4.62, h + 0.12, h + 0.12, 4.78, 'trim', bevel=0.025)
    P.box(-h - 0.17, -h - 0.17, 4.78, h + 0.17, h + 0.17, 5.0, 'trim', bevel=0.03)
    P.box(-h - 0.172, -h - 0.172, 4.7, h + 0.172, h + 0.172, 4.74, 'gold')
    P.hull_box(-h - 0.17, -h - 0.17, 0, h + 0.17, h + 0.17, height)


@piece('SM_WM_Pier_Corner_5m', 'walls')
def pier_corner(P):
    pier(P, 1.2)


# ------------------------------------------------------------------ columns
def flutes(n, depth, z0, z1, arris=0.14, twist=0.0):
    def rfn(T, Z, R, *a):
        ph = ((T + twist * (Z - z0)) * n / (2 * math.pi)) % 1.0
        x = np.clip((ph - arris / 2) / (1 - arris), 0, 1)
        inside = (ph > arris / 2) & (ph < 1 - arris / 2)
        prof = np.where(inside, np.sin(np.pi * x) ** 0.7, 0.0)
        fade = smooth(z0, z0 + 0.15, Z) * (1 - smooth(z1 - 0.15, z1, Z))
        return R - depth * prof * fade
    return rfn


def leaves(rows):
    """Acanthus leaves in low relief round a bell. rows = [(count, z0, z1, phase)]."""
    def rfn(T, Z, R, *a):
        d = np.zeros_like(R)
        for (n, z0, z1, ph0) in rows:
            tz = np.clip((Z - z0) / (z1 - z0), 0, 1.2)
            pitch = 2 * math.pi / n
            dth = ((T - ph0 + pitch / 2) % pitch) - pitch / 2
            half = (0.52 - 0.18 * tz) * pitch / 2 * 1.9
            q = np.clip(1 - (dth / half) ** 2, 0, 1)
            ser = 0.82 + 0.18 * np.abs(np.cos(dth / half * 3.5 * math.pi))
            body = np.sin(np.clip(tz, 0, 1) * math.pi * 0.82) ** 0.65 + 0.35 * np.clip(tz, 0, 1) ** 3
            mid = 1 - 0.18 * np.exp(-(dth / (half * 0.12)) ** 2)
            d = np.maximum(d, 0.052 * q ** 0.55 * ser * body * mid * ((Z >= z0) & (Z <= z1 + 0.05)))
        return R + d
    return rfn


def corinthian(P, R=0.38, twist=0.0, nflutes=24, slender=1.0):
    k = R / 0.38
    # plinth, base mouldings
    P.box(-0.5 * k * 1.2, -0.5 * k * 1.2, 0, 0.5 * k * 1.2, 0.5 * k * 1.2, 0.18, 'column', bevel=0.016)
    base = [(0.0, 0.18), (0.5 * k, 0.18), (0.515 * k, 0.20), (0.52 * k, 0.235), (0.505 * k, 0.27), (0.46 * k, 0.285), (0.43 * k, 0.30),
            (0.43 * k, 0.33), (0.465 * k, 0.345), (0.48 * k, 0.375), (0.47 * k, 0.40), (0.43 * k, 0.41), (0.40 * k, 0.42), (0.0, 0.42)]
    P.lathe(base, 'column', seg=64)
    zs = np.unique(np.round(np.concatenate([np.linspace(0.42, 0.7, 14), np.linspace(0.7, 3.85, 150), np.linspace(3.85, 4.2, 20)]), 4))
    t = (zs - 0.42) / (4.2 - 0.42)
    rs = R + (0.33 * k - R) * t + 0.008 * k * np.sin(math.pi * t)
    prof = [(0.0, zs[0])] + list(zip(rs, zs)) + [(0.0, zs[-1])]
    # first and last entries are on the axis for caps (rfn leaves r = 0 alone below)
    P.lathe(prof, 'column', seg=nflutes * 8, rfn=lambda T, Z, Rr, *a: np.where(Rr < 1e-6, Rr, flutes(nflutes, 0.022 * k, 0.55, 4.05, twist=twist)(T, Z, Rr)))
    # astragal and necking
    P.lathe([(0.0, 4.19), (0.345 * k, 4.19), (0.36 * k, 4.215), (0.36 * k, 4.26), (0.345 * k, 4.285), (0.32 * k, 4.3), (0.0, 4.3)], 'column', seg=64)
    # bell with two rows of leaves
    zb = np.linspace(4.3, 4.88, 70)
    tb = (zb - 4.3) / 0.58
    rb = 0.31 * k + 0.17 * k * tb ** 1.45 + 0.012 * k * np.sin(tb * math.pi)
    prof = [(0.0, zb[0])] + list(zip(rb, zb)) + [(0.0, zb[-1])]
    lf = leaves([(8, 4.30, 4.62, 0.0), (8, 4.46, 4.80, math.pi / 8)])
    P.lathe(prof, 'column', seg=128, rfn=lambda T, Z, Rr, *a: np.where(Rr < 1e-6, Rr, lf(T, Z, Rr)))
    # corner volutes: two scrolls at each corner of the abacus
    for q in range(4):
        th = math.pi / 4 + q * math.pi / 2
        er = np.array([math.cos(th), math.sin(th), 0])
        et = np.array([-math.sin(th), math.cos(th), 0])
        for s in (-1, 1):
            c0 = er * 0.46 * k + et * s * 0.1 * k + np.array([0, 0, 4.72])
            pts = []
            for i in range(60):
                u = i / 59
                ang = -math.pi / 2 + u * 1.7 * 2 * math.pi
                rho = 0.115 * k * (1 - 0.85 * u)
                pts.append(c0 + er * (rho * math.cos(ang) + 0.05 * k) + np.array([0, 0, 1]) * (rho * math.sin(ang)) + et * s * 0.02 * k * u)
            P.tube(pts, 0.019 * k, 'column', seg=8, scale=1 - 0.55 * np.linspace(0, 1, 60))
    # abacus
    P.box(-0.52 * k * 1.0, -0.52 * k * 1.0, 4.88, 0.52 * k * 1.0, 0.52 * k * 1.0, 4.97, 'column', bevel=0.012)
    P.box(-0.55 * k, -0.55 * k, 4.97, 0.55 * k, 0.55 * k, 5.0, 'column', bevel=0.008)
    # gold rosette on each abacus face
    for q in range(4):
        th = q * math.pi / 2
        P.push(move=(0, 0, 0), rz=th)
        P.push(rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]) @ np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]]) if False else np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]]), move=(0.52 * k, 0, 4.925))
        P.lathe([(0.0, 0.0), (0.04, 0.0), (0.045, 0.006), (0.035, 0.014), (0.0, 0.02)], 'gold', seg=12)
        P.pop()
        P.pop()
    P.hull([(math.cos(a) * 0.52 * k, math.sin(a) * 0.52 * k, z) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0, 5.0)])


@piece('SM_WM_Column_Corinthian_5m', 'columns')
def column_corinthian(P):
    corinthian(P)


@piece('SM_WM_Column_Spiral_5m', 'columns')
def column_spiral(P):
    corinthian(P, R=0.3, twist=2.6, nflutes=16)


@piece('SM_WM_Pilaster_5m', 'columns')
def pilaster(P):
    """A flat fluted column against a wall: 1 m wide, 0.3 m deep, back at y = 0, face towards -y. Base, shaft, leaf capital."""
    w = 1.0
    us = samples(-w / 2, w / 2, 0.01, points=[-0.33, -0.165, 0.0, 0.165, 0.33], fine_w=0.02)
    vs_ = samples(0, 5.0, 0.04, fine=[(0, 0.6, 0.015), (4.1, 5.0, 0.012)])

    def h(U, V):
        base = np.interp(V, [0, 0.12, 0.16, 0.30, 0.34, 0.40, 0.42, 4.15, 4.20, 4.32, 4.34, 5.0], [0.07, 0.07, 0.085, 0.085, 0.07, 0.05, 0.0, 0.0, 0.025, 0.025, 0.0, 0.0])
        # shaft flutes between 0.5 and 4.1 (5 flutes)
        ph = ((U + w / 2 - 0.1) / 0.16) % 1.0
        inside = (U > -w / 2 + 0.1 - 1e-9) & (U < w / 2 - 0.1 + 1e-9)
        fl = np.where(inside, np.sin(np.pi * np.clip((ph - 0.07) / 0.86, 0, 1)) ** 0.7 * (ph > 0.07) * (ph < 0.93), 0)
        fade = smooth(0.5, 0.65, V) * (1 - smooth(3.95, 4.1, V))
        shaft = 0.2 * (V > 0.42) * (V < 4.2)
        cap = np.zeros_like(U)
        capz = (V >= 4.32) & (V <= 4.95)
        tz = np.clip((V - 4.34) / 0.6, 0, 1)
        fan = 0.07 * np.abs(np.sin((U + 0.5) * math.pi * 3.0)) ** 0.8 * np.sin(tz * 3.0) * capz
        cap = fan + 0.0
        top = (V > 4.88) * 0.08
        return base + shaft * 0 + (-0.016 * fl * fade) + cap + top + (V > 0.42) * (V < 4.2) * 0.02

    sheet(P, us, vs_, lambda U, V: np.stack([U, -h(U, V), V], -1), back=lambda U, V: np.stack([U, 0 * U, V], -1), mat='column')
    P.hull_box(-0.5, -0.2, 0, 0.5, 0.0, 5.0)


# ------------------------------------------------------------------ entablature and pediment
ENT = [(0.0, 0.0), (0.17, 0.0), (0.172, 0.022), (0.36, 0.022), (0.362, 0.045), (0.52, 0.045), (0.54, 0.07), (0.56, 0.05), (0.57, 0.0),
       (1.06, 0.0), (1.08, 0.04), (1.14, 0.06), (1.16, 0.09), (1.22, 0.1), (1.30, 0.26), (1.34, 0.30), (1.42, 0.31), (1.46, 0.35),
       (1.52, 0.36), (1.58, 0.34), (1.62, 0.30), (1.66, 0.30)]
ENV = np.array([p[0] for p in ENT])
ENH = np.array([p[1] for p in ENT])
ENT_H = 1.66


@piece('SM_WM_Entablature_4m', 'columns')
def entablature(P):
    """Architrave, carved frieze and dentilled cornice, 4 m long, 1.66 m tall, 1 m deep (front face towards -y, pivot at the foot, middle).
    Sits on columns whose tops are at z = 5; put it at z = 5."""
    hm = scroll_panel(380, 46, seed=21)
    us = samples(-2, 2, 0.02, points=[-2, 2])
    vs_ = samples(0, ENT_H, 0.03, fine=[(0.5, 1.2, 0.01)])

    def h(U, V):
        base = np.interp(V, ENV, ENH)
        band = smooth(1.08, 1.12, V) * (1 - smooth(1.16, 1.2, V))
        ph = (U / 0.1) % 1.0
        den = 0.03 * band * smooth(0.12, 0.2, ph) * (1 - smooth(0.62, 0.7, ph))
        mod = smooth(1.34, 1.38, V) * (1 - smooth(1.44, 1.48, V)) * 0.04 * smooth(0.18, 0.28, (U / 0.34) % 1.0) * (1 - smooth(0.62, 0.72, (U / 0.34) % 1.0))
        fr = smooth(0.585, 0.6, V) * (1 - smooth(1.03, 1.045, V))
        rel = hm_at(hm, np.clip(U + 1.9, 0, 1e3), np.clip(V - 0.6, 0, 1e3), 0.03) * fr
        return base + den + mod + rel

    sheet(P, us, vs_, lambda U, V: np.stack([U, -0.5 - h(U, V), V], -1), back=lambda U, V: np.stack([U, 0.5 + 0 * U, V], -1), mat='trim')
    P.box(-1.998, -0.5 - 0.06 - 0.008, 1.16, 1.998, -0.5 - 0.06 + 0.012, 1.2, 'gold')
    P.hull_box(-2, -0.9, 0, 2, 0.5, 1.7)


def _nosed_alias():
    return None


@piece('SM_WM_Pediment_8m', 'columns')
def pediment_8(P):
    """Triangular pediment, 8 m wide, 1.9 m high, 0.9 m deep. Gold sunburst in the tympanum. Rests on a 4+4 m run of entablature at z = 6.66."""
    pediment(P, 8.0, 1.9)


@piece('SM_WM_Pediment_12m', 'columns')
def pediment_12(P):
    """The same, 12 m wide, 2.7 m high, for a six-column front (three 4 m entablature pieces)."""
    pediment(P, 12.0, 2.7)


def pediment(P, Wd, Hp):
    corners = [(-Wd / 2, 0.0), (0.0, Hp), (Wd / 2, 0.0)]

    def inside(U, V):
        d = []
        for (ax, az), (bx, bz) in zip(corners, corners[1:] + corners[:1]):
            ex, ez = bx - ax, bz - az
            L = math.hypot(ex, ez)
            nx, nz = -ez / L, ex / L          # outward normal (the corners run clockwise)
            d.append((U - ax) * nx + (V - az) * nz)
        return -np.maximum(np.maximum(d[0], d[1]), d[2])    # >0 inside

    cx, cz = 0.0, 0.25
    def relief(U, V):
        dx, dz = U - cx, V - cz
        r = np.hypot(dx, dz)
        th = np.arctan2(dz, dx)
        tri = np.abs(((th * 14 / math.pi) % 1.0) - 0.5) * 2         # 14 rays over the half circle
        ray = np.clip(1 - tri * 1.5, 0, 1)
        long = ((np.floor(th * 14 / math.pi) % 2) == 0)
        reach = np.where(long, 1.6, 1.15)
        rr = smooth(0.3, 0.42, r) * (1 - smooth(reach - 0.12, reach, r))
        return 0.055 * ray ** 0.8 * rr

    us = samples(-Wd / 2, Wd / 2, 0.06, fine=[(-1.9, 1.9, 0.016)], points=[0.0])
    vs_ = samples(0, Hp, 0.06, fine=[(0, 1.9, 0.016)])
    face = lambda U, V: np.stack([U, -0.30 - 0.0 * U + (-0.13 * smooth(0.12, 0.2, inside(U, V))) * 0 - relief(U, V) * smooth(0.0, 0.3, inside(U, V)), V], -1)
    sheet(P, us, vs_, face, back=lambda U, V: np.stack([U, 0.35 + 0 * U, V], -1), sdf=lambda U, V: inside(U, V), mat='wall', snap_iter=3)
    # raking cornice round both slopes
    prof = [(-0.42, -0.02), (-0.42, 0.14), (-0.3, 0.14), (-0.3, 0.2), (-0.16, 0.2), (-0.16, 0.26), (-0.02, 0.30), (0.04, 0.36), (0.12, 0.38),
            (0.2, 0.34), (0.22, 0.27), (0.2, 0.0)]
    n = 40
    for (ax, az), (bx, bz) in ((corners[0], corners[1]), (corners[1], corners[2])):
        dxs, dzs = bx - ax, bz - az
        path = [(ax - dxs * 0.04 + dxs * 1.08 * i / n, -0.34, az - dzs * 0.04 + dzs * 1.08 * i / n) for i in range(n + 1)]
        P.sweep(prof, path, 'trim', up=(0, -1, 0))
    # gold disc and ring at the centre of the sunburst
    P.push(rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]), move=(cx, -0.31, cz))
    P.lathe([(0.0, 0.0), (0.27, 0.0), (0.29, 0.012), (0.27, 0.05), (0.2, 0.075), (0.0, 0.085)], 'gold', seg=40)
    P.pop()
    P.hull([(-Wd / 2, -0.4, 0), (Wd / 2, -0.4, 0), (-Wd / 2, 0.4, 0), (Wd / 2, 0.4, 0), (0, -0.4, Hp), (0, 0.4, Hp)])


# ------------------------------------------------------------------ balustrade
def baluster(P, x, y, z0, height=0.64, r=0.07):
    k = height / 0.6
    pr = [(0.0, 0), (0.075, 0), (0.075, 0.03), (0.055, 0.05), (0.05, 0.09), (0.075, 0.16), (0.095, 0.24), (0.08, 0.34),
          (0.045, 0.42), (0.04, 0.5), (0.06, 0.55), (0.06, 0.6), (0.0, 0.6)]
    P.lathe([(a * (r / 0.075) * 0.9 if a else 0, z * k + z0) for a, z in pr], 'trim', seg=20, cx=x, cy=y)


def balustrade(P, length=4.0, y=0.0, z0=0.0, post_ends=True):
    hw = length / 2
    P.box(-hw, y - 0.17, z0, hw, y + 0.17, z0 + 0.18, 'wall', bevel=0.02)
    P.box(-hw, y - 0.2, z0 + 0.82, hw, y + 0.2, z0 + 1.0, 'trim', bevel=0.04, segs=3)
    n = int(round(length / 0.22))
    for i in range(n):
        baluster(P, -hw + (i + 0.5) * length / n, y, z0 + 0.18)
    if post_ends:
        for sx in (-1, 1):
            P.box(sx * hw - 0.17, y - 0.17, z0 + 0.18, sx * hw + 0.17, y + 0.17, z0 + 0.82, 'wall', bevel=0.012)


@piece('SM_WM_Balustrade_4m', 'roof')
def balustrade_4m(P):
    balustrade(P, 4.0)
    P.hull_box(-2, -0.2, 0, 2, 0.2, 1.0)


@piece('SM_WM_Parapet_Roof_4m', 'roof')
def roof_edge(P):
    """4 x 4 m flat roof slab (top at z = 0) with a balustrade along the front edge (-y)."""
    P.box(-2, -2, -0.55, 2, 2, 0, 'wall', bevel=0.01)
    P.box(-2, -2.14, -0.2, 2, -2, 0, 'trim', bevel=0.02)
    balustrade(P, 4.0, y=-1.85, z0=0.0, post_ends=True)
    P.hull_box(-2, -2, -0.55, 2, 2, 0)
    P.hull_box(-2, -2.0, 0, 2, -1.7, 1.0)


@piece('SM_WM_Roof_Slab_4x4', 'roof')
def roof_slab(P):
    P.box(-2, -2, -0.55, 2, 2, 0, 'wall', bevel=0.01)
    # a shallow raised coffer panel
    P.box(-1.8, -1.8, 0, 1.8, 1.8, 0.04, 'trim', bevel=0.012)
    P.hull_box(-2, -2, -0.55, 2, 2, 0.04)


# ------------------------------------------------------------------ stairs
def step_solid(P, w, steps, rise, tread, x0=None, mat='wall', nose=0.04, y0=0.0, bottom=0.0):
    """A flight of `steps` solid steps along +y, width w centred on x = 0, first riser at y = y0. Rounded nosings."""
    prof = [(y0, bottom)]
    for i in range(steps):
        yf = y0 + i * tread
        z = (i + 1) * rise
        prof.append((yf, z - 0.035 if i else 0))
        prof.append((yf, z - 0.035))
        for a in np.linspace(math.pi, math.pi / 2, 5)[1:]:
            prof.append((yf + 0.035 + 0.035 * math.cos(a), z - 0.035 + 0.035 * math.sin(a)))
        prof.append((yf + tread, z))
    prof.append((y0 + steps * tread, bottom))
    clean = [prof[0]]
    for p in prof[1:]:
        if abs(p[0] - clean[-1][0]) > 1e-6 or abs(p[1] - clean[-1][1]) > 1e-6:
            clean.append(p)
    P.sweep(clean, [(x, 0, 0) for x in np.linspace(-w / 2, w / 2, int(math.ceil(w / 0.4)) + 1)], mat, up=(0, 0, 1))


def newel(P, x, y, z, h=1.25):
    P.box(x - 0.22, y - 0.22, z, x + 0.22, y + 0.22, z + 0.16, 'wall', bevel=0.02)
    P.lathe([(0.0, z + 0.16), (0.17, z + 0.16), (0.17, z + 0.22), (0.13, z + 0.3), (0.14, z + h - 0.35), (0.2, z + h - 0.28), (0.2, z + h - 0.2), (0.14, z + h - 0.16),
             (0.0, z + h - 0.16)], 'trim', seg=28, cx=x, cy=y)
    P.lathe([(0.0, z + h - 0.16), (0.12, z + h - 0.16), (0.14, z + h - 0.08), (0.1, z + h), (0.0, z + h + 0.02)], 'gold', seg=20, cx=x, cy=y)


RAIL = [(-0.085, -0.045), (-0.085, 0.03), (-0.055, 0.075), (0.055, 0.075), (0.085, 0.03), (0.085, -0.045)]


def flight_with_cheeks(P, w, steps, rise, tread, cheek=0.34, y0=0.0, rail_h=1.0, rails=True):
    step_solid(P, w, steps, rise, tread, y0=y0)
    L = steps * tread
    for sx in (-1, 1):
        xc = sx * (w / 2 + cheek / 2)
        # side stringer with a sloping plinth, balusters on every second step, a hand rail on top and a newel with a gold ball at the foot
        zt = steps * rise
        P.sweep([(y0 - 0.6, 0.0), (y0 - 0.6, 0.22), (y0, 0.22), (y0 + L, zt + 0.22), (y0 + L, 0.0)], [(xc - cheek / 2, 0, 0), (xc + cheek / 2, 0, 0)], 'wall', up=(0, 0, 1))
        P.sweep([(y0 - 0.62, 0.2), (y0 - 0.62, 0.27), (y0, 0.27), (y0 + L, zt + 0.27), (y0 + L, zt + 0.2), (y0, 0.2)], [(xc - cheek / 2 - 0.04, 0, 0), (xc + cheek / 2 + 0.04, 0, 0)], 'trim', up=(0, 0, 1))
        for i in range(0, steps):
            yb = y0 + (i + 0.5) * tread
            baluster(P, xc, yb, 0.27 + (i + 0.5) * rise, height=rail_h - 0.27 - 0.1, r=0.07)
        for yb in np.linspace(y0 - 0.5, y0 - 0.1, 2):
            baluster(P, xc, yb, 0.27, height=rail_h - 0.27 - 0.1, r=0.07)
        rail_path = [(xc, y0 - 0.6, rail_h), (xc, y0, rail_h), (xc, y0 + L, zt + rail_h)]
        P.sweep(RAIL, rail_path, 'trim', up=(0, 0, 1))
        newel(P, xc, y0 - 0.6, 0.0, rail_h + 0.35)
        newel(P, xc, y0 + L, zt, rail_h + 0.35)


@piece('SM_WM_Stairs_Grand_8m_Rise2_5m', 'stairs')
def stairs_grand_8(P):
    """8 m wide grand flight, 15 steps, rise 2.5 m, run 4.5 m. Starts at y = 0 and climbs towards +y."""
    flight_with_cheeks(P, 7.2, 15, 2.5 / 15, 0.3)
    P.hull([(-3.6, 0, 0), (3.6, 0, 0), (-3.6, 4.5, 2.5), (3.6, 4.5, 2.5), (-3.6, 4.5, 0), (3.6, 4.5, 0)])


@piece('SM_WM_Stairs_4m_Rise2_5m', 'stairs')
def stairs_4(P):
    flight_with_cheeks(P, 3.3, 15, 2.5 / 15, 0.3)
    P.hull([(-1.65, 0, 0), (1.65, 0, 0), (-1.65, 4.5, 2.5), (1.65, 4.5, 2.5), (-1.65, 4.5, 0), (1.65, 4.5, 0)])


@piece('SM_WM_Stairs_4m_Rise5m', 'stairs')
def stairs_4_tall(P):
    """A full storey in one flight: 30 steps, 5 m rise, 9 m run."""
    flight_with_cheeks(P, 3.3, 30, 5.0 / 30, 0.3)
    P.hull([(-1.65, 0, 0), (1.65, 0, 0), (-1.65, 9, 5), (1.65, 9, 5), (-1.65, 9, 0), (1.65, 9, 0)])


@piece('SM_WM_Stairs_Switchback_Grand', 'stairs')
def stairs_switchback(P):
    """Two flights turning round a landing: 8.6 m wide, 8.0 m deep, 5 m rise (a full storey). Enter at y = 0 on the left (-x) flight,
    land at z = 2.5, return on the right (+x) flight. The upper floor edge is at y = 0, z = 5."""
    fw = 3.6
    # left flight climbs +y
    with P.at(move=(-2.2, 0, 0)):
        flight_with_cheeks(P, fw, 15, 2.5 / 15, 0.3, cheek=0.3)
    # landing
    P.box(-4.3, 4.5, 0, 4.3, 8.0, 2.5, 'wall', bevel=0.012)
    P.box(-4.35, 4.45, 2.44, 4.35, 8.05, 2.56, 'trim', bevel=0.02)
    with P.at(move=(0, 8.0 - 0.2, 2.56), rz=math.pi):
        balustrade(P, 8.6, y=0.0, z0=0.0)
    for sx in (-1, 1):
        with P.at(move=(sx * 4.1, 6.4, 2.56), rz=math.pi / 2 * sx):
            balustrade(P, 3.2, y=0.0, z0=0.0)
    # right flight descends +y -> climbs -y: mirrored in y about the landing, so built from y=8 going to -y
    with P.at(move=(2.2, 8.0, 2.5), rz=math.pi):
        # steps rise towards the +local y which is -world y; local z starts at 0 (z=2.5 world)
        flight_with_cheeks(P, fw, 15, 2.5 / 15, 0.3, cheek=0.3, y0=0.0)
    # wall of balustrade on the outer sides and landing rim
    P.hull([(-4.3, 0, 0), (-0.4, 0, 0), (-0.4, 4.5, 2.5), (-4.3, 4.5, 2.5), (-4.3, 4.5, 0), (-0.4, 4.5, 0)])
    P.hull([(4.3, 0, 5), (0.4, 0, 5), (0.4, 3.5, 2.5), (4.3, 3.5, 2.5), (4.3, 8, 2.5), (0.4, 8, 2.5), (4.3, 3.5, 0), (4.3, 8, 0)])
    P.hull_box(-4.3, 4.5, 0, 4.3, 8.0, 2.5)


def wedge_step(P, r0, r1, a0, a1, z, thick, mat='wall', seg=3):
    P.lathe([(r0, z - thick), (r1, z - thick), (r1, z), (r0, z)], mat, seg=seg, theta0=a0, theta1=a1, loop=True)


@piece('SM_WM_Stairs_Spiral_5m', 'stairs')
def stairs_spiral(P):
    """Spiral stair round a marble newel: outer radius 2.2 m, 30 steps, one full turn, 5 m rise. Starts at angle 0 (+x), turns anticlockwise."""
    n = 30
    r0, r1 = 0.42, 2.2
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = 2 * math.pi * (i + 1.05) / n
        z = (i + 1) * 5.0 / n
        wedge_step(P, r0, r1, a0, a1, z, 0.26, seg=4)
        # rounded nosing line in gold on the leading edge
    P.lathe([(0.0, 0), (0.55, 0), (0.55, 0.3), (0.45, 0.35), (0.4, 0.5), (0.4, 4.4), (0.5, 4.5), (0.5, 4.8), (0.0, 4.8)], 'column', seg=48)
    # outer balustrade: helix rail and balusters
    pts = []
    for i in range(n * 6 + 1):
        a = 2 * math.pi * i / (n * 6)
        pts.append((2.1 * math.cos(a), 2.1 * math.sin(a), 5.0 * i / (n * 6) + 0.05 + 0.95 + 5.0 / n * 0.0))
    P.tube(pts, 0.05, 'trim', seg=10)
    for i in range(n * 2):
        a = 2 * math.pi * (i + 0.5) / (n * 2)
        zb = 5.0 * (i + 0.5) / (n * 2) + 0.05
        baluster(P, 2.1 * math.cos(a), 2.1 * math.sin(a), zb, height=0.9, r=0.06)
    P.tube([(2.1 * math.cos(2 * math.pi * i / 120), 2.1 * math.sin(2 * math.pi * i / 120), 5.0 * i / 120 + 0.05) for i in range(121)], 0.04, 'trim', seg=8)
    for i in range(n):
        a0 = 2 * math.pi * i / n
        a1 = 2 * math.pi * (i + 1.05) / n
        z = (i + 1) * 5.0 / n
        P.hull([(r * math.cos(a), r * math.sin(a), zz) for r in (r0, r1) for a in (a0, a1) for zz in (z - 0.26, z)])


@piece('SM_WM_Stairs_Curved_Sweep_Rise2_5m', 'stairs')
def stairs_curved(P):
    """A quarter-circle sweeping flight: inner radius 1.2 m, outer 5.2 m, 15 steps over 90 degrees, 2.5 m rise. Starts on +x axis, turns anticlockwise."""
    n = 15
    r0, r1 = 1.2, 5.2
    for i in range(n):
        a0 = math.pi / 2 * i / n
        a1 = math.pi / 2 * (i + 1) / n
        z = (i + 1) * 2.5 / n
        P.lathe([(r0, 0.0), (r1, 0.0), (r1, z), (r0, z)], 'wall', seg=6, theta0=a0, theta1=a1, loop=True)
    # outer curved cheek wall with coping
    pts = []
    for i in range(61):
        a = math.pi / 2 * i / 60
        pts.append((r1 + 0.15) * np.array([math.cos(a), math.sin(a), 0]) + np.array([0, 0, 2.5 * i / 60 + 0.95]))
    P.sweep([(-0.18, -0.95), (-0.18, 0.0), (-0.24, 0.0), (-0.24, 0.08), (0.18, 0.08), (0.18, -0.95)][::-1], [tuple(p) for p in pts], 'wall', up=(0, 0, 1))
    P.tube([tuple(p + np.array([0, 0, 0.1])) for p in [(r0 - 0.1) * np.array([math.cos(math.pi / 2 * i / 60), math.sin(math.pi / 2 * i / 60), 0]) + np.array([0, 0, 2.5 * i / 60 + 0.95]) for i in range(61)]], 0.045, 'trim', seg=8)
    for i in range(n):
        a1 = math.pi / 2 * (i + 1) / n
        a0 = math.pi / 2 * i / n
        z = (i + 1) * 2.5 / n
        P.hull([(r * math.cos(a), r * math.sin(a), zz) for r in (r0, r1) for a in (a0, a1) for zz in (0, z)])


# ------------------------------------------------------------------ domes
def drum_ring(P, R, Hd, nwin=8, seed=3):
    rng = random.Random(seed)
    circ = 2 * math.pi * R
    pitch = circ / nwin
    vb = course_bounds()
    # courses: ring joints. Reuse the ashlar jointing on a circular u axis
    nb = max(6, int(circ / 1.3))
    joints = []
    for i in range(len(vb) - 1):
        off = (i % 2) * 0.5
        xs = [(k + off) * circ / nb - circ / 2 for k in range(nb + 1)]
        xs = [x for x in xs if -circ / 2 - 1e-9 <= x <= circ / 2 + 1e-9]
        joints.append(xs)
    gf = groove_field(joints, vb, circ / 2, rng)
    win = dict(cx=0.0, w=1.3, vb=1.2, vs=3.1)
    sdw = sdf_arch(0.0, win['w'], win['vb'], win['vs'])

    def sd(U, V):
        up = ((U + pitch / 2) % pitch) - pitch / 2
        return sdw(up, V)

    def fh(U, V):
        g, off = gf(U, V)
        up = ((U + pitch / 2) % pitch) - pitch / 2
        # fluted pilasters midway between windows
        up2 = ((U) % pitch) - pitch / 2           # distance from window centre folded so pilaster centre at +-pitch/2
        dpil = np.abs(np.abs(up) - pitch / 2)
        pil = (1 - smooth(0.26, 0.31, dpil)) * smooth(0.55, 0.62, V) * (1 - smooth(4.4, 4.46, V))
        fl = np.where(dpil < 0.22, np.sin(np.pi * ((dpil / 0.22 * 2.5) % 1.0)) ** 0.7, 0) * pil * 0.012 * smooth(0.8, 0.95, V) * (1 - smooth(4.1, 4.25, V))
        return profile_h(V) + (g + off) * (1 - pil) + 0.1 * pil - fl

    def fpos(U, V):
        th = U / R
        r = R + fh(U, V)
        return np.stack([r * np.cos(th), r * np.sin(th), V], -1)

    def bpos(U, V):
        th = U / R
        r = R - 0.6 - 0.0 * U
        return np.stack([r * np.cos(th), r * np.sin(th), V], -1)

    us = samples(-circ / 2, circ / 2, 0.045, points=[])
    us = us[:-1]
    vs_ = samples(0, H, 0.05, fine=[(0, 0.6, 0.012), (4.4, 5, 0.012), (1.0, 4.5, 0.02)], points=list(vb[1:-1]))
    sheet(P, us, vs_, fpos, back=bpos, sdf=sd, mat='wall', wrap=True)
    for k in range(nwin):
        th = 2 * math.pi * (k * pitch) / circ
        with P.at(move=(R * math.cos(th), R * math.sin(th), 0), rz=th + math.pi / 2):
            frame_opening(P, 0.0, win['w'], win['vb'], win['vs'], 0.0, -1)
            keystone_block(P, 0.0, win['vs'] + win['w'] / 2 + 0.26, 0.0, -1, w=0.3, h=0.42)
            # glass
            gsd = sdf_arch(0.0, win['w'] - 0.04, win['vb'] + 0.02, win['vs'])
            ug = samples(-0.65, 0.65, 0.05)
            vg = samples(win['vb'], win['vs'] + 0.65, 0.05)
            sheet(P, ug, vg, lambda U, V: np.stack([U, 0.28 + 0 * U, V], -1), back=lambda U, V: np.stack([U, 0.32 + 0 * U, V], -1), sdf=lambda U, V: -gsd(U, V), mat='glass')
            P.box(-0.016, 0.26, win['vb'], 0.016, 0.34, win['vs'] + 0.62, 'gold')
    P.hull([(R * math.cos(a), R * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 25)[:-1] for z in (0, H)])


@piece('SM_WM_Dome_Drum_8m', 'domes')
def dome_drum(P):
    drum_ring(P, 4.0, 5.0)


@piece('SM_WM_Dome_Drum_12m', 'domes')
def dome_drum_12(P):
    drum_ring(P, 6.0, 5.0, nwin=12)


def dome_cap(P, R, rib_n=16):
    Hd = 1.08 * R
    Ri, Hi = R - 0.6, Hd - 0.5
    phis = np.linspace(0, math.pi / 2, 70)
    # slightly pointed profile: raise the crown a little
    outer = [(R * math.cos(p), Hd * math.sin(p) ** 0.82 + 0.05 * R * math.sin(p) ** 8, 0) for p in phis]
    inner = [(Ri * math.cos(p), Hi * math.sin(p), 1) for p in phis[::-1]]
    prof = [(r, z, t) for r, z, t in outer] + [(r, z, t) for r, z, t in inner[1:]]
    # ribs on the outer shell, flowing to a wide base
    def rfn(T, Z, Rr, TG):
        pitch = 2 * math.pi / rib_n
        dth = np.abs(((T + pitch / 2) % pitch) - pitch / 2)
        d = dth * np.maximum(Rr, 0.1)
        bump = 0.09 * (1 - smooth(0.035, 0.14, d)) + 0.0
        return np.where(TG < 0.5, Rr + bump * np.clip(Rr / R, 0.15, 1), Rr)
    P.lathe(prof, 'wall', seg=rib_n * 6, rfn=rfn, loop=True)
    # gold ribs along every meridian
    for k in range(rib_n):
        th = 2 * math.pi * k / rib_n
        path = []
        for p in phis[:-2]:
            rr = R * math.cos(p) + 0.09
            path.append((rr * math.cos(th), rr * math.sin(th), Hd * math.sin(p) ** 0.82 + 0.05 * R * math.sin(p) ** 8 + 0.02))
        P.tube(path, 0.022, 'gold', seg=8)
    # gold collar ring
    P.lathe([(R - 0.02, 0.04), (R + 0.1, 0.04), (R + 0.1, 0.16), (R - 0.02, 0.16)], 'gold', seg=96, loop=True)
    P.hull([(R * math.cos(a) * math.cos(p), R * math.sin(a) * math.cos(p), Hd * math.sin(p) ** 0.82) for a in np.linspace(0, 2 * math.pi, 17)[:-1] for p in (0, 0.5, 1.0, 1.4, math.pi / 2)])


@piece('SM_WM_Dome_Cap_8m', 'domes')
def dome_cap_8(P):
    dome_cap(P, 4.0)


@piece('SM_WM_Dome_Cap_12m', 'domes')
def dome_cap_12(P):
    dome_cap(P, 6.0, rib_n=24)


@piece('SM_WM_Dome_Lantern', 'domes')
def dome_lantern(P):
    """Open lantern on top of a dome: base, eight columns, a small gilded dome, a spire and a gold sun finial. 1.4 m radius."""
    P.lathe([(0.0, 0.0), (1.4, 0.0), (1.4, 0.22), (1.25, 0.3), (1.1, 0.34), (0.0, 0.34)], 'wall', seg=48)
    for i in range(8):
        a = 2 * math.pi * i / 8
        x, y = 1.05 * math.cos(a), 1.05 * math.sin(a)
        P.lathe([(0.0, 0.34), (0.13, 0.34), (0.13, 0.4), (0.1, 0.44), (0.088, 0.5), (0.078, 1.5), (0.1, 1.6), (0.12, 1.66), (0.12, 1.74), (0.0, 1.74)], 'column', seg=18, cx=x, cy=y)
    P.lathe([(0.0, 1.74), (1.3, 1.74), (1.3, 1.9), (1.2, 1.98), (1.0, 2.04), (0.0, 2.04)], 'trim', seg=48)
    P.lathe([(0.0, 2.0), (1.0, 2.0), (1.05, 2.08), (1.0, 2.2), (0.92, 2.34), (0.74, 2.58), (0.5, 2.8), (0.26, 2.96), (0.1, 3.04), (0.0, 3.06)], 'gold', seg=48)
    P.lathe([(0.0, 3.0), (0.14, 3.0), (0.11, 3.08), (0.05, 3.5), (0.0, 3.8)], 'gold', seg=16)
    P.lathe([(0.0, 3.55), (0.22, 3.55), (0.22, 3.6), (0.0, 3.6)], 'gold', seg=24)
    for k in range(12):
        a = 2 * math.pi * k / 12
        P.tube([(0.16 * math.cos(a), 0.16 * math.sin(a), 3.58), (0.42 * math.cos(a), 0.42 * math.sin(a), 3.58)], 0.012, 'gold', seg=6)
    P.hull([(1.4 * math.cos(a), 1.4 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 9)[:-1] for z in (0, 2.0)] + [(0, 0, 3.8)])


# ------------------------------------------------------------------ towers (square)
def tower_shaft(P, kind='plain'):
    """Square tower, 4 x 4 m outside, 5 m a storey, hollow, no floor. Walls 0.6 m thick. kind: plain, door, windows, belfry."""
    holes = {'plain': (None, None), 'door': (HOLE_DOOR, None), 'windows': (dict(cx=0.0, w=1.0, vb=1.3, vs=3.0), None),
             'belfry': (dict(cx=0.0, w=1.8, vb=0.9, vs=3.1), None)}
    h, _ = holes[kind]
    # south and north faces are 4 m wide; east and west faces 2.8 m wide between them
    for i, (rz, move, width) in enumerate([(0, (0, -1.7, 0), 4.0), (math.pi, (0, 1.7, 0), 4.0), (math.pi / 2, (1.7, 0, 0), 2.8), (-math.pi / 2, (-1.7, 0, 0), 2.8)]):
        hh = h if (i == 0 or kind in ('windows', 'belfry')) else None
        if kind == 'door' and i > 0:
            hh = None
        if kind == 'windows' and i >= 2:
            hh = dict(cx=0.0, w=1.0, vb=1.3, vs=3.0)
        with P.at(move=move, rz=rz):
            ashlar_wall(P, width=width, hole=hh, seed=30 + i, glass=(kind == 'windows' and hh is not None), res_fine=0.06, dent=False)
    # corner blocks for the plinth and the cornice
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.box(min(sx * 2.0, sx * 2.07), min(sy * 2.0, sy * 2.07), 0.0, max(sx * 2.0, sx * 2.07), max(sy * 2.0, sy * 2.07), 0.3, 'wall', bevel=0.012)
            P.box(sx * 2.0 - (0.0 if sx > 0 else 0.15), sy * 2.0 - (0.0 if sy > 0 else 0.15), 4.55, sx * 2.0 + (0.15 if sx > 0 else 0.0), sy * 2.0 + (0.15 if sy > 0 else 0.0), 5.0, 'trim', bevel=0.012)
    P.hull_box(-2, -2, 0, 2, -1.4, 5)
    P.hull_box(-2, 1.4, 0, 2, 2, 5)
    P.hull_box(-2, -1.4, 0, -1.4, 1.4, 5)
    P.hull_box(1.4, -1.4, 0, 2, 1.4, 5)


@piece('SM_WM_Tower_Base_Door_4m', 'towers')
def tower_base(P):
    tower_shaft(P, 'door')


@piece('SM_WM_Tower_Mid_4m', 'towers')
def tower_mid(P):
    tower_shaft(P, 'windows')


@piece('SM_WM_Tower_Belfry_4m', 'towers')
def tower_belfry(P):
    tower_shaft(P, 'belfry')


@piece('SM_WM_Tower_Spire_4m', 'towers')
def tower_spire(P):
    """Top of a square tower: balustraded gallery, then a tall four-sided marble spire with gold hip ribs and a gold finial. 4 x 4 m footprint."""
    P.box(-2.0, -2.0, 0, 2.0, 2.0, 0.35, 'trim', bevel=0.02)
    for s in (-1, 1):
        with P.at(move=(0, s * 1.75, 0.35), rz=0 if s < 0 else math.pi):
            balustrade(P, 4.0, y=0.0, z0=0.0)
        with P.at(move=(s * 1.75, 0, 0.35), rz=math.pi / 2 if s > 0 else -math.pi / 2):
            balustrade(P, 3.3, y=0.0, z0=0.0)
    # spire: square pyramid with a slightly curved profile and tile courses
    zs = np.linspace(0.0, 1.0, 60)
    Hs = 8.5
    prof = [(0.0, 0.35)] + [(2.0 * 1.4142 * (1 - t) ** 1.25 * 0.82 + 0.02, 0.35 + Hs * t) for t in zs]
    prof[1] = (2.0 * 1.4142 * 0.82, 0.35)
    P.lathe([(0.0, 0.35), (2.0 * 1.4142 * 0.8, 0.35)] + prof[2:], 'wall', seg=4, theta0=math.pi / 4)
    # gold hip ribs, finial
    for q in range(4):
        a = math.pi / 4 + q * math.pi / 2
        path = [(2.0 * 1.4142 * 0.8 * (1 - t) ** 1.25 * math.cos(a) * 1.0, 2.0 * 1.4142 * 0.8 * (1 - t) ** 1.25 * math.sin(a), 0.35 + Hs * t + 0.02) for t in np.linspace(0, 0.96, 40)]
        P.tube(path, 0.035, 'gold', seg=8)
    P.lathe([(0.0, 0.35 + Hs * 0.96), (0.12, 0.35 + Hs * 0.96), (0.08, 0.35 + Hs * 0.96 + 0.2), (0.0, 0.35 + Hs * 0.96 + 0.2)], 'gold', seg=12)
    P.lathe([(0.0, 8.85), (0.22, 8.85), (0.26, 8.95), (0.2, 9.05), (0.08, 9.15), (0.0, 9.6)], 'gold', seg=18)
    P.hull([(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0), (0, 0, 9.2)])
