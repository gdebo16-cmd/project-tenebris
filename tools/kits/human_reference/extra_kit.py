# More variety for the house and castle kits.  blender -b -P extra_kit.py -- <export folder> <unused>
import os

_here = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_here, "castle_kit.py")).read().split("BUILDERS = {")[0])


def chimney():
    """Stone stack with clay pots. Pivot at its foot; sink the foot into a roof."""
    p, z, row = [], 0.0, 0
    while z < 3.2:
        parts = (0.55, 0.45) if row % 2 else (0.45, 0.55)
        x = -0.35
        for share in parts:
            block(p, "Stone", (x + 0.35 * share, 0, z + 0.15), (0.7 * share - 0.012, 0.6, 0.29), bevel=0.04, lump=0.012, res=0.08, chips=0.05)
            x += 0.7 * share
        z, row = z + 0.3, row + 1
    block(p, "Stone", (0, 0, z + 0.07), (0.92, 0.82, 0.16), bevel=0.04, lump=0.01, res=0.08, chips=0.05)
    for x in (-0.17, 0.17):
        core(p, 0.11, z + 0.14, z + 0.55, 0.085, "Shingle", 12)
        p[-1].data.transform(Matrix.Translation((x, 0, 0)))
    return p, [box_hull(-0.4, 0.4, -0.35, 0.35, 0, z + 0.15)]


def balcony():
    """Railed balcony for an upper floor wall. Same pivot as a jetty wall."""
    p, front = [], -JET - 1.15
    x = 0.05
    while x < 2.9:
        block(p, "Timber", (x + 0.11, (front - JET) / 2, 0.02), (0.21, JET - front, 0.07), bevel=0.012, lump=0.003, res=0.1, chips=0.02)
        x += 0.225
    for x in (0.12, 1.5, 2.88):
        bracket(p, x, y=-JET - 0.1, reach=0.9, top=-0.03, drop=0.85)
    for z, hh in ((1.0, 0.09), (0.2, 0.07)):
        block(p, "Timber", (1.5, front + 0.06, z), (3.0, 0.11, hh), bevel=0.025, lump=0.004)
        for x in (0.06, 2.94):
            block(p, "Timber", (x, (front - JET) / 2, z), (0.1, JET - front, hh), bevel=0.025, lump=0.004)
    for x in (0.06, 1.5, 2.94):
        block(p, "Timber", (x, front + 0.06, 0.55), (0.12, 0.12, 1.1), bevel=0.035, lump=0.005, chips=0.03)
    x = 0.3
    while x < 2.8:
        block(p, "Timber", (x, front + 0.06, 0.6), (0.07, 0.05, 0.74), bevel=0.02, lump=0.003, res=0.08)
        x += 0.22
    return p, [box_hull(0, 3, front, -JET, -0.05, 0.06), box_hull(0, 3, front, front + 0.12, 0.06, 1.05)]


def awning():
    """Shingled shop canopy on posts, for in front of a ground floor wall."""
    p = []
    pts = [(-1.7, 2.35), (-1.2, 2.52), (-0.7, 2.76), (-0.18, 3.08)]
    shingle_roof(p, pts, 0.0, 3.0, 0.2)
    for x in (0.12, 2.88):
        block(p, "Timber", (x, -1.45, 1.17), (0.15, 0.15, 2.34), bevel=0.04, lump=0.007, wonky=0.01, chips=0.05)
        solid_extrude(p, "Timber", [(-0.18, 2.1), (-0.18, 2.3), (-1.5, 2.32), (-1.5, 2.22)], x - 0.05, x + 0.05)
        block(p, "Stone", (x, -1.45, 0.07), (0.3, 0.3, 0.14), bevel=0.04, lump=0.008)
    block(p, "Timber", (1.5, -1.5, 2.3), (3.1, 0.14, 0.14), bevel=0.035, lump=0.006)
    return p, [box_hull(x - 0.09, x + 0.09, -1.54, -1.36, 0, 2.3) for x in (0.12, 2.88)] + [box_hull(0, 3, -1.7, -0.18, 2.3, 3.1)]


def frame(p):
    for z in (0.11, 2.89):
        beam(p, (0, z), (3, z), 0.22, 0.3)
    for x in (0.09, 2.91):
        beam(p, (x, 0.22), (x, 2.78), 0.18, 0.28)


