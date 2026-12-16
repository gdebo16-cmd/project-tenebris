"""Preview renders: a furnished longhouse room (front wall cut away) and a sheet of every piece.
python preview.py <render dir>"""
import sys, os
from orc_interior import *

def put(objs, name, x, y, z=0.0, rot=0.0):
    src = objs[name][1]
    ob = src.copy()
    bpy.context.collection.objects.link(ob)
    ob.hide_render = False
    ob.location = (x, y, z)
    ob.rotation_euler = (0, 0, math.radians(rot))
    return ob

def setup(scn, w, h, samples=48):
    scn.render.engine = 'CYCLES'
    scn.cycles.samples = samples
    scn.cycles.device = 'CPU'
    scn.cycles.use_denoising = True
    scn.render.resolution_x, scn.render.resolution_y = w, h
    scn.view_settings.view_transform = 'Standard'
    scn.world = bpy.data.worlds.new('w')
    scn.world.use_nodes = True
    bg = scn.world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (0.5, 0.58, 0.7, 1)
    bg.inputs[1].default_value = 0.5 if samples > 30 else 0.4

def light(kind, loc, energy, color=(1, 1, 1), rot=None, size=None):
    L = bpy.data.lights.new(kind, kind)
    L.energy = energy
    L.color = color
    if size is not None and kind == 'POINT':
        L.shadow_soft_size = size
    o = bpy.data.objects.new(kind, L)
    o.location = loc
    if rot:
        o.rotation_euler = tuple(math.radians(r) for r in rot)
    bpy.context.collection.objects.link(o)

def cam(loc, tgt, lens=22):
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    c.data.lens = lens
    bpy.context.collection.objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = c

