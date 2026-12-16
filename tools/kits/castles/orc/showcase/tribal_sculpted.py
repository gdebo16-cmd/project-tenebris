"""Rebuilds the tribal-kit pieces the orc town uses with the smooth tube tusks/horns (tube_sweep.py) and the castle kit's baked vertex
colour, for the showcase only. The tribal kit itself (branch claude/project-thread-3jqhja) is untouched; this imports its scripts.
    python tribal_sculpted.py <tribal kit dir containing tribal_kit.py and orc_kit.py> <out fbx dir> [piece-substring ...]"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
kit = sys.argv[1]
sys.path.insert(0, kit)
import bpy
import tube_sweep
import orc_kit
orc_kit.sweep = tube_sweep.sweep                      # before tribal_kit / hero_house copy the name
import hero_house
hero_house.sweep = tube_sweep.sweep
import tribal_kit
tribal_kit.sweep = tube_sweep.sweep
from castle_lib import use, get_mats_for, bake, tube_sweep as _t
import castle_lib
castle_lib.sweep = tube_sweep.sweep

# ---- carved timber: grained, knotted, cracked lap boards and knotwork-carved posts (same relief method as the interior kit) ----
import math
from mathutils import Vector, noise
from carving import carve_post


def grain_sheet(P, origin, ex, ey, n, w, h, seed, res=0.025):
    """One board face as a dense displaced sheet: long grain ridges, a thick lower lap edge, knots with rings, hairline cracks, dents.
    origin/ex/ey/n as in carving.relief (ex along the board, ey up its face, n outward)."""
    r = P.r
    ex, ey, n = Vector(ex).normalized(), Vector(ey).normalized(), Vector(n).normalized()
    nx, ny = max(2, int(w / res)), max(2, int(h / res))
    sd = Vector((seed * 1.7, seed * 0.9, seed * 2.3))
    knots = [(r.uniform(0.15, 0.85) * w, r.uniform(0.25, 0.75) * h, r.uniform(0.03, 0.06)) for _ in range(r.choice((0, 1, 1, 2)))]
    cracks = [(r.uniform(0.1, 0.9) * h, r.uniform(0.2, 0.7) * w, r.uniform(0.2, 0.5) * w) for _ in range(r.choice((0, 1, 1)))]
    rows = []
    for j in range(ny + 1):
        v = h * j / ny
        row = []
        for i in range(nx + 1):
            u = w * i / nx
            warp = noise.noise(Vector((u * 1.6, v * 3.0, 0)) + sd) * 0.9
            d = 0.0032 * math.sin((v + warp * 0.03) * 2 * math.pi / 0.055 + noise.noise(Vector((u * 2.2, 0, 0)) + sd) * 2.0)    # grain ridges
            d += 0.0016 * noise.noise(Vector((u * 9, v * 40, 0)) + sd)                                                            # fine fibres
            d += 0.004 * noise.noise(Vector((u * 1.3, v * 4, 1)) + sd)                                                            # warp / wear
            d += 0.011 * (1 - v / h) ** 2                                                                                        # lap: thick lower edge
            for ku, kv, kr in knots:
                q = math.hypot(u - ku, (v - kv) * 1.4)
                if q < kr * 2.6:
                    d += 0.006 * math.cos(q / kr * math.pi * 2.0) * (1 - q / (kr * 2.6)) - (0.007 if q < kr * 0.55 else 0)
            for cv, c0, c1 in cracks:
                if c0 < u < c1:
                    d -= 0.006 * max(0.0, 1 - abs(v - cv - 0.02 * math.sin(u * 6)) / 0.006)
            e = max(0.0, min(1.0, min(u, w - u, v, h - v) / 0.02)); e = e * e * (3 - 2 * e)
            d = d * e - 0.012 * (1 - e)
            row.append(origin + ex * u + ey * v + n * (0.002 + d))
        rows.append(row)
    P._keep = True
    for j in range(ny):
        for i in range(nx):
            q = [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]]
            nr = (q[1] - q[0]).cross(q[3] - q[0])
            k = r.uniform(0.9, 1.0)
            P.shade = (k, k, k)
            P.quad(q if nr.dot(n) > 0 else q[::-1], 'timber')
    P._keep = False


def laps_sculpt(P, length, z0, z1, rot, cx, cy, off=0.0, tilt=7.0):
    """hero_house.laps with every board grained and worn (the plank core stays a thin block under the sheet)."""
    t = math.radians(tilt)
    ax, ay, az = Vector((1, 0, 0)), Vector((0, math.cos(t), -math.sin(t))), Vector((0, math.sin(t), math.cos(t)))
    Q = orc_kit.Piece('t', seed=int(cx * 5 + cy * 3 + z0 * 7) + 2)
    z, row = z0, 0
    while z < z1 - 0.05:
        x = -length / 2 + (0.0 if row % 2 else 0.5)
        h = min(0.3, z1 - z + 0.04)
        while x < length / 2 - 0.02:
            ln = min(Q.r.uniform(0.9, 1.7), length / 2 - x)
            if ln > 0.15:
                k = Q.r.uniform(0.72, 1.0)
                c = Vector((x + ln / 2, off, z + h / 2))
                Q.blk(tuple(c), (ln - 0.012, 0.06, h), 'timber', basis=(ax, ay, az), bevel=0.015, lump=0.004, res=1.5, wonky=0.004, chips=0.015, shade=(k, k, k))
                org = c - ax * ((ln - 0.012) / 2) - az * (h / 2) - ay * 0.03
                grain_sheet(Q, org, ax, az, -ay, ln - 0.012, h, int(x * 13 + z * 7))
            x += ln
        z += 0.26
        row += 1
    P.absorb(Q, cx, cy, rot)


def carved_post_sculpt(P, x, y, z0, z1):
    h = z1 - z0
    P.blk((x, y, z0 + h / 2), (0.32, 0.32, h), 'timber', bevel=0.06, lump=0.008, res=0.5, wonky=0.01, chips=0.03)
    carve_post(P, x, y, z0 + 0.25, z1 - 0.35, 0.16, kind='plait' if int(x * 7 + y * 3) % 2 else 'scroll', width=0.2, seed=int(x * 11 + y * 5 + z0 * 3) % 97 + 1)
    for f in (0.22, 0.5, 0.78):
        P.blk((x, y, z0 + h * f), (0.4, 0.4, 0.1), 'timber', bevel=0.03, res=0.5, wonky=0.005)
        P.blk((x, y, z0 + h * f + 0.12), (0.34, 0.34, 0.06), 'hide', bevel=0.02, res=0.5)
    for i, (w, hh) in enumerate(((0.44, 0.14), (0.52, 0.14), (0.62, 0.16))):
        P.blk((x, y, z1 - 0.3 + i * 0.15), (w, w, hh), 'timber', bevel=0.03, lump=0.004, res=0.5, wonky=0.006)


tribal_kit.laps = laps_sculpt
tribal_kit.carved_post = carved_post_sculpt
hero_house.laps = laps_sculpt
hero_house.carved_post = carved_post_sculpt
out = sys.argv[2]
only = sys.argv[3:]
WANT = ('House_Small', 'House_Tall', 'Longhouse', 'Watch_Tower', 'Market_Stall', 'Market_Table', 'Lantern_Post', 'Banner_Pole', 'Totem_Post', 'Well')
bpy.ops.wm.read_factory_settings(use_empty=True)
use('ext')
mats = get_mats_for('ext')
for grp, P in tribal_kit.build_all(mats):
    if not any(w in P.name for w in WANT) or (only and not any(o in P.name for o in only)):
        continue
    ob = P.build(mats)
    bake(ob, 'ext', rays=8, big=len(ob.data.polygons) > 60000)
    castle_lib.orient_open_sheets(ob)
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    d = os.path.join(out, grp); os.makedirs(d, exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(d, P.name + '.fbx'), use_selection=True, axis_forward='-Y', axis_up='Z',
                             mesh_smooth_type='FACE', add_leaf_bones=False, bake_space_transform=False)
    print(P.name, len(ob.data.polygons), flush=True)
