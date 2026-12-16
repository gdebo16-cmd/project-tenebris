"""
Elf INTERIOR kit v1: themed modular interiors for the elf style (buildings grown from trees).

Built on the elf exterior kit (tools/kits/elf/elf_kit.py): same grid (400), same helpers (grown strands, braids, pointed
arches, tubes, leaves), same seven material slots, same baked vertex colour "Shade" in every FBX.

Run (needs `pip install bpy` or Blender):
    python elf_interior.py <fbx dir> <render dir> [norender]
Quick test: ELF_ONLY=Wall_Window,Bed  builds just those. ELF_OUT, ELF_RES, ELF_SAMPLES change the preview.

Units: 1 unit = 1 cm. Every piece has its pivot where it touches the floor (z = 0) unless noted.
  Walls (Int_Wall_*, Int_Partition_*): centred on x (-200..200), y = 0 is the middle of the wall, the ROOM SIDE is +Y.
      Put one against the inside of an exterior wall, or turn it 90 degrees to close a room. 400 x 400, 36 thick.
  Trunk linings (Int_Trunk_Lining_*): a ring that lines the INSIDE of SM_Elf_Hollow_Tree_Base / Door / Mid (inner radius
      365). Same openings as the trunk, same 400 level, so they drop in at the trunk's pivot and stack.
  Floors: top face at z = 0, centred (Floor_*: 400 x 400). Ceilings: pivot at the UNDERSIDE of the ceiling (z = 0), so
      set them at z = 400 on top of a 400 wall. Ceiling_Vault_400 rises about 190 above that.
  Hanging things (chandelier, hanging planter, banner, vines) have the pivot at the ceiling and hang down.
  Wall things (sconce) have the pivot on the wall face, projecting along +Y.
Material slots: M_Elf_Wall (marble), Roof (unused here), Timber (bark, wood), Metal (gold), Foliage, Banner (cloth),
Glass (glowing). Unreal swaps materials by slot name: MI_Elf_Wall / MI_Elf_Timber / ... as in the exterior kit.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "elf")))

import bpy
import bmesh
from mathutils import Matrix, Vector, noise

import elf_kit as E
from elf_kit import (G, TAU, WALL, ROOF, TIM, METAL, FOLI, BAN, GLASS, Piece, Line, Loop, tube, braid, block, box, wedge,
                     leaf_cluster, lathe, line_pts, arch_pts, pointed_arch, opening_outline, arch_top, densify,
                     frame_matrix, make_open, tree_pillar, arch_between, railing, plank_deck)

R_IN = float(os.environ.get("ELF_TRUNK_R", 365.0))  # inner radius of the hollow trees (HR 400 - wall 70 / 2); set ELF_TRUNK_R if the trunks grow


# ---------------------------------------------------------------- helpers
class Inward:
    """A Loop seen from inside: normals point to the centre, so the room side is the visible side."""

    def __init__(self, loop):
        self.loop, self.L, self.a, self.b = loop, loop.L, loop.a, loop.b

    def pn(self, s):
        p, n = self.loop.pn(s)
        return p, (-n[0], -n[1])

    def dist(self, s0, s1):
        return self.loop.dist(s0, s1)

    def s_of(self, deg):
        return self.loop.s_of(deg)


def shell(pc, outer, inner, mat, close_u=False):
    """A closed thin solid between two grids of points (rows x cols), e.g. a vault or dome shell."""
    O = [[pc.v(p) for p in row] for row in outer]
    I = [[pc.v(p) for p in row] for row in inner]
    bm = pc.bm
    nr, nc = len(O), len(O[0])

    def F(vs):
        try:
            f = bm.faces.new(vs)
            f.material_index = mat
        except ValueError:
            pass

    cols = nc if close_u else nc - 1
    for i in range(nr - 1):
        for k in range(cols):
            k2 = (k + 1) % nc
            F((O[i][k], O[i][k2], O[i + 1][k2], O[i + 1][k]))
            F((I[i][k], I[i + 1][k], I[i + 1][k2], I[i][k2]))
    for k in range(cols):
        k2 = (k + 1) % nc
        F((O[0][k], I[0][k], I[0][k2], O[0][k2]))
        F((O[-1][k], O[-1][k2], I[-1][k2], I[-1][k]))
    if not close_u:
        for i in range(nr - 1):
            F((O[i][0], O[i + 1][0], I[i + 1][0], I[i][0]))
            F((O[i][-1], I[i][-1], I[i + 1][-1], O[i + 1][-1]))
    pc.fix_since_mark()


def vine(pc, p0, length, rng, leaves=True, sway=10.0):
    """A hanging vine from p0 going down with leaves along it."""
    p0 = Vector(p0)
    pts = [p0 + Vector((sway * math.sin(i * 0.7 + rng.uniform(0, 1)), sway * 0.6 * math.cos(i * 0.5), -length * i / 9)) for i in range(10)]
    tube(pc, pts, [2.4 - 1.2 * i / 9 for i in range(10)], seg=5, wobble=0.1)
    if leaves:
        for i in (3, 5, 7, 9):
            leaf_cluster(pc, pts[i], (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), -0.6), count=4, size=11)


# ---------------------------------------------------------------- lined walls (straight and trunk)
def lining(pc, loop, H, T, ops, core_mat=WALL, strand_gap=26.0, back_side=False):
    """A grown inner wall: a core covered by bark strands that part round each opening. Window, door, niche and shelf
    openings are framed by nested grown ribs. loop.pn gives the point and the normal that faces the ROOM."""
    rng = pc.rng
    opn = make_open(loop, ops)
    L = loop.L
    N = max(8, int(L / 7.0))
    for i in range(N):
        s0, s1 = L * i / N, L * (i + 1) / N
        o = opn((s0 + s1) / 2)
        sm = (s0 + s1) / 2
        spans = [(0, H - 1)]
        niche = None
        if o:
            op = next(q for q in ops if loop.dist(sm, q["s"]) < q["half"])
            if op["kind"] in ("niche", "shelf"):
                spans = [(0, o[0]), (o[1], H - 1)]
                niche = o
            else:
                spans = [(0, o[0])] if o[0] > 1 else []
                spans += [(o[1], H - 1)]
        for za, zb in spans:
            if zb - za > 1:
                wedge(pc, loop, s0, s1, za, zb, -T / 2, T / 2 - 5, core_mat)
        if niche:
            wedge(pc, loop, s0, s1, niche[0], niche[1], -T / 2, -T / 2 + 14, core_mat)

    def signed(s, c):
        d = (s - c) % L
        return d - L if d > L / 2 else d

    def clamp(s, z, rad, sb):
        for o in ops:
            d = signed(s, o["s"])
            clear = rad + 24
            if abs(d) < o["half"] + clear:
                top = arch_top(min(abs(d), o["half"] - 0.01), o["half"], o["spring"], o["rk"])
                if o["sill"] - clear < z < top + clear:
                    side = 1 if signed(sb, o["s"]) >= 0 else -1  # a strand stays on the side it grew from
                    return s - d + side * (o["half"] + clear + abs(d) / o["half"] * 10)  # same branch as s (no jump round a ring)
        return s

    ns = int(L / strand_gap)
    rows = 36
    for k in range(ns):
        s_base = L * (k + rng.uniform(-0.3, 0.3)) / ns
        amp, ph = rng.uniform(8, 30), rng.uniform(0, TAU)
        cyc = rng.choice((1, 1, 2))
        rad0 = rng.uniform(5.5, 10.0)
        zs = [H * j / rows for j in range(rows + 1)]
        ss = [s_base + amp * math.sin(TAU * cyc * z / H + ph) - amp * math.sin(ph) for z in zs]
        for _ in range(3):
            ss = [clamp(sv, z, rad0, s_base) for sv, z in zip(ss, zs)]
            ss = [ss[0]] + [(ss[j - 1] + 2 * ss[j] + ss[j + 1]) / 4 for j in range(1, rows)] + [ss[-1]]
        ss = [clamp(sv, z, rad0 * 0.4, s_base) for sv, z in zip(ss, zs)]
        if isinstance(loop, Line):
            ss = [min(max(sv, rad0 + 2), L - rad0 - 2) for sv in ss]
        pts, rad = [], []
        for sv, z in zip(ss, zs):
            p, nn = loop.pn(sv)
            r = rad0 * (1 + 0.25 * math.sin(z * 0.03 + k))
            off = T / 2 - 4 + r * 0.7 + 2.0 * noise.noise(Vector((k * 0.7, z * 0.02, 0.0)))
            pts.append((p[0] + nn[0] * off, p[1] + nn[1] * off, z))
            rad.append(r)
        tube(pc, pts, rad, seg=9, wobble=0.18)
    # skirting rope along the floor and a moulding rope under the ceiling
    for z, rr in ((11.0, 9.0), (H - 12.0, 8.0)):
        pts, rad = [], []
        n = int(L / 16)
        for i in range(n + 1):
            s = L * i / n
            if any(abs(signed(s, o["s"])) < o["half"] + 8 and o["sill"] <= z <= o["spring"] for o in ops):
                if pts:
                    tube(pc, pts, rad, seg=7, wobble=0.1)
                pts, rad = [], []
                continue
            p, nn = loop.pn(s)
            off = T / 2 + 3
            pts.append((p[0] + nn[0] * off, p[1] + nn[1] * off, z + 2.5 * math.sin(i * 0.9)))
            rad.append(rr)
            if len(pts) >= 2 and s >= L - 0.01:
                pass
        if len(pts) > 1:
            tube(pc, pts, rad, seg=7, wobble=0.1)
    for o in ops:
        frame(pc, loop, o, T, rng)


def frame(pc, loop, o, T, rng):
    p, nn = loop.pn(o["s"])
    pc.push(frame_matrix(p[0], p[1], nn[0], nn[1]))  # local -y = towards the room
    half, spring, rk, sill, kind = o["half"], o["spring"], o["rk"], o["sill"], o["kind"]
    ph = rng.uniform(0, TAU)
    braid(pc, [Vector((x, -(T / 2 + 8), z)) for x, z in densify(opening_outline(0, half + 14, spring, 0, rk), 12.0)],
          7.0, n=4, turns=max(4.0, spring / 40), sr=5.0, phase=ph)
    for grow, y, rr in ((4, -(T / 2 + 2), 6.0), (22, -(T / 2 + 6), 4.2)):
        base = max(0.0, sill - grow * 0.7)
        ol = opening_outline(0, half + grow, spring, base, rk)
        pts = [(x, y, z) for x, z in ol]
        if sill > 0:
            pts.append(pts[0])
        tube(pc, pts, [rr + rng.uniform(-0.6, 0.6) for _ in pts], seg=7, wobble=0.1)
    top0 = arch_top(0, half, spring, rk)
    apex = top0
    if kind == "window":  # tracery in pale marble, deep marble sill
        tube(pc, [(0, -(T / 2 - 2), sill), (0, -(T / 2 - 2), spring)], [2.6, 2.6], seg=6, mat=WALL, wobble=0.0)
        for cx in (-half / 2, half / 2):
            tube(pc, [(x, -(T / 2 - 2), z) for x, z in pointed_arch(cx, spring, half / 2, rk)], [2.2] * 21, seg=6, mat=WALL, wobble=0.0)
        block(pc, WALL, (0, -(T / 2 + 6), sill - 5), (half * 2 + 36, 32, 9), bevel=2.5, lump=0.4, res=20, chips=0.6)
        for kx in (-half * 0.5, half * 0.5):  # a little pot of leaves on the sill
            leaf_cluster(pc, (kx, -(T / 2 + 10), sill + 2), (0, -0.2, 1), count=4, size=10, spread=1.1)
    elif kind == "bigwindow":  # a tall gothic window with tracery and a built-in window seat
        E.big_tracery(pc, half, sill, spring, rk, y=-(T / 2 - 2), lights=4)
        block(pc, WALL, (0, -(T / 2 + 6), sill - 5), (half * 2 + 36, 34, 9), bevel=2.5, lump=0.4, res=20, chips=0.6)
        block(pc, TIM, (0, -(T / 2 + 32), 24), (half * 2 + 8, 52, 46), bevel=3.0, lump=0.5, res=18, chips=0.4)
        for x0 in range(-int(half) + 12, int(half) - 10, 36):
            block(pc, BAN, (x0 + 14, -(T / 2 + 32), 54), (34, 44, 12), bevel=5.0, lump=1.0, res=8)
        for sx in (-1, 1):
            block(pc, BAN, (sx * (half - 20), -(T / 2 + 22), 70), (26, 12, 26), bevel=6.0, lump=1.2, res=6, rot=(0.3, 0, 0.2 * sx))
    elif kind == "door":  # threshold stone and pointed lintel keystone
        block(pc, WALL, (0, -(T / 2 - 2), 3), (half * 2 + 8, T + 8, 6), bevel=2.0, lump=0.4, res=20, chips=0.5)
        tube(pc, [(0, -(T / 2 + 8), apex + 12), (0, -(T / 2 + 12), apex + 34)], [5, 2.5], seg=6)
        leaf_cluster(pc, (0, -(T / 2 + 12), apex + 34), (0, -0.2, 1), count=6, size=12)
    elif kind in ("niche", "shelf"):  # sill ledge for a lamp or books; the shelf kind gets boards, books and a pod
        block(pc, WALL, (0, -(T / 2 + 5), sill - 4), (half * 2 + 24, 22, 8), bevel=2.0, lump=0.4, res=20, chips=0.5)
        if kind == "shelf":
            depth = T - 17
            for zb in (sill + 56, sill + 112, sill + 168):
                block(pc, TIM, (0, -(T / 2 - depth / 2 + 4), zb), (half * 2 - 8, depth, 6), bevel=1.6, lump=0.3, res=30)
                x = -half + 10
                while x < half - 16:
                    w = rng.uniform(5, 11)
                    h = rng.uniform(22, 40)
                    if rng.random() < 0.18:
                        x += rng.uniform(10, 26)
                        continue
                    mat = rng.choice((BAN, TIM, TIM, WALL, BAN))
                    block(pc, mat, (x + w / 2, -(T / 2 - depth / 2 + 4), zb + 3 + h / 2), (w, depth * 0.7, h), bevel=1.1, lump=0.3, res=30,
                          rot=(0, rng.uniform(-0.05, 0.05), 0))
                    x += w + 0.6
            for zb in (sill + 56, sill + 112, sill + 168):
                tube(pc, [(-half + 4, -(T / 2 + 2), zb - 4), (half - 4, -(T / 2 + 2), zb - 4)], [2.6, 2.6], seg=6)
        else:
            lamp_pod(pc, (0, -(T / 2 - 16), sill + 2), 0.8)
    pc.pop()


def lamp_pod(pc, pos, scale=1.0, hang=False):
    """A glowing seed-pod lantern with a cage of wood ribs; pos = bottom centre."""
    x, y, z = pos
    pod = [(0.1, 0), (9, 4), (14, 16), (13, 30), (8, 40), (0.1, 44)]
    lathe(pc, [(r * scale, zz * scale) for r, zz in pod], 14, GLASS, cx=x, cy=y, z0=z)
    for k in range(6):
        a = TAU * k / 6
        tube(pc, [(x + r * scale * 1.08 * math.cos(a), y + r * scale * 1.08 * math.sin(a), z + zz * scale) for r, zz in pod], [1.1 * scale] * 6, seg=5, wobble=0)
    tube(pc, [(x, y, z + 44 * scale), (x, y, z + 52 * scale)], [2.0, 1.4], seg=5)


def straight_hulls(pc, ops, W, H, T):
    opn = make_open(Line(W, 1), ops)
    n = 16
    for i in range(n):
        s0, s1 = W * i / n, W * (i + 1) / n
        o = opn((s0 + s1) / 2)
        spans = [(0, H)] if not o else ([(0, o[0]), (o[1], H)] if o[0] > 1 else [(o[1], H)])
        for za, zb in spans:
            if zb - za > 2:
                pc.hull_box(W / 2 - s1, W / 2 - s0, -T / 2, T / 2, za, zb)


LANCET = dict(half=30, spring=205, rk=1.9, sill=118, kind="window")


def make_wall(name, kind):
    pc = Piece(name)
    W, H, T = float(G), float(G), 36.0
    if kind == "window":
        ops = [dict(LANCET, s=W * 0.3), dict(LANCET, s=W * 0.7)]
    elif kind == "door":
        ops = [dict(s=W / 2, half=56, spring=178, rk=1.5, sill=0, kind="door")]
    elif kind == "bigwindow":
        ops = [dict(s=W * 0.5, half=140, spring=225, rk=0.5, sill=50, kind="bigwindow")]
    elif kind == "niche":
        T = 44.0
        ops = [dict(s=W * 0.5, half=46, spring=160, rk=1.7, sill=92, kind="niche")]
    elif kind == "shelf":
        T = 52.0
        ops = [dict(s=W * 0.5, half=92, spring=240, rk=1.0, sill=20, kind="shelf")]
    else:
        ops = []
    lining(pc, Line(W, 1), H, T, ops, core_mat=WALL, strand_gap=30.0)
    straight_hulls(pc, ops, W, H, T)
    return pc.finish("Interior_Walls")


def make_partition(name, door=False):
    """A thin wall between two rooms, bark strands and a doorway frame on both faces. 400 x 400, 28 thick."""
    pc = Piece(name)
    W, H, T = float(G), float(G), 28.0
    ops = [dict(s=W / 2, half=52, spring=172, rk=1.5, sill=0, kind="door")] if door else []
    lining(pc, Line(W, 1), H, T, ops, core_mat=TIM, strand_gap=24.0)
    # the far face: the same wall turned round (strands only; the core is shared)
    pc.push(Matrix.Rotation(math.pi, 4, "Z"))
    lining_faceonly(pc, Line(W, 1), H, T, ops)
    pc.pop()
    straight_hulls(pc, ops, W, H, T)
    return pc.finish("Interior_Walls")


def lining_faceonly(pc, loop, H, T, ops):
    """Strands and frames for the second face of a partition (no core)."""
    saved = E.wedge
    try:
        globals()["wedge"] = lambda *a, **k: None
        lining(pc, loop, H, T, ops, core_mat=TIM, strand_gap=24.0)
    finally:
        globals()["wedge"] = saved


def make_corner_post(name="SM_Elf_Int_Corner_Post"):
    """A twisted tree pillar for room corners and between wall pieces, with a leaf bud at the ceiling. Pivot ground."""
    pc = Piece(name)
    tree_pillar(pc, 0, 0, G, R=15.0, roots=False, strands=5, turns=1.4)
    for z in (60, 340):
        tube(pc, [(22 * math.cos(TAU * i / 24), 22 * math.sin(TAU * i / 24), z + 4 * math.sin(i * 0.8)) for i in range(25)], [4.0] * 25, seg=6)
    leaf_cluster(pc, (0, 0, G - 6), (0, 0, 1), count=5, size=12)
    pc.hull_box(-18, 18, -18, 18, 0, G)
    return pc.finish("Interior_Walls")


# ---------------------------------------------------------------- lining for the giant hollow trees
def make_trunk_lining(name, kind, R=None):
    """Lines the inside of SM_Elf_Hollow_Tree_Base / Door / Mid: curved inner bark wall with grown rib frames at the
    same openings as the tree. Inner face at radius 345, back against the tree's inner wall (365)."""
    pc = Piece(name)
    R = R or R_IN
    T = 40.0
    rc = R - T / 2 + 6  # a little sunk into the tree wall so there is no gap
    base = Loop(rc, rc, 1080)
    loop = Inward(base)
    lancet = dict(half=34, spring=235, rk=1.8, sill=130, kind="window")
    door = lambda hw: dict(half=hw, spring=250, rk=1.45, sill=0, kind="door")
    if kind == "base":
        ops = [dict(door(95), s=base.s_of(-90))] + [dict(lancet, s=base.s_of(d)) for d in (-20, 60, 140, 200)]
    elif kind == "door":
        ops = [dict(door(80), s=base.s_of(-90))] + [dict(lancet, s=base.s_of(d)) for d in (0, 90, 180)]
    else:
        ops = [dict(lancet, s=base.s_of(d)) for d in (-90, -10, 70, 150, 220)]
    lining(pc, loop, G - 14.0, T, ops, core_mat=TIM, strand_gap=22.0)
    for i in range(8):
        a0, a1 = TAU * i / 8, TAU * (i + 1) / 8
        pc.hull_pts([(r * math.cos(a), r * math.sin(a), z) for r in (R - 35, R) for a in (a0, a1) for z in (0, G - 14)])
    return pc.finish("Interior_Trunk")


