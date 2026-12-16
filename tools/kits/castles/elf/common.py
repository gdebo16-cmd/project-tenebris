"""Shared helpers for the elf castle set (exterior + interior).

Builds on the elf kit (tools/kits/elf/elf_kit.py, draft PR 21): same Piece class, grid (400), helpers (braid, tube,
leaf clusters, pointed arches, ashlar courses) and the baked vertex colour "Shade". Adds what the castle needs:
  * carved relief panels pushed out of a height map (knotwork / leaf scroll; method from the orc interior kit, PR 25)
  * living-marble trees: twisted marble strands, spreading marble roots, gold-green leaves
  * a preview sheet that stacks pieces by their own height and puts left-pivot walls in the right place
"""
import inspect
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "elf")))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector, noise  # noqa: E402

import elf_kit as E  # noqa: E402
from elf_kit import (G, TAU, WALL, ROOF, TIM, METAL, FOLI, BAN, GLASS, Piece, Line, Loop, tube, braid, block, box, wedge,  # noqa: E402,F401
                     leaf_cluster, leaf, lathe, line_pts, arch_pts, pointed_arch, opening_outline, arch_top, densify,
                     frame_matrix, make_open, arch_between, railing, plank_deck, stone_relief, poly_extrude, seg_block,
                     voussoirs, leaf_poly, inside, dist_poly, course_heights, corbel, finial, dome_surface, dome_solid,
                     dome_tiles, dome_ribs, dome_tails, big_tracery, curved_wall)
from hmap import plait, scroll_panel, HMap  # noqa: E402

TIM = WALL  # nothing brown in the castle set: timber slots become living marble

HEIGHT = {}  # piece name -> height used to stack it in preview sheets (default 400)


# ---------------------------------------------------------------- carved relief (height map pushed out of a face)
def relief(pc, hm, origin, ex, ey, n, w, h, mat=WALL, res=1.7, scale=1.0, base=0.4):
    """Lay a carved panel w x h cm: a grid from `origin` along ex (width) and ey (height), pushed along n by the height map
    (cm * scale). The carved quads get a baked-in light/dark by depth through the shared vertex-colour bake."""
    origin, ex, ey, n = Vector(origin), Vector(ex).normalized(), Vector(ey).normalized(), Vector(n).normalized()
    nx, ny = max(1, int(w / res)), max(1, int(h / res))
    rows = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            d = hm.sample(w * i / nx, h * j / ny) * scale
            row.append(pc.v(origin + ex * (w * i / nx) + ey * (h * j / ny) + n * (base + d)))
        rows.append(row)
    flip = (ex.cross(ey)).dot(n) < 0
    for j in range(ny):
        for i in range(nx):
            q = [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]]
            try:
                f = pc.bm.faces.new(q[::-1] if flip else q)
                f.material_index = mat
            except ValueError:
                pass
    pc.fix_since_mark()


def leaf_scroll(w_cm, h_cm, seed=3, depth=2.4):
    """Elf leaf-vine scroll: the orc scroll panel with pointed leaves along the stem, mirrored about the middle."""
    hm = scroll_panel(w_cm, h_cm, seed=seed, depth=depth)
    return hm


def carve_face(pc, kind, center, up, across, n, length, width, seed=1, strands=3, mat=WALL, scale=1.0):
    """Carve one panel centred at `center` on a face with outward normal n; `up` = along length, `across` = along width."""
    hm = plait(length, width, strands=strands, seed=seed) if kind == "plait" else scroll_panel(length, width, seed=seed)
    up, across = Vector(up).normalized(), Vector(across).normalized()
    origin = Vector(center) - up * (length / 2) - across * (width / 2)
    relief(pc, hm, origin, up, across, n, length, width, mat, scale=scale)


# ---------------------------------------------------------------- living marble trees
def marble_strand_radius(R, u, flare=1.0):
    """Trunk radius factor along height u 0..1: flared foot, slender waist, swelling capital."""
    return 1.0 + 0.9 * flare * max(0.0, 1 - u / 0.14) ** 2 + 0.28 * max(0.0, (u - 0.86) / 0.14) ** 2


