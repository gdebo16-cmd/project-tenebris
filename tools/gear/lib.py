"""Shared helpers for the Tenebris gear set (Blender 5.3, run with `python3 piece.py`).

Everything is in metres. A weapon stands along +Z with its grip centre at the
origin; a shield faces -Y (front) with its centre at the origin.
"""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix

D = bpy.data
SMOOTH = True
BEND = None      # a function that moves points; applied after the bake, when a straight piece is laid along a curve
LIVE = None      # a part that keeps its own material instead of being baked


# ----------------------------------------------------------------- scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THREADS', 4))
    return sc


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def new_obj(name, verts, faces, smooth=True):
    me = D.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob = D.objects.new(name, me)
    return link(ob)


def fix_normals(ob, merge=0.0):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    if merge > 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=merge * 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()
    ob.data.update()
    return ob


def set_attr(ob, name, values):
    a = ob.data.attributes.new(name, 'FLOAT', 'POINT')
    a.data.foreach_set('value', list(values))


# ----------------------------------------------------------------- grids
def grid_obj(name, P, close_u=True, cap0=None, cap1=None, sharp_cols=(), sharp_rows=(),
             attrs=None):
    """P[row][col] -> (x,y,z). Rows run along the piece, cols go round it.
    cap0/cap1: None, 'fan' (close the end ring with a fan to its centre)."""
    nv, nu = len(P), len(P[0])
    verts = [p for row in P for p in row]
    faces = []
    cu = nu if close_u else nu - 1
    for j in range(nv - 1):
        for i in range(cu):
            a = j * nu + i; b = j * nu + (i + 1) % nu
            faces.append((a, b, b + nu, a + nu))
    extra = {}
    for which, row in (('cap0', 0), ('cap1', nv - 1)):
        cap = cap0 if which == 'cap0' else cap1
        if cap == 'fan':
            c = np.mean(np.array(P[row], dtype=float), axis=0)
            ci = len(verts); verts.append(tuple(c)); extra[ci] = row
            for i in range(cu):
                a = row * nu + i; b = row * nu + (i + 1) % nu
                faces.append((a, b, ci) if row else (b, a, ci))
    ob = new_obj(name, verts, faces)
    me = ob.data
    if sharp_cols or sharp_rows:
        sc = set(c % nu for c in sharp_cols); sr = set(r % nv for r in sharp_rows)
        bm = bmesh.new(); bm.from_mesh(me)
        for e in bm.edges:
            a, b = e.verts[0].index, e.verts[1].index
            if a >= nv * nu or b >= nv * nu:
                continue
            ja, ia, jb, ib = a // nu, a % nu, b // nu, b % nu
            if ia == ib and ia in sc: e.smooth = False
            if ja == jb and ja in sr: e.smooth = False
        bm.to_mesh(me); bm.free()
    if attrs:
        for k, A in attrs.items():
            vals = [x for row in A for x in row]
            for ci, row in extra.items():
                vals.append(float(np.mean(A[row])))
            set_attr(ob, k, vals)
    fix_normals(ob, merge=1e-6)
    return ob


def fillet(pts, r, n=4):
    """Round the inner corners of a 2D polyline [(a,b),...] with radius r."""
    out = [pts[0]]
    for k in range(1, len(pts) - 1):
        p0, p1, p2 = (np.array(pts[k - 1], float), np.array(pts[k], float), np.array(pts[k + 1], float))
        d0, d1 = p0 - p1, p2 - p1
        l0, l1 = np.linalg.norm(d0), np.linalg.norm(d1)
        if l0 < 1e-9 or l1 < 1e-9:
            out.append(tuple(p1)); continue
        rr = min(r, l0 * 0.45, l1 * 0.45)
        a, b = p1 + d0 / l0 * rr, p1 + d1 / l1 * rr
        for i in range(n + 1):
            t = i / n
            q = (1 - t) ** 2 * a + 2 * t * (1 - t) * p1 + t * t * b
            out.append(tuple(q))
    out.append(pts[-1])
    return out


