"""
Elf CASTLE interior kit: throne hall, galleries, grand stairs, chambers. Matches the exterior set (elf_castle.py).

Run (pip install bpy numpy pillow; needs tools/kits/elf and tools/kits/interiors/elf from draft PRs 21 and 26 next to it):
    python elf_castle_int.py <fbx dir> <render dir> [norender]
Quick test: CASTLE_ONLY=Stairs,Throne builds just those. CASTLE_OUT, ELF_RES, ELF_SAMPLES, ELF_ZOOM, ELF_TILT.

Units: 1 unit = 1 cm, grid 400, hall storey 800 (a gallery floor sits at z = 400 inside it; chambers are 400 high).
  * Walls (Wall_*): x -W/2..W/2, y = 0 is the wall's middle, the ROOM side is +Y (turn 180 for the far wall). Hall walls are 800 high.
  * Pillars sit on the 800 grid, shaft top at z = 800 (the vault's spring line). Vault_Bay_800 has its pivot on the spring line
    (z = 0 = underside at the pillar tops) and is 800 x 800 centred; it grows its ribs out of the four pillar capitals.
  * Floors: top face z = 0. Gallery floors: top face z = 0, 60 thick below (set at z = 400). Stairs: pivot at the foot, ground.
  * Hanging things have the pivot at the ceiling; wall things have it on the wall face, projecting along +Y.
Material slots (Unreal swaps by name): M_ElfCastleInt_Wall, Floor, Timber, Metal, Foliage, Fabric, Glow.
Vertex colour "Shade": R crevice light, G edge wear, B moss/dust. UCX_ hulls on everything. Normals recalculated outward before export.
"""
import sys
import os

from common import *  # noqa: F401,F403
import common as C

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "interiors", "elf")))
import elf_interior as I  # noqa: E402
import elf_castle as X  # noqa: E402  (exterior helpers: cap, cornice)

P = "SM_ElfCastleInt_"
HH = 800.0


def rename_materials():
    names = ["M_ElfCastleInt_Wall", "M_ElfCastleInt_Floor", "M_ElfCastleInt_Timber", "M_ElfCastleInt_Metal", "M_ElfCastleInt_Foliage",
             "M_ElfCastleInt_Fabric", "M_ElfCastleInt_Glow"]
    for o, n in zip(list(E.MATS), names):
        m = bpy.data.materials.get(o)
        if m:
            m.name = n
    bpy.data.materials.remove(bpy.data.materials["M_ElfCastleInt_Floor"])
    E.material("M_ElfCastleInt_Floor", [(0.30, (0.55, 0.52, 0.47)), (0.60, (0.78, 0.75, 0.69)), (0.85, (0.92, 0.90, 0.85))], 3.0, 0.32, 0.4, stretch=(1, 1, 1), detail=11, wear=0.2)
    bpy.data.materials.remove(bpy.data.materials["M_ElfCastleInt_Fabric"])
    E.material("M_ElfCastleInt_Fabric", [(0.30, (0.30, 0.05, 0.10)), (0.55, (0.56, 0.12, 0.20)), (0.80, (0.80, 0.55, 0.42))], 9.0, 0.95, 0.4, detail=10, wear=0.1)
    E.MATS[:] = names


# ---------------------------------------------------------------- hall walls (marble ashlar on the room side)
def hall_wall(pc, W, H, T, kind):
    rng = pc.rng
    ci = T / 2 - 8
    arches, windows, trunks = [], [], []
    if kind == "straight":
        arches = [(W * 0.25, 62, 60, 400, 1.7), (W * 0.75, 62, 60, 400, 1.7)]
        trunks = [W * 0.5]
    elif kind == "window":
        windows = [(W * 0.5, 70, 170, 520, 1.8)]
        trunks = [26.0, W - 26.0]
    elif kind == "door":
        windows = [(W * 0.5, 84, 0, 330, 1.3)]
        trunks = [30.0, W - 30.0]
    elif kind == "great":
        windows = [(W * 0.5, 330, 140, 580, 0.42)]
        trunks = [34.0, W - 34.0]
    elif kind == "c_straight":   # chamber walls: 400 high marble, same carving as the hall walls
        arches = [(W * 0.25, 50, 40, 170, 1.0), (W * 0.75, 50, 40, 170, 1.0)]
        trunks = [W * 0.5]
    elif kind == "c_window":
        windows = [(W * 0.5, 55, 90, 175, 1.0)]
        trunks = [26.0, W - 26.0]
    elif kind == "c_door":
        windows = [(W * 0.5, 60, 0, 150, 1.0)]
        trunks = [30.0, W - 30.0]
    elif kind == "gallery":   # open arcade at the gallery level: a wide archway through the wall at z 400
        arches = [(W * 0.25, 60, 60, 280, 1.5), (W * 0.75, 60, 60, 280, 1.5)]
        trunks = [W * 0.5]
    outlines = [opening_outline(cx, h, sp, b, rk) for cx, h, b, sp, rk in arches]
    wouts = [opening_outline(cx, h, sp, b, rk) for cx, h, b, sp, rk in windows]
    holes = outlines + wouts
    if wouts:
        xs = sorted(set([0, W] + [min(max(x, 0), W) for o in wouts for x, _ in o]))
        for xa, xb in zip(xs, xs[1:]):
            xm = (xa + xb) / 2
            lo = hi = None
            for (cx, h, b, sp, rk) in windows:
                if abs(xm - cx) < h:
                    lo, hi = b, arch_top(xm - cx, h, sp, rk)
            if lo is None:
                box(pc, (xa, -ci, 0), (xb, ci, H - 1), WALL)
            else:
                if lo > 0:
                    box(pc, (xa, -ci, 0), (xb, ci, lo), WALL)
                box(pc, (xa, -ci, hi), (xb, ci, H - 1), WALL)
    else:
        box(pc, (0, -ci, 0), (W, ci, H - 1), WALL)
    z_lo, z_hi = 92.0, H - 118
    stone_relief(pc, 0, W, z_lo, z_hi, T / 2, 1, holes, res=13.0, depth=16.0, proud=6.0, margin=7.0)
    stone_relief(pc, 0, W, 24, z_hi, -T / 2, -1, holes, res=22.0, depth=14.0, proud=5.0, margin=7.0, fine=False)
    # plinth: a carved knotwork band over a sculpted marble skirting
    x = 0.0
    while x < W - 0.5:
        xe = min(W, x + rng.uniform(60, 100))
        if W - xe < 40:
            xe = W
        for sgn in (-1, 1):
            block(pc, WALL, ((x + xe) / 2 + 0.0, sgn * (T / 2 + 1), 14), (xe - x - 1.4, 16, 28), bevel=3.4, lump=0.7, res=14, wonky=0.4, chips=1.6)
        x = xe
    if kind not in ("door", "window") or True:
        carve_face(pc, "plait", (W / 2, ci, 56), (1, 0, 0), (0, 0, 1), (0, 1, 0), W, 56, seed=int(W) + 5, strands=2, scale=1.3)
    X.cornice(pc, W, H, T)
    if H >= 600:
      carve_face(pc, "scroll", (W / 2, T / 2 + 4, H - 116), (1, 0, 0), (0, 0, 1), (0, 1, 0), W - 8, 44, seed=int(W) + 11, scale=1.4)
    for cx, h, b, sp, rk in arches:
        blind_arch(pc, cx, ci, 1, h, b, sp, rk, seed=int(cx) + 3)
    for (cx, h, b, sp, rk), o in zip(windows, wouts):
        voussoirs(pc, o[1:] if b > 0 else o, T + 6, ring=16, res=24)
        braid(pc, [Vector((x_, T / 2 + 12, z_)) for x_, z_ in densify(opening_outline(cx, h + 16, sp, max(0, b - 10), rk), 14.0)], 8.5, n=3, turns=10.0, sr=5.8,
              phase=cx, mat=WALL, core=False)
        if kind == "great":
            pc.push(Matrix.Translation((cx, 0, 0)))
            deep_tracery(pc, h, b, sp, rk, 4, 12.0)
            pc.pop()
            block(pc, WALL, (cx, 0, b - 7), (2 * h + 40, T + 16, 18), bevel=3.0, lump=0.5, res=16, wonky=0.4, chips=1.4)
        elif kind in ("window", "c_window"):
            pc.push(Matrix.Translation((cx, 0, 0)))
            deep_tracery(pc, h, b, sp, rk, 2 if kind == "window" else 1, 10.0)
            pc.pop()
            block(pc, WALL, (cx, 0, b - 7), (2 * h + 30, T + 16, 16), bevel=3.0, lump=0.5, res=14, wonky=0.4, chips=1.4)
    for tx in trunks:
        ty = T / 2 + 20
        marble_trunk(pc, tx, ty, 0, H - 130, 22, strands=6, turns=1.0, flare=0.6, roots=False, leaves=True, sprig=True, phase=0.0)
        X.cap(pc, tx, ty, H - 110, 22)
    if wouts:
        xs = sorted(set([0, W] + [x for (cx, h, b, sp, rk) in windows for x in (cx - h, cx + h)]))
        for xa, xb in zip(xs, xs[1:]):
            xm = (xa + xb) / 2
            op = next(((b, arch_top(xm - cx, h, sp, rk)) for (cx, h, b, sp, rk) in windows if abs(xm - cx) < h), None)
            if op is None:
                pc.hull_box(xa, xb, -T / 2, T / 2, 0, H)
            else:
                if op[0] > 0:
                    pc.hull_box(xa, xb, -T / 2, T / 2, 0, op[0])
                pc.hull_box(xa, xb, -T / 2, T / 2, op[1], H)
    else:
        pc.hull_box(0, W, -T / 2, T / 2, 0, H)