def main(rdir):
    os.makedirs(rdir, exist_ok=True)
    objs = build_all()
    for _, ob in objs.values():
        ob.hide_render = True
    scn = bpy.context.scene
    N = lambda s: 'SM_OrcI_' + s
    # ---- room: 12 x 8 m, back wall y = 6, side walls x = +-6, front open
    for x in (-4, 0, 4):
        for y in (0, 4):
            put(objs, N('Floor_Plank_4x4') if x == -4 else N('Floor_Stone_4x4'), x, y)
    for x, nm in ((-4, 'Wall_Plank_Window'), (0, 'Wall_Plank_Plain'), (4, 'Wall_Plank_Door')):
        put(objs, N(nm), x, 6, 0, 180)
    put(objs, N('Wall_Plank_Window'), -6, 0, 0, -90); put(objs, N('Wall_Plank_Plain'), -6, 4, 0, -90)
    put(objs, N('Wall_Stone_Window'), 6, 0, 0, 90); put(objs, N('Wall_Stone_Plain'), 6, 4, 0, 90)
    for cx, cy in ((-6, 6), (6, 6), (-6, -2), (6, -2)):
        put(objs, N('Corner_Post_3m'), cx, cy)
    for bx in (-2, 2):
        put(objs, N('Post_Braced_Heavy_3m'), bx, 2, 0, 90)
    put(objs, N('Table_Barrel_Round'), 2.6, 3.6); put(objs, N('Stool_High'), 3.5, 3.3); put(objs, N('Stool_High'), 1.9, 3.1); put(objs, N('Table_Setting_Clutter'), -3.4, 0.4, 0.9)
    put(objs, N('War_Hearth_Wall_3m'), 0, 5.78, 0, 180)
    put(objs, N('Hall_Fire_Pit'), 0, 1.5)
    put(objs, N('Table_Long_3m'), -3.4, 0.4); put(objs, N('Bench_Long_3m'), -3.4, -0.55); put(objs, N('Bench_Long_3m'), -3.4, 1.35)
    put(objs, N('Rug_Fur_Bear_2x3'), 2.6, -0.2, 0.012, 90)
    put(objs, N('Chair_Chieftain'), -3.4, 5.0, 0, 180)
    put(objs, N('Bed_Fur_Platform'), 5.0, 3.0, 0, 90); put(objs, N('Bunk_Fur_Double'), 5.35, -0.9, 0, 90)
    put(objs, N('Chest_Iron_Bound'), -5.5, 1.4, 0, -90)
    put(objs, N('Shelf_Wall_2m'), -5.83, 4.0, 0, -90)
    put(objs, N('Barrel_Water'), 5.3, 5.2); put(objs, N('Sacks_Pile'), 4.0, 5.3); put(objs, N('Crates_Stack'), 5.2, 4.3, 0, 90)
    put(objs, N('Trophy_Boar_Skull_Wall'), -2.2, 5.83, 0, 180); put(objs, N('Shield_Round_Wall'), 2.3, 5.83, 0, 180)
    put(objs, N('Axes_Crossed_Wall'), 3.2, 5.83, 0, 180); put(objs, N('Banner_Wall_Long'), -1.4, 5.83, 0, 180)
    put(objs, N('Sconce_Torch_Wall'), 1.7, 5.83, 0, 180); put(objs, N('Sconce_Torch_Wall'), -1.7, 5.83, 0, 180)
    put(objs, N('Trophy_Horns_Rack_Wall'), -5.83, 2.4, 0, -90); put(objs, N('Hide_Stretched_Wall'), -5.83, 5.0, 0, -90); put(objs, N('Herbs_Hanging_Wall'), 1.0, 5.83, 0, 180)
    put(objs, N('Skulls_Pile'), -5.2, 5.2); put(objs, N('Brazier_Standing'), 2.6, 4.6); put(objs, N('Stool_Round'), -1.0, 3.2)
    put(objs, N('Tusk_Pair_Wall'), 4, 5.83, 0, 180)
    setup(scn, 2000, 1250)
    light('SUN', (0, 0, 20), 0.9, (1, 0.85, 0.65), rot=(62, 0, 18))
    light('POINT', (0, 1.5, 0.9), 1600, (1.0, 0.55, 0.22), size=0.4)
    light('POINT', (-3.4, 0.4, 2.0), 500, (1.0, 0.6, 0.3), size=0.3)
    light('POINT', (3.0, 3.6, 1.6), 400, (1.0, 0.6, 0.3), size=0.3)
    light('POINT', (0, 5.0, 1.0), 700, (1.0, 0.6, 0.3), size=0.3)
    light('POINT', (1.7, 5.4, 2.3), 150, (1.0, 0.6, 0.25), size=0.1)
    light('POINT', (-1.7, 5.4, 2.3), 150, (1.0, 0.6, 0.25), size=0.1)
    cam((-1.5, -9.5, 4.4), (0.0, 2.6, 1.2), 24)
    scn.render.filepath = os.path.join(rdir, 'orc_interior_room.png')
    bpy.ops.render.render(write_still=True)
    # ---- sheet
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA') or (o.name not in [v[1].name for v in objs.values()] and o.type == 'MESH'):
            bpy.data.objects.remove(o)
    for _, ob in objs.values():
        ob.hide_render = False
    ground = bpy.data.materials.new('g'); ground.use_nodes = True
    ground.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.13, 0.12, 0.1, 1)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -0.35)); bpy.context.object.data.materials.append(ground)
    gp = bpy.context.object
    for tag, groups, wrap, pitch in (('structure', ('walls', 'floors', 'ceilings', 'stairs'), 30, 7.5), ('props', ('hearth', 'furniture', 'trophies'), 24, 5.2)):
        names = [n for n, (g, o) in objs.items() if g in groups]
        for n, (g, o) in objs.items():
            o.hide_render = n not in names
        x = y = 0.0
        row = 0
        maxx = 0
        for n in names:
            ob = objs[n][1]
            bb = [Vector(c) for c in ob.bound_box]
            w = max(c.x for c in bb) - min(c.x for c in bb)
            if x + w > wrap and x > 0:
                x = 0.0; y -= pitch; row += 1
            ob.location = (x - min(c.x for c in bb), y, 3.0 if n.endswith('Chandelier_Bone_Wheel') else 0.0)
            x += w + 1.2
            maxx = max(maxx, x)
        cx, cy = maxx / 2, y / 2
        setup(scn, 2400, 1500, 24)
        for o in [o for o in bpy.data.objects if o.type in ('LIGHT', 'CAMERA')]:
            bpy.data.objects.remove(o)
        light('SUN', (0, 0, 20), 3.4, (1, 0.95, 0.88), rot=(48, 5, -30))
        span = max(maxx, abs(y) * 2.4)
        cam((cx, cy - span * 0.42 - 4, span * 0.36 + 2), (cx, cy + 1.0, 1.2), 40)
        gp.location = (cx, cy, -0.35)
        scn.render.filepath = os.path.join(rdir, 'orc_interior_sheet_%s.png' % tag)
        bpy.ops.render.render(write_still=True)

if __name__ == '__main__':
    main(sys.argv[1])
