"""Preview renders: the great hall, the grand stair with a gallery, a tower with its spiral, and a sheet of every piece.
python preview.py <render dir> [hall|levels|tower|sheets ...]"""
import sys, os
from render import *
from castle_interior import build_all

N = lambda s: 'SM_CastleI_' + s


class Scene:
    def __init__(self, objs):
        self.objs = objs
        self.made = []

    def put(self, name, x, y, z=0.0, rot=0.0):
        ob = put(self.objs, N(name), x, y, z, rot)
        self.made.append(ob)
        return ob

    def clear(self):
        for o in self.made:
            bpy.data.objects.remove(o)
        self.made = []
        for o in [o for o in bpy.data.objects if o.type in ('LIGHT', 'CAMERA')]:
            bpy.data.objects.remove(o)


def finish(scn, path, w=2000, h=1250, samples=40):
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)


def hall(sc, rdir, scn):
    P = sc.put
    # floor 8 x 16 m (2 x 4 tiles), a marble dais end
    for x in (-2, 2):
        for y in (2, 6, 10):
            P('Floor_Flagstone_4x4', x, y)
    P('Floor_Marble_Checker_4x4', -2, 14); P('Floor_Marble_Checker_4x4', 2, 14)
    # walls: left (x=-4), right (x=4), back (y=16); 6 m hall walls
    for i, y in enumerate((2, 6, 10, 14)):
        P('Wall_Hall_Window_Tracery_6m', -4.4, y, 0, -90)
        P('Wall_Hall_GreatDoor_6m' if i == 0 else ('Wall_Hall_Window_Tracery_6m' if i != 3 else 'Wall_Hall_Plain_6m'), 4.4, y, 0, 90)
        P('WallShaft_Triple_6m', -4.0, y - 2, 0, -90)
        P('WallShaft_Triple_6m', 4.0, y - 2, 0, 90)
    P('WallShaft_Triple_6m', -4.0, 16, 0, -90); P('WallShaft_Triple_6m', 4.0, 16, 0, 90)
    P('Wall_Hall_Fireplace_6m', -2, 16.4, 0, 180)
    P('Wall_Hall_Window_Tracery_6m', 2, 16.4, 0, 180)
    # roof: hammerbeam trusses over the hall, rib vault over the dais bay
    for y in (2, 6, 10):
        P('Truss_Hammerbeam_8m', 0, y, 6.0, 90)
    P('Ceiling_Vault_Groin_Pointed_4x4', -2, 14, 6.0); P('Ceiling_Vault_Groin_Pointed_4x4', 2, 14, 6.0)
    # dais, throne, high table
    P('Dais_Steps_6m', 0, 12.9, 0)
    P('Throne_Carved_Oak', 0, 14.9, 0.6, 180)
    P('Table_High_Carved_3m6', 0, 13.6, 0.6)
    P('Chair_Armed_Oak', -1.0, 14.25, 0.6, 180); P('Chair_Armed_Oak', 1.0, 14.25, 0.6, 180)
    P('Table_Setting_Feast', 0, 13.6, 0.69)
    # feasting tables down the hall
    for x in (-2.0, 2.0):
        P('Table_High_Carved_3m6', x, 6.0, 0, 90)
        P('Table_Setting_Feast', x, 6.0, 0.83, 90)
        P('Bench_Long_Oak_3m6', x - 0.85, 6.0, 0, 90); P('Bench_Long_Oak_3m6', x + 0.85, 6.0, 0, 90)
        P('Table_High_Carved_3m6', x, 9.8, 0, 90) if False else None
    P('Rug_Long_Woven_1x3', 0, 5.5, 0.01, 90)
    P('Barrel_Oak_Hooped', -3.4, 1.0); P('Barrel_Oak_Hooped', -3.4, 1.9); P('Chest_IronBound', 3.3, 2.0, 0, 90)
    P('Bookshelf_Tall_Oak', 3.6, 11.0, 0, 90) if False else None
    P('Brazier_Iron_Standing', -3.1, 12.0); P('Brazier_Iron_Standing', 3.1, 12.0)
    P('Candelabra_Standing_Iron', -1.0, 10.0); P('Candelabra_Standing_Iron', 1.0, 10.0)
    for y in (4, 10):
        P('Chandelier_Iron_Ring', 0, y, 5.6)
    for y in (3.9, 8.0, 12.0):
        P('Sconce_Torch_Wall', -3.98, y, 0.6, -90); P('Sconce_Torch_Wall', 3.98, y, 0.6, 90)
    P('Banner_Heraldic_Long', -3.2, 15.98, 2.6, 180); P('Banner_Heraldic_Long', 3.2, 15.98, 2.6, 180); P('Banner_Heraldic_Long', 0.1, 15.98, 2.8, 180)
    P('Tapestry_Wall_2x3', 3.98, 13.5, 1.0, 90) if False else None
    P('Shield_Heater_Wall', 0.0, 15.98, 3.2, 180)
    P('WeaponRack_Wall_Swords_Spears', 2.8, 15.98, 0.4, 180)
    P('Tapestry_Wall_2x3', 3.98, 14.0, 1.4, 90)
    setup(scn, 2000, 1250, 48)
    scn.world.node_tree.nodes['Background'].inputs[1].default_value = 0.35
    light('SUN', (0, 0, 30), 1.5, (1, 0.82, 0.55), rot=(48, 0, 62))
    for y in (4, 10):
        light('POINT', (0, y, 4.6), 2300, (1.0, 0.62, 0.3), size=0.5)
    light('POINT', (-3.1, 12.0, 1.5), 1100, (1.0, 0.55, 0.22), size=0.3)
    light('POINT', (3.1, 12.0, 1.5), 1100, (1.0, 0.55, 0.22), size=0.3)
    light('POINT', (-2.0, 15.0, 1.4), 1600, (1.0, 0.5, 0.2), size=0.4)
    light('AREA', (0, 8, 10), 5000, (0.8, 0.85, 1.0)) if False else None
    cam((0.6, -13.5, 5.4), (0.0, 9.5, 2.6), 26)
    finish(scn, os.path.join(rdir, 'castle_hall.png'))
    cam((6.5, -2.0, 2.0), (-1.0, 10.5, 2.6), 19) if False else None


