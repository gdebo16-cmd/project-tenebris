"""Uron ring-fort showcase, after Trelleborg: circular rampart, four gates on the axes, wood-paved crossroads, four quarters of four houses round a yard, a great hall (Lejre/Borg) cut away, and a Borgund-style stave tower.
Needs pieces_exterior/shared/interior/village.blend in <out_dir> (castle_kit.py, build_village.py). Kit files are not changed.
    python showcase.py <out_dir> <render_dir>
Writes uron_ringfort_layout.json (piece name, x, y, z in cm, turn about z in degrees) next to the renders, so the same town
can be rebuilt as an Unreal level: every entry is one separate, movable piece.
"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector as V, Matrix
import uron_shade as US

OUT, REN = sys.argv[1], sys.argv[2]
os.makedirs(REN, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"
sc.unit_settings.scale_length = 0.01
sc.unit_settings.length_unit = "CENTIMETERS"
for g in ("exterior", "shared", "interior", "village"):
    with bpy.data.libraries.load(os.path.join(OUT, f"pieces_{g}.blend")) as (src, dst):
        dst.meshes = list(src.meshes)

base = {}
for m in bpy.data.materials:
    base.setdefault(m.name.split(".")[0], m)
for me in bpy.data.meshes:
    for i, m in enumerate(me.materials):
        if m is not None:
            me.materials[i] = base[m.name.split(".")[0]]
for m in list(bpy.data.materials):
    if m is not base.get(m.name.split(".")[0]):
        bpy.data.materials.remove(m)

US.wood("MI_Uron_Wall", (0.30, 0.15, 0.05, 1), (0.62, 0.38, 0.13, 1))
US.wood("MI_Uron_Timber", (0.10, 0.045, 0.018, 1), (0.34, 0.18, 0.07, 1))
US.wood("MI_Uron_Roof", (0.20, 0.05, 0.025, 1), (0.48, 0.15, 0.06, 1), rough=0.8, moss=1.0)
US.stone("MI_Uron_Stone", (0.11, 0.11, 0.115, 1), (0.30, 0.285, 0.26, 1))
US.flat("MI_Uron_Iron", (0.03, 0.03, 0.032, 1), (0.10, 0.09, 0.09, 1), rough=0.45, metal=0.85, scale=0.2, edge_col=(0.45, 0.45, 0.47, 1), edge_amt=0.7)
US.flat("MI_Uron_Paint", (0.33, 0.04, 0.03, 1), (0.55, 0.08, 0.05, 1), rough=0.65, edge_col=(0.40, 0.25, 0.12, 1), edge_amt=0.75)
US.flat("MI_Uron_Cloth", (0.55, 0.50, 0.40, 1), (0.82, 0.76, 0.64, 1), rough=0.95, scale=0.05, edge_amt=0.15)
US.wood("M_UronCastleInt_Wall", (0.34, 0.19, 0.08, 1), (0.66, 0.42, 0.17, 1))
US.wood("M_UronCastleInt_Floor", (0.26, 0.14, 0.06, 1), (0.52, 0.32, 0.13, 1), ring=5.0)
US.wood("M_UronCastleInt_Timber", (0.10, 0.045, 0.018, 1), (0.34, 0.18, 0.07, 1))
US.stone("M_UronCastleInt_Stone", (0.12, 0.115, 0.12, 1), (0.31, 0.29, 0.265, 1))
US.flat("M_UronCastleInt_Metal", (0.03, 0.03, 0.032, 1), (0.10, 0.09, 0.09, 1), rough=0.45, metal=0.85, scale=0.2, edge_col=(0.45, 0.45, 0.47, 1), edge_amt=0.7)
US.flat("M_UronCastleInt_Paint", (0.33, 0.04, 0.03, 1), (0.55, 0.08, 0.05, 1), rough=0.65, edge_col=(0.40, 0.25, 0.12, 1), edge_amt=0.75)
US.flat("M_UronCastleInt_Fabric", (0.50, 0.14, 0.09, 1), (0.74, 0.30, 0.16, 1), rough=0.95, scale=0.05, edge_amt=0.15)
g = bpy.data.materials.get("M_UronCastleInt_Glow") or bpy.data.materials.new("M_UronCastleInt_Glow")
g.use_nodes = True
nt = g.node_tree
nt.nodes.clear()
em = nt.nodes.new("ShaderNodeEmission")
em.inputs["Color"].default_value = (1.0, 0.45, 0.1, 1)
em.inputs["Strength"].default_value = 14
nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])

LAYOUT = []


def M(n):
    for pre in ("SM_UronCastle_", "SM_Uron_"):
        if pre + n in bpy.data.meshes:
            return bpy.data.meshes[pre + n]
    raise KeyError(n)


def put(name, x, y, z=0.0, rz=0.0, grp=(0, 0, 0), s=1.0):
    """Place one piece. grp = (x, y, turn) of the building it belongs to: the piece's own place is turned with it."""
    gx, gy, gr = grp
    c, s_ = math.cos(math.radians(gr)), math.sin(math.radians(gr))
    wx, wy = gx + x * c - y * s_, gy + x * s_ + y * c
    wr = rz + gr
    me = M(name)
    ob = bpy.data.objects.new(me.name, me)
    ob.location = (wx, wy, z)
    ob.rotation_euler = (0, 0, math.radians(wr))
    ob.scale = (s, s, s)
    sc.collection.objects.link(ob)
    LAYOUT.append({"piece": me.name, "x": round(wx, 1), "y": round(wy, 1), "z": round(z, 1), "rot_z": round(wr % 360, 1), "scale": s})
    return ob