def marble_trunk(pc, x, y, z0, z1, R, strands=6, turns=1.0, flare=1.0, roots=True, leaves=True, rfn=None, mat=WALL, sprig=True, phase=None, nroots=6, root_reach=3.6, root_k=0.34):
    """A living marble tree trunk: polished marble strands twisted round a marble core, spreading marble roots at the foot, gold-green
    leaves at the top. Reads as a tree carved from one block of veined marble that is still growing."""
    rng = pc.rng
    H = z1 - z0
    rf = rfn or (lambda u: marble_strand_radius(R, u, flare))
    braid(pc, line_pts((x, y, z0), (x, y, z1), max(12, int(H / 14))), R, n=strands, turns=turns, sr=min(R * 0.5, TAU * R / strands * 0.62), rfn=rf, mat=mat,
          phase=rng.uniform(0, TAU) if phase is None else phase, seg=9)
    if roots:
        for k in range(nroots):
            a = TAU * (k + rng.uniform(-0.2, 0.2)) / nroots
            pts, rad = [], []
            for i in range(14):
                t = i / 13
                r = R * 1.0 + R * root_reach * t
                pts.append((x + r * math.cos(a + 0.3 * t), y + r * math.sin(a + 0.3 * t), z0 + R * 1.5 * (1 - t) ** 2.3 * (root_k / 0.62) - R * 0.45 * t))
                rad.append(R * root_k * (1 - t) ** 0.75 + 3.0)
            tube(pc, pts, rad, seg=8, mat=mat, wobble=0.1)
    if leaves:
        for u in (0.9, 0.97):
            for _ in range(2):
                a = rng.uniform(0, TAU)
                leaf_cluster(pc, (x + R * 1.1 * math.cos(a), y + R * 1.1 * math.sin(a), z0 + H * u), (math.cos(a) * 0.6, math.sin(a) * 0.6, 0.5), count=6, size=14)
    if sprig:  # little living sprigs along the trunk: thin marble twigs that carry a few leaves
        for k in range(3):
            a = rng.uniform(0, TAU)
            zz = z0 + H * rng.uniform(0.3, 0.75)
            tip = Vector((x + (R + 34) * math.cos(a), y + (R + 34) * math.sin(a), zz + 24))
            tube(pc, [(x + R * 0.9 * math.cos(a), y + R * 0.9 * math.sin(a), zz), (x + (R + 14) * math.cos(a), y + (R + 14) * math.sin(a), zz + 8), tip],
                 [3.2, 2.4, 1.4], seg=6, mat=mat, wobble=0.1)
            leaf_cluster(pc, tip, (math.cos(a), math.sin(a), 0.6), count=5, size=13)


def marble_branch_rib(pc, pts, R=7.0, n=3, turns=3.0, mat=WALL, leaves=3):
    """A rib of twisted marble strands following a curve of points, with a leaf cluster at a few points."""
    braid(pc, pts, R, n=n, turns=turns, sr=R * 0.62, mat=mat, phase=pc.rng.uniform(0, TAU))
    if leaves:
        for u in np.linspace(0.3, 0.8, leaves):
            p = pts[int(u * (len(pts) - 1))]
            leaf_cluster(pc, Vector(p) + Vector((0, 0, -R)), (0, 0, -1), count=5, size=12)


def blind_arch(pc, cx, y_face, direction, half, base, spring, rk, seed=1, scroll=True):
    """Pointed arch recess on a wall face: the carved scroll fills the head, braided marble ribs frame it.
    The recess itself is left by the caller (stone_relief skips the outline). y_face = the core face (recess floor)."""
    outline = opening_outline(cx, half, spring, base, rk)
    ph = pc.rng.uniform(0, TAU)
    n = (0, direction, 0)
    pts = [Vector((x, y_face + direction * 12, z)) for x, z in densify(outline, 12.0)]
    braid(pc, pts, 6.0, n=3, turns=max(4.0, (spring - base) / 40), sr=4.2, phase=ph, mat=WALL, core=False)
    if scroll:
        top = arch_top(0, half, spring, rk)
        hh = top - (spring - half * 0.2)
        carve_face(pc, "scroll", (cx, y_face, spring - half * 0.05 + hh * 0.3), (1, 0, 0), (0, 0, 1), n, half * 1.7, max(30.0, hh * 0.8), seed=seed)


