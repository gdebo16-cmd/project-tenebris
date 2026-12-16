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
    so.rotation_euler = (math.radians(58), 0, math.radians(-62))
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
    place("Floor_Flagstone", 0, 0)
    place("Floor_Flagstone", 3, 3)
    place("Floor_Plank", 3, 0)
    place("Floor_Plank", 0, 3)
    # back wall (y = 6): panelled left, stone right with the hearth
    place("Wall_Panelled", 0, 6)
    place("Wall_Stone", 3, 6)
    # left wall (x = 0): window and a doorway with its door half open
    place("Wall_Window", 0, 0, 0, 90)
    place("Wall_Door", 0, 3, 0, 90)
    place("Door_Leaf", 0.02, 3.95, 0, 90 + 70)
    # right wall (x = 6)
    place("Wall_Arch_Stone", 6, 0, 0, 90)
    place("Wall_Plain", 6, 3, 0, 90)
    place("Post_Corner", 0, 6)
    place("Post_Corner", 6, 6)
    place("Post_Corner", 0, 0)
    place("Post_Corner", 6, 0)
    # ceiling over the back half, truss in front of it
    place("Ceiling_Beams", 0, 3, 3)
    place("Ceiling_Beams", 3, 3, 3)
    place("Beam_Tie", 0, 3.0, 2.95, 90)
    place("Beam_Tie", 3, 3.0, 2.95, 90)
    # hearth against the stone wall, facing into the room
    place("Hearth_Stone", 4.5, 5.905, 0, 180)
    place("Pelt_Rug", 4.5, 4.9)
    place("Cauldron", 4.15, 5.25)
    place("Candle_Stand", 5.7, 5.3)
    place("Sconce_Wall", 2.4, 5.9, 1.7, 180)
    place("Tapestry_Wall", 1.5, 5.9, 0.9, 180)
    # table
    place("Rug_Large", 1.9, 1.7)
    place("Table_Long", 3.0, 2.3)
    place("Tableware_Tray", 2.7, 2.3, 0.78)
    place("Bench_Long", 3.0, 1.75)
    place("Bench_Long", 3.0, 2.85, 0, 180)
    place("Chair_Lord", 4.25, 2.3, 0, 90)
    place("Stool", 1.8, 2.3)
    place("Chandelier_Wheel", 3.0, 2.3, 3.0)
    place("Books_Pile", 3.55, 2.45, 0.78)
    # sleeping corner
    place("Bed_Double", 1.0, 4.85, 0, 0)
    place("Chest", 1.0, 3.55)
    place("Wardrobe", 0.38, 3.55, 0, 90)
    # right wall furnishings
    place("Dresser", 5.7, 4.1, 0, -90)
    place("Barrel", 5.55, 1.2)
    place("Barrel", 5.5, 1.85)
    place("Crate", 5.5, 0.6)
    place("Sack", 5.1, 0.75)
    place("Basket", 4.9, 1.45)
    place("Bucket", 4.6, 5.5)
    place("Broom", 3.55, 5.78)
    place("Desk_Writing", 0.6, 1.2, 0, 90)
    place("Shelf_Wall", 0.1, 1.2, 1.6, 90)
    place("Lantern_Hanging", 0.0, 0.0, 2.6)
    place("Rug_Round", 3.7, 3.7)
    place("Herb_Bundle", 2.0, 5.7, 2.9)
    place("Herb_Bundle", 2.3, 5.7, 2.9)
    place("Plant_Pot", 0.45, 5.4)
    place("Straw_Bale", 5.2, 2.7, 0, 90)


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
    camera((3.4, -1.4, 1.75), (3.0, 4.0, 1.25), lens=24)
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


def sheet(order, path, cols, cell, fast=False, spacing=4.5, el=35):
    clear()
    for o in list(bpy.data.objects):
        if o.type in {"LIGHT", "CAMERA"}:
            bpy.data.objects.remove(o)
    for i, n in enumerate(order):
        r, c = divmod(i, cols)
        place(n, c * cell, -r * spacing, 0.0)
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


room()
if "--sheets-only" not in sys.argv:
    render_room(os.path.join(OUT, "room.png"))

fast = "--fast" in sys.argv
sheet(ORDER_STRUCT, os.path.join(OUT, "sheet_structure.png"), 6, 4.4, fast)
sheet(ORDER_FURN, os.path.join(OUT, "sheet_furniture.png"), 7, 3.2, fast, spacing=3.4, el=40)
