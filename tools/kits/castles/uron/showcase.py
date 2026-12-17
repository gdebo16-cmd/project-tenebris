"""Uron model-town showcase: castle, village, palisade, dock and a cut-away mead hall, laid out only from kit pieces.
Needs pieces_exterior/shared/interior/village.blend in <out_dir> (castle_kit.py, build_village.py). Kit files are not changed.
    python showcase.py <out_dir> <render_dir>
Writes uron_town_layout.json (piece name, x, y, z in cm, turn about z in degrees) next to the renders, so the same town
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


def put(name, x, y, z=0.0, rz=0.0, grp=(0, 0, 0)):
    """Place one piece. grp = (x, y, turn) of the building it belongs to: the piece's own place is turned with it."""
    gx, gy, gr = grp
    c, s_ = math.cos(math.radians(gr)), math.sin(math.radians(gr))
    wx, wy = gx + x * c - y * s_, gy + x * s_ + y * c
    wr = rz + gr
    me = M(name)
    ob = bpy.data.objects.new(me.name, me)
    ob.location = (wx, wy, z)
    ob.rotation_euler = (0, 0, math.radians(wr))
    sc.collection.objects.link(ob)
    LAYOUT.append({"piece": me.name, "x": round(wx, 1), "y": round(wy, 1), "z": round(z, 1), "rot_z": round(wr % 360, 1)})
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
        put("Int_Truss_800", x, 400, 300, grp=G)
        put("roof_slope_shingle_400", x, 200, 300, grp=G)
        put("roof_slope_shingle_400", x, 600, 300, 180, grp=G)
        put("roof_ridge_400", x, 400, 300, grp=G)
    for e in (-600, 600):
        put("gable_half_R_400", e, 200, 300, 90, grp=G)
        put("gable_half_L_400", e, 600, 300, 90, grp=G)


# ------------------------------------------------------------------ the castle (north)
for x in (-800, -400, 400, 800):
    put("Curtain_Wall_400", x, 0)
put("Curtain_Gate_400", 0, 0)
put("Curtain_Gate_Leaf_L_132", -132, 0)
put("Curtain_Gate_Leaf_R_132", 132, 0)
put("Gatehouse_Chamber_400", 0, 0, 600)
put("tower_roof_400", 0, 0, 900)
for y in range(400, 2201, 400):
    put("Curtain_Wall_400", 1200, y, 0, 90)
    put("Curtain_Wall_400", -1200, y, 0, -90)
for x in (-800, -400, 0, 400, 800):
    put("Curtain_Wall_400", x, 2400, 0, 180)
for tx, ty in ((-1200, 0), (1200, 0), (-1200, 2400), (1200, 2400)):
    put("Tower_Base_Door_300" if ty == 0 and tx < 0 else "Tower_Base_300", tx, ty)
    put("Tower_Mid_300", tx, ty, 300)
    put("Tower_Mid_Walkdoor_300", tx, ty, 600)
    put("Tower_Hoarding_300", tx, ty, 900)
    put("tower_roof_400", tx, ty, 1122)
put("Curtain_Wall_Stair_800", -600, 2000, 0, 0) if False else None
for x in (-260, 260):
    put("Brazier_Stand", x, -130)
# the jarl's hall inside
KY0, KY1 = 1100, 1900
for x, nm in zip((-400, 0, 400), ("Keep_Wall_Window_300", "Keep_Wall_Door_300", "Keep_Wall_Window_300")):
    put(nm, x, KY0, 0)
for x, nm in zip((-400, 0, 400), ("Keep_Wall_300", "Keep_Wall_Window_300", "Keep_Wall_300")):
    put(nm, x, KY1, 0, 180)
for y, nm in ((KY0 + 200, "Keep_Wall_Window_300"), (KY0 + 600, "Keep_Wall_300")):
    put(nm, 600, y, 0, 90)
    put(nm, -600, y, 0, -90)
for x in (-600, 600):
    for y in (KY0, KY1):
        put("Keep_Corner_Pier_300", x, y, 0)
for z in (300, 600):
    for x in (-400, 0, 400):
        put("Keep_Upper_Jetty_Window_300", x, KY0, z)
        put("Keep_Upper_Jetty_300" if z == 300 else "Keep_Upper_Jetty_Window_300", x, KY1, z, 180)
    for y in (KY0 + 200, KY0 + 600):
        put("Keep_Upper_Jetty_Window_300", 600, y, z, 90)
        put("Keep_Upper_Jetty_300", -600, y, z, -90)
    for x in (-600, 600):
        for y in (KY0, KY1):
            put("post_corner", x, y, z)
RY = KY0 + 400
for x in (-400, 0, 400):
    put("roof_slope_shingle_400", x, RY - 200, 600)
    put("roof_slope_shingle_400", x, RY + 200, 600, 180)
    put("roof_ridge_400", x, RY, 600)
for x in (-600, 600):
    put("gable_half_R_400", x, RY - 200, 600, 90)
    put("gable_half_L_400", x, RY + 200, 600, 90)
    put("roof_finial_horns", x, RY, 600 + ZR + 20)
