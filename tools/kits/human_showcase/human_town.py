"""Human model-town showcase: castle on the north, a walled town street running south from its gate.
Pieces are the unchanged reference kits (ref/), placed on the 3 m grid; every placed piece is written to layout.json
(name + location + rotation + scale) for a later Unreal level.
  python human_town.py <out dir> [house|town] [quick]
"""
import os, sys, json, math, random
ARGV = list(sys.argv); OUT_DIR = sys.argv[1]; MODE = sys.argv[2] if len(sys.argv) > 2 else "town"; QUICK = "quick" in sys.argv
_here = os.path.dirname(os.path.abspath(__file__))
os.environ["SHOWCASE_DIR"] = _here
exec(open(os.path.join(_here, "build_kits.py")).read())
from mathutils import Vector, Matrix
os.makedirs(OUT_DIR, exist_ok=True)
rng = random.Random(11)
LAYOUT = []
ALL = {}
for d, pre in ((kitH, "SM_HK_"), (kitC, "SM_HK_Castle_"), (kitX, "SM_HK_")):
    for k, v in d.items():
        ALL[k if d is not kitC else "C_" + k] = v
        if d is kitX: ALL[k] = v

class Frame:
    """A placement frame: local (x, y, turn) to world."""
    def __init__(s, x=0, y=0, turn=0, z=0): s.x, s.y, s.turn, s.z = x, y, turn, z
    def put(s, name, x, y, z=0, turn=0, mirror=False):
        a = math.radians(s.turn); c, sn = math.cos(a), math.sin(a)
        wx, wy = s.x + x * c - y * sn, s.y + x * sn + y * c
        o = ALL[name].copy(); o.location = (wx, wy, s.z + z)
        o.rotation_euler = (0, 0, math.radians(turn + s.turn))
        if mirror: o.scale = (-1, 1, 1)
        scene.collection.objects.link(o)
        LAYOUT.append({"piece": ALL[name].name, "location": [round(wx, 3), round(wy, 3), round(s.z + z, 3)],
                       "rotation_z_deg": round(turn + s.turn, 3), "scale": [-1 if mirror else 1, 1, 1]})
        return o

def house(f, floors=2, door_x=0, stone_top=False, turret=False, dormers=True, win_side=True):
    """6 x 6 m house, front faces -Y of its frame; ridge runs along X."""
    P = f.put
    for i in range(2):
        P("Stone_Door" if i == door_x // 3 else "Stone_Window", 3 * i, 0, 0)
        P("Stone_Window" if win_side and i == 0 else "Stone_Wall", 3 * i + 3, 6, 0, 180)
        P("Stone_Wall" if not win_side or i else "Stone_Window", 6, 3 * i, 0, 90)
        P("Stone_Window" if win_side and i == 1 else "Stone_Wall", 0, 3 * i + 3, 0, -90)
    for (cx, cy, t) in ((0, 0, 0), (6, 0, 90), (6, 6, 180), (0, 6, -90)):
        P("Stone_Corner", cx, cy, 0, t)
    if door_x == 0: P("Door", 0.8, 0.0, 0, 0)
    else: P("Door", 3.8, 0.0, 0, 0)
    for fl in range(1, floors):
        z = 3 * fl
        for ix in (0, 3):
            for iy in (0, 3):
                P("Floor", ix, iy, z)
        for i in range(2):
            P("Jetty_Window", 3 * i, 0, z)
            P("Jetty_Wall", 3 * i + 3, 6, z, 180)
            P("Jetty_Window" if win_side else "Jetty_Wall", 6, 3 * i, z, 90)
            P("Jetty_Wall", 0, 3 * i + 3, z, -90)
        for (cx, cy, t) in ((0, 0, 0), (6, 0, 90), (6, 6, 180), (0, 6, -90)):
            P("Jetty_Corner", cx, cy, z, t)
    zr = 3 * floors
    for i in range(2):
        P("Roof", 3 * i, 0, zr)
        P("Roof", 3 * i + 3, 6, zr, 180)
    for x, m in ((0, False), (6, True)):
        P("Roof_Verge", x, 0, zr, 0, m)
        P("Roof_Verge", 6 - x, 6, zr, 180, m)
    P("Gable", 6, 0, zr, 90); P("Gable", 6, 6, zr, 90, True)     # right end faces +X
    P("Gable", 0, 0, zr, -90, True); P("Gable", 0, 6, zr, -90)   # left end faces -X
    return f

# ---------------------------------------------------------------- ground and street
def ground(sx, sy, w, h, name, dark, light, scale, z=-0.01):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1)
    bm.transform(Matrix.Translation((sx, sy, z)) @ Matrix.Diagonal((w / 2, h / 2, 1, 1)))
    ob = piece_object(name, bm, "Stone")
    ob.data.materials[0] = material(name, dark, light, scale)
    return ob

if MODE == "house":
    ground(0, 0, 80, 80, "Grass", (0.04, 0.07, 0.025), (0.12, 0.17, 0.06), 1.8)
    house(Frame(0, 0, 0), floors=2, door_x=3)
    SHOTS_LIST = [("house", (-14, -14, 8), (3, 3, 5.5), 40)]
else:
    exec(open(os.path.join(_here, "town_layout.py")).read())


if "debug" in ARGV:
    for o in scene.objects:
        if o.name.startswith("SM_HK") and o.type == 'MESH':
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            print("BB", o.name[:28].ljust(28), [round(min(v[i] for v in bb), 1) for i in range(3)], [round(max(v[i] for v in bb), 1) for i in range(3)])
    sys.exit()
if "debug" in ARGV:
    for o in scene.objects:
        if o.name.startswith("SM_HK") and o.type == 'MESH':
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            print("BB", o.name[:28].ljust(28), [round(min(v[i] for v in bb), 1) for i in range(3)], [round(max(v[i] for v in bb), 1) for i in range(3)])
    sys.exit()
# ---------------------------------------------------------------- light, camera, render
glow = MATS["Glass"].node_tree.nodes["Principled BSDF"]
glow.inputs["Emission Color"].default_value = (1.0, 0.55, 0.18, 1); glow.inputs["Emission Strength"].default_value = 2.2
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.42, 0.52, 0.72, 1); bg.inputs[1].default_value = 0.9
sun = bpy.data.lights.new("sun", 'SUN'); sun.energy, sun.color, sun.angle = 3.4, (1.0, 0.86, 0.68), 0.02
s_ = bpy.data.objects.new("sun", sun); s_.rotation_euler = (math.radians(52), 0, math.radians(-38)); scene.collection.objects.link(s_)
cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); scene.collection.objects.link(co); scene.camera = co
scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'
scene.cycles.samples = 16 if QUICK else 32; scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'
for name, eye, target, lens in SHOTS_LIST:
    co.location, cam.lens = eye, lens
    co.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x, scene.render.resolution_y = (900, 600) if QUICK else (1600, 1000)
    scene.render.filepath = os.path.join(OUT_DIR, "human_town_" + name + ".png")
    bpy.ops.render.render(write_still=True)
json.dump({"note": "piece names are the reference kit FBX names (SM_HK_*); units metres, Blender axes (Z up), rotation about Z in degrees",
           "pieces": LAYOUT}, open(os.path.join(OUT_DIR, "layout.json"), "w"), indent=1)
print("LAYOUT", len(LAYOUT))