def jettied(p):
    hulls = moved(wall_hulls(None), dy=-JET)
    shift(p, dy=-JET)
    jetty_trim(p)
    return p, hulls


def wall_cross():
    """Jetty wall with big crossed braces."""
    p = []
    frame(p)
    plaster(p, 0.1, 2.9, 0.2, 2.8)
    beam(p, (1.5, 0.22), (1.5, 2.78), 0.17, 0.27)
    for x0, x1 in ((0.18, 1.42), (1.58, 2.82)):
        beam(p, (x0, 0.22), (x1, 2.78), 0.14, 0.26)
        beam(p, (x0, 2.78), (x1, 0.22), 0.14, 0.24)
    return jettied(p)


def wall_double():
    """Jetty wall with two narrow arched windows."""
    p = []
    frame(p)
    holes = ((0.45, 1.15, 0.95, 1.8), (1.85, 2.55, 0.95, 1.8))
    plaster(p, 0.1, 0.45, 0.2, 2.8)
    plaster(p, 1.15, 1.85, 0.2, 2.8)
    plaster(p, 2.55, 2.9, 0.2, 2.8)
    for hole in holes:
        x0, x1, z0, spring = hole
        cx = (x0 + x1) / 2
        plaster(p, x0, x1, 0.2, z0)
        pts = arch_points(hole)
        mid = len(pts) // 2
        prism(p, "Plaster", pts[:mid + 1] + [(cx, 2.8), (x0, 2.8)], -0.1, 0.1)
        prism(p, "Plaster", pts[mid:] + [(x1, 2.8), (cx, 2.8)], -0.1, 0.1)
        window(p, hole)
        ring_pts = arch_points(hole, 0.05, 6)
        for a, b in zip(ring_pts, ring_pts[1:]):
            beam(p, a, b, 0.1, 0.32)
        for x in (x0 - 0.05, x1 + 0.05):
            beam(p, (x, 0.22), (x, spring), 0.11, 0.3)
        beam(p, (x0 - 0.12, z0 - 0.07), (x1 + 0.12, z0 - 0.07), 0.13, 0.4)
    beam(p, (1.5, 0.22), (1.5, 2.78), 0.14, 0.26)
    return jettied(p)


def shop_sign():
    """Hanging sign on an iron arm. Pivot on the wall face; it sticks out toward -Y."""
    p = []
    block(p, "Iron", (0, -0.6, 0), (0.05, 1.2, 0.05), bevel=0.012, lump=0)
    block(p, "Iron", (0, -0.3, -0.25), (0.035, 0.62, 0.035), bevel=0.008, lump=0, rot=(math.radians(-40), 0, 0))
    for y in (-0.45, -1.0):
        block(p, "Iron", (0, y, -0.14), (0.018, 0.018, 0.24), bevel=0.004, lump=0, res=0.2)
    block(p, "Timber", (0, -0.72, -0.58), (0.07, 0.8, 0.62), bevel=0.03, lump=0.006, wonky=0.006, chips=0.04)
    for z in (-0.35, -0.81):
        block(p, "Iron", (0, -0.72, z), (0.09, 0.82, 0.04), bevel=0.008, lump=0)
    return p, []


def ruined_wall():
    """A broken stretch of curtain wall."""
    p = []
    for row, (z0, z1) in enumerate(courses(0, H)):
        t = z0 / H
        a, b = max(0.0, t - 0.35) * 1.9 + rnd.uniform(0, 0.25), 3.0 - max(0.0, t - 0.55) * 2.4 - rnd.uniform(0, 0.3)
        for out in (-1, 1):
            stretch(p, a, b, out * T / 2, out, z0, z1, row + (out > 0))
        block(p, "Stone", ((a + b) / 2, 0, (z0 + z1) / 2), (max(0.05, b - a - 0.5), T - 0.36, z1 - z0), res=0.2, lump=0.03)
    for i in range(14):  # fallen stones
        x, y = rnd.uniform(0, 3), rnd.choice((-1, 1)) * rnd.uniform(0.7, 1.5)
        block(p, "Stone", (x, y, 0.12), (rnd.uniform(0.25, 0.6), rnd.uniform(0.2, 0.4), rnd.uniform(0.18, 0.3)), bevel=0.06, lump=0.025,
              res=0.08, chips=0.08, rot=(rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), rnd.uniform(0, 3)))
    return p, [box_hull(0, 3, -T / 2, T / 2, 0, 1.4), box_hull(0.8, 2.2, -T / 2, T / 2, 1.4, 2.4)]


