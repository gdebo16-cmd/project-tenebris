# Thick walkable walls for the line tool (3, 6 and 9 m) and a stair up to each. Pieces run along X, centred on the
# origin, 2 m long, outside facing -Y. Everything is cut finely along X so it can bend along a spline.
#   blender -b -P Tools/wall_kit.py -- <fbx out folder> <preview folder>
import os

_here = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_here, "castle_kit.py")).read().split("BUILDERS = {")[0])
_src = open(os.path.join(_here, "house_kit.py")).read()
exec(_src[_src.index("def build(name, builder):"):_src.index("kit = {name: build")])

L, THICK = 2.0, 3.0
FRONT, BACK = -THICK / 2, THICK / 2
WALK = 1.95  # clear width a character walks on


TOOTH = 0.14  # also trimmed off the bounds in wall_kit_ue.py


def run(p, y, out, z0, z1, row, lean=False):
    """One course of face stones the length of a piece; the courses step out and back in turn so neighbours interlock."""
    shift = TOOTH if row % 2 else -TOOTH
    x, stop, first = -L / 2 + shift, L / 2 + shift, row % 2 == 1
    while x < stop - 0.01:
        end = min(stop, x + (rnd.uniform(0.34, 0.46) if first else rnd.uniform(0.45, 0.72)))
        first = False
        if stop - end < 0.22:
            end = stop
        k = batter((z0 + z1) / 2) if lean else 0.0
        block(p, "Stone", ((x + end) / 2, y - out * 0.15 + out * k / 2, (z0 + z1) / 2), (end - x - 0.012, 0.3 + k, z1 - z0 - 0.012),
              bevel=0.04, lump=0.012, res=0.09, wonky=0.006, chips=0.05)
        x = end


def curtain(height):
    p = []
    for row, (z0, z1) in enumerate(courses(0, height)):
        run(p, FRONT, -1, z0, z1, row, lean=True)
        run(p, BACK, 1, z0, z1, row + 1)
    block(p, "Stone", (0, 0, height / 2), (L, THICK - 0.5, height - 0.02), bevel=0, res=0.25, lump=0)  # solid heart
    y = FRONT
    while y < BACK - 0.01:  # flagstones, their tops at the walking height
        d = min(0.6, BACK - y)
        x = -L / 2
        while x < L / 2 - 0.01:
            end = min(L / 2, x + rnd.uniform(0.45, 0.8))
            if L / 2 - end < 0.25:
                end = L / 2
            block(p, "Stone", ((x + end) / 2, y + d / 2, height + 0.04), (end - x - 0.01, d - 0.01, 0.12), bevel=0.02, lump=0.004, res=0.12, chips=0.02)
            x = end
        y += d
    top = height + 0.1
    side = FRONT + 0.22  # battlements in front; behind, only a kerb you can step over so stairs meet the walk anywhere
    for row, (z0, z1) in enumerate(courses(top, top + 0.95, 0.33)):
        run(p, side - 0.18, -1, z0, z1, row)
    block(p, "Stone", (0, side, top + 0.475), (L, 0.14, 0.95), bevel=0, res=0.25, lump=0)
    block(p, "Stone", (0, side, top + 1.0), (L, 0.48, 0.11), bevel=0.025, lump=0.004, res=0.12)
    run(p, BACK, 1, top, top + 0.16, 1)
    merlon(p, 0.0, FRONT + 0.22, top + 1.0, width=1.1, depth=0.44)
    hulls = [box_hull(-L / 2, L / 2, FRONT, BACK, 0, top),
             box_hull(-L / 2, L / 2, FRONT, FRONT + 0.46, top, top + 1.05),
             box_hull(-0.55, 0.55, FRONT, FRONT + 0.46, top + 1.05, top + 1.75)]
    return p, hulls


def stair(height):
    """A flight up to the walk, to stand against the back of the wall. Climbs along +X."""
    p, hulls = [], []
    top = height + 0.1
    n = round(top / 0.2)
    rise, tread, width = top / n, 0.3, 1.5
    start = -n * tread / 2
    for i in range(n):
        x, z = start + i * tread, (i + 1) * rise
        block(p, "Stone", (x + tread / 2, 0, z - rise / 2), (tread + 0.04, width, rise), bevel=0.02, lump=0.005, res=0.15, chips=0.03)
        if z - rise > 0.01:
            block(p, "Stone", (x + tread / 2, 0, (z - rise) / 2), (tread - 0.01, width - 0.08, z - rise), bevel=0.03, lump=0.012, res=0.2)
        hulls.append(box_hull(x, x + tread, -width / 2, width / 2, 0, z))
    end = start + n * tread
    block(p, "Stone", (end + 0.75, 0, top - 0.1), (1.5, width, 0.2), bevel=0.025, lump=0.006, res=0.12)  # landing
    block(p, "Stone", (end + 0.75, 0, (top - 0.2) / 2), (1.4, width - 0.1, top - 0.2), bevel=0.04, lump=0.015, res=0.25)
    hulls.append(box_hull(end, end + 1.5, -width / 2, width / 2, 0, top))
    return p, hulls


