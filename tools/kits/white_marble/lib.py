"""Shared helpers for the white marble kit (TenebrisUE). Built with pip `bpy`, no GUI.

A Piece collects raw geometry (numpy vertices + faces, one material id per face), then `finish()` welds it, recalculates
every normal to point outward, gives every face UVs (world metres, projected on the face's dominant axis), bakes the vertex
colour `Col` and builds the Blender object.

Vertex colour `Col`:  R grime / cavity,  G edge wear (convex),  B ambient occlusion,  A random per part.
Material slots (Unreal swaps by name):  M_WhiteMarble_{Wall,Floor,Column,Trim,Inlay,Gold,Glass,Bronze,Fabric}
"""
import math
import random
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

# key -> (slot name, preview colour, roughness, metal)
MATS = {
    'wall':   ('M_WhiteMarble_Wall',   (0.93, 0.92, 0.89), 0.22, 0.0),
    'floor':  ('M_WhiteMarble_Floor',  (0.94, 0.93, 0.91), 0.07, 0.0),
    'column': ('M_WhiteMarble_Column', (0.95, 0.94, 0.91), 0.16, 0.0),
    'trim':   ('M_WhiteMarble_Trim',   (0.96, 0.95, 0.92), 0.14, 0.0),
    'inlay':  ('M_WhiteMarble_Inlay',  (0.07, 0.075, 0.08), 0.1, 0.0),
    'gold':   ('M_WhiteMarble_Gold',   (1.0, 0.72, 0.28), 0.22, 1.0),
    'glass':  ('M_WhiteMarble_Glass',  (0.7, 0.85, 0.95), 0.03, 0.0),
    'bronze': ('M_WhiteMarble_Bronze', (0.45, 0.28, 0.15), 0.35, 1.0),
    'fabric': ('M_WhiteMarble_Fabric', (0.55, 0.06, 0.07), 0.9, 0.0),
}
MAT_ORDER = list(MATS)
MID = {k: i for i, k in enumerate(MAT_ORDER)}


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


