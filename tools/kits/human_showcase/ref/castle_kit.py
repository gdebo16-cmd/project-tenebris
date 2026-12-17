# Castle kit: snap-and-stack pieces on the same 3 m grid as the house kit.
#   blender -b -P castle_kit.py -- <export folder> <render folder>
# Walls run along +X from the pivot, 3 m long and 3 m tall, centred on the grid line, outside facing -Y.
# Towers, roofs and bartizans have their pivot at the middle.
import os

_here = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_here, "house_kit.py")).read().split("kit = {name: build")[0])

H, T = 3.0, 1.0  # storey height, curtain wall thickness


def batter(z):
    """How far the foot of a castle wall kicks out."""
    return 0.6 * max(0.0, 1 - z / 2.4) ** 1.8


def ashlar(p, x0, x1, y, out, z0, z1, lean=0.0, tilt=0.0, depth=0.3):
    """One dressed stone. y is the wall face, out is -1 or +1."""
    if x1 - x0 < 0.07:
        return
    block(p, "Stone", ((x0 + x1) / 2, y - out * depth / 2 + out * (lean / 2 + rnd.uniform(-0.012, 0.012)), (z0 + z1) / 2),
          (x1 - x0 - 0.016, depth + lean + rnd.uniform(-0.02, 0.02), z1 - z0 - 0.016),
          bevel=0.04, lump=0.014, res=0.09, wonky=0.01, chips=0.06, rot=(tilt * out, 0, 0))


def courses(z0, z1, h=0.43):
    n = max(1, round((z1 - z0) / h))
    return [(z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n) for i in range(n)]


def stretch(p, a, b, y, out, z0, z1, row, lean=0.0, tilt=0.0):
    """Fill a run of one course with stones of mixed length."""
    x, first = a, row % 2 == 1
    while x < b - 0.01:
        width = rnd.uniform(0.28, 0.45) if first else rnd.uniform(0.5, 0.95)
        first = False
        end = min(b, x + width)
        if b - end < 0.25:
            end = b
        ashlar(p, x, end, y, out, z0, z1, lean, tilt)
        x = end


def wall(width=3.0, height=H, hole=None, base=False, thick=T, glazed=False, dressed=True):
    """A stretch of ashlar wall, optionally with a pointed-arch opening."""
    p = []
    for row, (z0, z1) in enumerate(courses(0, height)):
        spans = [(0.0, width)]
        if hole and z1 > hole[2] + 0.05 and z0 < apex(hole, 0.2) - 0.05:
            cx = (hole[0] + hole[1]) / 2
            half = half_width(hole, max(z0, hole[2])) + 0.14
            spans = [(0.0, cx - half), (cx + half, width)]
        for a, b in spans:
            for out in (-1, 1):
                lean = batter((z0 + z1) / 2) if base and out < 0 else 0.0
                tilt = (batter(z0) - batter(z1)) * 0.5 if base and out < 0 else 0.0
                stretch(p, a, b, out * thick / 2, out, z0, z1, row + (out > 0), lean, tilt)
    cores = [(0, width, 0, height)]
    if hole:
        x0, x1, sill, spring = hole
        if dressed:
            z = sill
            while z < spring - 0.05:
                hh = min(0.43, spring - z)
                for x in (x0 - 0.09, x1 + 0.09):
                    block(p, "Stone", (x, 0, z + hh / 2), (0.22, thick + 0.08, hh - 0.014), bevel=0.035, lump=0.007, res=0.09, chips=0.03)
                z += hh
            pts = arch_points(hole, 0.12, 6)
            for a, b in zip(pts, pts[1:]):
                block(p, "Stone", ((a[0] + b[0]) / 2, 0, (a[1] + b[1]) / 2), (math.hypot(b[0] - a[0], b[1] - a[1]) + 0.03, thick + 0.1, 0.27),
                      bevel=0.04, lump=0.007, res=0.09, chips=0.03, rot=(0, -math.atan2(b[1] - a[1], b[0] - a[0]), 0))
        cores = [(0, x0 - 0.15, 0, height), (x1 + 0.15, width, 0, height), (x0 - 0.15, x1 + 0.15, apex(hole, 0.3), height),
                 (x0 - 0.15, x1 + 0.15, 0, sill - 0.1)]
        if sill > 0:
            block(p, "Stone", ((x0 + x1) / 2, -0.04, sill - 0.08), (x1 - x0 + 0.4, thick + 0.18, 0.17), bevel=0.04, lump=0.008, res=0.09, chips=0.04)
        if glazed:
            window(p, hole)
    for a, b, c, d in cores:
        if b - a > 0.02 and d - c > 0.02:
            block(p, "Stone", ((a + b) / 2, 0, (c + d) / 2), (b - a, thick - 0.36, d - c), res=1, lump=0)
    hulls = [box_hull(0, width, -thick / 2, thick / 2, 0, height)]
    if hole:
        x0, x1, sill, spring = hole
        hulls = [box_hull(0, x0, -thick / 2, thick / 2, 0, height), box_hull(x1, width, -thick / 2, thick / 2, 0, height),
                 box_hull(x0, x1, -thick / 2, thick / 2, apex(hole), height)]
        if sill > 0:
            hulls.append(box_hull(x0, x1, -thick / 2, thick / 2, 0, sill))
    return p, hulls