TH, DOOR, ROOM = 2.9, 1.0, 3.4  # half the tower's width, half a doorway, height of the room on the walk


def tower(height, doors=(1, 3)):
    """A square tower that stands on the wall line: doorways on both sides let you walk straight through."""
    top = height + 0.1
    p, hulls = square(TH, top, True)
    block(p, "Stone", (0, 0, top - 0.1), (2 * TH - 0.5, 2 * TH - 0.5, 0.2), res=0.3, lump=0)  # the floor
    for turn in range(4):  # turns 1 and 3 face along the wall, so they get the doors
        move = Matrix.Rotation(turn * math.pi / 2, 4, 'Z') @ Matrix.Translation((-TH, -(TH - 0.3), top))
        door = turn in doors
        q, boxes = wall(2 * TH, ROOM, (TH - DOOR, TH + DOOR, 0.0, 1.6) if door else None, False, 0.6)
        if not door:
            slit(q, TH, -0.35, 1.7)
        for o in q:
            o.data.transform(move)
        p.extend(q)
        hulls += [[tuple(move @ Vector(c)) for c in box] for box in boxes]
        q = []
        for z0, z1 in courses(0, ROOM):  # quoins at the corners
            long, short = (1.0, 0.7) if len(q) % 2 else (0.7, 1.0)
            block(q, "Stone", (-TH - 0.07 + long / 2, -TH - 0.07 + short / 2, top + (z0 + z1) / 2), (long, short, z1 - z0 - 0.016),
                  bevel=0.06, lump=0.016, res=0.08, wonky=0.012, chips=0.07)
        for o in q:
            o.data.transform(Matrix.Rotation(turn * math.pi / 2, 4, 'Z'))
        p.extend(q)
    crown, _ = battlements(TH)
    for o in crown:
        o.data.transform(Matrix.Translation((0, 0, top + ROOM)))
    roof = pyramid_roof(TH - 0.25, 5.5, 0.45)
    roof = roof[0] if isinstance(roof, tuple) else roof
    for o in roof:
        o.data.transform(Matrix.Translation((0, 0, top + ROOM + 0.2)))
    hulls.append(box_hull(-TH - 0.4, TH + 0.4, -TH - 0.4, TH + 0.4, top + ROOM, top + ROOM + 0.18))
    return p + crown + roof, hulls


PIECES = {}
for h in (3, 6, 9):
    PIECES["Wall_Walk_%dm" % h] = lambda h=h: curtain(float(h))
    PIECES["Wall_Stair_%dm" % h] = lambda h=h: stair(float(h))
    PIECES["Wall_Tower_%dm" % h] = lambda h=h: tower(float(h))
kit = {}
for name, fn in PIECES.items():
    kit[name] = build(name, fn)

for o in kit.values():
    scene.collection.objects.unlink(o)


def place(name, x, y, turn=0):
    o = kit[name].copy()
    o.location, o.rotation_euler = (x, y, 0), (0, 0, math.radians(turn))
    scene.collection.objects.link(o)


for i in range(7):
    place("Wall_Walk_6m", i * L, 0)
place("Wall_Tower_6m", 13.0, 0)
place("Wall_Stair_6m", 3.0, BACK + 0.8)
world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.42, 0.62, 1)
sun = bpy.data.lights.new("sun", 'SUN')
sun.energy, sun.color = 3.5, (1.0, 0.85, 0.65)
s = bpy.data.objects.new("sun", sun)
s.rotation_euler = (math.radians(48), 0, math.radians(30))
scene.collection.objects.link(s)
cam = bpy.data.cameras.new("cam")
co = bpy.data.objects.new("cam", cam)
scene.collection.objects.link(co)
scene.camera = co
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
scene.cycles.device = 'GPU'
scene.cycles.samples = 48
scene.cycles.use_denoising = True
eye, target, cam.lens = Vector((-12, 15, 17)), Vector((8, 0.0, 7)), 36
co.location = eye
co.rotation_euler = (target - eye).to_track_quat('-Z', 'Y').to_euler()
scene.render.resolution_x, scene.render.resolution_y = 1500, 950
scene.render.filepath = os.path.join(SHOTS, "walls.png")
bpy.ops.render.render(write_still=True)
print("DONE")
