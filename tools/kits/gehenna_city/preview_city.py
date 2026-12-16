"""Preview renders for the Gehenna CITY kit: a street of townhouses, a two-storey shop interior, and contact sheets.
python preview_city.py <render dir> [hero|room|sheets|all]"""
import sys, os
from gehenna_city_kit import *
from gprev import *


def world_dusk(scn):
    scn.world = bpy.data.worlds.new('sky')
    scn.world.use_nodes = True
    nt = scn.world.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_WORLD':
            nt.nodes.remove(n)
    out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
    bg = nt.nodes.new('ShaderNodeBackground')
    sky = nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = math.radians(7.0)
    nt.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.12
    nt.links.new(bg.outputs[0], out.inputs[0])


def clean(objs):
    keep = {v[1].name for v in objs.values()}
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA') or (o.type == 'MESH' and o.name not in keep and not o.name.startswith('UCX')):
            bpy.data.objects.remove(o)


def hero(objs, rdir):
    scn = bpy.context.scene
    for _, ob, cols in objs.values():
        ob.hide_render = True
    O = lambda n: objs['SM_GehC_' + n][1]
    p = lambda n, x, y, z=0.0, r=0: put(O(n), x, y, z, r)
    # ground: pavement, kerb, road
    for x in range(-12, 32, 4):
        p('Street_Curb_4x4', x, -2.3)
        p('Street_Paving_Gutter_4x4', x, -6.3) if False else p('Street_Paving_4x4', x, -6.3)
        p('Street_Paving_4x4', x, -10.3)
    for x in (20, 24, 28):
        for y in (-8, -12):
            pass
    # row of houses (north side). Front-gable block on the left
    def house(x, ground, upper, floors, roof, shop=False):
        for i, n in enumerate([ground] + upper[:floors - 1]):
            p(n, x, 0, 4.0 * i)
    for x, g, u in ((-12, 'Wall_Portal_4m', ['Wall_Window_Tall_4m', 'Wall_Balcony_4m']), (-8, 'Wall_Shopfront_4m', ['Wall_Oriel_4m', 'Wall_Window_Twin_4m'])):
        house(x, g, u, 3, 'front')
        p('Roof_Gable_Front_4m' if x == -12 else 'Roof_Gable_Front_Stepped_4m', x, 0, 12.0)
        p('Roof_Gable_Run_4m', x, 5.7, 12.0, 90)
    p('Chimney_Stack', -12, 5.0, 14.7); p('Chimney_Twin', -8, 4.0, 14.7, 90)
    # wide block, two storeys
    for x, g, u in ((-4, 'Wall_Shopfront_4m', 'Wall_Window_Twin_4m'), (0, 'Wall_Portal_4m', 'Wall_Balcony_4m'), (4, 'Wall_Shopfront_4m', 'Wall_Window_Twin_4m')):
        p(g, x, 0, 0); p(u, x, 0, 4.0)
    p('Roof_Gable_Wide_4m', -4, 4.0, 8.0); p('Roof_Gable_Wide_4m', 0, 4.0, 8.0); p('Roof_Gable_Wide_4m', 4, 4.0, 8.0)
    p('Dormer_Gable', -4, 0.55, 8.95); p('Dormer_Gable', 4, 0.55, 8.95)
    p('Chimney_Twin', 0, 4.0, 11.5)
    # right: tall three-storey houses
    for x, g, u in ((8, 'Wall_Portal_4m', ['Wall_Window_Twin_4m', 'Wall_Window_Tall_4m']), (12, 'Wall_Shopfront_4m', ['Wall_Balcony_4m', 'Wall_Oriel_4m'])):
        house(x, g, u, 3, 'front')
        p('Roof_Gable_Front_4m' if x == 8 else 'Roof_Gable_Front_Stepped_4m', x, 0, 12.0)
        p('Roof_Gable_Run_4m', x, 5.7, 12.0, 90)
    p('Chimney_Stack', 8, 5.0, 14.7)
    # corner pier + bartizan with turret roof
    p('Corner_Pier_4m', -14, 0, 0); p('Corner_Pier_4m', -14, 0, 4); p('Corner_Pier_4m', -14, 0, 8)
    p('Bartizan_Corner', -14.4, 0.3, 8.6, 90) if False else None
    p('Corner_Pier_4m', 14, 0, 0); p('Corner_Pier_4m', 14, 0, 4); p('Corner_Pier_4m', 14, 0, 8)
    p('Bartizan_Corner', 14, 0, 8.8); p('Roof_Hip_Turret_2m', 14.45, -0.45, 12.6)
    # lane arch then chapel
    p('Arch_Lane_6m', 17, 0, 0)
    p('Wall_Plain_4m', 17, 8, 0, 0) if False else None
    p('Chapel_Facade_8m', 24, 0, 0)
    p('Chapel_Buttress_8m', 20, 0, 0); p('Chapel_Buttress_8m', 28, 0, 0); p('Chapel_Buttress_8m', 20.0, 0, 0, 0)
    p('Chapel_Roof_Run_4m', 24, 2.0, 7.5, -90 + 180) if False else None
    for y in (1.8, 5.8):
        p('Chapel_Roof_Run_4m', 24, y, 7.5, 90)
    for y in (4.0, 8.0):
        p('Chapel_Bay_4m', 28.4, y, 0, 90) if False else None
    p('Chapel_Bay_4m', 28.4, 2.0, 0, 90)
    p('Chapel_Bay_4m', 28.4, 6.0, 0, 90)
    # lanes, lights, street life
    for x in (-10, 2, 14.5):
        p('Lamp_Post_Iron', x, -2.5, 0.16)
    p('Fountain_Plaza', 24, -9.0, 0)
    for x in (20, 24, 28):
        p('Street_Plaza_Inlay_4x4', x, -9.0 + 4, 0) if False else None
    for x in (20, 24, 28):
        for y in (-12.3, -8.3, -4.3):
            pass
    p('Barrel_Iron_Bound', -9.4, -1.0, 0.16); p('Barrel_Iron_Bound', -10.1, -1.1, 0.16); p('Crates_Stack', -5.8, -1.2, 0.16, 8)
    p('Market_Stall_Roofed', 6.0, -4.0, 0.0, 0) if False else None
    p('Bench_Stone', 10.0, -1.4, 0.16)
    p('Well_Roofed', 17, -6.5, 0)
    p('Bollard_Carved', -2.5, -2.7, 0.16)
    for x, nm in ((-12, 'Gargoyle_Spout_Demon'), (8, 'Gargoyle_Perched_Demon')):
        pass
    setup(scn, 2600, 1500, 40)
    world_dusk(scn)
    g = ground(-0.02, (0.03, 0.028, 0.03))
    light('SUN', (0, 0, 40), 4.0, (1.0, 0.62, 0.38), rot=(62, 0, 28), size=0.03)
    light('SUN', (0, 0, 40), 0.7, (0.4, 0.5, 0.9), rot=(70, 0, 205), size=0.2)
    cam((6, -36, 7.5), (7.5, 0, 6.5), 26)
    scn.render.filepath = os.path.join(rdir, 'gehenna_city_street.png')
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(g)
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA'):
            bpy.data.objects.remove(o)
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in {v[1].name for v in objs.values()} and not o.name.startswith('UCX')]:
        bpy.data.objects.remove(o)