def slit(p, x, y, z, turn=0.0, height=1.1):
    """An arrow slit: a dark cross in a dressed stone frame, standing proud of the face at (x, y)."""
    q = []
    block(q, "Iron", (0, 0.0, 0), (0.1, 0.1, height), bevel=0.01, lump=0, res=1)
    block(q, "Iron", (0, 0.0, 0.12), (0.34, 0.09, 0.09), bevel=0.01, lump=0, res=1)
    for side in (-1, 1):
        for zz, hh in ((-height / 3, height / 3), (0.0, height / 3), (height / 3, height / 3)):
            block(q, "Stone", (side * 0.2, 0.01, zz), (0.2, 0.18, hh - 0.012), bevel=0.03, lump=0.006, res=0.09, chips=0.03)
    for zz in (-height / 2 - 0.08, height / 2 + 0.08):
        block(q, "Stone", (0, 0.0, zz), (0.62, 0.2, 0.16), bevel=0.035, lump=0.006, res=0.09, chips=0.04)
    move = Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, 'Z')
    for o in q:
        o.data.transform(move)
    p.extend(q)


def wall_slit():
    p, h = wall()
    slit(p, 1.5, -T / 2 - 0.05, 1.6)
    return p, h


def merlon(p, x, y, z, width=0.9, depth=0.42):
    for i, (a, b) in enumerate(courses(0, 0.7, 0.35)):
        parts = (0.5, 0.5) if i else (0.62, 0.38)
        left = x - width / 2
        for share in parts:
            block(p, "Stone", (left + width * share / 2, y, z + (a + b) / 2), (width * share - 0.014, depth, b - a - 0.012),
                  bevel=0.035, lump=0.012, res=0.09, wonky=0.008, chips=0.05)
            left += width * share
    prism(p, "Stone", [(x - width / 2 - 0.07, z + 0.7), (x + width / 2 + 0.07, z + 0.7), (x + width / 2 + 0.07, z + 0.8),
                       (x, z + 1.0), (x - width / 2 - 0.07, z + 0.8)], y - depth / 2 - 0.07, y + depth / 2 + 0.07)


def corbel(p, x, y, z, out=-1, reach=0.42):
    """Three stones stepping out to carry an overhang whose underside is at z."""
    for k, (dz, share) in enumerate(((-0.62, 0.35), (-0.4, 0.68), (-0.18, 1.0))):
        d = reach * share + 0.2
        block(p, "Stone", (x, y + out * (d / 2 - 0.2), z + dz + 0.09), (0.26, d, 0.22), bevel=0.07, lump=0.008, res=0.09, chips=0.04)


def parapet():
    """Wall-walk with corbelled battlements. Pivot on the grid line at the top of the wall."""
    p = []
    for x in (0.25, 0.75, 1.25, 1.75, 2.25, 2.75):
        corbel(p, x, -T / 2, 0.02)
    y = -T / 2 - 0.42
    while y < T / 2 - 0.05:  # flagstones
        d = min(0.5, T / 2 - y)
        x = 0.0
        while x < 2.99:
            w = min(rnd.uniform(0.5, 0.85), 3.0 - x)
            if 3.0 - x - w < 0.25:
                w = 3.0 - x
            block(p, "Stone", (x + w / 2, y + d / 2, 0.09), (w - 0.012, d - 0.012, 0.18), bevel=0.025, lump=0.006, res=0.12, chips=0.03)
            x += w
        y += d
    front = -T / 2 - 0.24
    stretch(p, 0, 3, front - 0.2, -1, 0.18, 0.62, 0)
    stretch(p, 0, 3, front + 0.2, 1, 0.18, 0.62, 1)
    block(p, "Stone", (1.5, front, 0.4), (3.0, 0.12, 0.44), res=1, lump=0)
    for x in (0.75, 2.25):
        merlon(p, x, front, 0.62)
    for x, w in ((0.15, 0.3), (1.5, 0.6), (2.85, 0.3)):
        block(p, "Stone", (x, front, 0.67), (w, 0.55, 0.11), bevel=0.03, lump=0.006, res=0.09)
    return p, [box_hull(0, 3, -T / 2 - 0.42, T / 2, -0.05, 0.18), box_hull(0, 3, front - 0.22, front + 0.22, 0.18, 1.6)]


