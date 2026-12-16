"""Orc roof kit: six roof forms besides the hip roof, for houses, tower-houses and halls (exterior slots, same as the castle kit).
    python roofs.py <fbx dir>        writes <fbx dir>/exterior/roofs/*.fbx and merges them into <fbx dir>/manifest.json
Every roof sits with its eaves at z = 0, centred on x/y, front (-y) like the houses; shingles, timber eave beams, tusks.
  Roof_Gable_10x13   steep gable, ridge along y, crossed tusks on the barge boards
  Roof_Shed_10x8     lean-to: one slope falling to the front, open timber gable ends
  Roof_Terrace_10x10 flat roof: plank deck, low stone parapet with gaps and spouts, hide awning on posts
  Roof_Cone_8        conical tent roof on an octagon (tower houses, round-feel corners)
  Roof_Stepped_10x10 two-tier roof: broad lower skirt, slatted timber clerestory, small upper hip
  Roof_Cross_12x12   cross gable: two gables meeting in valleys"""
import sys, os, math, json
from castle_lib import *
from ext_towers import hip_roof


def facet(P, B0, B1, A0, A1, rowstep=0.42, mat='roof', seed=0):
    """One planar roof slope: base edge B0-B1, top edge A0-A1 (A0==A1 for a triangle). Rows of overlapping shingles, a thin underlay slab."""
    B0, B1, A0, A1 = map(Vector, (B0, B1, A0, A1))
    mb, mt = (B0 + B1) / 2, (A0 + A1) / 2
    v = mt - mb
    L = v.length
    d = v.normalized()
    u = (B1 - B0).normalized()
    nrm = u.cross(d).normalized()
    if nrm.z < 0 or (nrm.dot(Vector((mb.x, mb.y, 0))) < -0.01 and abs(nrm.z) < 0.01):
        nrm = -nrm
        u = -u
        B0, B1, A0, A1 = B1, B0, A1, A0
    # underlay: thin slab under the shingles
    off = nrm * 0.06
    P.shade = (0.5, 0.5, 0.5)
    pts = [B0, B1, A1, A0]
    bot = [p - off for p in pts]
    P.hexa([bot[0], bot[3], bot[2], bot[1]][::1] if False else [bot[0], bot[1], bot[2], bot[3]] + [p for p in pts], 'timber') if False else None
    for idx in ((0, 3, 2, 1),):
        P.quad([bot[i] for i in idx], 'timber')
    P.quad(pts[::-1], 'timber')
    for i in range(4):
        j = (i + 1) % 4
        P.quad([pts[i], pts[j], bot[j], bot[i]][::-1], 'timber')
    P.shade = (1, 1, 1)
    rows = max(1, int(L / rowstep))
    for r in range(rows):
        t = (0.1 + r * rowstep) / L
        if t > 1:
            break
        e0 = B0 + (A0 - B0) * t
        e1 = B1 + (A1 - B1) * t
        w = (e1 - e0).length + 0.3
        c = (e0 + e1) / 2
        x = -w / 2 + (0.14 if r % 2 else 0.0)
        while x < w / 2 - 0.05:
            x1 = min(x + P.r.uniform(0.3, 0.42), w / 2)
            P.shingle(c + u * ((x + x1) / 2) + nrm * 0.05, u, nrm, d, x1 - x + 0.02, 0.62, mat, moss=0.1)
            x = x1


