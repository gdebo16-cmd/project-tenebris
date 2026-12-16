"""Hero previews: an exterior (palace front with portico, towers, dome) and an interior hall, built only from the kit's own pieces.
python preview_hero.py <exterior|interior> <out.jpg>   (needs a few minutes; pieces are built once and instanced)"""
import os, sys, math, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
from mathutils import Vector
import studio, build
from lib import *

which, out = sys.argv[1], sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
reg = {n: (g, f) for n, g, f in build.registry()}
import pieces_olympus
cache = {}


def inst(name, loc, rz=0.0):
    if name not in cache:
        g, f = reg[name]
        P, ob, c = build.make(name, g, f, seed=abs(hash(name)) % 1000)
        for o in c:
            o.hide_render = True
        ob.hide_render = True
        ob.hide_viewport = True
        cache[name] = ob
        print('built', name, P.stats, flush=True)
    src = cache[name]
    ob = bpy.data.objects.new(name + '_i', src.data)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (0, 0, rz)
    return ob


def S(n):
    return 'SM_WM_' + n


if which == 'olympus':
    studio.setup((1800, 1000), 48, sun=(-40, 0, 32), strength=5.0)
    studio.ground(600, (0.36, 0.34, 0.3))
    O = lambda n: 'SM_WM_Olympus_' + n
    z0 = 4.0
    for k in range(4):
        for x in (-16, -8, 0, 8, 16):
            inst(O('Terrace_8x8'), (x, -9, 1.2 * (k + 1) - 1.2 + 0.0 + 0.0) if False else (x, -9, 4.0 - 1.2 * k))
    inst(O('Stairs_Colossal_16m'), (0, -23.0, 0))
    for x in (-8, 0, 8):
        inst(O('Stylobate_8m'), (x, -1.0 + 0.0, z0))
        inst(O('Terrace_8x8'), (x, 5.0, z0 + 2.0))
        inst(O('Wall_Cella_8m'), (x, 4.0, z0 + 2.0))
        inst(O('Entablature_Doric_8m'), (x, 0.0, z0 + 2.0 + 8.0))
    for x in (-12, -4, 4, 12):
        inst(O('Column_Doric_8m'), (x, 0.0, z0 + 2.0))
    inst(O('Pediment_24m'), (0, 0.0, z0 + 2.0 + 8.0 + 2.4))
    for sx in (-1, 1):
        inst(O('Brazier_Gold'), (sx * 10, -12.0, z0))
        inst(O('Brazier_Gold'), (sx * 18, -12.0, z0))
    inst(O('Tholos'), (-40, -2, 0))
    studio.camera((-44, -70, 15), (-12, -2, 11), 32)
elif which == 'exterior':
    studio.setup((1800, 1000), 56, sun=(-35, 0, 33), strength=5.0)
    g = studio.ground(400, (0.5, 0.47, 0.42))
    z0 = 0.6
    ys = -3.0
    for x in (-8, -4, 0, 4, 8):
        inst(S('Steps_Stylobate_4m'), (x, ys, 0))
        inst(S('Floor_Tile_4x4'), (x, -1.4, z0 - 0.002))
    for x in (-6, -2, 2, 6):
        inst(S('Column_Corinthian_5m'), (x, ys - 0.1, z0))
    for x in (-4, 0, 4):
        inst(S('Entablature_4m'), (x, ys - 0.1, z0 + 5.0))
    inst(S('Pediment_12m'), (0, ys - 0.1, z0 + 5.0 + 1.66))
    bays = [('Wall_Relief_4m', -8), ('Wall_Window_4m', -4), ('Wall_Door_4m', 0), ('Wall_Window_4m', 4), ('Wall_Relief_4m', 8)]
    for n, x in bays:
        inst(S(n), (x, 0, z0))
    up = [('Wall_Window_Tall_4m', -8), ('Wall_Window_4m', -4), ('Wall_Plain_4m', 0), ('Wall_Window_4m', 4), ('Wall_Window_Tall_4m', 8)]
    for n, x in up:
        inst(S(n), (x, 0, z0 + 5.0))
    for sx in (-1, 1):
        inst(S('Pier_Corner_5m'), (sx * 10, 0, z0))
        inst(S('Pier_Corner_5m'), (sx * 10, 0, z0 + 5.0))
    for x in (-8, -4, 0, 4, 8):
        inst(S('Parapet_Roof_4m'), (x, 2.3, z0 + 10.0))
        inst(S('Roof_Slab_4x4'), (x, 6.3, z0 + 10.0))
    inst(S('Dome_Drum_8m'), (0, 4.4, z0 + 10.0))
    inst(S('Dome_Cap_8m'), (0, 4.4, z0 + 15.0))
    inst(S('Dome_Lantern'), (0, 4.4, z0 + 15.0 + 4.1))
    for sx in (-1, 1):
        x = sx * 12.6
        inst(S('Tower_Base_Door_4m'), (x, 1.7, z0))
        inst(S('Tower_Mid_4m'), (x, 1.7, z0 + 5.0))
        inst(S('Tower_Belfry_4m'), (x, 1.7, z0 + 10.0))
        inst(S('Tower_Spire_4m'), (x, 1.7, z0 + 15.0))
        inst(S('Pedestal_Statue_1m'), (sx * 8.0, ys - 0.1, z0))
        inst(S('Urn_Grand'), (sx * 8.0, ys - 0.1, z0 + 1.3))
        inst(S('Steps_Stylobate_4m'), (sx * 12.6, ys, 0))
    inst(S('Fountain_Tiered_4m'), (0, -15.0, 0))
    studio.camera((-36, -50, 12.0), (1, 0, 10.0), 34)