def levels(sc, rdir, scn):
    P = sc.put
    # ground level: 8 m wide hall, grand stair rises to a gallery on the back wall; storey 2 above
    for x in (-2, 2):
        for y in (-2, 2):
            P('Floor_Flagstone_4x4', x, y)
    P('Floor_Flagstone_4x4', -2, -6); P('Floor_Flagstone_4x4', 2, -6)
    P('Stair_Grand_Imperial_8x7', 0, 0.2, 0)
    # walls L0 and L1 around the stair hall: left, right, back
    for z in (0, 3):
        for y in (-5.8, -1.8, 2.2):
            P('Wall_Ashlar_Window_4m' if z == 0 else 'Wall_Ashlar_Arcade_4m', -4.4, y, z, -90)
            P('Wall_Ashlar_Window_4m' if z == 0 else 'Wall_Ashlar_Arcade_4m', 4.4, y, z, 90)
        P('Wall_Ashlar_Plain_4m', -2, 6.0, z, 180) if False else None
    # back wall: stairs reach a gallery at y ~ 3.8 .. 5
    for x in (-2, 2):
        P('Wall_Ashlar_Plain_4m', x, 5.4, 0, 180)
        P('Wall_Ashlar_Arch_4m' if x < 0 else 'Wall_Ashlar_Door_4m', x, 5.4, 3, 180)
    # upper floor either side of the gallery (joisted oak) and a stone balcony back to the side wall
    P('Floor_Joisted_Oak_4x4', -6.0, 6.0, 3.0) if False else None
    P('Gallery_Balcony_Stone_4m', 0, 6.0, 3.0, 0) if False else None
    # tapestry and banners on the back wall, light
    P('Banner_Heraldic_Long', -2.0, 5.0, 0.2, 180); P('Banner_Heraldic_Long', 2.0, 5.0, 0.2, 180)
    P('Chandelier_Iron_Ring', 0, -1.0, 6.0)
    P('Brazier_Iron_Standing', -3.2, -6.0); P('Brazier_Iron_Standing', 3.2, -6.0)
    P('Rug_Long_Woven_1x3', 0, -3.2, 0.01, 90)
    P('Candelabra_Standing_Iron', -3.4, -2.3); P('Candelabra_Standing_Iron', 3.4, -2.3)
    P('Tapestry_Wall_2x3', 4.0, -3.8, 0.9, 90)
    # upper floor: minstrel gallery over the near end, timber stair beside the stone one
    P('Floor_Joisted_Oak_4x4', 0, -8.0, 6.0) if False else None
    setup(scn, 2000, 1250, 48)
    scn.world.node_tree.nodes['Background'].inputs[1].default_value = 0.3
    light('SUN', (0, 0, 30), 2.0, (1, 0.82, 0.55), rot=(52, 0, 40))
    light('POINT', (0, -1.0, 4.4), 2600, (1.0, 0.62, 0.3), size=0.5)
    light('POINT', (-3.2, -6.0, 1.6), 1000, (1.0, 0.55, 0.22), size=0.3)
    light('POINT', (3.2, -6.0, 1.6), 1000, (1.0, 0.55, 0.22), size=0.3)
    light('POINT', (0, 4.2, 4.6), 1200, (1.0, 0.6, 0.3), size=0.3)
    cam((-5.2, -13.5, 6.2), (0.0, 1.8, 2.4), 24)
    finish(scn, os.path.join(rdir, 'castle_levels.png'))