def homey(objs, rdir):
    """The same street, but lived in: cottage doors and shopfronts below, timber-frame upper storeys, awnings, flower boxes, plaster gables."""
    scn = bpy.context.scene
    for _, ob, cols in objs.values():
        ob.hide_render = True
    O = lambda n: objs['SM_GehC_' + n][1]
    p = lambda n, x, y, z=0.0, r=0: put(O(n), x, y, z, r)
    for x in range(-12, 24, 4):
        p('Street_Curb_4x4', x, -2.3); p('Street_Paving_4x4', x, -6.3); p('Street_Paving_4x4', x, -10.3)
    gs = ['Wall_Cottage_Door_4m', 'Wall_Shopfront_4m', 'Wall_Cottage_Window_4m', 'Wall_Cottage_Door_4m', 'Wall_Cottage_Window_4m', 'Wall_Shopfront_4m', 'Wall_Cottage_Door_4m', 'Wall_Cottage_Window_4m']
    ups = [('Wall_Timber_Window_4m', 'Wall_Timber_Window_Twin_4m'), ('Wall_Timber_Window_Twin_4m', 'Wall_Timber_Window_4m'), ('Wall_Timber_Window_4m', 'Wall_Timber_Plain_4m'),
           ('Wall_Timber_Window_Twin_4m', 'Wall_Timber_Window_4m'), ('Wall_Timber_Window_4m', 'Wall_Timber_Window_Twin_4m'), ('Wall_Timber_Window_Twin_4m', 'Wall_Timber_Window_4m'),
           ('Wall_Timber_Window_4m', 'Wall_Timber_Window_Twin_4m'), ('Wall_Timber_Window_Twin_4m', 'Wall_Timber_Window_4m')]
    for i, x in enumerate(range(-12, 20, 4)):
        p(gs[i], x, 0, 0)
        p(ups[i][0], x, 0, 4.0); p(ups[i][1], x, 0, 8.0)
        p('Roof_Gable_Front_Timber_4m' if i % 3 != 1 else 'Roof_Gable_Front_Stepped_4m', x, 0, 12.0)
        p('Roof_Gable_Run_4m', x, 5.7, 12.0, 90)
        if gs[i] == 'Wall_Shopfront_4m':
            p('Awning_Shop_4m', x, 0, 0)
        if gs[i] == 'Wall_Cottage_Door_4m':
            p('Porch_Canopy_2m', x, 0, 0)
    p('Chimney_Stack', -12, 5.0, 14.7); p('Chimney_Twin', -4, 4.0, 14.7, 90); p('Chimney_Stack', 8, 5.0, 14.7); p('Chimney_Twin', 16, 4.0, 14.7, 90)
    for x in (-10, 2, 14):
        p('Lamp_Post_Iron', x, -2.5, 0.16)
    p('Barrel_Iron_Bound', -9.4, -1.0, 0.16); p('Crates_Stack', -4.2, -1.3, 0.16, 8); p('Bench_Stone', 10.0, -1.6, 0.16)
    for x in (-6.0, 6.0):
        p('Planter_Pot', x, -1.2, 0.16)
    p('Fence_Picket_4m', 22, -0.4, 0)
    setup(scn, 2600, 1500, 40)
    world_dusk(scn)
    g = ground(-0.02, (0.03, 0.028, 0.03))
    light('SUN', (0, 0, 40), 4.0, (1.0, 0.62, 0.38), rot=(62, 0, 28), size=0.03)
    light('SUN', (0, 0, 40), 0.7, (0.4, 0.5, 0.9), rot=(70, 0, 205), size=0.2)
    cam((4, -34, 7.5), (4, 0, 6.5), 28)
    scn.render.filepath = os.path.join(rdir, 'gehenna_city_homey.png')
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(g)
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA'):
            bpy.data.objects.remove(o)
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in {v[1].name for v in objs.values()} and not o.name.startswith('UCX')]:
        bpy.data.objects.remove(o)