def make_hall_wall(name, kind, W=400.0, H=HH, T=80.0):
    pc = Piece(name)
    pc.push(Matrix.Translation((-W / 2, 0, 0)))
    hall_wall(pc, W, H, T, kind)
    pc.pop()
    X.HEIGHT[name] = H
    return pc.finish("Hall_Walls")


def make_chamber_wall(name, kind):
    """A 400 x 400 marble chamber wall: the hall wall's carved ashlar, scaled down (no brown bark lining)."""
    pc = Piece(name)
    pc.push(Matrix.Translation((-200, 0, 0)))
    hall_wall(pc, 400.0, 400.0, 60.0, {"plain": "c_straight", "window": "c_window", "door": "c_door"}[kind])
    pc.pop()
    X.HEIGHT[name] = 400
    return pc.finish("Chamber_Walls")


# ---------------------------------------------------------------- pillars, vaults, gallery
def make_pillar(name="SM_ElfCastleInt_Pillar_Tree_800"):
    """A living marble tree pillar: shaft up to z = 800 (the spring line), leaf collar and capital. Grid 800: place at the corners of Vault_Bay_800."""
    pc = Piece(name)
    R = 34.0
    marble_trunk(pc, 0, 0, 0, 780, R, strands=7, turns=1.0, rfn=lambda u: 1.0 + 0.8 * max(0.0, 1 - u / 0.1) ** 2 + 0.25 * max(0.0, (u - 0.88) / 0.12) ** 2,
                 roots=True, leaves=True, sprig=True, phase=0.0, nroots=7, root_reach=2.2)
    X.cap(pc, 0, 0, 798, R)
    # branches already start here: short stubs of the vault ribs (the bay piece carries the rest)
    for k in range(8):
        a = TAU * k / 8
        tube(pc, [(R * 0.9 * math.cos(a), R * 0.9 * math.sin(a), 800), (R * 1.5 * math.cos(a), R * 1.5 * math.sin(a), 826)], [10, 8], seg=7, mat=WALL, wobble=0.05)
    pc.hull_box(-R, R, -R, R, 0, 800)
    X.HEIGHT[name] = 840
    return pc.finish("Pillars")


def make_vault_bay(name="SM_ElfCastleInt_Vault_Bay_800"):
    """A groined vault over one 800 x 800 bay. Marble webs, and a fan of ribs growing out of each pillar capital like branches: arch ribs
    along the four sides, diagonals, ridge ribs and tierceron ribs meeting in a gold-leafed boss. Pivot on the spring line, crown about 380 above."""
    pc = Piece(name)
    S, rk = 400.0, 0.55

    def zx(u):
        return arch_top(min(abs(u), S - 0.5), S, 0.0, rk)

    f = lambda x, y: min(zx(x), zx(y))
    n = 32
    outer, inner = [], []
    for i in range(n + 1):
        ro, ri = [], []
        for j in range(n + 1):
            x, y = -S + 2 * S * i / n, -S + 2 * S * j / n
            z = f(x, y)
            ro.append(Vector((x, y, z + 9)))
            ri.append(Vector((x, y, z - 1)))
        outer.append(ro)
        inner.append(ri)
    I.shell(pc, outer, inner, WALL)
    m = 28
    for sgn in (-1, 1):
        for axis in (0, 1):
            pts = []
            for i in range(m + 1):
                u = -S + 2 * S * i / m
                pts.append(Vector((sgn * S, u, f(sgn * S, u) - 2)) if axis == 0 else Vector((u, sgn * S, f(u, sgn * S) - 2)))
            braid(pc, pts, 12.0, n=3, turns=7, sr=8.0, mat=WALL, phase=sgn + axis)
    for sx in (-1, 1):
        pts = [Vector((-S + 2 * S * i / m, sx * (-S + 2 * S * i / m), f(-S + 2 * S * i / m, sx * (-S + 2 * S * i / m)) - 3)) for i in range(m + 1)]
        braid(pc, pts, 13.0, n=3, turns=7, sr=9.0, mat=WALL, phase=sx * 2)
    for t in range(2):
        pts = [Vector(((-S + 2 * S * i / m) if t == 0 else 0.0, 0.0 if t == 0 else (-S + 2 * S * i / m), 0)) for i in range(m + 1)]
        braid(pc, [Vector((p.x, p.y, f(p.x, p.y) - 2)) for p in pts], 8.0, n=2, turns=8, sr=6.0, mat=WALL, phase=t)
    # branching web: every pillar capital sends a fan of limbs up over the vault; each limb forks twice into thinner twigs
    # that end in leaf sprigs, so the ceiling reads as the crowns of the four marble trees grown together.
    rng = pc.rng

    def surf(x, y, drop=5.0):
        return Vector((x, y, f(x, y) - drop))

    def limb(p0, p1, r0, depth, seed):
        d = p1 - p0
        L = math.hypot(d.x, d.y)
        side = Vector((-d.y, d.x, 0)) / max(L, 1e-6)
        k = max(8, int(L / 22))
        pts, rad = [], []
        for i in range(k + 1):
            u = i / k
            q = p0 + d * u + side * (14 * math.sin(u * math.pi * 2 + seed) * min(1.0, L / 300))
            pts.append(surf(max(-S + 4, min(S - 4, q.x)), max(-S + 4, min(S - 4, q.y)), 3.0 + r0 * 0.7))
            rad.append(max(2.0, r0 * (1 - 0.6 * u)))
        if depth == 0 or r0 > 8:
            braid(pc, pts, r0, n=3, turns=max(2.0, L / 70), sr=r0 * 0.62, mat=WALL, phase=seed)
        else:
            tube(pc, pts, rad, seg=6, mat=WALL, wobble=0.06)
        if depth < 2:
            for u, ang, sc in ((0.42, 0.55, 0.62), (0.72, -0.5, 0.55)):
                base = pts[int(u * k)]
                dd = d.normalized()
                ca, sa = math.cos(ang), math.sin(ang)
                dv = Vector((dd.x * ca - dd.y * sa, dd.x * sa + dd.y * ca, 0))
                tip = base + dv * (L * sc)
                limb(Vector((base.x, base.y, 0)), Vector((tip.x, tip.y, 0)), r0 * 0.55, depth + 1, seed + 1.7)
        else:
            tip = pts[-1]
            leaf_cluster(pc, tip + Vector((0, 0, -6)), (0, 0, -1), count=5, size=13, spread=1.0)

    for cx_, cy_ in ((-S, -S), (S, S), (-S, S), (S, -S)):
        for tgt, r0 in (((0, 0), 11.0), ((cx_ * 0.08, cy_ * 0.62), 9.0), ((cx_ * 0.62, cy_ * 0.08), 9.0)):
            limb(Vector((cx_ * 0.96, cy_ * 0.96, 0)), Vector((tgt[0], tgt[1], 0)), r0, 0, rng.uniform(0, 6))
    top = f(0, 0)
    block(pc, METAL, (0, 0, top - 8), (34, 34, 16), bevel=4.0, lump=0.6, res=6)
    leaf_cluster(pc, (0, 0, top - 20), (0, 0, -1), count=14, size=18, spread=1.0)
    pc.hull_box(-S, S, -S, S, 0, top + 10)
    X.HEIGHT[name] = 400
    return pc.finish("Vaults")