put("Keep_Stair_Outer_400", -400, KY0 - 40, 0) if False else None
put("Brazier_Stand", -250, KY0 - 160)
put("Brazier_Stand", 250, KY0 - 160)
put("prop_banner_pole", -700, KY0 - 200)
put("prop_banner_pole", 700, KY0 - 200)
put("prop_well_stone", 0, 700)
for x in (-900, 900):
    put("prop_barrel", x, 500)
    put("prop_crate", x + 60, 560)

# ------------------------------------------------------------------ the village (south, outside the gate)
longhouse(-1900, -1100, 0, 3, ("window", "door", "window"), "window")
longhouse(1900, -1300, 0, 3, ("door", "window", "window"), "solid")
longhouse(-1500, -2600, 90, 3, ("window", "window", "door"), "window")
longhouse(1500, -2700, 0, 2, ("window", "door"), "solid")
hall_cutaway(2900, -1900) if False else None
hall_cutaway(3000, -2300)
put("prop_well_stone", 0, -800)
put("prop_awning_striped", -500, -1400)
put("prop_awning_striped", 500, -1700, 0, 90)
put("prop_awning_striped", 300, -1100, 0, 180)
for (x, y) in ((-300, -1500), (-240, -1470), (700, -1650), (0, -2300), (60, -2340), (-1100, -900), (1050, -1000)):
    put("prop_barrel", x, y)
for (x, y) in ((-380, -1560), (640, -1580), (-1050, -1000), (1110, -950)):
    put("prop_crate", x, y)
put("prop_firewood_stack", -1300, -1700, 0, 90)
put("prop_firewood_stack", 1250, -1900, 0, 0)
put("prop_firewood_stack", -2500, -1800)
put("prop_rune_stone", -3000, -2700)
put("prop_bear_totem", 400, -2900)
put("prop_drying_rack", -3100, -1300, 0, 90)
put("prop_drying_rack", -3100, -900, 0, 90)
put("prop_shield_rack", 1000, -700)
put("prop_banner_pole", -250, -700)
put("prop_banner_pole", 250, -700)

# palisade round the village
for x in range(-3600, 3601, 400):
    put("palisade_400", x, -3600)
for y in range(-3200, 801, 400):
    put("palisade_400", 4200, y, 0, 90)
    put("palisade_400", -4200, y, 0, -90) if y > -1200 or y < -1600 else None
for x in list(range(-3600, -1599, 400)) + list(range(1600, 3601, 400)):
    put("palisade_400", x, 800, 0, 180)
for cx, cy in ((-4200, -3600), (4200, -3600), (-4200, 800), (4200, 800)):
    put("palisade_corner", cx, cy)
for x in range(-3600, 3601, 1200):
    put("palisade_walk_400", x, -3600) if x % 2400 == 0 and False else None

# the dock on the west shore, outside the palisade gap
for i in range(5):
    put("dock_deck_400", -4900 - i * 400, -1400)
for i in range(4):
    put("dock_pile_pair", -5100 - i * 400, -1400, 0, 90)
put("dock_mooring_post", -4700, -1280)
put("prop_longship_small", -5600, -1000, -20, 90)

json.dump(LAYOUT, open(os.path.join(REN, "uron_town_layout.json"), "w"), indent=0)
print("pieces placed", len(LAYOUT), flush=True)

# ------------------------------------------------------------------ scene
world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.60, 0.70, 0.82, 1)
bg.inputs["Strength"].default_value = 1.15
bpy.ops.mesh.primitive_plane_add(size=40000, location=(0, 0, -2))
gr = bpy.context.active_object
gr.data.materials.append(US.flat("pv_ground", (0.07, 0.10, 0.03, 1), (0.20, 0.25, 0.08, 1), rough=0.95, scale=0.02, edge_amt=0.0))
bpy.ops.mesh.primitive_plane_add(size=9000, location=(-9400, -1000, 4))
wt = bpy.context.active_object
wm = bpy.data.materials.new("pv_water")
wm.use_nodes = True
wb = wm.node_tree.nodes["Principled BSDF"]
wb.inputs["Base Color"].default_value = (0.04, 0.10, 0.16, 1)
wb.inputs["Roughness"].default_value = 0.08
wt.data.materials.append(wm)
sun = bpy.data.lights.new("sun", "SUN")
sun.energy = 4.2
sun.angle = math.radians(4)
so = bpy.data.objects.new("sun", sun)
so.rotation_euler = (math.radians(48), 0, math.radians(-40))
sc.collection.objects.link(so)
for (x, y, z, e) in ((3000, -2000, 520, 90000), (3000, -1700, 520, 70000)):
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


shot("town_hero", (-5200, -8200, 4300), (300, -300, 400), 24)
shot("town_street", (-150, -3400, 190), (0, 700, 520), 20)
shot("town_hall_cutaway", (2900, -2900, 330), (3000, -1700, 230), 22)
print("rendered")