def room(objs, rdir):
    scn = bpy.context.scene
    for _, ob, cols in objs.values():
        ob.hide_render = True
    O = lambda n: objs['SM_GehC_' + n][1]
    p = lambda n, x, y, z=0.0, r=0: put(O(n), x, y, z, r)
    # ground floor 4x8 shop+hall: floors, back wall, side wall, stairs, hearth, counter
    p('Floor_Plank_4x4', 0, 0, 0); p('Floor_Plank_StairOpening_4x4', 0, 0, 4.0)
    p('Floor_Plank_4x4', 0, 4, 0); p('Floor_Plank_4x4', 0, 4, 4.0)
    p('Floor_Plank_4x4', 4, 0, 0); p('Floor_Plank_4x4', 4, 0, 4.0); p('Floor_Plank_4x4', 4, 4, 0); p('Floor_Plank_4x4', 4, 4, 4.0)
    p('Stairs_Dogleg_Timber_4m', 0, 0, 0)
    for z in (0, 4):
        p('Wall_Window_Twin_4m', 0, 6.0, z, 180) if False else None
        p('Wall_Window_Twin_4m', 2, 8.0, z, 180)
        p('Wall_Window_Tall_4m', -2.0 + 0, 8.0, z, 180) if False else None
        p('Wall_Plain_4m', -2.0, 2.0, z, -90) if False else None
    p('Wall_Window_Tall_4m', -2, 4, 0, -90) if False else None
    for z in (0, 4):
        p('Wall_Window_Tall_4m', -2.0, 6.0, z, -90 + 180 + 0) if False else None
    p('Wall_Window_Twin_4m', -4.0, 8.0, 0, 180); p('Wall_Window_Twin_4m', -4.0, 8.0, 4, 180) if False else None
    p('Wall_Window_Tall_4m', 6.0, 4.0, 0, 90); p('Wall_Window_Tall_4m', 6.0, 4.0, 4.0, 90)
    p('Wall_Plain_4m', 6.0, 0.0, 0, 90); p('Wall_Plain_4m', 6.0, 0.0, 4, 90)
    p('Wall_Window_Twin_4m', 2, 8.0, 4, 180) if False else None
    p('Hearth_Cottage_3m', 0, 8.4, 0, 180) if False else None
    p('Hearth_Cottage_3m', 4, 7.6, 0, 180)
    p('Counter_Shop_3m', 4.0, 1.2, 0, 0); p('Shelf_Wall_2m', 5.9, 2.0, 0, 90) if False else None
    p('Table_Long_3m', 4.0, 5.2, 0, 0); p('Chair_Tall', 2.9, 5.2, 0, 90); p('Chair_Tall', 5.1, 5.2, 0, -90); p('Stool_Round', 4.0, 6.4, 0, 0)
    p('Brazier_Hellfire', 5.3, 7.0, 0); p('Candelabra_Standing', 3.0, 7.2)
    p('Chandelier_Iron', 4, 4.0, 3.4) if False else None
    p('Ceiling_Beams_4x4', 4, 0, 4.0 - 0.0) if False else None
    p('Bed_Canopy', 4.2, 5.0, 4.0, 0)
    p('Bookcase_2m', 5.8, 1.0, 4.0, 90) if False else None
    for x, y in ((4, 0), (4, 4), (0, 4)):
        p('Ceiling_Beams_4x4', x, y, 4.0 - 0.07)
    p('Ceiling_Beams_4x4', 0, 0, 4.0 - 0.07) if False else None
    p('Sconce_Wall', 5.6, 3.0, 1.8, 90) if False else None
    setup(scn, 2600, 1500, 48)
    scn.world = bpy.data.worlds.new('dark'); scn.world.use_nodes = True
    scn.world.node_tree.nodes['Background'].inputs[0].default_value = (0.03, 0.03, 0.05, 1)
    scn.world.node_tree.nodes['Background'].inputs[1].default_value = 0.5
    light('POINT', (4.3, 5.3, 3.0), 2200, (1.0, 0.55, 0.22), size=0.3)
    light('POINT', (4.0, 7.2, 0.5), 1100, (1.0, 0.35, 0.08), size=0.3)
    light('POINT', (5.3, 7.0, 1.4), 700, (1.0, 0.4, 0.1), size=0.3)
    light('POINT', (-1.0, 1.0, 2.8), 1500, (0.9, 0.7, 0.5), size=0.4)
    light('POINT', (2.0, -6.0, 3.0), 2500, (0.7, 0.75, 1.0), size=1.0)
    light('POINT', (4.0, 2.0, 7.0), 1300, (0.9, 0.7, 0.5), size=0.4)
    cam((-4.0, -9.0, 6.5), (3.2, 3.5, 2.8), 28)
    scn.render.filepath = os.path.join(rdir, 'gehenna_city_interior.png')
    bpy.ops.render.render(write_still=True)
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA'):
            bpy.data.objects.remove(o)
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in {v[1].name for v in objs.values()} and not o.name.startswith('UCX')]:
        bpy.data.objects.remove(o)