# ---------------------------------------------------------------- floors and ceilings
def make_floor_plank(name="SM_Elf_Int_Floor_Plank_400"):
    """Wide planks laid along y on braided joists, a marble border, a carved gold leaf-vein line. Top face z = 0."""
    pc = Piece(name)
    rng = pc.rng
    S = G / 2
    x = -S + 14
    while x < S - 14 - 2:
        xb = min(S - 14, x + rng.uniform(22, 34))
        block(pc, ROOF, ((x + xb) / 2, 0, -6), (xb - x - 1.4, G - 28, 12), bevel=1.6, lump=0.35, res=60, chips=0.3, wonky=0.2)
        x = xb
    for sgn in (-1, 1):  # marble border all round
        block(pc, WALL, (sgn * (S - 7), 0, -6), (14, G, 12), bevel=2.0, lump=0.35, res=30, chips=0.5)
        block(pc, WALL, (0, sgn * (S - 7), -6), (G - 28, 14, 12), bevel=2.0, lump=0.35, res=30, chips=0.5)
    for y in (-150, 0, 150):
        braid(pc, line_pts((-S, y, -22), (S, y, -22), 24), 7.0, n=2, turns=2.5, sr=7.0, phase=y)
    for sgn in (-1, 1):  # a thin gold vine inlaid beside the border
        tube(pc, [(x, sgn * (S - 22) + 2.5 * math.sin(x * 0.07), 0.8) for x in range(-170, 171, 12)], [1.5] * 29, seg=5, mat=METAL, wobble=0.0)
    pc.hull_box(-S, S, -S, S, -22, 0)
    return pc.finish("Interior_Floors")