def tower(sc, rdir, scn):
    P = sc.put
    h = 2.3
    s = 4.6
    # three storeys; two sides are cut away (left x and front y)
    for z, door in ((0, True), (3, False), (6, False)):
        P('Tower_Wall_Door_4m6' if door else 'Tower_Wall_Plain_4m6', 0, h + 0.3, z, 180)
        P('Tower_Wall_Plain_4m6' if z != 3 else 'Tower_Wall_Door_4m6', h + 0.3, 0, z, 90)
    P('Tower_Floor_Flagstone_4m6', 0, 0, 0)
    P('Stair_Spiral_Newel_3m', 0, 0, 0)
    P('Tower_Floor_StairHole_4m6', 0, 0, 3.0)
    P('Stair_Spiral_Newel_3m', 0, 0, 3.0)
    P('Tower_Floor_StairLanding_4m6', 0, 0, 6.0)
    P('Tower_Ceiling_Vault_4m6', 0, 0, 9.0)
    for z in (6,):
        P('Wall_Ashlar_Plain_4m', 0, 0, 100, 0) if False else None
    P('Tower_Wall_Plain_4m6', 0, h + 0.3, 9, 180) if False else None
    P('Sconce_Torch_Wall', -2.2, 0.0, 1.4, 0) if False else None
    P('Brazier_Iron_Standing', 1.6, -1.6, 6.0)
    P('Chest_IronBound', 1.5, 1.7, 6.0, 180)
    P('Candelabra_Standing_Iron', -1.8, 1.8, 6.0)
    P('Banner_Heraldic_Long', 0.9, h - 0.02 + 0.0, 6.2, 180)
    P('Sconce_Torch_Wall', -0.9, h - 0.02, 7.0 - 0.6 - 0.0, 180) if False else None
    setup(scn, 2000, 1250, 48)
    scn.world.node_tree.nodes['Background'].inputs[1].default_value = 0.35
    light('SUN', (0, 0, 30), 2.4, (1, 0.85, 0.6), rot=(50, 0, -35))
    light('POINT', (1.6, -1.6, 7.3), 1000, (1.0, 0.55, 0.25), size=0.3)
    light('POINT', (0.0, 0.0, 2.3), 700, (1.0, 0.62, 0.3), size=0.3)
    light('POINT', (0.0, 0.0, 5.3), 700, (1.0, 0.62, 0.3), size=0.3)
    cam((-7.5, -9.5, 7.2), (0.0, 0.0, 4.4), 28)
    finish(scn, os.path.join(rdir, 'castle_tower.png'))


def sheets(objs, sc, rdir, scn):
    for _, ob in objs.values():
        ob.hide_render = False
    ground = bpy.data.materials.new('g'); ground.use_nodes = True
    ground.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.13, 0.12, 0.1, 1)
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -0.45)); gp = bpy.context.object; gp.data.materials.append(ground)
    for tag, groups, wrap, pitch, lens in (('structure', ('walls', 'hall', 'columns', 'floors', 'ceilings'), 52, 8.5, 38),
                                           ('stairs_levels', ('stairs', 'galleries', 'tower'), 46, 9.0, 36),
                                           ('props', ('furniture', 'lights', 'hangings'), 30, 4.6, 40)):
        names = [n for n, (g, o) in objs.items() if g in groups]
        for n, (g, o) in objs.items():
            o.hide_render = n not in names
        x = y = 0.0
        maxx = 0
        for n in names:
            ob = objs[n][1]
            bb = [Vector(c) for c in ob.bound_box]
            w = max(c.x for c in bb) - min(c.x for c in bb)
            if x + w > wrap and x > 0:
                x = 0.0
                y -= pitch
            zlift = 0.0
            if 'Ceiling' in n or 'Truss' in n:
                zlift = 0.0
            ob.location = (x - min(c.x for c in bb), y, zlift)
            x += w + 1.4
            maxx = max(maxx, x)
        cx, cy = maxx / 2, y / 2
        for o in [o for o in bpy.data.objects if o.type in ('LIGHT', 'CAMERA')]:
            bpy.data.objects.remove(o)
        setup(scn, 2400, 1500, 24)
        light('SUN', (0, 0, 20), 3.6, (1, 0.95, 0.88), rot=(48, 5, -30))
        span = max(maxx, abs(y) * 2.4)
        cam((cx, cy - span * 0.46 - 4, span * 0.4 + 2), (cx, cy + 1.0, 1.2), lens)
        gp.location = (cx, cy, -0.45)
        scn.render.filepath = os.path.join(rdir, 'castle_sheet_%s.png' % tag)
        bpy.ops.render.render(write_still=True)


def main(rdir, which):
    os.makedirs(rdir, exist_ok=True)
    objs, _ = build_all(report=False)
    for _, ob in objs.values():
        ob.hide_render = True
    scn = bpy.context.scene
    sc = Scene(objs)
    setup(scn, 2000, 1250, 48)
    for name in which:
        if name == 'sheets':
            sheets(objs, sc, rdir, scn)
        else:
            for _, ob in objs.values():
                ob.hide_render = True
            {'hall': hall, 'levels': levels, 'tower': tower}[name](sc, rdir, scn)
            sc.clear()


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1:] or ['hall', 'levels', 'tower', 'sheets'])
