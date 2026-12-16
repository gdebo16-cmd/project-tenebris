"""Build the Uron castle kit: every exterior and interior piece, shaded, checked and exported as one FBX each.

Run (from tools/kits/castles/uron), with the `bpy` pip module:
    python castle_kit.py <out_dir> [exterior|interior|shared|all]
Writes <out_dir>/exterior/, <out_dir>/interior/, <out_dir>/shared_village/ (FBX with UCX_ collision) and <out_dir>/pieces.blend
(the shaded meshes, used by castle_preview.py).
"""
import sys, os, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import uron_lib

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
WHICH = sys.argv[2] if len(sys.argv) > 2 else "all"

EXT_MATS = ["MI_Uron_Wall", "MI_Uron_Roof", "MI_Uron_Timber", "MI_Uron_Stone", "MI_Uron_Iron", "MI_Uron_Paint", "MI_Uron_Cloth"]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"
sc.unit_settings.scale_length = 0.01
sc.unit_settings.length_unit = "CENTIMETERS"

import uron_shade
import castle_ext, castle_int
import uron_pieces as UP

SHARED = ["palisade_400", "palisade_corner", "palisade_walk_400", "tower_roof_400", "roof_slope_shingle_400", "roof_ridge_400",
          "gable_half_R_400", "gable_half_L_400", "roof_finial_horns", "post_corner", "door_single_leaf_150", "prop_banner_pole",
          "prop_chimney_stone", "prop_barrel", "prop_crate", "prop_firewood_stack", "prop_well_stone"]

# ------------------------------------------------------------------ collision
# holes in walls: (x0, x1, z0, z1) in the wall's own x (along the wall)
HOLES = {
    "Curtain_Gate_400": [(-132, 132, 0, 380)], "Keep_Wall_Door_300": [(-100, 100, 0, 250)], "Keep_Wall_Window_300": [(-34, 34, 120, 240)],
    "Int_Wall_Stone_Door_400": [(-70, 70, 0, 235)], "Int_Wall_Stone_Window_400": [(-42, 42, 118, 238)],
    "Int_Wall_Timber_Door_400": [(-60, 60, 0, 226)], "Int_Wall_Timber_Window_400": [(-50, 50, 112, 228)],
    "Int_Wall_Timber_Arch_400": [(-95, 95, 0, 236)],
}
NOCOLL = {"Int_Chandelier_Wheel", "Int_Banner_Hanging", "Int_Sconce_Torch", "Int_Truss_800", "Int_Shield_Row_400", "Int_Ceiling_Beams_400",
          "Int_Ladder_Loft_300", "Int_Partition_Lattice_400"}


def boxpts(a, b):
    return [(x, y, z) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]


def wedge(x0, x1, y0, y1, za, zb, along="y"):
    """Ramp hull: low end at za, high end at zb, along y (or x)."""
    if along == "y":
        return [(x0, y0, 0), (x1, y0, 0), (x0, y1, 0), (x1, y1, 0), (x0, y1, zb), (x1, y1, zb), (x0, y0, za), (x1, y0, za)]
    return [(x0, y0, 0), (x0, y1, 0), (x1, y0, 0), (x1, y1, 0), (x1, y0, zb), (x1, y1, zb), (x0, y0, za), (x0, y1, za)]


def wall_boxes(mn, mx, holes, axis=0):
    """Boxes for a wall minus its openings. axis 0: wall runs along x; axis 1: along y."""
    out = []
    a0, a1 = mn[axis], mx[axis]
    xs = sorted({a0, a1} | {h[0] for h in holes} | {h[1] for h in holes})
    for a, b in zip(xs, xs[1:]):
        hs = [h for h in holes if h[0] <= a + 0.01 and h[1] >= b - 0.01]
        lo = [a, mn[1] if axis == 0 else mn[0]]
        z0, z1 = mn[2], mx[2]
        def bx(zl, zh):
            if axis == 0:
                return boxpts((a, mn[1], zl), (b, mx[1], zh))
            return boxpts((mn[0], a, zl), (mx[0], b, zh))
        if not hs:
            out.append(bx(z0, z1))
        else:
            h = hs[0]
            if h[2] > z0 + 0.5:
                out.append(bx(z0, h[2]))
            if h[3] < z1 - 0.5:
                out.append(bx(h[3], z1))
    return out


def tower_boxes(mn, mx, name):
    hs = {0: [], 1: [], 2: [], 3: []}
    if name == "Tower_Base_Door_300":
        hs[0] = [(-60, 60, 0, 230)]
    if name == "Tower_Mid_Walkdoor_300":
        hs[1] = [(-60, 60, 9, 229)]
        hs[3] = [(-60, 60, 9, 229)]
    out = []
    z0, z1 = 0, 300
    d = 137 if name.startswith("Tower_Base") else 172
    out += wall_boxes((-200, -200, z0), (200, -d, z1), hs[0], 0)
    out += wall_boxes((-200, d, z0), (200, 200, z1), hs[2], 0)
    out += wall_boxes((d, -200, z0), (200, 200, z1), hs[1], 1)
    out += wall_boxes((-200, -200, z0), (-d, 200, z1), hs[3], 1)
    return out


