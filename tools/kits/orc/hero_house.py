"""One close-up 'hero' orc house, built to be compared with the cliff-village reference. Run: python hero_house.py <out dir>"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orc_kit import *


def laps(P, length, z0, z1, rot, cx, cy, off=0.0, tilt=7.0):
    """Overlapping horizontal boards (lap siding) along a wall of `length`, outer face towards local -y."""
    t = math.radians(tilt)
    ax, ay, az = (1, 0, 0), (0, math.cos(t), -math.sin(t)), (0, math.sin(t), math.cos(t))
    Q = Piece('t', seed=int(cx * 5 + cy * 3 + z0 * 7) + 2)
    z = z0
    row = 0
    while z < z1 - 0.05:
        x = -length / 2 + (0.0 if row % 2 else 0.5)
        h = min(0.3, z1 - z + 0.04)
        while x < length / 2 - 0.02:
            ln = min(Q.r.uniform(0.9, 1.7), length / 2 - x)
            if ln > 0.15:
                k = Q.r.uniform(0.72, 1.0)
                Q.blk((x + ln / 2, off, z + h / 2), (ln - 0.012, 0.06, h), 'timber', basis=(ax, ay, az), bevel=0.015, lump=0.004, res=1.5,
                      wonky=0.004, chips=0.015, shade=(k, k, k))
            x += ln
        z += 0.26
        row += 1
    P.absorb(Q, cx, cy, rot)


def carved_post(P, x, y, z0, z1):
    h = z1 - z0
    P.blk((x, y, z0 + h / 2), (0.32, 0.32, h), 'timber', bevel=0.06, lump=0.008, res=0.5, wonky=0.01, chips=0.03)
    for f in (0.22, 0.5, 0.78):
        P.blk((x, y, z0 + h * f), (0.4, 0.4, 0.1), 'timber', bevel=0.03, res=0.5, wonky=0.005)
        P.blk((x, y, z0 + h * f + 0.12), (0.34, 0.34, 0.06), 'hide', bevel=0.02, res=0.5)
    for i, (w, hh) in enumerate(((0.44, 0.14), (0.52, 0.14), (0.62, 0.16))):   # stepped capital
        P.blk((x, y, z1 - 0.3 + i * 0.15), (w, w, hh), 'timber', bevel=0.03, lump=0.004, res=0.5, wonky=0.006)


def frieze(P, x0, x1, y, z, face=-1):
    x = x0 + 0.2
    while x < x1:
        spike(P, (x, y, z), (x, y, z - 0.38), 0.3, 'hide')
        P.blk((x, y, z + 0.06), (0.36, 0.1, 0.08), 'timber', bevel=0.02, res=0.5)
        x += 0.36


def hero():
    P = Piece('SM_Orc_House_Hero')
    W, D, T = 7.0, 8.0, 0.9
    zb, z1, z2 = 1.6, 4.4, 7.0
    dw, dh = 1.2, 2.5

    def base_wall(length, holes, cx, cy, rot):
        Q = Piece('t', seed=int(cx * 3 + cy * 5 + length) + 5)
        Q.stone_wall(-length / 2, length / 2, 0, zb, T, holes=holes)
        P.absorb(Q, cx, cy, rot)
    base_wall(W, [], 0, D / 2 - T / 2, 0)
    base_wall(W, [(-dw / 2, dw / 2, 0, dh)] if False else [], 0, -D / 2 + T / 2, 0)
    base_wall(D - 2 * T, [], -W / 2 + T / 2, 0, 90)
    base_wall(D - 2 * T, [], W / 2 - T / 2, 0, 90)
    # tier one: lap siding with a door (cut by leaving a gap) between carved posts
    zs0 = zb
    for (L, cx, cy, rot) in ((W, 0, D / 2 - 0.2, 0), (D - 0.8, -W / 2 + 0.2, 0, 90), (D - 0.8, W / 2 - 0.2, 0, 90)):
        laps(P, L, zs0, z1, rot, cx, cy)
    # front tier one: siding either side of a door opening
    for sx in (-1, 1):
        Q = Piece('t', seed=sx + 40)
        laps(P, W / 2 - dw / 2 - 0.15, zs0, z1, 0, sx * (W / 4 + dw / 4 + 0.075), -D / 2 + 0.2)
    for (x, y) in ((-W / 2 + 0.2, -D / 2 + 0.2), (W / 2 - 0.2, -D / 2 + 0.2), (-W / 2 + 0.2, D / 2 - 0.2), (W / 2 - 0.2, D / 2 - 0.2),
                   (-dw / 2 - 0.2, -D / 2 + 0.2), (dw / 2 + 0.2, -D / 2 + 0.2)):
        carved_post(P, x, y, zb, z1)
    P.blk((0, -D / 2 + 0.2, dh + 0.12), (dw + 0.7, 0.3, 0.26), 'timber', bevel=0.04, res=0.5, wonky=0.01)       # door lintel
    # the stone base: front wall with a real doorway
    Q = Piece('t', seed=77)
    Q.stone_wall(-W / 2, W / 2, 0, zb, T, holes=[(-dw / 2, dw / 2, 0, zb)])
    P.absorb(Q, 0, -D / 2 + T / 2, 0)
    P.box(-W / 2 + 0.25, -D / 2 + 0.3, zb, W / 2 - 0.25, D / 2 - 0.25, z1, 'timber')   # solid core behind the siding
    P.box(-W / 2 + 0.55, -D / 2 + 0.5, z1, W / 2 - 0.55, D / 2 - 0.5, z2, 'timber')
    # tier two: set back, lap siding, shuttered lattice windows on the front
    inset = 0.25
    for (L, cx, cy, rot) in ((W - 0.6, 0, D / 2 - 0.2 - inset, 0), (D - 1.4, -W / 2 + 0.2 + inset, 0, 90), (D - 1.4, W / 2 - 0.2 - inset, 0, 90)):
        laps(P, L, z1, z2, rot, cx, cy)
    for sx in (-1, 1):
        laps(P, W / 2 - 1.0, z1, z2, 0, sx * (W / 4 + 0.35), -D / 2 + 0.2 + inset)
    for (x, y) in ((-W / 2 + 0.45, -D / 2 + 0.45), (W / 2 - 0.45, -D / 2 + 0.45), (-W / 2 + 0.45, D / 2 - 0.45), (W / 2 - 0.45, D / 2 - 0.45)):
        carved_post(P, x, y, z1, z2)
    # front window: arched frame, lattice, shutters
    wy = -D / 2 + 0.2 + inset - 0.06
    P.blk((0, wy, z1 + 1.5), (1.6, 0.2, 2.0), 'timber', bevel=0.04, res=0.6, wonky=0.006)
    P.blk((0, wy - 0.03, z1 + 1.5), (1.3, 0.12, 1.7), 'iron', bevel=0.02, res=0.8)
    for k in range(-3, 4):
        P.beam((k * 0.18 - 0.0, wy - 0.1, z1 + 0.7), (k * 0.18 + 0.3, wy - 0.1, z1 + 2.2), 0.04, 'timber')
        P.beam((k * 0.18 + 0.3, wy - 0.1, z1 + 0.7), (k * 0.18, wy - 0.1, z1 + 2.2), 0.04, 'timber')
    for sx in (-1, 1):
        P.blk((sx * 1.1, wy - 0.06, z1 + 1.5), (0.6, 0.06, 1.9), 'hide', bevel=0.015, res=0.6, wonky=0.01)
    # eave beams, frieze of red teeth under the roof and under the deck
    P.blk((0, -D / 2 + 0.15, z2 - 0.1), (W + 0.4, 0.3, 0.3), 'timber', bevel=0.05, lump=0.008, res=0.8, wonky=0.01)
    frieze(P, -W / 2, W / 2, -D / 2 + 0.0, z2 - 0.2)
    # the deck and arcade on the front, deck at the top of tier one
    gallery_front(P, W, D, 0.0, dw, z1, depth=1.5)
    frieze(P, -W / 2 + 0.2, W / 2 - 0.2, -D / 2 - 1.6, z1 - 0.1)
    # brackets under the roof eaves along the sides
    for sx in (-1, 1):
        for k in range(5):
            y = -D / 2 + 0.9 + k * 1.6
            P.beam((sx * (W / 2 - 0.4), y, z2 - 0.1), (sx * (W / 2 + 0.7), y, z2 + 0.2), 0.16, 'timber')
            P.beam((sx * (W / 2 - 0.4), y, z2 - 1.0), (sx * (W / 2 + 0.5), y, z2 - 0.05), 0.12, 'timber')
    # main roof: ridge along y, gables front and back (roof_gable builds with the ridge along x, so turn it 90 degrees)
    R = roof_gable(D, W, 'r', oh=0.9, pitch=62)
    P.absorb(R, 0, 0, 90, z2)
    # a small second roof over the front deck, with posts
    for sx in (-1, 1):
        P.beam((sx * 1.7, -D / 2 - 1.2, z1 + 0.1), (sx * 1.7, -D / 2 - 1.2, z1 + 2.6), 0.22, 'timber')
    R2 = roof_gable(3.4, 2.2, 'r2', oh=0.5, pitch=58)
    P.absorb(R2, 0, -D / 2 - 0.7, 90, z1 + 2.7)
    return P


def render(ob_list, out, w=1800, h=1200):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.samples = 48
    scn.cycles.device = 'CPU'
    scn.view_settings.view_transform = 'Standard'
    scn.render.resolution_x, scn.render.resolution_y = w, h
    scn.render.filepath = out
    world = bpy.data.worlds.new('w')
    scn.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.66, 0.82, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = 0.8
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(55), math.radians(15), math.radians(-40))
    bpy.context.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.02))
    g = bpy.context.object
    gm = bpy.data.materials.new('g')
    gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.12, 0.17, 0.08, 1)
    g.data.materials.append(gm)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    bpy.context.collection.objects.link(cam)
    cam.data.lens = 32
    cam.location = (-17, -23, 8.0)
    tgt = Vector((0, -1.5, 6.0))
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scn.camera = cam
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    out = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else sys.argv[1]
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = get_mats()
    ob = hero().build(mats)
    print('faces', len(ob.data.polygons))
    render([ob], os.path.join(out, 'hero.png'))