def corner_pier():
    """Quoin pier where two curtain walls meet. Pivot on the grid point."""
    p = []
    for row, (z0, z1) in enumerate(courses(0, H)):
        long, short = (1.4, 1.2) if row % 2 else (1.2, 1.4)
        block(p, "Stone", (0, 0, (z0 + z1) / 2), (long, short, z1 - z0 - 0.016), bevel=0.06, lump=0.016, res=0.08, wonky=0.012, chips=0.07)
    return p, [box_hull(-0.7, 0.7, -0.7, 0.7, 0, H)]


GATE = (1.5, 4.5, 0.0, 2.7)  # opening of the 6 m gatehouse
DOORWAY = (0.55, 2.45, 0.0, 1.5)


def gatehouse():
    p, hulls = wall(6.0, 6.0, GATE, thick=1.6)
    for z in (5.75,):
        block(p, "Stone", (3.0, -0.86, z), (6.0, 0.3, 0.24), bevel=0.06, lump=0.008, res=0.1, chips=0.04)
    for x in (0.55, 5.45):  # buttresses either side of the arch
        for row, (z0, z1) in enumerate(courses(0, 4.8)):
            d = 0.75 - 0.45 * (z0 / 4.8)
            block(p, "Stone", (x, -0.8 - d / 2 + 0.05, (z0 + z1) / 2), (0.9 - 0.2 * (z0 / 4.8), d, z1 - z0 - 0.016),
                  bevel=0.05, lump=0.014, res=0.09, wonky=0.01, chips=0.06)
        prism(p, "Stone", [(x - 0.42, 4.8), (x + 0.42, 4.8), (x, 5.35)], -1.18, -0.8)
        hulls.append(box_hull(x - 0.45, x + 0.45, -1.5, -0.8, 0, 4.8))
    slit(p, 1.3, -0.86, 4.4, height=0.8)
    slit(p, 4.7, -0.86, 4.4, height=0.8)
    return p, hulls


def portcullis():
    """Iron grate for the gate. Pivot at the middle of its foot; slide it up to open."""
    p = []
    top = lambda x: 2.7 + 2.25 * max(0.0, 1 - abs(x) / 1.5) ** 0.62
    for i in range(9):
        x = -1.4 + i * 0.35
        h = top(x) - 0.05
        block(p, "Iron", (x, 0, h / 2 + 0.1), (0.075, 0.075, h - 0.2), bevel=0.015, lump=0.002, res=0.2)
        prism(p, "Iron", [(x - 0.05, 0.2), (x + 0.05, 0.2), (x, 0.0)], -0.035, 0.035)
    z = 0.5
    while z < 4.5:
        half = 1.45 if z < 2.7 else 1.5 * (1 - ((z - 2.7) / 2.25) ** 1.6)
        block(p, "Iron", (0, 0, z), (2 * half, 0.05, 0.08), bevel=0.012, lump=0.002, res=0.2)
        for i in range(9):
            x = -1.4 + i * 0.35
            if abs(x) < half:
                block(p, "Iron", (x, -0.05, z), (0.05, 0.04, 0.05), bevel=0.018, lump=0, res=1)
        z += 0.45
    return p, [box_hull(-1.5, 1.5, -0.08, 0.08, 0, 4.2)]


def gate_leaf():
    """One of the two great doors. Pivot on the hinge; mirror it for the other side."""
    p = []
    top = lambda x: 2.7 + 2.25 * max(0.0, 1 - abs(x - 1.5) / 1.5) ** 0.62
    for i in range(6):
        a, b = 0.25 * i + 0.004, 0.25 * (i + 1) - 0.004
        prism(p, "Timber", [(a, 0.03), (b, 0.03), (b, top(b) - 0.04), (a, top(a) - 0.04)], -0.08, 0.08)
    for z in (0.45, 1.35, 2.3, 3.2):
        for face in (-0.095, 0.095):
            block(p, "Iron", (0.7, face, z), (1.36, 0.03, 0.12), bevel=0.01, lump=0.002)
            for k in range(7):
                block(p, "Iron", (0.1 + k * 0.2, face * 1.3, z), (0.05, 0.04, 0.05), bevel=0.018, lump=0, res=0.2)
    return p, [box_hull(0, 1.5, -0.1, 0.1, 0, 3.6)]


def stair_castle():
    """Stone steps up one storey, to sit against the inside of a wall. Rises along +X."""
    p = []
    for i in range(15):
        h = 0.2 * (i + 1)
        x = 0.3 * i + 0.15
        block(p, "Stone", (x, 0.6, h - 0.08), (0.34, 1.2, 0.16), bevel=0.035, lump=0.01, res=0.09, chips=0.05)
        z = 0.0
        while z < h - 0.18:
            hh = min(0.4, h - 0.16 - z)
            block(p, "Stone", (x, 0.62, z + hh / 2), (0.29, 1.12, hh - 0.01), bevel=0.03, lump=0.008, res=0.12, chips=0.03)
            z += hh
    return p, [[(x, y, z) for y in (0, 1.2) for x, z in ((0, 0), (4.5, 0), (4.5, 3.0), (0.3, 0.2))]]