def eave_beam(P, p0, p1, out, n_tusks=4, size=0.34, tusk_len=0.6):
    """Timber beam along p0-p1 (eave level) with tusks poking out of its face (out = outward direction in the plane)."""
    p0, p1, out = Vector(p0), Vector(p1), Vector(out).normalized()
    ln = (p1 - p0).length
    ang = math.atan2((p1 - p0).y, (p1 - p0).x)
    Q = Piece('eb', seed=int(abs(p0.x * 7 + p0.y * 3)) % 50)
    Q.blk((0, 0, 0.0), (ln + 0.1, size, 0.3), 'timber', bevel=0.05, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
    for k in range(n_tusks):
        x = -ln / 2 + ln * (k + 0.5) / n_tusks
        tusk(Q, (x, -size / 2 - 0.05, 0.08), (0, -0.3, 0.1), (0, -1, 0.5), tusk_len, 0.12)
    # rotate piece: local -y must face `out`
    rot = math.degrees(math.atan2(out.y, out.x)) + 90
    mid = (p0 + p1) / 2
    # local x runs along the beam: rotating by `rot` turns local x to (cos rot, sin rot) which is perpendicular to out's -y facing, as wanted
    P.absorb(Q, mid.x, mid.y, rot, mid.z)


def gable_mass(P, half, ln, ht, z0=0.0, y0=0.0):
    """Two slopes of a gable (ridge along y, length ln centred on y0) plus timber end boards and ridge cap."""
    for sx in (-1, 1):
        facet(P, (sx * half, y0 - ln / 2, z0), (sx * half, y0 + ln / 2, z0), (0, y0 - ln / 2, z0 + ht), (0, y0 + ln / 2, z0 + ht))
    for sy in (-1, 1):                                                   # gable-end boards (open triangle with a diamond lattice feel)
        pts = [(-half + 0.1, z0), (half - 0.1, z0), (0, z0 + ht - 0.1)]
        y = y0 + sy * (ln / 2 - 0.15)
        P.shade = (0.8, 0.8, 0.8)
        P.quad([(x, y - 0.1, z) for x, z in pts][::-1 if sy > 0 else 1], 'timber')
        P.quad([(x, y + 0.1, z) for x, z in pts][::1 if sy > 0 else -1], 'timber')
        for k in range(3):
            P.blk((0, y, z0 + 0.4 + k * ht / 4), (2 * half * (1 - (0.4 + k * ht / 4) / ht) - 0.3, 0.12, 0.1), 'timber', bevel=0.02, res=0.5)
        P.shade = (1, 1, 1)
        # barge-board tusks crossing at the ridge end
        for sx in (-1, 1):
            tusk(P, (0, y0 + sy * (ln / 2 + 0.05), z0 + ht - 0.05), (sx * 0.5, sy * 0.4, 0.9), (sx, sy * 0.5, 0.5), 1.5, 0.16)
    P.blk((0, y0, z0 + ht + 0.02), (0.5, ln + 0.3, 0.3), 'timber', bevel=0.05, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
    for sx in (-1, 1):
        eave_beam(P, (sx * half, y0 - ln / 2, z0), (sx * half, y0 + ln / 2, z0), (sx, 0, 0), n_tusks=max(3, int(ln / 3)))


def roof_gable():
    P = Piece('SM_OrcC_Roof_Gable_10x13')
    gable_mass(P, 5.4, 13.0, 4.4)
    return P


def roof_shed():
    P = Piece('SM_OrcC_Roof_Shed_10x8')
    W, D, H = 10.0, 8.6, 3.4
    facet(P, (-W / 2, -D / 2, 0), (W / 2, -D / 2, 0), (-W / 2, D / 2, H), (W / 2, D / 2, H))
    for sx in (-1, 1):                                                   # open timber gable ends: rake board + two braces
        x = sx * (W / 2 - 0.1)
        P.shade = (0.8, 0.8, 0.8)
        P.blk((x, 0, 0.0), (0.22, D + 0.2, 0.26), 'timber', bevel=0.04, res=0.5, wonky=0.01)
        P.blk((x, D / 2 - 0.1, H / 2), (0.22, 0.26, H), 'timber', bevel=0.04, res=0.5, wonky=0.01)
        P.shade = (1, 1, 1)
        tusk(P, (x, -D / 2 - 0.05, 0.05), (sx * 0.2, -1, 0.2), (sx, -0.2, 0.7), 1.3, 0.16)
    P.blk((0, D / 2 + 0.05, H + 0.04), (W + 0.4, 0.45, 0.4), 'timber', bevel=0.05, lump=0.008, res=0.4, wonky=0.01, chips=0.03)
    eave_beam(P, (-W / 2, -D / 2, 0), (W / 2, -D / 2, 0), (0, -1, 0), n_tusks=5)
    return P


def roof_terrace():
    P = Piece('SM_OrcC_Roof_Terrace_10x10')
    S = 10.0
    n = 20
    for i in range(n):                                                   # plank deck
        x = -S / 2 + (i + 0.5) * S / n
        k = P.r.uniform(0.7, 1.0)
        P.blk((x, 0, 0.06), (S / n - 0.015, S, 0.12), 'timber', bevel=0.012, lump=0.003, res=0.5, wonky=0.004, shade=(k, k, k))
    for sgn in (-1, 1):                                                  # low stone parapet with a drain gap on each side
        for seg in ((-S / 2, -1.0), (1.0, S / 2)):
            a, b = seg
            P.blk(((a + b) / 2, sgn * (S / 2 - 0.25), 0.55), (b - a, 0.5, 0.9), 'stone', bevel=0.06, lump=0.02, res=0.4, wonky=0.015, chips=0.06)
            P.blk((sgn * (S / 2 - 0.25), (a + b) / 2, 0.55), (0.5, b - a, 0.9), 'stone', bevel=0.06, lump=0.02, res=0.4, wonky=0.015, chips=0.06)
        P.blk((0, sgn * (S / 2 - 0.25), 0.14), (2.0, 0.5, 0.2), 'stone', bevel=0.04, res=0.4, wonky=0.01)
        P.blk((sgn * (S / 2 - 0.25), 0, 0.14), (0.5, 2.0, 0.2), 'stone', bevel=0.04, res=0.4, wonky=0.01)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):                  # corner posts with tusks
        P.blk((sx * (S / 2 - 0.25), sy * (S / 2 - 0.25), 1.2), (0.5, 0.5, 2.0), 'stone', bevel=0.06, lump=0.015, res=0.4, wonky=0.012, chips=0.05)
        tusk(P, (sx * (S / 2 - 0.25), sy * (S / 2 - 0.25), 2.2), (sx * 0.3, sy * 0.3, 1), (sx, sy, 0.3), 1.2, 0.18)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):                  # awning: four timber posts and a hide pyramid over the middle
        P.blk((sx * 2.0, sy * 2.0, 1.4), (0.2, 0.2, 2.6), 'timber', bevel=0.03, res=0.5, wonky=0.01)
    pts = [(-3.0, -3.0, 2.7), (3.0, -3.0, 2.7), (3.0, 3.0, 2.7), (-3.0, 3.0, 2.7)]
    apex = (0, 0, 3.9)
    P.shade = (0.9, 0.9, 0.9)
    for i in range(4):
        a, b = pts[i], pts[(i + 1) % 4]
        P.quad([a, b, apex], 'hide')
        P.quad([apex, b, a], 'hide')
    P.shade = (1, 1, 1)
    spike(P, (0, 0, 3.8), (0, 0, 5.0), 0.2, 'timber')
    return P


