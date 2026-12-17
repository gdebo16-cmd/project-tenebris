"""
Elf GROVE set: exterior buildings in the shape language of the elf interior kit (Gabe 2026-12-16: "cut back on the
circular design and focus more on the roofing the interior pieces use, and that general style and shape").

Square 400 bays: branch pillars on the grid corners that grow up into an open rib-web vault with glass panels (the
interior kit's Ceiling_Vault_Web roof, seen from outside), grown marble walls with the interior kit's sculpted tracery
windows, doors and arcades, web gables to close a row of vaults, and a lattice web spire for towers.

The walls are SCULPTED: strands and core are melted into one surface (voxel remesh + smoothing, elf_kit.sculpt_fuse),
and every strand is placed by its index and grown past the top and bottom, so walls stacked every 400 join without a
seam. No skirting or moulding ropes (they made each level read as a separate band).

Needs elf_kit.py (this folder) and tools/kits/interiors/elf/elf_interior.py (PR 26) beside it.
Run:  python elf_grove.py <fbx dir> <render dir> [norender]      ELF_ONLY=Wall,Spire builds a few.

Grid and pivots (1 unit = 1 cm):
  Grove_Wall_*      400 wide, 400 tall, 44 thick, centred on x, wall centre y = 0, OUTSIDE faces -Y, room side +Y.
  Grove_Pillar_*    on the 400 grid corners, pivot = trunk centre on the floor. _Base has roots, _Mid stacks, _Branch
                    is the top storey (or a one-storey hall) and grows into the vault ribs.
  Grove_Roof_Web_400   one 400 x 400 bay, spring line z = 0: set it at z = 400 on the walls.
  Grove_Gable_Web_400  closes the open end of a row of web vaults, along x like a wall, set at z = 400.
  Grove_Spire_Web_400  a lattice spire over one 400 x 400 bay, set at z = 400 (or 800...).
Slots as the rest of the elf kit: M_Elf_Wall (marble), Roof, Timber, Metal (gold), Foliage, Banner, Glass.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "interiors", "elf")))

import bpy
from mathutils import Matrix, Vector

import elf_kit as E
import elf_interior as EI
from elf_kit import (G, TAU, WALL, TIM, METAL, FOLI, GLASS, Piece, Line, tube, braid, block, box, wedge, leaf_cluster,
                     lathe, line_pts, arch_top, make_open, finial)

SEAM = 40.0
VOXEL = float(os.environ.get("ELF_VOXEL", 2.4))


# ---------------------------------------------------------------- sculpted grown wall (both faces)
def strands(pc, loop, H, T, ops, gap, side_seed, rad_lo=6.0, rad_hi=12.5):
    """Flowing strands over one face, each placed and shaped by its index alone (seamless when stacked)."""
    L = loop.L

    def signed(s, c):
        return s - c

    def clamp(s, z, rad, sb):
        for o in ops:
            d = s - o["s"]
            clear = rad + 22
            if abs(d) < o["half"] + clear:
                top = arch_top(min(abs(d), o["half"] - 0.01), o["half"], o["spring"], o["rk"])
                if o["sill"] - clear < z < top + clear:
                    side = 1 if sb - o["s"] >= 0 else -1
                    return o["s"] + side * (o["half"] + clear + abs(d) / o["half"] * 8)
        return s

    ns = int(L / gap)
    rows = 40
    ext = int(round(SEAM / (H / rows)))
    for k in range(ns):
        sr = random.Random(side_seed * 100003 + k * 7919)
        s_base = L * (k + 0.5 + sr.uniform(-0.3, 0.3)) / ns
        amp, ph = sr.uniform(10, 34), sr.uniform(0, TAU)
        cyc = sr.choice((1, 1, 2))
        rad0 = sr.uniform(rad_lo, rad_hi)
        zs = [H * j / rows for j in range(-ext, rows + ext + 1)]
        ss = [s_base + amp * math.sin(TAU * cyc * z / H + ph) - amp * math.sin(ph) for z in zs]
        for _ in range(3):
            ss = [clamp(sv, z, rad0, s_base) for sv, z in zip(ss, zs)]
            ss = [ss[0]] + [(ss[j - 1] + 2 * ss[j] + ss[j + 1]) / 4 for j in range(1, len(ss) - 1)] + [ss[-1]]
        ss = [min(max(clamp(sv, z, rad0 * 0.4, s_base), rad0 * 0.6), L - rad0 * 0.6) for sv, z in zip(ss, zs)]
        pts, rad = [], []
        for sv, z in zip(ss, zs):
            p, nn = loop.pn(sv)
            r = rad0 * (1 + 0.24 * math.sin(TAU * 2 * z / H + k))
            off = T / 2 - 6 + r * 0.55 + 3.0 * math.sin(TAU * z / H + k * 0.7)
            pts.append((p[0] + nn[0] * off, p[1] + nn[1] * off, z))
            rad.append(r)
        tube(pc, pts, rad, seg=10, wobble=0.0)


def grove_wall(pc, W, H, T, ops, out_ops=None, gap=24.0):
    """A sculpted grown wall, both faces, openings framed by the interior kit's grown ribs and tracery."""
    rng = pc.rng
    inner, outer = Line(W, 1), Line(W, -1)
    out_ops = out_ops if out_ops is not None else [dict(o, kind="outer") for o in ops]
    o_out = [dict(o, s=W - o["s"]) for o in out_ops]  # the outside face runs the other way along x
    f0 = E.face_mark(pc)
    opn = make_open(inner, ops)
    N = max(8, int(W / 8.0))
    for i in range(N):  # core, grown past top and bottom; cut later
        s0, s1 = W * i / N, W * (i + 1) / N
        o = opn((s0 + s1) / 2)
        spans = [(-SEAM, H + SEAM)] if not o else ([(-SEAM, o[0])] if o[0] > 1 else []) + [(o[1], H + SEAM)]
        for za, zb in spans:
            if zb - za > 1:
                wedge(pc, inner, s0, s1, za, zb, -T / 2 + 5, T / 2 - 5, WALL)
    strands(pc, inner, H, T, ops, gap, 1)
    strands(pc, outer, H, T, o_out, gap, 2)
    rng_ = [(f0, E.face_mark(pc))]
    E.sculpt_fuse(pc, rng_, 0.0, H, voxel=VOXEL, ratio=0.22)
    for o in ops:
        EI.frame(pc, inner, dict(o, kind="outer") if o["kind"] == "door" else o, T, rng)
        if o["kind"] == "door":  # threshold stone (the interior frame's sprout above the door is left out)
            p, nn = inner.pn(o["s"])
            block(pc, WALL, (p[0], 0, 3), (o["half"] * 2 + 8, T + 8, 6), bevel=2.0, lump=0.4, res=20, chips=0.5)
    for o in o_out:
        EI.frame(pc, outer, o, T, rng)
        if o["kind"] == "outer" and o["sill"] > 0:  # outside: a deep marble sill with trailing leaves
            p, nn = outer.pn(o["s"])
            block(pc, WALL, (p[0], -(T / 2 + 6), o["sill"] - 5), (o["half"] * 2 + 30, 24, 9), bevel=2.5, lump=0.4, res=20, chips=0.5)
    EI.straight_hulls(pc, ops, W, H, T)