# ---- round towers (6 m across), pivot at the middle ----
R = 3.0


def ring_course(p, radius, z0, z1, row, depth=0.42, skip=()):
    count = max(8, int(math.tau * radius / 0.66))
    for i in range(count):
        a = (i + 0.5 * (row % 2) + 0.07 * rnd.uniform(-1, 1)) * math.tau / count
        if any(abs((a - s + math.pi) % math.tau - math.pi) < w for s, w in skip):
            continue
        r = radius - depth / 2 + rnd.uniform(-0.012, 0.012)
        block(p, "Stone", (r * math.cos(a), r * math.sin(a), (z0 + z1) / 2),
              (depth, math.tau * radius / count - 0.014, z1 - z0 - 0.016),
              bevel=0.045, lump=0.014, res=0.09, wonky=0.012, chips=0.06, rot=(0, 0, a))


def core(p, radius, z0, z1, top=None, slot="Stone", segs=40):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=radius, radius2=top or radius, depth=z1 - z0,
                          matrix=Matrix.Translation((0, 0, (z0 + z1) / 2)))
    p.append(piece_object(slot, bm, slot))


def disc(radius, z0, z1, n=12):
    return [(radius * math.cos(i * math.tau / n), radius * math.sin(i * math.tau / n), z) for i in range(n) for z in (z0, z1)]


def tower_round_base():
    p = []
    for row, (z0, z1) in enumerate(courses(0, H)):
        ring_course(p, R + batter((z0 + z1) / 2), z0, z1, row, 0.5)
    core(p, R - 0.3, 0, H)
    return p, [disc(R + 0.4, 0, 1), disc(R, 1, H)]


def tower_round_mid(kind):
    p = []
    for row, (z0, z1) in enumerate(courses(0, H)):
        ring_course(p, R, z0, z1, row)
    core(p, R - 0.3, 0, H)
    for z, in ((0.06,),):
        ring_course(p, R + 0.1, 0.0, 0.2, 1, 0.3)  # string course marks each floor
    angles = (-90, 0, 90, 180)
    for deg in angles:
        a = math.radians(deg)
        if kind == "Slit":
            slit(p, (R + 0.03) * math.cos(a), (R + 0.03) * math.sin(a), 1.7, a + math.pi / 2)
        else:
            q, hole = [], (-0.45, 0.45, 0.8, 1.7)
            window(q, hole)
            pts = arch_points(hole, 0.1, 6)
            for s, e in zip(pts, pts[1:]):
                block(q, "Stone", ((s[0] + e[0]) / 2, 0, (s[1] + e[1]) / 2), (math.hypot(e[0] - s[0], e[1] - s[1]) + 0.02, 0.3, 0.2),
                      bevel=0.03, lump=0.006, res=0.09, rot=(0, -math.atan2(e[1] - s[1], e[0] - s[0]), 0))
            for x in (-0.54, 0.54):
                for zz in (0.8, 1.25):
                    block(q, "Stone", (x, 0, zz + 0.22), (0.2, 0.3, 0.43), bevel=0.03, lump=0.006, res=0.09)
            block(q, "Stone", (0, -0.05, 0.72), (1.35, 0.42, 0.18), bevel=0.045, lump=0.008, res=0.09)
            move = Matrix.Rotation(a + math.pi / 2, 4, 'Z') @ Matrix.Translation((0, -R - 0.05, 0))
            for o in q:
                o.data.transform(move)
            p.extend(q)
    return p, [disc(R, 0, H)]


def tower_round_top():
    """Corbelled battlements. Pivot at the top of the drum below."""
    p = []
    for k in range(18):
        a = k * math.tau / 18
        q = []
        corbel(q, 0, -R, 0.02, reach=0.45)
        for o in q:
            o.data.transform(Matrix.Rotation(a, 4, 'Z'))
        p.extend(q)
    core(p, R + 0.42, 0.0, 0.18)
    ring_course(p, R + 0.47, 0.0, 0.2, 0, 0.5)
    for row, (z0, z1) in enumerate(courses(0.2, 0.75, 0.28)):
        ring_course(p, R + 0.45, z0, z1, row, 0.4)
    for k in range(10):
        a = k * math.tau / 10
        q = []
        merlon(q, 0, -(R + 0.25), 0.74, 1.05, 0.4)
        for o in q:
            o.data.transform(Matrix.Rotation(a + math.pi / 2, 4, 'Z'))
        p.extend(q)
    return p, [disc(R + 0.45, -0.05, 0.18), disc(R + 0.45, 0.18, 0.75)]