def roof_cone():
    P = Piece('SM_OrcC_Roof_Cone_8')
    R, ht, n = 5.0, 6.0, 8
    ring = [(R * math.cos(2 * math.pi * k / n + math.pi / n), R * math.sin(2 * math.pi * k / n + math.pi / n)) for k in range(n)]
    for k in range(n):
        a, b = ring[k], ring[(k + 1) % n]
        facet(P, (a[0], a[1], 0), (b[0], b[1], 0), (0, 0, ht), (0, 0, ht), rowstep=0.4)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        out = Vector((mid[0], mid[1], 0))
        eave_beam(P, (a[0], a[1], 0), (b[0], b[1], 0), out, n_tusks=2, tusk_len=0.7)
        # timber hip rib up each corner
        for t in range(10):
            s0, s1 = t / 10, (t + 1) / 10
            p0 = Vector((a[0] * (1 - s0), a[1] * (1 - s0), ht * s0 + 0.05)); p1 = Vector((a[0] * (1 - s1), a[1] * (1 - s1), ht * s1 + 0.05))
            P.blk((p0 + p1) / 2, ((p1 - p0).length + 0.05, 0.16 * (1 - s0) + 0.05, 0.16 * (1 - s0) + 0.05), 'timber', basis=None, bevel=0.02, res=0.5) if False else None
        spike(P, (a[0] * 0.98, a[1] * 0.98, 0.05), (0, 0, ht), 0.18, 'timber')
    spike(P, (0, 0, ht - 0.2), (0, 0, ht + 2.6), 0.4, 'timber')
    for k in range(6):
        a = math.radians(60 * k)
        tusk(P, (0, 0, ht + 0.3), (math.cos(a) * 0.3, math.sin(a) * 0.3, 1), (math.cos(a), math.sin(a), 0.3), 1.4, 0.2)
    return P