def sheets(objs, rdir):
    scn = bpy.context.scene
    g = ground(-0.45, (0.05, 0.045, 0.05))
    sets = (('homey', ('homey',), 36, 6.5), ('walls', ('walls', 'corners', 'lanes', 'chapel'), 40, 10.0), ('roofs', ('roofs',), 60, 12.0), ('street', ('street', 'props'), 36, 6.5),
            ('interior', ('floors', 'walls_int', 'stairs'), 36, 8.0), ('furnishing', ('furniture', 'fittings'), 36, 5.5))
    for tag, groups, wrap, pitch in sets:
        names = [n for n, (gr, o, c) in objs.items() if gr in groups]
        for n, (gr, o, c) in objs.items():
            o.hide_render = n not in names
        x = y = 0.0
        maxx = 0
        for n in names:
            ob = objs[n][1]
            bb = [Vector(c) for c in ob.bound_box]
            w = max(c.x for c in bb) - min(c.x for c in bb)
            if x + w > wrap and x > 0:
                x = 0.0; y -= pitch
            ob.location = (x - min(c.x for c in bb), y, 2.6 if 'Chandelier' in n else 0.0)
            x += w + 1.2
            maxx = max(maxx, x)
        cx, cy = maxx / 2, y / 2
        setup(scn, 2400, 1500, 20, sky=(0.15, 0.13, 0.17), strength=0.7)
        for o in [o for o in bpy.data.objects if o.type in ('LIGHT', 'CAMERA')]:
            bpy.data.objects.remove(o)
        light('SUN', (0, 0, 20), 3.4, (1, 0.9, 0.8), rot=(48, 5, -30))
        span = max(maxx, abs(y) * 2.4)
        cam((cx, cy - span * 0.75 - 4, span * 0.5 + 3), (cx, cy + 1.0, 2.0), 40)
        g.location = (cx, cy, -0.45)
        scn.render.filepath = os.path.join(rdir, 'sheet_%s.png' % tag)
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    rdir = sys.argv[1]
    what = sys.argv[2] if len(sys.argv) > 2 else 'all'
    os.makedirs(rdir, exist_ok=True)
    objs = build_all()
    if what in ('all', 'hero'):
        hero(objs, rdir)
    if what in ('all', 'homey'):
        homey(objs, rdir)
    if what in ('all', 'room'):
        room(objs, rdir)
    if what in ('all', 'sheets'):
        sheets(objs, rdir)
