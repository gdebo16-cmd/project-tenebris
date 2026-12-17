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
    def to_world(s, x, y):
        a = math.radians(s.turn); c, sn = math.cos(a), math.sin(a)
        return s.x + x * c - y * sn, s.y + x * sn + y * c
    def sub(s, x, y, turn=0, z=0):
        wx, wy = s.to_world(x, y)
        return Frame(wx, wy, s.turn + turn, s.z + z)
    def put(s, name, x, y, z=0, turn=0, mirror=False, scale=(1, 1, 1)):
        wx, wy = s.to_world(x, y)
        o = ALL[name].copy(); o.location = (wx, wy, s.z + z)
        o.rotation_euler = (0, 0, math.radians(turn + s.turn))
        o.scale = ((-1 if mirror else 1) * scale[0], scale[1], scale[2])
        scene.collection.objects.link(o)
        rz = (turn + s.turn + 180) % 360 - 180
        LAYOUT.append({"piece": ALL[name].name, "location_m": [round(wx, 3), round(wy, 3), round(s.z + z, 3)],
                       "rotation_z_deg": round(rz, 3), "mirror_x": mirror, "scale": [round(v, 4) for v in o.scale],
                       "unreal_loc_cm": [round(wx * 100, 1), round(-wy * 100, 1), round((s.z + z) * 100, 1)], "unreal_yaw": round(-rz, 3)})
        return o


def perimeter(f, W, D, z, pick):
    """Wall pieces round a W x D (metres, multiples of 3) block; pick(side, i, n) gives the piece name or None."""
    for i in range(W // 3):
        n = pick("front", i, W // 3); n and f.put(n, 3 * i, 0, z)
        n = pick("back", i, W // 3); n and f.put(n, 3 * i + 3, D, z, 180)
    for j in range(D // 3):
        n = pick("right", j, D // 3); n and f.put(n, W, 3 * j, z, 90)
        n = pick("left", j, D // 3); n and f.put(n, 0, 3 * j + 3, z, -90)


def corners(f, W, D, z, name):
    for (cx, cy, t) in ((0, 0, 0), (W, 0, 90), (W, D, 180), (0, D, -90)):
        f.put(name, cx, cy, z, t)


def roof_x(f, L, zr, dormers=()):
    """Roof over a block L long (local x) and 6 deep, ridge along x, gables at both ends."""
    for i in range(L // 3):
        f.put("Roof", 3 * i, 0, zr); f.put("Roof", 3 * i + 3, 6, zr, 180)
    f.put("Roof_Verge", 0, 0, zr); f.put("Roof_Verge", L, 0, zr, 0, True)
    f.put("Roof_Verge", L, 6, zr, 180); f.put("Roof_Verge", 0, 6, zr, 180, True)
    f.put("Gable", L, 0, zr, 90); f.put("Gable", L, 6, zr, 90, True)
    f.put("Gable", 0, 0, zr, -90, True); f.put("Gable", 0, 6, zr, -90)
    for x in dormers:
        f.put("Dormer", x, 0.55, zr + roof_z(0.55) + 0.02)


def house(f, W=6, D=6, floors=2, ridge="x", ground="stone", door=0, turret=None, dormers=False, r=None):
    """A house of W x D metres (multiples of 3). Front faces -Y. ridge "x" needs D == 6 (eaves to the street),
    ridge "y" needs W == 6 (gable to the street). ground: "stone" or "timber". turret: None, "left" or "right"."""
    r = r or rng
    nW = W // 3
    def g_pick(side, i, n):
        if ground == "stone":
            if side == "front": return "Stone_Door" if i == door else "Stone_Window"
            return "Stone_Window" if r.random() < 0.35 else "Stone_Wall"
        if side == "front": return "Timber_Door" if i == door else "Timber_Window"
        return "Timber_Window" if r.random() < 0.35 else "Timber_Wall"
    perimeter(f, W, D, 0, g_pick)
    if ground == "stone": corners(f, W, D, 0, "Stone_Corner")
    f.put("Door", 3 * door + 0.8, 0.0, 0)
    for fl in range(1, floors):
        z = 3 * fl
        for ix in range(nW):
            for iy in range(D // 3):
                f.put("Floor", 3 * ix, 3 * iy, z)
        perimeter(f, W, D, z, lambda side, i, n: "Jetty_Window" if side == "front" or r.random() < 0.4 else "Jetty_Wall")
        corners(f, W, D, z, "Jetty_Corner")
    zr = 3 * floors
    if ridge == "x":
        roof_x(f, W, zr, dormers=[3 * i + 1.5 for i in range(nW) if dormers and i % 2 == 1])
    else:
        roof_x(f.sub(W, 0, 90), D, zr)
    if turret and floors >= 2:
        t = f.sub(0, 0) if turret == "left" else f.sub(W, 0, 90)
        t.put("Turret_Base", 0, 0, 3)
        for fl in range(1, floors):
            t.put("Turret_Drum", 0, 0, 3 * fl)
        t.put("Turret_Drum", 0, 0, zr)          # one storey above the eaves so the spire clears the roof
        t.put("Turret_Spire", 0, 0, zr + 3)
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
    house(Frame(0, 0, 0), W=9, D=6, floors=3, ridge="x", ground="stone", door=1, turret="left", dormers=True)
    house(Frame(12, 0, 0), W=6, D=12, floors=2, ridge="y", ground="timber", door=0)
    SHOTS_LIST = [("house", (-12, -22, 10), (9, 4, 5.0), 34)]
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