def lathe(name, prof, segs=48, sharp_rows=(), squash=(1, 1), attrs=None, sharp_cols=()):
    """Revolve [(r,z),...] round Z. Ends with r==0 are closed."""
    P = []
    for r, z in prof:
        P.append([(r * math.cos(2 * math.pi * i / segs) * squash[0],
                   r * math.sin(2 * math.pi * i / segs) * squash[1], z) for i in range(segs)])
    return grid_obj(name, P, True, 'fan' if prof[0][0] > 1e-7 else None,
                    'fan' if prof[-1][0] > 1e-7 else None, sharp_rows=sharp_rows, attrs=attrs, sharp_cols=sharp_cols)


def ring(center, N, B, w, h, n=16, power=2.0, rot=0.0):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n + rot
        c, s = math.cos(a), math.sin(a)
        e = 2.0 / power
        x = math.copysign(abs(c) ** e, c) * w
        y = math.copysign(abs(s) ** e, s) * h
        pts.append(tuple(center + N * x + B * y))
    return pts


def sweep(name, path, wfn, hfn, n=16, power=2.0, up=(0, 1, 0), closed=False, round_ends=0.0,
          sharp_cols=(), rot=0.0, twist=None):
    """Sweep a (super)elliptic section along a 3D path.
    wfn/hfn(t) give half sizes along the section's N and B axes, t in 0..1.
    round_ends: length of a rounded nose added at both ends (0 = flat cap)."""
    path = [Vector(p) for p in path]
    m = len(path)
    L = [0.0]
    for k in range(1, m):
        L.append(L[-1] + (path[k] - path[k - 1]).length)
    tot = L[-1] or 1.0
    P = []
    Bp = None
    frames = []
    for k in range(m):
        if closed:
            T = (path[(k + 1) % m] - path[k - 1]).normalized()
        else:
            T = (path[min(k + 1, m - 1)] - path[max(k - 1, 0)]).normalized()
        if Bp is None:
            Bv = T.cross(Vector(up))
            if Bv.length < 1e-6: Bv = T.cross(Vector((1, 0, 0)))
            Bv.normalize()
        else:
            Bv = (Bp - T * Bp.dot(T)).normalized()
        Nv = Bv.cross(T).normalized()
        Bp = Bv
        frames.append((T, Nv, Bv))
    for k in range(m):
        T, Nv, Bv = frames[k]
        t = L[k] / tot
        r = rot + (twist(t) if twist else 0.0)
        P.append(ring(path[k], Nv, Bv, wfn(t), hfn(t), n, power, r))
    if closed:
        P.append(P[0])
        return grid_obj(name, P, True, None, None, sharp_cols=sharp_cols)
    if round_ends > 0:
        k0 = 4
        for end in (0, 1):
            T, Nv, Bv = frames[0 if end == 0 else -1]
            c = path[0 if end == 0 else -1]
            t = 0.0 if end == 0 else 1.0
            sgn = -1 if end == 0 else 1
            rows = []
            for q in range(1, k0 + 1):
                a = (q / k0) * math.pi / 2
                s = max(math.cos(a), 0.03)
                rows.append(ring(c + T * (sgn * round_ends * math.sin(a)), Nv, Bv,
                                 wfn(t) * s, hfn(t) * s, n, power,
                                 rot + (twist(t) if twist else 0.0)))
            if end == 0: P = rows[::-1] + P
            else: P = P + rows
    return grid_obj(name, P, True, 'fan', 'fan', sharp_cols=sharp_cols)