def make_gallery_floor(name="SM_ElfCastleInt_Gallery_Floor_400", edge=False):
    """A mezzanine slab 400 x 400, top at z = 0, 60 thick: marble paving on carved coffer beams. edge=True: the +y side carries a
    carved knotwork fascia and the balustrade seat (the open edge of the gallery)."""
    pc = Piece(name)
    rng = pc.rng
    S = G / 2
    box(pc, (-S, -S, -56), (S, S, -6), WALL)
    n = 4
    for i in range(n):
        for j in range(n):
            cx, cy = -S + G / n * (i + 0.5), -S + G / n * (j + 0.5)
            block(pc, ROOF, (cx, cy, -3), (G / n - 1.6, G / n - 1.6, 10), bevel=2.0, lump=0.5, res=24, chips=0.6, wonky=0.4)
    for bx in (-150, -50, 50, 150):  # coffer beams on the underside
        braid(pc, line_pts((bx, -S, -62), (bx, S, -62), 24), 9.0, n=3, turns=4, sr=6.5, mat=WALL, phase=bx * 0.1)
    if edge:
        carve_face(pc, "plait", (0, S + 0.0, -30), (1, 0, 0), (0, 0, 1), (0, 1, 0), G - 4, 48, seed=17, strands=2, scale=1.3)
        block(pc, WALL, (0, S + 6, 2), (G, 14, 8), bevel=3.0, lump=0.4, res=30)
        for x in range(-S.__int__() + 40, S.__int__(), 80):
            pc.push(Matrix.Translation((x, S + 6, -62)))
            poly_extrude(pc, [(u, v) for u, v in leaf_poly(28, 62)], -3, 3, WALL)
            pc.pop()
    pc.hull_box(-S, S, -S, S, -60, 0)
    X.HEIGHT[name] = 60
    return pc.finish("Gallery")


def make_gallery_arch(name="SM_ElfCastleInt_Gallery_Arch_800"):
    """The arch that carries a gallery: springs from a pillar capital at x = 0 and the next at x = 800, spring at z = 330, a carved scroll
    spandrel above it filling up to the gallery floor edge at z = 400 + the arch apex. Left pivot, centred on y."""
    pc = Piece(name)
    zs = 300.0
    outer = [Vector(p) for p in arch_pts(0, 800, zs, 0.2, 0, n=22)]
    braid(pc, outer, 17.0, n=4, turns=9.0, sr=9.5, mat=WALL, phase=0.0)
    inner = [Vector(p) for p in arch_pts(34, 766, zs, 0.17, 0, n=20)]
    braid(pc, inner, 7.5, n=3, turns=7.0, sr=5.2, mat=WALL, phase=1.0, core=False)
    hm = scroll_panel(700, 70, seed=21)
    top = zs + 0.2 * 1600 * math.sin(math.radians(60))
    for k in range(1):
        pass
    for i in range(7):  # hanging leaf drops from the arch
        t = (i + 1) / 8
        p = outer[int(t * (len(outer) - 1))]
        tube(pc, [p, p + Vector((0, 0, -36))], [5, 2], seg=5, mat=WALL)
        leaf_cluster(pc, p + Vector((0, 0, -30)), (0, 0, -1), count=4, size=12)
    pc.hull_box(0, 800, -20, 20, zs + 40, top + 20)
    X.HEIGHT[name] = 420
    return pc.finish("Gallery")


# ---------------------------------------------------------------- floors
def marble_slab(pc, size, cells, seed, res=5.0, dz=0.0):
    """Sculpted seamless marble paving (method of the orc interior's flagstones): periodic Voronoi, every slab tilted and rounded,
    deep joints, chisel noise. Opposite edges match so tiles butt flush. Top near z = 0."""
    rng = np.random.default_rng(seed)
    g = cells
    pts = np.array([[(i + 0.2 + 0.6 * rng.random()) / g, (j + 0.2 + 0.6 * rng.random()) / g] for i in range(g) for j in range(g)])
    off = rng.uniform(-0.8, 0.0, len(pts))
    tilt = rng.normal(0, 0.012, (len(pts), 2))
    N = int(size / res)
    xs = np.arange(N + 1) / N
    X_, Y_ = np.meshgrid(xs, xs)
    D = np.full((N + 1, N + 1, len(pts)), 9.0)
    for k, (px, py) in enumerate(pts):
        dx = np.abs(X_ - px)
        dx = np.minimum(dx, 1 - dx)
        dy = np.abs(Y_ - py)
        dy = np.minimum(dy, 1 - dy)
        D[:, :, k] = np.sqrt(dx * dx + dy * dy)
    order = np.argsort(D, axis=2)
    d1 = np.take_along_axis(D, order[:, :, :1], 2)[:, :, 0]
    d2 = np.take_along_axis(D, order[:, :, 1:2], 2)[:, :, 0]
    cell = order[:, :, 0]
    edge = (d2 - d1) * size / 2.0
    t = np.clip(edge / 3.2, 0, 1)
    rnd = t * t * (3 - 2 * t)
    nz = np.zeros_like(X_)
    for sc, am in ((5, 0.35), (17, 0.18), (43, 0.1)):
        ph = rng.uniform(0, 6.28, 4)
        nz += am * (np.sin(X_ * sc * 6.28 + ph[0]) * np.sin(Y_ * sc * 6.28 + ph[1]) + np.sin((X_ + Y_) * sc * 4.1 + ph[2]) * 0.6)
    ddx = X_ - pts[cell, 0]
    ddx = ddx - np.round(ddx)
    ddy = Y_ - pts[cell, 1]
    ddy = ddy - np.round(ddy)
    top = off[cell] + (tilt[cell, 0] * ddx + tilt[cell, 1] * ddy) * size * 0.35 + nz
    Z = -3.4 * (1 - rnd) ** 1.4 + top * rnd
    Z = np.minimum(Z, 0.0) + dz
    Z[-1, :] = Z[0, :]
    Z[:, -1] = Z[:, 0]
    h = size / 2
    box(pc, (-h, -h, -26), (h, h, -6), WALL)
    vs = [[pc.v((-h + size * xs[i], -h + size * xs[j], Z[j, i])) for i in range(N + 1)] for j in range(N + 1)]
    for j in range(N):
        for i in range(N):
            try:
                pc.bm.faces.new((vs[j][i], vs[j + 1][i], vs[j + 1][i + 1], vs[j][i + 1])).material_index = ROOF
            except ValueError:
                pass
    pc.fix_since_mark()