def cone_roof(radius, height, kick):
    """A steep shingled cone with an upswept eave and an iron finial."""
    p = []

    def r(z):
        t = z / height
        return radius * (1 - t) ** 1.3 + kick * (1 - t) ** 7 + 0.04
    core(p, r(0) - 0.08, -0.04, 0.14, slot="Timber")
    z, k = 0.06, 0
    while z < height - 0.15:
        r0, r1 = r(z), r(min(height, z + 0.26))
        tilt = math.atan2(r0 - r1, 0.26)
        count = max(6, int(math.tau * r0 / 0.27))
        for i in range(count):
            a = (i + 0.5 * (k % 2)) * math.tau / count
            rr = (r0 + r1) / 2 + 0.035
            block(p, "Shingle", (rr * math.cos(a), rr * math.sin(a), z + 0.13), (0.05, math.tau * r0 / count - 0.008, math.hypot(0.26, r0 - r1) + 0.13),
                  bevel=0.014, lump=0.003, res=0.2, wonky=0.007, chips=0.025, rot=(0, -(tilt + 0.085), a))
        core(p, max(0.03, r0 - 0.04), z, z + 0.26, max(0.02, r1 - 0.04), "Shingle", 24)
        z, k = z + 0.25, k + 1
    core(p, 0.12, height - 0.2, height + 0.15, 0.04, "Iron", 10)
    block(p, "Iron", (0, 0, height + 0.55), (0.045, 0.045, 0.9), bevel=0.015, lump=0, res=0.2)
    block(p, "Iron", (0, 0, height + 0.45), (0.22, 0.22, 0.22), bevel=0.1, lump=0, res=0.05)
    prism(p, "Iron", [(0.03, height + 0.75), (0.5, height + 0.9), (0.03, height + 1.0)], -0.008, 0.008)  # pennant
    return p, [disc(radius * 0.95, 0, height * 0.2), disc(radius * 0.45, height * 0.2, height * 0.7)]


# ---- square towers and the keep ----
def square(half, height, base=False, hole=None, glazed=False):
    """Four walls and four quoin corners as one stackable block."""
    p = []
    width = half * 2
    for turn in range(4):
        h = hole if hole else None
        q, _ = wall(width, height, h, base, 0.6, glazed)
        for o in q:
            o.data.transform(Matrix.Rotation(turn * math.pi / 2, 4, 'Z') @ Matrix.Translation((-half, -(half - 0.3), 0)))
        p.extend(q)
    for turn in range(4):
        q = []
        for row, (z0, z1) in enumerate(courses(0, height)):
            long, short = (1.0, 0.7) if row % 2 else (0.7, 1.0)
            lean = batter((z0 + z1) / 2) if base else 0.0
            block(q, "Stone", (-half - 0.07 - lean / 2 + long / 2, -half - 0.07 - lean / 2 + short / 2, (z0 + z1) / 2), (long + lean, short + lean, z1 - z0 - 0.016),
                  bevel=0.06, lump=0.016, res=0.08, wonky=0.012, chips=0.07)
        for o in q:
            o.data.transform(Matrix.Rotation(turn * math.pi / 2, 4, 'Z'))
        p.extend(q)
    reach = half + 0.1
    return p, [box_hull(-reach, reach, -reach, reach, 0, height)]


def tower_square(kind):
    if kind == "Base":
        return square(3.0, H, True)
    if kind == "Window":
        return square(3.0, H, hole=(2.45, 3.55, 0.8, 1.7), glazed=True)
    p, h = square(3.0, H)
    for turn in range(4):
        q = []
        slit(q, 0, -3.05, 1.6)
        for o in q:
            o.data.transform(Matrix.Rotation(turn * math.pi / 2, 4, 'Z'))
        p.extend(q)
    return p, h


def tower_great_slit():
    """The 9 m tower, with arrow slits. It takes Keep_Top and Keep_Roof as its crown."""
    p, h = square(4.5, H)
    for turn in range(4):
        q = []
        for x in (-2.0, 2.0):
            slit(q, x, -4.55, 1.6)
        for o in q:
            o.data.transform(Matrix.Rotation(turn * math.pi / 2, 4, 'Z'))
        p.extend(q)
    return p, h


