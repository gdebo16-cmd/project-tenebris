"""Hero preview: a small Olympus street (houses with porches, stoa, gate, plaza, fountain, statues, lamps, garden, stairs).
python hero.py <out.jpg> [city|interior]"""
import os, sys
from common import *
import bpy
import build
import studio
from mathutils import Vector

mode = sys.argv[2] if len(sys.argv) > 2 else 'city'
bpy.ops.wm.read_factory_settings(use_empty=True)
studio.setup((1800, 1000), int(os.environ.get('SAMPLES', 40)), strength=3.2)
REG = {n: (g, f) for n, g, f in build.registry()}
cache = {}


def put(name, x, y, z=0.0, rz=0.0, scale=1.0):
    g, f = REG[name]
    P, ob, cols = build.make(name, g, f, seed=abs(hash(name)) % 1000)
    for c in cols:
        c.hide_render = True
    ob.location = (x, y, z)
    ob.rotation_euler = (0, 0, math.radians(rz))
    return ob


def row(names, x0, y, dx=8.0, z=0.0, rz=0.0):
    for i, n in enumerate(names):
        put(n, x0 + i * dx, y, z, rz)


if mode == 'city':
    P = 'SM_OC_'
    Y = 0.0                                     # the building line; the street and plaza lie in front (-y)
    for i in range(-6, 5):
        for j in range(-4, -1):
            put(P + ('Paving_Sun_8x8' if (i, j) == (1, -3) else 'Paving_Agora_8x8' if j == -3 else 'Paving_Street_8x8'), i * 8, j * 8 - 4 + 0.0)
    # houses, west of the stoa: shop / door / window / door bays, a porch on the first door, a second storey and gable roofs
    x0 = -24
    for i, n in enumerate(['Wall_Shopfront_8m', 'Wall_Door_8m', 'Wall_Window_8m', 'Wall_Door_8m']):
        put(P + n, x0 + i * 8, Y)
    for i, n in enumerate(['Wall_Upper_Window_8m', 'Wall_Wide_Window_8m', 'Wall_Upper_Window_8m', 'Wall_Upper_Window_8m']):
        put(P + n, x0 + i * 8, Y, 5.0)
    put(P + 'Porch_Prostyle_8m', x0 + 8, Y - 0.3)
    put(P + 'Balcony_8m', x0 + 24, Y - 0.3, 5.0)
    for i in range(4):
        put(P + 'Roof_Gable_8x8m', x0 + i * 8, Y + 4.0, 10.0)
    put(P + 'Corner_Pier_5m', x0 - 4, Y)
    # stoa on the east side
    for i in range(3):
        put(P + 'Stoa_Bay_8m', 12 + i * 8, Y - 6.0 - 0.3 + 0.3)
        put(P + 'Wall_Shopfront_8m' if i != 1 else P + 'Wall_Door_8m', 12 + i * 8, Y)
        put(P + 'Stoa_Roof_8m', 12 + i * 8, Y - 6.0 - 0.7, 6.84)
    put(P + 'Gate_Propylaea_16m', -48, Y)
    put(P + 'Fountain_Basin_8m', 0, -28)
    put(P + 'Statue_Athena_Plinth', 12, -20)
    put(P + 'Statue_Orator_Plinth', -12, -20)
    for x in (-18, -6, 6, 18):
        put(P + 'Lamp_Post_Bronze', x, -12.5)
    put(P + 'Planter_Trough_4m', -20, -15)
    put(P + 'Planter_Urn_Olive', 20, -16)
    put(P + 'Cypress_Tall_6m', -26, -16)
    put(P + 'Cypress_Tall_6m', 26, -16)
    put(P + 'Roof_Gable_End_8m', x0 - 4.0, Y + 4.0 if False else Y, 10.0, rz=90) if False else None
    cam = (-4, -64, 11)
    tgt = (-6, -12, 4)
    lens = 34
else:
    P = 'SM_OC_'
    for i in range(-1, 1):
        for j in range(-1, 1):
            put(P + 'Int_Floor_Tile_8x8', i * 8 + 4, j * 8 + 4)
    put(P + 'Int_Floor_Mosaic_8x8', 12, 4)
    put(P + 'Stair_Spiral_Colonnade_5m', 28, 4)
    put(P + 'Stair_Imperial_Split_5m', -4, 20)
    put(P + 'Stair_Quarter_Landing_5m', 12, 20)
    put(P + 'Stair_Colonnaded_Straight_5m', 28, 20)
    cam = (-10, -30, 14)
    tgt = (12, 12, 2)
    lens = 32
g = studio.ground(400)
g.location.z = -0.08
studio.camera(cam, tgt, lens)
studio.render(sys.argv[1])