def make_floor_slab(name="SM_ElfCastleInt_Floor_Marble_Slab_400"):
    pc = Piece(name)
    marble_slab(pc, G, 6, 11)
    pc.hull_box(-G / 2, G / 2, -G / 2, G / 2, -26, 0)
    X.HEIGHT[name] = 30
    return pc.finish("Floors")


def make_floor_inlay(name="SM_ElfCastleInt_Floor_Marble_Inlay_400"):
    """Polished slabs laid in a diamond, with a gold leaf-vine inlay ring and star in the middle, a living-wood border."""
    pc = Piece(name)
    S = G / 2
    box(pc, (-S, -S, -26), (S, S, -6), WALL)
    n = 8
    w = G / n
    for i in range(n):
        for j in range(n):
            cx, cy = -S + w * (i + 0.5), -S + w * (j + 0.5)
            ang = math.radians(45) if (i + j) % 2 else 0.0
            block(pc, ROOF if (i + j) % 2 else WALL, (cx, cy, -4), (w - 1.8, w - 1.8, 10), bevel=1.8, lump=0.45, res=26, chips=0.4, wonky=0.3)
    for r in (150, 100):
        tube(pc, [(r * math.cos(TAU * i / 48), r * math.sin(TAU * i / 48), 1.4) for i in range(49)], [2.6] * 49, seg=6, mat=METAL, wobble=0.0)
    for k in range(8):
        a = TAU * k / 8
        tube(pc, [(20 * math.cos(a), 20 * math.sin(a), 1.4), (150 * math.cos(a), 150 * math.sin(a), 1.4)], [2.4, 2.4], seg=5, mat=METAL, wobble=0.0)
        pc.push(Matrix.Translation((125 * math.cos(a), 125 * math.sin(a), 1.2)) @ Matrix.Rotation(a, 4, "Z"))
        poly_extrude(pc, [(u, v - 20) for u, v in leaf_poly(18, 40)], -1.2, 1.2, METAL)
        pc.pop()
    pc.hull_box(-S, S, -S, S, -26, 0)
    X.HEIGHT[name] = 30
    return pc.finish("Floors")


def make_dais(name="SM_ElfCastleInt_Floor_Dais_Steps_800"):
    """The throne dais: three broad steps 800 wide, 400 deep, rising 60 each (top at z = 180). The steps are carved on their risers
    (knotwork), the top is a sculpted marble slab. Centred in x, steps climb towards +y; the foot is at y = -200."""
    pc = Piece(name)
    for i in range(3):
        d = 400 - i * 110
        y0 = -200 + i * 110
        h = 60 * (i + 1)
        block(pc, WALL, (0, y0 + (d - 0) / 2 - 0, h / 2 - 3), (800 - i * 40, d - 2, h - 6), bevel=3.2, lump=0.9, res=34, chips=1.2, wonky=0.6)
        block(pc, ROOF, (0, y0 + (d) / 2 + 0.0, h - 2), (800 - i * 40 - 6, d - 8, 8), bevel=2.0, lump=0.5, res=40, chips=0.6, wonky=0.3)
        carve_face(pc, "plait" if i != 1 else "scroll", (0, y0 - 1.0, h - 28), (1, 0, 0), (0, 0, 1), (0, -1, 0), 760 - i * 40, 44, seed=31 + i, strands=2, scale=1.2)
    marble_trunk(pc, -380, -150, 0, 150, 18, strands=5, turns=1.0, flare=0.4, roots=False, leaves=True, sprig=False, phase=0.0)
    marble_trunk(pc, 380, -150, 0, 150, 18, strands=5, turns=1.0, flare=0.4, roots=False, leaves=True, sprig=False, phase=0.0)
    pc.hull_box(-400, 400, -200, 200, 0, 180)
    X.HEIGHT[name] = 200
    return pc.finish("Floors")


def make_carpet(name="SM_ElfCastleInt_Carpet_Runner_400"):
    """A long runner 120 wide x 400 along y, wavy cloth with a gold leaf-vine border. Top about 2 above the floor."""
    pc = Piece(name)
    nx, ny = 6, 20
    for s in (1, -1):
        for i in range(nx):
            for j in range(ny):
                def pt(a, b):
                    u, v = (a / nx - 0.5) * 120, (b / ny - 0.5) * 400
                    return (u, v, 1.4 + 0.5 * math.sin(v * 0.11 + u * 0.05) if s > 0 else 0.4)
                q = [pc.v(pt(i, j)), pc.v(pt(i + 1, j)), pc.v(pt(i + 1, j + 1)), pc.v(pt(i, j + 1))]
                try:
                    pc.bm.faces.new(q if s > 0 else q[::-1]).material_index = BAN
                except ValueError:
                    pass
    for sx in (-1, 1):
        tube(pc, [(sx * 50 + 2.2 * math.sin(y * 0.16), y, 2.2) for y in range(-198, 199, 8)], [1.6] * 50, seg=5, mat=METAL, wobble=0.0)
    pc.hull_box(-60, 60, -200, 200, 0, 3)
    X.HEIGHT[name] = 6
    return pc.finish("Floors")


# ---------------------------------------------------------------- the three grand stairs
def make_stairs_grand_straight(name="SM_ElfCastleInt_Stairs_Grand_Straight_400"):
    """A broad straight stair, 400 wide: 20 steps, rise 400, run 800, climbing along +y from y = 0. A living marble tree newel at each foot,
    carved scroll cheeks, twisted-marble handrails. Pivot ground, centred in x."""
    pc = Piece(name)
    steps, rise, run, wdt = 20, 20.0, 40.0, 400.0
    for i in range(steps):
        y0 = i * run
        h = (i + 1) * rise
        block(pc, WALL, (0, y0 + run / 2, h / 2 - 3), (wdt - 60, run - 1.0, h - 6), bevel=2.6, lump=0.6, res=28, chips=0.9, wonky=0.4)
        block(pc, ROOF, (0, y0 + run / 2 + 2, h - 4), (wdt - 56, run + 5, 9), bevel=3.0, lump=0.7, res=24, wonky=0.5, chips=1.0)
    for sx in (-1, 1):
        x = sx * (wdt / 2 - 14)
        for i in range(steps):
            h = (i + 1) * rise + 40
            block(pc, WALL, (x, i * run + run / 2, h / 2 - 3), (28, run - 0.6, h - 6), bevel=3.0, lump=0.7, res=24, chips=0.9, wonky=0.4)
        carve_face(pc, "scroll", (x + sx * 14, steps * run / 2, 90), (0, 1, 0), (0, 0, 1), (sx, 0, 0), steps * run - 40, 80, seed=41 + sx, scale=1.2) if False else None
        rail = [Vector((x, t * steps * run, t * steps * rise + 40 + 100)) for t in [i / 40 for i in range(41)]]
        braid(pc, rail, 8.0, n=3, turns=10, sr=5.6, mat=WALL, phase=0.0)
        for i in range(0, steps + 1, 4):
            yy = i * run
            braid(pc, line_pts((x, yy, i * rise + 40), (x, yy, i * rise + 140), 8), 5.0, n=3, turns=1.0, sr=3.6, mat=WALL, phase=0.0)
        marble_trunk(pc, x, -6, 0, 200, 22, strands=6, turns=1.0, flare=0.5, roots=True, leaves=True, sprig=False, phase=0.0, nroots=6, root_reach=2.0)
        marble_trunk(pc, x, steps * run + 6, steps * rise, steps * rise + 260, 20, strands=6, turns=1.0, flare=0.0, roots=False, leaves=True, sprig=True, phase=0.0)
    pc.hull_pts([(x, y, z) for x in (-wdt / 2, wdt / 2) for y in (0, steps * run) for z in (0, (y / run) * rise)])
    X.HEIGHT[name] = 700
    return pc.finish("Stairs")