def plate(name, fn, nu=40, nv=24, merge=2e-5, attrs_fn=None):
    """A two sided plate. fn(u,v) -> (centre point (x,y,z), unit normal, half thickness)."""
    us = [0.5 - 0.5 * math.cos(math.pi * i / nu) for i in range(nu + 1)]
    vs = [0.5 - 0.5 * math.cos(math.pi * j / nv) for j in range(nv + 1)]
    verts, faces, av = [], [], []
    def idx(side, i, j): return side * (nu + 1) * (nv + 1) + j * (nu + 1) + i
    for side in (0, 1):
        for j in range(nv + 1):
            for i in range(nu + 1):
                c, nrm, th = fn(us[i], vs[j])
                c = Vector(c); nrm = Vector(nrm)
                verts.append(tuple(c + nrm * (th if side == 0 else -th)))
                if attrs_fn: av.append(attrs_fn(us[i], vs[j]))
    for side in (0, 1):
        for j in range(nv):
            for i in range(nu):
                a, b, c, d = idx(side, i, j), idx(side, i + 1, j), idx(side, i + 1, j + 1), idx(side, i, j + 1)
                faces.append((a, b, c, d) if side == 0 else (d, c, b, a))
    for i in range(nu):
        faces.append((idx(0, i, 0), idx(1, i, 0), idx(1, i + 1, 0), idx(0, i + 1, 0)))
        faces.append((idx(0, i + 1, nv), idx(1, i + 1, nv), idx(1, i, nv), idx(0, i, nv)))
    for j in range(nv):
        faces.append((idx(0, 0, j + 1), idx(1, 0, j + 1), idx(1, 0, j), idx(0, 0, j)))
        faces.append((idx(0, nu, j), idx(1, nu, j), idx(1, nu, j + 1), idx(0, nu, j + 1)))
    ob = new_obj(name, verts, faces)
    if attrs_fn:
        for k in av[0].keys():
            set_attr(ob, k, [a[k] for a in av])
    fix_normals(ob, merge=merge)
    return ob


def rivets(name, places, r=0.004, h=0.0022, segs=12):
    """Domed rivet heads. places: list of (position, outward normal)."""
    verts, faces = [], []
    prof = [(r * math.cos(a), h * math.sin(a)) for a in np.linspace(0, math.pi / 2 * 0.96, 5)]
    prof = [(r * 1.0, -h * 0.6)] + prof
    for pos, nrm in places:
        nrm = Vector(nrm).normalized(); pos = Vector(pos)
        t = nrm.cross(Vector((0, 0, 1)))
        if t.length < 1e-4: t = nrm.cross(Vector((1, 0, 0)))
        t.normalize(); b = nrm.cross(t)
        base = len(verts)
        for rr, zz in prof:
            for i in range(segs):
                a = 2 * math.pi * i / segs
                verts.append(tuple(pos + t * (rr * math.cos(a)) + b * (rr * math.sin(a)) + nrm * zz))
        verts.append(tuple(pos + nrm * h))
        top = len(verts) - 1
        for j in range(len(prof) - 1):
            for i in range(segs):
                a = base + j * segs + i; c = base + j * segs + (i + 1) % segs
                faces.append((a, c, c + segs, a + segs))
        j = len(prof) - 1
        for i in range(segs):
            faces.append((base + j * segs + i, base + j * segs + (i + 1) % segs, top))
    ob = new_obj(name, verts, faces)
    fix_normals(ob)
    return ob


def bevel_mod(ob, width=0.001, segs=3, angle=35):
    m = ob.modifiers.new('bev', 'BEVEL')
    m.width = width; m.segments = segs; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(angle)
    m.harden_normals = False
    apply_mods(ob)
    return ob


def subsurf(ob, levels=1):
    m = ob.modifiers.new('ss', 'SUBSURF'); m.levels = levels; m.render_levels = levels
    apply_mods(ob)
    return ob


def apply_mods(ob):
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.scene.objects: o.select_set(o is ob)
    for m in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)


