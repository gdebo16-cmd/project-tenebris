"""Close-up test of the sculpted style: one wall corner with gable, roof, post and finial."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector as V
OUT = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
import uron_pieces as P, uron_sculpt as SC
sc = bpy.context.scene
SC.wood_material("M_Uron_Wall", (0.30, 0.17, 0.07, 1), (0.62, 0.40, 0.17, 1))
SC.wood_material("M_Uron_Timber", (0.10, 0.05, 0.025, 1), (0.30, 0.17, 0.08, 1))
SC.wood_material("M_Uron_Roof", (0.16, 0.05, 0.03, 1), (0.40, 0.15, 0.07, 1), rough=0.8)
SC.stone_material("M_Uron_Stone", (0.20, 0.20, 0.21, 1), (0.48, 0.47, 0.45, 1))
for nm, col in (("M_Uron_Iron", (0.03, 0.03, 0.035, 1)), ("M_Uron_Paint", (0.45, 0.06, 0.04, 1)), ("M_Uron_Cloth", (0.8, 0.75, 0.62, 1))):
    m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = col
need = ["wall_log_window_400", "wall_log_door_400", "gable_half_R_400", "gable_half_L_400", "post_corner",
        "roof_slope_shingle_400", "roof_ridge_400", "roof_finial_horns", "wall_log_solid_400"]
meshes = {n: P.PIECES[n]() for n in need}
for n, me in meshes.items():
    print(n, len(me.polygons))
def place(n, x, y, z=0, rz=0):
    ob = bpy.data.objects.new(n, meshes[n]); ob.location = (x, y, z); ob.rotation_euler = (0, 0, math.radians(rz))
    sc.collection.objects.link(ob)
# small house: 2 cells along x, 2 deep
place("wall_log_window_400", -200, -400); place("wall_log_door_400", 200, -400)
place("wall_log_solid_400", -200, 400, rz=180); place("wall_log_solid_400", 200, 400, rz=180)
for y, g in ((-200, "gable_half_R_400"), (200, "gable_half_L_400")):
    place("wall_log_window_400" if y < 0 else "wall_log_solid_400", -400, y, rz=90); place(g, -400, y, rz=90)
    place("wall_log_solid_400", 400, y, rz=90); place(g, 400, y, rz=90)
for x in (-200, 200):
    place("roof_slope_shingle_400", x, -200); place("roof_slope_shingle_400", x, 200, rz=180); place("roof_ridge_400", x, 0)
for x, y in ((-400, -400), (400, -400), (-400, 400), (400, 400)):
    place("post_corner", x, y)
zr = P._surface_z(200)
place("roof_finial_horns", -400, 0, zr + 20); place("roof_finial_horns", 400, 0, zr + 20)
bpy.ops.mesh.primitive_plane_add(size=6000, location=(0, 0, -1))
g = bpy.context.active_object
gm = SC.stone_material("ground", (0.08, 0.1, 0.04, 1), (0.2, 0.22, 0.1, 1)); g.data.materials.append(gm)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.65, 0.8, 1); w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
sun = bpy.data.lights.new("s", "SUN"); sun.energy = 4.5; sun.angle = math.radians(3)
so = bpy.data.objects.new("s", sun); so.rotation_euler = (math.radians(55), 0, math.radians(-50)); sc.collection.objects.link(so)
cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = "CYCLES"; sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"
cam.clip_start = 1; cam.clip_end = 100000
shots = [((-1500, -1700, 700), (-100, -200, 420), 30, "a"), ((-560, -560, 330), (-330, -400, 290), 40, "b"),
         ((-640, -330, 520), (-400, -120, 420), 35, "c"), ((-160, -720, 240), (-40, -400, 230), 38, "d")]
for loc, tgt, lens, tag in shots:
    cam.lens = lens; co.location = loc
    co.rotation_euler = (V(tgt) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = 1200, 800
    sc.render.filepath = os.path.join(OUT, f"hero_{tag}.png")
    bpy.ops.render.render(write_still=True)
from PIL import Image
sheet = Image.new("RGB", (2400, 1600))
for i, t_ in enumerate("abcd"):
    sheet.paste(Image.open(os.path.join(OUT, f"hero_{t_}.png")), ((i % 2) * 1200, (i // 2) * 800))
sheet.save(os.path.join(OUT, "hero_sheet.png"))
print("done")