def frustum(P, half, top, ht, z0, rowstep=0.42):
    for k in range(4):
        a = math.radians(90 * k)
        ca, sa = math.cos(a), math.sin(a)
        rot = lambda x, y, z: (x * ca - y * sa, x * sa + y * ca, z)
        facet(P, rot(-half, -half, z0), rot(half, -half, z0), rot(-top, -top, z0 + ht), rot(top, -top, z0 + ht), rowstep)
        eave_beam(P, rot(-half, -half, z0), rot(half, -half, z0), rot(0, -1, 0), n_tusks=4)


def roof_stepped():
    P = Piece('SM_OrcC_Roof_Stepped_10x10')
    frustum(P, 5.4, 3.0, 2.0, 0.0)                                       # broad lower skirt
    zc = 2.0
    for sx in (-1, 1):                                                   # slatted clerestory: posts and open slats
        for sy in (-1, 1):
            P.blk((sx * 2.8, sy * 2.8, zc + 0.9), (0.4, 0.4, 1.8), 'timber', bevel=0.05, lump=0.01, res=0.4, wonky=0.01, chips=0.03)
    for side in range(4):
        a = math.radians(90 * side)
        Q = Piece('sl', seed=side)
        for k in range(6):
            Q.blk((-2.0 + k * 0.8, -2.8, zc + 0.9), (0.2, 0.12, 1.5), 'timber', bevel=0.02, res=0.5, wonky=0.005)
        Q.blk((0, -2.8, zc + 0.15), (5.6, 0.2, 0.2), 'timber', bevel=0.03, res=0.5)
        Q.blk((0, -2.8, zc + 1.7), (5.6, 0.2, 0.2), 'timber', bevel=0.03, res=0.5)
        P.absorb(Q, 0, 0, 90 * side)
    P.blk((0, 0, zc + 0.05), (6.0, 6.0, 0.1), 'timber', bevel=0.02, res=0.5)
    zt = zc + 1.8
    for k in range(4):                                                   # small upper hip
        a = math.radians(90 * k); ca, sa = math.cos(a), math.sin(a)
        rot = lambda x, y, z: (x * ca - y * sa, x * sa + y * ca, z)
        facet(P, rot(-3.4, -3.4, zt), rot(3.4, -3.4, zt), rot(0, 0, zt + 2.4), rot(0, 0, zt + 2.4), 0.4)
        eave_beam(P, rot(-3.4, -3.4, zt), rot(3.4, -3.4, zt), rot(0, -1, 0), n_tusks=3, tusk_len=0.5)
    spike(P, (0, 0, zt + 2.3), (0, 0, zt + 4.4), 0.34, 'timber')
    for k in range(4):
        a = math.radians(90 * k + 45)
        tusk(P, (0, 0, zt + 2.7), (math.cos(a) * 0.3, math.sin(a) * 0.3, 1), (math.cos(a), math.sin(a), 0.3), 1.2, 0.18)
    return P


def roof_cross():
    P = Piece('SM_OrcC_Roof_Cross_12x12')
    gable_mass(P, 5.0, 12.4, 4.0)                                        # main ridge along y
    Q = Piece('wing', seed=9)
    gable_mass(Q, 4.0, 12.0, 3.0, z0=0.0)                                # lower cross ridge along x, shorter and lower: valleys against the main slopes
    P.absorb(Q, 0, 0, 90, 0.0)
    return P


ROOFS = [roof_gable, roof_shed, roof_terrace, roof_cone, roof_stepped, roof_cross]

if __name__ == '__main__':
    from orc_castle import export
    out = sys.argv[1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    use('ext')
    mats = get_mats_for('ext')
    objs = {}
    only = sys.argv[2] if len(sys.argv) > 2 else None
    for fn in ROOFS:
        P = fn()
        if only and only not in P.name:
            continue
        ob = P.build(mats)
        bake(ob, 'ext', rays=10)
        orient_open_sheets(ob)
        objs[P.name] = ('roofs', ob)
        print(P.name, len(ob.data.polygons), flush=True)
    rep = export(objs, os.path.join(out, 'exterior'))
    mf = os.path.join(out, 'manifest.json')
    full = json.load(open(mf)) if os.path.exists(mf) else {}
    full.update(rep)
    json.dump(full, open(mf, 'w'), indent=1)
    print('roofs', len(rep), 'problems', [k for k, v in rep.items() if v['problems']])