def make_stairs_spiral_tree(name="SM_ElfCastleInt_Stairs_Spiral_Tree"):
    """A spiral stair winding round a living marble tree (the trunk is the newel). Each piece climbs 400 in one turn (24 steps), R 260,
    and stacks: the trunk pattern and the steps repeat. Open on the outside, twisted-marble rail. Pivot at the trunk's foot."""
    pc = Piece(name)
    steps, rise = 24, 400.0 / 24
    r0, r1, tr = 70.0, 260.0, 62.0
    marble_trunk(pc, 0, 0, 0, 400, tr, strands=12, turns=2 / 12, rfn=lambda u: 1.0, roots=False, leaves=False, sprig=True, phase=0.0)
    for i in range(steps):
        a = TAU * (i + 0.5) / steps
        da = TAU / steps
        h = (i + 1) * rise
        Rm = Matrix.Rotation(a, 4, "Z")
        rc = (r0 + r1) / 2
        # wedge-shaped tread: a block turned to the angle, with a solid pier-like riser down to the floor
        block(pc, WALL, (rc * math.cos(a), rc * math.sin(a), h - 11), (r1 - r0, (r0 + r1) / 2 * da * 1.14, 22), bevel=3.0, lump=0.7, res=24, rotm=Rm, wonky=0.5, chips=1.0)
        if i % 2 == 0:  # a carved corbel from the trunk carries each second tread
            block(pc, WALL, ((r0 + 60) * math.cos(a), (r0 + 60) * math.sin(a), h - 46), (110, 26, 44), bevel=4.0, lump=0.8, res=14, rotm=Rm, wonky=0.4, chips=1.0)
    rail = [Vector(((r1 - 4) * math.cos(TAU * t), (r1 - 4) * math.sin(TAU * t), 400 * t + 104)) for t in [i / 80 for i in range(81)]]
    braid(pc, rail, 7.0, n=3, turns=12, sr=5.0, mat=WALL, phase=0.0)
    for i in range(0, steps, 2):
        a = TAU * (i + 0.5) / steps
        braid(pc, line_pts(((r1 - 4) * math.cos(a), (r1 - 4) * math.sin(a), (i + 1) * rise), ((r1 - 4) * math.cos(a), (r1 - 4) * math.sin(a), (i + 1) * rise + 104), 8), 4.0, n=3, turns=1.0, sr=3.0, mat=WALL, phase=0.0)
    pc.hull_box(-tr, tr, -tr, tr, 0, 400)
    for i in range(0, steps, 2):
        a = TAU * (i + 0.5) / steps
        pc.hull_pts([(rr * math.cos(a + dd), rr * math.sin(a + dd), z) for rr in (r0, r1) for dd in (-0.13, 0.13) for z in ((i + 1) * rise - 14, (i + 1) * rise)])
    X.HEIGHT[name] = 400
    return pc.finish("Stairs")


def make_stairs_sweep(name="SM_ElfCastleInt_Stairs_Sweep_Curved_180"):
    """A ceremonial curved stair that sweeps half a circle (180 degrees) while it climbs 400: inner R 220, outer R 520 (300 wide). Starts at the
    foot on -x (y = 0) and arrives at the head on +x, rising on the +y side. Marble balustrade with a tree newel at the foot and head."""
    pc = Piece(name)
    steps, rise = 24, 400.0 / 24
    r0, r1 = 220.0, 520.0
    for i in range(steps):
        a = math.pi - math.pi * (i + 0.5) / steps
        da = math.pi / steps
        h = (i + 1) * rise
        Rm = Matrix.Rotation(a, 4, "Z")
        rc = (r0 + r1) / 2
        block(pc, WALL, (rc * math.cos(a), rc * math.sin(a), h / 2 - 3), (r1 - r0 - 40, rc * da + 2.0, h - 6), bevel=2.6, lump=0.6, res=34, rotm=Rm, wonky=0.4, chips=0.9)
        block(pc, ROOF, (rc * math.cos(a), rc * math.sin(a), h - 4), (r1 - r0 - 36, rc * da + 4.0, 9), bevel=3.0, lump=0.7, res=26, rotm=Rm, wonky=0.5, chips=1.0)
    for rr, sgn in ((r1 - 20, 1), (r0 + 20, -1)):
        for i in range(steps):
            a = math.pi - math.pi * (i + 0.5) / steps
            h = (i + 1) * rise + 40
            Rm = Matrix.Rotation(a, 4, "Z")
            block(pc, WALL, (rr * math.cos(a), rr * math.sin(a), h / 2 - 3), (28, rr * math.pi / steps + 1.0, h - 6), bevel=3.0, lump=0.7, res=24, rotm=Rm, wonky=0.4, chips=0.9)
        rail = [Vector((rr * math.cos(math.pi - math.pi * t), rr * math.sin(math.pi - math.pi * t), 400 * t + 140)) for t in [i / 60 for i in range(61)]]
        braid(pc, rail, 8.0, n=3, turns=12, sr=5.6, mat=WALL, phase=0.0)
        for i in range(0, steps + 1, 3):
            t = i / steps
            x, y, z = rr * math.cos(math.pi - math.pi * t), rr * math.sin(math.pi - math.pi * t), 400 * t + 40
            braid(pc, line_pts((x, y, z), (x, y, z + 100), 8), 5.0, n=3, turns=1.0, sr=3.6, mat=WALL, phase=0.0)
    rc = (r0 + r1) / 2
    marble_trunk(pc, -rc, 0, 0, 220, 26, strands=6, turns=1.0, flare=0.5, roots=True, leaves=True, sprig=False, phase=0.0, nroots=6, root_reach=2.0)
    marble_trunk(pc, rc, 0, 400, 640, 24, strands=6, turns=1.0, flare=0.0, roots=False, leaves=True, sprig=True, phase=0.0)
    for k in range(6):
        a = math.pi - math.pi * (k + 0.5) / 6
        pc.hull_pts([(rr * math.cos(a + dd), rr * math.sin(a + dd), z) for rr in (r0, r1) for dd in (-0.27, 0.27) for z in (0, 400 * (k + 1) / 6)])
    X.HEIGHT[name] = 700
    return pc.finish("Stairs")


# ---------------------------------------------------------------- throne and hall furniture
def make_throne(name="SM_ElfCastleInt_Throne_Living_Tree"):
    """The throne is a living marble tree: a seat grown from its roots, a high back of twisted marble limbs that arch over in a
    pointed crown with gold-leaf veins and leaves. 160 wide, 330 tall. Faces +y (seat front); place on the dais."""
    pc = Piece(name)
    rng = pc.rng
    block(pc, WALL, (0, 0, 24), (130, 100, 48), bevel=5.0, lump=1.0, res=20, wonky=0.8, chips=1.4)
    block(pc, BAN, (0, 6, 52), (112, 84, 16), bevel=6.0, lump=1.2, res=16)
    for sx in (-1, 1):
        braid(pc, [Vector((sx * 58, 30 - 28 * t, 50 + 40 * t)) for t in [i / 10 for i in range(11)]], 9.0, n=3, turns=2.0, sr=6.0, mat=WALL, phase=sx)
        block(pc, WALL, (sx * 58, -4, 98), (16, 66, 14), bevel=4.0, lump=0.6, res=12)
    for sx in (-1, 1):  # the back: two great trunks rising and meeting in a pointed arch
        pts = []
        for i in range(30):
            t = i / 29
            z = 40 + 260 * t
            x = sx * (62 - 62 * (max(0.0, t - 0.55) / 0.45) ** 1.6)
            pts.append(Vector((x, -44 + 4 * math.sin(t * 6), z)))
        braid(pc, pts, 15.0, n=4, turns=4.0, sr=9.0, mat=WALL, phase=sx, rfn=lambda u: 1.0 - 0.3 * u)
        for u in (0.3, 0.55, 0.8):
            p = pts[int(u * 29)]
            leaf_cluster(pc, p + Vector((sx * 10, 0, 0)), (sx, 0.2, 0.5), count=8, size=18)
    for sx in (-1, 1):  # inner arch ribs
        pts = [Vector((sx * (50 - 50 * t ** 1.4), -44, 90 + 190 * t)) for t in [i / 14 for i in range(15)]]
        tube(pc, pts, [4.5] * 15, seg=6, mat=WALL, wobble=0.05)
    block(pc, WALL, (0, -46, 150), (96, 8, 130), bevel=2.0, lump=0.5, res=14)   # back panel
    hm = scroll_panel(110, 100, seed=71)
    relief(pc, hm, (-55, -41, 100), (1, 0, 0), (0, 0, 1), (0, 1, 0), 110, 100, WALL, scale=1.2) if False else None
    for u, z in ((0.0, 296),):
        poly_extrude(pc, [(u + x_, z - 30 + y_) for x_, y_ in leaf_poly(30, 64)], -50, -42, METAL)
    pc.hull_box(-72, 72, -52, 50, 0, 100)
    pc.hull_box(-72, 72, -52, -36, 100, 320)
    X.HEIGHT[name] = 340
    return pc.finish("Furniture")


