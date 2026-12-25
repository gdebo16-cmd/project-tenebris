"""Compare finished armor FBX files with Umbria's own body FBX.

    python3 verify.py <Umbria_Body.fbx> <piece folder>...

Checks: same bones, same parents, same rest positions, no node transforms, LodGroup with four levels, textures present.
"""
import glob, os, sys
import bpy  # noqa: F401  (makes io_scene_fbx importable)
import numpy as np
from io_scene_fbx import parse_fbx


def props(node):
    return next((e.elems for e in node.elems if e.id == b'Properties70'), [])


def read(path):
    root, _ = parse_fbx.parse(path); top = {e.id: e for e in root.elems}
    nodes = {o.props[0]: o for o in top[b'Objects'].elems if o.id == b'Model'}
    name = lambda i: nodes[i].props[1].split(b'\0')[0].decode() if i in nodes else '-'
    parent = {c.props[1]: c.props[2] for c in top[b'Connections'].elems if c.props[0] == b'OO' and c.props[1] in nodes and c.props[2] in nodes}
    bones, moved = {}, []
    for i, o in nodes.items():
        lcl = {p.props[0]: np.array(p.props[4:], float) for p in props(o) if p.props[0].startswith(b'Lcl')}
        if o.props[2] in (b'LimbNode', b'Root'): bones[name(i)] = (name(parent.get(i)), lcl.get(b'Lcl Translation', np.zeros(3)))
        elif lcl: moved.append(name(i))
    axes = [p.props[4] for p in props(top[b'GlobalSettings']) if p.props[0] in (b'UpAxis', b'UpAxisSign', b'FrontAxis', b'FrontAxisSign', b'CoordAxis', b'CoordAxisSign', b'UnitScaleFactor')]
    lod = any(o.id == b'NodeAttribute' and b'LodGroup' in o.props[2] for o in top[b'Objects'].elems)
    meshes = sorted(name(i) for i, o in nodes.items() if o.props[2] == b'Mesh')
    return bones, axes, lod, meshes, moved


if __name__ == '__main__':
    ref, axes, *_ = read(sys.argv[1]); bad = 0
    for folder in sys.argv[2:]:
        n = os.path.basename(folder.rstrip('/')); b, ax, lod, meshes, moved = read(f'{folder}/SK_{n}.fbx'); err = []
        if set(b) != set(ref): err.append(f'bones differ: {sorted(set(b) ^ set(ref))[:5]}')
        err += [f'parent of {k}' for k in b if k in ref and k != 'root' and b[k][0] != ref[k][0]][:3]
        far = max(np.abs(b[k][1] - ref[k][1]).max() for k in b if k in ref)
        if far > 0.01: err.append(f'bone moved {far:.3f} cm')
        if ax != axes: err.append(f'axes {ax} not {axes}')
        if not lod or len(meshes) != 4: err.append(f'levels of detail: {meshes}')
        if moved: err.append(f'node transforms on {moved}')
        want = ['BC', 'N', 'ORM', 'Mask'] + (['E'] if '_T1_' not in n and not n.startswith(('Leather', 'Mail', 'Arming')) else [])
        err += [f'missing T_{n}_{t}.png' for t in want if not os.path.exists(f'{folder}/T_{n}_{t}.png')]
        print('OK  ' if not err else 'FAIL', n, err or f'{len(b)} bones'); bad += bool(err)
    sys.exit(bad)
