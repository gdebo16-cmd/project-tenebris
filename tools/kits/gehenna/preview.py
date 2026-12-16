"""Preview renders: an exterior (a two-storey hall with tower), a furnished throne room, and contact sheets of every piece.
python preview.py <render dir> [hero|room|sheets]"""
import sys, os
from gehenna_kit import *
from gprev import *


def N(s):
    return s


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


def hero(objs, rdir):
    scn = bpy.context.scene
    for _, ob, cols in objs.values():
        ob.hide_render = True
    O = lambda n: objs[n][1]
    p = lambda n, x, y, z=0, r=0: put(O(n), x, y, z, r)
    # ground floor: window, portal, window; upper floor: great window, window, great window
    for x, n in ((-4, 'SM_Geh_Wall_Window_4m'), (0, 'SM_Geh_Wall_Portal_4m'), (4, 'SM_Geh_Wall_Window_4m')):
        p(n, x, 0, 0)
    for x, n in ((-4, 'SM_Geh_Wall_Window_Great_4m'), (0, 'SM_Geh_Wall_Arcade_Blind_4m'), (4, 'SM_Geh_Wall_Window_Great_4m')):
        p(n, x, 0, 5)
    # side walls (left end hidden by the tower)
    for z in (0, 5):
        for y in (4, 8):
            p('SM_Geh_Wall_4m', 6, y, z, 90) if False else None
    for sx in (-6, 6):
        for z in (0, 5):
            p('SM_Geh_Pier_Corner_5m', sx, 0, z)
    for sx in (-2, 2):                                                   # buttresses against the seams, tall flyers behind them are the pinnacles
        p('SM_Geh_Buttress_Pier_5m', sx, 0, 0)
        p('SM_Geh_Pinnacle_Small_3m', sx, -1.25, 5.0)
        p('SM_Geh_Gargoyle_Spout_Demon', sx, 0, 7.3)
    for sx in (-6, 6):
        p('SM_Geh_Pinnacle_Great_5m', sx, 0, 10.0)
    # roof
    p('SM_Geh_Roof_Gable_End_4m', -4, 4.0, 10.0, 180); p('SM_Geh_Roof_Gable_4m', 0, 4.0, 10.0); p('SM_Geh_Roof_Gable_End_4m', 4, 4.0, 10.0)
    # tower on the left
    tx = -10.2
    p('SM_Geh_Tower_Shaft_Door_5m', tx, 2.6, 0, 0); p('SM_Geh_Tower_Shaft_Window_5m', tx, 2.6, 5); p('SM_Geh_Tower_Belfry_5m', tx, 2.6, 10)
    p('SM_Geh_Tower_Crown_Square_2m', tx, 2.6, 15)
    p('SM_Geh_Roof_Spire_Square_6m', tx, 2.6, 16.6)
    # second tower right, plainer, with a needle spire
    p('SM_Geh_Tower_Shaft_Plain_5m', 10.2, 2.6, 0); p('SM_Geh_Tower_Shaft_Window_5m', 10.2, 2.6, 5); p('SM_Geh_Tower_Crown_Square_2m', 10.2, 2.6, 10)
    p('SM_Geh_Roof_Pyramid_8m', 10.2, 2.6, 11.6)
    setup(scn, 2400, 1500, 40)
    world_dusk(scn)
    g = ground(0, (0.03, 0.028, 0.03))
    light('SUN', (0, 0, 40), 4.0, (1.0, 0.62, 0.38), rot=(62, 0, 28), size=0.03)
    light('SUN', (0, 0, 40), 0.6, (0.4, 0.5, 0.9), rot=(70, 0, 205), size=0.2)
    cam((-1.5, -46, 10.5), (0.5, 0, 9.0), 40)
    scn.render.filepath = os.path.join(rdir, 'gehenna_exterior.png')
    bpy.ops.render.render(write_still=True)
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA') or o is g or (o.type == 'MESH' and o.name not in [v[1].name for v in objs.values()] and not o.name.startswith('UCX')):
            bpy.data.objects.remove(o)