def xform(ob, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    M = Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') \
        @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Diagonal((*scale, 1))
    ob.data.transform(M)
    if M.determinant() < 0:
        ob.data.flip_normals()
    ob.data.update()
    return ob


def dup(ob, name=None):
    o = ob.copy(); o.data = ob.data.copy(); link(o)
    if name: o.name = name
    return o


def set_mat(ob, mat):
    ob.data.materials.clear(); ob.data.materials.append(mat)
    return ob


def join(obs, name):
    for o in bpy.context.scene.objects: o.select_set(False)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name; ob.data.name = name
    return ob


def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


# ----------------------------------------------------------------- uv + bake
def unwrap(ob, low_mats=(), low_scale=0.5, angle=66, margin=0.004):
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.scene.objects: o.select_set(o is ob)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.quads_convert_to_tris(quad_method='BEAUTY', ngon_method='BEAUTY')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin,
                             area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    if low_mats:
        me = ob.data
        idx = {i for i, m in enumerate(me.materials) if m and m.name in low_mats}
        uv = me.uv_layers.active.data
        for p in me.polygons:
            if p.material_index in idx:
                for li in p.loop_indices:
                    uv[li].uv = uv[li].uv * low_scale
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, margin=margin, scale=True)
        bpy.ops.object.mode_set(mode='OBJECT')


def _emit_swap(mats, key):
    """Send one channel of every material to an emission shader. Returns an undo list."""
    undo = []
    for m in mats:
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        em = nt.nodes.new('ShaderNodeEmission')
        if key == 'MASK':
            src = next((n for n in nt.nodes if n.label == 'BAKE_MASK'), None)
            if src: nt.links.new(src.outputs[0], em.inputs[0])
            else: em.inputs[0].default_value = (0, 0, 0, 1)
        else:
            inp = bsdf.inputs[key]
            if inp.is_linked:
                nt.links.new(inp.links[0].from_socket, em.inputs[0])
            else:
                v = inp.default_value
                em.inputs[0].default_value = tuple(v) if hasattr(v, '__len__') else (v, v, v, 1)
        old = out.inputs['Surface'].links[0].from_socket
        nt.links.new(em.outputs[0], out.inputs['Surface'])
        undo.append((nt, out, old, em))
    return undo


def _emit_undo(undo):
    for nt, out, old, em in undo:
        nt.links.new(old, out.inputs['Surface'])
        nt.nodes.remove(em)


def bake(ob, name, outdir, res=2048, samples=24):
    """Bake the procedural materials of `ob` to BC, N (DirectX), ORM and Mask PNGs."""
    from PIL import Image
    os.makedirs(outdir, exist_ok=True)
    sc = bpy.context.scene
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.render.bake.margin = 12
    sc.render.bake.use_clear = True
    sc.render.bake.use_selected_to_active = False
    bpy.context.view_layer.objects.active = ob
    for o in sc.objects: o.select_set(o is ob)
    mats = [m for m in ob.data.materials if m]
    tnodes = []
    for m in mats:
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.label = 'BAKE_TARGET'
        m.node_tree.nodes.active = n; tnodes.append(n)
    paths = {}

    def run(key, btype, srgb=False, emit_key=None, s=None):
        img = D.images.new(f'{name}_{key}', res, res, alpha=False)
        img.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
        for n in tnodes: n.image = img
        sc.cycles.samples = s or samples
        undo = _emit_swap(mats, emit_key) if emit_key else []
        if btype == 'NORMAL':
            bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', normal_r='POS_X',
                                normal_g='NEG_Y', normal_b='POS_Z')
        else:
            bpy.ops.object.bake(type=btype)
        _emit_undo(undo)
        p = os.path.join(outdir, f'T_{name}_{key}.png')
        img.filepath_raw = p; img.file_format = 'PNG'; img.save()
        D.images.remove(img)
        paths[key] = p

    # 1) the wear masks need ray tracing: bake them once, then let every material read the baked copy
    run('Mask', 'EMIT', emit_key='MASK', s=5)
    from PIL import ImageFilter
    Image.open(paths['Mask']).convert('RGB').filter(ImageFilter.MedianFilter(3)).save(paths['Mask'])
    mimg = D.images.load(paths['Mask']); mimg.colorspace_settings.name = 'Non-Color'
    for m in mats:
        nt = m.node_tree
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = mimg
        sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t.outputs[0], sp.inputs[0])
        for n in nt.nodes:
            if n.label == 'EDGE_HUB': nt.links.new(sp.outputs[0], n.inputs[0])
            if n.label == 'CAV_HUB': nt.links.new(sp.outputs[1], n.inputs[0])
    run('BC', 'EMIT', srgb=True, emit_key='Base Color', s=2)
    run('N', 'NORMAL', s=4)
    run('R', 'EMIT', emit_key='Roughness', s=2)
    run('M', 'EMIT', emit_key='Metallic', s=2)
    # contact shading: the hollows mask is already ray traced, so reuse it rather than tracing again
    paths['AO'] = os.path.join(outdir, f'T_{name}_AO.png')
    Image.open(paths['Mask']).split()[1].point(lambda v: 255 - int(v * 0.8)).save(paths['AO'])
    glows = False
    for m in mats:
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        if b.inputs['Emission Strength'].default_value > 0 and b.inputs['Emission Color'].is_linked:
            glows = True
        else:
            for l in list(b.inputs['Emission Color'].links): m.node_tree.links.remove(l)
            b.inputs['Emission Color'].default_value = (0, 0, 0, 1)
    if glows:
        run('E', 'EMIT', srgb=True, emit_key='Emission Color', s=2)
    for n, m in zip(tnodes, mats): m.node_tree.nodes.remove(n)
    if 'E' in paths and SMOOTH: smooth_stones(paths)
    ao = Image.open(paths['AO']).convert('L'); r = Image.open(paths['R']).convert('L')
    mt = Image.open(paths['M']).convert('L')
    orm = os.path.join(outdir, f'T_{name}_ORM.png')
    Image.merge('RGB', (ao, r, mt)).save(orm)
    for k in ('AO', 'R', 'M'): os.remove(paths.pop(k))
    paths['ORM'] = orm
    return paths