def make_floor_marble(name="SM_Elf_Int_Floor_Marble_400"):
    """Polished marble 8 x 8 slabs with a wood leaf-vein inlay running through. Top face z = 0."""
    pc = Piece(name)
    rng = pc.rng
    n = 8
    w = G / n
    for i in range(n):
        for j in range(n):
            cx, cy = -G / 2 + w * (i + 0.5), -G / 2 + w * (j + 0.5)
            block(pc, WALL, (cx, cy, -8), (w - 1.6, w - 1.6, 16), bevel=1.4, lump=0.18, res=50, chips=0.15)
    for k in (-1, 1):  # a pale wood border strip inlaid along two sides
        block(pc, TIM, (k * (G / 2 - 5), 0, 0.3), (6, G - 12, 1.4), bevel=0.5, lump=0.1, res=80)
    for x in (-110, 0, 110):
        for y in (-110, 0, 110):
            if (x + y) % 220 == 0:
                continue
            tube(pc, [(x + r * math.cos(TAU * i / 12), y + r * math.sin(TAU * i / 12), 0.5) for r in (7.0,) for i in range(13)], [1.6] * 13, seg=5, mat=METAL, wobble=0.0)
    pc.hull_box(-G / 2, G / 2, -G / 2, G / 2, -16, 0)
    return pc.finish("Interior_Floors")


def make_ceiling_beams(name="SM_Elf_Int_Ceiling_Beams_400"):
    """A flat ceiling: planks above, four braided beams across, a grown cornice. Pivot at the UNDERSIDE (z = 0)."""
    pc = Piece(name)
    S = G / 2
    x = -S
    rng = pc.rng
    while x < S - 2:
        xb = min(S, x + rng.uniform(26, 40))
        block(pc, TIM, ((x + xb) / 2, 0, 9), (xb - x - 1.2, G, 12), bevel=1.4, lump=0.3, res=60, chips=0.3)
        x = xb
    for bx in (-150, -50, 50, 150):
        braid(pc, line_pts((bx, -S, -10), (bx, S, -10), 30), 9.0, n=3, turns=4, sr=7.0, phase=bx * 0.1)
        for sgn in (-1, 1):  # curved brackets at each wall
            tube(pc, [(bx, sgn * S, -50), (bx, sgn * (S - 18), -22), (bx, sgn * (S - 50), -10)], [5, 4, 3.5], seg=6)
    for sgn in (-1, 1):
        braid(pc, line_pts((-S, sgn * (S - 10), -4), (S, sgn * (S - 10), -4), 30), 4.0, n=2, turns=8, sr=4.0, phase=sgn)
    pc.hull_box(-S, S, -S, S, -18, 12)
    return pc.finish("Interior_Ceilings")


def make_ceiling_vault(name="SM_Elf_Int_Ceiling_Vault_400"):
    """A groined vault over one 400 x 400 bay: marble webs, grown ribs along the four arches and the two crossing
    diagonals meeting in a carved boss. Spring line at z = 0; the crown is about 190 above. Sits on four corner posts."""
    pc = Piece(name)
    S, rk = G / 2, 0.55

    def zx(u):
        return arch_top(min(abs(u), S - 0.5), S, 0.0, rk)

    f = lambda x, y: min(zx(x), zx(y))
    n = 24
    outer, inner = [], []
    for i in range(n + 1):
        ro, ri = [], []
        for j in range(n + 1):
            x = -S + G * i / n
            y = -S + G * j / n
            z = f(x, y)
            ro.append(Vector((x, y, z + 7)))
            ri.append(Vector((x, y, z - 1)))
        outer.append(ro)
        inner.append(ri)
    shell(pc, outer, inner, WALL)
    for sgn in (-1, 1):  # the four edge arches
        pts = [(sgn * S, y, f(sgn * S, y) - 2) for y in [-S + G * i / 24 for i in range(25)]]
        braid(pc, pts, 6.0, n=3, turns=5, sr=5.0, phase=sgn)
        pts = [(x, sgn * S, f(x, sgn * S) - 2) for x in [-S + G * i / 24 for i in range(25)]]
        braid(pc, pts, 6.0, n=3, turns=5, sr=5.0, phase=sgn + 1)
    for sx in (-1, 1):  # the diagonals
        pts = [(-S + G * i / 24, sx * (-S + G * i / 24), f(-S + G * i / 24, sx * (-S + G * i / 24)) - 3) for i in range(25)]
        braid(pc, pts, 6.5, n=3, turns=5, sr=5.0, phase=sx * 2)
    for t in range(2):  # ridge ribs along both axes
        pts = [((-S + G * i / 24) if t == 0 else 0.0, 0.0 if t == 0 else (-S + G * i / 24)) for i in range(25)]
        braid(pc, [(x, y, f(x, y) - 2) for x, y in pts], 4.5, n=2, turns=6, sr=4.0, phase=t)
    for sx in (-1, 1):  # tierceron ribs from each corner to the ridges: a fan like branches
        for tx, ty in ((0, sx * S * 0.55), (sx * S * 0.55, 0)):
            for cx_, cy_ in ((-S, -S), (S, S), (-S, S), (S, -S)):
                if abs(cx_ * tx + cy_ * ty) < 1e-6 and False:
                    continue
                pts = []
                for i in range(21):
                    u = i / 20
                    x, y = cx_ + (tx - cx_) * u, cy_ + (ty - cy_) * u
                    pts.append((x, y, f(x, y) - 2 + 10 * math.sin(math.pi * u)))
                tube(pc, pts, [3.4 - 1.0 * u for u in [i / 20 for i in range(21)]], seg=6, wobble=0.08)
    top = f(0, 0)
    block(pc, METAL, (0, 0, top - 6), (22, 22, 12), bevel=3.0, lump=0.5, res=6)
    leaf_cluster(pc, (0, 0, top - 14), (0, 0, -1), count=10, size=14, spread=1.0)
    pc.hull_box(-S, S, -S, S, 0, top + 8)
    return pc.finish("Interior_Ceilings")