class Piece:
    def __init__(s, name, seed=1):
        s.name = name
        s.rng = random.Random(seed)
        s.nprng = np.random.default_rng(seed)
        s.V = []            # list of (n,3) arrays
        s.part = []         # per vertex chunk random value
        s.F = {}            # k -> list of (m,k) arrays (global indices)
        s.FM = {}           # k -> list of (m,) material ids
        s.n = 0
        s.M = np.eye(3)
        s.t = np.zeros(3)
        s.stack = []
        s.col = []          # collision hulls: list of (n,3) point arrays
        s.obj = None

    # -- placement of what is added next
    def push(s, rot=None, move=(0, 0, 0), rz=0.0):
        s.stack.append((s.M.copy(), s.t.copy()))
        M = np.eye(3) if rot is None else np.array(rot, float)
        if rz:
            c, sn = math.cos(rz), math.sin(rz)
            M = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1]]) @ M
        s.t = s.M @ np.array(move, float) + s.t
        s.M = s.M @ M
        return s

    def pop(s):
        s.M, s.t = s.stack.pop()

    def at(s, move=(0, 0, 0), rz=0.0, mirror_x=False):
        return _At(s, move, rz, mirror_x)

    def tf(s, V):
        return np.asarray(V, float) @ s.M.T + s.t

    # -- raw add
    def add(s, V, F, mat='wall', flip=False):
        V = s.tf(V)
        F = np.asarray(F, int)
        if flip:
            F = F[:, ::-1]
        k = F.shape[1]
        s.F.setdefault(k, []).append(F + s.n)
        s.FM.setdefault(k, []).append(np.full(len(F), MID[mat], int))
        s.V.append(V)
        s.part.append(np.full(len(V), s.rng.random()))
        s.n += len(V)

    def add_polys(s, V, faces, mat='wall'):
        """faces: list of index lists of any length."""
        by = {}
        for f in faces:
            by.setdefault(len(f), []).append(f)
        base = s.n
        V = s.tf(V)
        s.V.append(V)
        s.part.append(np.full(len(V), s.rng.random()))
        for k, fl in by.items():
            s.F.setdefault(k, []).append(np.array(fl, int) + base)
            s.FM.setdefault(k, []).append(np.full(len(fl), MID[mat], int))
        s.n += len(V)

    def add_bm(s, bm, mat='wall'):
        bm.verts.ensure_lookup_table()
        V = np.array([v.co[:] for v in bm.verts], float)
        s.add_polys(V, [[v.index for v in f.verts] for f in bm.faces], mat)

    # -- primitives
    def box(s, x0, y0, z0, x1, y1, z1, mat='wall', bevel=0.0, segs=2):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector(((x1 - x0) * (v.co.x + 0.5) + x0, (y1 - y0) * (v.co.y + 0.5) + y0, (z1 - z0) * (v.co.z + 0.5) + z0))
        if bevel > 0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, affect='EDGES', profile=0.5)
        s.add_bm(bm, mat)
        bm.free()

    def cyl(s, cx, cy, z0, z1, r, mat='wall', seg=24, r1=None, bevel=0.0):
        r1 = r if r1 is None else r1
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r1, depth=z1 - z0)
        for v in bm.verts:
            v.co = Vector((v.co.x + cx, v.co.y + cy, v.co.z + (z0 + z1) / 2))
        if bevel > 0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES')
        s.add_bm(bm, mat)
        bm.free()

    def lathe(s, prof, mat='wall', seg=48, rfn=None, cx=0.0, cy=0.0, cap=True, theta0=0.0, theta1=2 * math.pi, loop=False):
        """Solid of revolution. prof = [(r, z)] bottom to top. rfn(theta, z, r) -> new r (flutes, leaves...). Full turn only gets caps."""
        prof = np.array(prof, float)
        tags = prof[:, 2] if prof.shape[1] > 2 else None
        prof = prof[:, :2]
        full = abs((theta1 - theta0) - 2 * math.pi) < 1e-6
        nt = seg if full else seg + 1
        th = theta0 + (theta1 - theta0) * np.arange(nt) / seg
        Z = np.repeat(prof[:, 1][:, None], nt, 1)
        R = np.repeat(prof[:, 0][:, None], nt, 1)
        T = np.repeat(th[None, :], len(prof), 0)
        if rfn is not None:
            R = rfn(T, Z, R, None if tags is None else np.repeat(tags[:, None], nt, 1))
        V = np.stack([cx + R * np.cos(T), cy + R * np.sin(T), Z], -1).reshape(-1, 3)
        idx = np.arange(len(prof) * nt).reshape(len(prof), nt)
        faces = []
        nj = nt if full else nt - 1
        for i in range(len(prof) if loop else len(prof) - 1):
            j = np.arange(nj)
            j2 = (j + 1) % nt
            i2 = (i + 1) % len(prof)
            faces.append(np.stack([idx[i, j], idx[i, j2], idx[i2, j2], idx[i2, j]], -1))
        F = np.concatenate(faces)
        polys = [list(f) for f in F]
        if cap and full and not loop:
            polys.append(list(idx[0][::-1]))
            polys.append(list(idx[-1]))
        elif cap and loop:
            polys.append(list(idx[:, 0][::-1]))
            polys.append(list(idx[:, nt - 1]))
        elif cap and not loop:
            # close an open arc segment: side walls to the axis
            for jj in (0, nt - 1):
                polys.append([idx[i, jj] for i in range(len(prof))])
        s.add_polys(V, polys, mat)

    def sweep(s, prof, path, mat='wall', closed=False, up=None, a_sign=1.0, scale=None, cap=True, twist=0.0, miter=False):
        """Sweep a closed 2D profile [(a, b)] along a 3D path. a = sideways, b = along `up` (fixed hint) or the transported frame.
        miter=True (needs `up`): sharp corners of a polyline path get a true mitre (the sideways offset is stretched along the bisector)."""
        path = np.array(path, float)
        n = len(path)
        prof = np.array(prof, float)
        np_ = len(prof)
        T = np.gradient(path, axis=0) if not closed else (np.roll(path, -1, 0) - np.roll(path, 1, 0)) / 2
        mf = np.ones(n)
        if miter and up is not None:
            D = (np.roll(path, -1, 0) - path) if closed else np.diff(path, axis=0)
            D /= np.linalg.norm(D, axis=1)[:, None] + 1e-12
            if closed:
                Din, Dout = np.roll(D, 1, 0), D
            else:
                Din = np.concatenate([D[:1], D])
                Dout = np.concatenate([D, D[-1:]])
            T = Din + Dout
            u_ = np.array(up, float)
            si = np.cross(u_, Din)
            si /= np.linalg.norm(si, axis=1)[:, None] + 1e-12
            sv = np.cross(u_, T / (np.linalg.norm(T, axis=1)[:, None] + 1e-12))
            sv /= np.linalg.norm(sv, axis=1)[:, None] + 1e-12
            mf = 1.0 / np.clip((si * sv).sum(1), 0.2, 1.0)
        T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
        frames = []
        if up is not None:
            u = np.array(up, float)
            for t in T:
                side = np.cross(u, t)
                side /= np.linalg.norm(side) + 1e-12
                upv = np.cross(t, side)
                frames.append((side * a_sign, upv))
        else:
            ref = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0, 0])
            side = np.cross(ref, T[0])
            side /= np.linalg.norm(side)
            for t in T:
                side = side - t * (side @ t)
                side /= np.linalg.norm(side) + 1e-12
                upv = np.cross(t, side)
                frames.append((side, upv))
        V = np.zeros((n, np_, 3))
        for i in range(n):
            sd, uv = frames[i]
            sc = 1.0 if scale is None else scale[i]
            ang = twist * i / max(1, n - 1)
            ca, sa = math.cos(ang), math.sin(ang)
            a = prof[:, 0] * ca - prof[:, 1] * sa
            b = prof[:, 0] * sa + prof[:, 1] * ca
            V[i] = path[i] + sd * (a * sc * mf[i])[:, None] + uv * (b * sc)[:, None]
        idx = np.arange(n * np_).reshape(n, np_)
        polys = []
        rng = n if closed else n - 1
        for i in range(rng):
            i2 = (i + 1) % n
            for j in range(np_):
                j2 = (j + 1) % np_
                polys.append([idx[i, j], idx[i2, j], idx[i2, j2], idx[i, j2]])
        if not closed and cap:
            polys.append(list(idx[0][::-1]))
            polys.append(list(idx[-1]))
        s.add_polys(V.reshape(-1, 3), polys, mat)

    def tube(s, path, r, mat='wall', seg=8, scale=None, closed=False):
        ang = 2 * math.pi * np.arange(seg) / seg
        s.sweep([(r * math.cos(a), r * math.sin(a)) for a in ang], path, mat, closed=closed, scale=scale)

    def hull(s, pts):
        """Register a convex collision hull (points, in piece space)."""
        s.col.append(s.tf(np.array(pts, float)))

    def hull_box(s, x0, y0, z0, x1, y1, z1):
        s.hull([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])

    # ------------------------------------------------------------------ finish
    def finish(s, bake=True, ao_rays=8, ao_len=1.6):
        V = np.concatenate(s.V)
        part = np.concatenate(s.part)
        polys, mids = [], []
        for k in s.F:
            polys += [list(map(int, f)) for f in np.concatenate(s.F[k])]
            mids += list(np.concatenate(s.FM[k]))
        bm = bmesh.new()
        bv = [bm.verts.new(Vector(p)) for p in V]
        for i, v in enumerate(bv):
            v.index = i
        bm.verts.index_update()
        bm.verts.ensure_lookup_table()
        # two solids meeting on a shared plane (mitred wall legs) give coincident faces: both are interior, drop both
        Vr = np.round(V * 2e4).astype(np.int64)
        cnt = {}
        keys = []
        for f in polys:
            k = frozenset(tuple(Vr[i]) for i in f)
            keys.append(k)
            cnt[k] = cnt.get(k, 0) + 1
        keep_f = [cnt[k] == 1 for k in keys]
        polys = [f for f, kf in zip(polys, keep_f) if kf]
        mids = [m for m, kf in zip(mids, keep_f) if kf]
        seen = set()
        for f, m in zip(polys, mids):
            try:
                face = bm.faces.new([bv[i] for i in f])
            except ValueError:
                continue
            face.material_index = m
        # weld: a sheet's seam and a primitive's corners share vertices; keep parts apart (distance tiny)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-5)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.verts.index_update()
        bm.verts.ensure_lookup_table()
        for ed in bm.edges:
            if len(ed.link_faces) == 2 and ed.calc_face_angle(0) > math.radians(42):
                ed.smooth = False
        big = [f for f in bm.faces if len(f.verts) > 4]
        if big:
            bmesh.ops.triangulate(bm, faces=big, quad_method='BEAUTY', ngon_method='EAR_CLIP')
        # part value per surviving vertex: take from the original index list by nearest (remove_doubles keeps one of them)
        pv = np.zeros(len(bm.verts))
        # cheap: random value from position hash so each part still varies; exact part ids are not needed after the weld
        Vc = np.array([v.co[:] for v in bm.verts])
        h = np.sin(Vc[:, 0] * 0.37 + Vc[:, 1] * 0.61 + Vc[:, 2] * 0.23) * 43758.5453
        pv = h - np.floor(h)
        # UVs: world metres projected on the dominant axis of each face
        uvl = bm.loops.layers.uv.new('UVMap')
        for f in bm.faces:
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for lp in f.loops:
                c = lp.vert.co
                if ax == 0:
                    lp[uvl].uv = (c.y, c.z)
                elif ax == 1:
                    lp[uvl].uv = (c.x, c.z)
                else:
                    lp[uvl].uv = (c.x, c.y)
        if bake:
            cols = bake_colours(bm, pv, ao_rays, ao_len)
            cl = bm.loops.layers.float_color.new('Col')
            for f in bm.faces:
                for lp in f.loops:
                    lp[cl] = tuple(cols[lp.vert.index])
        me = bpy.data.meshes.new(s.name)
        bm.to_mesh(me)
        s.open_edges = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        s.bad_edges = sum(1 for e in bm.edges if len(e.link_faces) > 2)
        stats = (len(bm.verts), len(bm.faces))
        bm.free()
        for k in MAT_ORDER:
            me.materials.append(get_mat(k))
        for p in me.polygons:
            p.use_smooth = True
        ob = bpy.data.objects.new(s.name, me)
        bpy.context.scene.collection.objects.link(ob)
        s.obj = ob
        s.stats = stats
        return ob

    def collision_objects(s):
        out = []
        pts_list = s.col or []
        for i, pts in enumerate(pts_list):
            bm = bmesh.new()
            for p in pts:
                bm.verts.new(Vector(p))
            bmesh.ops.convex_hull(bm, input=bm.verts[:])
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
            me = bpy.data.meshes.new('UCX_%s_%02d' % (s.name, i))
            bm.to_mesh(me)
            bm.free()
            ob = bpy.data.objects.new('UCX_%s_%02d' % (s.name, i), me)
            bpy.context.scene.collection.objects.link(ob)
            out.append(ob)
        return out