else:
    studio.setup((1800, 1000), 48, sun=(40, 0, 10), strength=0.0)
    studio.ground(60, (0.5, 0.47, 0.42))
    for ix, x in enumerate((-4, 0, 4)):
        for iy, y in enumerate((2, 6, 10)):
            n = 'Floor_Medallion_4x4' if (ix == 1 and iy == 1) else 'Floor_Checker_4x4'
            if ix != 1 or iy != 1:
                n = 'Floor_Tile_4x4' if (ix + iy) % 2 == 1 else 'Floor_Checker_4x4'
            inst(S(n), (x, y, 0))
    for y in (2, 6, 10):
        inst(S('Wall_Int_Panelled_4m'), (-6.25, y, 0), math.pi / 2)
        inst(S('Wall_Int_Panelled_4m' if y != 6 else 'Wall_Int_Door_4m'), (6.25, y, 0), -math.pi / 2)
    for x, n in ((-4, 'Wall_Int_Niche_4m'), (0, 'Wall_Int_Panelled_4m'), (4, 'Wall_Int_Niche_4m')):
        inst(S(n), (x, 12.25, 0), 0.0)
    for x in (-4, 0, 4):
        inst(S('Wall_Int_Panelled_4m' if x else 'Wall_Int_Door_4m'), (x, -0.25, 0), math.pi)
    for x in (-4, 0, 4):
        for y in (2, 6, 10):
            sides = [s for s, c in (('-x', x == -4), ('+x', x == 4), ('-y', y == 2), ('+y', y == 10)) if c]
            if not sides:
                inst(S('Ceiling_Groin_Vault_4x4'), (x, y, 5.0))
            elif len(sides) == 1:
                inst(S('Ceiling_Groin_Vault_Edge_4x4'), (x, y, 5.0), {'+y': 0.0, '+x': -math.pi / 2, '-y': math.pi, '-x': math.pi / 2}[sides[0]])
            else:
                key = tuple(sorted(sides))
                rz = {('+x', '+y'): 0.0, ('+x', '-y'): -math.pi / 2, ('-x', '-y'): math.pi, ('+y', '-x'): math.pi / 2}[key]
                inst(S('Ceiling_Groin_Vault_Corner_4x4'), (x, y, 5.0), rz)
    inst(S('Chandelier_Gold_Grand'), (0, 6, 6.85))
    inst(S('Throne_Marble'), (0, 10.0, 0.0), 0.0)
    for sx in (-1, 1):
        inst(S('Candelabra_Gold_Tall'), (sx * 2.6, 8.4, 0.0))
        inst(S('Bench_Marble_2m'), (sx * 4.6, 3.0, 0.0), math.pi / 2)
        inst(S('Pedestal_Statue_1m'), (sx * 4.0, 11.5, 0.0))
        inst(S('Urn_Grand'), (sx * 4.0, 11.5, 1.3))
        inst(S('Column_Corinthian_5m'), (sx * 3.0, 4.0, 0.0))
    inst(S('Gallery_Balcony_4m'), (0, 0.0, 3.0), math.pi)
    # one soft warm light under the ceiling (previews only)
    ld = bpy.data.lights.new('area', 'AREA')
    ld.energy = 900
    ld.size = 8
    ld.color = (1.0, 0.9, 0.75)
    lo = bpy.data.objects.new('area', ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = (0, 6, 4.8)
    lo.rotation_euler = (math.pi, 0, 0)
    studio.camera((1.2, 0.7, 1.75), (0, 8.5, 2.2), 24)
studio.render(out)