def make_trunk_dome(name="SM_Elf_Int_Trunk_Ceiling_Dome", R=None):
    """The inside of the canopy of a hollow tree: a bark dome with twelve grown ribs and a round skylight, a ring of
    lanterns hung round it. Sits on top of a lining (z = 0 at the ring top), 365 wide, about 240 high."""
    pc = Piece(name)
    rng = pc.rng
    Rb, Rt, Hh = R or R_IN, 80.0, 240.0
    prof = []
    for i in range(13):
        t = i / 12
        prof.append((Rb + (Rt - Rb) * (math.sin(t * math.pi / 2) ** 1.25), Hh * (1 - math.cos(t * math.pi / 2)) ** 0.9))
    outer, inner = [], []
    seg = 72
    for r, z in prof:
        outer.append([Vector(((r + 8) * math.cos(TAU * k / seg), (r + 8) * math.sin(TAU * k / seg), z + 8)) for k in range(seg)])
        inner.append([Vector((r * math.cos(TAU * k / seg), r * math.sin(TAU * k / seg), z)) for k in range(seg)])
    shell(pc, outer, inner, TIM, close_u=True)
    for k in range(12):
        a = TAU * k / 12
        pts = [Vector(((r - 2) * math.cos(a + 0.2 * (z / Hh)), (r - 2) * math.sin(a + 0.2 * (z / Hh)), z - 3)) for r, z in prof]
        braid(pc, pts, 7.0, n=3, turns=3, sr=6.0, rfn=lambda u: 1.0 - 0.35 * u, phase=a)
    ring = [(Rt * math.cos(TAU * i / 48), Rt * math.sin(TAU * i / 48), Hh - 3) for i in range(49)]
    braid(pc, ring, 9.0, n=3, turns=18, sr=7.0)
    for k in range(6):
        a = TAU * (k + 0.5) / 6
        lamp_pod(pc, ((Rt + 70) * math.cos(a), (Rt + 70) * math.sin(a), Hh * 0.55 - 40), 0.9)
        tube(pc, [((Rt + 70) * math.cos(a), (Rt + 70) * math.sin(a), Hh * 0.55 + 4), ((Rt + 55) * math.cos(a), (Rt + 55) * math.sin(a), Hh * 0.8)], [1.6, 1.2], seg=5)
    for k in range(14):
        a = rng.uniform(0, TAU)
        vine(pc, ((Rb - 40) * math.cos(a) * rng.uniform(0.5, 0.95), (Rb - 40) * math.sin(a) * rng.uniform(0.5, 0.95), 40), rng.uniform(30, 80), rng)
    pc.hull_box(-Rb, Rb, -Rb, Rb, 0, 20)
    return pc.finish("Interior_Ceilings")


# ---------------------------------------------------------------- stairs and doors
def make_stairs_int(name="SM_Elf_Int_Stairs_Straight_200"):
    """A closed staircase of solid root treads between two grown stringers, braided handrail on the open side.
    200 wide, 20 steps (rise 400, run 600), centred on x, running along +y from y = 0. Pivot ground."""
    pc = Piece(name)
    rng = pc.rng
    steps, rise, run, wdt = 20, 20.0, 30.0, 200.0
    for i in range(steps):
        y0 = i * run
        block(pc, TIM, (0, y0 + run / 2, (i + 1) * rise / 2 - 4), (wdt - 18, run - 1.0, (i + 1) * rise - 8), bevel=2.0, lump=0.4, res=24, chips=0.4, wonky=0.3)
        block(pc, TIM, (0, y0 + run / 2 + 1.5, (i + 1) * rise - 5), (wdt - 12, run + 4, 9), bevel=2.5, lump=0.5, res=20, wonky=0.4, chips=0.4)
    for sx in (-1, 1):
        c = [Vector((sx * (wdt / 2 - 6), t * steps * run, t * steps * rise - 12 - 20 * math.sin(math.pi * t))) for t in [i / 30 for i in range(31)]]
        braid(pc, c, 12.0, n=3, turns=5, sr=10.0, phase=sx)
        c2 = [Vector((sx * (wdt / 2 - 6), t * steps * run, t * steps * rise + 90)) for t in [i / 30 for i in range(31)]]
        braid(pc, c2, 3.4, n=2, turns=8, sr=3.2, phase=sx + 1)
        for i in range(0, steps + 1, 4):
            yy = i * run
            braid(pc, line_pts((sx * (wdt / 2 - 6), yy, i * rise), (sx * (wdt / 2 - 6), yy, i * rise + 94), 8), 3.2, n=3, turns=1.0, sr=2.6, phase=i)
    pc.hull_pts([(x, y, z) for x in (-wdt / 2, wdt / 2) for y in (0, steps * run) for z in (0, (y / run) * rise)])
    return pc.finish("Interior_Stairs")


def make_balustrade(name="SM_Elf_Int_Balustrade_400"):
    """A railing along the edge of a floor opening or mezzanine (grown posts, braided rail). 400 long along x. Pivot ground."""
    pc = Piece(name)
    railing(pc, [(-G / 2, 0), (G / 2, 0)], h=100.0, post_gap=100.0)
    pc.hull_box(-G / 2, G / 2, -6, 6, 0, 100)
    return pc.finish("Interior_Stairs")


def make_door_leaf(name="SM_Elf_Int_Door_Leaf"):
    """A pointed-arch planked door with gold straps, hung from its left edge (pivot = hinge, bottom). Fits a 112 doorway."""
    pc = Piece(name)
    half, spring, rk = 55.0, 176.0, 1.5
    x = 0.0
    while x < 2 * half - 0.5:
        x1 = min(2 * half, x + 13.0)
        xc = (x + x1) / 2 - half
        t = (arch_top(xc, half, spring, rk) or spring) - 2
        block(pc, TIM, (xc + half, 0, t / 2), (x1 - x - 1.0, 5.5, t), bevel=1.0, lump=0.3, res=50)
        x = x1
    for bz in (40, 120):
        block(pc, METAL, (half, -3.6, bz), (2 * half - 6, 1.6, 7), bevel=0.6, lump=0.1, res=80)
        for sx in (-1, 1):
            block(pc, METAL, (half + sx * 44, -4.4, bz), (3.6, 3.6, 3.6), bevel=1.2, lump=0.2, res=5)
    tube(pc, [(x + half, -4, z) for x, z in pointed_arch(0, spring - 18, half - 6, rk)], [2.2] * 21, seg=6)
    block(pc, METAL, (2 * half - 12, -5, 95), (3, 4, 14), bevel=1.0, lump=0.1, res=8)
    pc.hull_box(0, 2 * half, -3, 3, 0, 170)
    return pc.finish("Interior_Doors")


def make_archway(name="SM_Elf_Int_Archway_Free"):
    """A free-standing grown archway for rooms without a wall: two twisted pillars and a pointed arch with a hanging
    leaf drop. 220 wide, 300 tall, centred. Pivot ground."""
    pc = Piece(name)
    for x in (-95, 95):
        tree_pillar(pc, x, 0, 200, R=10.0, strands=4, roots=False)
    E.grown_arch(pc, -95, 95, 200, rise_k=1.35, y=0.0, R=8.0, inner=False, curl=True, leaves=True)
    pc.hull_box(-106, -84, -10, 10, 0, 200)
    pc.hull_box(84, 106, -10, 10, 0, 200)
    return pc.finish("Interior_Doors")


# ---------------------------------------------------------------- furniture
def table_legs(pc, x, y, h, top):
    tube(pc, [(x, y, 0), (x * 0.96, y * 0.96, h * 0.45), (x * 0.9, y * 0.9, h - top)], [6, 5, 5], seg=7, wobble=0.12)


def make_table_long(name="SM_Elf_Int_Table_Long"):
    """A long plank table on two grown root trestles, a leaf runner down the middle. 220 x 80, height 76. Pivot ground."""
    pc = Piece(name)
    rng = pc.rng
    plank_deck(pc, -110, 110, lambda x: -40, lambda x: 40, z=76, w=17, thick=6)
    for x in (-80, 80):
        for sy in (-1, 1):
            tube(pc, [(x, sy * 34, 0), (x, sy * 30, 30), (x, sy * 12, 62), (x, 0, 70)], [7, 6, 6, 5], seg=8, wobble=0.1)
        braid(pc, line_pts((x, -34, 14), (x, 34, 14), 8), 3.5, n=2, turns=2, sr=3.2, phase=x)
    braid(pc, line_pts((-80, 0, 38), (80, 0, 38), 14), 4.0, n=3, turns=3, sr=3.2, phase=1.0)
    tube(pc, [(x, 3 * math.sin(x * 0.05), 80.5) for x in range(-100, 101, 10)], [3.5] * 21, seg=6, mat=BAN, wobble=0.0)
    leaf_cluster(pc, (-30, 0, 81), (0, 0, 1), count=5, size=11, spread=1.2)
    leaf_cluster(pc, (46, 6, 81), (0, 0, 1), count=4, size=10, spread=1.2)
    pc.hull_box(-110, 110, -40, 40, 0, 82)
    return pc.finish("Interior_Furniture")


def make_table_round(name="SM_Elf_Int_Table_Round"):
    """A round table on a braided tree-stump pedestal with four root feet. R = 60, height 76. Pivot ground."""
    pc = Piece(name)
    braid(pc, line_pts((0, 0, 0), (0, 0, 70), 14), 13.0, n=4, turns=0.7, sr=7.0, phase=0.4)
    for k in range(4):
        a = TAU * k / 4 + 0.3
        tube(pc, [(10 * math.cos(a), 10 * math.sin(a), 30), (30 * math.cos(a), 30 * math.sin(a), 12), (46 * math.cos(a + 0.1), 46 * math.sin(a + 0.1), 3)], [7, 5.5, 4], seg=7)
    lathe(pc, [(0.1, 70), (50, 70), (56, 72), (60, 76), (58, 80), (0.1, 80)], 32, TIM)
    lathe(pc, [(0.1, 80), (46, 80), (47, 81.5), (0.1, 81.5)], 28, WALL)  # marble inlay disc
    tube(pc, [(52 * math.cos(TAU * i / 28), 52 * math.sin(TAU * i / 28), 82) for i in range(29)], [1.4] * 29, seg=5, mat=METAL, wobble=0.0)
    pc.hull_box(-60, 60, -60, 60, 0, 82)
    return pc.finish("Interior_Furniture")


