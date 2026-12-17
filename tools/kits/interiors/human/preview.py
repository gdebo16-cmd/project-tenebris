"""Render the preview: python preview.py <out dir>   (room.png, sheet_structure.png, sheet_furniture.png)

The room is built ONLY from kit pieces at their grid positions, the way Gabe would snap it in the editor.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import build_kit  # noqa: E402
from interior_pieces import PIECES  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
build_kit.make_materials()
KIT = {}
for name, fn in PIECES.items():
    ob = build_kit.build(name, fn, None)
    scene.collection.objects.unlink(ob)
    KIT[name] = ob
live = []


def place(name, x, y, z=0.0, turn=0.0, scale=1.0):
    o = KIT[name].copy()
    o.location = (x, y, z)
    o.rotation_euler = (0, 0, math.radians(turn))
    o.scale = (scale, scale, scale)
    scene.collection.objects.link(o)
    live.append(o)
    return o


def clear():
    for o in live:
        bpy.data.objects.remove(o)
    live.clear()


def setup_render(w, h, samples):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Filmic" if "Filmic" in [x.identifier for x in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "AgX"
    scene.view_settings.look = "None"


def lights_and_world(sun_energy=3.0, fill=0.9):
    w = bpy.data.worlds.new("w")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.36, 0.44, 0.62, 1)
    bg.inputs[1].default_value = fill
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.color, sun.angle = sun_energy, (1.0, 0.84, 0.64), 0.03
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = (math.radians(52), 0, math.radians(-70))
    scene.collection.objects.link(so)
    return so


def camera(loc, target, lens=26):
    cam = bpy.data.cameras.new("cam")
    cam.lens = lens
    co = bpy.data.objects.new("cam", cam)
    scene.collection.objects.link(co)
    scene.camera = co
    co.location = loc
    d = Vector(target) - Vector(loc)
    co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return co


def point(loc, energy, color=(1.0, 0.62, 0.3), r=0.12):
    l = bpy.data.lights.new("p", "POINT")
    l.energy, l.color, l.shadow_soft_size = energy, color, r
    o = bpy.data.objects.new("p", l)
    o.location = loc
    scene.collection.objects.link(o)
    return o


# ------------------------------------------------------------------ the room (6 x 6 m, front wall left out)
def room():
    clear()
    for x in (0, 3):
        for y in (0, 3):
            place("Floor_Plank_Worn", x, y)
    place("Floor_Flagstone", 3, 3)
    # back wall (y = 6): rubble, hearth in the middle
    place("Wall_Rubble", 0, 6)
    place("Wall_Rubble", 3, 6)
    # left wall (x = 0): rubble with a deep arched window, then a plain rubble stretch
    place("Wall_Rubble_Window", 0, 0, 0, 90)
    place("Wall_Rubble", 0, 3, 0, 90)
    # right wall (x = 6): wide stone arch through to the next room, rubble beside
    place("Wall_Rubble_Arch", 6, 0, 0, 90)
    place("Wall_Rubble_Window", 6, 3, 0, 90)
    for x, y in ((0, 6), (6, 6), (0, 0), (6, 0)):
        place("Post_Corner", x, y)
    place("Ceiling_Beams", 0, 3, 3)
    place("Ceiling_Beams", 3, 3, 3)
    place("Beam_Tie", 0, 3.0, 2.95, 90)
    place("Beam_Tie", 3, 3.0, 2.95, 90)
    # hearth
    place("Hearth_Stone", 2.2, 5.905, 0, 180)
    place("Pelt_Rug", 2.2, 4.9)
    place("Cauldron", 1.85, 5.3)
    place("Candle_Stand", 3.7, 5.4)
    # dressing the back wall
    place("Shield_Wall", 4.9, 5.9, 1.9, 180)
    place("Banner_Hanging", 3.9, 5.9, 2.7, 180)
    place("Banner_Hanging", 5.5, 5.9, 2.7, 180)
    place("Bookshelf", 4.9, 5.7, 0, 180)
    place("Onion_String", 3.5, 5.6, 2.9)
    place("Onion_String", 3.8, 5.55, 2.9)
    place("Herb_Bundle", 0.5, 5.5, 2.95)
    place("Herb_Bundle", 0.9, 5.6, 2.95)
    place("Tapestry_Wall", 0.9, 5.9, 0.9, 180)
    place("Sconce_Wall", 1.5, 5.9, 1.9, 180)
    # chest-table-bed-wardrobe layout
    place("Rug_Large", 2.2, 2.0)
    place("Table_Long", 3.1, 2.7)
    place("Tableware_Tray", 2.8, 2.7, 0.78)
    place("Fruit_Bowl", 3.6, 2.8, 0.78)
    place("Candle_Cluster", 2.3, 2.6, 0.78)
    place("Books_Pile", 3.7, 2.55, 0.78)
    place("Bench_Long", 3.1, 2.1)
    place("Chair_Lord", 4.3, 2.7, 0, 90)
    place("Chair", 1.9, 3.3, 0, 200)
    place("Chandelier_Wheel", 3.1, 2.7, 3.0)
    place("Bed_Double", 5.0, 4.3, 0, 0)
    place("Chest", 3.9, 3.9)
    place("Wardrobe", 0.38, 3.6, 0, 90)
    place("Dresser", 0.34, 4.9, 0, 90)
    place("Barrel", 0.5, 1.9)
    place("Barrel", 0.55, 2.55)
    place("Crate", 0.5, 1.2)
    place("Sack", 1.0, 1.1)
    place("Basket", 1.2, 1.6)
    place("Straw_Bale", 5.3, 1.2, 0, 90)
    place("Bucket", 4.4, 5.3)
    place("Broom", 1.55, 5.7)
    place("Plant_Pot", 5.5, 3.2)
    place("Lantern_Hanging", 3.1, 1.2, 2.55)
    place("Shelf_Wall", 0.1, 3.2, 1.7, 90)
    place("Rug_Round", 4.3, 3.3)


def render_room(path):
    scene.world = None
    for o in list(bpy.data.objects):
        if o.type in {"LIGHT", "CAMERA"}:
            bpy.data.objects.remove(o)
    lights_and_world(sun_energy=4.0, fill=0.55)
    # window light and warm interior lights
    point((0.5, 0.5, 1.6), 380, (1.0, 0.9, 0.78), 0.4)
    point((4.5, 5.4, 0.5), 420, (1.0, 0.55, 0.22), 0.15)
    point((3.0, 2.3, 2.6), 300, (1.0, 0.7, 0.35), 0.2)
    point((3.0, 0.4, 2.4), 260, (1.0, 0.85, 0.7), 0.5)
    camera((5.3, -0.8, 2.1), (2.8, 4.0, 1.1), lens=22)
    fast = '--fast' in sys.argv
    setup_render(800 if fast else 1600, 500 if fast else 1000, 12 if fast else 40)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ------------------------------------------------------------------ contact sheets
ORDER_STRUCT = [
    "Wall_Plain", "Wall_Window", "Wall_Door", "Wall_Arch_Stone", "Wall_Panelled", "Wall_Stone", "Wall_Stone_Door",
    "Floor_Plank", "Floor_Stairwell", "Floor_Flagstone", "Ceiling_Beams", "Truss_Open", "Beam_Tie",
    "Stair_Straight", "Stair_Landing", "Ladder_3m", "Banister_3m", "Hearth_Stone", "Hearth_Cooking",
    "Door_Leaf", "Post_Corner", "Post_3m",
]
ORDER_FURN = [n for n in PIECES if n not in ORDER_STRUCT]


def sheet(order, path, cols, cell, fast=False, spacing=4.5, el=35, turn=0.0):
    clear()
    for o in list(bpy.data.objects):
        if o.type in {"LIGHT", "CAMERA"}:
            bpy.data.objects.remove(o)
    for i, n in enumerate(order):
        r, c = divmod(i, cols)
        place(n, c * cell, -r * spacing, 0.0, turn)
    lights_and_world(sun_energy=3.2, fill=0.9)
    rows = (len(order) + cols - 1) // cols
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    width = cols * cell
    cam.ortho_scale = width * 1.0
    co = bpy.data.objects.new("cam", cam)
    scene.collection.objects.link(co)
    scene.camera = co
    e = math.radians(el)
    cx, cy = (cols - 1) * cell / 2 + 0.6, -(rows - 1) * spacing / 2
    tgt = Vector((cx, cy, 1.0))
    d = 80
    co.location = tgt + Vector((0, -math.cos(e) * d, math.sin(e) * d))
    co.rotation_euler = (math.radians(90) - e, 0, 0)
    px = 2000
    vert = rows * spacing * math.sin(e) + 3.6 * math.cos(e) + 1.2
    py = int(px * vert / width)
    setup_render(px // (3 if fast else 1), py // (3 if fast else 1), 10 if fast else 40)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


V8 = ["Wardrobe_Carved", "Chest_Carved", "Dresser_Carved", "Bed_Four_Poster", "Nightstand", "Washstand", "Mirror_Standing", "Cradle",
      "Bookcase_Ladder", "Reading_Table", "Globe", "Scroll_Rack", "Kitchen_Table", "Pot_Rack", "Cupboard_Dish", "Butter_Churn",
      "Spit_Roast", "Bar_Counter", "Barstool", "Keg_Rack", "Tavern_Sign", "Shop_Counter", "Scales_Balance", "Cloth_Bolts", "Display_Table"]
if "--v8-only" in sys.argv:
    room()
    sheet(V8, os.path.join(OUT, "sheet_sets.png"), 5, 3.4, "--fast" in sys.argv, spacing=3.4, el=30, turn=180)
    sys.exit(0)
room()
if "--sheets-only" not in sys.argv:
    render_room(os.path.join(OUT, "room.png"))

fast = "--fast" in sys.argv
sheet(ORDER_STRUCT, os.path.join(OUT, "sheet_structure.png"), 6, 4.4, fast)
sheet(ORDER_FURN, os.path.join(OUT, "sheet_furniture.png"), 7, 3.2, fast, spacing=3.4, el=40)