def smooth_stones(paths):
    """Soften the mottling inside glowing stones; thin rune lines are left sharp. Returns the stone mask."""
    from PIL import Image, ImageFilter
    glow = Image.open(paths['Mask']).split()[2].point(lambda v: 255 if v > 12 else 0)
    zone = glow.filter(ImageFilter.MinFilter(13)).filter(ImageFilter.MaxFilter(13))
    for k in ('E', 'BC'):
        im = Image.open(paths[k]).convert('RGB')
        Image.composite(im.filter(ImageFilter.GaussianBlur(9)), im, zone).save(paths[k])
    return zone


def baked_material(name, paths, glow=5.0):
    """One plain material that reads the baked maps (what Unreal will show)."""
    m = D.materials.new('M_' + name)
    nt = m.node_tree if m.node_tree else None
    if nt is None:
        m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs[0], out.inputs[0])
    def tex(key, srgb):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = D.images.load(paths[key])
        t.image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
        return t
    bc, nm, orm = tex('BC', True), tex('N', False), tex('ORM', False)
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(orm.outputs[0], sep.inputs[0])
    aomix = nt.nodes.new('ShaderNodeMix'); aomix.data_type = 'RGBA'; aomix.blend_type = 'MULTIPLY'
    aomix.inputs[0].default_value = 0.6
    nt.links.new(bc.outputs[0], aomix.inputs[6]); nt.links.new(sep.outputs[0], aomix.inputs[7])
    nt.links.new(aomix.outputs[2], b.inputs['Base Color'])
    nt.links.new(sep.outputs[1], b.inputs['Roughness']); nt.links.new(sep.outputs[2], b.inputs['Metallic'])
    s2 = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(nm.outputs[0], s2.inputs[0])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(s2.outputs[1], inv.inputs[1])
    c2 = nt.nodes.new('ShaderNodeCombineColor')
    nt.links.new(s2.outputs[0], c2.inputs[0]); nt.links.new(inv.outputs[0], c2.inputs[1])
    nt.links.new(s2.outputs[2], c2.inputs[2])
    nmap = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(c2.outputs[0], nmap.inputs['Color'])
    nt.links.new(nmap.outputs[0], b.inputs['Normal'])
    if 'E' in paths:
        e = tex('E', True)
        nt.links.new(e.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = glow
    return m


def add_socket(ob, name, loc, rot=(0, 0, 0)):
    e = D.objects.new('SOCKET_' + name, None); link(e)
    e.empty_display_size = 0.03; e.location = loc; e.rotation_euler = rot; e.parent = ob
    return e


def export_fbx(ob, path):
    for o in bpy.context.scene.objects: o.select_set(o is ob or o.parent is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH', 'EMPTY'},
                             mesh_smooth_type='FACE', use_tspace=False, bake_space_transform=False,
                             add_leaf_bones=False, path_mode='STRIP')


# ----------------------------------------------------------------- studio
def studio(sc, back_y=0.45, span=3.0, flip=False):
    """A plain grey wall and three soft boxes. No mood: it only shows the piece."""
    w = D.worlds.new('W'); sc.world = w
    nt = w.node_tree if w.node_tree else None
    if nt is None:
        w.use_nodes = True; nt = w.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ')
    rp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs[2], rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].position = 0.25; e[0].color = (0.03, 0.03, 0.035, 1)
    e[1].position = 0.75; e[1].color = (0.75, 0.76, 0.8, 1)
    m = rp.color_ramp.elements.new(0.5); m.color = (0.22, 0.22, 0.24, 1)
    nt.links.new(rp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.35
    nt.links.new(bg.outputs[0], out.inputs[0])
    # wall
    bpy.ops.mesh.primitive_plane_add(size=span * 4, location=(0, back_y, 0), rotation=(math.pi / 2, 0, 0))
    wall = bpy.context.object; wall.name = 'Wall'
    wm = D.materials.new('WallMat'); wm.use_nodes = True
    b = next(n for n in wm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (0.105, 0.1, 0.098, 1); b.inputs['Roughness'].default_value = 0.9
    wall.data.materials.append(wm)
    def box(name, loc, size, power, color=(1, 1, 1)):
        l = D.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = size[0]; l.size_y = size[1]
        l.energy = power; l.color = color
        if flip: loc = (-loc[0], -loc[1], loc[2])
        o = D.objects.new(name, l); link(o); o.location = loc
        d = Vector((0, 0, 0)) - Vector(loc)
        o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        return o
    k = span
    box('Key', (-0.9 * k, -1.2 * k, 0.9 * k), (1.2 * k, 1.2 * k), 26 * k * k)
    box('Fill', (1.1 * k, -1.0 * k, 0.1 * k), (1.0 * k, 1.6 * k), 9 * k * k, (0.95, 0.97, 1.0))
    box('Rim', (0.5 * k, -0.2 * k, 1.3 * k), (0.8 * k, 0.5 * k), 16 * k * k, (1.0, 0.96, 0.9))
    return wall


def camera(sc, target, dist, lens=85, direction=(0.0, -1.0, 0.08), roll=0.0):
    cd = D.cameras.new('Cam'); cd.lens = lens; cd.clip_start = 0.01; cd.clip_end = 100
    cam = D.objects.new('Cam', cd); link(cam)
    d = Vector(direction).normalized()
    cam.location = Vector(target) + d * dist
    q = (Vector(target) - cam.location).to_track_quat('-Z', 'Y')
    cam.rotation_euler = q.to_euler()
    if roll:
        cam.rotation_euler.rotate_axis('Z', roll)
    sc.camera = cam
    return cam


def render(sc, path, w=1200, h=1500, samples=48):
    sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception: pass
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def flat(ob):
    ob.data.polygons.foreach_set('use_smooth', [False] * len(ob.data.polygons)); ob.data.update()
    return ob


def bbox(ob):
    co = np.array([v.co[:] for v in ob.data.vertices])
    return co.min(0), co.max(0)


def finish_piece(ob, name, outroot, sockets=None, res=2048, low_mats=(), glow=5.0, samples=12,
                 view=(-0.45, -1.0, 0.12), check=False):
    """Unwrap, bake, swap to the baked material, save .blend + .fbx and a check render."""
    import time
    t0 = time.time()
    out = os.path.join(outroot, name); os.makedirs(out, exist_ok=True)
    sc = bpy.context.scene
    ob.name = 'SM_' + name; ob.data.name = 'SM_' + name
    if os.environ.get('QUICK'):
        lo, hi = bbox(ob)
        c = (lo + hi) / 2; H = max(hi[2] - lo[2], (hi[0] - lo[0]) * 1.3)
        if os.environ.get('CROP'):
            x0, z0, x1, z1 = map(float, os.environ['CROP'].split(','))
            c = np.array([(x0 + x1) / 2, c[1], (z0 + z1) / 2]); H = max(z1 - z0, (x1 - x0) * 1.3)
        v = tuple(float(q) for q in os.environ.get('VIEW', ','.join(map(str, view))).split(','))
        studio(sc, back_y=(hi[1] + 0.3) if v[1] < 0 else 5.0, span=max(H, 0.5))
        camera(sc, c, H * 2.75, 85, v)
        render(sc, os.path.join(outroot, f'q_{name}{os.environ.get("TAG", "")}.jpg'), 720, 900, 24)
        return {}
    unwrap(ob, low_mats=low_mats)
    print(name, 'tris', tri_count(ob), 'unwrap', round(time.time() - t0)); t0 = time.time()
    paths = bake(ob, name, out, res=res, samples=samples)
    print(name, 'bake', round(time.time() - t0)); t0 = time.time()
    old = list(ob.data.materials)
    m = baked_material(name, paths, glow)
    ob.data.materials.clear(); ob.data.materials.append(m)
    ob.data.polygons.foreach_set('material_index', [0] * len(ob.data.polygons))
    for o in old:
        if o.users == 0: D.materials.remove(o)
    for a in list(ob.data.attributes):
        if a.name in ('grind', 'ful', 'fx'): ob.data.attributes.remove(a)
    if LIVE is not None:
        n0 = len(ob.data.polygons); me = LIVE.data
        while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
        uv = me.uv_layers.new(name=ob.data.uv_layers.active.name)
        cen = np.mean([v.co for v in me.vertices], 0)
        for p in me.polygons:            # plain round-the-world UVs, seam at the back
            us = [math.atan2(me.vertices[v].co.x - cen[0], -(me.vertices[v].co.y - cen[1])) / (2 * math.pi) + 0.5 for v in p.vertices]
            if max(us) - min(us) > 0.5: us = [u + 1 if u < 0.5 else u for u in us]
            for li, v, u in zip(p.loop_indices, p.vertices, us):
                d = np.array(me.vertices[v].co) - cen; uv.data[li].uv = (u, math.asin(max(-1, min(1, d[2] / np.linalg.norm(d)))) / math.pi + 0.5)
        ob = join([ob, LIVE], 'SM_' + name); ob.name = 'SM_' + name; ob.data.name = 'SM_' + name
        print(name, 'slots', [m.name for m in ob.data.materials], len(ob.data.polygons) - n0, 'faces with their own material')
    if BEND is not None:
        for v in ob.data.vertices: v.co = BEND(v.co)
        ob.data.update(); sockets = {k: BEND(v) for k, v in (sockets or {}).items()}
    for k, v in (sockets or {}).items():
        add_socket(ob, k, v)
    export_fbx(ob, os.path.join(out, f'SM_{name}.fbx'))
    for i in D.images:      # textures sit beside the .blend, so the folder can be moved anywhere
        if i.filepath:
            f = bpy.path.abspath(i.filepath); g_ = os.path.join(out, os.path.basename(f))
            if os.path.exists(f) and os.path.abspath(f) != os.path.abspath(g_):
                import shutil; shutil.copy(f, g_)
            i.filepath = '//' + os.path.basename(f)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, f'{name}.blend')), relative_remap=False)
    if check:
        lo, hi = bbox(ob)
        c = (lo + hi) / 2; H = max(hi[2] - lo[2], (hi[0] - lo[0]) * 1.3)
        studio(sc, back_y=hi[1] + 0.12 * H + 0.05, span=max(H, 0.5))
        camera(sc, c, H * 2.75, 85, view)
        render(sc, os.path.join(out, f'{name}_check.jpg'), 900, 1125, 40)
        print(name, 'render', round(time.time() - t0))
    return paths