def make_chair(name="SM_Elf_Int_Chair"):
    """A high-backed grown chair: root legs, plank seat, a pointed-arch back of twisted strands. Faces -y. Pivot ground."""
    pc = Piece(name)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube(pc, [(sx * 20, sy * 20, 0), (sx * 21, sy * 21, 24), (sx * 22, sy * 22, 44)], [3.6, 3.2, 3.2], seg=6, wobble=0.1)
    block(pc, TIM, (0, 0, 46), (46, 46, 5), bevel=1.6, lump=0.3, res=20, wonky=0.3)
    block(pc, BAN, (0, -1, 51.5), (38, 38, 5), bevel=2.2, lump=0.4, res=10)
    for sx in (-1, 1):
        braid(pc, [Vector((sx * 21, 20, 46 + t * 74 + 0)) for t in [i / 10 for i in range(11)]], 3.2, n=3, turns=1.5, sr=2.6, phase=sx)
    tube(pc, [(x, 22, z + 48) for x, z in pointed_arch(0, 40, 21, 1.25, 14)], [2.4] * 29, seg=6)
    for dx in (-8, 8):
        tube(pc, [(dx, 22, 52), (dx, 22, 100 + (4 if dx == 0 else 0))], [1.6, 1.4], seg=5)
    pc.hull_box(-24, 24, -24, 24, 0, 52)
    pc.hull_box(-24, 24, 17, 25, 52, 124)
    return pc.finish("Interior_Furniture")


def make_armchair(name="SM_Elf_Int_Armchair"):
    """A deep armchair of bent wood, rolled arms, a tall curving back, a cushion and a throw over one arm. Faces -y. Pivot ground."""
    pc = Piece(name)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube(pc, [(sx * 34, sy * 34, 0), (sx * 35, sy * 35, 20), (sx * 36, sy * 36, 40)], [4.2, 3.8, 3.8], seg=6, wobble=0.1)
        tube(pc, [(sx * 36, -34, 62), (sx * 38, -20, 66), (sx * 38, 10, 66), (sx * 36, 34, 60)], [5.5, 6.0, 6.0, 5.0], seg=7, wobble=0.1)  # arm
        tube(pc, [(sx * 36, -34, 40), (sx * 36, -34, 62)], [3.6, 4.4], seg=6)
        tube(pc, [(sx * 36, 34, 40), (sx * 36, 36, 60), (sx * 34, 38, 90), (sx * 28, 40, 120)], [3.8, 4.2, 4.0, 3.2], seg=6, wobble=0.1)  # back post
    block(pc, TIM, (0, 0, 44), (70, 68, 8), bevel=2.5, lump=0.4, res=20, wonky=0.3)
    block(pc, BAN, (0, -2, 54), (62, 58, 14), bevel=6.5, lump=1.2, res=10)  # seat cushion
    block(pc, BAN, (0, 33, 84), (60, 14, 62), bevel=6.0, lump=1.4, res=10, rot=(-0.15, 0, 0))  # back cushion
    tube(pc, [(x, 41, z + 100) for x, z in pointed_arch(0, 0, 30, 0.8, 10)], [3.0] * 21, seg=6)
    block(pc, WALL, (-34, -6, 76), (10, 44, 6), bevel=2.5, lump=1.5, res=8, rot=(0, 0.3, 0))  # fur-pale throw
    pc.hull_box(-40, 40, -38, 40, 0, 70)
    pc.hull_box(-40, 40, 28, 44, 70, 125)
    return pc.finish("Interior_Furniture")


def make_daybed(name="SM_Elf_Int_Daybed"):
    """A long low daybed with a curled head rest, cushions and a folded blanket (a window-seat sofa). 200 x 80. Pivot ground."""
    pc = Piece(name)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube(pc, [(sx * 90, sy * 34, 0), (sx * 92, sy * 36, 20), (sx * 92, sy * 36, 36)], [4.5, 4, 4], seg=6, wobble=0.1)
        tube(pc, [(sx * 96, 36, 38), (sx * 99, 30, 70), (sx * 94, 8, 92), (sx * 80, -14, 96)], [4.5, 4.5, 4.0, 3.4], seg=6, wobble=0.12)
    braid(pc, line_pts((-92, 38, 40), (92, 38, 40), 14), 4.0, n=2, turns=6, sr=3.4)
    block(pc, TIM, (0, 0, 38), (190, 76, 6), bevel=2.0, lump=0.4, res=30, wonky=0.3)
    block(pc, BAN, (0, 0, 50), (184, 70, 18), bevel=7.0, lump=1.3, res=14)
    for x in (-60, 0, 60):
        block(pc, BAN, (x, 26, 74), (46, 16, 36), bevel=7.0, lump=1.5, res=8, rot=(-0.4, 0, 0.1 * x / 60))
    block(pc, WALL, (50, -12, 62), (60, 40, 6), bevel=2.5, lump=1.2, res=10)
    pc.hull_box(-100, 100, -40, 40, 0, 62)
    return pc.finish("Interior_Furniture")


def make_stool(name="SM_Elf_Int_Stool"):
    """A three-legged stool with a round plank seat. Pivot ground."""
    pc = Piece(name)
    for k in range(3):
        a = TAU * k / 3
        tube(pc, [(20 * math.cos(a), 20 * math.sin(a), 0), (14 * math.cos(a), 14 * math.sin(a), 22), (10 * math.cos(a), 10 * math.sin(a), 40)], [4, 3.4, 3.4], seg=6, wobble=0.1)
    lathe(pc, [(0.1, 40), (20, 40), (22, 42), (22, 46), (0.1, 46)], 20, TIM)
    pc.hull_box(-22, 22, -22, 22, 0, 46)
    return pc.finish("Interior_Furniture")


def make_bed(name="SM_Elf_Int_Bed"):
    """A grown bed with four twisted posts, pointed head and foot arches, a canopy ring and drawn curtains. 120 x 220,
    head at +y. Pivot ground centre."""
    pc = Piece(name)
    rng = pc.rng
    for sx in (-1, 1):
        for sy in (-1, 1):
            tree_pillar(pc, sx * 58, sy * 106, 190, R=5.5, strands=3, roots=False)
    for sy, hh in ((1, 120), (-1, 80)):  # head and foot boards: pointed arches
        pts = [Vector((x, sy * 106, z + 40)) for x, z in pointed_arch(0, 0, 58, 0.9, 12)]
        braid(pc, pts, 3.5, n=2, turns=4, sr=3.0, phase=sy)
        tube(pc, [(-58, sy * 106, 50), (58, sy * 106, 50)], [3, 3], seg=6)
    for sx in (-1, 1):
        braid(pc, line_pts((sx * 58, -106, 44), (sx * 58, 106, 44), 16), 3.5, n=2, turns=5, sr=3.0, phase=sx)
        tube(pc, [(sx * 58, -106, 186), (sx * 58, 106, 186)], [2.8, 2.8], seg=6)
    block(pc, WALL, (0, 0, 30), (112, 210, 8), bevel=2.0, lump=0.3, res=40)
    block(pc, TIM, (0, 0, 40), (110, 208, 8), bevel=1.5, lump=0.3, res=40)
    block(pc, BAN, (0, 0, 58), (108, 204, 26), bevel=8.0, lump=1.4, res=20)  # mattress
    block(pc, BAN, (0, 20, 74), (106, 120, 6), bevel=2.5, lump=1.0, res=18)  # blanket
    block(pc, WALL, (0, 90, 76), (62, 34, 18), bevel=7.0, lump=1.2, res=12)   # pillow
    for sx in (-1, 1):  # curtain panels drawn back at the corners
        for sy in (-1, 1):
            for i in range(10):
                z0 = 188 - i * 15
                box(pc, (sx * 59 - 2 + sx * 2 * math.sin(i * 0.5), sy * 106 - 15 * sy - 1.0, z0 - 15), (sx * 59 + 3 + sx * 2 * math.sin(i * 0.5), sy * 106 + 15 * sy + 1.0, z0), BAN)
    for yy in (-100, 100):
        tube(pc, [(x, yy, 189 + 3 * math.sin(x * 0.2)) for x in range(-58, 59, 10)], [2.6] * 12, seg=6)
    pc.hull_box(-62, 62, -110, 110, 0, 76)
    return pc.finish("Interior_Furniture")


def make_chest(name="SM_Elf_Int_Chest"):
    """A banded chest with a gently arched lid, gold straps and a grown carrying loop. 90 x 50 x 50. Pivot ground."""
    pc = Piece(name)
    block(pc, TIM, (0, 0, 20), (90, 50, 40), bevel=3.0, lump=0.5, res=14, chips=0.4)
    for z, hh in ((41, 6), ):
        pts = []
    for i in range(5):  # arched lid: stacked bevelled slabs
        t = (i - 2) / 2
        block(pc, TIM, (0, 0, 40 + 5 * (1 - t * t) + 3), (90 - 2 * i * 0 - 6 * abs(t), 50 - 6 * abs(t) * 1.3, 10), bevel=2.5, lump=0.4, res=14) if False else None
    block(pc, TIM, (0, 0, 46), (88, 48, 8), bevel=3.5, lump=0.4, res=14)
    block(pc, TIM, (0, 0, 51), (82, 40, 6), bevel=3.0, lump=0.4, res=14)
    for x in (-30, 30):
        block(pc, METAL, (x, 0, 25), (6, 52, 52), bevel=1.2, lump=0.1, res=40)
    block(pc, METAL, (0, -25, 34), (10, 3, 12), bevel=1.0, lump=0.1, res=10)
    for sx in (-1, 1):
        tube(pc, [(sx * 45, 0, 28), (sx * 49, 0, 28), (sx * 49, 0, 36)], [2, 2, 2], seg=5, mat=METAL, wobble=0.0)
    pc.hull_box(-45, 45, -25, 25, 0, 56)
    return pc.finish("Interior_Furniture")


