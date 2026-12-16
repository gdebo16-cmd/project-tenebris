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


def skyline(objs, rdir):
    """Dense terraced hill city at dusk: terrace walls, stacked rows of marble houses, spire towers, a viaduct, lit windows."""
    import random
    r = random.Random(7)
    scn = bpy.context.scene
    for _, ob, cols in objs.values():
        ob.hide_render = True
    O = lambda n: objs['SM_GehC_' + n][1]
    p = lambda n, x, y, z=0.0, rot=0: put(O(n), x, y, z, rot)
    houses = ['Wall_Portal_4m', 'Wall_Window_Twin_4m', 'Wall_Window_Tall_4m', 'Wall_Shopfront_4m', 'Wall_Window_Twin_4m', 'Wall_Balcony_4m', 'Wall_Oriel_4m']
    for t in range(4):
        gz = 6.0 * t
        y0 = 24.0 * t
        for x in range(-24, 28, 4):
            p('Terrace_Arcade_4m', x, y0 - 3.0, gz - 6.0) if t > 0 else None
            if t > 0:
                p('Hedge_Clipped_4m', x, y0 - 3.0 + 1.5, gz) if r.random() < 0.7 else None
            floors = r.choice((2, 3, 3, 4))
            for f in range(floors):
                nm = houses[(f * 3 + x // 4 + t) % len(houses)] if f > 0 else ('Wall_Portal_4m' if (x // 4 + t) % 3 == 0 else 'Wall_Shopfront_4m' if (x // 4 + t) % 3 == 1 else 'Wall_Window_Tall_4m')
                if f > 0 and nm in ('Wall_Portal_4m', 'Wall_Shopfront_4m'):
                    nm = 'Wall_Window_Twin_4m'
                p(nm, x, y0, gz + 4.0 * f)
            rz = gz + 4.0 * floors
            p('Roof_Gable_Front_4m' if r.random() < 0.6 else 'Roof_Gable_Front_Stepped_4m', x, y0, rz)
            p('Roof_Gable_Run_4m', x, y0 + 5.7, rz, 90)
            if r.random() < 0.4:
                p('Chimney_Stack', x, y0 + 5.0, rz + 2.7)
        # spire towers at both ends and one in the middle
        for tx in (-22, 2 + 4 * (t % 2), 24):
            ty = y0 + 6
            fl = 4 + t % 2
            for f in range(fl):
                z = gz + 4.0 * f
                nm = 'Wall_Window_Tall_4m' if f else 'Wall_Portal_4m'
                p(nm, tx, ty - 2, z); p('Wall_Window_Tall_4m', tx, ty + 2, z, 180)
                p('Wall_Window_Twin_4m', tx + 2, ty, z, 90); p('Wall_Window_Twin_4m', tx - 2, ty, z, -90)
            for cx, cy in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
                for f in range(fl):
                    p('Corner_Pier_4m', tx + cx, ty + cy, gz + 4.0 * f)
            p('Spire_Needle_4m', tx, ty, gz + 4.0 * fl)
    for t in (1, 2):
        for x in (-16, -8, 0, 8, 16):
            p('Viaduct_Span_8m', x, 15.0 * t + 8, 6.0 * (t - 1) + 0.0) if False else None
    for x in (-12, -4, 4, 12):
        p('Viaduct_Span_8m', x, -9.0, 0.0)
    setup(scn, 2600, 1700, 36)
    world_dusk(scn)
    for sun in [o for o in bpy.data.objects if o.type == 'LIGHT']:
        bpy.data.objects.remove(sun)
    g = ground(-0.05, (0.03, 0.03, 0.035), size=900)
    light('SUN', (0, 0, 40), 2.0, (0.9, 0.55, 0.4), rot=(76, 0, 20), size=0.05)
    light('SUN', (0, 0, 40), 0.8, (0.35, 0.45, 0.8), rot=(60, 0, 200), size=0.2)
    gm = bpy.data.materials.get('M_Gehenna_Glass')
    if gm:
        b = gm.node_tree.nodes['Principled BSDF']
        b.inputs['Emission Color'].default_value = (1.0, 0.62, 0.25, 1); b.inputs['Emission Strength'].default_value = 2.5
        b.inputs['Base Color'].default_value = (0.3, 0.2, 0.1, 1)
    light('SUN', (0, 0, 40), 1.4, (0.8, 0.85, 1.0), rot=(50, 0, -10), size=0.3)
    cam((6, -100, 64), (2, 32, 14), 30)
    scn.render.filepath = os.path.join(rdir, 'gehenna_city_skyline.png')
    bpy.ops.render.render(write_still=True)


def organic(objs, rdir):
    """A grown hill city: blocks of varied width, height, rotation and spacing, with lanes, open squares, spires, a viaduct and a chapel."""
    import random
    r = random.Random(11)
    scn = bpy.context.scene
    for _, ob, cols in objs.values():
        ob.hide_render = True
    O = lambda n: objs['SM_GehC_' + n][1]
    def put_rot(n, lx, ly, lz, lrot, bx, by, bz, brot):
        a = math.radians(brot)
        wx = bx + lx * math.cos(a) - ly * math.sin(a)
        wy = by + lx * math.sin(a) + ly * math.cos(a)
        return put(O(n), wx, wy, bz + lz, lrot + brot)
    slope = 0.34
    hill = lambda y: max(0.0, (y + 6) * slope)
    walls_low = ['Wall_Portal_4m', 'Wall_Shopfront_4m', 'Wall_Window_Tall_4m', 'Wall_Window_Twin_4m']
    walls_up = ['Wall_Window_Twin_4m', 'Wall_Window_Tall_4m', 'Wall_Balcony_4m', 'Wall_Oriel_4m', 'Wall_Window_Twin_4m']
    def block(bx, by, bz, brot, bays, floors, depth_roof=True, spire=False, tall=False):
        for i in range(bays):
            lx = (i - (bays - 1) / 2.0) * 4.0
            fl = max(2, floors + r.choice((-1, 0, 0, 1)))
            for f in range(fl):
                nm = r.choice(walls_low) if f == 0 else r.choice(walls_up)
                put_rot(nm, lx, 0, 4.0 * f, 0, bx, by, bz, brot)
                put_rot('Wall_Plain_4m', lx, 8.0, 4.0 * f, 180, bx, by, bz, brot)
                for sy in (2.0, 6.0):
                    if i == 0:
                        put_rot('Wall_Plain_4m', lx - 2.0, sy, 4.0 * f, -90, bx, by, bz, brot)
                    if i == bays - 1:
                        put_rot('Wall_Plain_4m', lx + 2.0, sy, 4.0 * f, 90, bx, by, bz, brot)
            rz = 4.0 * fl
            kind = r.random()
            if bays >= 3 and kind < 0.5:
                pass
            elif kind < 0.55:
                put_rot('Roof_Gable_Front_4m', lx, 0, rz, 0, bx, by, bz, brot); put_rot('Roof_Gable_Run_4m', lx, 5.7, rz, 90, bx, by, bz, brot)
            else:
                put_rot('Roof_Gable_Front_Stepped_4m', lx, 0, rz, 0, bx, by, bz, brot); put_rot('Roof_Gable_Run_4m', lx, 5.7, rz, 90, bx, by, bz, brot)
            if r.random() < 0.35:
                put_rot('Chimney_Stack', lx, 5.0, rz + 2.7, 0, bx, by, bz, brot)
        if bays >= 3:                                       # long houses get a wide ridge roof instead of gables sometimes
            pass
        if spire:
            tx = (bays / 2.0 + 0.0) * 4.0 + 2.0
            fl = floors + 2
            for f in range(fl):
                z = 4.0 * f
                put_rot('Wall_Window_Tall_4m', tx, -2, z, 0, bx, by, bz, brot); put_rot('Wall_Window_Tall_4m', tx, 2, z, 180, bx, by, bz, brot)
                put_rot('Wall_Window_Twin_4m', tx + 2, 0, z, 90, bx, by, bz, brot); put_rot('Wall_Window_Twin_4m', tx - 2, 0, z, -90, bx, by, bz, brot)
                for cx, cy in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
                    put_rot('Corner_Pier_4m', tx + cx, cy, z, 0, bx, by, bz, brot)
            put_rot('Spire_Needle_4m', tx, 0, 4.0 * fl, 0, bx, by, bz, brot)
        # retaining wall under the front where the ground is high
        if bz > 5.0:
            for i in range(bays + (2 if spire else 0)):
                lx = (i - (bays - 1) / 2.0) * 4.0
                put_rot('Terrace_Arcade_4m', lx, -3.0, -6.0, 0, bx, by, bz, brot)
                if r.random() < 0.6:
                    put_rot('Hedge_Clipped_4m', lx, -1.4, 0, 0, bx, by, bz, brot)
    y = -4.0
    row = 0
    chapel_done = False
    while y < 120:
        x = -52 + r.uniform(0, 10)
        rowdrift = math.sin(row * 0.9) * 8
        while x < 52:
            bays = r.choice((1, 1, 2, 2, 3, 4))
            w = bays * 4.0
            gap = r.choice((2, 3, 4, 4, 6, 8, 12)) if r.random() < 0.88 else 22
            by = y + r.uniform(-4.5, 4.5) + math.sin(x * 0.05 + row) * 4
            bx = x + w / 2 + rowdrift * 0.2
            bz = hill(by)
            brot = r.uniform(-16, 16) + math.sin(x * 0.04) * 8
            fl = r.choice((2, 3, 3, 4, 5, 6))
            if r.random() < 0.07 and gap > 6:
                gap = 0
                # open square with a fountain or well and hedges
                put(O('Fountain_Plaza'), bx, by - 4, bz); 
                for k in range(4):
                    put(O('Lamp_Post_Iron'), bx - 6 + k * 4, by - 9, bz)
                x += 18
                continue
            if not chapel_done and row == 2 and abs(x) < 20:
                put_rot('Chapel_Facade_8m', 0, 0, 0, 0, bx, by, bz, brot)
                for k in (-1, 1):
                    put_rot('Chapel_Buttress_8m', k * 4.0, 0, 0, 0, bx, by, bz, brot)
                for yy in (1.8, 5.8):
                    put_rot('Chapel_Roof_Run_4m', 0, yy, 7.5, 90, bx, by, bz, brot)
                chapel_done = True
                x += 12 + gap
                continue
            block(bx, by, bz, brot, bays, fl, spire=(r.random() < 0.16))
            x += w + gap
        y += r.uniform(12, 15)
        row += 1
    # viaduct and a few lamps down in the front lane
    for k in range(3):
        put(O('Viaduct_Span_8m'), -12 + 8 * k + 3, -10, 0, 0)
    setup(scn, 2800, 1800, 36)
    world_dusk(scn)
    for sun in [o for o in bpy.data.objects if o.type == 'LIGHT']:
        bpy.data.objects.remove(sun)
    # a sloped hill instead of a flat plane
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=60, size=400, location=(0, 40, 0))
    g = bpy.context.object
    for v in g.data.vertices:
        v.co.z = hill(v.co.y + 40) - 0.2 + 0.0
    gm = bpy.data.materials.new('hill'); gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.09, 0.075, 0.06, 1)
    gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
    g.data.materials.append(gm)
    gl = bpy.data.materials.get('M_Gehenna_Glass')
    if gl:
        b = gl.node_tree.nodes['Principled BSDF']
        b.inputs['Emission Color'].default_value = (1.0, 0.62, 0.25, 1); b.inputs['Emission Strength'].default_value = 2.5
        b.inputs['Base Color'].default_value = (0.3, 0.2, 0.1, 1)
    light('SUN', (0, 0, 40), 3.4, (0.95, 0.65, 0.45), rot=(62, 0, 25), size=0.05)
    light('SUN', (0, 0, 40), 1.2, (0.5, 0.6, 0.95), rot=(55, 0, -25), size=0.3)
    cam((-10, -92, 52), (4, 40, 22), 32)
    scn.render.filepath = os.path.join(rdir, 'gehenna_city_organic.png')
    bpy.ops.render.render(write_still=True)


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
    if what in ('all', 'organic'):
        organic(objs, rdir)
    if what in ('all', 'skyline'):
        skyline(objs, rdir)
    if what in ('all', 'homey'):
        homey(objs, rdir)
    if what in ('all', 'room'):
        room(objs, rdir)
    if what in ('all', 'sheets'):
        sheets(objs, rdir)
