# Wall, fence and road pieces for the line drawing tools. Pieces run along X, centred on the origin.
# blender -b -P Tools/line_kit.py -- <fbx out folder> <preview folder>
import os

# reuse the house kit's materials and shape helpers without building the house
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "house_kit.py")).read()
exec(compile(_src[:_src.index("kit = {name: build")], "house_kit.py", "exec"))

L = 2.0  # length of one piece


def fence():
    p = []
    for z in (0.42, 0.86):
        block(p, "Timber", (0, 0.05, z + rnd.uniform(-0.02, 0.02)), (L + 0.02, 0.07, 0.11), bevel=0.018, lump=0.006, wonky=0.006, chips=0.04)
    x = -L / 2 + 0.17
    while x < L / 2 - 0.05:
        h = rnd.uniform(0.98, 1.14)
        solid_extrude(p, "Timber", [(-0.045, 0.06), (0.012, 0.06), (0.012, h - 0.07), (-0.016, h), (-0.045, h - 0.09)], x - 0.065, x + 0.065)
        for z in (0.42, 0.86):
            block(p, "Iron", (x, -0.052, z), (0.022, 0.014, 0.022), bevel=0.006, lump=0, res=1)
        x += rnd.uniform(0.19, 0.22)
    return p, [box_hull(-L / 2, L / 2, -0.08, 0.1, 0, 1.1)]


def fence_post():
    p = []
    block(p, "Timber", (0, 0.02, 0.63), (0.17, 0.17, 1.3), bevel=0.04, lump=0.009, wonky=0.012, chips=0.06)
    block(p, "Timber", (0, 0.02, 1.31), (0.2, 0.2, 0.07), bevel=0.03, lump=0.006, chips=0.03)
    return p, [box_hull(-0.1, 0.1, -0.08, 0.12, 0, 1.35)]


def courses(p, heights, depth, z=0.0):
    for row, h in enumerate(heights):
        x = -L / 2
        first = row % 2 == 1
        while x < L / 2 - 0.01:
            w = rnd.uniform(0.16, 0.26) if first else rnd.uniform(0.3, 0.55)
            first = False
            end = min(L / 2, x + w)
            if L / 2 - end < 0.16:
                end = L / 2
            for side in (-1, 1):
                d = depth - row * 0.015
                block(p, "Stone", ((x + end) / 2, side * d / 4 + rnd.uniform(-0.012, 0.012), z + h / 2),
                      (end - x - 0.014, d / 2 + 0.02, h - 0.012), bevel=0.045, lump=0.018, res=0.05, wonky=0.014, chips=0.07)
            x = end
        z += h
    return z


def stone_wall_run():
    p = []
    top = courses(p, (0.3, 0.26, 0.24, 0.22), 0.46)
    x = -L / 2
    while x < L / 2 - 0.01:
        end = min(L / 2, x + rnd.uniform(0.32, 0.5))
        if L / 2 - end < 0.18:
            end = L / 2
        block(p, "Stone", ((x + end) / 2, 0, top + 0.055), (end - x - 0.012, 0.54, 0.12), bevel=0.04, lump=0.012, chips=0.05, wonky=0.01)
        x = end
    return p, [box_hull(-L / 2, L / 2, -0.25, 0.25, 0, top + 0.12)]


def wall_pier():
    p, z = [], 0.0
    for i, h in enumerate((0.32, 0.28, 0.26, 0.24, 0.2)):
        block(p, "Stone", (rnd.uniform(-0.012, 0.012), rnd.uniform(-0.012, 0.012), z + h / 2), (0.64 - i * 0.012, 0.64 - i * 0.012, h - 0.014),
              bevel=0.06, lump=0.02, res=0.05, wonky=0.016, chips=0.07)
        z += h
    block(p, "Stone", (0, 0, z + 0.06), (0.74, 0.74, 0.12), bevel=0.04, lump=0.01, chips=0.05)
    drum_pts = [(0.3, 0.0), (-0.3, 0.0), (0.0, 0.2)]
    prism(p, "Stone", [(x, z + 0.11 + y) for x, y in drum_pts], -0.3, 0.3)
    return p, [box_hull(-0.35, 0.35, -0.35, 0.35, 0, z + 0.12)]


