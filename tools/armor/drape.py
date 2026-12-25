"""Cloth for the leather and mail sets: a base shape is cut from Umbria's own body, given ease and hung on her by Blender's cloth solver.
python3 gsrc/drape.py <name>     writes drape/<name>.npz (points, faces) once; the armor scripts only read those files."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from lib import *
import numpy as np
from armor import *
# The body mesh stops at the collar bones; neck and shoulder tops belong to the head mesh. Join both for cloth.
_k = ((fv[:, 2] < 1.53) & (np.abs(fv[:, 0]) < 0.22))[ft].all(1); _t = ft[_k]; _u = np.unique(_t); _m = -np.ones(len(fv), int); _m[_u] = np.arange(len(_u)) + len(bv)
_fd = np.array(BONES)[B['face_j'][np.arange(len(fv)), B['face_w'].argmax(1)]][_u]
bv = np.vstack([bv, fv[_u]]); bt = np.vstack([bt, _m[_t]]); DOM = np.r_[DOM, np.array(['neck' if not d.startswith(('spine', 'clavicle', 'upperarm')) else d for d in _fd])]
from scipy.spatial import cKDTree
SAME = cKDTree(bv).query(bv, k=1)[1]; _d, _i = cKDTree(bv[:len(B['body_v'])]).query(bv[len(B['body_v']):]); _on = _d < 0.0015; SAME = np.arange(len(bv)); SAME[len(B['body_v']):][_on] = _i[_on]      # points the two meshes share
print('shared', _on.sum())
NY = 0.004          # middle of the neck, front to back
DIR = os.environ.get('DRAPE', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'drape'))


def body_normals():
    n = np.zeros_like(bv); f = np.cross(bv[bt[:, 1]] - bv[bt[:, 0]], bv[bt[:, 2]] - bv[bt[:, 0]])
    for k in range(3): np.add.at(n, bt[:, k], f)
    g = SAME; q = np.zeros_like(n); np.add.at(q, g, n); return norm(q[g])


def get(ob):
    v = np.zeros(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)


def outward(ob):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data)
    if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    print('volume', round(abs(bm.calc_volume()), 4)); bm.to_mesh(ob.data); bm.free()


def base(keep, off, cuts, voxel=0.009, smooth=6, add=None, hole=None):
    """The body region where keep(vertices) is true, moved out by off (number or per vertex), closed, remeshed evenly, then cut open again.
    cuts: list of (point, direction): everything beyond is removed."""
    n = body_normals(); ok = keep[bt].all(1); t = bt[ok]; used = np.unique(t); mp = -np.ones(len(bv), int); mp[used] = np.arange(len(used))
    P = bv[used] + n[used] * (off if np.isscalar(off) else off[used][:, None]); ob = new_obj('base', P, mp[t].tolist())
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005); close_holes(bm); bm.to_mesh(ob.data); bm.free()
    fix_normals(ob); outward(ob)
    if add is not None: q = new_obj('add', *add); fix_normals(q); outward(q); ob = join([ob, q], 'base')
    m = ob.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel; m = ob.modifiers.new('s', 'SMOOTH'); m.factor = 0.5; m.iterations = smooth; apply_mods(ob)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    for p, d in cuts:
        sx = np.sign(p[0]); ok = (lambda v: v.co.x * sx > 0.24) if sx else (lambda v: True)        # the sleeve cuts must not reach the skirt
        F_ = [f for f in bm.faces if all(ok(v) for v in f.verts)]; g = list({v for f in F_ for v in f.verts}) + list({e for f in F_ for e in f.edges}) + F_
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=p, plane_no=d, clear_outer=True, dist=1e-5)
    if hole: bmesh.ops.delete(bm, geom=[v for v in bm.verts if hole(v.co)], context='VERTS')
    parts = []; seen = set()          # keep the biggest connected piece
    for v in bm.verts:
        if v in seen: continue
        st = [v]; c = []; seen.add(v)
        while st:
            a = st.pop(); c.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen: seen.add(b); st.append(b)
        parts.append(c)
    big = max(parts, key=len); print('parts', [(len(c), round(min(v.co.z for v in c), 3), round(max(v.co.z for v in c), 3)) for c in parts])
    for c in parts:
        if c is not big: bmesh.ops.delete(bm, geom=c, context='VERTS')
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0015); bm.to_mesh(ob.data); bm.free(); ob.data.update()
    return ob


def hang(ob, pin, ease=0.06, frames=45, bend=0.4, tension=18, mass=0.25, thick=0.006, gravity=1.0, extra=None):
    """Let it fall on the body. pin: weight per vertex (1 = held). ease: how much bigger the cloth is cut."""
    sc = bpy.context.scene; ob.data.shade_smooth() if hasattr(ob.data, 'shade_smooth') else None
    n = body_normals(); hands = np.array([d.startswith(('index', 'middle', 'ring', 'pinky', 'thumb')) for d in DOM]); ok = ~hands[bt].any(1)
    col = new_obj('col', bv, bt[ok].tolist()); m = col.modifiers.new('c', 'COLLISION'); col.collision.thickness_outer = 0.004; col.collision.cloth_friction = 12
    cols = [col]
    if extra is not None: e = new_obj('col2', *extra); e.modifiers.new('c', 'COLLISION'); e.collision.thickness_outer = 0.003; cols.append(e)
    g = ob.vertex_groups.new(name='pin'); pin = np.asarray(pin, float)
    for i in np.nonzero(pin > 0)[0]: g.add([int(i)], float(pin[i]), 'REPLACE')
    c = ob.modifiers.new('cl', 'CLOTH'); s = c.settings; s.quality = 7; s.mass = mass; s.tension_stiffness = tension; s.compression_stiffness = tension; s.shear_stiffness = tension * 0.4; s.bending_stiffness = bend
    s.vertex_group_mass = 'pin'; s.shrink_min = -ease; s.shrink_max = -ease; s.air_damping = 2.0; s.effector_weights.gravity = gravity; c.collision_settings.distance_min = thick; c.collision_settings.collision_quality = 3
    s.tension_damping = s.compression_damping = 8; c.collision_settings.use_self_collision = False
    c.point_cache.frame_start = 1; c.point_cache.frame_end = frames; sc.frame_start = 1; sc.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); v = np.zeros(len(ev.data.vertices) * 3); ev.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3).copy()
    ob.modifiers.clear(); ob.vertex_groups.clear(); ob.data.vertices.foreach_set('co', v.ravel()); ob.data.update()
    for c in cols: D.objects.remove(c)
    return ob


def save(ob, name):
    os.makedirs(DIR, exist_ok=True); P = get(ob); f = [tuple(p.vertices) for p in ob.data.polygons]; f = [q if len(q) < 5 else q for q in f]
    ob.data.calc_loop_triangles(); np.savez_compressed(f'{DIR}/{name}.npz', P=P, F=np.array([list(q) + [-1] * (6 - len(q)) for q in f if len(q) <= 6]))
    print('DRAPED', name, len(P), len(f), P.min(0).round(3), P.max(0).round(3))


def trousers(name, ease, off, end=0.115, **k):
    leg = np.array([d.startswith(('thigh', 'calf', 'pelvis', 'spine_01', 'spine_02', 'foot', 'ankle')) for d in DOM]) & (bv[:, 2] < 1.06) & (bv[:, 2] > 0.075)
    ob = base(leg, off, [((0, 0, 1.030), (0, 0, 1)), ((0, 0, end), (0, 0, -1))]); P = get(ob)
    pin = np.clip((P[:, 2] - 1.000) / 0.02, 0, 1) + 0.9 * (P[:, 2] < end + 0.012); hang(ob, np.clip(pin, 0, 1), ease=ease, **k); save(ob, name)


def skirt(hem, off, flare, top=1.02, n=96):
    """A closed bell from the waist to the hem round both legs, as points and faces, to be merged with the body shape."""
    S = shell('torso'); z = np.arange(hem - 0.03, top, 0.02); a = np.linspace(-180, 180, n, endpoint=False); G = np.stack([S.at(a, np.full(n, max(q, 0.70)), off + 0.004 + flare * np.clip((0.95 - q) / 0.3, 0, 2) - 0.035 * np.clip((q - 0.955) / 0.05, 0, 1)) * (1, 1, 0) + (0, 0, q) for q in z])
    i = np.arange(len(z) * n).reshape(len(z), n); j = np.roll(i, -1, 1); f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4).tolist() + [i[0].tolist()[::-1], i[-1].tolist()]
    return G.reshape(-1, 3), f


def shirt(name, ease, off, hem=0.86, sleeve=0.215, flare=None, neck=0.074, cuffpin=0.95, split=None, **k):
    """Body and sleeves, open at the neck. sleeve: length below the elbow (negative: ends above it). flare: also a skirt down to the hem."""
    lo = max(hem - 0.05, 0.84 if flare is not None else 0)
    keepb = np.array([d.startswith(('spine', 'pelvis', 'clavicle', 'upperarm', 'lowerarm', 'neck', 'thigh')) for d in DOM]) & (bv[:, 2] > lo)
    a, h, u = HEAD['lowerarm_l'], HEAD['hand_l'], HEAD['upperarm_l']; d = norm(h - a) if sleeve > 0 else norm(a - u); mir = np.array([-1, 1, 1]); w = a + d * sleeve
    ny = NY; ring = lambda p: p.z > 1.42 and p.x ** 2 + ((p.y - ny) * 0.92) ** 2 < neck ** 2
    ob = base(keepb, off, [((0, 0, hem), (0, 0, -1)), (w, d), (w * mir, d * mir)], hole=ring, add=skirt(hem, off, flare) if flare is not None else None); P = get(ob)
    cuff = np.maximum((P - w) @ d, (P - w * mir) @ (d * mir)); cuff[np.abs(P[:, 0]) < 0.24] = -1
    r = np.hypot(P[:, 0], (P[:, 1] - ny) * 0.92); pin = np.maximum((r < neck + 0.012) * (P[:, 2] > 1.42) * 1.0, (cuff > -0.014) * cuffpin); hang(ob, pin, ease=ease, **k); save(ob, name)


def vest(name, off, hem=0.94, flare=None, neck=0.080, smooth=14, armhole=0.156):
    """A stiff sleeveless body in leather: one smooth form over the chest, not draped."""
    S = shell('torso'); keepb = np.array([d.startswith(('spine', 'clavicle', 'upperarm', 'pelvis', 'neck')) for d in DOM]) & (bv[:, 2] > max(hem - 0.03, 0.90)) & (np.abs(bv[:, 0]) < 0.24)
    n = 96; a = np.linspace(-180, 180, n, endpoint=False); z = np.arange(max(hem, 0.90) - 0.02, 1.345, 0.015); G = np.stack([S.at(a, np.full(n, q), off - 0.02 * np.clip((q - 1.30) / 0.045, 0, 1)) for q in z]); i = np.arange(len(z) * n).reshape(len(z), n); j = np.roll(i, -1, 1)
    f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4).tolist() + [i[0].tolist()[::-1], i[-1].tolist()]; q = new_obj('hull', G.reshape(-1, 3), f); fix_normals(q)
    add = (G.reshape(-1, 3), f)
    if flare is not None: P2, f2 = skirt(hem, off, flare); add = (np.vstack([add[0], P2]), add[1] + [[k + len(add[0]) for k in g] for g in f2])
    ny = NY; ring = lambda p: p.z > 1.42 and p.x ** 2 + ((p.y - ny) * 0.92) ** 2 < neck ** 2 or (abs(p.x) > armhole + 0.012 * max(0, (1.36 - p.z) / 0.1) and p.z > 1.0)
    D.objects.remove(q); ob = base(keepb, off, [((0, 0, hem), (0, 0, -1))], voxel=0.0085, smooth=smooth, hole=ring, add=add)
    from wear import loops_of
    P = get(ob); F = [tuple(p.vertices) for p in ob.data.polygons]
    F = [np.array(f) for f in F]; lp = loops_of(F); from wear import soft
    for _ in range(3):
        for L in lp: P[L] = gaussian_filter1d(P[L], 4, axis=0, mode='wrap')
        h = np.zeros(len(P), bool); h[np.concatenate(lp)] = True; P = soft(P, F, 6, 0.5, h)
    ob.data.vertices.foreach_set('co', P.ravel()); save(ob, name)


JOBS = {'vest': lambda: vest('vest', 0.017), 'jerkin': lambda: vest('jerkin', 0.018, hem=0.775, flare=0.022),
        'trousers_full': lambda: trousers('trousers_full', 0.085, 0.015, end=0.405, bend=1.6, frames=45), 'trousers_slim': lambda: trousers('trousers_slim', 0.045, 0.007, end=0.405, bend=1.0, frames=35),
        'shirt_full': lambda: shirt('shirt_full', 0.085, 0.013, bend=0.8, frames=40), 'shirt_slim': lambda: shirt('shirt_slim', 0.04, 0.006, bend=0.8, frames=32),
        # chain mail hangs heavily: soft, no ease along the body
        'mail_short': lambda: shirt('mail_short', 0.03, 0.019, hem=0.735, sleeve=-0.02, flare=0.030, cuffpin=0, neck=0.078, bend=0.05, mass=0.9, frames=32),
        'mail_long': lambda: shirt('mail_long', 0.03, 0.017, hem=0.640, sleeve=0.10, flare=0.035, cuffpin=0, neck=0.078, bend=0.05, mass=0.9, frames=32)}
if __name__ == '__main__':
    for n in sys.argv[1:]: reset(); t = time.time(); JOBS[n](); print(round(time.time() - t), 's')