WALL_KINDS = {
    "Plain": [],
    "Window": [dict(EI.LANCET, s=G * 0.3), dict(EI.LANCET, s=G * 0.7)],
    "Window_Grand": [dict(s=G * 0.5, half=112, spring=262, rk=0.55, sill=34, kind="bigwindow", lights=6)],
    "Window_Pair": [dict(s=G * 0.27, half=68, spring=245, rk=0.75, sill=50, kind="bigwindow", lights=3),
                    dict(s=G * 0.73, half=68, spring=245, rk=0.75, sill=50, kind="bigwindow", lights=3)],
    "Door": [dict(s=G / 2, half=62, spring=200, rk=1.4, sill=0, kind="door")],
    "Door_Grand": [dict(s=G / 2, half=92, spring=240, rk=0.8, sill=0, kind="door")],
    "Door_Balcony": [dict(s=G / 2, half=88, spring=238, rk=0.7, sill=0, kind="door")],
    "Plain_200": [],
    "Window_200": [dict(s=100.0, half=52, spring=240, rk=0.9, sill=60, kind="bigwindow", lights=2)],
    "Arcade": [dict(s=G * 0.27, half=66, spring=225, rk=1.05, sill=0, kind="door"), dict(s=G * 0.73, half=66, spring=225, rk=1.05, sill=0, kind="door")],
}


def make_wall(kind):
    pc = Piece("SM_Elf_Grove_Wall_" + kind)
    ops = WALL_KINDS[kind]
    W = 200.0 if kind.endswith("_200") else float(G)
    out = []
    for o in ops:  # tracery is drawn from the inside; the outside gets the grown frame (and the door its threshold)
        out.append(dict(o, kind="outer"))
    grove_wall(pc, W, float(G), 44.0, [dict(o, kind="tracery") if o["kind"] == "bigwindow" else o for o in ops], out, gap=24.0)
    for o in ops:
        if o["kind"] == "bigwindow":
            x = W / 2 - o["s"]
            pc.push(Matrix.Translation((x, 0, 0)))
            EI.sculpted_tracery(pc, o["half"], o["sill"], o["spring"], o["rk"], y=0.0, lights=o.get("lights", 4))
            pc.pop()
    return pc.finish("Grove_Walls")


# ---------------------------------------------------------------- pillars that grow into the vault
def trunk(pc, H, R=24.0, roots=False, flare_top=False, rng=None):
    def rf(u):
        f = 1.0
        if roots:
            f += 1.3 * max(0.0, 1 - u / 0.14) ** 2
        if flare_top:
            f += 0.28 * max(0.0, (u - 0.8) / 0.2) ** 2
        return f
    braid(pc, line_pts((0, 0, 0), (0, 0, H), 46), R, n=7, turns=2.0, sr=R * 0.36, rfn=rf, phase=0.3, seg=9)
    if roots:
        for k in range(9):  # roots that spread low and sink into the soil (no horns)
            a = TAU * (k + rng.uniform(-0.25, 0.25)) / 9
            ln = rng.uniform(55, 85)
            pts, rad = [], []
            for i in range(12):
                t = i / 11
                r = R * 1.1 + ln * t
                pts.append((r * math.cos(a + 0.2 * t), r * math.sin(a + 0.2 * t), 34 * (1 - t) ** 1.6 - 9 * t ** 2))
                rad.append(7.5 * (1 - t) ** 0.7 + 1.2)
            tube(pc, pts, rad, seg=8, wobble=0.1)


def make_pillar(kind):
    pc = Piece("SM_Elf_Grove_Pillar_" + kind)
    rng = pc.rng
    S, H, R = G / 2, float(G), 24.0
    if not kind.startswith("Branch"):
        trunk(pc, H, R, roots=(kind == "Base"), rng=rng)
        pc.hull_box(-30, 30, -30, 30, 0, H)
        return pc.finish("Grove_Pillars")
    trunk(pc, H, R, roots=(kind == "Branch_Base"), flare_top=True, rng=rng)
    for ang in range(0, 360, 45):  # a capital: eight strands peel from the trunk and rise to carry the roof's ribs
        th = math.radians(ang)
        d = Vector((math.cos(th), math.sin(th), 0))
        pts, rad = [], []
        for i in range(9):
            u = i / 8
            pts.append(d * (R * (0.9 + 0.55 * u ** 1.6)) + Vector((0, 0, H - 110 + 108 * u)))
            rad.append(10.0 - 2.0 * u)
        tube(pc, pts, rad, seg=8, wobble=0.0)
    pc.hull_box(-30, 30, -30, 30, 0, H)
    return pc.finish("Grove_Pillars")