def room(objs, rdir):
    scn = bpy.context.scene
    for _, ob, cols in objs.values():
        ob.hide_render = True
    O = lambda n: objs[n][1]
    p = lambda n, x, y, z=0, r=0: put(O(n), x, y, z, r)
    for x in (-2, 2):
        for y in (-2, 2):
            p('SM_GehI_Floor_Marble_4x4', x * 1.0 * 1.0 * 1.0 + 0.0, y) if False else p('SM_GehI_Floor_Marble_4x4', x, y)
    for x in (-4, 0, 4):
        pass
    # back wall (room face towards -y) at y = 4.4
    for x, n in ((-2, 'SM_Geh_Wall_Window_4m'), (2, 'SM_Geh_Wall_Window_4m')):
        p(n, x, 4.4, 0, 180)
    # left wall x = -4.4 (room face +x), right wall x = 4.4
    p('SM_Geh_Wall_Window_4m', -4.4, -2, 0, -90); p('SM_Geh_Wall_4m', -4.4, 2, 0, -90)
    p('SM_Geh_Wall_4m', 4.4, 2, 0, 90); p('SM_Geh_Wall_Window_4m', 4.4, -2, 0, 90)
    for sx in (-1, 1):
        p('SM_GehI_Pier_Cluster_5m', sx * 3.9, -3.9)
    for x in (-2, 2):
        for y in (-2, 2):
            p('SM_GehI_Ceiling_RibVault_4x4', x, y)
    p('SM_GehI_Pier_Cluster_5m', 0, -3.9) if False else None
    p('SM_GehI_Throne_Spired_Dais', 0, 2.5)
    p('SM_GehI_Fireplace_Hellmouth_4m', -4.0, 2.0, 0, 90)
    p('SM_GehI_Banner_Wall_Long', -1.5, 3.98, 0.9, 180); p('SM_GehI_Banner_Wall_Long', 1.5, 3.98, 0.9, 180)
    p('SM_GehI_Brazier_Hellfire', -3.0, -2.8); p('SM_GehI_Brazier_Hellfire', 3.0, -2.8)
    p('SM_GehI_Chandelier_Iron_Wheel', 0, -0.4, 4.35)
    p('SM_GehI_Table_Long_Carved_3m', 2.2, -1.0, 0, 90); p('SM_GehI_Chair_Tall_Carved', 1.2, -1.2, 0, 90); p('SM_GehI_Chair_Tall_Carved', 3.2, -1.0, 0, -90)
    p('SM_GehI_Bookcase_Gothic_2m', 3.95, 1.5, 0, 90)
    p('SM_GehI_Sarcophagus_Carved', -2.4, -1.4, 0, 20)
    p('SM_GehI_Candelabra_Standing_Iron', -1.2, -3.3); p('SM_GehI_Candelabra_Standing_Iron', 1.0, -3.4)
    p('SM_GehI_Sconce_Wall_Iron', -3.9, -0.1 + 0.0, 1.8, 90) if False else None
    setup(scn, 2400, 1500, 48)
    scn.world = bpy.data.worlds.new('dark'); scn.world.use_nodes = True
    scn.world.node_tree.nodes['Background'].inputs[0].default_value = (0.03, 0.03, 0.05, 1)
    scn.world.node_tree.nodes['Background'].inputs[1].default_value = 0.4
    light('POINT', (0, -0.4, 2.3), 3000, (1.0, 0.62, 0.3), size=0.5)
    light('POINT', (-3.0, -2.8, 2.0), 900, (1.0, 0.45, 0.15), size=0.3)
    light('POINT', (3.0, -2.8, 2.0), 900, (1.0, 0.45, 0.15), size=0.3)
    light('POINT', (-3.2, 2.0, 0.8), 1400, (1.0, 0.35, 0.08), size=0.3)
    light('POINT', (0, 3.2, 2.6), 1200, (0.9, 0.7, 0.55), size=0.4)
    light('POINT', (0, -6, 3.5), 2500, (0.7, 0.75, 1.0), size=1.0)
    cam((2.0, -9.2, 3.0), (0.0, 1.2, 2.1), 24)
    scn.render.filepath = os.path.join(rdir, 'gehenna_throne_room.png')
    bpy.ops.render.render(write_still=True)
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA') or (o.type == 'MESH' and o.name not in [v[1].name for v in objs.values()] and not o.name.startswith('UCX')):
            bpy.data.objects.remove(o)