def collision(name, me):
    xs = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", xs)
    xs = xs.reshape(-1, 3)
    mn, mx = xs.min(0), xs.max(0)
    short = name
    if short in NOCOLL:
        return []
    if short in HOLES:
        return wall_boxes(mn, mx, HOLES[short], 0)
    if short.startswith("Tower_") and short != "Tower_Hoarding_300":
        return tower_boxes(mn, mx, short)
    if short == "Tower_Hoarding_300":
        return [boxpts((-258, -258, -24), (258, 258, 0))] + [boxpts((-258, -258, 0), (258, -240, 108)), boxpts((-258, 240, 0), (258, 258, 108)),
                                                              boxpts((-258, -258, 0), (-240, 258, 108)), boxpts((240, -258, 0), (258, 258, 108))]
    if short == "Gatehouse_Chamber_400":
        return [boxpts((-200, -200, -24), (200, 200, 0)), boxpts((-200, -200, 0), (200, -172, 300)), boxpts((-200, 172, 0), (200, 200, 300)),
                boxpts((-200, -172, 0), (-172, -42, 300)), boxpts((-200, 42, 0), (-172, 172, 300)),
                boxpts((172, -172, 0), (200, -42, 300)), boxpts((172, 42, 0), (200, 172, 300))]
    if short == "Curtain_Wall_Stair_800":
        return [boxpts((-400, -37, 0), (400, 33, 600)), wedge(-350, 370, 36, 164, 0, 600, "x"), boxpts((370, 34, 0), (400, 164, 600)),
                boxpts((-400, -37, 600), (400, 130, 609))]
    if short == "Keep_Stair_Outer_400":
        return [wedge(-200, 200, -192, -58, 0, 300, "x")]
    if short == "Int_Stairs_Grand_300":
        return [wedge(-104, 104, -200, 200, 0, 300, "y")]
    if short == "Int_Stairs_Spiral_Stone_300":
        out = [boxpts((-31, -31, 0), (31, 31, 316))]
        for i in range(15):
            a = i * 2 * math.pi / 15
            ex, ey = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
            top = (i + 1) * 20.0
            pts = []
            for r in (20, 134):
                for t in (-29, 29):
                    for z in (0, top):
                        p = ex * r + ey * t
                        pts.append((p.x, p.y, z))
            out.append(pts)
        return out
    if short == "Int_Stairs_Switchback_300":
        return [wedge(-190, -70, -190, 40, 0, 150, "y"), boxpts((-190, 40, 0), (190, 192, 150)),
                [(70, 40, 0), (190, 40, 0), (70, -190, 0), (190, -190, 0), (70, 40, 150), (190, 40, 150), (70, -190, 300), (190, -190, 300)]]
    if short == "Int_Floor_Stair_Opening_400":
        return [boxpts((-200, -200, -9), (-112, 200, 0)), boxpts((112, -200, -9), (200, 200, 0)), boxpts((-112, -200, -9), (112, -40, 0))]
    if short == "Int_Floor_Switchback_Opening_400":
        return [boxpts((-200, -200, -9), (60, 200, 0)), boxpts((60, 46, -9), (200, 200, 0))]
    if short == "Int_Floor_Hatch_400":
        return [boxpts((-200, -200, -9), (200, -40, 0)), boxpts((-200, 40, -9), (200, 200, 0)), boxpts((-200, -40, -9), (-40, 40, 0)), boxpts((40, -40, -9), (200, 40, 0))]
    if short == "Int_Floor_Spiral_Opening_400":
        out = []
        for k in range(10):
            ya, yb = -200 + k * 40, -160 + k * 40
            yc = max(abs(ya), abs(yb)) if False else min(abs(ya), abs(yb)) if ya * yb > 0 else 0
            if yc < 140:
                w = math.sqrt(140 ** 2 - yc ** 2)
                out += [boxpts((-200, ya, -9), (-w, yb, 0)), boxpts((w, ya, -9), (200, yb, 0))]
            else:
                out.append(boxpts((-200, ya, -9), (200, yb, 0)))
        return out
    if short == "Int_Gallery_400":
        return [boxpts((-200, 0, -34), (200, 200, 0)), boxpts((-200, 0, 0), (200, 8, 100))]
    if short == "Int_Gallery_Stair_Gap_400":
        return [boxpts((-200, 0, -34), (200, 200, 0)), boxpts((-200, 0, 0), (-118, 8, 100)), boxpts((118, 0, 0), (200, 8, 100))]
    if short.startswith("Int_Floor_"):
        return [boxpts((-200, -200, -12), (200, 200, 0))]
    if short in ("Brazier_Stand",):
        return [boxpts((-40, -40, 0), (40, 40, 120))]
    return [boxpts(mn, mx)]