def make_wardrobe(name="SM_Elf_Int_Wardrobe"):
    """A tall wardrobe: two pointed-arch doors framed by grown ribs, a carved crown of leaves. 120 x 56 x 230, doors
    face -y. Pivot ground centre."""
    pc = Piece(name)
    block(pc, TIM, (0, 0, 108), (116, 54, 216), bevel=3.0, lump=0.4, res=16, chips=0.3)
    for sx in (-1, 1):
        block(pc, WALL, (sx * 28.5, -26, 104), (56, 4, 192), bevel=2.0, lump=0.3, res=20, chips=0.3)
        pts = [(sx * 28.5 + x, -29, z + 4) for x, z in pointed_arch(0, 150, 24, 1.1, 12)]
        tube(pc, [(sx * 28.5 - 24, -29, 8), (sx * 28.5 - 24, -29, 150)] + pts + [(sx * 28.5 + 24, -29, 150), (sx * 28.5 + 24, -29, 8)], [2.4] * (len(pts) + 4), seg=6)
        block(pc, METAL, (sx * 4, -30, 100), (3, 3, 16), bevel=1.0, lump=0.1, res=10)
    braid(pc, [Vector((x, -27, 218)) for x in range(-60, 61, 8)], 4.0, n=3, turns=8, sr=3.4, phase=0.0)
    for x in (-40, 0, 40):
        leaf_cluster(pc, (x, -20, 222), (0, -0.2, 1), count=6, size=13, spread=1.2)
    for x in (-52, 52):
        block(pc, TIM, (x, -20, 4), (12, 12, 8), bevel=2.0, lump=0.3, res=6)
    pc.hull_box(-60, 60, -28, 28, 0, 220)
    return pc.finish("Interior_Furniture")


def make_rug_round(name="SM_Elf_Int_Rug_Round"):
    """A round woven rug, rings of leaf-green, gold and plum with a fringe. R = 130. Pivot ground (lies at z 0..3)."""
    pc = Piece(name)
    rings = [(0.1, 28, BAN, 3.0), (28, 50, WALL, 3.2), (50, 66, BAN, 3.0), (66, 74, METAL, 3.3), (74, 110, BAN, 3.0), (110, 118, TIM, 3.2), (118, 126, BAN, 3.0)]
    for r0, r1, mat, h in rings:
        lathe(pc, [(max(r0, 0.1), 0), (r1, 0), (r1, h), (max(r0, 0.1), h)], 56, mat)
    for k in range(10):  # leaf motifs round the centre
        a = TAU * k / 10
        leaf_cluster(pc, (40 * math.cos(a), 40 * math.sin(a), 3.3), (math.cos(a), math.sin(a), 0.05), count=1, size=18, spread=0.1) if False else None
    for k in range(72):
        a = TAU * k / 72
        tube(pc, [(126 * math.cos(a), 126 * math.sin(a), 1.2), (132 * math.cos(a + 0.02), 132 * math.sin(a + 0.02), 0.8)], [1.0, 0.8], seg=4, wobble=0.0, mat=WALL)
    pc.hull_box(-130, 130, -130, 130, 0, 3)
    return pc.finish("Interior_Furniture")


def make_brazier(name="SM_Elf_Int_Brazier"):
    """A marble bowl of glowing embers on three twisting root legs, a ring of gold leaves. R = 40, height 95. Pivot ground."""
    pc = Piece(name)
    for k in range(3):
        a = TAU * k / 3
        c = [Vector((34 * math.cos(a + 0.5 * t), 34 * math.sin(a + 0.5 * t), 4 + 62 * t)) for t in [i / 10 for i in range(11)]]
        braid(pc, c, 5.0, n=2, turns=1.0, sr=4.0, rfn=lambda u: 1.0 - 0.3 * u, phase=a)
    lathe(pc, [(0.1, 62), (26, 62), (36, 72), (40, 84), (37, 85), (33, 74), (0.1, 68)], 28, WALL)
    lathe(pc, [(0.1, 78), (32, 79), (33, 80.5), (0.1, 82)], 20, GLASS)
    for k in range(12):
        a = TAU * k / 12
        leaf_cluster(pc, (40 * math.cos(a), 40 * math.sin(a), 84), (math.cos(a) * 0.8, math.sin(a) * 0.8, 0.5), count=1, size=9, spread=0.2)
    pc.hull_box(-40, 40, -40, 40, 0, 90)
    return pc.finish("Interior_Furniture")


# ---------------------------------------------------------------- lamps
def make_chandelier(name="SM_Elf_Int_Chandelier_Ring"):
    """A braided ring of six glowing pods hung on three strands. Pivot at the ceiling, hangs down 190. R = 70."""
    pc = Piece(name)
    R, zc = 70.0, -150.0
    ring = [(R * math.cos(TAU * i / 40), R * math.sin(TAU * i / 40), zc) for i in range(41)]
    braid(pc, ring, 5.0, n=3, turns=16, sr=4.0)
    for k in range(3):
        a = TAU * (k + 0.2) / 3
        tube(pc, [(0, 0, -4), (R * 0.4 * math.cos(a), R * 0.4 * math.sin(a), -70), (R * math.cos(a), R * math.sin(a), zc)], [3, 2.4, 3], seg=6)
    block(pc, METAL, (0, 0, -4), (16, 16, 8), bevel=3.0, lump=0.3, res=4)
    for k in range(6):
        a = TAU * k / 6
        lamp_pod(pc, (R * math.cos(a), R * math.sin(a), zc + 6), 0.85)
        leaf_cluster(pc, (R * math.cos(a), R * math.sin(a), zc - 4), (math.cos(a) * 0.4, math.sin(a) * 0.4, -1), count=3, size=10)
    pc.hull_box(-6, 6, -6, 6, -16, 0)
    return pc.finish("Interior_Lamps")


def make_lamp_hanging(name="SM_Elf_Int_Lamp_Hanging"):
    """One pod lantern on a twisted cord. Pivot at the ceiling, hangs down 120."""
    pc = Piece(name)
    braid(pc, line_pts((0, 0, 0), (0, 0, -70), 8), 2.5, n=2, turns=3, sr=2.2)
    block(pc, METAL, (0, 0, -2), (10, 10, 5), bevel=2.0, lump=0.2, res=4)
    lamp_pod(pc, (0, 0, -120), 1.0)
    leaf_cluster(pc, (0, 0, -68), (0, 0, -1), count=3, size=9)
    pc.hull_box(-10, 10, -10, 10, -120, 0)
    return pc.finish("Interior_Lamps")


def make_sconce(name="SM_Elf_Int_Sconce"):
    """A curled root bracket holding a pod lantern, to hang on a wall (pivot on the wall face, projects along +y, 170 up)."""
    pc = Piece(name)
    c = [Vector((0, 0, 160)), Vector((0, 8, 166)), Vector((0, 24, 178)), Vector((0, 38, 172)), Vector((0, 40, 160))]
    braid(pc, c, 3.6, n=2, turns=2, sr=3.0)
    tube(pc, [(0, 0, 130), (0, 4, 150), (0, 8, 166)], [3, 3, 3], seg=6)
    block(pc, METAL, (0, 2, 150), (14, 5, 22), bevel=2.0, lump=0.2, res=6)
    lamp_pod(pc, (0, 40, 112), 0.7)
    tube(pc, [(0, 40, 160), (0, 40, 143)], [1.4, 1.4], seg=5)
    pc.hull_box(-8, 8, 0, 50, 100, 190)
    return pc.finish("Interior_Lamps")


def make_lamp_floor(name="SM_Elf_Int_Lamp_Floor"):
    """A tall twisted sapling holding a glowing pod in a curl of branches. Height 170. Pivot ground."""
    pc = Piece(name)
    braid(pc, line_pts((0, 0, 0), (0, 0, 130), 20), 6.0, n=3, turns=1.6, sr=3.6, rfn=lambda u: 1.0 + 0.8 * max(0, 1 - u / 0.15) ** 2)
    for k in range(3):
        a = TAU * k / 3 + 0.4
        tube(pc, [(0, 0, 124), (14 * math.cos(a), 14 * math.sin(a), 140), (20 * math.cos(a), 20 * math.sin(a), 162), (6 * math.cos(a), 6 * math.sin(a), 176)], [3, 2.6, 2.2, 1.4], seg=5)
    lamp_pod(pc, (0, 0, 126), 1.1)
    leaf_cluster(pc, (0, 0, 176), (0, 0, 1), count=5, size=12)
    for k in range(4):
        a = TAU * k / 4
        tube(pc, [(8 * math.cos(a), 8 * math.sin(a), 6), (22 * math.cos(a), 22 * math.sin(a), 2)], [5, 2.5], seg=6)
    pc.hull_box(-10, 10, -10, 10, 0, 175)
    return pc.finish("Interior_Lamps")