def sheets(objs, rdir):
    scn = bpy.context.scene
    g = ground(-0.45, (0.05, 0.045, 0.05))
    sets = (('exterior', ('walls', 'buttress', 'details', 'towers'), 36, 8.5), ('roofs', ('roofs',), 60, 12.0),
            ('interior', ('floors', 'ceilings', 'structure', 'stairs'), 44, 8.5), ('furnishing', ('hearth', 'fittings', 'furniture'), 36, 5.5))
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


def castle(objs, rdir):
    """Castle access scene: curtain wall with wall walk, wall stair, stair turret, towers with fish-scale spires, bridge,
    entrance steps onto a terrace, cart ramp. Seen from the bailey in late daylight so the scales read."""
    scn = bpy.context.scene
    for _, ob, cols in objs.values():
        ob.hide_render = True
    O = lambda n: objs[n][1]
    p = lambda n, x, y, z=0, r=0: put(O(n), x, y, z, r)
    for x in (-6, -2, 2, 6):
        p('SM_Geh_Wall_Portal_4m' if x == 2 else 'SM_Geh_Wall_4m', x, 0, 0)
        p('SM_Geh_WallWalk_Battlement_4m', x, 0, 5)
    p('SM_Geh_Stairs_WallWalk_5m', -7.6, 0, 0)
    for tx, top in ((-11, 'SM_Geh_Roof_Spire_Square_6m'), (11, 'SM_Geh_Roof_Pyramid_8m')):
        p('SM_Geh_Tower_Shaft_Door_5m' if tx > 0 else 'SM_Geh_Tower_Shaft_Plain_5m', tx, 0, 0, 180)
        p('SM_Geh_Tower_Shaft_Window_5m', tx, 0, 5, 180)
        p('SM_Geh_Tower_Belfry_5m', tx, 0, 10, 180)
        p('SM_Geh_Tower_Crown_Square_2m', tx, 0, 15)
        p(top, tx, 0, 16.6)
    p('SM_Geh_Bridge_Arch_8m', 18, 0, 0)
    p('SM_Geh_StairTurret_Square_5m', 6.0, 2.4, 0, 180)
    p('SM_Geh_StairTurret_Square_Upper_5m', 6.0, 2.4, 5, 180)
    p('SM_Geh_StairTurret_Spire_4m', 6.0, 2.4, 10)
    for x in (-6, -2, 2, 6):
        p('SM_Geh_Terrace_4x4', x, 14)
    p('SM_Geh_Steps_Entrance_8m', 3.8, 12, 0)
    p('SM_Geh_Ramp_Flagstone_8m', -6, 4, 0)
    setup(scn, 2400, 1500, 40)
    world_dusk(scn)
    scn.world.node_tree.nodes['Background'].inputs[1].default_value = 0.08
    g = ground(0, (0.03, 0.028, 0.03))
    light('SUN', (0, 0, 40), 2.2, (1.0, 0.97, 0.94), rot=(52, 0, 150), size=0.03)
    light('SUN', (0, 0, 40), 0.5, (0.5, 0.58, 0.9), rot=(65, 0, 20), size=0.2)
    cam((30, 44, 19), (0, 2, 6.0), 30)
    scn.render.filepath = os.path.join(rdir, 'gehenna_castle.png')
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    rdir = sys.argv[1]
    what = sys.argv[2] if len(sys.argv) > 2 else 'all'
    os.makedirs(rdir, exist_ok=True)
    objs = build_all()
    if what in ('all', 'hero'):
        hero(objs, rdir)
    if what in ('all', 'room'):
        room(objs, rdir)
    if what in ('all', 'castle'):
        castle(objs, rdir)
    if what in ('all', 'sheets'):
        sheets(objs, rdir)