class _At:
    def __init__(s, P, move, rz, mx):
        s.P, s.move, s.rz, s.mx = P, move, rz, mx

    def __enter__(s):
        rot = np.diag([-1, 1, 1]) if s.mx else None
        s.P.push(rot, s.move, s.rz)
        return s.P

    def __exit__(s, *a):
        s.P.pop()


def bake_colours(bm, pv, rays=8, ray_len=1.6):
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    n = len(bm.verts)
    P = np.array([v.co[:] for v in bm.verts])
    N = np.array([v.normal[:] for v in bm.verts])
    e = np.array([[ed.verts[0].index, ed.verts[1].index] for ed in bm.edges])
    nb = np.zeros((n, 3))
    cnt = np.zeros(n)
    np.add.at(nb, e[:, 0], P[e[:, 1]])
    np.add.at(nb, e[:, 1], P[e[:, 0]])
    np.add.at(cnt, e[:, 0], 1)
    np.add.at(cnt, e[:, 1], 1)
    cnt = np.maximum(cnt, 1)
    nb = nb / cnt[:, None]
    L = np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1)
    mean_len = max(float(np.median(L)), 1e-3)
    curv = np.einsum('ij,ij->i', nb - P, N) / mean_len     # >0 concave, <0 convex
    # a vertex on a hard edge: angle between face normals around it
    wear = np.clip(-curv * 1.2, 0, 1)
    # hard convex edges: vertex normal shorter than average of face normals
    cav = np.clip(curv * 1.2, 0, 1)
    # ambient occlusion
    tree = BVHTree.FromBMesh(bm)
    rng = np.random.default_rng(7)
    dirs = []
    for i in range(rays):
        z = (i + 0.5) / rays
        r = math.sqrt(1 - z * z)
        a = i * 2.39996
        dirs.append((r * math.cos(a), r * math.sin(a), z))
    dirs = np.array(dirs)
    ao = np.ones(n)
    step = 1 if n < 250000 else 2
    for i in range(0, n, step):
        nn = Vector(N[i])
        if nn.length < 0.1:
            continue
        t1 = nn.cross(Vector((0, 0, 1)) if abs(nn.z) < 0.9 else Vector((1, 0, 0))).normalized()
        t2 = nn.cross(t1)
        o = Vector(P[i]) + nn * 0.004
        hit = 0.0
        for d in dirs:
            dv = (t1 * d[0] + t2 * d[1] + nn * d[2]).normalized()
            loc = tree.ray_cast(o, dv, ray_len)[0]
            if loc is not None:
                hit += 1.0 - (loc - o).length / ray_len * 0.5
        ao[i] = 1.0 - 0.9 * hit / rays
        if step == 2 and i + 1 < n:
            ao[i + 1] = ao[i]
    # grime: cavities, pooled low down, and under overhangs (low AO facing down)
    down = np.clip(-N[:, 2], 0, 1)
    height = np.clip(1.0 - P[:, 2] / 1.2, 0, 1) * 0.35
    grime = np.clip(cav * 0.8 + (1 - ao) * 0.55 + down * 0.25 * (1 - ao) + height, 0, 1)
    out = np.stack([grime, wear, ao, pv], -1)
    return out


