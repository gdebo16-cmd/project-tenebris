"""Render finished armor on Umbria's body.

    python3 on_body.py <pieces folder> <out.jpg> <tiers> <poses> <views> <framing> [width,height,samples]

tiers  1,2,3,4       poses  see poses.py       views  letters from VIEWS       framing  a name from FRAMES
env    LOD=0..3      PIECES=Chest,Legs (default: all)
The body is a grey stand-in in dark tight clothes, not Umbria's game look.
"""
import glob, math, os, sys
import numpy as np
from PIL import Image
from lib import D, Matrix, Vector, bpy, camera, link, new_obj, render, reset, set_mat, studio
from fit import B, DOM, bj, bt, bv, bw, ft, fv, norm
from armor import PIECES
from poses import groups, make, skin

VIEWS = {'f': (-.35, -1, .10), 'F': (0, -1, .06), 'b': (.35, 1, .12), 'l': (1, -.35, .1), 'q': (.55, -1, .15), 'h': (.8, -.2, .75)}      # camera direction
FRAMES = {'bust': ((0, -.02, 1.50), .78), 'whole': ((0, -.03, .90), 1.95), 'wide': ((0, -.15, .98), 2.25), 'Helmet': ((0, -.02, 1.67), .46), 'Chest': ((0, -.02, 1.21), .82),
          'Shoulders': ((.17, -.02, 1.42), .36), 'Forearms': ((.36, -.06, 1.18), .52), 'Gloves': ((.46, -.2, 1.0), .32),
          'Legs': ((.10, 0, .55), .78), 'Boots': ((.13, -.08, .10), .36), 'neck': ((0, 0, 1.46), .42), 'hips': ((0, -.15, .62), 1.1)}                                       # look-at point, height in metres

GLOW = 0.35      # stones and runes keep their color; at full strength they wash out to white


def plain(name, color, rough):
    m = D.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    return m


def body_clothes(booted, room=0.006):
    """The body pushed out 6 mm as tight clothes; hands (and feet in boots) pulled in, because gloves and boots replace them."""
    n = np.zeros_like(bv); f = np.cross(bv[bt[:, 1]] - bv[bt[:, 0]], bv[bt[:, 2]] - bv[bt[:, 0]])
    for k in range(3): np.add.at(n, bt[:, k], f)
    small = ('hand', 'foot', 'ball', 'index', 'middle', 'ring', 'pinky', 'thumb', 'wrist', 'ankle')
    inside = np.array([b.startswith(small) or 'toe' in b for b in DOM])
    if booted: inside |= bv[:, 2] < 0.27
    return bv + norm(n) * np.where(inside, -0.004, room)[:, None]


class Part:
    """One finished piece, read from its .blend, that can be put into a pose."""
    def __init__(s, path, lod):
        name = f'SK_{os.path.basename(path)[:-6]}_LOD{lod}'
        with D.libraries.load(path) as (_, to): to.objects = [name]
        s.ob = o = to.objects[0]; link(o); o.parent = None; o.modifiers.clear(); o.matrix_world = Matrix.Identity(4)
        s.J, s.W = groups(o); me = o.data
        for n in me.materials[0].node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value *= GLOW
        v = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', v); s.v = v.reshape(-1, 3) / 100
        n = np.zeros(len(me.loops) * 3); me.corner_normals.foreach_get('vector', n); s.n = n.reshape(-1, 3)
        s.li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', s.li)

    def pose(s, G):
        place(s.ob, skin(s.v, s.J, s.W, G))
        R = np.einsum('vk,vkij->vij', s.W, G[s.J][:, :, :3, :3]); s.ob.data.normals_split_custom_set(norm(np.einsum('lij,lj->li', R[s.li], s.n)).tolist())


def place(ob, points):
    ob.data.vertices.foreach_set('co', points.ravel()); ob.data.update()


def main(root, out, tiers, names, views, frame, w=650, h=1000, samples=16):
    want = os.environ.get('PIECES', ','.join(PIECES)).split(','); lod = os.environ.get('LOD', '0')
    sc = reset(); clothes = body_clothes(any(p.endswith('Boots') for p in want), -0.0005 if any(p.startswith(('Leather', 'Mail', 'Arming')) for p in want) else 0.006)
    body = new_obj('body', clothes, bt.tolist()); set_mat(body, plain('cloth', (.05, .045, .04), .9))
    shown = B['face_mi'] == np.bincount(B['face_mi']).argmax()      # skin only, without the lash cards
    face = new_obj('face', fv, ft[shown].tolist()); set_mat(face, plain('skin', (.35, .27, .23), .6))
    studio(sc, back_y=1.6, span=2.4); sc.render.use_persistent_data = True; bpy.context.view_layer.update()
    lights = [(o, o.matrix_world.copy()) for o in D.objects if o.type == 'LIGHT']; wall = D.objects['Wall']; pics = []
    for T in tiers:
        parts = [Part(glob.glob(f'{root}/{p}_T{T}_*/{p}_T{T}_*.blend')[0], lod) for p in want]
        for nm in names:
            po = make(nm); G = po.solve(); place(body, skin(clothes, bj, bw, G)); place(face, skin(fv, B['face_j'], B['face_w'], G))
            for p in parts: p.pose(G)
            for vw in views:
                d = norm(np.array(VIEWS[vw], float)); at, tall = FRAMES[frame]; at = np.array(at) + po.move * (.5 if frame == 'whole' else 1)
                turn = Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.atan2(d[0], -d[1]), 4, 'Z')      # lights and wall follow the camera
                for o, m in lights: o.matrix_world = turn @ m
                wall.location = Vector(at) - Vector(d) * 1.6; wall.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler()
                camera(sc, at, tall * 4.72, 85, d); c = sc.camera.data; c.sensor_fit = 'VERTICAL'; c.sensor_height = 18
                tmp = f'/tmp/_on_body_{os.getpid()}.jpg'; render(sc, tmp, w, h, samples); pics.append(Image.open(tmp).copy())
        for p in parts: D.objects.remove(p.ob)
    row = Image.new('RGB', (w * len(pics), h))
    for i, p in enumerate(pics): row.paste(p, (w * i, 0))
    row.save(out, quality=92)


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], [int(x) for x in a[2].split(',')], a[3].split(','), a[4], a[5], *([int(x) for x in a[6].split(',')] if len(a) > 6 else []))
