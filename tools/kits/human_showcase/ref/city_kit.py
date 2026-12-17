# City pieces: a house bridge over a street, lanterns and market stalls.
#   blender -b -P city_kit.py -- <export folder> <unused>
import os

_here = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_here, "castle_kit.py")).read().split("# ---- an example castle")[0])

for _name, _dark, _light in (("Glow", (0.9, 0.45, 0.1), (1.0, 0.65, 0.2)), ("GlowBlue", (0.1, 0.35, 0.9), (0.3, 0.6, 1.0)),
                             ("Cloth", (0.5, 0.45, 0.35), (0.7, 0.62, 0.5))):
    MATS[_name] = material(_name, _dark, _light, 3.0)


def transformed(build_parts, move):
    parts = []
    build_parts(parts)
    for o in parts:
        o.data.transform(move)
    return parts


def overpass():
    """A timber room bridging a street. Pivot: middle of the street at the underside of its floor.
    The street runs along Y; the room spans X from -3.7 to 3.7 and is 3.2 m deep."""
    p = []
    x = -3.7
    while x < 3.69:  # floor planks
        w = min(0.3, 3.7 - x)
        block(p, "Timber", (x + w / 2, 0, 0.1), (w - 0.012, 3.2, 0.14), bevel=0.012, lump=0.003, res=0.12)
        x += w
    for y in (-1.6, 1.6):
        block(p, "Timber", (0, y, 0.08), (7.4, 0.26, 0.34), bevel=0.04, lump=0.007, res=0.12, chips=0.04)
        for side in (-1, 1):  # braces back to the house fronts
            curve = [(side * (3.2 - 1.7 * math.sin(math.radians(a))), -1.35 * math.cos(math.radians(a))) for a in range(0, 91, 9)]
            for a, b in zip(curve, curve[1:]):
                beam(p, a, b, 0.22, 0.22, y)
        for x in (-3.6, -2.4, -1.2, 0.0, 1.2, 2.4, 3.6):
            block(p, "Timber", (x, y, 1.55), (0.17, 0.2, 2.8), bevel=0.03, lump=0.005, res=0.12)
        for z in (0.95, 2.1, 2.9):
            block(p, "Timber", (0, y, z), (7.4, 0.18, 0.16), bevel=0.03, lump=0.005, res=0.12)
        for i in range(6):
            x0 = -3.6 + 1.2 * i
            if i in (1, 4):  # lit windows
                block(p, "Glow", (x0 + 0.6, y, 1.53), (1.02, 0.08, 1.0), res=1, lump=0, bevel=0.01)
                block(p, "Timber", (x0 + 0.6, y * 1.03, 1.53), (0.07, 0.07, 1.05), res=0.2)
                block(p, "Timber", (x0 + 0.6, y * 1.03, 1.53), (1.05, 0.07, 0.06), res=0.2)
            else:
                block(p, "Plaster", (x0 + 0.6, y * 0.99, 1.53), (1.06, 0.12, 1.0), bevel=0.006, lump=0.007, res=0.08)
                beam(p, (x0 + 0.1, 1.05), (x0 + 1.1, 2.02), 0.12, 0.1, y * 1.01)
            block(p, "Plaster", (x0 + 0.6, y * 0.99, 0.57), (1.06, 0.12, 0.62), bevel=0.006, lump=0.007, res=0.08)
            block(p, "Plaster", (x0 + 0.6, y * 0.99, 2.5), (1.06, 0.12, 0.66), bevel=0.006, lump=0.007, res=0.08)
    pts = [(-2.05, 2.8), (-1.5, 3.1), (-0.8, 3.75), (0.0, 4.65)]
    shingle_roof(p, pts, -3.7, 3.7)
    shingle_roof(p, [(-y, z) for y, z in pts], -3.7, 3.7)
    block(p, "Timber", (0, 0, 4.72), (7.5, 0.22, 0.22), bevel=0.05, lump=0.006, res=0.15)
    for x in (-3.6, 3.6):
        solid_extrude(p, "Plaster", [(-1.6, 2.9), (1.6, 2.9), (0.0, 4.5)], x - 0.06, x + 0.06)
    return p, [box_hull(-3.7, 3.7, -1.7, 1.7, -0.08, 2.9), box_hull(-3.7, 3.7, -1.2, 1.2, 2.9, 4.4)]