_mat_cache = {}


def get_mat(key):
    if key in _mat_cache and _mat_cache[key].name in bpy.data.materials:
        return _mat_cache[key]
    name, col, rough, metal = MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    colin = bsdf.inputs['Base Color']
    attr = nt.nodes.new('ShaderNodeVertexColor')
    attr.layer_name = 'Col'
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(attr.outputs[0], sep.inputs[0])
    texco = nt.nodes.new('ShaderNodeTexCoord')
    if key in ('wall', 'floor', 'column', 'trim'):
        # stand-in marble: soft veins from warped noise, a little warm tint, grime from the baked colour
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (0.7, 0.7, 0.7)
        nt.links.new(texco.outputs['Object'], mp.inputs[0])
        warp = nt.nodes.new('ShaderNodeTexNoise')
        warp.inputs['Scale'].default_value = 0.9
        warp.inputs['Detail'].default_value = 5
        warp.noise_dimensions = '3D'
        nt.links.new(mp.outputs[0], warp.inputs[0])
        vm = nt.nodes.new('ShaderNodeVectorMath')
        vm.operation = 'ADD'
        nt.links.new(mp.outputs[0], vm.inputs[0])
        sc = nt.nodes.new('ShaderNodeVectorMath')
        sc.operation = 'SCALE'
        sc.inputs['Scale'].default_value = 1.4
        nt.links.new(warp.outputs['Color'], sc.inputs[0])
        nt.links.new(sc.outputs[0], vm.inputs[1])
        veins = nt.nodes.new('ShaderNodeTexNoise')
        veins.inputs['Scale'].default_value = 1.7
        veins.inputs['Detail'].default_value = 10
        veins.inputs['Roughness'].default_value = 0.62
        nt.links.new(vm.outputs[0], veins.inputs[0])
        sub = nt.nodes.new('ShaderNodeMath')
        sub.operation = 'SUBTRACT'
        sub.inputs[1].default_value = 0.5
        nt.links.new(veins.outputs['Fac'], sub.inputs[0])
        ab = nt.nodes.new('ShaderNodeMath')
        ab.operation = 'ABSOLUTE'
        nt.links.new(sub.outputs[0], ab.inputs[0])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.74, 0.75, 0.78, 1)
        ramp.color_ramp.elements[1].position = 0.028
        ramp.color_ramp.elements[1].color = (*col, 1)
        nt.links.new(ab.outputs[0], ramp.inputs[0])
        cloud = nt.nodes.new('ShaderNodeTexNoise')
        cloud.inputs['Scale'].default_value = 0.6
        cloud.inputs['Detail'].default_value = 3
        nt.links.new(mp.outputs[0], cloud.inputs[0])
        cr = nt.nodes.new('ShaderNodeValToRGB')
        cr.color_ramp.elements[0].position = 0.3
        cr.color_ramp.elements[0].color = (0.93, 0.92, 0.9, 1)
        cr.color_ramp.elements[1].position = 0.7
        cr.color_ramp.elements[1].color = (1.0, 0.995, 0.97, 1)
        nt.links.new(cloud.outputs['Fac'], cr.inputs[0])
        mix0 = nt.nodes.new('ShaderNodeMix')
        mix0.data_type = 'RGBA'
        mix0.blend_type = 'MULTIPLY'
        mix0.inputs[0].default_value = 1.0
        nt.links.new(ramp.outputs[0], mix0.inputs[6])
        nt.links.new(cr.outputs[0], mix0.inputs[7])
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 1.0
        nt.links.new(mix0.outputs[2], mix.inputs[6])
        ao = nt.nodes.new('ShaderNodeMath')
        ao.operation = 'MULTIPLY'
        ao.use_clamp = True
        gr = nt.nodes.new('ShaderNodeMath')
        gr.operation = 'MULTIPLY_ADD'
        gr.inputs[1].default_value = -0.28
        gr.inputs[2].default_value = 1.0
        nt.links.new(sep.outputs[0], gr.inputs[0])
        nt.links.new(gr.outputs[0], ao.inputs[0])
        aomap = nt.nodes.new('ShaderNodeMapRange')
        aomap.inputs['To Min'].default_value = 0.68
        nt.links.new(sep.outputs[2], aomap.inputs[0])
        nt.links.new(aomap.outputs[0], ao.inputs[1])
        g2 = nt.nodes.new('ShaderNodeCombineColor')
        for i in range(3):
            nt.links.new(ao.outputs[0], g2.inputs[i])
        nt.links.new(g2.outputs[0], mix.inputs[7])
        nt.links.new(mix.outputs[2], colin)
        bsdf.inputs['Coat Weight'].default_value = 0.25 if key != 'floor' else 0.6
        bsdf.inputs['Coat Roughness'].default_value = 0.05
        bsdf.inputs['Subsurface Weight'].default_value = 0.12
        bsdf.inputs['Subsurface Radius'].default_value = (0.6, 0.45, 0.35)
        bsdf.inputs['Subsurface Scale'].default_value = 0.05
    else:
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 1.0
        mix.inputs[6].default_value = (*col, 1)
        aomap = nt.nodes.new('ShaderNodeMapRange')
        aomap.inputs['To Min'].default_value = 0.5
        nt.links.new(sep.outputs[2], aomap.inputs[0])
        g2 = nt.nodes.new('ShaderNodeCombineColor')
        for i in range(3):
            nt.links.new(aomap.outputs[0], g2.inputs[i])
        nt.links.new(g2.outputs[0], mix.inputs[7])
        nt.links.new(mix.outputs[2], colin)
        if key == 'glass':
            bsdf.inputs['Transmission Weight'].default_value = 0.9
            bsdf.inputs['Alpha'].default_value = 0.4
    _mat_cache[key] = m
    return m