# ---------------------------------------------------------------- preview sheets
_RL_SRC = inspect.getsource(E.render_layout)
_RL_SRC = _RL_SRC.replace('src.name.startswith(("SM_Elf_Wall_Straight"', 'src.name.startswith(LEFT_PIVOT + ("SM_Elf_Wall_Straight"')
_RL_SRC = _RL_SRC.replace("cp.location = (x - 200, rowy, 0)", "cp.location = (x - src.dimensions.x / 2, rowy, 0)")
_RL_SRC = _RL_SRC.replace("z = G * k", "z = sum(HEIGHT.get(n_, G) for n_ in names[:k])")
_RL_SRC = _RL_SRC.replace('if "Roof" in src.name and "Roof_Gable" not in src.name:', 'if False:')
E.LEFT_PIVOT = ()
E.HEIGHT = HEIGHT
exec(_RL_SRC, E.__dict__)
render_layout = E.render_layout


def set_left_pivot(prefixes):
    E.LEFT_PIVOT = tuple(prefixes)


def finalize_meshes():
    """Before export: every mesh gets its normals recalculated to point outside (per closed shell) and must have UVs."""
    for _c, name, ob, _h in E.PIECES:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
        assert ob.data.uv_layers, name + " has no UVs"
        ob.data.update()


def render_scene(path, placements, cam_loc, cam_target, lens=28, res=(2400, 1500), samples=48, lights=(), sun=(4.0, (-50, 8, -35)), ground=True, sky=(0.40, 0.50, 0.75, 0.9), gsize=9000, gz=-1.0):
    """Assemble pieces from E.PIECES into a scene and render it with a perspective camera.
    placements: (name, x, y, z, rz_degrees, mirror_x). lights: ((x, y, z), energy_watts) point lights."""
    sc = bpy.context.scene
    by = {n: ob for _, n, ob, _h in E.PIECES}
    for ob in by.values():
        if ob.name in sc.collection.objects:
            sc.collection.objects.unlink(ob)
    for pl in placements:
        name, x, y, z, rz = pl[:5]
        mir = pl[5] if len(pl) > 5 else False
        if name not in by:
            print("MISSING", name)
            continue
        cp = by[name].copy()
        sc.collection.objects.link(cp)
        cp.location = (x, y, z)
        cp.rotation_euler = (0, 0, math.radians(rz))
        if mir:
            cp.scale = (-1, 1, 1)
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.device = "CPU"
    sc.view_settings.view_transform = "AgX"
    sc.render.resolution_x, sc.render.resolution_y = res
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = sky[:4]
    bg.inputs["Strength"].default_value = sky[3] if len(sky) > 3 else 0.9
    if sun:
        s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        s.data.energy, s.data.color, s.data.angle = sun[0], (1.0, 0.86, 0.68), math.radians(3)
        s.rotation_euler = tuple(math.radians(a) for a in sun[1])
        sc.collection.objects.link(s)
    for pos, energy in lights:
        l = bpy.data.objects.new("pt", bpy.data.lights.new("pt", "POINT"))
        l.data.energy, l.data.color, l.data.shadow_soft_size = energy, (1.0, 0.74, 0.46), 35
        l.location = pos
        sc.collection.objects.link(l)
    if ground:
        gm = bpy.data.meshes.new("ground")
        gb = bmesh.new()
        vs = [gb.verts.new(p) for p in ((-gsize, -gsize, gz), (gsize, -gsize, gz), (gsize, gsize, gz), (-gsize, gsize, gz))]
        gb.faces.new(vs)
        gl = gb.loops.layers.color.new("Shade")
        for f in gb.faces:
            for lp in f.loops:
                lp[gl] = (1.0, 0.0, 0.0, 1.0)
        gb.to_mesh(gm)
        gob = bpy.data.objects.new("ground", gm)
        gm.materials.append(E.material("Grass", [(0.36, (0.04, 0.09, 0.03)), (0.68, (0.16, 0.26, 0.08))], 1.4, 0.95, 0.3))
        sc.collection.objects.link(gob)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = lens
    cam.data.clip_end = 100000
    cam.location = cam_loc
    d = Vector(cam_target) - Vector(cam_loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = path
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


def deep_tracery(pc, half, sill, spring, rk, lights, y_off):
    """Tracery with depth: the elf kit's main glass layer (y=0) plus a second, finer layer of lancets standing proud of it
    (y_off, twice the lights), so the window reads as two nested frames with a shadowed gap between them."""
    big_tracery(pc, half, sill, spring, rk, y=0.0, lights=lights)
    big_tracery(pc, half - 6, sill + 6, spring, rk, y=y_off, lights=lights * 2)