# ---------------------------------------------------------------- roofs
def make_roof_web():
    """The interior kit's branch-web vault (Ceiling_Vault_Web_400) as a roof: the same grown ribs, arches, diagonals
    and wavering net, over a continuous skin of glass (a glasshouse grown from the trees). Spring line z = 0."""
    pc = Piece("SM_Elf_Grove_Roof_Web_400")
    rng = pc.rng
    S, rk = G / 2, 0.55

    def zx(u):
        return arch_top(min(abs(u), S - 0.5), S, 0.0, rk)

    f = lambda x, y: max(zx(x), zx(y))
    for sgn in (-1, 1):  # edge arches
        braid(pc, [(sgn * S, y, f(sgn * S, y) - 8) for y in [-S + G * i / 24 for i in range(25)]], 6.5, n=3, turns=5, sr=5.2, phase=sgn)
        braid(pc, [(x, sgn * S, f(x, sgn * S) - 8) for x in [-S + G * i / 24 for i in range(25)]], 6.5, n=3, turns=5, sr=5.2, phase=sgn + 1)
    for sx in (-1, 1):  # diagonals
        braid(pc, [(-S + G * i / 24, sx * (-S + G * i / 24), f(-S + G * i / 24, sx * (-S + G * i / 24)) + 4) for i in range(25)], 7.0, n=3, turns=5, sr=5.4, phase=sx * 2)
    for t, c in enumerate([-100, 0, 100] * 2):  # a wavering net of cross ribs on top of the glass
        horiz = t < 3
        ph = rng.uniform(0, TAU)
        pts = []
        for i in range(25):
            u = -S + G * i / 24
            w = c + 14 * math.sin(u * 0.035 + ph)
            x, y = (u, w) if horiz else (w, u)
            pts.append((x, y, f(x, y) + 3))
        braid(pc, pts, 3.6, n=2, turns=6, sr=3.2, phase=t)
    for k in range(4):  # curved secondary ribs sweeping across the cells
        a0 = TAU * k / 4 + 0.4
        pts = []
        for i in range(21):
            t = i / 20
            r = 170 * math.sin(t * math.pi) * 0.9 + 10
            ang = a0 + t * 1.5
            x, y = r * math.cos(ang) * (1 - 0.15 * t), r * math.sin(ang) * (1 - 0.15 * t)
            pts.append((x, y, f(x, y) + 2))
        braid(pc, pts, 3.0, n=2, turns=5, sr=2.8, phase=k)
    n = 40  # one continuous glass skin following the vault
    og = [[Vector((-S + G * i / n, -S + G * j / n, f(-S + G * i / n, -S + G * j / n) - 1.0)) for j in range(n + 1)] for i in range(n + 1)]
    ig = [[Vector((p.x, p.y, p.z - 2.0)) for p in row] for row in og]
    EI.shell(pc, og, ig, GLASS)
    top = f(0, 0)
    block(pc, METAL, (0, 0, top + 4), (22, 22, 10), bevel=3.0, lump=0.5, res=6)
    finial(pc, top + 6, 8, 70)
    pc.hull_box(-S, S, -S, S, 0, top + 8)
    return pc.finish("Grove_Roofs")