def hoard_wall():
    """Wooden fighting gallery with its own roof, instead of battlements. Same pivot as Parapet."""
    p, front = [], -T / 2 - 0.9
    for x in (0.2, 1.1, 1.9, 2.8):
        solid_extrude(p, "Timber", [(-T / 2 + 0.05, -0.1), (front, -0.1), (front, 0.08), (-T / 2 + 0.05, 0.08)], x - 0.08, x + 0.08)
        bracket(p, x, y=-T / 2 + 0.02, reach=0.75, top=-0.1, drop=0.8)
    block(p, "Timber", (1.5, (front + T / 2) / 2, 0.14), (3.0, T / 2 - front, 0.1), res=0.15, lump=0.004)
    x = 0.0
    while x < 2.99:
        w = 0.25
        if not 0.7 < x % 1.5 < 0.95:
            block(p, "Timber", (x + w / 2, front + 0.05, 0.85), (w - 0.012, 0.08, 1.35), bevel=0.012, lump=0.004, wonky=0.006, chips=0.03)
        else:
            block(p, "Timber", (x + w / 2, front + 0.05, 0.55), (w - 0.012, 0.08, 0.7), bevel=0.012, lump=0.004)
        x += w
    for x in (0.08, 1.5, 2.92):
        block(p, "Timber", (x, front + 0.1, 1.15), (0.14, 0.14, 2.0), bevel=0.03, lump=0.006)
        block(p, "Timber", (x, T / 2 - 0.15, 1.35), (0.14, 0.14, 2.4), bevel=0.03, lump=0.006)
    shingle_roof(p, [(front - 0.35, 1.95), (front + 0.25, 2.2), (-0.3, 2.65), (T / 2, 3.1)], 0.0, 3.0, 0.22)
    return p, [box_hull(0, 3, front, T / 2, -0.05, 0.2), box_hull(0, 3, front, front + 0.12, 0.2, 1.5)]


def hoard_tower():
    """Timber gallery and shallow roof for a round tower. Pivot at the top of the drum below."""
    p = []
    for k in range(14):
        q = []
        bracket(q, 0, y=-R + 0.05, reach=0.8, top=0.0, drop=0.85)
        for o in q:
            o.data.transform(Matrix.Rotation(k * math.tau / 14, 4, 'Z'))
        p.extend(q)
    core(p, R + 0.85, 0.0, 0.14, slot="Timber")
    n = 64
    for i in range(n):
        a = i * math.tau / n
        tall = 1.4 if i % 5 else 0.7
        block(p, "Timber", ((R + 0.75) * math.cos(a), (R + 0.75) * math.sin(a), 0.12 + tall / 2), (0.08, math.tau * (R + 0.75) / n - 0.02, tall),
              bevel=0.012, lump=0.004, wonky=0.006, chips=0.025, rot=(0, 0, a))
        if i % 8 == 0:
            block(p, "Timber", ((R + 0.68) * math.cos(a), (R + 0.68) * math.sin(a), 1.2), (0.15, 0.15, 2.2), bevel=0.03, lump=0.006, rot=(0, 0, a))
    roof_parts, _ = cone_roof(R + 1.05, 3.6, 0.35)
    shift(roof_parts, dz=2.15)
    p.extend(roof_parts)
    return p, [disc(R + 0.85, 0, 1.6), disc(R, 2.1, 3.6)]


BUILDERS = {
    "Chimney": chimney, "Balcony": balcony, "Awning": awning, "Jetty_Cross": wall_cross, "Jetty_Double": wall_double,
    "Shop_Sign": shop_sign, "Castle_Wall_Ruined": ruined_wall, "Castle_Hoarding": hoard_wall,
    "Castle_Tower_Round_Hoard": hoard_tower, "Castle_Tower_Round_Spire": lambda: cone_roof(3.5, 12.0, 0.45),
    "Castle_Wall_Lancet": lambda: wall(hole=(1.15, 1.85, 0.5, 2.0), glazed=True),
}
for name, fn in BUILDERS.items():
    build(name, fn)