# ---------------------------------------------------------------- sample lists and sheets
def samples(lo, hi, step, fine=(), points=(), fine_step=0.004, fine_w=0.03):
    """1D sample positions: uniform `step`, uniform `fs` inside each fine region (a, b, fs), dense around each special point."""
    a = [np.arange(lo, hi + 1e-9, step), np.array([lo, hi])]
    for (x0, x1, fs) in fine:
        x0, x1 = max(x0, lo), min(x1, hi)
        if x1 > x0:
            a.append(np.arange(x0, x1 + 1e-9, fs))
    for p in points:
        if lo - fine_w < p < hi + fine_w:
            a.append(np.clip(p + np.array([-0.018, -0.009, -0.004, 0.0, 0.004, 0.009, 0.018]), lo, hi))
    x = np.unique(np.round(np.concatenate(a), 6))
    # drop near-duplicates
    keep = [x[0]]
    for v in x[1:]:
        if v - keep[-1] > 0.0015:
            keep.append(v)
    keep[-1] = hi if keep[-1] != hi else keep[-1]
    return np.array(keep)


def sheet(P, us, vs, pos, back=None, sdf=None, mat='wall', snap_iter=2, wrap=False):
    """A displaced grid surface u by v. pos(U,V) -> (...,3). With `back(U,V)` it becomes a closed solid.
    `sdf(U,V)` <= 0 marks a hole (vertices on its rim are snapped onto the exact outline). wrap=True joins the last column to the
    first (a ring: pass `us` without the repeated end value)."""
    U, V = np.meshgrid(us, vs, indexing='ij')
    nu, nv = U.shape
    nq = nu if wrap else nu - 1
    ia = np.arange(nq)
    ib = (ia + 1) % nu
    def corners(A):
        return A[ia][:, :-1], A[ib][:, :-1], A[ib][:, 1:], A[ia][:, 1:]
    keep = np.ones((nq, nv - 1), bool)
    if sdf is not None:
        d = sdf(U, V)
        inside = d <= 0
        c = corners(inside)
        keep = ~(c[0] & c[1] & c[2] & c[3])
        e = 1e-4
        for _ in range(snap_iter):
            d = sdf(U, V)
            gx = (sdf(U + e, V) - sdf(U - e, V)) / (2 * e)
            gy = (sdf(U, V + e) - sdf(U, V - e)) / (2 * e)
            gl = np.sqrt(gx * gx + gy * gy) + 1e-12
            # move a vertex onto the outline only when it is close (a soft mask has tiny gradients far from its edge)
            sp = 2.5 * max(float(np.median(np.diff(us))), float(np.median(np.diff(vs))))
            m = (d < 0) & (gl > 1e-6) & (-d / gl < sp)
            U = np.where(m, U - gx / gl * d / gl, U)
            V = np.where(m, V - gy / gl * d / gl, V)
    ii, jj = np.nonzero(keep)
    used = np.zeros((nu, nv), bool)
    for ci, dj in ((ia, 0), (ib, 0), (ib, 1), (ia, 1)):
        used[ci[ii], jj + dj] = True
    newid = -np.ones((nu, nv), int)
    newid[used] = np.arange(used.sum())
    front = pos(U[used], V[used]).reshape(-1, 3)
    quads = np.stack([newid[ia[ii], jj], newid[ib[ii], jj], newid[ib[ii], jj + 1], newid[ia[ii], jj + 1]], -1)
    nf = len(front)
    verts = [front]
    polys = [q for q in quads]
    if back is not None:
        bk = back(U[used], V[used]).reshape(-1, 3)
        verts.append(bk)
        polys += [q[::-1] + nf for q in quads]
        cnt = {}
        for q in quads:
            for a, b in ((q[0], q[1]), (q[1], q[2]), (q[2], q[3]), (q[3], q[0])):
                key = (a, b) if a < b else (b, a)
                cnt.setdefault(key, []).append((a, b))
        for key, lst in cnt.items():
            if len(lst) == 1:
                a, b = lst[0]
                polys.append(np.array([a, b, b + nf, a + nf]))
    P.add_polys(np.concatenate(verts), [list(map(int, q)) for q in polys], mat)
    return P
