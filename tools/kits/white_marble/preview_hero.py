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


def rock(x0, y0, z0, x1, y1, z1, col=(0.46, 0.43, 0.39)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    ob = bpy.context.active_object
    ob.scale = (x1 - x0, y1 - y0, z1 - z0)
    m = bpy.data.materials.new('rock')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = 0.9
    ob.data.materials.append(m)
    return ob


if which == 'citadel2':
    pi = math.pi
    Z = 14.0
    studio.setup((1800, 1000), 56, sun=(-38, 0, 30), strength=5.0)
    studio.ground(800, (0.34, 0.33, 0.3))
    rock(-60, -4.6, 0, 60, 60, Z)
    rock(-60, -90, 0, 60, -20.2, Z)
    inst(S('Citadel_Tower_Gatehouse_10m'), (0, 0, Z))
    inst(S('Citadel_Tower_Chamber_6m'), (0, 0, Z + 10))
    inst(S('Citadel_Tower_Top_Pavilion'), (0, 0, Z + 16))
    inst(S('Citadel_Bridge_Arch_16m'), (0, -12.0, Z), pi / 2)
    inst(S('Citadel_Wall_8m'), (-8, 0, Z))
    inst(S('Citadel_Wall_Postern_8m'), (-16, 0, Z))
    inst(S('Citadel_Wall_4m'), (-22, 0, Z))
    inst(S('Citadel_Tower_Stair_10m'), (-28, 0, Z))
    inst(S('Citadel_Tower_Chamber_6m'), (-28, 0, Z + 10))
    inst(S('Citadel_Tower_Top_Battlement'), (-28, 0, Z + 16))
    inst(S('Citadel_Wall_8m'), (-36, 0, Z))
    inst(S('Citadel_Wall_8m'), (8, 0, Z))
    inst(S('Citadel_Wall_8m'), (16, 0, Z))
    inst(S('Citadel_Tower_Base_10m'), (24, 0, Z))
    inst(S('Citadel_Tower_Chamber_6m'), (24, 0, Z + 10))
    inst(S('Citadel_Tower_Top_Pavilion'), (24, 0, Z + 16))
    inst(S('Citadel_Wall_8m'), (32, 0, Z))
    for x in (-10, 10, -20, 18):
        inst(S('Citadel_Banner_Gold'), (x, 0.4, Z + 10))
    cam = os.environ.get('CAM', '-30,-62,26;0,0,22;30').split(';')
    studio.camera(tuple(map(float, cam[0].split(','))), tuple(map(float, cam[1].split(','))), float(cam[2]))
    studio.render(out)
    sys.exit(0)

if which == 'palace2':
    pi = math.pi
    studio.setup((1800, 1000), 56, sun=(-38, 0, 30), strength=5.0)
    studio.ground(400, (0.42, 0.4, 0.36))
    for x, n in ((-16, 'Palace_Wall_8m'), (-8, 'Palace_Wall_8m'), (0, 'Palace_Wall_Balcony_8m')):
        inst(S(n), (x, 0, 0))
        inst(S('Palace_Cornice_8m'), (x, 0, 12))
        inst(S('Palace_Roof_Terrace_8m'), (x, 8, 13.8))
    inst(S('Palace_Corner_In'), (8, 0, 0), -pi / 2)
    inst(S('Palace_Cornice_Corner_In'), (8, 0, 12), -pi / 2)
    inst(S('Palace_Wall_Balcony_8m'), (8, -8, 0), -pi / 2)
    inst(S('Palace_Cornice_8m'), (8, -8, 12), -pi / 2)
    inst(S('Palace_Wall_8m'), (8, -16, 0), -pi / 2)
    inst(S('Palace_Cornice_8m'), (8, -16, 12), -pi / 2)
    for x in (-16, -8):
        inst(S('Palace_Stoa_8m'), (x, -5.6, 0))
    cam = os.environ.get('CAM', '-6,-46,9;-4,-4,8;30').split(';')
    studio.camera(tuple(map(float, cam[0].split(','))), tuple(map(float, cam[1].split(','))), float(cam[2]))
    studio.render(out)
    sys.exit(0)

if which == 'olyint2':
    pi = math.pi
    studio.setup((1800, 1000), 56, sun=(30, 0, 40), strength=1.2)
    studio.ground(200, (0.5, 0.47, 0.42))
    for x in (-8, 0, 8):
        for y in (-8, 0, 8, 16):
            n = 'OlyInt_Floor_8x8'
            if x == 0 and y == 0:
                n = 'OlyInt_Pool_8x8'
            elif x == 0 and y == 16:
                n = 'OlyInt_Floor_8x8_Sunburst'
            elif x == 0:
                n = 'OlyInt_Floor_8x8_KeyBorder'
            inst(S(n), (x, y, 0))
    for sx in (-1, 1):
        for y in (-8, 0, 8, 16):
            inst(S('OlyInt_Colonnade_TwoTier_8m'), (sx * 8, y, 0), -sx * pi / 2)
            lower = 'OlyInt_Wall_8m'
            if y == 0:
                lower = 'OlyInt_Wall_Door_8m'
            elif y == 8:
                lower = 'OlyInt_Archway_8m'
            inst(S(lower), (sx * 12.8, y, 0), sx * pi / 2)
            inst(S('OlyInt_Wall_Window_8m'), (sx * 12.8, y, 6), sx * pi / 2)
        inst(S('OlyInt_Balcony_Overlook'), (sx * 7.4, 4.0, 6.0), -sx * pi / 2)
        inst(S('OlyInt_Drape_Swag_8m'), (sx * 8, 12.0, -0.3), pi / 2)
        inst(S('OlyInt_Table_Banquet_6m'), (sx * 10.2, -4.0, 0), pi / 2)
    for x, n in ((-12, 'OlyInt_Wall_8m'), (-4, 'OlyInt_Wall_Niche_8m'), (4, 'OlyInt_Wall_8m'), (12, 'OlyInt_Wall_8m')):
        inst(S(n), (x, 20.4, 0))
        inst(S('OlyInt_Wall_Window_8m' if abs(x) == 4 else 'OlyInt_Wall_8m'), (x, 20.4, 6))
    inst(S('OlyInt_Stairs_Cantilever_6m'), (12.4, 20.0, 0), pi)
    for x in (-4, 4):
        for y in (-8, 8, 16):
            inst(S('OlyInt_Ceiling_Coffered_8x8'), (x, y, 12))
    inst(S('OlyInt_Ceiling_Oculus_8x8'), (0, 0, 12))
    for sx in (-1, 1):
        inst(S('OlyInt_Ceiling_Coffered_8x8'), (sx * 8, 0, 12))
        for y in (-8, 0, 8, 16):
            inst(S('OlyInt_Ceiling_Coffered_8x8'), (sx * 10.2, y, 12.4))
    inst(S('OlyInt_Throne_Olympian'), (0, 16.5, 0))
    inst(S('OlyInt_Throne_Canopy'), (0, 16.5, 0))
    for sx in (-1, 1):
        inst(S('OlyInt_Lampstand_Gold'), (sx * 5.0, 6.0, 0))
    for (x, y, z, e) in ((0, 14, 10, 700), (0, 2, 10, 500), (0, -8, 10, 400)):
        ld = bpy.data.lights.new('area', 'AREA')
        ld.energy = e
        ld.size = 10
        ld.color = (1.0, 0.92, 0.8)
        lo = bpy.data.objects.new('area', ld)
        bpy.context.scene.collection.objects.link(lo)
        lo.location = (x, y, z)
    cam = os.environ.get('CAM', '0,-11.5,4.2;0,18,5.2;20').split(';')
    studio.camera(tuple(map(float, cam[0].split(','))), tuple(map(float, cam[1].split(','))), float(cam[2]))
    studio.render(out)
    sys.exit(0)

if which == 'stairs':
    pi = math.pi
    studio.setup((1800, 1000), 48, sun=(-30, -20, 35), strength=4.5)
    studio.ground(300, (0.42, 0.4, 0.36))
    inst(S('OlyInt_Stairs_Helix_Open_6m'), (-27, 4, 0))
    inst(S('OlyInt_Stairs_Imperial_6m'), (-13, 0, 0))
    inst(S('OlyInt_Stairs_Arched_Flight_6m'), (-5, 4, 0), -pi / 2)
    inst(S('OlyInt_Stairs_Horseshoe_6m'), (16, -1, 0))
    inst(S('OlyInt_Altar_Hearth_Round'), (16, 4, 0))
    cam = os.environ.get('CAM', '-4,-42,17;-4,4,3;30').split(';')
    studio.camera(tuple(map(float, cam[0].split(','))), tuple(map(float, cam[1].split(','))), float(cam[2]))
    studio.render(out)
    sys.exit(0)

if which == 'olyint':
    pi = math.pi
    studio.setup((1800, 1000), 56, sun=(30, 0, 40), strength=1.2)
    studio.ground(200, (0.5, 0.47, 0.42))
    for x in (-8, 0, 8):
        for y in (-8, 0, 8, 16):
            n = 'OlyInt_Floor_8x8'
            if x == 0 and y == 8:
                n = 'OlyInt_Floor_8x8_Sunburst'
            elif x == 0:
                n = 'OlyInt_Floor_8x8_KeyBorder'
            inst(S(n), (x, y, 0))
    for sx in (-1, 1):
        for y in (-8, 0, 8, 16):
            inst(S('OlyInt_Colonnade_TwoTier_8m'), (sx * 8, y, 0), -sx * pi / 2)
            for z in (0, 6):
                inst(S('OlyInt_Wall_8m' if (y != 0 or z) else 'OlyInt_Wall_Door_8m'), (sx * 12.8, y, z), sx * pi / 2)
    for x, n in ((-12, 'OlyInt_Wall_8m'), (-4, 'OlyInt_Wall_Niche_8m'), (4, 'OlyInt_Wall_Niche_8m'), (12, 'OlyInt_Wall_8m')):
        inst(S(n), (x, 20.4, 0))
        inst(S('OlyInt_Wall_8m'), (x, 20.4, 6))
    for x in (-4, 4):
        for y in (-8, 0, 8, 16):
            inst(S('OlyInt_Ceiling_Coffered_8x8'), (x, y, 12))
    for sx in (-1, 1):
        for y in (-8, 0, 8, 16):
            inst(S('OlyInt_Ceiling_Coffered_8x8'), (sx * 10.2, y, 12.4))
    inst(S('OlyInt_Throne_Olympian'), (0, 16.5, 0))
    for sx in (-1, 1):
        inst(S('OlyInt_Lampstand_Gold'), (sx * 3.4, 13.0, 0))
        inst(S('OlyInt_Lampstand_Gold'), (sx * 5.5, 2.0, 0))
        inst(S('OlyInt_Kline_Gold'), (sx * 10.2, 4.0, 0), sx * pi / 2)
    inst(S('OlyInt_Altar_Hearth_Round'), (0, 0.0, 0))
    for (x, y, z, e) in ((0, 14, 10, 700), (0, 2, 10, 600), (0, -8, 10, 400)):
        ld = bpy.data.lights.new('area', 'AREA')
        ld.energy = e
        ld.size = 10
        ld.color = (1.0, 0.92, 0.8)
        lo = bpy.data.objects.new('area', ld)
        bpy.context.scene.collection.objects.link(lo)
        lo.location = (x, y, z)
    cam = os.environ.get('CAM', '0,-11.5,4.2;0,18,5.2;20').split(';')
    studio.camera(tuple(map(float, cam[0].split(','))), tuple(map(float, cam[1].split(','))), float(cam[2]))
    studio.render(out)
    sys.exit(0)

if which == 'citadel':
    studio.setup((1800, 1000), 56, sun=(-38, 0, 30), strength=5.0)
    studio.ground(800, (0.42, 0.4, 0.36))
    pi = math.pi
    inst(S('Citadel_Wall_Corner_Out'), (-28, 0, 0))
    inst(S('Citadel_Wall_8m'), (-28, 8, 0), -pi / 2)
    inst(S('Citadel_Wall_8m'), (-20, 0, 0))
    for x, top in ((-12, 'Citadel_Tower_Top_Battlement'), (12, 'Citadel_Tower_Roof_Gable')):
        inst(S('Citadel_Tower_Base_10m'), (x, 0, 0))
        inst(S('Citadel_Tower_Chamber_6m'), (x, 0, 10))
        inst(S(top), (x, 0, 16))
    inst(S('Citadel_Gate_16m'), (0, 0, 0))
    inst(S('Citadel_Gate_Doors_Bronze'), (0, 0.3, 0))
    inst(S('Citadel_Wall_Stair_16m'), (24, 0, 0))
    inst(S('Citadel_Wall_Corner_Out'), (36, 0, 0), pi / 2)
    inst(S('Citadel_Wall_8m'), (36, 8, 0), pi / 2)
    inst(S('Citadel_Gate_Portico_16m'), (0, 0, 0))
    # the palace inside the walls, its front 30 m back from the curtain
    Y0, Y1 = 30.0, 46.0
    for x, n in ((-16, 'Palace_Wall_8m'), (-8, 'Palace_Wall_Loggia_8m'), (0, 'Palace_Wall_Door_8m'), (8, 'Palace_Wall_Loggia_8m'), (16, 'Palace_Wall_8m')):
        inst(S(n), (x, Y0, 0))
        inst(S('Palace_Cornice_8m'), (x, Y0, 12))
        inst(S('Palace_Wall_8m'), (x, Y1, 0), pi)
        inst(S('Palace_Cornice_8m'), (x, Y1, 12), pi)
    for (x, y, r) in ((-24, Y0, 0), (24, Y0, pi / 2), (24, Y1, pi), (-24, Y1, -pi / 2)):
        inst(S('Palace_Corner_Out'), (x, y, 0), r)
        inst(S('Palace_Cornice_Corner'), (x, y, 12), r)
    for sx in (-1, 1):
        inst(S('Palace_Wall_Loggia_8m'), (sx * 24, (Y0 + Y1) / 2, 0), sx * pi / 2)
        inst(S('Palace_Cornice_8m'), (sx * 24, (Y0 + Y1) / 2, 12), sx * pi / 2)
        inst(S('Palace_Pediment_16m'), (sx * 24.3, (Y0 + Y1) / 2, 13.8), sx * pi / 2)
    for x in (-20, -12, -4, 4, 12, 20):
        inst(S('Palace_Roof_Tiled_8m'), (x, (Y0 + Y1) / 2, 13.8))
    inst(S('Palace_Propylon_16m'), (0, Y0 - 0.6, 0))
    cam = os.environ.get('CAM', '-34,-58,20;4,0,8;30').split(';')
    studio.camera(tuple(map(float, cam[0].split(','))), tuple(map(float, cam[1].split(','))), float(cam[2]))
    studio.render(out)
    sys.exit(0)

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