def make_gable_web(variant="Rose"):
    """Closes the open end of a row of web vaults: a marble tympanum under the vault's edge arch, with grown strands
    fanning up from the springing and parting cleanly round a glass window (they never cross it), and a braided cornice
    along the wall top. Along x like a wall; set at z = 400 over a wall. variant: Rose (round rose window) or Vesica
    (a tall pointed-oval window, strands drawn up to the apex)."""
    pc = Piece("SM_Elf_Grove_Gable_Web_400" + ("" if variant == "Rose" else "_" + variant))
    S, rk, T = G / 2, 0.55, 30.0

    def zx(x):
        return arch_top(min(abs(x), S - 0.5), S, 0.0, rk)

    top = zx(0)
    if variant == "Rose":
        ez, er = top * 0.46, top * 0.3

        def hw(z):  # half-width of the window at height z (0 outside)
            d = (z - ez) / er
            return er * math.sqrt(1 - d * d) if abs(d) < 1 else 0.0

        def span(x):
            return (ez - math.sqrt(er * er - x * x), ez + math.sqrt(er * er - x * x)) if abs(x) < er else None
    else:
        ez, ew, eh = top * 0.47, top * 0.17, top * 0.36

        def hw(z):
            d = (z - ez) / eh
            return ew * math.cos(d * math.pi / 2) ** 0.85 if abs(d) < 1 else 0.0

        def span(x):
            if abs(x) >= ew:
                return None
            dz = eh * (2 / math.pi) * math.acos((abs(x) / ew) ** (1 / 0.85))
            return (ez - dz, ez + dz)
    f0 = E.face_mark(pc)

    def column(x0, x1, zb, zt, y0, y1, mat):
        if zt - zb <= 1:
            return
        vs = [pc.v((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (zb, zt)]
        for idx in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
            try:
                pc.bm.faces.new([vs[j] for j in idx]).material_index = mat
            except ValueError:
                pass
        pc.fix_since_mark()

    n = 64  # the slab: the arch outline extruded through the wall, with the window left open
    xs = [-S + G * i / n for i in range(n + 1)]
    glass = []
    for i in range(n):
        x0, x1 = xs[i], xs[i + 1]
        zt = min(zx(x0), zx(x1))
        sp = span((x0 + x1) / 2)
        if sp:
            column(x0, x1, 0.0, sp[0], -T / 2, T / 2, WALL)
            column(x0, x1, sp[1], zt, -T / 2, T / 2, WALL)
            glass.append((x0, x1, sp[0], sp[1]))
        else:
            column(x0, x1, 0.0, zt, -T / 2, T / 2, WALL)
    margin = 16.0
    starts = [(-S + 12 + (G - 24) * (k + 0.5) / 9) for k in range(9)]
    for side_y, y in ((-1, -T / 2), (1, T / 2)):  # strands fan up the slab and part round the window
        for k, x0 in enumerate(starts):
            sides = [-1, 1] if abs(x0) < 20 else [1 if x0 > 0 else -1]
            for sd in sides:
                sr = random.Random(k * 31 + sd * 5 + (7 if side_y < 0 else 3) + (100 if variant != "Rose" else 0))
                xa = x0 + sd * 8 if len(sides) > 1 else x0
                pts, rad = [], []
                conv = 0.45 if variant == "Rose" else 0.75
                for j in range(17):
                    t = j / 16
                    x = xa * (1 - conv * t) + sr.uniform(5, 9) * math.sin(t * 4 + k)
                    z = t * (zx(x) - 12)
                    w = hw(z)
                    if w > 0 and abs(x) < w + margin:  # hug the window on this strand's own side
                        x = sd * (w + margin)
                        z = min(z, zx(x) - 12)
                    pts.append([x, y + side_y * 5, max(z, 0.0)])
                    rad.append(sr.uniform(5.5, 8.0) * (1 - 0.35 * t))
                for _ in range(2):  # smooth the bends round the window
                    pts = [pts[0]] + [[(pts[q - 1][c] + 2 * pts[q][c] + pts[q + 1][c]) / 4 for c in range(3)] for q in range(1, len(pts) - 1)] + [pts[-1]]
                for q in pts:  # smoothing must not pull a strand back over the glass
                    w = hw(q[2])
                    if w > 0 and abs(q[0]) < w + margin - 4:
                        q[0] = sd * (w + margin - 4)
                tube(pc, [tuple(q) for q in pts], rad, seg=9, wobble=0.0)
    E.sculpt_fuse(pc, [(f0, E.face_mark(pc))], 0.0, 1000.0, voxel=VOXEL, ratio=0.25)
    for y, ph in ((-24.0, 0.3), (24.0, 1.3)):  # a braided cornice along the wall top, both faces
        braid(pc, [(x, y, 2) for x in [-S + G * i / 30 for i in range(31)]], 6.0, n=3, turns=7, sr=5.0, phase=ph)
    block(pc, WALL, (0, 0, -2), (G, 46, 8), bevel=2.5, lump=0.5, res=24, chips=0.4)
    for y, ph in ((-T / 2 - 6, 0.0), (T / 2 + 6, 1.0)):  # edge braid following the vault arch
        braid(pc, [(x, y, zx(x) - 6) for x in [-S + G * i / 30 for i in range(31)]], 6.5, n=3, turns=5, sr=5.2, phase=ph)
    for x0, x1, zb, zt in glass:  # glass in the window
        column(x0, x1, zb, zt, -2, 2, GLASS)
    if variant == "Rose":
        for yy in (-T / 2 - 2, T / 2 + 2):  # ring, eight lobes, spokes
            tube(pc, [(er * math.cos(TAU * i / 40), yy, ez + er * math.sin(TAU * i / 40)) for i in range(41)], [4.0] * 41, seg=8, mat=WALL, wobble=0.0)
        for k in range(8):
            a = TAU * k / 8
            cx, cz, r = er * 0.6 * math.cos(a), ez + er * 0.6 * math.sin(a), er * 0.3
            tube(pc, [(cx + r * math.cos(TAU * i / 16), 0, cz + r * math.sin(TAU * i / 16)) for i in range(17)], [2.0] * 17, seg=6, mat=WALL, wobble=0.0)
            tube(pc, [(0, 0, ez), (er * 0.95 * math.cos(a), 0, ez + er * 0.95 * math.sin(a))], [1.8, 1.8], seg=6, mat=WALL, wobble=0.0)
    else:
        outline = [(hw(ez + eh * (2 * i / 40 - 1)), ez + eh * (2 * i / 40 - 1)) for i in range(41)]
        ring = [(x, z) for x, z in outline] + [(-x, z) for x, z in outline[::-1]]
        for yy in (-T / 2 - 2, T / 2 + 2):
            tube(pc, [(x, yy, z) for x, z in ring], [4.0] * len(ring), seg=8, mat=WALL, wobble=0.0)
        tube(pc, [(0, 0, ez - eh + 4), (0, 0, ez + eh - 4)], [2.4, 2.4], seg=6, mat=WALL, wobble=0.0)  # mullion
        for zc in (ez - eh * 0.35, ez + eh * 0.32):  # two round lights and leaf cusps
            r = hw(zc) * 0.62
            for sx in (-1, 1):
                cx = sx * r * 0.85
                tube(pc, [(cx + r * 0.7 * math.cos(TAU * i / 16), 0, zc + r * 0.7 * math.sin(TAU * i / 16)) for i in range(17)], [1.8] * 17, seg=6, mat=WALL, wobble=0.0)
    pc.hull_box(-S, S, -T / 2, T / 2, 0, top)
    return pc.finish("Grove_Roofs")


def make_spire_web():
    """A lattice spire over one 400 x 400 bay: four corner ribs and four face ribs sweep up in an ogee to a needle,
    crossed by two sets of spiralling ribs into a net of lozenges with glass in the cells, gold finial on top."""
    pc = Piece("SM_Elf_Grove_Spire_Web_400")
    rng = pc.rng
    S, Ht = G / 2 + 10, 760.0

    def hw(v):
        return S * (1 - v) ** 1.5 * (1 + 0.32 * math.sin(math.pi * v) ** 1.5)

    def P(u, v, off=0.0):  # u: 0..4 round the square (corners at integers), v: 0..1 up
        u %= 4.0
        side, f = int(u), u - int(u)
        h = hw(v) + off
        corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        a, b = corners[side], corners[(side + 1) % 4]
        x = (a[0] + (b[0] - a[0]) * f) * h
        y = (a[1] + (b[1] - a[1]) * f) * h
        # faces bow out a little so the spire reads as grown, not cut
        bow = 1 + 0.06 * math.sin(math.pi * f) * (1 - v)
        return Vector((x * bow, y * bow, Ht * v))

    M = 34
    for c in range(4):  # corner ribs (strong braids)
        braid(pc, [P(c, j / M) for j in range(M)] + [P(c, 0.985)], 9.0 * 1.0, n=3, turns=3, sr=6.5, phase=c)
    for c in range(4):  # face ribs
        tube(pc, [P(c + 0.5, j / M, 2) for j in range(M)], [7.0 - 4.5 * j / M for j in range(M)], seg=8, wobble=0.05)
    for sgn in (-1, 1):  # spiral ribs crossing into lozenges
        for c in range(8):
            pts = [P(c * 0.5 + sgn * 1.0 * j / M, j / M * 0.92, 3) for j in range(M + 1)]
            tube(pc, pts, [4.2 - 2.4 * j / M for j in range(M + 1)], seg=7, wobble=0.04)
    for v in (0.0, 0.22, 0.44, 0.64):  # ring bands
        ring = [P(4 * i / 64, v, 4) for i in range(65)]
        tube(pc, ring, [6.0 if v == 0 else 3.6] * 65, seg=7, wobble=0.04)
    outer = [[P(4 * i / 64, 0.9 * j / 24, -3) for i in range(65)] for j in range(25)]  # glass skin just inside the ribs
    inner = [[P(4 * i / 64, 0.9 * j / 24, -5) for i in range(65)] for j in range(25)]
    EI.shell(pc, outer, inner, GLASS)
    finial(pc, Ht * 0.97, 12, 200)
    pc.hull_box(-S, S, -S, S, 0, 40)
    return pc.finish("Grove_Roofs")


# ---------------------------------------------------------------- floors, stairs, balconies (several storeys)
def grove_railing(pc, path, h=100.0, post_gap=80.0, z0=0.0):
    """A grown railing with no sprouts: twisted posts capped by small marble knobs, a braided top rail and pointed
    arch balusters."""
    rng = pc.rng
    pts = []
    for a, b in zip(path, path[1:]):
        a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
        n = max(1, round((b - a).length / post_gap))
        for i in range(n):
            pts.append(a.lerp(b, i / n))
    pts.append(Vector((path[-1][0], path[-1][1], 0)))
    for p in pts:
        braid(pc, line_pts((p.x, p.y, z0), (p.x, p.y, z0 + h), 10), 3.2, n=3, turns=1.0, sr=2.6, phase=rng.uniform(0, TAU))
        lathe(pc, [(0.1, -1), (5.5, 0), (6.5, 4), (3.0, 9), (0.1, 12)], 10, WALL, cx=p.x, cy=p.y, z0=z0 + h)
    dense = []
    for a, b in zip(pts, pts[1:]):
        for i in range(6):
            dense.append(a.lerp(b, i / 6) + Vector((0, 0, z0 + h - 2)))
    dense.append(pts[-1] + Vector((0, 0, z0 + h - 2)))
    braid(pc, dense, 3.0, n=2, turns=len(pts) * 1.5, sr=3.0, phase=0.3)
    tube(pc, [p + Vector((0, 0, z0 + 14)) for p in pts], [2.6] * len(pts), seg=6, wobble=0.0)
    for a, b in zip(pts, pts[1:]):
        if (b - a).length > 20:
            tube(pc, E.arch_between(a, b, z0 + 14 + 44, 1.0, 6), [2.0] * 13, seg=6, wobble=0.0)


def marble_slab(pc, x0, x1, y0, y1, n=None):
    """Polished marble flags over an area, top at z = 0, 16 thick."""
    w = G / 8
    x = x0
    while x < x1 - 0.5:
        xb = min(x1, x + w)
        y = y0
        while y < y1 - 0.5:
            yb = min(y1, y + w)
            block(pc, WALL, ((x + xb) / 2, (y + yb) / 2, -8), (xb - x - 1.6, yb - y - 1.6, 16), bevel=1.4, lump=0.18, res=50, chips=0.15)
            y = yb
        x = xb


def floor_ribs(pc, holes=()):
    """Braided ribs under a floor (seen from the storey below): two diagonals and a ring of edge ribs."""
    S = G / 2
    for sx in (-1, 1):
        braid(pc, line_pts((-S + 10, sx * (-S + 10), -24), (S - 10, sx * (S - 10), -24), 24), 6.0, n=3, turns=4, sr=5.0, phase=sx)
    for sgn in (-1, 1):
        braid(pc, line_pts((-S, sgn * (S - 12), -22), (S, sgn * (S - 12), -22), 24), 6.5, n=3, turns=5, sr=5.2, phase=sgn + 2)
        braid(pc, line_pts((sgn * (S - 12), -S, -22), (sgn * (S - 12), S, -22), 24), 6.5, n=3, turns=5, sr=5.2, phase=sgn + 3)


def make_floor():
    """Upper floor 400 x 400 between pillars: marble flags on top, braided ribs underneath. Top face z = 0."""
    pc = Piece("SM_Elf_Grove_Floor_400")
    S = G / 2
    marble_slab(pc, -S, S, -S, S)
    floor_ribs(pc)
    pc.hull_box(-S, S, -S, S, -16, 0)
    return pc.finish("Grove_Floors")


def make_floor_stairwell():
    """Floor 400 x 400 with a 200 x 300 opening for Grove_Stairs_Straight (x -100..100, y -150..150) and a railing
    round three sides; the +y side stays open where the stair arrives. Top face z = 0."""
    pc = Piece("SM_Elf_Grove_Floor_Stairwell_400")
    S = G / 2
    marble_slab(pc, -S, -100, -S, S)
    marble_slab(pc, 100, S, -S, S)
    marble_slab(pc, -100, 100, -S, -150)
    marble_slab(pc, -100, 100, 150, S)
    for sgn in (-1, 1):
        braid(pc, line_pts((sgn * 108, -S, -22), (sgn * 108, S, -22), 24), 6.5, n=3, turns=5, sr=5.2, phase=sgn)
        braid(pc, line_pts((-S, sgn * (S - 12), -22), (S, sgn * (S - 12), -22), 24), 6.5, n=3, turns=5, sr=5.2, phase=sgn + 2)
    grove_railing(pc, [(-104, 150), (-104, -150), (104, -150), (104, 150)])
    pc.hull_box(-S, -100, -S, S, -16, 0)
    pc.hull_box(100, S, -S, S, -16, 0)
    pc.hull_box(-100, 100, -S, -150, -16, 0)
    pc.hull_box(-100, 100, 150, S, -16, 0)
    return pc.finish("Grove_Floors")


def make_stairs_straight():
    """A straight stair, rise 400 in 20 steps, run 600 (30 a step), 200 wide, along +y from y = 0, centred on x:
    polished marble treads on two braided stringers that sweep down to the floor, a railing with no sprouts.
    Pivot ground. Lands in the opening of Grove_Floor_Stairwell_400 when that sits over its last 300."""
    pc = Piece("SM_Elf_Grove_Stairs_Straight")
    n, rise, run, wdt = 20, 20.0, 30.0, 200.0
    for i in range(n):
        y0 = i * run
        zt = (i + 1) * rise
        block(pc, WALL, (0, y0 + run / 2 + 1.5, zt - 5), (wdt - 10, run + 4, 10), bevel=2.5, lump=0.3, res=24, chips=0.3)
        pc.hull_box(-wdt / 2, wdt / 2, y0, y0 + run, zt - 10, zt)
    for sx in (-1, 1):
        x = sx * (wdt / 2 - 8)
        c = [Vector((x, t * n * run, t * n * rise - 16 - 26 * math.sin(math.pi * t))) for t in [i / 30 for i in range(31)]]
        braid(pc, c, 12.0, n=3, turns=5, sr=10.0, phase=sx)
        rail = [Vector((x, t * n * run, t * n * rise + 100)) for t in [i / 40 for i in range(41)]]
        braid(pc, rail, 3.0, n=2, turns=20, sr=3.0, phase=sx)
        for i in range(0, n + 1, 4):
            braid(pc, line_pts((x, i * run, i * rise), (x, i * run, i * rise + 100), 8), 3.2, n=3, turns=1.0, sr=2.6, phase=i)
            lathe(pc, [(0.1, -1), (5.5, 0), (6.5, 4), (3.0, 9), (0.1, 12)], 10, WALL, cx=x, cy=i * run, z0=i * rise + 100)
    return pc.finish("Grove_Stairs")


def make_stairs_spiral():
    """A spiral stair round a twisted marble trunk: 20 marble wedge treads over one turn, rise 400, outer radius 160,
    braided helix handrail. Fits inside one 400 bay. Pivot ground, centred."""
    pc = Piece("SM_Elf_Grove_Stairs_Spiral")
    n, rise, ro = 20, 20.0, 160.0
    braid(pc, line_pts((0, 0, 0), (0, 0, 420), 40), 24.0, n=5, turns=2.0, sr=11.0, phase=0.3)
    for i in range(n):
        a = -TAU * i / n
        zt = (i + 1) * rise
        cx, cy = 92 * math.cos(a), 92 * math.sin(a)
        block(pc, WALL, (cx, cy, zt - 6), (150, 52, 12), bevel=2.5, lump=0.3, res=20, chips=0.3, rot=(0, 0, a))
        pts = [(math.cos(a + da) * r, math.sin(a + da) * r, zt - 12) for r, da in ((24, 0.2), (ro, 0.2), (ro, -0.2), (24, -0.2))]
        pc.hull_pts([(x, y, z) for x, y, z in pts] + [(x, y, z + 12) for x, y, z in pts])
    hel = [Vector((ro * math.cos(-TAU * t), ro * math.sin(-TAU * t), t * n * rise - 4)) for t in [i / 80 for i in range(81)]]
    braid(pc, hel, 7.0, n=3, turns=14, sr=5.5, phase=0.5)
    braid(pc, [Vector((v.x * 0.99, v.y * 0.99, v.z + 100)) for v in hel], 3.4, n=2, turns=20, sr=3.2, phase=0.2)
    for i in range(0, n + 1, 2):
        a = -TAU * i / n
        p = (ro * math.cos(a), ro * math.sin(a))
        braid(pc, line_pts((p[0], p[1], i * rise), (p[0], p[1], i * rise + 100), 8), 3.2, n=3, turns=1.0, sr=2.6, phase=i)
    pc.hull_box(-24, 24, -24, 24, 0, 420)
    return pc.finish("Grove_Stairs")


def make_balcony():
    """An outside balcony for an upper storey: wall at y = 0 (outside -y), deck top z = 0 (set it at the floor level,
    e.g. z = 400 in front of a Grove_Wall_Door_Balcony). Planked deck 360 x 180 in a marble frame on braided root
    brackets, a railing on three sides with no sprouts."""
    pc = Piece("SM_Elf_Grove_Balcony_400")
    y0, y1 = -190.0, -22.0
    E.plank_deck(pc, -180, 180, lambda x: y0, lambda x: y1, z=0.0, w=20.0, thick=11.0)
    block(pc, WALL, (0, y0 + 5, -7), (372, 12, 18), bevel=2.5, lump=0.4, res=40, chips=0.4)
    for sx in (-1, 1):
        block(pc, WALL, (sx * 181, (y0 + y1) / 2, -7), (12, y1 - y0, 18), bevel=2.5, lump=0.4, res=30, chips=0.4)
    saved = E.leaf_cluster
    E.leaf_cluster = lambda *a, **k: None  # the kit's root brackets carry leaf tufts: none here (no sprouts)
    try:
        for x in (-150, -50, 50, 150):
            E.root_bracket(pc, y1, y0 + 14, x, depth=130.0, z=-8.0)
    finally:
        E.leaf_cluster = saved
    grove_railing(pc, [(-176, y1), (-176, y0 + 8), (176, y0 + 8), (176, y1)])
    pc.hull_box(-186, 186, y0, y1, -16, 0)
    return pc.finish("Grove_Balconies")


def make_railing():
    """A free railing 400 long along x (gallery edges, terraces). Pivot ground, centred."""
    pc = Piece("SM_Elf_Grove_Railing_400")
    grove_railing(pc, [(-G / 2, 0), (G / 2, 0)])
    pc.hull_box(-G / 2, G / 2, -6, 6, 0, 104)
    return pc.finish("Grove_Balconies")


# ---------------------------------------------------------------- build, export, showcase
def build_all(only=None):
    items = [("SM_Elf_Grove_Wall_" + k, (lambda k=k: make_wall(k))) for k in WALL_KINDS]
    items += [("SM_Elf_Grove_Pillar_" + k, (lambda k=k: make_pillar(k))) for k in ("Base", "Mid", "Branch", "Branch_Base")]
    items += [("SM_Elf_Grove_Roof_Web_400", make_roof_web), ("SM_Elf_Grove_Gable_Web_400", make_gable_web),
              ("SM_Elf_Grove_Gable_Web_400_Vesica", lambda: make_gable_web("Vesica")),
              ("SM_Elf_Grove_Spire_Web_400", make_spire_web), ("SM_Elf_Grove_Floor_400", make_floor),
              ("SM_Elf_Grove_Floor_Stairwell_400", make_floor_stairwell), ("SM_Elf_Grove_Stairs_Straight", make_stairs_straight),
              ("SM_Elf_Grove_Stairs_Spiral", make_stairs_spiral), ("SM_Elf_Grove_Balcony_400", make_balcony),
              ("SM_Elf_Grove_Railing_400", make_railing)]
    for name, fn in items:
        if only and not any(s in name for s in only):
            continue
        fn()
        print("BUILT", name, flush=True)


def place(sc, by, name, x, y, z=0.0, rz=0.0):
    if name not in by:
        return
    cp = by[name].copy()
    sc.collection.objects.link(cp)
    cp.location = (x, y, z)
    cp.rotation_euler = (0, 0, rz)


def layout_tall(sc, by):
    """A two-storey grove house, 2 x 2 bays: grand door and windows below, a balcony door and balcony above, an
    arcade on the left end showing the straight stair up to the stairwell floor, web roofs and gables on top."""
    X = [0.0, G, 2 * G]
    Y = [0.0, G, 2 * G]
    P = "SM_Elf_Grove_"
    for z, front, back, left, right in (
            (0.0, ("Wall_Door_Grand", "Wall_Window_Grand"), ("Wall_Window", "Wall_Window"), ("Wall_Arcade", "Wall_Window_Pair"), ("Wall_Window_Pair", "Wall_Window_Pair")),
            (G, ("Wall_Door_Balcony", "Wall_Window_Grand"), ("Wall_Window_Pair", "Wall_Window_Pair"), ("Wall_Window_Pair", "Wall_Window"), (None, "Wall_Window"))):
        for i in range(2):
            place(sc, by, P + front[i], X[i] + G / 2, 0.0, z)
            place(sc, by, P + back[i], X[i] + G / 2, Y[-1], z, rz=math.pi)
        for j in range(2):
            place(sc, by, P + left[j], 0.0, Y[j] + G / 2, z, rz=-math.pi / 2)
            if right[j]:
                place(sc, by, P + right[j], X[-1], Y[j] + G / 2, z, rz=math.pi / 2)
            else:  # two half-width walls fill one bay
                place(sc, by, P + "Wall_Window_200", X[-1], Y[j] + 100, z, rz=math.pi / 2)
                place(sc, by, P + "Wall_Plain_200", X[-1], Y[j] + 300, z, rz=math.pi / 2)
    for i in range(3):
        for j in range(3):
            place(sc, by, P + "Pillar_Base", X[i], Y[j])
            place(sc, by, P + "Pillar_Branch", X[i], Y[j], G)
    place(sc, by, P + "Floor_400", X[0] + G / 2, Y[0] + G / 2, G)
    place(sc, by, P + "Floor_400", X[1] + G / 2, Y[0] + G / 2, G)
    place(sc, by, P + "Floor_400", X[1] + G / 2, Y[1] + G / 2, G)
    place(sc, by, P + "Floor_Stairwell_400", X[0] + G / 2, Y[1] + G / 2, G)
    place(sc, by, P + "Stairs_Straight", X[0] + G / 2, Y[1] + G / 2 + 150 - 600)
    place(sc, by, P + "Balcony_400", X[0] + G / 2, 0.0, G)
    for i in range(2):
        for j in range(2):
            place(sc, by, P + "Roof_Web_400", X[i] + G / 2, Y[j] + G / 2, 2 * G)
    for i in range(2):
        place(sc, by, P + "Gable_Web_400" + ("_Vesica" if i else ""), X[i] + G / 2, 0.0, 2 * G)
        place(sc, by, P + "Gable_Web_400" + ("" if i else "_Vesica"), X[i] + G / 2, Y[-1], 2 * G, rz=math.pi)
    for j in range(2):
        place(sc, by, P + "Gable_Web_400" + ("_Vesica" if j else ""), 0.0, Y[j] + G / 2, 2 * G, rz=-math.pi / 2)
        place(sc, by, P + "Gable_Web_400" + ("" if j else "_Vesica"), X[-1], Y[j] + G / 2, 2 * G, rz=math.pi / 2)
    return Vector((G, G, 520))


def showcase(path, res=(2400, 1500), samples=48):
    """A small grove hall assembled from the pieces: 3 x 2 bays of web vault on branch pillars, two storeys at the
    front with a lattice-spire tower on the corner, closed by web gables; Gabe's grid, every piece its own object."""
    sc = bpy.context.scene
    by = {n: ob for _, n, ob, _h in E.PIECES}
    for ob in by.values():
        sc.collection.objects.unlink(ob)
    tgt = None
    if os.environ.get("ELF_SHOW") == "tall":
        tgt = layout_tall(sc, by)
    if tgt is None:
        nx, ny = 3, 2
        X = [G * i for i in range(nx + 1)]
        Y = [G * j for j in range(ny + 1)]
        walls_front = ["SM_Elf_Grove_Wall_Window_Pair", "SM_Elf_Grove_Wall_Door_Grand", "SM_Elf_Grove_Wall_Window_Grand"]
        for i in range(nx):  # front (outside -Y) and back
            cx = X[i] + G / 2
            place(sc, by, walls_front[i], cx, Y[0])
            place(sc, by, "SM_Elf_Grove_Wall_Window", cx, Y[-1], rz=math.pi)
        for j in range(ny):  # ends
            cy = Y[j] + G / 2
            place(sc, by, "SM_Elf_Grove_Wall_Window_Grand" if j == 0 else "SM_Elf_Grove_Wall_Arcade", X[0], cy, rz=-math.pi / 2)
            place(sc, by, "SM_Elf_Grove_Wall_Window_Pair", X[-1], cy, rz=math.pi / 2)
        for i in range(nx + 1):
            for j in range(ny + 1):
                place(sc, by, "SM_Elf_Grove_Pillar_Base" if (i == nx and j <= 1) else "SM_Elf_Grove_Pillar_Branch_Base", X[i], Y[j])
        for i in range(nx):
            for j in range(ny):
                if i == nx - 1 and j == 0:
                    continue
                place(sc, by, "SM_Elf_Grove_Roof_Web_400", X[i] + G / 2, Y[j] + G / 2, G)
        for j in range(ny):  # web gables fill the vault's edge arches over every outer wall
            place(sc, by, "SM_Elf_Grove_Gable_Web_400" + ("_Vesica" if j == 0 else ""), X[0], Y[j] + G / 2, G, rz=-math.pi / 2)
            if j != 0:
                place(sc, by, "SM_Elf_Grove_Gable_Web_400", X[-1], Y[j] + G / 2, G, rz=math.pi / 2)
        for i in range(nx - 1):
            place(sc, by, "SM_Elf_Grove_Gable_Web_400" + ("_Vesica" if i % 2 else ""), X[i] + G / 2, Y[0], G)
            place(sc, by, "SM_Elf_Grove_Gable_Web_400", X[i] + G / 2, Y[-1], G, rz=math.pi)
        place(sc, by, "SM_Elf_Grove_Gable_Web_400", X[-2] + G / 2, Y[-1], G, rz=math.pi)
        # corner tower: second storey of walls on the last front bay, branch pillars on top, lattice spire
        tx, ty = X[-2] + G / 2, Y[0] + G / 2
        place(sc, by, "SM_Elf_Grove_Wall_Window_Pair", tx, Y[0], G)
        place(sc, by, "SM_Elf_Grove_Wall_Window", tx, Y[1], G, rz=math.pi)
        place(sc, by, "SM_Elf_Grove_Wall_Window_Grand", X[-1], ty, G, rz=math.pi / 2)
        place(sc, by, "SM_Elf_Grove_Wall_Window", X[-2], ty, G, rz=-math.pi / 2)
        for (px, py) in ((X[-2], Y[0]), (X[-1], Y[0]), (X[-2], Y[1]), (X[-1], Y[1])):
            place(sc, by, "SM_Elf_Grove_Pillar_Mid", px, py, G)
        place(sc, by, "SM_Elf_Grove_Spire_Web_400", tx, ty, 2 * G)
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
    bg.inputs["Color"].default_value = (0.42, 0.52, 0.78, 1)
    bg.inputs["Strength"].default_value = 0.8
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.color, sun.data.angle = 3.6, (1.0, 0.86, 0.68), math.radians(3)
    sun.rotation_euler = (math.radians(52), math.radians(8), math.radians(-35))
    sc.collection.objects.link(sun)
    gm = bpy.data.meshes.new("ground")
    gm.from_pydata([(-3000, -3000, -1), (4000, -3000, -1), (4000, 4000, -1), (-3000, 4000, -1)], [], [(0, 1, 2, 3)])
    gm.materials.append(bpy.data.materials.get("M_Elf_Foliage"))
    g = bpy.data.objects.new("ground", gm)
    sc.collection.objects.link(g)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = float(os.environ.get("ELF_LENS", 34))
    if tgt is None:
        tgt = Vector((3 * G / 2, G, 330))
    az, el, dist = math.radians(float(os.environ.get("ELF_AZ", -32))), math.radians(float(os.environ.get("ELF_EL", 24))), float(os.environ.get("ELF_DIST", 2700))
    cam.location = tgt + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_end = 100000
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = path
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    fbx_dir, render_dir = args[0], args[1]
    os.makedirs(render_dir, exist_ok=True)
    E.reset_scene()
    E.make_materials()
    only = os.environ.get("ELF_ONLY")
    build_all(only.split(",") if only else None)
    E.export_all(fbx_dir)
    if "norender" not in args:
        showcase(os.path.join(render_dir, os.environ.get("ELF_OUT", "elf_grove_showcase.png")),
                 res=tuple(int(v) for v in os.environ.get("ELF_RES", "2400x1500").split("x")),
                 samples=int(os.environ.get("ELF_SAMPLES", 48)))


if __name__ == "__main__":
    main()