def hull_object(name, pts):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return bpy.data.objects.new(name, me)


# ------------------------------------------------------------------ checks
def check_and_fix_normals(me, seed=1):
    """Per closed part (stone, board, post...): the signed volume must be positive (normals outward). Flip any that are not.
    Open sheets (carved panels) are left as the relief code set them. Returns (parts checked, parts flipped, faces flipped)."""
    nv, npoly = len(me.vertices), len(me.polygons)
    ed = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2)
    lab = uron_shade.components(ed, nv)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    openisl = {int(lab[e.verts[0].index]) for e in bm.edges if e.is_boundary or len(e.link_faces) != 2}
    fl = np.array([lab[f.verts[0].index] for f in bm.faces])
    vol = {}
    for f in bm.faces:
        k = int(fl[f.index])
        if k in openisl:
            continue
        vol[k] = vol.get(k, 0.0) + f.calc_area() * f.calc_center_median().dot(f.normal) / 3.0
    bad = {k for k, v in vol.items() if v < 0}
    n = 0
    for f in bm.faces:
        if int(fl[f.index]) in bad:
            f.normal_flip()
            n += 1
    if bad:
        bm.to_mesh(me)
    bm.free()
    return len(vol), len(bad), n


# ------------------------------------------------------------------ build + export
def export_one(fbxdir, obname, me, boxes):
    sc.collection.objects.link(ob := bpy.data.objects.new(obname, me))
    ucx = []
    for k, pts in enumerate(boxes):
        u = hull_object(f"UCX_{obname}_{k + 1:02d}", pts)
        sc.collection.objects.link(u)
        ucx.append(u)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    for u in ucx:
        u.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(fbxdir, obname + ".fbx"), use_selection=True, global_scale=1.0, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_NONE", axis_forward="-Y", axis_up="Z", object_types={"MESH"},
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False)
    for u in ucx:
        sc.collection.objects.unlink(u)
        bpy.data.objects.remove(u)
        bpy.data.meshes.remove(u.data) if False else None
    sc.collection.objects.unlink(ob)
    bpy.data.objects.remove(ob)


def build_group(group, funcs, prefix, mats, fbxdir, manifest, seed0):
    os.makedirs(fbxdir, exist_ok=True)
    uron_lib.MATS = mats
    for i, (name, fn) in enumerate(funcs.items()):
        t0 = time.time()
        me = fn()
        obname = prefix + name
        me.name = obname
        uron_shade.shade(me, seed=(seed0 + i) * 0.37)
        # extra slots (interior has a glow slot) and UVs
        for m in mats:
            if m not in [x.name for x in me.materials if x]:
                me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        assert me.uv_layers and len(me.uv_layers[0].data) > 0, f"{name}: no UVs"
        nsamp, nbad, nflip = check_and_fix_normals(me, i)
        me.use_fake_user = True
        boxes = collision(name, me)
        xs = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", xs); xs = xs.reshape(-1, 3)
        manifest[obname] = {"group": group, "file": f"{group}/{obname}.fbx", "min": [round(float(a), 1) for a in xs.min(0)],
                            "max": [round(float(a), 1) for a in xs.max(0)], "tris": int(sum(len(p.vertices) - 2 for p in me.polygons)),
                            "ucx": len(boxes), "normals_flipped_islands": nbad}
        export_one(fbxdir, obname, me, boxes)
        print(f"{obname}: {manifest[obname]['tris']} tris, ucx {len(boxes)}, islands checked {nsamp} flipped {nbad}, {time.time() - t0:.0f}s", flush=True)


manifest = {}
os.makedirs(OUT, exist_ok=True)
if WHICH in ("exterior", "all"):
    build_group("exterior", castle_ext.EXT, "SM_UronCastle_", EXT_MATS, os.path.join(OUT, "exterior"), manifest, 0)
if WHICH in ("shared", "all"):
    build_group("shared_village", {n: UP.PIECES[n] for n in SHARED}, "SM_Uron_", EXT_MATS, os.path.join(OUT, "shared_village"), manifest, 100)
if WHICH in ("interior", "all"):
    build_group("interior", castle_int.INT, "SM_UronCastle_", castle_int.INT_MATS, os.path.join(OUT, "interior"), manifest, 200)
mf = os.path.join(OUT, f"manifest_{WHICH}.json")
json.dump(manifest, open(mf, "w"), indent=1)
bpy.data.libraries.write(os.path.join(OUT, f"pieces_{WHICH}.blend"), {m for m in bpy.data.meshes if m.use_fake_user}, fake_user=True)
print("done", len(manifest))
