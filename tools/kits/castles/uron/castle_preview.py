"""Textured preview of the Uron castle kit, built only from the kit's own pieces (and the village roofs).
Run after castle_kit.py (needs pieces_exterior.blend, pieces_shared.blend, pieces_interior.blend in <out_dir>):
    python castle_preview.py <out_dir> <render_dir>
Materials are our own procedural stand-ins (no outside textures); Unreal swaps them by slot name.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector as V
import uron_shade as US

OUT = sys.argv[1]
REN = sys.argv[2]
os.makedirs(REN, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"
sc.unit_settings.scale_length = 0.01
sc.unit_settings.length_unit = "CENTIMETERS"
for g in ("exterior", "shared", "interior"):
    with bpy.data.libraries.load(os.path.join(OUT, f"pieces_{g}.blend")) as (src, dst):
        dst.meshes = list(src.meshes)

# the three files each carry their own empty copies of the slot materials; point every mesh at the first copy of each name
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

# ---- materials under the real slot names
for pre, mats in (("MI_Uron_", None), ("M_UronCastleInt_", None)):
    pass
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
ot = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(em.outputs[0], ot.inputs[0])


def E(n): return bpy.data.objects_new if False else bpy.data.meshes["SM_UronCastle_" + n]
def S(n): return bpy.data.meshes["SM_Uron_" + n]


def put(me, x, y, z=0.0, rz=0.0):
    ob = bpy.data.objects.new(me.name, me)
    ob.location = (x, y, z)
    ob.rotation_euler = (0, 0, math.radians(rz))
    sc.collection.objects.link(ob)
    return ob


ZR = None
# ================= exterior castle =================
for x in (-1600, -400, 400, 800, 1600):
    put(E("Curtain_Wall_400"), x, 0)
put(E("Curtain_Wall_Stair_800"), -600, 0) if False else None
put(E("Curtain_Wall_Stair_800"), -800, 0)
put(E("Curtain_Gate_400"), 0, 0)
put(E("Curtain_Gate_Leaf_L_132"), -132, 0)
put(E("Curtain_Gate_Leaf_R_132"), 132, 0)
put(E("Gatehouse_Chamber_400"), 0, 0, 600)
put(S("tower_roof_400"), 0, 0, 900)
for x, door in ((-1200, True), (1200, False)):
    put(E("Tower_Base_Door_300" if door else "Tower_Base_300"), x, 0)
    put(E("Tower_Mid_300"), x, 0, 300)
    put(E("Tower_Mid_Walkdoor_300"), x, 0, 600)
    put(E("Tower_Hoarding_300"), x, 0, 900)
    put(S("tower_roof_400"), x, 0, 1122)
for x in (-2000, -2400, 2000, 2400):
    put(S("palisade_400"), x, 0)
for x in (-2600, 2600):
    put(S("palisade_corner"), x, 0)
for x in (-260, 260):
    put(E("Brazier_Stand"), x, -130)
# keep
KY0, KY1 = 1300, 2100
for z, front in ((0, ("Keep_Wall_Window_300", "Keep_Wall_Door_300", "Keep_Wall_Window_300")), (300, ("Keep_Wall_Window_300",) * 3)):
    for x, nm in zip((-400, 0, 400), front):
        put(E(nm), x, KY0, z)
    for x, nm in zip((-400, 0, 400), ("Keep_Wall_300", "Keep_Wall_Window_300", "Keep_Wall_300")):
        put(E(nm), x, KY1, z, 180)
    for y, nm in ((KY0 + 200, "Keep_Wall_Window_300"), (KY0 + 600, "Keep_Wall_300")):
        put(E(nm), 600, y, z, 90)
        put(E(nm), -600, y, z, -90)
    for x in (-600, 600):
        for y in (KY0, KY1):
            put(E("Keep_Corner_Pier_300"), x, y, z)
for x, nm in zip((-400, 0, 400), ("Keep_Upper_Jetty_Window_300",) * 3):
    put(E(nm), x, KY0, 600)
for x in (-400, 0, 400):
    put(E("Keep_Upper_Jetty_300"), x, KY1, 600, 180)
for y in (KY0 + 200, KY0 + 600):
    put(E("Keep_Upper_Jetty_Window_300"), 600, y, 600, 90)
    put(E("Keep_Upper_Jetty_Window_300"), -600, y, 600, -90)
for x in (-600, 600):
    for y in (KY0, KY1):
        put(S("post_corner"), x, y, 600)
RY = KY0 + 400
for x in (-400, 0, 400):
    put(S("roof_slope_shingle_400"), x, RY - 200, 600)
    put(S("roof_slope_shingle_400"), x, RY + 200, 600, 180)
    put(S("roof_ridge_400"), x, RY, 600)
for x in (-600, 600):
    put(S("gable_half_R_400"), x, RY - 200, 600, 90)
    put(S("gable_half_L_400"), x, RY + 200, 600, 90)
put(E("Keep_Door_Leaf_L_100"), -100, KY0 + 8, 0) if False else None
put(E("Keep_Stair_Outer_400"), 1200, KY0 - 0, 0, 0) if False else None

# ================= hall interior (x offset) =================
X0 = 10000
for x in (-400, 0, 400):
    for y in (200, 600):
        put(E("Int_Floor_Flagstone_400"), X0 + x, y)
for z, wallset in ((0, True), (300, False)):
    back = ("Int_Wall_Stone_Window_400", "Int_Wall_Stone_400", "Int_Wall_Stone_Window_400") if z == 0 else ("Int_Wall_Timber_Window_400",) * 3
    for x, nm in zip((-400, 0, 400), back):
        put(E(nm), X0 + x, 800, z, 180)
    for y, nm in ((200, "Int_Wall_Stone_Window_400"), (600, "Int_Wall_Stone_400")) if z == 0 else ((200, "Int_Wall_Timber_Window_400"), (600, "Int_Wall_Timber_Window_400")):
        put(E(nm), X0 + 600, y, z, 90)
    for y, nm in ((200, "Int_Wall_Timber_Arch_400"), (600, "Int_Wall_Timber_Window_400")) if z == 0 else ((200, "Int_Wall_Timber_Window_400"), (600, "Int_Wall_Timber_400")):
        put(E(nm), X0 - 600, y, z, -90)
put(E("Int_Gallery_Stair_Gap_400"), X0 + 400, 200, 300, -90)
put(E("Int_Gallery_400"), X0 + 400, 600, 300, -90)
put(E("Int_Stairs_Grand_300"), X0 + 200, 200, 0, -90)
put(E("Int_Hearth_Long_400"), X0, 420)
put(E("Int_Dais_400"), X0, 600)
put(E("Int_Jarl_Seat"), X0, 735, 30, 180)
put(E("Int_Table_Long"), X0, 520)
put(E("Int_Bench_Long"), X0, 590)
put(E("Int_Table_Long"), X0 - 200, 270)
put(E("Int_Bench_Long"), X0 - 200, 200)
put(E("Int_Bench_Long"), X0 - 200, 340)
for px, py in ((-300, 340), (-300, 700), (300, 700)):
    put(E("Int_Post_Dragon_300"), X0 + px, py)
put(E("Int_Chandelier_Wheel"), X0, 400, 300)
put(E("Int_Banner_Hanging"), X0, 764, 0, 180)
put(E("Int_Banner_Hanging"), X0 - 200, 764, 0, 180)
put(E("Int_Banner_Hanging"), X0 + 200, 764, 0, 180)
put(E("Int_Shield_Row_400"), X0 - 400, 752, 0, 180)
put(E("Int_Weapon_Rack"), X0 - 480, 700, 0, 180)
put(E("Int_Chest_Carved"), X0 + 500, 700, 0, 90) if False else None
put(E("Int_Hearth_Wall_400"), X0 - 400, 800, 0, 180) if False else None
put(E("Int_Sconce_Torch"), X0 - 556, 300, 0, -90)
put(E("Int_Sconce_Torch"), X0 + 556, 300, 0, 90)
put(E("Int_Sconce_Torch"), X0 - 556, 600, 0, -90)
put(E("Int_Sconce_Torch"), X0 + 556, 600, 0, 90)
for x in (-400, 0, 400):
    put(E("Int_Truss_800"), X0 + x, 400, 300)
    put(S("roof_slope_shingle_400"), X0 + x, 200, 300)
    put(S("roof_slope_shingle_400"), X0 + x, 600, 300, 180)

# ================= the stairs, side by side (x offset) =================
X1 = 20000
for x in (-500, 100, 800):
    for dx in (-200, 200):
        for dy in (-200, 200):
            put(E("Int_Floor_Flagstone_400"), X1 + x + dx, dy)
put(E("Int_Stairs_Spiral_Stone_300"), X1 - 500, 0)
put(E("Int_Floor_Spiral_Opening_400"), X1 - 500, 0, 300)
put(E("Int_Stairs_Switchback_300"), X1 + 100, 0)
put(E("Int_Floor_Switchback_Opening_400"), X1 + 100, 0, 300)
put(E("Int_Stairs_Grand_300"), X1 + 800, 0)
put(E("Int_Floor_Stair_Opening_400"), X1 + 800, 0, 300)

# ================= scene =================
world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.58, 0.68, 0.80, 1)
bg.inputs["Strength"].default_value = 1.1
bpy.ops.mesh.primitive_plane_add(size=60000, location=(10000, 0, -2))
gr = bpy.context.active_object
gm = US.flat("pv_ground", (0.07, 0.10, 0.03, 1), (0.20, 0.25, 0.08, 1), rough=0.95, scale=0.02, edge_amt=0.0)
gr.data.materials.append(gm)
sun = bpy.data.lights.new("sun", "SUN")
sun.energy = 4.2
sun.angle = math.radians(4)
so = bpy.data.objects.new("sun", sun)
so.rotation_euler = (math.radians(50), 0, math.radians(-32))
sc.collection.objects.link(so)
cam = bpy.data.cameras.new("cam")
cam.clip_start, cam.clip_end = 2, 80000
co = bpy.data.objects.new("cam", cam)
sc.collection.objects.link(co)
sc.camera = co
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 40
sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"
sc.render.resolution_percentage = 100


def room_lights():
    for (x, y, z, e) in ((X0, 300, 520, 90000), (X0, 650, 520, 70000), (X0 - 300, 250, 250, 20000)):
        l = bpy.data.lights.new("p", "POINT")
        l.energy = e
        l.shadow_soft_size = 25
        l.color = (1.0, 0.72, 0.45)
        o = bpy.data.objects.new("p", l)
        o.location = (x, y, z)
        sc.collection.objects.link(o)
    ll = bpy.data.lights.new("fill", "AREA")
    ll.energy = 1.4e6
    ll.size = 600
    ll.size_y = 400
    o = bpy.data.objects.new("fill", ll)
    o.location = (X0, -150, 350)
    o.rotation_euler = (math.radians(95), 0, 0)
    sc.collection.objects.link(o)
room_lights()


def shot(name, loc, tgt, lens, w=1200, h=800):
    cam.lens = lens
    co.location = loc
    co.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(REN, name + ".png")
    bpy.ops.render.render(write_still=True)


shot("castle_wide", (-2300, -3600, 1500), (0, 700, 450), 24)
shot("castle_gate_tower", (1500, -1450, 520), (700, 0, 520), 26)
shot("keep_front", (-1200, 250, 380), (0, 1300, 560), 24)
shot("hall", (X0 + 0, -380, 210), (X0 - 30, 560, 200), 17)
shot("hall_gallery", (X0 - 330, 120, 190), (X0 + 330, 520, 340), 22)
shot("stairs", (X1 + 150, -1350, 520), (X1 + 150, 0, 260), 26)
print("rendered")