def battlements(half):
    """Corbelled battlements for a square tower or keep. Pivot at the top of the walls."""
    p = []
    n = int(half * 2 / 1.5)
    for turn in range(4):
        q = []
        for i in range(n * 2 + 1):
            corbel(q, -half + 0.2 + i * (half * 2 - 0.4) / (n * 2), -half, 0.02, reach=0.42)
        front = -half - 0.2
        stretch(q, -half - 0.42, half - 0.02, front - 0.2, -1, 0.18, 0.62, 0)
        stretch(q, -half + 0.02, half - 0.02, front + 0.2, 1, 0.18, 0.62, 1)
        block(q, "Stone", (-0.2, front, 0.4), (half * 2 + 0.4, 0.12, 0.44), res=1, lump=0)
        step = (half * 2 + 0.42) / n
        for i in range(n):
            merlon(q, -half - 0.21 + step * (i + 0.5), front, 0.62, step * 0.62)
        block(q, "Stone", (-0.2, front, 0.64), (half * 2 + 0.45, 0.5, 0.07), bevel=0.02, lump=0.004, res=0.3)
        block(q, "Stone", (-0.2, -half - 0.02, 0.09), (half * 2 + 0.42, 0.9, 0.18), bevel=0.04, lump=0.008, res=0.2, chips=0.03)
        for o in q:
            o.data.transform(Matrix.Rotation(turn * math.pi / 2, 4, 'Z'))
        p.extend(q)
    block(p, "Stone", (0, 0, 0.08), (half * 2 - 0.4, half * 2 - 0.4, 0.14), res=1, lump=0)
    e = half + 0.42
    return p, [box_hull(-e, e, -e, e, -0.05, 0.18)] + [
        [(x, y, z) for x, y in pts for z in (0.18, 1.6)] for pts in (
            ((-e, -e), (e, -e), (e, -e + 0.45), (-e, -e + 0.45)), ((-e, e), (e, e), (e, e - 0.45), (-e, e - 0.45)),
            ((-e, -e), (-e + 0.45, -e), (-e + 0.45, e), (-e, e)), ((e, -e), (e - 0.45, -e), (e - 0.45, e), (e, e)))]


def pyramid_roof(half, height, kick):
    """Four swept shingle slopes."""
    p = []

    def r(z):
        t = z / height
        return half * (1 - t) ** 1.3 + kick * (1 - t) ** 7 + 0.03
    z, k = 0.04, 0
    while z < height - 0.2:
        r0, r1 = r(z), r(min(height, z + 0.26))
        tilt = math.atan2(r0 - r1, 0.26)
        for turn in range(4):
            q = []
            x = -r0 - (0.14 if k % 2 else 0.0)
            while x < r0 - 0.02:
                w = rnd.uniform(0.24, 0.34)
                a, b = max(-r0, x), min(r0, x + w)
                x += w
                if b - a < 0.05:
                    continue
                block(q, "Shingle", ((a + b) / 2, -(r0 + r1) / 2 - 0.035, z + 0.13), (b - a - 0.01, 0.05, math.hypot(0.26, r0 - r1) + 0.13),
                      bevel=0.014, lump=0.003, res=0.2, wonky=0.007, chips=0.025, rot=(-(tilt + 0.085), 0, 0))
            block(q, "Timber", (0, -r0 + 0.02, z) if k == 0 else (0, 0, z), (2 * r0, 0.14, 0.16) if k == 0 else (0.01, 0.01, 0.01), res=1, lump=0)
            for o in q:
                o.data.transform(Matrix.Rotation(turn * math.pi / 2, 4, 'Z'))
            p.extend(q)
        core(p, max(0.04, r0 - 0.05) * 1.4142, z, z + 0.26, max(0.03, r1 - 0.05) * 1.4142, "Shingle", 4)
        p[-1].data.transform(Matrix.Rotation(math.pi / 4, 4, 'Z'))
        z, k = z + 0.25, k + 1
    block(p, "Iron", (0, 0, height + 0.35), (0.06, 0.06, 1.1), bevel=0.02, lump=0, res=0.2)
    block(p, "Iron", (0, 0, height + 0.2), (0.26, 0.26, 0.26), bevel=0.12, lump=0, res=0.06)
    return p, [[(x, y, 0) for x in (-half, half) for y in (-half, half)] + [(0, 0, height)]]


def keep_wall_window():
    """A tall paired window for the great hall."""
    p, hulls = wall(3.0, H, (0.7, 2.3, 0.55, 1.65), glazed=True)
    block(p, "Stone", (1.5, -0.1, 1.55), (0.13, 0.4, 2.0), bevel=0.03, lump=0.006, res=0.09)
    return p, hulls


def keep_door():
    p, hulls = wall(3.0, H, DOORWAY, thick=T)
    for x in (0.12, 2.88):
        block(p, "Stone", (x, -0.62, 0.18), (0.4, 0.4, 0.36), bevel=0.06, lump=0.012, res=0.08, chips=0.05)
        block(p, "Iron", (x, -0.62, 1.95), (0.05, 0.05, 0.4), bevel=0.012, lump=0, res=1)
    return p, hulls