def make_backdrop(name="SM_ElfCastleInt_Throne_Backdrop_Arch_800"):
    """A tall arched screen behind the throne: two marble tree pillars, a pointed arch of twisted marble, tracery and a carved scroll
    tympanum. 800 wide, 1000 tall. Back to the wall at y = 0, centred in x."""
    pc = Piece(name)
    for sx in (-1, 1):
        marble_trunk(pc, sx * 330, 0, 0, 560, 36, strands=7, turns=1.0, rfn=lambda u: 1.0 + 0.8 * max(0, 1 - u / 0.12) ** 2, roots=True, leaves=True, sprig=True, phase=0.0, nroots=6, root_reach=2.0)
        X.cap(pc, sx * 330, 0, 580, 36)
    pts = [Vector(p) for p in arch_pts(-330, 330, 600, 0.5, 0, n=22)]
    braid(pc, pts, 19.0, n=4, turns=9.0, sr=10.0, mat=WALL, phase=0.0)
    braid(pc, [Vector(p) for p in arch_pts(-290, 290, 606, 0.44, 0, n=20)], 8.0, n=3, turns=7.0, sr=5.5, mat=WALL, phase=1.0, core=False)
    top = 600 + 0.5 * 660 * math.sin(math.radians(60))
    # tympanum panel with carved scroll, pierced by a rose
    outline = [(x, z) for x, z in pointed_arch(0, 600, 330, 0.5, 18)]
    poly_extrude(pc, [(-330, 600)] + outline[1:-1] + [(330, 600)], -14, -2, WALL)
    carve_face(pc, "scroll", (0, -1.0, 700), (1, 0, 0), (0, 0, 1), (0, 1, 0), 560, 160, seed=77, scale=1.3)
    block(pc, METAL, (0, 4, 780), (24, 10, 24), bevel=4.0, lump=0.4, res=6)
    for k in range(10):
        a = TAU * k / 10
        tube(pc, [(0, 6, 780), (46 * math.cos(a), 6, 780 + 46 * math.sin(a))], [2.4, 2.4], seg=5, mat=METAL, wobble=0.0)
    pc.hull_box(-366, -294, -36, 36, 0, 560)
    pc.hull_box(294, 366, -36, 36, 0, 560)
    X.HEIGHT[name] = 1000
    return pc.finish("Furniture")


def make_banquet_table(name="SM_ElfCastleInt_Table_Banquet_800"):
    pc = Piece(name)
    block(pc, ROOF, (0, 0, 84), (800, 120, 10), bevel=3.0, lump=0.6, res=34, chips=0.6, wonky=0.4)
    block(pc, WALL, (0, 0, 76), (780, 100, 8), bevel=2.5, lump=0.5, res=40)
    carve_face(pc, "plait", (0, -60.5, 70), (1, 0, 0), (0, 0, 1), (0, -1, 0), 760, 14, seed=81, strands=2, scale=1.0)
    for x in (-300, 0, 300):
        for sy in (-1, 1):
            braid(pc, [Vector((x + 18 * math.sin(t * 3.0) * 0, sy * 36 * (1 - 0.3 * t), 80 * (1 - t))) for t in [i / 12 for i in range(12, -1, -1)]], 11.0, n=3, turns=2.0, sr=7.5, mat=TIM, phase=x)
        block(pc, WALL, (x, 0, 4), (60, 100, 8), bevel=3.0, lump=0.5, res=20)
    braid(pc, line_pts((-290, 0, 20), (290, 0, 20), 24), 6.0, n=3, turns=6, sr=4.5, mat=TIM)
    pc.hull_box(-400, 400, -60, 60, 0, 90)
    X.HEIGHT[name] = 100
    return pc.finish("Furniture")


def make_council_table(name="SM_ElfCastleInt_Table_Council_Round"):
    pc = Piece(name)
    lathe(pc, [(0.1, 80), (160, 80), (166, 86), (160, 92), (0.1, 92)], 56, ROOF)
    lathe(pc, [(0.1, 74), (150, 74), (150, 80), (0.1, 80)], 56, WALL)
    marble_trunk(pc, 0, 0, 0, 78, 36, strands=8, turns=1.0, rfn=lambda u: 1.0 + 0.8 * max(0, 1 - u / 0.2) ** 2, roots=True, leaves=False, sprig=False, phase=0.0, nroots=6, root_reach=2.0)
    tube(pc, [(130 * math.cos(TAU * i / 48), 130 * math.sin(TAU * i / 48), 93) for i in range(49)], [1.8] * 49, seg=5, mat=METAL, wobble=0.0)
    pc.hull_box(-166, 166, -166, 166, 0, 94)
    X.HEIGHT[name] = 100
    return pc.finish("Furniture")


def make_chair_high(name="SM_ElfCastleInt_Chair_High"):
    pc = Piece(name)
    for sx in (-1, 1):
        for sy in (-1, 1):
            braid(pc, line_pts((sx * 22, sy * 22, 0), (sx * 22, sy * 22, 46), 8), 4.0, n=3, turns=1.0, sr=3.0, mat=TIM, phase=sx + sy)
    block(pc, TIM, (0, 0, 48), (52, 52, 6), bevel=2.0, lump=0.5, res=14)
    block(pc, BAN, (0, 0, 56), (46, 46, 10), bevel=4.0, lump=0.8, res=12)
    for sx in (-1, 1):
        braid(pc, [Vector((sx * 22, -24 + 3 * t, 50 + 100 * t)) for t in [i / 10 for i in range(11)]], 4.0, n=3, turns=3.0, sr=3.0, mat=TIM, phase=sx)
    tube(pc, [(x_, -24, 150 - 18 * math.sin(math.pi * (x_ + 22) / 44)) for x_ in range(-22, 23, 4)], [3.4] * 12, seg=6, mat=TIM)
    pts = [(x_, -24.5, z_ + 96) for x_, z_ in pointed_arch(0, 0, 21, 1.0, 10)]
    tube(pc, pts, [2.4] * 21, seg=5, mat=METAL, wobble=0.0)
    pc.hull_box(-26, 26, -26, 26, 0, 60)
    pc.hull_box(-26, 26, -28, -20, 60, 150)
    X.HEIGHT[name] = 160
    return pc.finish("Furniture")


def make_bench_hall(name="SM_ElfCastleInt_Bench_Hall_400"):
    pc = Piece(name)
    block(pc, TIM, (0, 0, 46), (400, 44, 8), bevel=2.5, lump=0.5, res=30)
    for x in (-170, 170):
        for sy in (-1, 1):
            braid(pc, line_pts((x, sy * 14, 0), (x, sy * 14, 44), 8), 6.0, n=3, turns=1.0, sr=4.4, mat=WALL, phase=x)
        block(pc, WALL, (x, 0, 3), (40, 44, 6), bevel=2.0, lump=0.4, res=14)
    braid(pc, line_pts((-170, 0, 18), (170, 0, 18), 20), 4.0, n=3, turns=5, sr=3.0, mat=TIM)
    pc.hull_box(-200, 200, -22, 22, 0, 50)
    X.HEIGHT[name] = 60
    return pc.finish("Furniture")


