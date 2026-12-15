"""Uron architecture kit: build every piece, export one FBX each, render a preview sheet.

Run (from tools/kits/uron):
    python uron_kit.py <fbx_out_dir> <render_out_dir>            # with the `bpy` pip module
    blender -b -P uron_kit.py -- <fbx_out_dir> <render_out_dir>  # or with Blender itself
Optional 3rd argument: "nopreview" to export only.
"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector as V, Matrix, Euler
import uron_lib
from uron_lib import MATS
import uron_pieces

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
FBX_DIR = argv[0] if argv else "fbx"
REN_DIR = argv[1] if len(argv) > 1 else "render"
PREVIEW = "nopreview" not in argv
os.makedirs(FBX_DIR, exist_ok=True)
os.makedirs(REN_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"
sc.unit_settings.scale_length = 0.01
sc.unit_settings.length_unit = "CENTIMETERS"


# ---------- preview materials (Unreal gets the material NAMES; textures are made there) ----------
def make_mat(name, col_a, col_b, rough, scale, bump):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 8
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = col_a
    ramp.color_ramp.elements[1].color = col_b
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rough
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


make_mat("M_Uron_Wall", (0.30, 0.18, 0.07, 1), (0.62, 0.42, 0.18, 1), 0.85, 0.06, 0.5)
make_mat("M_Uron_Cloth", (0.55, 0.50, 0.40, 1), (0.85, 0.80, 0.68, 1), 0.95, 0.05, 0.1)
make_mat("M_Uron_Roof", (0.17, 0.05, 0.03, 1), (0.42, 0.14, 0.07, 1), 0.85, 0.12, 0.6)
make_mat("M_Uron_Timber", (0.14, 0.07, 0.035, 1), (0.34, 0.20, 0.09, 1), 0.8, 0.05, 0.5)
make_mat("M_Uron_Stone", (0.17, 0.17, 0.165, 1), (0.40, 0.39, 0.36, 1), 0.9, 0.04, 0.8)
make_mat("M_Uron_Paint", (0.35, 0.04, 0.03, 1), (0.60, 0.07, 0.05, 1), 0.6, 0.15, 0.2)
make_mat("M_Uron_Iron", (0.02, 0.02, 0.022, 1), (0.10, 0.1, 0.11, 1), 0.5, 0.2, 0.2)

# ---------- build every piece ----------
meshes, manifest = {}, {}
for name, fn in uron_pieces.PIECES.items():
    me = fn()
    me.name = "SM_Uron_" + name
    meshes[name] = me
    xs = [v.co for v in me.vertices]
    mn = [min(c[i] for c in xs) for i in range(3)]
    mx = [max(c[i] for c in xs) for i in range(3)]
    manifest[name] = {"file": f"SM_Uron_{name}.fbx", "min": [round(a, 1) for a in mn], "max": [round(a, 1) for a in mx],
                      "tris": sum(len(p.vertices) - 2 for p in me.polygons)}
print(f"built {len(meshes)} pieces")

# ---------- export ----------
for name, me in meshes.items():
    ob = bpy.data.objects.new("SM_Uron_" + name, me)
    sc.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(FBX_DIR, f"SM_Uron_{name}.fbx"), use_selection=True,
                             global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                             axis_forward="-Y", axis_up="Z", object_types={"MESH"}, mesh_smooth_type="FACE",
                             add_leaf_bones=False, bake_anim=False)
    sc.collection.objects.unlink(ob)
    bpy.data.objects.remove(ob)
json.dump(manifest, open(os.path.join(FBX_DIR, "manifest.json"), "w"), indent=1)
print("exported")

if not PREVIEW:
    sys.exit(0)

# ---------- preview sheet: a small Uron village built only from the kit ----------
placed = []


def place(name, x, y, z=0.0, rz=0.0, sx=1.0):
    ob = bpy.data.objects.new(name, meshes[name])
    ob.location = (x, y, z)
    ob.rotation_euler = (0, 0, math.radians(rz))
    ob.scale = (sx, 1, 1)
    sc.collection.objects.link(ob)
    placed.append(ob)
    return ob


# longhouse: 3 cells long (x) by 2 wide (y)
for i, x in enumerate((-400, 0, 400)):
    place("foundation_stone_400", x, -400)
    place("foundation_stone_400", x, 400, rz=180)
    place(("wall_log_window_400", "wall_log_door_400", "wall_log_window_400")[i], x, -400)
    place("wall_log_solid_400" if i != 1 else "wall_log_window_400", x, 400, rz=180)
    for y in (-200, 200):
        place("floor_plank_400", x, y)
for y in (-200, 200):
    for ex in (-600, 600):
        place("foundation_stone_400", ex, y, rz=90)
        place("wall_log_solid_400" if (y > 0 or ex > 0) else "wall_log_hall_door_400", ex, y, rz=90)
        place("gable_half_R_400" if y < 0 else "gable_half_L_400", ex, y, 300 * 0 + 0, rz=90)
for x, y in ((-600, -400), (600, -400), (-600, 400), (600, 400)):
    place("post_corner", x, y)
for x in (-400, 0, 400):
    place("roof_slope_shingle_400", x, -200)
    place("roof_slope_shingle_400", x, 200, rz=180)
    place("roof_ridge_400", x, 0)
ZR = uron_pieces._surface_z(200)
place("roof_finial_horns", -600, 0, ZR + 20)
place("roof_finial_horns", 600, 0, ZR + 20)
place("door_single_leaf_150", 0 - 75, -400 - 12)
place("prop_banner_pole", -700, -520)
place("prop_chimney_stone", 360, 480)
place("prop_awning_striped", 760, -560)
place("prop_firewood_stack", 480, -520)
place("prop_barrel", 230, -520)
place("prop_barrel", 290, -540)
place("prop_crate", 330, -520)
place("prop_rune_stone", -820, 200)
place("prop_bear_totem", -820, -250)
place("prop_well_stone", 0, -800)
place("prop_drying_rack", 780, 120, rz=90)
place("prop_shield_rack", -300, -520)

# second, smaller shingle-roofed hall (one cell wide, two deep)
bx, by = 1500, 100
place("wall_stone_door_400", bx, by - 400)
place("wall_log_solid_400", bx, by + 400, rz=180)
place("floor_plank_400", bx, by - 200)
place("floor_plank_400", bx, by + 200)
for y in (by - 200, by + 200):
    for ex in (bx - 200, bx + 200):
        place("wall_log_door_400" if (ex > bx and y > by) else "wall_log_solid_400", ex, y, rz=90)
        place("gable_half_R_400" if y < by else "gable_half_L_400", ex, y, rz=90)
place("roof_slope_shingle_400", bx, by - 200)
place("roof_slope_shingle_400", bx, by + 200, rz=180)
place("roof_ridge_400", bx, by)
for x in (bx - 200, bx + 200):
    for y in (by - 400, by + 400):
        place("post_corner", x, y)
place("roof_finial_horns", bx - 200, by, ZR + 20)
place("roof_finial_horns", bx + 200, by, ZR + 20)

# palisade and gate (north side, y = 1000)
py = 1100
for x in (-1200, -800, -400):
    place("palisade_400", x, py)
    place("palisade_walk_400", x, py, rz=0)
place("gate_arch_400", 0, py)
place("gate_leaf_L_132", -132, py + 10)
place("gate_leaf_R_132", 132, py + 10)
for x in (400, 800, 1200):
    place("palisade_400", x, py)
place("palisade_corner", -1400, py)
place("palisade_corner", 1400, py)
# tower beside the gate
tx = 400 + 0
place("tower_frame_400", -800, py - 500)
place("tower_frame_400", -800, py - 500, 400)
place("tower_cabin_400", -800, py - 500, 800)
place("tower_platform_400", -800, py - 500, 1200)
place("tower_roof_400", -800, py - 500, 1200 + 5)

# dock and boat (west side, shore at x = -1500)
for i in range(4):
    place("dock_deck_400", -1600 - i * 400, -300)
for i in range(3):
    place("dock_pile_pair", -1800 - i * 400, -300, 0, 90)
place("dock_mooring_post", -1400, -420)
place("prop_longship_small", -1900, -80, -20, 90)

# ---------- scene, light, camera, render ----------
world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
bgn = world.node_tree.nodes["Background"]
bgn.inputs["Color"].default_value = (0.55, 0.65, 0.78, 1)
bgn.inputs["Strength"].default_value = 0.9
# ground
bpy.ops.mesh.primitive_plane_add(size=8000, location=(0, 0, -2))
gr = bpy.context.active_object
gm = make_mat("preview_ground", (0.09, 0.14, 0.05, 1), (0.2, 0.26, 0.1, 1), 1.0, 0.02, 0.4)
gr.data.materials.append(gm)
sun = bpy.data.lights.new("sun", "SUN")
sun.energy = 4.0
sun.angle = math.radians(4)
so = bpy.data.objects.new("sun", sun)
so.rotation_euler = (math.radians(52), 0, math.radians(-35))
sc.collection.objects.link(so)
cam = bpy.data.cameras.new("cam")
cam.lens = 24
cam.clip_end = 40000
co = bpy.data.objects.new("cam", cam)
sc.collection.objects.link(co)
sc.camera = co
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 48
sc.cycles.use_denoising = True
sc.view_settings.view_transform = "Standard"


def shot(path, loc, tgt, lens, w, h):
    cam.lens = lens
    co.location = loc
    co.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


shot(os.path.join(REN_DIR, "wide.png"), (-700, -3300, 1900), (-200, 100, 300), 24, 2400, 1000)
shot(os.path.join(REN_DIR, "close_house.png"), (-650, -1050, 360), (-300, -400, 330), 30, 1200, 800)
shot(os.path.join(REN_DIR, "close_gate.png"), (-40, 760, 280), (0, 1100, 340), 24, 1200, 800)
try:
    from PIL import Image
    a = Image.open(os.path.join(REN_DIR, "wide.png"))
    b = Image.open(os.path.join(REN_DIR, "close_house.png"))
    c = Image.open(os.path.join(REN_DIR, "close_gate.png"))
    sheet = Image.new("RGB", (2400, 1800))
    sheet.paste(a, (0, 0))
    sheet.paste(b, (0, 1000))
    sheet.paste(c, (1200, 1000))
    sheet.save(os.path.join(REN_DIR, "uron_preview.png"))
except ImportError:
    print("no PIL: sheet not combined")
print("rendered")