def keep_door_leaf():
    p = []
    top = lambda x: 1.5 + 1.425 * max(0.0, 1 - abs(x - 0.95) / 0.95) ** 0.62
    for i in range(8):
        a, b = 0.2375 * i + 0.004, 0.2375 * (i + 1) - 0.004
        prism(p, "Timber", [(a, 0.02), (b, 0.02), (b, top(b) - 0.03), ((a + b) / 2, top((a + b) / 2) - 0.03), (a, top(a) - 0.03)], -0.06, 0.06)
    for z in (0.35, 1.0, 1.65):
        for face in (-0.07, 0.07):
            block(p, "Iron", (0.8, face, z), (1.55, 0.025, 0.1), bevel=0.008, lump=0.002)
    return p, [box_hull(0, 1.9, -0.07, 0.07, 0, 2.9)]


def buttress():
    """Leans against any wall. Pivot on the wall's grid line; stands out toward -Y."""
    p = []
    for z0, z1 in courses(0, 2.7):
        d = 0.9 - 0.5 * (z0 / 2.7)
        block(p, "Stone", (0, -T / 2 - d / 2 + 0.06, (z0 + z1) / 2), (0.8 - 0.15 * (z0 / 2.7), d, z1 - z0 - 0.016),
              bevel=0.05, lump=0.014, res=0.09, wonky=0.01, chips=0.06)
    solid_extrude(p, "Stone", [(-T / 2 - 0.45, 2.7), (-T / 2 + 0.06, 2.7), (-T / 2 + 0.06, 3.15)], -0.36, 0.36, bevel=0.03)
    return p, [box_hull(-0.4, 0.4, -T / 2 - 0.85, -T / 2, 0, 2.7)]


def bartizan():
    """Little hanging turret for a corner. Pivot at the top of the wall it hangs from."""
    p = []
    for k, (z, r) in enumerate(((-1.35, 0.32), (-1.08, 0.5), (-0.81, 0.68), (-0.54, 0.86), (-0.27, 1.02))):
        ring_course(p, r + 0.08, z, z + 0.27, k, 0.3)
        core(p, max(0.05, r - 0.16), z, z + 0.27)
    core(p, 0.07, -1.75, -1.35, 0.25)
    for row, (z0, z1) in enumerate(courses(0, 2.2, 0.37)):
        ring_course(p, 1.1, z0, z1, row, 0.3, skip=[(math.radians(d), 0.28) for d in (-90, 180)] if 2 <= row <= 4 else ())
    core(p, 0.88, 0, 2.2)
    for deg in (-90, 180):
        a = math.radians(deg)
        slit(p, 1.07 * math.cos(a), 1.07 * math.sin(a), 1.3, a + math.pi / 2, 0.8)
    roof_parts, _ = cone_roof(1.3, 2.4, 0.25)
    shift(roof_parts, dz=2.2)
    p.extend(roof_parts)
    return p, [disc(1.1, 0, 2.2), disc(1.2, 2.2, 3.2)]


BUILDERS = {
    "Wall_Base": lambda: wall(base=True), "Wall": lambda: wall(), "Wall_Slit": wall_slit,
    "Wall_Window": lambda: wall(hole=(1.05, 1.95, 0.9, 1.7), glazed=True), "Wall_Arch": lambda: wall(hole=(0.5, 2.5, 0.0, 1.35)),
    "Parapet": parapet, "Corner_Pier": corner_pier, "Buttress": buttress, "Stair": stair_castle,
    "Gatehouse": gatehouse, "Portcullis": portcullis, "Gate_Leaf": gate_leaf,
    "Tower_Round_Base": tower_round_base, "Tower_Round_Slit": lambda: tower_round_mid("Slit"),
    "Tower_Round_Window": lambda: tower_round_mid("Window"), "Tower_Round_Top": tower_round_top,
    "Tower_Round_Roof": lambda: cone_roof(3.55, 7.5, 0.6),
    "Tower_Square_Base": lambda: tower_square("Base"), "Tower_Square_Slit": lambda: tower_square("Slit"),
    "Tower_Square_Window": lambda: tower_square("Window"), "Tower_Square_Top": lambda: battlements(3.0),
    "Tower_Square_Roof": lambda: pyramid_roof(2.55, 6.0, 0.25),
    "Tower_Great_Base": lambda: square(4.5, H, True), "Tower_Great_Slit": tower_great_slit,
    "Tower_Great_Window": lambda: square(4.5, H, hole=(3.95, 5.05, 0.8, 1.7), glazed=True),
    "Keep_Window": keep_wall_window, "Keep_Door": keep_door, "Keep_Door_Leaf": keep_door_leaf,
    "Keep_Top": lambda: battlements(4.5), "Keep_Roof": lambda: pyramid_roof(3.85, 6.5, 0.3), "Bartizan": bartizan,
}

kit = {}
for name, fn in BUILDERS.items():
    o = build("Castle_" + name, fn)  # exports as SM_HK_Castle_<name>
    kit[name] = o
    scene.collection.objects.unlink(o)