def make_chandelier(name="SM_ElfCastleInt_Chandelier_Grand"):
    """A grand chandelier: three nested braided marble rings hung on branching marble chains, sixteen glowing pods. Pivot at the ceiling, hangs 380."""
    pc = Piece(name)
    zc = -300.0
    for R, cnt, off in ((90, 6, 0.0), (170, 10, 0.3)):
        ring = [(R * math.cos(TAU * i / 60), R * math.sin(TAU * i / 60), zc - (0 if R < 100 else 30)) for i in range(61)]
        braid(pc, ring, 8.0, n=3, turns=20, sr=5.5, mat=WALL, phase=R)
        for k in range(cnt):
            a = TAU * (k + off) / cnt
            I.lamp_pod(pc, (R * math.cos(a), R * math.sin(a), zc - (0 if R < 100 else 30) + 8), 1.0)
            leaf_cluster(pc, (R * math.cos(a), R * math.sin(a), zc - (0 if R < 100 else 30) - 6), (math.cos(a) * 0.4, math.sin(a) * 0.4, -1), count=3, size=10)
    for k in range(5):
        a = TAU * (k + 0.2) / 5
        pts = [Vector((0, 0, -8)), Vector((50 * math.cos(a), 50 * math.sin(a), -110)), Vector((170 * math.cos(a), 170 * math.sin(a), zc - 30))]
        tube(pc, pts, [5, 4, 4], seg=6, mat=WALL)
    tube(pc, [(0, 0, 0), (0, 0, -300)], [7, 5], seg=7, mat=WALL)
    block(pc, METAL, (0, 0, -6), (26, 26, 12), bevel=4.0, lump=0.3, res=4)
    pc.hull_box(-6, 6, -6, 6, -330, 0)
    X.HEIGHT[name] = 400
    return pc.finish("Lamps")


def make_candelabra(name="SM_ElfCastleInt_Candelabra_Tall"):
    pc = Piece(name)
    marble_trunk(pc, 0, 0, 0, 190, 16, strands=5, turns=1.0, flare=0.7, roots=True, leaves=False, sprig=False, phase=0.0, nroots=5, root_reach=1.8)
    for k in range(5):
        a = TAU * k / 5
        pts = [Vector((0, 0, 170)) + Vector((math.cos(a), math.sin(a), 0)) * (46 * t) + Vector((0, 0, 40 * math.sin(t * 1.6))) for t in [i / 10 for i in range(11)]]
        tube(pc, pts, [6 - 3.2 * i / 10 for i in range(11)], seg=6, mat=WALL, wobble=0.06)
        I.lamp_pod(pc, (pts[-1].x, pts[-1].y, pts[-1].z), 0.5)
    pc.hull_box(-30, 30, -30, 30, 0, 230)
    X.HEIGHT[name] = 260
    return pc.finish("Lamps")


def make_banner_long(name="SM_ElfCastleInt_Banner_Hall_Long"):
    """A long hall banner hanging from a gold rod at the ceiling (pivot), 110 wide, 560 long, pointed end with a leaf emblem."""
    pc = Piece(name)
    braid(pc, line_pts((-70, 0, -4), (70, 0, -4), 12), 4.5, n=2, turns=2, sr=3.4, mat=METAL)
    nx, nz = 10, 36
    for s in (1, -1):
        for i in range(nx):
            for j in range(nz):
                def pt(a, b):
                    u = (a / nx - 0.5) * 110
                    v = -(b / nz) * 560
                    tp = 1 - 0.7 * max(0.0, (b / nz - 0.84) / 0.16) * 0.0
                    vz = v + 60 * max(0.0, (b / nz - 0.86) / 0.14) * (1 - abs(u) / 55.0) * 0 - 70 * max(0.0, (b / nz - 0.82) / 0.18) * (abs(u) / 55.0)
                    return (u, s * 2.2 + 5 * math.sin(v * 0.03 + u * 0.05), vz - 14)
                q = [pc.v(pt(i, j)), pc.v(pt(i + 1, j)), pc.v(pt(i + 1, j + 1)), pc.v(pt(i, j + 1))]
                try:
                    pc.bm.faces.new(q if s > 0 else q[::-1]).material_index = BAN
                except ValueError:
                    pass
    pc.fix_since_mark()
    poly_extrude(pc, [(u, -330 + v) for u, v in leaf_poly(46, 130)], 3.0, 4.4, METAL)
    pc.hull_box(-60, 60, -4, 4, -560, 0)
    X.HEIGHT[name] = 560
    return pc.finish("Lamps")


def make_door_double(name="SM_ElfCastleInt_Door_Grand_Double"):
    """Two tall pointed-arch leaves (planks with gold straps and a carved leaf boss), for a 170-wide doorway in Hall_Wall_Door.
    Pivot at the middle of the doorway floor, closed; each leaf is 85 wide, 330 tall at the apex."""
    pc = Piece(name)
    half, spring, rk = 85.0, 330.0, 1.3
    x = -half
    while x < half - 0.5:
        x1 = min(half, x + 14.0)
        xc = (x + x1) / 2
        t = (arch_top(xc, half, spring, rk) or spring) - 3
        block(pc, TIM, (xc, 0, t / 2), (x1 - x - 1.0, 7, t), bevel=1.2, lump=0.3, res=50)
        x = x1
    for bz in (60, 160, 260):
        block(pc, METAL, (0, -4.5, bz), (2 * half - 6, 2.0, 9), bevel=0.8, lump=0.1, res=80)
    for sx in (-1, 1):
        poly_extrude(pc, [(sx * 42 + u, 130 + v) for u, v in leaf_poly(36, 100)], -6, -4.2, METAL)
        block(pc, METAL, (sx * 6, -6, 150), (4, 5, 24), bevel=1.2, lump=0.1, res=8)
    block(pc, ROOF, (0, 0, 4), (2 * half, 12, 8), bevel=1.5, lump=0.2, res=20)
    pc.hull_box(-half, half, -4, 4, 0, 330)
    X.HEIGHT[name] = 340
    return pc.finish("Doors")


def make_brazier_stand(name="SM_ElfCastleInt_Brazier_Stand_Tall"):
    ob = X.make_brazier(name)
    return ob


# ---------------------------------------------------------------- build list
def reuse(name, fn, height=100):
    def run():
        ob = fn(name)
        X.HEIGHT[name] = height
        return ob
    return run


