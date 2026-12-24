"""Check every delivered piece: files present, FBX re-imports at the right size with its sockets and UVs, maps not blank."""
import sys, os, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from PIL import Image, ImageStat
ROOT = sys.argv[1]; bad = 0; n = 0
for d in sorted(glob.glob(ROOT + '/*_T?_*')):
    name = os.path.basename(d); n += 1; err = []
    reset()
    bpy.ops.import_scene.fbx(filepath=f'{d}/SM_{name}.fbx')
    m = [o for o in bpy.context.scene.objects if o.type == 'MESH']; e = [o.name for o in bpy.context.scene.objects if o.type == 'EMPTY']
    with D.libraries.load(f'{d}/{name}.blend') as (s, t): t.objects = ['SM_' + name]
    if len(m) != 1: err.append(f'{len(m)} meshes')
    if abs(max(m[0].dimensions) - max(t.objects[0].dimensions)) > 1e-3: err.append('size changed')
    if not any('Grip' in x for x in e): err.append('no grip socket')
    if not m[0].data.uv_layers: err.append('no UVs')
    T = int(name.split('_T')[1][0])
    for k in ['BC', 'N', 'ORM', 'Mask'] + (['E'] if T > 2 or T == 2 and not name.startswith(('Bow', 'Shield')) else []):
        p = f'{d}/T_{name}_{k}.png'
        if not os.path.exists(p): err.append('missing ' + k); continue
        im = Image.open(p).convert('RGB')
        if max(ImageStat.Stat(im).stddev) < 1: err.append('blank ' + k)
    old = os.path.getmtime(f'{d}/T_{name}_ORM.png') < os.path.getmtime(f'{d}/T_{name}_Mask.png')   # the mask is baked first, the ORM last
    if old: err.append('half-baked')
    print(name, tri_count(m[0]), 'tris', '%.2f m' % max(m[0].dimensions), 'OK' if not err else err, flush=True); bad += bool(err)
print('PIECES', n, 'BAD', bad)