def place(name, x, y, z, turn=0, mirror=False):
    o = kit[name].copy()
    o.location, o.rotation_euler = (x, y, z), (0, 0, math.radians(turn))
    if mirror:
        o.scale = (-1, 1, 1)
    scene.collection.objects.link(o)


# ---- an example castle, snapped on the grid ----
def curtain(x, y, turn, upper):
    place("Wall_Base", x, y, 0, turn)
    place(upper, x, y, 3, turn)
    place("Parapet", x, y, 6, turn)


curtain(3, 0, 0, "Wall_Slit")
curtain(12, 0, 0, "Wall_Slit")
place("Gatehouse", 6, 0, 0)
for x in (6, 9):
    place("Parapet", x, -0.3, 6)
place("Gate_Leaf", 7.5, 0.55, 0, 55)
place("Gate_Leaf", 10.5, 0.55, 0, -55, True)
place("Portcullis", 9, -0.35, 2.4)
for i in range(4):
    curtain(0, 15 - 3 * i, -90, "Wall" if i % 2 else "Wall_Slit")
    curtain(18, 3 + 3 * i, 90, "Wall" if i % 2 else "Wall_Slit")
    curtain(15 - 3 * i, 18, 180, "Wall")
for x in (0, 18):
    place("Tower_Round_Base", x, 0, 0)
    place("Tower_Round_Slit", x, 0, 3)
    place("Tower_Round_Window", x, 0, 6)
    place("Tower_Round_Top", x, 0, 9)
    place("Tower_Round_Roof", x, 0, 9.9)
    place("Tower_Square_Base", x, 18, 0)
    place("Tower_Square_Slit", x, 18, 3)
    place("Tower_Square_Window", x, 18, 6)
    place("Tower_Square_Top", x, 18, 9)
    place("Tower_Square_Roof", x, 18, 9.2)
for turn, ox, oy in ((0, 4.5, 8), (90, 13.5, 8), (180, 13.5, 17), (-90, 4.5, 17)):
    c, s = round(math.cos(math.radians(turn))), round(math.sin(math.radians(turn)))
    for i in range(3):
        x, y = ox + 3 * i * c, oy + 3 * i * s
        place("Keep_Door" if (turn == 0 and i == 1) else "Wall_Base", x, y, 0, turn)
        place("Keep_Window", x, y, 3, turn)
        place("Keep_Window" if i == 1 else "Wall_Window", x, y, 6, turn)
        place("Keep_Window", x, y, 9, turn)
        if i in (0, 2):
            place("Buttress", x + (0 if i == 0 else 3 * c), y + (0 if i == 0 else 3 * s), 0, turn)
    place("Corner_Pier", ox, oy, 0)
    for z in (3, 6, 9):
        place("Corner_Pier", ox, oy, z)
    place("Bartizan", ox, oy, 12)
place("Keep_Door_Leaf", 8.05, 7.7, 0)
place("Keep_Top", 9, 12.5, 12)
place("Keep_Roof", 9, 12.5, 12.2)
place("Stair", 12, 0.5, 0)

bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=140)
bm.transform(Matrix.Translation((9, 9, -0.005)))
piece_object("ground", bm, "Stone").data.materials[0] = material("Dirt", (0.07, 0.05, 0.032), (0.17, 0.13, 0.085), 1.4)

glow = MATS["Glass"].node_tree.nodes["Principled BSDF"]
glow.inputs["Emission Color"].default_value = (1.0, 0.55, 0.18, 1)
glow.inputs["Emission Strength"].default_value = 2.2

world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.28, 0.36, 0.62, 1)
bg.inputs[1].default_value = 0.75
sun = bpy.data.lights.new("sun", 'SUN')
sun.energy, sun.color, sun.angle = 3.6, (1.0, 0.82, 0.6), 0.02
s = bpy.data.objects.new("sun", sun)
s.rotation_euler = (math.radians(58), 0, math.radians(-35))
scene.collection.objects.link(s)

cam = bpy.data.cameras.new("cam")
co = bpy.data.objects.new("cam", cam)
scene.collection.objects.link(co)
scene.camera = co
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
    try:
        prefs.compute_device_type = kind
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = 'GPU'
            break
    except Exception:
        pass
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
for shot, eye, target, lens in (("castle", (-27.0, -40.0, 21.0), (9.0, 7.0, 6.5), 45),
                                ("front", (9.0, -37.0, 5.0), (9.0, 2.0, 8.0), 38),
                                ("close", (19.0, -14.0, 4.5), (9.5, 1.0, 4.5), 40)):
    co.location, cam.lens = eye, lens
    co.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x, scene.render.resolution_y = 1500, 1100
    scene.render.filepath = os.path.join(SHOTS, shot + ".png")
    bpy.ops.render.render(write_still=True)
print("DONE", scene.cycles.device)