def road():
    """4 m wide cobbled strip with raised kerbs."""
    p = []
    block(p, "Stone", (0, 0, -0.04), (L, 3.7, 0.08), res=1, lump=0)
    y, row = -1.82, 0
    while y < 1.8:
        w = min(rnd.uniform(0.17, 0.24), 1.82 - y)
        x = -L / 2 - (0.1 if row % 2 else 0)
        while x < L / 2 - 0.02:
            a, b = max(-L / 2, x), min(L / 2, x + rnd.uniform(0.17, 0.3))
            x = b
            if b - a < 0.05:
                continue
            crown = 0.035 * (1 - ((y + w / 2) / 1.9) ** 2)
            block(p, "Stone", ((a + b) / 2, y + w / 2, crown + rnd.uniform(-0.008, 0.008)), (b - a - 0.016, w - 0.016, 0.07),
                  bevel=0.028, lump=0.007, res=0.09, wonky=0.012, chips=0.03)
        y, row = y + w, row + 1
    for side in (-1, 1):
        x = -L / 2
        while x < L / 2 - 0.01:
            end = min(L / 2, x + rnd.uniform(0.45, 0.75))
            if L / 2 - end < 0.25:
                end = L / 2
            block(p, "Stone", ((x + end) / 2, side * 1.93, 0.05), (end - x - 0.014, 0.2, 0.18), bevel=0.045, lump=0.012, chips=0.05, wonky=0.008)
            x = end
    return p, [box_hull(-L / 2, L / 2, -1.82, 1.82, -0.08, 0.05), box_hull(-L / 2, L / 2, -2.03, -1.83, -0.04, 0.14),
               box_hull(-L / 2, L / 2, 1.83, 2.03, -0.04, 0.14)]


LINES = {"Line_Fence": fence, "Line_FencePost": fence_post, "Line_Wall": stone_wall_run, "Line_WallPier": wall_pier, "Line_Road": road}
kit = {name: build(name, fn) for name, fn in LINES.items()}
for o in kit.values():
    scene.collection.objects.unlink(o)


def place(name, x, y):
    o = kit[name].copy()
    o.location = (x, y, 0)
    scene.collection.objects.link(o)


for i in range(4):
    x = 1 + i * L
    place("Line_Wall", x, 0)
    place("Line_Fence", x, -2.2)
    place("Line_Road", x, -5.2)
for x in (0, 8):
    place("Line_WallPier", x, 0)
for x in range(0, 9, 2):
    place("Line_FencePost", x, -2.2)

bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=60)
bm.transform(Matrix.Translation((0, 0, -0.05)))
piece_object("ground", bm, "Stone").data.materials[0] = material("Dirt", (0.07, 0.05, 0.032), (0.17, 0.13, 0.085), 1.4)
world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.28, 0.36, 0.62, 1)
bg.inputs[1].default_value = 0.75
sun = bpy.data.lights.new("sun", 'SUN')
sun.energy, sun.color, sun.angle = 3.6, (1.0, 0.82, 0.6), 0.02
s = bpy.data.objects.new("sun", sun)
s.rotation_euler = (math.radians(55), 0, math.radians(-35))
scene.collection.objects.link(s)
cam = bpy.data.cameras.new("cam")
co = bpy.data.objects.new("cam", cam)
scene.collection.objects.link(co)
scene.camera = co
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
if any(d.type == 'OPTIX' for d in prefs.devices):
    for d in prefs.devices:
        d.use = d.type == 'OPTIX'
    scene.cycles.device = 'GPU'
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
eye, target, cam.lens = Vector((-4.5, -10.5, 4.6)), Vector((3.6, -2.4, 0.2)), 42
co.location = eye
co.rotation_euler = (target - eye).to_track_quat('-Z', 'Y').to_euler()
scene.render.resolution_x, scene.render.resolution_y = 1400, 900
scene.render.filepath = os.path.join(SHOTS, "lines.png")
bpy.ops.render.render(write_still=True)
print("DONE", scene.cycles.device)