JOBS = [
    (P + "Wall_Hall_Straight_400x800", lambda: make_hall_wall(P + "Wall_Hall_Straight_400x800", "straight")),
    (P + "Wall_Hall_Window_400x800", lambda: make_hall_wall(P + "Wall_Hall_Window_400x800", "window")),
    (P + "Wall_Hall_Door_400x800", lambda: make_hall_wall(P + "Wall_Hall_Door_400x800", "door")),
    (P + "Wall_Hall_Gallery_400x800", lambda: make_hall_wall(P + "Wall_Hall_Gallery_400x800", "gallery")),
    (P + "Wall_Hall_GreatWindow_800x800", lambda: make_hall_wall(P + "Wall_Hall_GreatWindow_800x800", "great", W=800.0)),
    (P + "Pillar_Tree_800", make_pillar),
    (P + "Vault_Bay_800", make_vault_bay),
    (P + "Gallery_Floor_400", make_gallery_floor),
    (P + "Gallery_Floor_Edge_400", lambda: make_gallery_floor(P + "Gallery_Floor_Edge_400", edge=True)),
    (P + "Gallery_Arch_800", make_gallery_arch),
    (P + "Gallery_Balustrade_400", reuse(P + "Gallery_Balustrade_400", I.make_balustrade, 100)),
    (P + "Floor_Marble_Slab_400", make_floor_slab),
    (P + "Floor_Marble_Inlay_400", make_floor_inlay),
    (P + "Floor_Dais_Steps_800", make_dais),
    (P + "Carpet_Runner_400", make_carpet),
    (P + "Stairs_Grand_Straight_400", make_stairs_grand_straight),
    (P + "Stairs_Spiral_Tree", make_stairs_spiral_tree),
    (P + "Stairs_Sweep_Curved_180", make_stairs_sweep),
    (P + "Throne_Living_Tree", make_throne),
    (P + "Throne_Backdrop_Arch_800", make_backdrop),
    (P + "Table_Banquet_800", make_banquet_table),
    (P + "Table_Council_Round", make_council_table),
    (P + "Chair_High", make_chair_high),
    (P + "Bench_Hall_400", make_bench_hall),
    (P + "Chandelier_Grand", make_chandelier),
    (P + "Candelabra_Tall", make_candelabra),
    (P + "Banner_Hall_Long", make_banner_long),
    (P + "Door_Grand_Double", make_door_double),
    (P + "Brazier_Stand_Tall", make_brazier_stand),
    (P + "Wall_Chamber_Straight_400", lambda: make_chamber_wall(P + "Wall_Chamber_Straight_400", "plain")),
    (P + "Wall_Chamber_Window_400", lambda: make_chamber_wall(P + "Wall_Chamber_Window_400", "window")),
    (P + "Wall_Chamber_Door_400", lambda: make_chamber_wall(P + "Wall_Chamber_Door_400", "door")),
]


def build_all(only=None):
    for name, fn in JOBS:
        if only and not any(o in name for o in only):
            continue
        print("BUILD", name, flush=True)
        fn()


def hero_hall(path, samples):
    N = lambda k: P + k
    pl = []
    for x in (-600, -200, 200, 600):
        for y in (-200, 200):
            pl.append((N("Floor_Marble_Inlay_400" if (x in (-200, 200) and y == 200) else "Floor_Marble_Slab_400"), x, y, 0, 0))
    for x, k in ((-600, "Wall_Hall_Straight_400x800"), (-200, "Wall_Hall_Window_400x800"), (200, "Wall_Hall_Window_400x800"), (600, "Wall_Hall_Straight_400x800")):
        pl.append((N(k), x, -440, 0, 0))
    for y, k in ((-200, "Wall_Hall_Window_400x800"), (200, "Wall_Hall_Gallery_400x800")):
        pl.append((N(k), -840, y, 0, -90))
    for x in (-800, 0, 800):
        for y in (-400, 400):
            pl.append((N("Pillar_Tree_800"), x, y, 0, 0))
    for x in (-400, 400):
        pl.append((N("Vault_Bay_800"), x, 0, 800, 0))
        pl.append((N("Chandelier_Grand"), x, 0, 800 + 330, 0))
    pl.append((N("Floor_Dais_Steps_800"), 0, -200, 0, 180))
    pl.append((N("Throne_Backdrop_Arch_800"), 0, -398, 0, 0))
    pl.append((N("Throne_Living_Tree"), 0, -300, 180, 0))
    pl += [(N("Brazier_Stand_Tall"), -380, -120, 0, 0), (N("Brazier_Stand_Tall"), 380, -120, 0, 0)]
    pl += [(N("Carpet_Runner_400"), 0, 200, 1, 0), (N("Carpet_Runner_400"), 0, 600, 1, 0)]
    pl += [(N("Table_Banquet_800"), -430, 150, 0, 90), (N("Table_Banquet_800"), 430, 150, 0, 90)]
    for y in (-100, 0, 100, 200, 300):
        pl += [(N("Chair_High"), -520, y + 0, 0, -90), (N("Chair_High"), 520, y, 0, 90)] if False else []
    pl += [(N("Chair_High"), -330, y, 0, 90) for y in (-40, 150, 340)] + [(N("Chair_High"), 330, y, 0, -90) for y in (-40, 150, 340)]
    pl += [(N("Banner_Hall_Long"), -600, -396, 800, 0), (N("Banner_Hall_Long"), 600, -396, 800, 0)]
    pl += [(N("Candelabra_Tall"), -770, 300, 0, 0), (N("Candelabra_Tall"), 770, 300, 0, 0)]
    # gallery along the left wall, 400 up
    pl += [(N("Gallery_Floor_Edge_400"), -600, -200, 400, -90), (N("Gallery_Floor_Edge_400"), -600, 200, 400, -90)]
    pl += [(N("Gallery_Balustrade_400"), -400, y, 400, 90) for y in (-200, 200)]
    C.render_scene(path, pl, (500, 1750, 330), (-60, -300, 420), lens=22, res=(2600, 1500), samples=samples, sun=None, ground=True, sky=(0.35, 0.42, 0.55, 0.5), gsize=6000,
                   lights=(((0, 0, 700), 900000), ((-400, 300, 500), 500000), ((400, 300, 500), 500000), ((0, -250, 400), 400000), ((-700, 0, 600), 300000)), gz=-26)


def main():
    argv = sys.argv
    args = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    fbx_dir, render_dir = args[0], args[1]
    os.makedirs(render_dir, exist_ok=True)
    E.reset_scene()
    E.make_materials()
    rename_materials()
    only = os.environ.get("CASTLE_ONLY")
    build_all(only.split(",") if only else None)
    C.finalize_meshes()
    if os.environ.get("CASTLE_SCENE"):
        hero_hall(os.path.join(render_dir, "elf_castle_hall.png"), int(os.environ.get("ELF_SAMPLES", 48)))
        return
    E.export_all(fbx_dir)
    if len(args) > 2 and args[2] == "norender":
        return
    C.set_left_pivot((P + "Gallery_Arch", P + "Stairs_Grand"))
    for _c, nm, ob, _h in E.PIECES:
        if nm.startswith((P + "Wall_", P + "Throne_")):
            ob.data.transform(Matrix.Rotation(math.pi, 4, "Z"))   # the preview camera looks from -y: show the room side
    names = [nm for _, nm, _o, _h in E.PIECES]
    layout = [names] if only else SHEETS(names)
    C.render_layout(os.path.join(render_dir, os.environ.get("CASTLE_OUT", "elf_castle_int_sheet.png")), layout,
                    res=tuple(int(v) for v in os.environ.get("ELF_RES", "2600x2000").split("x")),
                    tilt=float(os.environ.get("ELF_TILT", 58)), samples=int(os.environ.get("ELF_SAMPLES", 32)))


def SHEETS(names):
    N = lambda k: P + k
    return [
        [N("Wall_Hall_Straight_400x800"), N("Wall_Hall_Window_400x800"), N("Wall_Hall_Door_400x800"), N("Wall_Hall_Gallery_400x800"), N("Wall_Hall_GreatWindow_800x800"),
         N("Pillar_Tree_800"), N("Vault_Bay_800"), N("Gallery_Floor_Edge_400"), N("Gallery_Arch_800")],
        [N("Floor_Marble_Slab_400"), N("Floor_Marble_Inlay_400"), N("Floor_Dais_Steps_800"), N("Carpet_Runner_400"), N("Gallery_Floor_400"), N("Gallery_Balustrade_400"),
         N("Stairs_Grand_Straight_400"), [N("Stairs_Spiral_Tree"), N("Stairs_Spiral_Tree")], N("Stairs_Sweep_Curved_180")],
        [N("Throne_Living_Tree"), N("Throne_Backdrop_Arch_800"), N("Table_Banquet_800"), N("Table_Council_Round"), N("Chair_High"), N("Bench_Hall_400"), N("Candelabra_Tall"),
         N("Brazier_Stand_Tall"), N("Door_Grand_Double")],
        [N("Wall_Chamber_Straight_400"), N("Wall_Chamber_Window_400"), N("Wall_Chamber_Door_400")],
    ]


if __name__ == "__main__":
    main()