import uron_pieces as UP
ZR = UP._surface_z(200)


# ------------------------------------------------------------------ buildings
def longhouse(cx, cy, turn, cells=3, front=("window", "door", "window"), back="solid", stone_end=False, grp=None):
    G = (cx, cy, turn)
    xs = [(-(cells - 1) * 200 + 400 * i) for i in range(cells)]
    ex = cells * 200
    for i, x in enumerate(xs):
        put("foundation_stone_400", x, -400, grp=G)
        put("foundation_stone_400", x, 400, rz=180, grp=G)
        f = front[i % len(front)]
        put(f"wall_log_{f}_400", x, -400, grp=G)
        put("wall_log_window_400" if (i == len(xs) // 2 and back == "window") else "wall_log_solid_400", x, 400, rz=180, grp=G)
    for y in (-200, 200):
        for e in (-ex, ex):
            put("foundation_stone_400", e, y, rz=90, grp=G)
            put("wall_log_hall_door_400" if (y < 0 and e < 0) else "wall_log_solid_400", e, y, rz=90, grp=G)
            put("gable_half_R_400" if y < 0 else "gable_half_L_400", e, y, rz=90, grp=G)
    for e in (-ex, ex):
        for y in (-400, 400):
            put("post_corner", e, y, grp=G)
    for x in xs:
        put("roof_slope_shingle_400", x, -200, grp=G)
        put("roof_slope_shingle_400", x, 200, rz=180, grp=G)
        put("roof_ridge_400", x, 0, grp=G)
    for e in (-ex, ex):
        put("roof_finial_horns", e, 0, ZR + 20, grp=G)
    put("prop_chimney_stone", ex - 240, 480, grp=G)


def hall_cutaway(ox, oy):
    """Mead hall with its front wall left out, so the interior is on show."""
    G = (ox, oy, 0)
    for x in (-400, 0, 400):
        for y in (200, 600):
            put("Int_Floor_Flagstone_400" if x == 0 else "Int_Floor_Plank_400", x, y, grp=G)
    for z in (0, 300):
        for x in (-400, 0, 400):
            put("Int_Wall_Timber_Window_400" if x else "Int_Wall_Timber_400", x, 800, z, 180, grp=G)
        for y, nm in ((200, "Int_Wall_Timber_Window_400"), (600, "Int_Wall_Timber_400")):
            put(nm, 600, y, z, 90, grp=G)
        for y, nm in ((200, "Int_Wall_Timber_Arch_400" if z == 0 else "Int_Wall_Timber_Window_400"), (600, "Int_Wall_Timber_Window_400")):
            put(nm, -600, y, z, -90, grp=G)
    put("Int_Gallery_Stair_Gap_400", 400, 200, 300, -90, grp=G)
    put("Int_Gallery_400", 400, 600, 300, -90, grp=G)
    put("Int_Stairs_Grand_300", 200, 200, 0, -90, grp=G)
    put("Int_Hearth_Long_400", 0, 420, grp=G)
    put("Int_Dais_400", 0, 600, grp=G)
    put("Int_Jarl_Seat", 0, 735, 30, 180, grp=G)
    put("Int_Table_Long", 0, 520, grp=G)
    put("Int_Bench_Long", 0, 590, grp=G)
    put("Int_Table_Long", -200, 270, grp=G)
    put("Int_Bench_Long", -200, 200, grp=G)
    put("Int_Bench_Long", -200, 340, grp=G)
    for px, py in ((-300, 340), (-300, 700), (300, 700)):
        put("Int_Post_Dragon_300", px, py, grp=G)
    put("Int_Chandelier_Wheel", 0, 400, 300, grp=G)
    for bx in (-200, 0, 200):
        put("Int_Banner_Hanging", bx, 764, 0, 180, grp=G)
    put("Int_Shield_Row_400", -400, 752, 0, 180, grp=G)
    put("Int_Weapon_Rack", -480, 700, 0, 180, grp=G)
    for sx, sy, r in ((-556, 300, -90), (556, 300, 90), (-556, 600, -90), (556, 600, 90)):
        put("Int_Sconce_Torch", sx, sy, 0, r, grp=G)
    for x in (-400, 0, 400):
        put("Int_Truss_800", x, 400, 900, grp=G)
        put("roof_slope_shingle_400", x, 200, 300, grp=G)
        put("roof_slope_shingle_400", x, 600, 300, 180, grp=G)
        put("roof_ridge_400", x, 400, 300, grp=G)
    for e in (-600, 600):
        put("gable_half_R_400", e, 200, 300, 90, grp=G)
        put("gable_half_L_400", e, 600, 300, 90, grp=G)


# ------------------------------------------------------------------ the ring fort
N = 64                       # sides of the rampart (a multiple of 4, so the four gates sit on the axes)
SIDE = 400
RM = SIDE / (2 * math.tan(math.pi / N))     # wall centre-line radius
RC = SIDE / (2 * math.sin(math.pi / N))     # radius of the corners
GATES = {0, N // 4, N // 2, 3 * N // 4}
for k in range(N):
    th = 360.0 * k / N
    x, y = RM * math.cos(math.radians(th)), RM * math.sin(math.radians(th))
    if k in GATES:
        put("Curtain_Gate_400", x, y, 0, th + 90)
        for lf in ("Curtain_Gate_Leaf_L_132", "Curtain_Gate_Leaf_R_132"):
            sgn = -1 if "_L_" in lf else 1
            lx = x + sgn * 132 * math.cos(math.radians(th + 90))
            ly = y + sgn * 132 * math.sin(math.radians(th + 90))
            put(lf, lx, ly, 0, th + 90)
        put("Gatehouse_Chamber_400", x, y, 600, th + 90)
        put("tower_roof_400", x, y, 900, th + 90)
    else:
        put("Curtain_Wall_400", x, y, 0, th + 90)
# corner towers at the diagonals
for q in range(4):
    th = 360.0 * (N // 8 + q * N // 4 + 0.5) / N * 1.0
    th = 45.0 + 90.0 * q
    kk = round(th / (360.0 / N) - 0.5)
    a = math.radians((kk + 0.5) * 360.0 / N)
    tx, ty = RC * math.cos(a), RC * math.sin(a)
    put("Tower_Base_300", tx, ty, 0, math.degrees(a) + 90)
    put("Tower_Mid_300", tx, ty, 300, math.degrees(a) + 90)
    put("Tower_Mid_Walkdoor_300", tx, ty, 600, math.degrees(a) + 90)
    put("Tower_Hoarding_300", tx, ty, 900, math.degrees(a) + 90)
    put("tower_roof_400", tx, ty, 1122, math.degrees(a) + 90)

# the two timber-paved roads that cross at the middle
for t in range(-int(RM) // 400 * 400 + 400, int(RM) - 400, 400):
    put("Int_Floor_Plank_400", t, 0)
    if abs(t) > 200:
        put("Int_Floor_Plank_400", 0, t, 0, 90)
put("Int_Floor_Plank_400", 0, 0)
put("prop_well_stone", 300, 300)
put("prop_banner_pole", -300, 300)
put("prop_banner_pole", 300, -300)
for gx, gy in ((RM - 250, 0), (-RM + 250, 0), (0, RM - 250), (0, -RM + 250)):
    put("Brazier_Stand", gx, gy + 250)
    put("Brazier_Stand", gx, gy - 250)


def pinwheel(cx, cy, d=1000):
    """Trelleborg's quarter: four houses round a square yard, each facing in."""
    longhouse(cx, cy - d, 0, 2, ("window", "door"), "solid")
    longhouse(cx + d, cy, 90, 2, ("window", "door"), "solid")
    longhouse(cx, cy + d, 180, 2, ("window", "door"), "solid")
    longhouse(cx - d, cy, 270, 2, ("window", "door"), "solid")
    put("prop_well_stone", cx, cy)
    put("prop_barrel", cx + 130, cy + 90)
    put("prop_crate", cx - 140, cy - 60)
    put("prop_firewood_stack", cx - 40, cy + 170)


def great_hall(ox, oy, nx=5):
    """A long hall in the manner of Lejre and Borg: central aisle, hearths, high seat. Front wall and near roof left off."""
    G = (ox, oy, 0)
    ex = nx * 200
    xs = [-(nx - 1) * 200 + 400 * i for i in range(nx)]
    for i, x in enumerate(xs):
        for y in (200, 600):
            put("Int_Floor_Flagstone_400" if i % 2 == 0 else "Int_Floor_Plank_400", x, y, grp=G)
        for z in (0, 300):
            put("Int_Wall_Timber_Window_400" if i % 2 else "Int_Wall_Timber_400", x, 800, z, 180, grp=G)
        put("Int_Hearth_Long_400" if i % 2 == 0 else "Int_Table_Long", x, 420 if i % 2 == 0 else 520, grp=G)
        if i % 2:
            put("Int_Bench_Long", x, 590, grp=G)
            put("Int_Bench_Long", x, 450, grp=G)
        put("Int_Truss_800", x, 400, 300, grp=G)
        put("roof_slope_shingle_400", x, 600, 300, 180, grp=G)
        put("roof_ridge_400", x, 400, 300, grp=G)
        put("Int_Chandelier_Wheel", x, 400, 300, grp=G) if i % 2 == 0 else None
    for z in (0, 300):
        for y in (200, 600):
            put("Int_Wall_Timber_Door_400" if (z == 0 and y == 200 and False) else "Int_Wall_Timber_Window_400" if z else "Int_Wall_Timber_400", ex, y, z, 90, grp=G)
            put("Int_Wall_Timber_Arch_400" if (z == 0 and y == 200) else "Int_Wall_Timber_Window_400", -ex, y, z, -90, grp=G)
    for e in (-ex, ex):
        put("gable_half_L_400", e, 600, 300, 90, grp=G)
        put("roof_finial_horns", e, 400, 300 + ZR + 20, grp=G)
    for j in range(-(nx // 2), nx // 2 + 1):
        px = j * 400 + 200 if nx % 2 == 0 else j * 400
    for px in [-ex + 400 * k for k in range(1, nx)]:
        put("Int_Post_Dragon_300", px, 340, grp=G)
        put("Int_Post_Carved_300" if "Int_Post_Carved_300" in [m.name[len("SM_UronCastle_"):] for m in bpy.data.meshes] else "Int_Post_Dragon_300", px, 700, grp=G)
    # high seat and dais at the west end, stair + gallery at the east end
    put("Int_Dais_400", -ex + 200, 600, grp=G)
    put("Int_Jarl_Seat", -ex + 200, 735, 30, 180, grp=G)
    for bx in (-ex + 120, -ex + 280):
        put("Int_Banner_Hanging", bx, 764, 0, 180, grp=G)
    put("Int_Weapon_Rack", -ex + 60, 640, 0, 180, grp=G)
    put("Int_Shield_Row_400", -ex + 600, 752, 0, 180, grp=G)
    put("Int_Stairs_Grand_300", ex - 400, 200, 0, -90, grp=G)
    put("Int_Gallery_Stair_Gap_400", ex - 200, 200, 300, -90, grp=G)
    put("Int_Gallery_400", ex - 200, 600, 300, -90, grp=G)
    put("Int_Bed_Box", ex - 150, 650, 300, 180, grp=G)
    put("Int_Chest_Carved", ex - 300, 700, 300, 180, grp=G)
    for sx in (-ex + 46, ex - 46):
        put("Int_Sconce_Torch", sx - 10 if sx < 0 else sx + 10, 300, 0, -90 if sx < 0 else 90, grp=G)


def stave_tower(cx, cy):
    """After Borgund: a stone-footed nave under tiered shingle roofs, a steeple on the ridge, dragon heads on every gable."""
    G = (cx, cy, 0)
    longhouse(cx, cy, 0, 3, ("door", "window", "window"), "solid")
    # tiered steeple on the ridge: hoarding stage, big roof, second hoarding, small roof, spire
    put("Tower_Hoarding_300", 0, 0, ZR - 40, grp=G, s=0.8)
    put("tower_roof_400", 0, 0, ZR + 230, grp=G, s=0.8)
    put("Tower_Hoarding_300", 0, 0, ZR + 400, grp=G, s=0.45)
    put("tower_roof_400", 0, 0, ZR + 530, grp=G, s=0.5)
    # lower aisle roofs ring: pyramids at the four corners, like the lower tiers
    for px, py in ((-620, -420), (620, -420), (-620, 420), (620, 420)):
        put("tower_roof_400", px, py, -80, grp=G, s=0.7)
        put("roof_finial_horns", px, py, ZR * 0 + 200, grp=G)


pinwheel(1750, -1750, 1000)
pinwheel(-1750, -1750, 1000)
great_hall(1800, 1100)           # north-east quarter: the great hall
stave_tower(-1750, 1750)        # north-west quarter: the church
for px, py in ((0, 1300), (0, -1300), (1300, 0), (-1300, 0)):
    put("prop_barrel", px + 300, py + 220)
    put("prop_crate", px + 360, py + 250)

json.dump(LAYOUT, open(os.path.join(REN, "uron_ringfort_layout.json"), "w"), indent=0)
print("pieces placed", len(LAYOUT), flush=True)

# ------------------------------------------------------------------ scene
world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.60, 0.70, 0.82, 1)
bg.inputs["Strength"].default_value = 1.15
bpy.ops.mesh.primitive_plane_add(size=600000, location=(0, 0, -2))
gr = bpy.context.active_object
gr.data.materials.append(US.flat("pv_ground", (0.07, 0.10, 0.03, 1), (0.20, 0.25, 0.08, 1), rough=0.95, scale=0.02, edge_amt=0.0))
sun = bpy.data.lights.new("sun", "SUN")
sun.energy = 4.2
sun.angle = math.radians(4)
so = bpy.data.objects.new("sun", sun)
so.rotation_euler = (math.radians(48), 0, math.radians(-40))
sc.collection.objects.link(so)
for (x, y, z, e) in ((1800, 1500, 520, 140000), (1000, 1500, 520, 90000), (2600, 1500, 520, 90000), (-1750, 1750, 700, 60000)):
    l = bpy.data.lights.new("p", "POINT")
    l.energy = e
    l.shadow_soft_size = 25
    l.color = (1.0, 0.72, 0.45)
    o = bpy.data.objects.new("p", l)
    o.location = (x, y, z)
    sc.collection.objects.link(o)
cam = bpy.data.cameras.new("cam")
cam.clip_start, cam.clip_end = 2, 90000
co = bpy.data.objects.new("cam", cam)
sc.collection.objects.link(co)
sc.camera = co
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 36
sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"


def shot(name, loc, tgt, lens, w=1600, h=900):
    cam.lens = lens
    co.location = loc
    co.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(REN, name + ".png")
    bpy.ops.render.render(write_still=True)


ONLY = os.environ.get("SHOTS", "hero,hall,plan,church").split(",")
if "hero" in ONLY:
    shot("ringfort_hero", (-5200, -9800, 5600), (0, 400, 300), 28)
if "hall" in ONLY:
    shot("ringfort_hall_cutaway", (1800, 150, 650), (1800, 1500, 330), 24)
if "church" in ONLY:
    shot("ringfort_stave_tower", (-1750, -600, 1500), (-1750, 1750, 650), 30)
if "plan" in ONLY:
    cam.type = "ORTHO"
    cam.ortho_scale = 9000
    co.location = (0, 0, 9000)
    co.rotation_euler = (0, 0, 0)
    sc.render.resolution_x, sc.render.resolution_y = 1400, 1400
    sc.render.filepath = os.path.join(REN, "ringfort_plan.png")
    bpy.ops.render.render(write_still=True)
print("rendered")
