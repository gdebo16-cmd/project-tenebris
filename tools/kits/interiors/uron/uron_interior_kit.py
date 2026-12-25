"""Uron longhall interior kit: build every piece, export one FBX each, render a preview of a hall built only from them.

Run (from this folder):  python uron_interior_kit.py <fbx_out_dir> <render_out_dir>     (needs `pip install bpy pillow numpy`)
Optional 3rd argument "nopreview" exports only.
"""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "uron"))
import bpy
from mathutils import Vector as V
argv = sys.argv[1:]
FBX_DIR = argv[0] if argv else "fbx"
REN_DIR = argv[1] if len(argv) > 1 else "render"
PREVIEW = "nopreview" not in argv
os.makedirs(FBX_DIR, exist_ok=True); os.makedirs(REN_DIR, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"; sc.unit_settings.scale_length = 0.01; sc.unit_settings.length_unit = "CENTIMETERS"
import uron_shade, uron_sculpt as SC
import uron_interior_pieces as IP
import uron_pieces as UP
uron_shade.preview_materials()

SLOTS = ["Wall", "Floor", "Timber", "Stone", "Metal", "Fabric", "Fur", "Pottery", "Glow", "Foliage", "Straw", "Trim"]
# interior-kit material index (a marker from uron_interior_pieces, or an exterior-kit slot) -> slot number above
SLOT_OF = {0: 0, 1: 0, 2: 2, 3: 3, 4: 4, 5: 11, 6: 5, IP.GLOW_: 8, IP.FUR_: 6, IP.FLOOR_: 1, IP.STRAW_: 10, IP.POT_: 7, IP.FOL_: 9}
import numpy as np


def make_slot_materials():
    src = {"Wall": "M_Uron_Wall", "Floor": "M_Uron_Timber", "Timber": "M_Uron_Timber", "Stone": "M_Uron_Stone", "Metal": "M_Uron_Iron",
           "Fabric": "M_Uron_Cloth", "Trim": "M_Uron_Paint"}
    for nm, sname in src.items():
        m = bpy.data.materials[sname].copy(); m.name = "M_UronInt_" + nm
    uron_shade.flat("M_UronInt_Fur", (0.12, 0.07, 0.04, 1), (0.52, 0.36, 0.2, 1), rough=0.9, scale=0.35, edge_col=(0.7, 0.55, 0.36, 1), edge_amt=0.5, var=(0.05, 0.3, 0.5))
    uron_shade.flat("M_UronInt_Pottery", (0.18, 0.07, 0.04, 1), (0.42, 0.2, 0.1, 1), rough=0.55, scale=0.2)
    uron_shade.flat("M_UronInt_Foliage", (0.06, 0.12, 0.03, 1), (0.22, 0.3, 0.08, 1), rough=0.8, scale=0.3)
    uron_shade.flat("M_UronInt_Straw", (0.35, 0.25, 0.08, 1), (0.8, 0.62, 0.25, 1), rough=0.85, scale=0.3)
    g = bpy.data.materials.new("M_UronInt_Glow"); g.use_nodes = True
    nt = g.node_tree; nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.38, 0.06, 1); em.inputs["Strength"].default_value = 6.0
    out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs[0])


make_slot_materials()
# Stone for the preview: grey like the approved orc and Uron exteriors (no warm grime, no moss)
def _grey_stone():
    old = bpy.data.materials["M_UronInt_Stone"]; bpy.data.materials.remove(old)
    m = uron_shade.stone("M_UronInt_Stone", (0.17, 0.17, 0.18, 1), (0.46, 0.46, 0.47, 1))
    for nd in m.node_tree.nodes:
        if nd.bl_idname == "ShaderNodeMix" and nd.data_type == "RGBA":
            for sock in ("A", "B"):
                c = tuple(nd.inputs[sock].default_value)
                if abs(c[0] - 0.50) < 0.01 and abs(c[1] - 0.42) < 0.01:
                    nd.inputs[sock].default_value = (0.56, 0.56, 0.55, 1)       # grime colour -> neutral grey
                if abs(c[0] - 0.70) < 0.01:
                    nd.inputs[sock].default_value = (0.62, 0.62, 0.62, 1)       # worn edge colour -> light grey
                if abs(c[0] - 0.14) < 0.01 and abs(c[1] - 0.17) < 0.01:
                    nd.inputs[sock].default_value = (0.20, 0.21, 0.2, 1)        # moss colour -> dark grey-green
    return m
_grey_stone()