def lamp(p, x, y, z, glass):
    """A four-pane lantern hanging with its top at z."""
    block(p, "Iron", (x, y, z - 0.05), (0.3, 0.3, 0.06), bevel=0.02, lump=0, res=1)
    prism(p, "Iron", [(x - 0.18, z - 0.03), (x + 0.18, z - 0.03), (x, z + 0.16)], y - 0.18, y + 0.18)
    block(p, glass, (x, y, z - 0.27), (0.2, 0.2, 0.36), bevel=0.04, lump=0, res=1)
    for dx in (-0.115, 0.115):
        for dy in (-0.115, 0.115):
            block(p, "Iron", (x + dx, y + dy, z - 0.27), (0.03, 0.03, 0.4), res=1, lump=0, bevel=0.005)
    block(p, "Iron", (x, y, z - 0.49), (0.28, 0.28, 0.06), bevel=0.02, lump=0, res=1)


def lantern_post(glass):
    """Pivot at its foot; the arm reaches toward -Y. Light sits at (0, -0.6, 2.75)."""
    p = []
    block(p, "Stone", (0, 0, 0.14), (0.42, 0.42, 0.28), bevel=0.07, lump=0.01, res=0.07, chips=0.04)
    block(p, "Timber", (0, 0, 1.75), (0.17, 0.17, 3.0), bevel=0.045, lump=0.006, wonky=0.008, chips=0.04)
    block(p, "Iron", (0, -0.34, 3.14), (0.06, 0.74, 0.06), res=0.1, lump=0)
    for k in range(8):
        a = math.radians(k * 12)
        block(p, "Iron", (0, -0.5 * math.sin(a) - 0.05, 3.1 - 0.45 * math.cos(a)), (0.045, 0.12, 0.045), rot=(-a, 0, 0), res=1, lump=0)
    lamp(p, 0, -0.6, 3.05, glass)
    return p, [box_hull(-0.12, 0.12, -0.12, 0.12, 0, 3.2)]


def stall():
    """Market stall, counter facing -Y. Pivot middle of its footprint. Counter top at z 0.95."""
    p = []
    for x in (-1.35, 1.35):
        for y, h in ((-0.8, 2.15), (0.8, 2.6)):
            block(p, "Timber", (x, y, h / 2), (0.11, 0.11, h), bevel=0.03, lump=0.006, wonky=0.012, chips=0.05)
    for i in range(9):
        block(p, "Timber", (-1.2 + 0.3 * i, -0.55, 0.91), (0.28, 0.75, 0.07), bevel=0.014, lump=0.004, res=0.1, chips=0.04)
        block(p, "Timber", (-1.2 + 0.3 * i, -0.9, 0.45), (0.27, 0.05, 0.82), bevel=0.012, lump=0.004, res=0.1, chips=0.03)
    for x in (-1.3, 1.3):
        block(p, "Timber", (x, -0.55, 0.45), (0.07, 0.65, 0.85), res=0.15)
    bm = bmesh.new()  # sagging cloth roof with a scalloped front
    bmesh.ops.create_grid(bm, x_segments=30, y_segments=16, size=0.5)
    for v in bm.verts:
        u, t = v.co.x + 0.5, v.co.y + 0.5  # across, front to back
        sag = 0.13 * math.sin(math.pi * t) + 0.07 * abs(math.sin(u * math.pi * 2)) * (1 - t * 0.5)
        v.co = Vector((-1.55 + 3.1 * u, -1.15 + 2.1 * t, 2.12 + 0.5 * t - sag + 0.012 * noise.noise(v.co * 17)))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.02)
    p.append(piece_object("cloth", bm, "Cloth"))
    bm = bmesh.new()
    xs = [i / 60 for i in range(61)]
    top = [bm.verts.new((-1.55 + 3.1 * u, -1.15, 2.12 - 0.07 * abs(math.sin(u * math.pi * 2)))) for u in xs]
    low = [bm.verts.new((v.co.x, -1.17, v.co.z - 0.16 - 0.1 * abs(math.sin(i / 60 * math.pi * 10)))) for i, v in enumerate(top)]
    for i in range(60):
        bm.faces.new((top[i], top[i + 1], low[i + 1], low[i]))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.015)
    p.append(piece_object("valance", bm, "Cloth"))
    return p, [box_hull(-1.4, 1.4, -0.95, -0.2, 0, 0.95)] + [box_hull(x - 0.06, x + 0.06, 0.74, 0.86, 0, 2.5) for x in (-1.35, 1.35)]


for name, fn in (("Overpass", overpass), ("Lantern_Post", lambda: lantern_post("Glow")),
                 ("Lantern_Post_Blue", lambda: lantern_post("GlowBlue")), ("Stall", stall)):
    kit[name] = build(name, fn)
print("DONE")
