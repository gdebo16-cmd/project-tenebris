"""Uron CASTLE: one joined timber-and-stone quadrangle around a courtyard (after Akershus/Bergenhus massing): great hall, throne room, chapel, dungeon, lodgings, stairs; MODE=cut removes the south range and the courtyard faces.
Needs pieces_exterior/shared/interior/village.blend in <out_dir> (castle_kit.py, build_village.py). Kit files are not changed.
    python showcase.py <out_dir> <render_dir>
Writes uron_castle_layout_%s.json (piece name, x, y, z in cm, turn about z in degrees) next to the renders, so the same town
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


# ------------------------------------------------------------------ the castle
MODE = os.environ.get("MODE", "closed")
CUT = MODE == "cut"
P = 1400          # outer half-size; courtyard half-size 600; ranges 800 deep, corner blocks 800 x 800
CS = (-1200, -800, -400, 0, 400, 800, 1200)
LV = {"plinth": -300, "g": 0, "u1": 300, "u2": 600}


def inner_removed(x, y):
    """In the cutaway: courtyard faces of north, east, west ranges and the whole south range are gone."""
    return CUT


def wallname(z, i):
    if z == -300:
        return "Keep_Wall_Window_300" if i % 2 else "Keep_Wall_300"
    if z == 0:
        return "Keep_Wall_300"
    if z == 300:
        return "Keep_Upper_Jetty_Window_300" if i % 2 == 0 else "Keep_Upper_Jetty_300"
    return "Keep_Upper_Jetty_Window_300" if i % 2 else "Keep_Upper_Jetty_300"


# outer perimeter, all four storeys
for z in (-300, 0, 300, 600):
    for i, c in enumerate(CS):
        if CUT and abs(c) <= 1200:
            pass
        for (px, py, rz) in ((c, -P, 0), (c, P, 180), (-P, c, -90), (P, c, 90)):
            if CUT and py == -P:
                continue
            nm = wallname(z, i)
            if z == 0 and px == 0 and py == -P:
                nm = "Keep_Wall_Door_300"
            put(nm, px, py, z, rz)
# courtyard faces (inner perimeter)
if not CUT:
    for z in (-300, 0, 300, 600):
        for i, c in enumerate((-400, 0, 400)):
            for (px, py, rz) in ((c, 600, 0), (c, -600, 180), (-600, c, -90), (600, c, 90)):
                nm = wallname(z, i + 1)
                if z == 0 and abs(c) == 0 and py == -600:
                    nm = "Keep_Wall_Door_300"
                if z == 0 and c == 0 and px == 600:
                    nm = "Keep_Wall_Door_300"
                put(nm, px, py, z, rz)
else:
    # cutaway keeps the plinth under the north and west ranges, so the dungeon level reads as a base
    for z in (-300,):
        for c in (-400, 0, 400):
            put("Keep_Wall_300", c, 600, z, 0)
            put("Keep_Wall_300", -600, c, z, -90)
# corner piers
for sx in (-1, 1):
    for sy in (-1, 1):
        if CUT and sy < 0:
            continue
        for z in (-300, 0):
            put("Keep_Corner_Pier_300", sx * P, sy * P, z)
        for z in (300, 600):
            put("post_corner", sx * P, sy * P, z)

# steps up to the gate (the castle stands on a stone base one storey high)
if not CUT:
    put("Keep_Stair_Outer_400", 0, -P - 20, -300)
    put("Keep_Stair_Outer_400", 0, -P - 20, -300) if False else None

# roofs: four ranges with ridges, pyramids over the corner blocks
def roof_range(ridge_axis, c):
    pass


for x in (-400, 0, 400):
    if not CUT:
        put("roof_slope_shingle_400", x, 1000, 600, 0)
    put("roof_slope_shingle_400", x, 1400, 600, 180)
    put("roof_ridge_400", x, 1200, 600)
    if not CUT:
        put("roof_slope_shingle_400", x, -1400, 600, 0)
        put("roof_slope_shingle_400", x, -1000, 600, 180)
        put("roof_ridge_400", x, -1200, 600)
for y in (-400, 0, 400):
    put("roof_slope_shingle_400", 1400, y, 600, 90)
    put("roof_ridge_400", 1200, y, 600, 90)
    put("roof_slope_shingle_400", -1400, y, 600, -90)
    put("roof_ridge_400", -1200, y, 600, 90)
    if not CUT:
        put("roof_slope_shingle_400", 1000, y, 600, -90)
        put("roof_slope_shingle_400", -1000, y, 600, 90)
for sx in (-1, 1):
    for sy in (-1, 1):
        if CUT and sy < 0:
            continue
        put("tower_roof_400", sx * 1000, sy * 1000, 900, s=2.0)
        put("roof_finial_horns", sx * 1000, sy * 1000, 900 + 2 * 360)
for x in (-1000, 1000):
    pass
put("roof_finial_horns", 0, 1200, 600 + ZR + 20) if False else None

# floors: ground floor planks everywhere inside, courtyard flagstone; upper floors in west/south/blocks
for ix in (-1200, -800, -400, 0, 400, 800, 1200):
    for iy in (-1200, -800, -400, 0, 400, 800, 1200):
        inside_court = abs(ix) <= 400 and abs(iy) <= 400
        if CUT and iy < -600:
            continue
        if CUT and ix == 800 and iy in (-400, 0):
            continue          # an opening in the chapel floor shows the dungeon below
        put("Int_Floor_Flagstone_400" if inside_court or (iy > 600) else "Int_Floor_Plank_400", ix, iy, 0)
# upper floors: west range, south range, SW/SE blocks (level 1 and 2); hall and chapel stay open to the roof
OPEN_CELLS = set()
for x in (-400, 0, 400):
    for y in (800, 1200):
        OPEN_CELLS.add((x, y))               # great hall (north range)
for y in (-400, 0, 400):
    for x in (800, 1200):
        OPEN_CELLS.add((x, y))               # chapel (east range)
OPEN_CELLS |= {(800, 800), (1200, 800), (800, 1200), (1200, 1200)}   # throne room
for z in (300, 600):
    for ix in CS:
        for iy in CS:
            if abs(ix) <= 400 and abs(iy) <= 400:
                continue
            if (ix, iy) in OPEN_CELLS:
                continue
            if CUT and iy < -600:
                continue
            if abs(ix) <= 400 and iy > 600:
                continue
            put("Int_Floor_Plank_400", ix, iy, z)
# gallery over the east end of the great hall, with the grand stair
put("Int_Stairs_Grand_300", 200, 1000, 0, -90)
put("Int_Gallery_Stair_Gap_400", 400, 1000, 300, -90)
put("Int_Gallery_400", 400, 1400, 300, -90)

# --- the great hall (north range)
for x in (-400, 0, 400):
    if CUT:
        put("Int_Truss_800", x, 1200, 900)
put("Int_Hearth_Long_400", -400, 1100)
put("Int_Hearth_Long_400", 0, 1100)
put("Int_Table_Long", -400, 1220)
put("Int_Bench_Long", -400, 1290)
put("Int_Bench_Long", -400, 1150)
put("Int_Table_Long", 0, 1220)
put("Int_Bench_Long", 0, 1290)
put("Int_Bench_Long", 0, 1150)
for x in (-200, 200):
    put("Int_Post_Dragon_300", x, 1040)
    put("Int_Post_Carved_300", x, 1360)
put("Int_Chandelier_Wheel", -200, 1200, 600)
put("Int_Chandelier_Wheel", 200, 1200, 600)
for bx in (-300, -100, 100):
    put("Int_Banner_Hanging", bx, 1364, 0, 180)
put("Int_Shield_Row_400", -400, 1352, 0, 180)
put("Int_Weapon_Rack", -540, 1320, 0, 180)
# --- throne room (north-east corner block)
put("Int_Dais_400", 1200, 1200)
put("Int_Jarl_Seat", 1200, 1335, 30, 180)
for bx in (1050, 1350):
    put("Int_Banner_Hanging", bx, 1364, 0, 180)
for px, py in ((800, 700), (1300, 700)):
    put("Int_Post_Dragon_300", px, py)
put("Int_Chandelier_Wheel", 1000, 1000, 600)
put("Int_Brazier", 900, 1320) if False else put("Brazier_Stand", 880, 1280)
put("Brazier_Stand", 1320, 760)
# --- chapel (east range): nave of posts, altar at the south end, rood beam of trusses
for y in (-400, 0, 400):
    if CUT:
        put("Int_Truss_800", 1000, y, 900, 90)
for y in (-200, 200):
    put("Int_Post_Carved_300", 880, y)
    put("Int_Post_Carved_300", 1120, y)
put("Int_Dais_400", 1000, -400)
put("Int_Table_Long", 1000, -420, 0, 90)
for bx in (-300, -500):
    put("Int_Banner_Hanging", 1364, bx, 0, 90)
put("Int_Chandelier_Wheel", 1000, 0, 600)
put("Brazier_Stand", 1250, -330)
put("Brazier_Stand", 1250, 330)
for y in (-200, 200):
    put("Int_Bench_Long", 900, y, 0, 90)
# --- dungeon (plinth level under the east range and the south-east block)
for iy in (-1200, -800, -400, 0, 400):
    for ix in (800, 1200):
        put("Int_Floor_Flagstone_400", ix, iy, -300)
for iy in (-200, 200):
    put("Int_Wall_Stone_400", 1200, iy, -300, 0)
    put("Int_Wall_Stone_Door_400", 800, iy, -300, 0)
put("Int_Partition_Lattice_400", 1000, -600, -300, 90) if False else None
for iy in (-1000,):
    put("Int_Wall_Stone_400", 1200, iy, -300, 0)
    put("Int_Wall_Stone_Door_400", 800, iy, -300, 0)
put("Int_Hearth_Wall_400", 1000, -1390, -300, 0)
put("Int_Sconce_Torch", 640, -200, -300, -90)
put("Int_Sconce_Torch", 640, 200, -300, -90)
put("Int_Chest_Carved", 1250, -330, -300, 180)
put("prop_barrel", 1250, 330, -300)
put("prop_barrel", 1300, 360, -300)
put("Int_Stairs_Spiral_Stone_300", 1000, -1000, -300)
put("Int_Floor_Spiral_Opening_400", 1000, -1000, 0) if False else None
# --- west range lodgings and the south-west stair tower
put("Int_Stairs_Switchback_300", -1000, 400, 0)
put("Int_Stairs_Spiral_Stone_300", -1000, -1000, 0)
put("Int_Stairs_Spiral_Stone_300", -1000, -1000, 300)
put("Int_Bed_Box", -1200, 0, 300, 90)
put("Int_Bed_Box", -1200, -400, 300, 90)
put("Int_Chest_Carved", -1250, 400, 300, 90)
put("Int_Bed_Box", -1200, 0, 600, 90)
put("Int_Table_Long", -1000, 0, 0, 90)
put("Int_Hearth_Wall_400", -1385, -400, 0, 90)
put("Int_Hearth_Wall_400", -1385, 400, 0, 90)
for z in (0, 300, 600):
    put("Int_Truss_800", -1200, 0, 900, 90) if z == 0 else None
for zz in (300, 600):
    for sy in (-1, 1):
        put("Int_Sconce_Torch", -1330, sy * 200, zz - 300 + 0, 90) if False else None
# south-range barracks (closed model only)
if not CUT:
    put("Int_Table_Long", 0, -1000, 0)
    put("Int_Bench_Long", 0, -940, 0)
    put("Int_Bed_Box", -400, -1200, 300)
    put("Int_Bed_Box", 400, -1200, 300)
    put("Int_Weapon_Rack", 380, -1340, 0)
put("prop_well_stone", 0, 0, 0)
put("prop_barrel", 300, 300)
put("prop_crate", 360, 340)
put("prop_firewood_stack", -420, -400, 0, 90)
put("prop_banner_pole", -300, 300)
put("prop_banner_pole", 300, -300)

json.dump(LAYOUT, open(os.path.join(REN, "uron_castle_layout_%s.json" % MODE), "w"), indent=0)
print("pieces placed", len(LAYOUT), flush=True)

# ------------------------------------------------------------------ scene
world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.60, 0.70, 0.82, 1)
bg.inputs["Strength"].default_value = 1.15
bpy.ops.mesh.primitive_plane_add(size=600000, location=(0, 0, -302))
gr = bpy.context.active_object
gr.data.materials.append(US.flat("pv_ground", (0.07, 0.10, 0.03, 1), (0.20, 0.25, 0.08, 1), rough=0.95, scale=0.02, edge_amt=0.0))
sun = bpy.data.lights.new("sun", "SUN")
sun.energy = 4.2
sun.angle = math.radians(4)
so = bpy.data.objects.new("sun", sun)
so.rotation_euler = (math.radians(48), 0, math.radians(-40))
sc.collection.objects.link(so)
for (x, y, z, e) in ((0, 1200, 520, 120000), (1200, 1200, 520, 90000), (1000, 0, 520, 90000), (1000, 0, -120, 60000), (-1000, 0, 520, 60000)):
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


ONLY = os.environ.get("SHOTS", "hero").split(",")
if "hero" in ONLY:
    shot("castle_%s_hero" % MODE, (-3600, -5200, 3300), (0, 0, 150), 34)
if "herocut" in ONLY:
    shot("castle_cut_hero", (3600, -5200, 3700), (0, 500, 100), 30)
if "hall" in ONLY:
    shot("castle_hall", (-100, -150, 560), (0, 1200, 300), 24)
if "throne" in ONLY:
    shot("castle_throne_room", (300, 250, 560), (1150, 1150, 300), 26)
if "chapel" in ONLY:
    shot("castle_chapel_dungeon", (150, -60, 1000), (880, -150, -120), 30)
if "chapel2" in ONLY:
    shot("castle_chapel", (-150, 0, 330), (1000, 0, 250), 26)
if "stairs" in ONLY:
    shot("castle_west_stairs", (-300, -300, 520), (-1000, 100, 330), 28)
print("rendered")