def repair(me):
    """Export hygiene: (1) every closed solid must face outward (flip any island with negative volume);
    (2) every face gets UVs (some faces lose theirs when Blender's own tools reuse the face tag), planar by dominant axis."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.verify()
    fixed_uv = 0
    for f in bm.faces:
        if all(abs(lp[uvl].uv[0]) + abs(lp[uvl].uv[1]) < 1e-9 for lp in f.loops):
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for lp in f.loops:
                p = lp.vert.co / 100.0
                lp[uvl].uv = (p.y, p.z) if ax == 0 else ((p.x, p.z) if ax == 1 else (p.x, p.y))
            fixed_uv += 1
    seen = set(); flipped = 0
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        stack = [f0]; seen.add(f0.index); isl = []
        while stack:
            x = stack.pop(); isl.append(x)
            for e in x.edges:
                for y in e.link_faces:
                    if y.index not in seen:
                        seen.add(y.index); stack.append(y)
        if all(len(e.link_faces) == 2 for x in isl for e in x.edges):
            vol = 0.0
            for x in isl:
                vs = [v.co for v in x.verts]
                for i in range(1, len(vs) - 1):
                    vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
            if vol < 0:
                for x in isl:
                    x.normal_flip()
                flipped += 1
    bm.to_mesh(me); bm.free()
    return fixed_uv, flipped


def remap_slots(me, name):
    n = len(me.polygons)
    idx = np.empty(n, np.int32); me.polygons.foreach_get("material_index", idx)
    lut = dict(SLOT_OF)
    if name.startswith("int_floor_"):
        if "plank" in name:
            lut[2] = 1
    out = np.array([lut.get(int(i), 0) for i in idx], np.int32)
    # NOTE: set the slots first. Clearing the material list afterwards resets every face to slot 0.
    me.materials.clear()
    for sname in SLOTS:
        me.materials.append(bpy.data.materials["M_UronInt_" + sname])
    me.polygons.foreach_set("material_index", out)


meshes, manifest = {}, {}
for i, (name, fn) in enumerate(IP.PIECES.items()):
    me = fn()
    me.name = "SM_UronInt_" + name[4:]
    uron_shade.shade(me, seed=i * 0.37)
    remap_slots(me, name)
    fu, fl = repair(me)
    print('repair', name, 'uv faces fixed', fu, 'islands flipped', fl, flush=True)
    meshes[name] = me
    xs = [v.co for v in me.vertices]
    mn = [min(c[k] for c in xs) for k in range(3)]; mx = [max(c[k] for c in xs) for k in range(3)]
    manifest[name] = {"file": f"SM_UronInt_{name[4:]}.fbx", "min": [round(a, 1) for a in mn], "max": [round(a, 1) for a in mx],
                      "tris": sum(len(p.vertices) - 2 for p in me.polygons)}
    print("built", name, manifest[name]["tris"], flush=True)

for name, me in meshes.items():
    ob = bpy.data.objects.new(me.name, me)
    sc.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX_DIR, me.name + ".fbx"), use_selection=True, global_scale=1.0, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_NONE", axis_forward="-Y", axis_up="Z", object_types={"MESH"},
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False)
    sc.collection.objects.unlink(ob); bpy.data.objects.remove(ob)
json.dump(manifest, open(os.path.join(FBX_DIR, "manifest.json"), "w"), indent=1)
print("exported", len(meshes))
if not PREVIEW:
    sys.exit(0)

# exterior pieces only for the preview (shows the hall shut in by the exterior roof frame is not needed)
placed = []
def place(name, x, y, z=0.0, rz=0.0, tag=""):
    ob = bpy.data.objects.new(name, meshes[name]); ob.location = (x, y, z); ob.rotation_euler = (0, 0, math.radians(rz))
    sc.collection.objects.link(ob); placed.append((ob, tag)); return ob

# ---- the hall: 3 cells long (x -600..600), 2 wide (y -400..400)
for x, nm in ((-400, "int_wall_plank_window_400"), (0, "int_wall_plank_door_400"), (400, "int_wall_plank_window_400")):
    place(nm, x, -400, tag="south")
for x, nm in ((-400, "int_wall_stone_400"), (0, "int_wall_stone_door_400"), (400, "int_wall_stone_400")):
    place(nm, x, 400, rz=180)
for y in (-200, 200):
    place("int_wall_plank_400", -600, y, rz=-90)
    place("int_wall_plank_400", 600, y, rz=90)
place("int_gable_plank_R_400", 600, -200, rz=90); place("int_gable_plank_L_400", 600, 200, rz=90)
place("int_gable_plank_L_400", -600, -200, rz=-90); place("int_gable_plank_R_400", -600, 200, rz=-90)
for x in (-400, 400):
    for y in (-200, 200):
        place("int_floor_flagstone_400" if x < 0 else "int_floor_plank_wide_400", x, y)
place("int_hearth_half_400", 0, -200); place("int_hearth_half_plain_400", 0, 200, rz=180)
for x in (-400, 0, 400):
    place("int_truss_800", x, 0)
    place("int_roof_underside_400", x, -200, tag="south"); place("int_roof_underside_400", x, 200, rz=180)
for x, y, nm in ((-400, -200, "int_pillar_dragon"), (-400, 200, "int_pillar_carved"), (400, -200, "int_pillar_carved"), (400, 200, "int_pillar_dragon"),
                 (0, -300, "int_pillar_carved"), (0, 300, "int_pillar_dragon")):
    place(nm, x, y)
place("int_high_seat", 548, 0, rz=-90)
for y in (-250, 250):
    place("int_tapestry_200", 600 - 10, y, rz=90)
# benches and tables
for x in (-400, 400):
    place("int_table_trestle_400", x, -60 if x < 0 else 60, rz=0)
place("int_bench_hall_400", -400, -130); place("int_bench_hall_400", -400, 10)
place("int_bench_hall_400", 400, -10); place("int_bench_hall_400", 400, 130)
place("int_table_trestle_400", 0, -330, rz=0) if False else None
place("int_rug_fur_bear_240", -170, -190, 1); place("int_rug_fur_sheep_150", 210, 190)
place("int_bed_furs_220", 470, -335)
place("int_table_set_100", -400, -60, 96, 20); place("int_table_set_100", 400, 60, 96, 200)
place("int_rug_woven_200", -400, 0, 1, 10); place("int_rug_woven_200", 400, -170, 1, 80)
place("int_cupboard_tall_100", 120, 372, rz=180) if False else None
place("int_cupboard_tall_100", -520, 336)
place("int_herb_bundles_200", 250, 392, rz=180)
# wall dressing sits 10 cm proud of the lining
for x in (-400, 0, 400):
    place("int_shield_row_400", x, -394, tag="south") if x != 0 else None
    place("int_shield_row_400", x, 390, rz=180) if x != 0 else None
place("int_weapon_rack_wall_200", -80, 392, rz=180); place("int_horn_shelf_200", 90, 392, rz=180)
place("int_shield_single_80", -600 + 12, 0, rz=-90)
for x in (-400, 400):
    place("int_chandelier_iron", x, 70, 190)
for x in (-400, 400):
    place("int_loft_rail_400", x, 0, 0) if False else None

# ---- two-level annexes, built south of the hall (cut open on the front so the stairs can be seen)
Y0A = -2200
for x, nm in ((-400, "int_wall_plank_400"), (0, "int_wall_plank_window_400"), (400, "int_wall_plank_400")):
    place(nm, x, Y0A + 200, rz=180); place(nm, x, Y0A + 200, 300, rz=180)
place("int_wall_plank_400", -600, Y0A, rz=-90); place("int_wall_plank_400", -600, Y0A, 300, rz=-90)
for x in (-400, 0, 400):
    place("int_floor_flagstone_400", x, Y0A)
place("int_stair_straight_400", -400, Y0A)
place("int_floor_loft_stairwell_400", -400, Y0A)
place("int_floor_loft_400", 0, Y0A); place("int_floor_loft_400", 400, Y0A)
place("int_pillar_carved", 200, Y0A - 190); place("int_pillar_carved", 600, Y0A - 190)
place("int_chandelier_iron", 0, Y0A, 60) if False else None
place("int_bed_furs_220", 20, Y0A + 150, 300); place("int_rug_woven_200", 400, Y0A, 301, 0)
place("int_cupboard_tall_100", 400, Y0A + 166, 300)
place("int_table_trestle_400", 100, Y0A + 20)
# annex B: dog-leg stair up to a loft, plus a wall gallery
XB = 1500
place("int_floor_flagstone_400", XB, Y0A); place("int_floor_flagstone_400", XB, Y0A + 400)
place("int_stair_turn_400", XB, Y0A)
place("int_floor_loft_400", XB, Y0A + 400, 0) if False else None
place("int_floor_loft_400", XB, Y0A + 400)
for dz in (0, 300):
    place("int_wall_stone_400", XB, Y0A + 600, dz, 180)
    place("int_wall_plank_400", XB - 400, Y0A + 200, dz, rz=180) if False else None
place("int_wall_plank_400", XB - 200, Y0A, rz=-90); place("int_wall_plank_400", XB - 200, Y0A + 400, rz=-90)
place("int_wall_plank_400", XB - 200, Y0A, 300, rz=-90); place("int_wall_plank_400", XB - 200, Y0A + 400, 300, rz=-90)
place("int_wall_plank_400", XB, Y0A - 200, 0, rz=0) if False else None
place("int_floor_flagstone_400", XB + 400, Y0A + 400); place("int_gallery_400", XB + 400, Y0A + 600, 0, 180)
place("int_wall_stone_400", XB + 400, Y0A + 600, 0, 180)
place("int_high_seat", XB + 400, Y0A + 560, 0, 180) if False else None
place("int_wall_plank_400", XB + 400, Y0A + 600, 300, rz=180) if False else None
place("int_tapestry_200", XB + 400, Y0A + 590, 0, 180)

# ---- light and cameras
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.8, 0.82, 0.86, 1); bg.inputs["Strength"].default_value = 0.4
def light(kind, loc, energy, col, size=0):
    l = bpy.data.lights.new("l", kind); l.energy = energy; l.color = col
    if kind == "POINT": l.shadow_soft_size = size
    o = bpy.data.objects.new("l", l); o.location = loc; sc.collection.objects.link(o); return o
for (lx, ly, lz) in ((-400, Y0A - 40, 250), (200, Y0A - 40, 250), (-100, Y0A, 560), (500, Y0A, 560),
                     (XB, Y0A + 150, 250), (XB, Y0A + 450, 560), (XB + 400, Y0A + 400, 250), (XB + 400, Y0A + 400, 520)):
    light("POINT", (lx, ly, lz), 3e6, (0.97, 0.96, 0.94), 20)
light("POINT", (0, 0, 60), 9e5, (1.0, 0.6, 0.3), 14)          # hearth fire
for x in (-400, 0, 400):
    for y in (-200, 200):
        light("POINT", (x, y, 280), 2.6e6, (0.95, 0.95, 0.95), 20)
for x in (-400, 400):
    light("POINT", (x, 70, 200), 9e5, (1.0, 0.93, 0.85), 6)
    light("POINT", (x, -340, 180), 2.0e6, (0.72, 0.82, 1.0), 25)      # light from the south windows
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.0; sun.angle = math.radians(4)
so = bpy.data.objects.new("sun", sun); so.rotation_euler = (math.radians(58), 0, math.radians(-25)); sc.collection.objects.link(so)
cam = bpy.data.cameras.new("cam"); cam.clip_start = 1; cam.clip_end = 40000
co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(os.environ.get('SAMPLES', 48)); sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"
bpy.ops.mesh.primitive_plane_add(size=9000, location=(0, 0, -22)); bpy.context.active_object.data.materials.append(bpy.data.materials["M_Uron_Stone"])

def shot(path, loc, tgt, lens, cut=False, sunon=False):
    for ob, tag in placed:
        ob.hide_render = cut and tag == "south"
    so.hide_render = not sunon
    if os.environ.get('ONLY') and os.environ['ONLY'] not in path:
        return
    cam.lens = lens; co.location = loc
    co.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    k = float(os.environ.get('RES', 1))
    sc.render.resolution_x, sc.render.resolution_y = int(1200 * k), int(800 * k)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

SH = [("a_cutaway", (-300, -1650, 900), (60, 0, 270), 26, True, True),
      ("b_down_hall", (-560, -90, 170), (548, -20, 150), 20, False, False),
      ("c_hearth", (-330, -340, 130), (-60, -60, 40), 26, False, False),
      ("d_bed", (240, -90, 115), (470, -335, 50), 30, False, False),
      ("e_wall", (60, -120, 150), (330, 380, 190), 28, False, False),
      ("f_stairs", (-120, Y0A - 1050, 520), (-60, Y0A, 220), 26, False, True),
      ("g_turn_gallery", (XB + 500, Y0A - 1000, 560), (XB + 150, Y0A + 380, 230), 26, False, True)]
for nm, loc, tgt, lens, cut, sn in SH:
    shot(os.path.join(REN_DIR, nm + ".png"), loc, tgt, lens, cut, sn)
from PIL import Image
sheet = Image.new("RGB", (2400, 3200))
order = [0, 1, 2, 3, 4, None, 5, 6]
for pos, k in enumerate(order):
    if k is not None:
        sheet.paste(Image.open(os.path.join(REN_DIR, SH[k][0] + ".png")), ((pos % 2) * 1200, (pos // 2) * 800))
ext = "/mnt/project-files/uron/uron_preview_v6.png"     # the approved exterior, for comparison
if os.path.exists(ext):
    sheet.paste(Image.open(ext).crop((1200, 0, 2400, 800)).resize((1200, 800)), (1200, 1600))
sheet.save(os.path.join(REN_DIR, "uron_interior_preview.png"))
print("rendered")