# ---------------------------------------------------------------- planters, drapes
def make_planter_hanging(name="SM_Elf_Int_Planter_Hanging"):
    """A woven root bowl full of ferns on three cords, vines trailing. Pivot at the ceiling, hangs down 190."""
    pc = Piece(name)
    rng = pc.rng
    for k in range(3):
        a = TAU * k / 3
        tube(pc, [(0, 0, -2), (14 * math.cos(a), 14 * math.sin(a), -50), (26 * math.cos(a), 26 * math.sin(a), -110)], [2.6, 2.0, 2.6], seg=5)
    for k in range(7):
        z = -128 - k * 4
        r = 20 + 3.5 * math.sin(k / 6 * math.pi)
        ph = rng.uniform(0, TAU)
        tube(pc, [((r + 1.8 * math.sin(7 * TAU * i / 32 + k)) * math.cos(TAU * i / 32 + ph), (r + 1.8 * math.sin(7 * TAU * i / 32 + k)) * math.sin(TAU * i / 32 + ph), z) for i in range(33)], [2.4] * 33, seg=5, wobble=0.08)
    lathe(pc, [(0.1, -156), (16, -156), (24, -128), (0.1, -128)], 20, TIM)
    for k in range(7):
        a = rng.uniform(0, TAU)
        r = rng.uniform(0, 14)
        leaf_cluster(pc, (r * math.cos(a), r * math.sin(a), -126), (math.cos(a) * 0.6, math.sin(a) * 0.6, 1), count=6, size=14, spread=1.4)
    for k in range(5):
        a = TAU * k / 5
        vine(pc, (26 * math.cos(a), 26 * math.sin(a), -136), rng.uniform(35, 65), rng)
    block(pc, METAL, (0, 0, -3), (12, 12, 6), bevel=2.0, lump=0.2, res=4)
    pc.hull_box(-26, 26, -26, 26, -160, 0)
    return pc.finish("Interior_Planters")


def make_planter_floor(name="SM_Elf_Int_Planter_Floor_Large"):
    """A marble tub with a small twisted tree (flowering). R = 45, height 210. Pivot ground."""
    pc = Piece(name)
    rng = pc.rng
    lathe(pc, [(0.1, 0), (34, 0), (42, 8), (46, 40), (44, 52), (41, 52), (42, 42), (38, 12), (0.1, 46)], 28, WALL, flute=(14, 0.04))
    tube(pc, [(46 * math.cos(TAU * i / 40), 46 * math.sin(TAU * i / 40), 33 + 1.4 * math.sin(i)) for i in range(41)], [3.0] * 41, seg=6, mat=METAL, wobble=0.0)
    braid(pc, line_pts((0, 0, 40), (0, 0, 120), 16), 8.0, n=3, turns=1.3, sr=5.0, rfn=lambda u: 1.0 + 0.5 * max(0, 1 - u / 0.2) ** 2)
    for k in range(5):
        a = TAU * k / 5 + 0.2
        c = [Vector((0, 0, 110)), Vector((18 * math.cos(a), 18 * math.sin(a), 140)), Vector((44 * math.cos(a), 44 * math.sin(a), 170)), Vector((58 * math.cos(a), 58 * math.sin(a), 188))]
        tube(pc, c, [4.4, 3.4, 2.6, 1.6], seg=6, wobble=0.15)
        leaf_cluster(pc, c[-1], (math.cos(a) * 0.5, math.sin(a) * 0.5, 1), count=14, size=20, spread=1.3)
        for _ in range(3):
            q = c[-1] + Vector((rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(-6, 10)))
            block(pc, BAN, q, (5, 5, 5), bevel=2.0, lump=0.5, res=4)
    leaf_cluster(pc, (0, 0, 52), (0, 0, 1), count=12, size=16, spread=1.4)
    pc.hull_box(-46, 46, -46, 46, 0, 54)
    return pc.finish("Interior_Planters")


def make_vine_curtain(name="SM_Elf_Int_Vine_Curtain"):
    """A curtain of hanging vines for doorways and balconies, 200 wide. Pivot at the top (ceiling), hangs 260."""
    pc = Piece(name)
    rng = pc.rng
    braid(pc, line_pts((-100, 0, -4), (100, 0, -4), 20), 4.0, n=2, turns=5, sr=3.2)
    for i in range(26):
        x = -96 + i * 7.7 + rng.uniform(-2, 2)
        vine(pc, (x, rng.uniform(-3, 3), -6), rng.uniform(120, 260), rng, sway=6.0)
    pc.hull_box(-100, 100, -6, 6, -6, 0)
    return pc.finish("Interior_Planters")


def make_banner_hanging(name="SM_Elf_Int_Banner_Hanging"):
    """A long cloth banner on a braided rod with two hanging cords. 100 wide, 260 long. Pivot at the ceiling."""
    pc = Piece(name)
    braid(pc, line_pts((-60, 0, -30), (60, 0, -30), 14), 3.5, n=2, turns=5, sr=3.2)
    for sx in (-1, 1):
        tube(pc, [(sx * 40, 0, 0), (sx * 40, 0, -30)], [1.6, 1.6], seg=5)
        leaf_cluster(pc, (sx * 62, 0, -30), (sx, 0, 0.2), count=3, size=10)
    for i in range(18):
        z0, z1 = -34 - i * 14, -34 - (i + 1) * 14
        w = 100 if i < 13 else 100 * (18 - i) / 5
        sw = 2.2 * math.sin(i * 0.5)
        box(pc, (-w / 2, -1.2 + sw, z1), (w / 2, 1.2 + sw, z0), BAN)
        if i in (3, 4, 5):
            box(pc, (-w / 2 + 12, -1.8 + sw, z1 + 2), (w / 2 - 12, 1.8 + sw, z0 - 2), METAL)
    pc.hull_box(-60, 60, -4, 4, -270, 0)
    return pc.finish("Interior_Lamps")


# ---------------------------------------------------------------- build, export, preview
def rename_materials():
    """Slots follow the interior set already on Gabe's PC: M_ElfInt_<Wall|Floor|Timber|Stone|Metal|Fabric|Fur|Pottery|Glow|
    Foliage|Straw|Trim>. Used here: Wall, Floor (the ROOF slot index), Timber, Metal, Foliage, Fabric, Glow."""
    names = ["M_ElfInt_Wall", "M_ElfInt_Floor", "M_ElfInt_Timber", "M_ElfInt_Metal", "M_ElfInt_Foliage", "M_ElfInt_Fabric", "M_ElfInt_Glow"]
    old = list(E.MATS)
    for o, n in zip(old, names):
        m = bpy.data.materials.get(o)
        if m:
            m.name = n
    # the floor stand-in looks like polished pale wood, not roof tiles
    m = bpy.data.materials["M_ElfInt_Floor"]
    bpy.data.materials.remove(m)
    E.material("M_ElfInt_Floor", [(0.30, (0.20, 0.14, 0.08)), (0.55, (0.45, 0.33, 0.20)), (0.80, (0.66, 0.54, 0.38))], 7.0, 0.5, 0.5, stretch=(0.3, 3, 1), detail=12, wear=0.2)
    bpy.data.materials.remove(bpy.data.materials["M_ElfInt_Fabric"])
    E.material("M_ElfInt_Fabric", [(0.30, (0.20, 0.24, 0.12)), (0.55, (0.46, 0.40, 0.22)), (0.80, (0.74, 0.66, 0.46))], 9.0, 0.95, 0.4, detail=10, wear=0.1)
    E.MATS[:] = names


def build_all(only=None):
    jobs = [
        ("SM_Elf_Int_Wall_Straight", lambda: make_wall("SM_Elf_Int_Wall_Straight", "plain")),
        ("SM_Elf_Int_Wall_Window", lambda: make_wall("SM_Elf_Int_Wall_Window", "window")),
        ("SM_Elf_Int_Wall_Door", lambda: make_wall("SM_Elf_Int_Wall_Door", "door")),
        ("SM_Elf_Int_Wall_BigWindow", lambda: make_wall("SM_Elf_Int_Wall_BigWindow", "bigwindow")),
        ("SM_Elf_Int_Wall_Niche", lambda: make_wall("SM_Elf_Int_Wall_Niche", "niche")),
        ("SM_Elf_Int_Wall_Bookshelf", lambda: make_wall("SM_Elf_Int_Wall_Bookshelf", "shelf")),
        ("SM_Elf_Int_Partition_Straight", lambda: make_partition("SM_Elf_Int_Partition_Straight")),
        ("SM_Elf_Int_Partition_Door", lambda: make_partition("SM_Elf_Int_Partition_Door", True)),
        ("SM_Elf_Int_Corner_Post", make_corner_post),
        ("SM_Elf_Int_Trunk_Lining_Base", lambda: make_trunk_lining("SM_Elf_Int_Trunk_Lining_Base", "base")),
        ("SM_Elf_Int_Trunk_Lining_Door", lambda: make_trunk_lining("SM_Elf_Int_Trunk_Lining_Door", "door")),
        ("SM_Elf_Int_Trunk_Lining_Mid", lambda: make_trunk_lining("SM_Elf_Int_Trunk_Lining_Mid", "mid")),
        ("SM_Elf_Int_Floor_Plank_400", make_floor_plank),
        ("SM_Elf_Int_Floor_Marble_400", make_floor_marble),
        ("SM_Elf_Int_Ceiling_Beams_400", make_ceiling_beams),
        ("SM_Elf_Int_Ceiling_Vault_400", make_ceiling_vault),
        ("SM_Elf_Int_Trunk_Ceiling_Dome", make_trunk_dome),
        ("SM_Elf_Int_Stairs_Straight_200", make_stairs_int),
        ("SM_Elf_Int_Balustrade_400", make_balustrade),
        ("SM_Elf_Int_Door_Leaf", make_door_leaf),
        ("SM_Elf_Int_Archway_Free", make_archway),
        ("SM_Elf_Int_Table_Long", make_table_long),
        ("SM_Elf_Int_Table_Round", make_table_round),
        ("SM_Elf_Int_Chair", make_chair),
        ("SM_Elf_Int_Stool", make_stool),
        ("SM_Elf_Int_Armchair", make_armchair),
        ("SM_Elf_Int_Daybed", make_daybed),
        ("SM_Elf_Int_Bed", make_bed),
        ("SM_Elf_Int_Chest", make_chest),
        ("SM_Elf_Int_Wardrobe", make_wardrobe),
        ("SM_Elf_Int_Rug_Round", make_rug_round),
        ("SM_Elf_Int_Brazier", make_brazier),
        ("SM_Elf_Int_Chandelier_Ring", make_chandelier),
        ("SM_Elf_Int_Lamp_Hanging", make_lamp_hanging),
        ("SM_Elf_Int_Sconce", make_sconce),
        ("SM_Elf_Int_Lamp_Floor", make_lamp_floor),
        ("SM_Elf_Int_Planter_Hanging", make_planter_hanging),
        ("SM_Elf_Int_Planter_Floor_Large", make_planter_floor),
        ("SM_Elf_Int_Vine_Curtain", make_vine_curtain),
        ("SM_Elf_Int_Banner_Hanging", make_banner_hanging),
    ]
    for tag, Rr in (("12m", 565.0), ("16m", 765.0)):  # linings for the bigger hollow trees (8 m = the ones above, R 365)
        for kind in ("Base", "Door", "Mid"):
            jobs.append((f"SM_Elf_Int_Trunk_Lining_{kind}_{tag}", lambda k=kind, t=tag, r=Rr: make_trunk_lining(f"SM_Elf_Int_Trunk_Lining_{k}_{t}", k.lower(), r)))
        jobs.append((f"SM_Elf_Int_Trunk_Ceiling_Dome_{tag}", lambda t=tag, r=Rr: make_trunk_dome(f"SM_Elf_Int_Trunk_Ceiling_Dome_{t}", r)))
    for name, fn in jobs:
        if only and not any(o in name for o in only):
            continue
        print("BUILD", name, flush=True)
        fn()


