# Stackable square tower sections, 3 m each, so the doorways meet the 3 / 6 / 9 m wall walks.
#   blender -b -P tower_kit.py -- <fbx out> <preview dir>
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "wall_kit.py")).read().split("\nPIECES = {}")[0])

TALL = 3.0
ARCH = (TH - 0.9, TH + 0.9, 0.0, 0.9)  # doorway: 1.8 wide, pointed top, under the 3 m storey


def section(doors):
    """One storey. `doors` lists the sides with a doorway: 0 front, 1 right, 2 back, 3 left."""
    p, hulls = [], []
    block(p, "Stone", (0, 0, 0.0), (2 * TH - 0.5, 2 * TH - 0.5, 0.2), res=0.3, lump=0)  # floor, top at 0.1
    hulls.append(box_hull(-TH + 0.25, TH - 0.25, -TH + 0.25, TH - 0.25, -0.1, 0.1))
    for turn in range(4):
        move = Matrix.Rotation(turn * math.pi / 2, 4, 'Z') @ Matrix.Translation((-TH, -(TH - 0.3), 0))
        q, boxes = wall(2 * TH, TALL, ARCH if turn in doors else None, False, 0.6)
        if turn not in doors:
            slit(q, TH, -0.35, 1.6)
        for o in q:
            o.data.transform(move)
        p.extend(q)
        hulls += [[tuple(move @ Vector(c)) for c in box] for box in boxes]
        q = []
        for row, (z0, z1) in enumerate(courses(0, TALL)):  # quoins at the corners
            long, short = (1.0, 0.7) if row % 2 else (0.7, 1.0)
            block(q, "Stone", (-TH - 0.07 + long / 2, -TH - 0.07 + short / 2, (z0 + z1) / 2), (long, short, z1 - z0 - 0.016),
                  bevel=0.06, lump=0.016, res=0.08, wonky=0.012, chips=0.07)
        for o in q:
            o.data.transform(Matrix.Rotation(turn * math.pi / 2, 4, 'Z'))
        p.extend(q)
    return p, hulls


def top():
    p, hulls = battlements(TH)
    block(p, "Stone", (0, 0, 0.0), (2 * TH - 0.5, 2 * TH - 0.5, 0.2), res=0.3, lump=0)
    return p, hulls


def roof():
    made = pyramid_roof(TH - 0.25, 5.5, 0.45)
    p = made[0] if isinstance(made, tuple) else made
    return p, [box_hull(-TH, TH, -TH, TH, 0, 0.3)]


PIECES = {"Tower_Plain": lambda: section(()), "Tower_Door": lambda: section((0,)),
          "Tower_DoorThrough": lambda: section((1, 3)), "Tower_DoorCorner": lambda: section((0, 1)),
          "Tower_Top": top, "Tower_Roof": roof}
kit = {}
for name, fn in PIECES.items():
    kit[name] = build(name, fn)
for o in kit.values():
    scene.collection.objects.unlink(o)


def place(name, x, z):
    o = kit[name].copy()
    o.location = (x, 0, z)
    scene.collection.objects.link(o)


# preview: a stacked tower beside the loose pieces
for i, name in enumerate(("Tower_Door", "Tower_DoorThrough", "Tower_Plain", "Tower_Top")):
    place(name, 0, 3 * i)
place("Tower_Roof", 0, 9.2)  # stands on the top platform, inside the battlements
for i, name in enumerate(("Tower_Door", "Tower_DoorThrough", "Tower_DoorCorner", "Tower_Plain")):
    place(name, 9 + 8 * i, 0)
tail = open(os.path.join(HERE, "wall_kit.py")).read()
tail = tail[tail.index('world = bpy.data.worlds.new("w")'):]
tail = tail.replace("Vector((-12, 15, 17)), Vector((8, 0.0, 7)), 36", "Vector((-4, -48, 24)), Vector((14, 0, 5)), 45")
exec(tail.replace('"walls.png"', '"towers.png"'))