def render_room(path, res=(2400, 1500), samples=48):
    """One assembled 800 x 800 room: floors, two walls (one window, one door), vault bay, furniture, lights."""
    sc = bpy.context.scene
    by = {n: ob for _, n, ob, _h in E.PIECES}
    for ob in by.values():
        if ob.name in sc.collection.objects:
            sc.collection.objects.unlink(ob)

    def put(name, x, y, z=0.0, rz=0.0):
        if name not in by:
            return
        cp = by[name].copy()
        sc.collection.objects.link(cp)
        cp.location = (x, y, z)
        cp.rotation_euler = (0, 0, math.radians(rz))
        return cp

    N = lambda s: "SM_Elf_Int_" + s
    for x in (-200, 200):
        for y in (-200, 200):
            put(N("Floor_Plank_400"), x, y)
    put(N("Floor_Marble_400"), 600, -200)
    put(N("Floor_Marble_400"), 600, 200)
    put(N("Wall_BigWindow"), -200, -400)
    put(N("Wall_Door"), 200, -400)
    put(N("Armchair"), -330, 120, rz=-90)
    put(N("Daybed"), -200, -330)
    put(N("Wall_Bookshelf"), -400, -200, rz=-90)
    put(N("Wall_Window"), -400, 200, rz=-90)
    put(N("Corner_Post"), -400, -400)
    put(N("Corner_Post"), 400, -400)
    put(N("Corner_Post"), -400, 400)
    put(N("Wall_Niche"), 400, -200, rz=90)
    put(N("Ceiling_Vault_400"), -200, -200, G)
    put(N("Ceiling_Vault_400"), 200, -200, G)
    put(N("Chandelier_Ring"), -200, -200, G + 190)
    put(N("Table_Long"), 40, -90, rz=0)
    for x in (-40, 40, 120):
        put(N("Chair"), x, -165, rz=0) if x != 120 else put(N("Chair"), x, -165)
    put(N("Chair"), -30, 20, rz=180)
    put(N("Chair"), 50, 20, rz=180)
    put(N("Rug_Round"), 40, -90, 0.2)
    put(N("Bed"), 150, 300, rz=0)
    put(N("Wardrobe"), 370, 250, rz=90)
    put(N("Chest"), 260, 330)
    put(N("Brazier"), 300, -300)
    put(N("Planter_Floor_Large"), -330, -330)
    put(N("Lamp_Floor"), 120, 120)
    put(N("Stool"), -140, 40)
    put(N("Table_Round"), -250, 10)
    put(N("Sconce"), 260, -380 + 18)
    put(N("Banner_Hanging"), 0, -380, 400, rz=0)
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
    bg.inputs["Color"].default_value = (0.40, 0.50, 0.75, 1)
    bg.inputs["Strength"].default_value = 0.9
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.color, sun.data.angle = 4.2, (1.0, 0.86, 0.68), math.radians(3)
    sun.rotation_euler = (math.radians(38), math.radians(8), math.radians(-120))
    sc.collection.objects.link(sun)
    for pos in ((0, 0, 330), (-200, -200, 260), (250, 200, 300)):  # warm interior fill
        l = bpy.data.objects.new("pt", bpy.data.lights.new("pt", "POINT"))
        l.data.energy, l.data.color, l.data.shadow_soft_size = 140000, (1.0, 0.72, 0.42), 30
        l.location = pos
        sc.collection.objects.link(l)
    gm = bpy.data.meshes.new("ground")
    gb = bmesh.new()
    vs = [gb.verts.new(p) for p in ((-3000, -3000, -26), (3000, -3000, -26), (3000, 3000, -26), (-3000, 3000, -26))]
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
    cam.data.lens = 24
    cam.data.clip_end = 100000
    cam.location = (330, 1000, 760)
    tgt = Vector((70, -120, 130))
    d = tgt - Vector(cam.location)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = path
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv
    args = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    fbx_dir, render_dir = args[0], args[1]
    os.makedirs(render_dir, exist_ok=True)
    E.reset_scene()
    E.make_materials()
    rename_materials()
    only = os.environ.get("ELF_ONLY")
    if os.environ.get("ELF_ROOM"):  # just the room picture: build only what it uses, no export
        build_all(["Floor_", "Wall_Window", "Wall_Door", "Wall_Bookshelf", "Wall_Niche", "Corner_Post", "Ceiling_Vault", "Chandelier",
                   "Table_", "Chair", "Armchair", "Daybed", "Wall_BigWindow", "Rug", "Bed", "Wardrobe", "Chest", "Brazier", "Planter_Floor", "Lamp_Floor", "Stool", "Sconce", "Banner"])
        render_room(os.path.join(render_dir, "elf_interior_room.png"), samples=int(os.environ.get("ELF_SAMPLES", 48)))
        return
    build_all(only.split(",") if only else None)
    E.export_all(fbx_dir)
    if len(args) > 2 and args[2] == "norender":
        return
    N = lambda s: "SM_Elf_Int_" + s
    # the preview camera looks from -y, so turn the walls round to show their ROOM side (+y) to it
    for cat, nm, ob, _h in E.PIECES:
        if nm.startswith(("SM_Elf_Int_Wall_", "SM_Elf_Int_Partition_")):
            ob.data.transform(Matrix.Rotation(math.pi, 4, "Z"))
    layout = [
        [[N("Wall_Straight"), N("Ceiling_Beams_400")], [N("Wall_Window"), N("Ceiling_Vault_400")], N("Wall_Door"), N("Wall_BigWindow"), N("Wall_Niche"), N("Wall_Bookshelf"), N("Partition_Straight"), N("Partition_Door"), N("Corner_Post")],
        [N("Trunk_Lining_Base"), N("Trunk_Lining_Door"), [N("Trunk_Lining_Mid"), N("Trunk_Ceiling_Dome")]],
        [N("Floor_Plank_400"), N("Floor_Marble_400"), N("Stairs_Straight_200"), N("Balustrade_400"), N("Door_Leaf"), N("Archway_Free")],
        [N("Table_Long"), N("Table_Round"), N("Chair"), N("Stool"), N("Armchair"), N("Daybed"), N("Bed"), N("Chest"), N("Wardrobe"), N("Rug_Round"), N("Brazier")],
        [[N("Floor_Plank_400"), N("Chandelier_Ring")], N("Lamp_Hanging"), N("Sconce"), N("Lamp_Floor"), N("Planter_Hanging"), N("Planter_Floor_Large"), N("Vine_Curtain"), N("Banner_Hanging")],
    ]
    res = tuple(int(v) for v in os.environ.get("ELF_RES", "2600x2000").split("x"))
    tilt, samples = float(os.environ.get("ELF_TILT", 58)), int(os.environ.get("ELF_SAMPLES", 32))
    orig = {ob.name for _, _, ob, _h in E.PIECES}
    bands = ((0, 1), (2,), (3, 4))
    zooms = (1.3, 1.25, 1.0)
    if only:  # quick test: every piece built, in one row
        layout = [[nm for _, nm, _o, _h in E.PIECES]]
        bands = ((0,),)
    for bi, rows in enumerate(bands):
        os.environ["ELF_ZOOM"] = str(zooms[bi] if not only else 1.0)
        for o in list(bpy.context.scene.objects):
            if o.name not in orig:
                bpy.data.objects.remove(o)
        for _, _, ob, _h in E.PIECES:
            if ob.name not in bpy.context.scene.collection.objects:
                bpy.context.scene.collection.objects.link(ob)
        E.render_layout(os.path.join(render_dir, "elf_interior_sheet_%d.png" % (bi + 1)), [layout[r] for r in rows], res=res, tilt=tilt, samples=samples)
    for o in list(bpy.context.scene.objects):
        if o.name not in orig:
            bpy.data.objects.remove(o)
    if only:
        return
    for cat, nm, ob, _h in E.PIECES:  # the room is built from the walls as exported (room side +y)
        if nm.startswith(("SM_Elf_Int_Wall_", "SM_Elf_Int_Partition_")):
            ob.data.transform(Matrix.Rotation(math.pi, 4, "Z"))
    render_room(os.path.join(render_dir, "elf_interior_room.png"), samples=samples * 2)


if __name__ == "__main__":
    main()
