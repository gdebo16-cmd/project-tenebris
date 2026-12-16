"""
Elf CASTLE exterior kit: a modular castle grown from living marble trees.

Run (pip install bpy, numpy, pillow):
    python elf_castle.py <fbx dir> <render dir> [norender]
Quick test: CASTLE_ONLY=Wall_Straight,Gate builds just those pieces (substring match). CASTLE_OUT, ELF_RES, ELF_SAMPLES, ELF_ZOOM, ELF_TILT.

Units: 1 unit = 1 cm. Grid 400. Same rules as the elf kit (PR 21):
  * Walls run along +X from the pivot (x 0..400), centred on Y, outside is -Y, inside +Y. Curtain walls are 400 x 800 (two
    storeys), 140 thick; the wall-walk (SM_ElfCastle_Wall_Walk_400) sits on top at z = 800.
  * Round towers (R 300), marble trees, pillars, gatehouse (800 wide, centred) and clutter are centred on the pivot; towers stack every 400.
  * Each piece is its own mesh with UCX_ collision hulls. Shading is baked into vertex colour "Shade" (R crevice light, G edge wear, B moss).
Material slots, always in this order (same names as the elf kit exterior): M_Elf_Wall (marble), M_Elf_Roof (slate leaf tiles),
M_Elf_Timber (bark, wood), M_Elf_Metal (gold), M_Elf_Foliage, M_Elf_Banner, M_Elf_Glass. Unreal swaps by slot name: MI_Elf_*.
"""
from common import *  # noqa: F401,F403
import common as C

P = "SM_ElfCastle_"
WH = 800.0     # curtain wall height
WT = 140.0     # curtain wall thickness


def cap(pc, x, y, z, R, mat=WALL):
    """Moulded capital where a marble trunk meets the stonework above: a flaring ring with a leaf collar."""
    lathe(pc, [(R * 0.9, z - 30), (R * 1.15, z - 22), (R * 1.5, z - 10), (R * 1.9, z - 2), (R * 2.0, z + 8), (R * 1.7, z + 16), (0.1, z + 16)], 28, mat, cx=x, cy=y)
    for k in range(10):
        a = TAU * k / 10
        pc.push(Matrix.Translation((x + R * 1.45 * math.cos(a), y + R * 1.45 * math.sin(a), z - 18)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z"))
        poly_extrude(pc, [(u, v) for u, v in leaf_poly(R * 0.5, R * 1.3)], -2.2, 2.2, mat)
        pc.pop()


SPEC = {
    "straight": ([(100, 62, 70, 330, 1.7), (300, 62, 70, 330, 1.7)], [], [(200, 26, 18)]),
    "window": ([], [(100, 48, 250, 520, 1.75), (300, 48, 250, 520, 1.75)], [(200, 26, 18)]),
    "postern": ([], [(200, 62, 0, 250, 1.5)], [(50, 22, 15), (350, 22, 15)]),
    "gate": ([], [(400, 215, 0, 300, 0.7)], [(46, 40, 26), (754, 40, 26)]),
    "star_plain": ([(106, 45, 40, 170, 1.2)], [], []),
    "star_window": ([], [(106, 36, 100, 190, 1.0)], []),
    "star_gate": ([], [(208, 58, 0, 150, 1.0)], []),
    "star_door": ([], [(106, 58, 0, 150, 1.0)], []),
    "hex_door": ([], [(95, 55, 0, 150, 1.0)], []),
    "hex_window": ([], [(95, 36, 100, 190, 1.0)], []),
    "hex_plain": ([], [], []),
    "palace": ([(150, 85, 70, 560, 1.0), (650, 85, 70, 560, 1.0)], [], [(400, 36, 24)]),
    "palace_window": ([], [(400, 215, 250, 760, 0.6)], [(60, 34, 22), (740, 34, 22)]),
}


def cornice(pc, W, H, T):
    """Moulded top of a curtain wall: two stepped bands, a carved leaf frieze, and a row of small pointed arches on corbels."""
    rng = pc.rng
    for zc, dd, hh in ((H - 14, T + 22, 15), (H - 31, T + 12, 18), (H - 50, T + 4, 20)):
        hx = 0.0
        while hx < W - 0.5:
            xe = min(W, hx + rng.uniform(80, 130))
            if W - xe < 50:
                xe = W
            block(pc, WALL, ((hx + xe) / 2, 0, zc), (xe - hx - 1.2, dd, hh - 1.2), bevel=2.6, lump=0.5, res=13, wonky=0.3, chips=1.0)
            hx = xe
    for sgn in (-1, 1):
        k = 11.0
        while k < W:  # leaf frieze under the cornice, both faces
            poly_extrude(pc, [(k + x_, H - 108 + z) for x_, z in leaf_poly(15, 46)], sgn * (T / 2 + 2) - 3, sgn * (T / 2 + 2) + 3, WALL)
            k += 21.0
        for cx in (50, 150, 250, 350):  # corbel table: little pointed arches carried on carved brackets
            for dx in (-40, 40):
                if not 8 < cx + dx < W - 8:
                    continue   # short faces (tower panels) only get the corbels that sit on them
                corbel(pc, cx + dx, sgn * (T / 2 + 4) - 5, sgn * (T / 2 + 4) + 5, H - 118, drop=34, w=15)


def castle_wall(pc, W, H, T, kind):
    """Curtain wall: marble ashlar that is real hand-laid stone, with pointed blind arches (or real windows / a postern) whose recesses
    carry carved leaf-vine scroll, living marble trees standing against the face as buttresses, a moulded cornice."""
    rng = pc.rng
    ci = T / 2 - 10.0     # core face
    arches, windows, trunks = SPEC[kind]    # arches: blind (cx, half, base, spring, rk); windows: real openings; trunks: (x, R_out, R_in)
    outlines = [opening_outline(cx, h, sp, b, rk) for cx, h, b, sp, rk in arches]
    wouts = [opening_outline(cx, h, sp, b, rk) for cx, h, b, sp, rk in windows]
    holes = outlines + wouts
    # the core, with real openings cut right through
    if wouts:
        pts = [(0, 0)]
        # one polygon with the openings joined to the base line is hard for tessellation: build the core in columns instead
        xs = sorted(set([0, W] + [min(max(x, 0), W) for o in wouts for x, _ in o]))
        for xa, xb in zip(xs, xs[1:]):
            xm = (xa + xb) / 2
            lo = hi = None
            for o, (cx, h, b, sp, rk) in zip(wouts, windows):
                if abs(xm - cx) < h:
                    top = arch_top(xm - cx, h, sp, rk)
                    lo, hi = b, top
            if lo is None:
                box(pc, (xa, -ci, 0), (xb, ci, H - 1), WALL)
            else:
                if lo > 0:
                    box(pc, (xa, -ci, 0), (xb, ci, lo), WALL)
                box(pc, (xa, -ci, hi), (xb, ci, H - 1), WALL)
    else:
        box(pc, (0, -ci, 0), (W, ci, H - 1), WALL)
    z_hi = H - 118
    stone_relief(pc, 0, W, 24, z_hi, -T / 2, -1, holes, res=13.0, depth=16.0, proud=6.0, margin=7.0)
    stone_relief(pc, 0, W, 24, z_hi, T / 2, 1, holes, res=18.0, depth=14.0, proud=5.0, margin=7.0, fine=False)
    # plinth: big footing stones, splayed
    x = 0.0
    while x < W - 0.5:
        xe = min(W, x + rng.uniform(60, 100))
        if W - xe < 40:
            xe = W
        a = x + (1.0 if x > 0 else 0.6)
        b = xe - (1.0 if xe < W else 0.6)
        in_door = any(wb == 0 and a < wcx + wh and b > wcx - wh for (wcx, wh, wb, _s, _r) in windows)   # no footing stone across a doorway
        for sgn in (-1, 1):
            if not in_door:
                block(pc, WALL, ((a + b) / 2, sgn * (T / 2 + 2), 14), (b - a, 18, 28), bevel=3.6, lump=0.8, res=14, wonky=0.4, chips=1.8)
        x = xe
    cornice(pc, W, H, T)
    for cx, h, b, sp, rk in arches:
        for sgn in (-1, 1):
            blind_arch(pc, cx, sgn * ci, sgn, h, b, sp, rk, seed=int(cx) + (1 if sgn > 0 else 0))
    for (cx, h, b, sp, rk), o in zip(windows, wouts):
        voussoirs(pc, o[1:] if b > 0 else o, T + 6, ring=15 if kind != "gate" else 24, res=22 if kind != "gate" else 30)
        if kind == "palace_window":
            block(pc, WALL, (cx, 0, b - 7), (2 * h + 40, T + 18, 18), bevel=3.0, lump=0.5, res=16, wonky=0.4, chips=1.4)
            for sgn in (-1, 1):
                braid(pc, [Vector((x_, sgn * (T / 2 + 10), z_)) for x_, z_ in densify(opening_outline(cx, h + 16, sp, b - 10, rk), 14.0)], 9.0, n=3,
                      turns=12.0, sr=6.0, phase=cx, mat=WALL, core=False)
            pc.push(Matrix.Translation((cx, 0, 0)))
            deep_tracery(pc, h, b, sp, rk, 3, -10.0)
            pc.pop()
        elif kind == "gate":  # a gold portcullis, raised a little, and braided ribs framing the passage
            for sgn in (-1, 1):
                braid(pc, [Vector((x_, sgn * (T / 2 + 12), z_)) for x_, z_ in densify(opening_outline(cx, h + 22, sp, 0, rk), 14.0)], 12.0, n=3,
                      turns=12.0, sr=8.0, phase=cx, mat=WALL, core=False)
            y0 = -T / 2 + 70
            xb = cx - h + 18
            while xb < cx + h - 10:
                t = arch_top(xb - cx, h, sp, rk) or sp
                block(pc, METAL, (xb, y0, (t + 120) / 2), (6, 6, t - 120), bevel=1.2, lump=0.2, res=40)
                xb += 36
            for zz in (150, 250, 350, 450):
                t = arch_top(0, h, sp, rk)
                if zz < t - 60:
                    wd = (arch_top(0, h, sp, rk) and h) or h
                    xs_ = [x_ for x_, z_ in o if abs(z_ - zz) < 6] or [cx - h, cx + h]
                    block(pc, METAL, (cx, y0 - 2, zz), (min(2 * h - 10, 2 * (h - max(0, (zz - sp)) * 0.35)) , 5, 7), bevel=1.2, lump=0.2, res=40)
            for sgn in (-1, 1):
                block(pc, METAL, (cx + sgn * (h - 4), y0, 150), (9, 12, 300), bevel=2.0, lump=0.3, res=40)
        elif b > 0:
            block(pc, WALL, (cx, 0, b - 7), (2 * h + 34, T + 18, 16), bevel=3.0, lump=0.5, res=14, wonky=0.4, chips=1.4)
            for sgn in (-1, 1):
                braid(pc, [Vector((x_, sgn * (T / 2 + 10), z_)) for x_, z_ in densify(opening_outline(cx, h + 14, sp, b - 10, rk), 12.0)], 7.0, n=3,
                      turns=7.0, sr=4.8, phase=cx, mat=WALL, core=False)
            big_tracery(pc, h, b, sp, rk, y=0.0, lights=1) if False else None
            tz = arch_top(0, h, sp, rk)
            # glass in a slim gold frame with a pointed-leaf tracery head
            n0 = int(2 * h / 7)
            for i in range(n0):
                xa, xb = cx - h + 2 * h * i / n0, cx - h + 2 * h * (i + 1) / n0
                t = arch_top((xa + xb) / 2 - cx, h, sp, rk) or sp
                box(pc, (xa, -2, b), (xb, 2, t), GLASS)
            block(pc, METAL, (cx, -3, (b + sp) / 2), (3.4, 4, sp - b), bevel=1.0, lump=0.1, res=60)
            tube(pc, [(cx + (h - 5) * math.cos(a), -3, sp + 0.2 * h + (h - 5) * 0.9 * math.sin(a)) for a in np.linspace(0, TAU, 25)], [1.8] * 25, seg=5, mat=METAL, wobble=0.0)
            poly_extrude(pc, [(cx + x_, tz - 94 + z_) for x_, z_ in leaf_poly(26, 60)], -3, 3, METAL)
        else:  # postern door: planked leaf with iron straps
            half = h
            leaf_pts = [(cx - half, 0)] + o[1:-1] + [(cx + half, 0)]
            poly_extrude(pc, leaf_pts, -4, 4, TIM)
            for kx in range(-6, 7):
                block(pc, TIM, (cx + kx * half / 6.6, -5.4, 120), (2.6, 2.4, 200), bevel=0.6, lump=0.2, res=60)
            for zz in (45, 130, 215):
                block(pc, METAL, (cx, -6.2, zz), (2 * half - 4, 2.4, 9), bevel=1.0, lump=0.2, res=40)
            for sgn in (-1, 1):
                braid(pc, [Vector((x_, sgn * (T / 2 + 10), z_)) for x_, z_ in densify(opening_outline(cx, half + 14, sp, 0, rk), 12.0)], 7.5, n=3,
                      turns=8.0, sr=5.0, phase=cx, mat=WALL, core=False)
    for (tx, Ro, Ri) in trunks:
        pcz = H - 118
        marble_trunk(pc, tx, -(T / 2 + Ro * 0.45), 0, pcz, Ro, strands=7, turns=0.8, flare=0.7, roots=True, leaves=True, sprig=True)
        cap(pc, tx, -(T / 2 + Ro * 0.45), pcz + 20, Ro)
        marble_trunk(pc, tx, T / 2 + Ri * 0.45, 0, pcz, Ri, strands=6, turns=0.8, flare=0.5, roots=False, leaves=True, sprig=False)
        cap(pc, tx, T / 2 + Ri * 0.45, pcz + 20, Ri)
    # hulls: the solid wall; open for real openings
    if wouts:
        for (cx, h, b, sp, rk) in windows:
            pass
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


def make_wall(name, kind):
    pc = Piece(name)
    castle_wall(pc, G, WH, WT, kind)
    HEIGHT[name] = WH
    return pc.finish("Walls")


# ---------------------------------------------------------------- walk, stairs
def parapet_run(pc, x0, x1, y0, y1, z0, h, face_y, direction, merlons=True):
    """A solid marble parapet (hand-laid stones on the outside face) with leaf-shaped merlons on top."""
    box(pc, (x0, y0 + 4, z0), (x1, y1 - 4, z0 + h), WALL)
    stone_relief(pc, x0, x1, z0 + 2, z0 + h - 4, face_y, direction, (), res=14.0, depth=14.0, proud=5.0, margin=4.0, fine=True)
    block(pc, WALL, ((x0 + x1) / 2, (y0 + y1) / 2, z0 + h - 6), (x1 - x0 - 1.0, y1 - y0 + 10, 14), bevel=3.0, lump=0.5, res=16, wonky=0.3, chips=1.0)
    if merlons:
        n = int((x1 - x0) / 100)
        pitch = (x1 - x0) / n
        for i in range(n):
            c = x0 + (i + 0.5) * pitch
            poly_extrude(pc, [(c + u, z0 + h + v) for u, v in leaf_poly(pitch * 0.62, 96)], y0 + 2, y1 - 2, WALL)


def make_walk(name, W=G, D=WT, inner="rail"):
    """Wall-walk, pivot on the wall top (z = 0), x 0..W, centred on y, outside -y. Paved deck, leaf-merlon parapet outside,
    grown rail (or a second parapet) inside."""
    pc = Piece(name)
    rng = pc.rng
    y0, y1 = -D / 2 - 8, D / 2 + 8
    box(pc, (0, y0, 0), (W, y1, 16), WALL)
    y = y0
    while y < y1 - 1:
        yy = min(y1, y + rng.uniform(36, 52))
        if y1 - yy < 24:
            yy = y1
        x = 0.0
        while x < W - 0.5:
            xe = min(W, x + rng.uniform(64, 110))
            if W - xe < 40:
                xe = W
            block(pc, WALL, ((x + xe) / 2, (y + yy) / 2, 13), (xe - x - 1.6, yy - y - 1.6, 12), bevel=2.2, lump=0.55, res=22, wonky=0.4, chips=1.0)
            x = xe
        y = yy
    parapet_run(pc, 0, W, y0, y0 + 40, 16, 96, y0, -1)
    if inner == "parapet":
        parapet_run(pc, 0, W, y1 - 40, y1, 16, 96, y1, 1)
    else:
        railing(pc, [(0, y1 - 8), (W, y1 - 8)], h=96, post_gap=100, z0=16)
    for cx in range(0, int(W) + 1, 200):  # a living marble post every 2 m on the inside corner
        pass
    pc.hull_box(0, W, y0, y1, 0, 16)
    pc.hull_box(0, W, y0, y0 + 40, 16, 200)
    HEIGHT[name] = 200
    return pc.finish("Walls")


def make_stairs_wall(name):
    """A marble stair along the INSIDE of a curtain wall: 20 steps rising 400 over 800 (x 0..800). Stack a second one at x = 800, z = 400.
    Pivot on the wall's centre line; the flight stands on the inside (+y 70..250). Solid sculpted steps, a marble tree newel at the foot,
    twisted-marble handrail on the open side."""
    pc = Piece(name)
    rng = pc.rng
    steps, rise, run = 20, 20.0, 40.0
    y0, y1 = WT / 2, WT / 2 + 190
    for i in range(steps):
        xa = i * run
        h = (i + 1) * rise
        block(pc, WALL, (xa + run / 2, (y0 + y1) / 2, h / 2 - 3), (run - 1.0, y1 - y0 - 1, h - 6), bevel=2.4, lump=0.6, res=24, chips=0.8, wonky=0.4)
        block(pc, WALL, (xa + run / 2 + 2, (y0 + y1) / 2, h - 5), (run + 5, y1 - y0 + 7, 10), bevel=3.0, lump=0.7, res=18, wonky=0.5, chips=1.0)
    # a carved scroll on the outer cheek
    hm = scroll_panel(800, 90, seed=9)
    for k in range(1):
        pass
    c = [Vector((t * steps * run, y1 + 6, t * steps * rise + 40 + 14 * math.sin(t * 9))) for t in [i / 40 for i in range(41)]]
    braid(pc, c, 9.0, n=3, turns=8, sr=6.0, mat=WALL, phase=0.0)
    rail = [Vector((t * steps * run, y1 - 4, t * steps * rise + 102)) for t in [i / 40 for i in range(41)]]
    braid(pc, rail, 5.0, n=3, turns=10, sr=3.6, mat=WALL, phase=1.0)
    for i in range(0, steps + 1, 4):
        xx = i * run
        braid(pc, line_pts((xx, y1 - 4, i * rise), (xx, y1 - 4, i * rise + 100), 8), 4.0, n=3, turns=1.0, sr=3.2, mat=WALL, phase=0.0)
        leaf_cluster(pc, (xx, y1 - 4, i * rise + 104), (0, 0, 1), count=3, size=10)
    marble_trunk(pc, -14, y1 - 4, 0, 200, 14, strands=5, turns=1, flare=0.6, roots=True, leaves=True, sprig=False, phase=0.0)
    pc.hull_pts([(x, y, z) for x in (0, 800) for y in (y0, y1) for z in (0, (x / run) * rise)])
    return pc.finish("Stairs")


# ---------------------------------------------------------------- round towers (R 300, stack every 400)
TR, TT = 300.0, 70.0


def tower_ops(kind, loop):
    lancet = dict(half=30, spring=230, rk=1.9, sill=110)
    if kind == "door":
        return [dict(s=loop.s_of(-90), half=62, spring=210, rk=1.5, sill=0)] + [dict(lancet, s=loop.s_of(d)) for d in (-30, 30, 150, 210)]
    if kind == "base":
        return [dict(lancet, s=loop.s_of(d), sill=150) for d in (-45, 45, 135, 225)]
    if kind == "mid":
        return [dict(lancet, s=loop.s_of(d)) for d in (-135, -90, -45, 0, 45, 90, 135, 180)]
    return []


def tower_trunks(pc, H, kind, loop, ops):
    """Six living marble trees standing against the drum, one strand pattern that continues from level to level (1 turn, phase 0)."""
    rr = TR + TT / 2 + 18
    for k in range(6):
        a = TAU * (k + 0.5) / 6
        if kind == "door" and abs(((a + math.pi / 2) + math.pi) % TAU - math.pi) < 0.6:
            continue
        x, y = rr * math.cos(a), rr * math.sin(a)
        if kind in ("door", "base"):
            rf = lambda u: 1.0 + 0.95 * max(0.0, 1 - u / 0.22) ** 2
        else:
            rf = lambda u: 1.0
        marble_trunk(pc, x, y, 0, H, 26, strands=6, turns=1.0, rfn=rf, roots=kind in ("door", "base"), leaves=True, sprig=True, phase=0.7 * k, nroots=5)


def make_tower_round(name, kind):
    pc = Piece(name)
    H = G
    loop = Loop(TR, TR, 900)
    ops = tower_ops(kind, loop)
    curved_wall(pc, loop, H, TT, ops, frieze=False)
    tower_trunks(pc, H, kind, loop, ops)
    rr = (TR - TT / 2) - 4
    lathe(pc, [(0.1, H - 24), (rr, H - 24), (rr, H - 12), (0.1, H - 12)], 48, WALL)
    for z in (H - 8,):  # a moulded ring where this level meets the next
        pass
    E.hull_ring(pc, loop, H, ops, TT)
    HEIGHT[name] = H
    return pc.finish("Towers")


def make_tower_top(name="SM_ElfCastle_Tower_Round_Top"):
    """Battlement: the trees flare into carved capitals that carry a wide ring (machicolation) with a leaf-merlon parapet.
    Pivot on top of the last level (z = 0)."""
    pc = Piece(name)
    rng = pc.rng
    loop = Loop(TR, TR, 900)
    rr = TR + TT / 2 + 18
    for k in range(6):
        a = TAU * (k + 0.5) / 6
        x, y = rr * math.cos(a), rr * math.sin(a)
        marble_trunk(pc, x, y, 0, 150, 26, strands=6, turns=1.0, rfn=lambda u: 1.0, roots=False, leaves=True, sprig=False, phase=0.7 * k)
        cap(pc, x, y, 168, 26)
    N = int(loop.L / 11.0)
    for i in range(N):  # the wall carries on up to the ring
        wedge(pc, loop, loop.L * i / N, loop.L * (i + 1) / N, 0, 190, -TT / 2, TT / 2, WALL)
    RO = TR + 105
    for k in range(48):  # ring slab: a course of stones, corbelled out
        a0, a1 = TAU * k / 48, TAU * (k + 1) / 48
        am = (a0 + a1) / 2
        w = RO * (a1 - a0)
        Rm = Matrix.Rotation(am + math.pi / 2, 4, "Z")
        block(pc, WALL, (RO * 0.82 * math.cos(am), RO * 0.82 * math.sin(am), 196), (w - 1.4, 130, 30), bevel=3.2, lump=0.7, res=18, rotm=Rm, wonky=0.4, chips=1.4)
        block(pc, WALL, ((RO - 8) * math.cos(am), (RO - 8) * math.sin(am), 168), (w * 0.8, 54, 26), bevel=3.0, lump=0.6, res=16, rotm=Rm, wonky=0.4, chips=1.2)
    for k in range(36):  # parapet: leaf-shaped merlons joined by a low wall of stones
        am = TAU * (k + 0.5) / 36
        Rm = Matrix.Rotation(am + math.pi / 2, 4, "Z")
        pc.push(Matrix.Translation(((RO - 14) * math.cos(am), (RO - 14) * math.sin(am), 0)) @ Rm)
        poly_extrude(pc, [(u, 211 + v) for u, v in leaf_poly(RO * TAU / 36 * 0.62, 128)], -16, 16, WALL)
        pc.pop()
        block(pc, WALL, ((RO - 14) * math.cos(am), (RO - 14) * math.sin(am), 236), (RO * TAU / 36 + 1, 32, 44), bevel=3.0, lump=0.6, res=18, rotm=Rm, wonky=0.4, chips=1.0)
    pc.hull_pts([(RO * math.cos(TAU * k / 12), RO * math.sin(TAU * k / 12), z) for k in range(12) for z in (150, 250)])
    HEIGHT[name] = 330
    return pc.finish("Towers")


def make_tower_belvedere(name="SM_ElfCastle_Tower_Round_Belvedere"):
    """A ring of slender marble tree columns carrying pointed arches and a leaf-tiled dome: the tower's lantern. Pivot on the tower top."""
    pc = Piece(name)
    R = TR
    loop = Loop(R, R, 900)
    N = int(loop.L / 11.0)
    for i in range(N):
        wedge(pc, loop, loop.L * i / N, loop.L * (i + 1) / N, 0, 24, -R + 1, 14, WALL)
    cols = 10
    rc = R - 30
    for k in range(cols):
        a = TAU * (k + 0.5) / cols
        cx, cy = rc * math.cos(a), rc * math.sin(a)
        marble_trunk(pc, cx, cy, 24, 270, 15, strands=5, turns=1.0, rfn=lambda u: 1.0 + 0.2 * max(0, 1 - u / 0.1), roots=False, leaves=False, sprig=False, phase=0.4 * k)
        cap(pc, cx, cy, 286, 15)
    chord = 2 * rc * math.sin(math.pi / cols)
    half = chord / 2 - 20
    for k in range(cols):
        a = TAU * k / cols
        mx, my = rc * math.cos(a), rc * math.sin(a)
        pc.push(frame_matrix(mx, my, math.cos(a), math.sin(a)))
        pts = [Vector((x_, 0, z_)) for x_, z_ in pointed_arch(0, 300, half, 0.95, 14)]
        braid(pc, pts, 7.5, n=3, turns=3.0, sr=5.2, mat=WALL, phase=k)
        pc.pop()
    for k in range(60):
        a = TAU * (k + 0.5) / 60
        Rm = Matrix.Rotation(a + math.pi / 2, 4, "Z")
        block(pc, WALL, (rc * math.cos(a), rc * math.sin(a), 330), (rc * TAU / 60 - 1.2, 38, 28), bevel=3.0, lump=0.4, res=22, rotm=Rm, wonky=0.3, chips=0.8)
    z0 = 346.0
    A = R + 60
    P_ = dome_surface(A, A, z0, 280, 22, 0.85, 0.12)
    dome_solid(pc, P_, 12, K=80, M=28)
    dome_tiles(pc, P_, A, A)
    dome_ribs(pc, P_, 10, A, A)
    dome_tails(pc, P_, 40)
    finial(pc, P_(0, 0.995).z - 6, 14, 130)
    pc.hull_box(-R, R, -R, R, 0, 24)
    HEIGHT[name] = 700
    return pc.finish("Towers")


def spire(pc, A, Ht, ribs=8, tails=44, kind="bell", lobes=(0, 0.0), surf=None):
    """v15 elf roofs: bell = slender bell spire with up-curled eaves; petal = ogee petal spire with eight lobes. Slate leaf tiles,
    marble ribs spiralling up, gold finial (same profiles as the elf kit's roof_shape)."""
    if surf is not None:
        P_ = surf
    elif kind == "bell":
        P_ = dome_surface(A, A, 0, Ht, 58, 2.15, 0.0, lobes=lobes)
    else:
        P_ = dome_surface(A, A, 0, Ht * 1.08, 46, 1.9, 0.34, lobes=lobes if lobes[0] else (8, 0.07))
    dome_solid(pc, P_, 12, K=144 if surf else 96, M=40 if surf else 34)
    dome_tiles(pc, P_, A, A)
    for k in range(ribs):
        c = []
        for i in range(34):
            sv = 0.02 + 0.95 * i / 33
            c.append(P_(TAU * k / ribs + (0.0 if surf else 1.0 * sv), sv) + Vector((0, 0, 6)))
        tube(pc, c, [9 - 7 * i / 33 for i in range(34)], seg=7, mat=WALL)
        for sv_i in (8, 16, 24):
            leaf_cluster(pc, c[sv_i], Vector((math.cos(TAU * k / ribs), math.sin(TAU * k / ribs), 0.8)), count=5, size=14)
    dome_tails(pc, P_, tails)
    finial(pc, P_(0, 0.995).z - 6, 16, 220)


# ---------------------------------------------------------------- six-pointed star towers (plan = 6 outer points, 6 inner corners)
SR_OUT, SR_IN, ST = 360.0, 205.0, 60.0


def star_plan(ro=SR_OUT, ri=SR_IN, k=6):
    return [((ro if i % 2 == 0 else ri) * math.cos(math.pi * i / k), (ro if i % 2 == 0 else ri) * math.sin(math.pi * i / k)) for i in range(2 * k)]


def plan_prism(pc, pts, z0, z1, mat):
    """A closed slab whose plan is the polygon `pts` (works for the concave star)."""
    bm = pc.bm
    lo = [pc.v((x, y, z0)) for x, y in pts]
    hi = [pc.v((x, y, z1)) for x, y in pts]
    n = len(pts)
    for vs in (hi, lo[::-1]):
        try:
            f = bm.faces.new(vs)
            f.material_index = mat
        except ValueError:
            pass
    for i in range(n):
        j = (i + 1) % n
        try:
            f = bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
            f.material_index = mat
        except ValueError:
            pass
    pc.fix_since_mark()


def star_walls(pc, H, kind_for_edge, plain_h=None, skip=()):
    """Twelve marble wall faces round the star, each a castle_wall (arches, windows or the door), outside facing out."""
    P_ = star_plan()
    n = len(P_)
    for i in range(n):
        if i in skip:
            continue
        (x0, y0), (x1, y1) = P_[i], P_[(i + 1) % n]
        L = math.hypot(x1 - x0, y1 - y0)
        ang = math.atan2(y1 - y0, x1 - x0)
        ext = 28.0
        ux, uy = math.cos(ang), math.sin(ang)
        pc.push(Matrix.Translation((x0 - ux * ext, y0 - uy * ext, 0)) @ Matrix.Rotation(ang, 4, "Z"))
        pc.push(Matrix.Translation((ext, 0, 0)))
        spec = kind_for_edge(i)
        if plain_h:
            box(pc, (-ext, -ST / 2 + 10, 0), (L + ext, ST / 2 - 10, plain_h), WALL)
            stone_relief(pc, -ext, L + ext, 14, plain_h - 10, -ST / 2, -1, (), res=18.0, depth=12.0, proud=5.0, margin=6.0, fine=False)
        else:
            SPEC_KEY = spec
            castle_wall_star(pc, L, H, ST, SPEC_KEY)
        pc.pop()
        pc.pop()


def castle_wall_star(pc, L, H, T, kind):
    castle_wall(pc, L, H, T, kind)


def star_trunks(pc, H, roots=False):
    for k in range(6):
        a = TAU * k / 6
        x, y = (SR_OUT + 40) * math.cos(a), (SR_OUT + 40) * math.sin(a)
        marble_trunk(pc, x, y, 0, H, 32, strands=6, turns=1.0, rfn=lambda u: 1.0, roots=roots, leaves=False, sprig=False, phase=0.7 * k, nroots=3, root_reach=1.4, root_k=0.2)


def star_surface(a_in, a_out, H, z0=0.0, flick=50.0, power=1.9, hold=0.45):
    """Roof surface whose eave is a sharp six-pointed star (straight edges from point to valley), the points staying crisp well up the
    roof and upturned at the eave, then drawn to one needle."""
    def P(th, s):
        w = (th / (TAU / 6) + 0.5) % 1.0 - 0.5
        tri = 1.0 - 2.0 * abs(w)           # 1 on a point, 0 in a valley
        rho = (1 - s) ** power
        r = rho * (a_in + (a_out - a_in) * tri * (1 - s) ** hold)
        z = z0 + H * s ** 1.12 + flick * max(0.0, 1 - s / 0.11) ** 2 + 110 * tri * max(0.0, 1 - s / 0.22) ** 2
        return Vector((r * math.cos(th), r * math.sin(th), z))
    return P


def star_turn():
    """Yaw (rad) that turns the star so edge 5 (the door edge) faces -y exactly: every level uses it so they stack."""
    P_ = star_plan()
    return 0.0   # the door is a flat gate-front across the -y valley, so no turn is needed


def make_tower_star(name, kind):
    pc = Piece(name)
    H = G
    pc.push(Matrix.Rotation(star_turn(), 4, "Z"))
    def edge(i):
        if kind == "door":
            return "star_plain"
        if kind == "mid":
            return "star_window" if i % 2 == 1 else "star_plain"
        return "star_plain"
    star_walls(pc, H, edge, skip=(8, 9) if kind == "door" else ())
    if kind == "door":   # the valley facing -y is opened up and closed by a flat gate-front between its two points, door centred on the tower axis
        px, py = star_plan()[8]
        pc.push(Matrix.Translation((px - 28, py, 0)))
        castle_wall(pc, -2 * px + 56, H, ST, "star_gate")
        pc.pop()
    star_trunks(pc, H, roots=(kind in ("door", "base")))
    pc.pop()
    pc.hull_pts([(x * math.cos(star_turn()) - y * math.sin(star_turn()), x * math.sin(star_turn()) + y * math.cos(star_turn()), z) for x, y in star_plan()[::2] for z in (0, H)])
    HEIGHT[name] = H
    return pc.finish("Towers")


def make_tower_star_top(name="SM_ElfCastle_Tower_Star_Top"):
    """Battlement for the star tower: the wall goes on 190 more, then a corbelled star ring with leaf merlons on every face."""
    pc = Piece(name)
    pc.push(Matrix.Rotation(star_turn(), 4, "Z"))
    star_walls(pc, 0, lambda i: "star_plain", plain_h=190.0)
    star_trunks(pc, 168)
    for k in range(6):
        a = TAU * k / 6
        cap(pc, (SR_OUT + 40) * math.cos(a), (SR_OUT + 40) * math.sin(a), 168, 32)
    ring = star_plan(SR_OUT + 130, SR_IN + 80)
    plan_prism(pc, ring, 168, 204, WALL)
    n = len(ring)
    for i in range(n):  # parapet: a low wall and leaf merlons along every face of the ring
        (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % n]
        L = math.hypot(x1 - x0, y1 - y0)
        ang = math.atan2(y1 - y0, x1 - x0)
        pc.push(Matrix.Translation((x0, y0, 0)) @ Matrix.Rotation(ang, 4, "Z"))
        block(pc, WALL, (L / 2, -18, 226), (L + 1, 28, 44), bevel=3.0, lump=0.6, res=18, wonky=0.4, chips=1.0)
        m = max(2, int(L / 46))
        for j in range(m):
            cx = L * (j + 0.5) / m
            pc.push(Matrix.Translation((cx, -18, 0)))
            poly_extrude(pc, [(u, 246 + v) for u, v in leaf_poly(L / m * 0.62, 120)], -14, 14, WALL)
            pc.pop()
        pc.pop()
    pc.pop()
    pc.hull_pts([(x, y, z) for x, y in ring[::2] for z in (150, 250)])
    HEIGHT[name] = 330
    return pc.finish("Towers")


def make_tower_star_spire(name="SM_ElfCastle_Tower_Star_Spire"):
    """A six-lobed bell spire: the eave is a six-pointed star that matches the tower plan, drawn up to a gold finial."""
    pc = Piece(name)
    pc.push(Matrix.Rotation(star_turn(), 4, "Z"))
    plan_prism(pc, star_plan(SR_OUT + 10, SR_IN + 5), -70, 40, WALL)      # the roof sits on a stone cap, flush with the tower top
    pc.push(Matrix.Translation((0, 0, -45)))
    spire(pc, 470.0, 1100.0, ribs=6, tails=0, surf=star_surface(235.0, 470.0, 1100.0))
    pc.pop()
    pc.pop()
    pc.hull_pts([(x, y, z) for x, y in star_plan(SR_OUT + 60, SR_IN)[::2] for z in (0, 30)])
    HEIGHT[name] = 1150
    return pc.finish("Towers")



# ---------------------------------------------------------------- hexagon towers with inward-curved faces and a centred door
HX_R, HX_SAG = 360.0, 40.0


def hex_plan(scale=1.0):
    """Six corners at 0, 60 ... degrees. Each face is pushed in (HX_SAG) over its middle 190 cm and angled back to the corners,
    so the plan is a hexagon with slightly hollowed faces (a soft six-pointed star). Face k is centred on 30 + 60k degrees."""
    out = []
    for k in range(6):
        v0 = (HX_R * math.cos(TAU * k / 6), HX_R * math.sin(TAU * k / 6))
        v1 = (HX_R * math.cos(TAU * (k + 1) / 6), HX_R * math.sin(TAU * (k + 1) / 6))
        mx, my = (v0[0] + v1[0]) / 2, (v0[1] + v1[1]) / 2
        m = math.hypot(mx, my)
        inx, iny = -mx / m * HX_SAG, -my / m * HX_SAG
        a = (v0[0] + (v1[0] - v0[0]) * 0.236 + inx, v0[1] + (v1[1] - v0[1]) * 0.236 + iny)
        b = (v0[0] + (v1[0] - v0[0]) * 0.764 + inx, v0[1] + (v1[1] - v0[1]) * 0.764 + iny)
        out += [v0, a, b]
    return [(x * scale, y * scale) for x, y in out]


def hex_walls(pc, H, face_kind):
    """face_kind(k) -> kind of the centre panel of face k ('hex_door', 'hex_window', 'hex_plain'); flank panels are plain."""
    P_ = hex_plan()
    n = len(P_)
    for i in range(n):
        (x0, y0), (x1, y1) = P_[i], P_[(i + 1) % n]
        L = math.hypot(x1 - x0, y1 - y0)
        ang = math.atan2(y1 - y0, x1 - x0)
        ext = 28.0
        pc.push(Matrix.Translation((x0 - math.cos(ang) * ext, y0 - math.sin(ang) * ext, 0)) @ Matrix.Rotation(ang, 4, "Z"))
        pc.push(Matrix.Translation((ext, 0, 0)))
        castle_wall(pc, L, H, ST, face_kind(i // 3) if i % 3 == 1 else "hex_plain")
        pc.pop()
        pc.pop()


def hex_trunks(pc, H, roots=False):
    for k in range(6):
        a = TAU * k / 6
        marble_trunk(pc, (HX_R + 34) * math.cos(a), (HX_R + 34) * math.sin(a), 0, H, 30, strands=6, turns=1.0, rfn=(lambda u: 1.0 + 0.95 * max(0.0, 1 - u / 0.22) ** 2) if roots else (lambda u: 1.0),
                     roots=roots, leaves=False, sprig=False, phase=0.7 * k, nroots=4, root_reach=1.4, root_k=0.2)


def make_tower_hex(name, kind):
    pc = Piece(name)
    H = G
    door_face = 4   # centred on 270 degrees = the -y side
    if kind == "door":
        fk = lambda k: "hex_door" if k == door_face else "hex_plain"
    elif kind == "mid":
        fk = lambda k: "hex_window"
    else:
        fk = lambda k: "hex_plain"
    hex_walls(pc, H, fk)
    hex_trunks(pc, H, roots=(kind in ("door", "base")))
    pc.hull_pts([(x, y, z) for x, y in hex_plan()[0::3] for z in (0, H)])
    HEIGHT[name] = H
    return pc.finish("Towers")


def make_tower_hex_top(name="SM_ElfCastle_Tower_Hex_Top"):
    pc = Piece(name)
    P_ = hex_plan()
    n = len(P_)
    for i in range(n):
        (x0, y0), (x1, y1) = P_[i], P_[(i + 1) % n]
        L = math.hypot(x1 - x0, y1 - y0)
        ang = math.atan2(y1 - y0, x1 - x0)
        pc.push(Matrix.Translation((x0 - math.cos(ang) * 28, y0 - math.sin(ang) * 28, 0)) @ Matrix.Rotation(ang, 4, "Z"))
        box(pc, (0, -ST / 2 + 10, 0), (L + 56, ST / 2 - 10, 190), WALL)
        stone_relief(pc, 0, L + 56, 14, 180, -ST / 2, -1, (), res=18.0, depth=12.0, proud=5.0, margin=6.0, fine=False)
        pc.pop()
    hex_trunks(pc, 168)
    for k in range(6):
        a = TAU * k / 6
        cap(pc, (HX_R + 34) * math.cos(a), (HX_R + 34) * math.sin(a), 168, 30)
    ring = hex_plan(1.32)
    plan_prism(pc, ring, 168, 204, WALL)
    for i in range(len(ring)):
        (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(x1 - x0, y1 - y0)
        ang = math.atan2(y1 - y0, x1 - x0)
        pc.push(Matrix.Translation((x0, y0, 0)) @ Matrix.Rotation(ang, 4, "Z"))
        block(pc, WALL, (L / 2, -18, 226), (L + 1, 28, 44), bevel=3.0, lump=0.6, res=18, wonky=0.4, chips=1.0)
        m = max(2, int(L / 46))
        for j in range(m):
            pc.push(Matrix.Translation((L * (j + 0.5) / m, -18, 0)))
            poly_extrude(pc, [(u, 246 + v) for u, v in leaf_poly(L / m * 0.62, 120)], -14, 14, WALL)
            pc.pop()
        pc.pop()
    pc.hull_pts([(x, y, z) for x, y in ring[0::3] for z in (150, 250)])
    HEIGHT[name] = 330
    return pc.finish("Towers")


def make_tower_hex_spire(name="SM_ElfCastle_Tower_Hex_Spire"):
    pc = Piece(name)
    plan_prism(pc, hex_plan(1.04), -70, 40, WALL)      # stone cap, flush with the tower top
    pc.push(Matrix.Translation((0, 0, -45)))
    spire(pc, 450.0, 1100.0, ribs=6, tails=0, surf=star_surface(300.0, 450.0, 1100.0))
    pc.pop()
    pc.hull_pts([(x, y, z) for x, y in hex_plan(1.2)[0::3] for z in (0, 30)])
    HEIGHT[name] = 1150
    return pc.finish("Towers")



def make_tower_spire_round(name="SM_ElfCastle_Tower_Round_Spire"):
    pc = Piece(name)
    spire(pc, TR + 70, 1000.0, kind="bell")
    pc.hull_box(-TR, TR, -TR, TR, 0, 30)
    HEIGHT[name] = 1100
    return pc.finish("Towers")


def make_needle(name="SM_ElfCastle_Spire_Needle"):
    """A slender needle spire (R 130) for pinnacles on the keep and gatehouse."""
    pc = Piece(name)
    spire(pc, 170.0, 900.0, ribs=8, tails=30, kind="petal")
    pc.hull_box(-130, 130, -130, 130, 0, 30)
    HEIGHT[name] = 1000
    return pc.finish("Towers")


# ---------------------------------------------------------------- gatehouse, palace, trees, bridge, stairs, clutter
def make_wall_kind(name, kind, W, H, T, left=True):
    pc = Piece(name)
    if not left:
        pc.push(Matrix.Translation((-W / 2, 0, 0)))
    castle_wall(pc, W, H, T, kind)
    HEIGHT[name] = H
    return pc.finish("Walls")


def make_gate_walk(name="SM_ElfCastle_Gate_Walk_800x400"):
    pc = Piece(name)
    pc.push(Matrix.Translation((-400, 0, 0)))
    sub = make_walk.__wrapped__ if hasattr(make_walk, "__wrapped__") else None
    rng = pc.rng
    W, D = 800.0, 400.0
    y0, y1 = -D / 2, D / 2
    box(pc, (0, y0, 0), (W, y1, 16), WALL)
    y = y0
    while y < y1 - 1:
        yy = min(y1, y + rng.uniform(40, 56))
        if y1 - yy < 24:
            yy = y1
        x = 0.0
        while x < W - 0.5:
            xe = min(W, x + rng.uniform(70, 120))
            if W - xe < 40:
                xe = W
            block(pc, WALL, ((x + xe) / 2, (y + yy) / 2, 13), (xe - x - 1.6, yy - y - 1.6, 12), bevel=2.2, lump=0.55, res=24, wonky=0.4, chips=1.0)
            x = xe
        y = yy
    parapet_run(pc, 0, W, y0, y0 + 40, 16, 96, y0, -1)
    parapet_run(pc, 0, W, y1 - 40, y1, 16, 96, y1, 1)
    pc.hull_box(0, W, y0, y1, 0, 16)
    HEIGHT[name] = 200
    return pc.finish("Walls")


def make_arcade_bay(name="SM_ElfCastle_Palace_Arcade_Bay_800"):
    """One bay of a tall arcade: a living marble pillar at x = 0 (pivot) and a high pointed arch of twisted marble to the next pillar
    at x = 800 (the next bay brings it). 1300 tall at the crown. Left-pivot: stack bays along +x."""
    pc = Piece(name)
    Hp, R = 640.0, 38.0
    marble_trunk(pc, 0, 0, 0, Hp, R, strands=7, turns=1.0, rfn=lambda u: 1.0 + 0.8 * max(0.0, 1 - u / 0.15) ** 2, roots=True, leaves=True, sprig=True, phase=0.0, nroots=7)
    cap(pc, 0, 0, Hp + 22, R)
    zs = Hp + 40
    outer = [Vector(p) for p in arch_pts(0, 800, zs, 0.46, 0, n=22)]
    braid(pc, outer, 20.0, n=4, turns=9.0, sr=11.0, mat=WALL, phase=0.0)
    inner = [Vector(p) for p in arch_pts(40, 760, zs + 6, 0.40, 0, n=20)]
    braid(pc, inner, 9.0, n=3, turns=7.0, sr=6.0, mat=WALL, phase=1.0, core=False)
    for a0, a1 in ((60, 400), (400, 740)):  # twin lancet heads under the great arch, and a rose between them
        tube(pc, arch_pts(a0, a1, zs + 40, 0.7, 0, n=12), [4.0] * 25, seg=6, mat=WALL, wobble=0.05)
    apex_z = zs + 0.46 * 1600 * math.sin(math.radians(60))
    sub = zs + 40 + 0.7 * 340 * math.sin(math.radians(60)) * 1.0
    ez = (sub + apex_z) / 2 - 10
    er = max(30.0, (apex_z - sub) / 2 - 24)
    tube(pc, [(400 + er * math.cos(TAU * i / 32), 0, ez + er * math.sin(TAU * i / 32)) for i in range(33)], [4.0] * 33, seg=6, mat=WALL, wobble=0.0)
    for k in range(8):
        a = TAU * k / 8
        tube(pc, [(400 + er * 0.45 * math.cos(a), 0, ez + er * 0.45 * math.sin(a)), (400 + er * math.cos(a), 0, ez + er * math.sin(a))], [3.0, 3.0], seg=5, mat=WALL, wobble=0.0)
    tube(pc, [(400, 0, zs + 40 + 20), (400, 0, zs + 40 - 50)], [8, 3], seg=6, mat=WALL)  # hanging drop
    for u in (0.2, 0.35, 0.5, 0.65, 0.8):
        p = outer[int(u * (len(outer) - 1))]
        leaf_cluster(pc, p + Vector((0, 0, -16)), (0, 0, -1), count=6, size=14)
    pc.hull_box(-R, R, -R, R, 0, Hp)
    HEIGHT[name] = 1300
    return pc.finish("Palace")


def make_pillar(name, H, vault=False, R=40.0):
    pc = Piece(name)
    marble_trunk(pc, 0, 0, 0, H, R, strands=7, turns=1.0, rfn=lambda u: 1.0 + 0.85 * max(0.0, 1 - u / 0.12) ** 2, roots=True, leaves=True, sprig=True, phase=0.0, nroots=7)
    cap(pc, 0, 0, H + 22, R)
    if vault:  # four ribs fan out and meet the neighbours' ribs half-way (pillars every 800)
        top = Vector((0, 0, H + 20))
        for k in range(4):
            ang = TAU * k / 4 + math.pi / 4
            d = Vector((math.cos(ang), math.sin(ang), 0))
            c = [top + d * 10]
            for i in range(1, 17):
                phi = i / 16 * math.pi / 3
                c.append(top + d * (800 - 800 * math.cos(phi)) * (1.0 if k % 2 == 0 else 1.0) + Vector((0, 0, 0.75 * 800 * math.sin(phi))))
            marble_branch_rib(pc, c, R=11.0, n=3, turns=3.0, leaves=3)
    pc.hull_box(-R, R, -R, R, 0, H)
    HEIGHT[name] = H + (520 if vault else 40)
    return pc.finish("Palace")


def make_buttress_flying(name="SM_ElfCastle_Palace_Buttress_Flying"):
    """A flying buttress for the great hall: a marble tree pier (y = -520) with a pinnacle, and a twisted marble arch leaping from the
    pier to the wall (y = -70) at z = 980. Pivot on the wall's centre line."""
    pc = Piece(name)
    px = -520.0
    marble_trunk(pc, 0, px, 0, 760, 44, strands=7, turns=1.0, rfn=lambda u: 1.0 + 0.9 * max(0.0, 1 - u / 0.14) ** 2, roots=True, leaves=True, sprig=True, phase=0.0, nroots=7)
    cap(pc, 0, px, 782, 44)
    pts = []
    for i in range(24):
        t = i / 23
        pts.append(Vector((0, px + (-70 - px) * t, 800 + 250 * math.sin(t * math.pi * 0.5) ** 1.0 + 40 * math.sin(t * math.pi))))
    braid(pc, pts, 24.0, n=4, turns=6.0, sr=13.0, mat=WALL, phase=0.0)
    for k in range(4):  # ribs under the arch
        t0 = 0.1 + 0.2 * k
        a = pts[int(t0 * 23)]
        tube(pc, [a, a + Vector((0, 0, -70)), Vector((0, a.y + 80, a.z - 150 * (1 - t0)))], [5, 4, 3], seg=6, mat=WALL, wobble=0.05)
    pin = [(0.1, 790), (36, 790), (30, 830), (26, 900), (16, 1010), (8, 1090), (0.1, 1140)]
    lathe(pc, pin, 14, WALL, cx=0, cy=px, flute=(8, 0.08))
    for k in range(4):
        a = TAU * k / 4
        leaf_cluster(pc, (30 * math.cos(a), px + 30 * math.sin(a), 880), (math.cos(a), math.sin(a), 0.5), count=4, size=14)
    pc.hull_box(-48, 48, px - 48, px + 48, 0, 800)
    HEIGHT[name] = 1200
    return pc.finish("Palace")


def make_palace_roof(name="SM_ElfCastle_Palace_Roof_Gable_800"):
    pc = E.make_gable_roof(name, half=400.0, rise=1100.0)
    HEIGHT[name] = 1100
    return pc


def make_grand_stairs(name="SM_ElfCastle_Stairs_Grand_Outer_800"):
    """Ceremonial outer stairs: 600 wide, 20 broad sculpted steps rising 400 over 800 (x 0..800), a marble tree on each cheek at the
    foot and head, braided balustrades. Left pivot at the foot."""
    pc = Piece(name)
    steps, rise, run = 20, 20.0, 40.0
    hw = 300.0
    for i in range(steps):
        h = (i + 1) * rise
        xa = i * run
        block(pc, WALL, (xa + run / 2, 0, h / 2 - 3), (run - 1.0, 2 * hw - 90, h - 6), bevel=2.6, lump=0.7, res=26, chips=0.9, wonky=0.5)
        block(pc, WALL, (xa + run / 2 + 3, 0, h - 5), (run + 6, 2 * hw - 80, 10), bevel=3.4, lump=0.8, res=20, wonky=0.6, chips=1.2)
    for sy in (-1, 1):
        y = sy * (hw - 30)
        block(pc, WALL, (400, y, 140 - 4), (steps * run + 4, 56, 0), bevel=0.0, lump=0.0, res=999) if False else None
        # cheek wall: sloped stone mass under the balustrade
        for i in range(steps):
            h = (i + 1) * rise + 70
            block(pc, WALL, (i * run + run / 2, y, h / 2 - 3), (run - 0.6, 64, h - 6), bevel=3.0, lump=0.8, res=24, chips=1.0, wonky=0.5)
        rail = [Vector((t * steps * run, y, t * steps * rise + 70 + 96)) for t in [i / 40 for i in range(41)]]
        braid(pc, rail, 8.0, n=3, turns=10, sr=5.5, mat=WALL, phase=0.0)
        for i in range(0, steps + 1, 4):
            xx = i * run
            braid(pc, line_pts((xx, y, i * rise + 70), (xx, y, i * rise + 70 + 100), 8), 5.0, n=3, turns=1.0, sr=3.6, mat=WALL, phase=0.0)
        marble_trunk(pc, -30, y, 0, 220, 26, strands=6, turns=1.0, flare=0.6, roots=True, leaves=True, sprig=True, phase=0.0, nroots=6)
        marble_trunk(pc, steps * run + 30, y, steps * rise, steps * rise + 280, 24, strands=6, turns=1.0, flare=0.0, roots=False, leaves=True, sprig=True, phase=0.0)
    pc.hull_pts([(x, y, z) for x in (0, 800) for y in (-hw, hw) for z in (0, (x / run) * rise)])
    HEIGHT[name] = 700
    return pc.finish("Stairs")


def make_bridge(name="SM_ElfCastle_Bridge_Arch_800"):
    """A moat bridge: deck top at z = 0 (x 0..800, 360 wide), a high pointed arch of sculpted voussoirs below (down to -420), cut-water piers, twisted
    marble balustrades and a marble tree at each end. Left pivot at the road start."""
    pc = Piece(name)
    rng = pc.rng
    hw = 180.0
    W = 800.0
    half, spring, rk = 330.0, -420.0, 0.45
    outline = opening_outline(400, half, spring, spring - 40, rk)
    # solid spandrel walls both faces with sculpted stones around the arch
    box(pc, (0, -hw + 20, -460), (W, hw - 20, -8), WALL)
    for sgn in (-1, 1):
        stone_relief(pc, 0, W, -460, -26, sgn * (hw - 20), sgn, [outline], res=14.0, depth=16.0, proud=6.0, margin=8.0)
        pc.push(Matrix.Translation((0, 0, 0)))
        pc.pop()
    # the arch ring (wedge stones) seen on both faces: use voussoirs mirrored
    for sgn in (-1, 1):
        pc.push(Matrix.Translation((0, sgn * (hw - 20), 0)))
        voussoirs(pc, outline[1:-1], 52, ring=22, res=26)
        pc.pop()
    xa = 0.0
    while xa < W - 0.5:
        xe = min(W, xa + rng.uniform(80, 120))
        if W - xe < 50:
            xe = W
        for y_ in (-hw + 10, hw - 10):
            block(pc, WALL, ((xa + xe) / 2, y_, -12), (xe - xa - 1.6, 34, 24), bevel=3.0, lump=0.6, res=16, wonky=0.4, chips=1.0)
        block(pc, WALL, ((xa + xe) / 2, 0, -8), (xe - xa - 1.6, 2 * hw - 60, 14), bevel=2.4, lump=0.5, res=26, wonky=0.4, chips=0.8)
        xa = xe
    for sgn in (-1, 1):
        y = sgn * (hw - 14)
        braid(pc, line_pts((0, y, 100), (W, y, 100), 40), 8.0, n=3, turns=18, sr=5.5, mat=WALL, phase=0.0)
        for xx in range(0, 801, 100):
            braid(pc, line_pts((xx, y, 0), (xx, y, 100), 8), 5.0, n=3, turns=1.0, sr=3.6, mat=WALL, phase=0.0)
            if xx < W:
                tube(pc, arch_between((xx, y), (xx + 100, y), 52, 1.0, 8), [2.6] * 17, seg=6, mat=WALL, wobble=0.05)
        marble_trunk(pc, 0, y, 0, 300, 22, strands=6, turns=1.0, flare=0.0, roots=False, leaves=True, sprig=True, phase=0.0)
        marble_trunk(pc, W, y, 0, 300, 22, strands=6, turns=1.0, flare=0.0, roots=False, leaves=True, sprig=True, phase=0.0)
    for x_ in (-half + 400, half + 400):
        pass
    pc.hull_box(0, W, -hw, hw, -26, 0)
    pc.hull_box(0, 400 - half, -hw, hw, -460, -26)
    pc.hull_box(400 + half, W, -hw, hw, -460, -26)
    HEIGHT[name] = 400
    return pc.finish("Bridge")


def make_marble_tree(name, kind):
    """The living marble tree. Base (R 190, spreading roots), Mid (straight, stack every 400, one strand pattern continues),
    Crown (limbs of twisted marble arch out and up under thick gold-green leaves). Stack Base + Mid... + Crown."""
    pc = Piece(name)
    R = 190.0
    if kind == "base":
        marble_trunk(pc, 0, 0, 0, G, R, strands=18, turns=2 / 18, rfn=lambda u: 1.0 + 0.75 * max(0.0, 1 - u / 0.3) ** 2, roots=True, leaves=False, sprig=True, phase=0.0, nroots=9, root_reach=1.7, root_k=0.17)
    elif kind == "mid":
        marble_trunk(pc, 0, 0, 0, G, R, strands=18, turns=2 / 18, rfn=lambda u: 1.0, roots=False, leaves=False, sprig=True, phase=0.0)
    else:  # crown = a petal-spire roof (v15) on a short marble drum: no branch crown
        marble_trunk(pc, 0, 0, 0, 110, R, strands=18, turns=2 / 18, rfn=lambda u: 1.0, roots=False, leaves=False, sprig=False, phase=0.0)
        pc.push(Matrix.Translation((0, 0, 100)))
        spire(pc, R + 70, 900.0, ribs=8, tails=44, kind="petal")
        pc.pop()
        rng = pc.rng
        for k in range(8):  # a collar of leaves where the roof meets the trunk
            a_ = TAU * k / 8
            leaf_cluster(pc, (R * 1.05 * math.cos(a_), R * 1.05 * math.sin(a_), 108), (math.cos(a_), math.sin(a_), 0.6), count=8, size=22, spread=1.0)
    pc.hull_box(-R, R, -R, R, 0, G if kind != "crown" else 120)
    HEIGHT[name] = G if kind != "crown" else 1100
    return pc.finish("Trees")


def make_fountain(name="SM_ElfCastle_Fountain_Marble_Tree"):
    pc = Piece(name)
    lathe(pc, [(0.1, 0), (300, 0), (300, 30), (286, 44), (262, 52), (262, 40), (250, 34), (0.1, 34)], 56, WALL)
    lathe(pc, [(262, 40), (262, 52), (240, 56), (240, 44)], 56, WALL)
    marble_trunk(pc, 0, 0, 34, 360, 38, strands=7, turns=1.0, rfn=lambda u: 1.0 + 0.6 * max(0.0, 1 - u / 0.2) ** 2, roots=True, leaves=False, sprig=True, phase=0.0, nroots=6, root_reach=2.2)
    lathe(pc, [(0.1, 330), (110, 330), (140, 350), (150, 372), (130, 380), (0.1, 372)], 44, WALL)
    for k in range(7):
        a = TAU * k / 7
        pts = [Vector((60 * math.cos(a) * t, 60 * math.sin(a) * t, 372 + 160 * math.sin(t * 1.6))) for t in [i / 12 for i in range(13)]]
        pts = [Vector((p.x * 1.0 + 0.0, p.y, p.z)) for p in pts]
        tube(pc, [Vector((0, 0, 372)) + (Vector((math.cos(a), math.sin(a), 0)) * 140 * t) + Vector((0, 0, 190 * math.sin(t * 2.0) * 0.8)) for t in [i / 12 for i in range(13)]], [12 - 8 * i / 12 for i in range(13)], seg=7, mat=WALL, wobble=0.08)
        leaf_cluster(pc, Vector((0, 0, 372)) + Vector((math.cos(a), math.sin(a), 0)) * 140 + Vector((0, 0, 150)), (math.cos(a), math.sin(a), 0.5), count=16, size=26)
    pc.hull_box(-300, 300, -300, 300, 0, 60)
    pc.hull_box(-45, 45, -45, 45, 34, 380)
    HEIGHT[name] = 600
    return pc.finish("Clutter")


def make_brazier(name="SM_ElfCastle_Brazier_Marble"):
    pc = Piece(name)
    for k in range(3):
        a = TAU * k / 3
        c = [Vector((46 * math.cos(a) * (1 - 0.5 * t), 46 * math.sin(a) * (1 - 0.5 * t), 110 * t)) for t in [i / 14 for i in range(14, -1, -1)]]
        c = [Vector((p.x * 1.0, p.y, p.z)) for p in c]
        braid(pc, [Vector((46 * math.cos(a) * (1.0 - 0.45 * (i / 14)), 46 * math.sin(a) * (1.0 - 0.45 * (i / 14)), 110 * (i / 14) * 0 + 130 * (i / 14))) for i in range(15)][::-1], 6.0, n=3, turns=2, sr=4.0, mat=WALL, phase=a)
    lathe(pc, [(0.1, 128), (30, 128), (52, 150), (74, 190), (78, 206), (68, 204), (60, 190), (0.1, 170)], 32, WALL)
    box(pc, (-40, -40, 176), (40, 40, 200), GLASS)
    for k in range(6):
        a = TAU * k / 6
        leaf_cluster(pc, (68 * math.cos(a), 68 * math.sin(a), 200), (math.cos(a), math.sin(a), 0.3), count=3, size=12)
    pc.hull_box(-70, 70, -70, 70, 0, 200)
    HEIGHT[name] = 220
    return pc.finish("Clutter")


def make_banner(name="SM_ElfCastle_Banner_Tall"):
    pc = Piece(name)
    marble_trunk(pc, 0, 0, 0, 520, 9, strands=5, turns=1.0, flare=0.5, roots=False, leaves=False, sprig=False, phase=0.0)
    tube(pc, [(0, 0, 500), (60, 0, 508), (0, 0, 516)], [3, 3, 3], seg=5, mat=WALL) if False else None
    braid(pc, line_pts((-70, 0, 500), (70, 0, 500), 12), 4.0, n=2, turns=2, sr=3.0, mat=METAL)
    nx, nz = 10, 22
    W, Hh = 120.0, 300.0
    for i in range(nx):
        for j in range(nz):
            def pt(a, b, s):
                u = (a / nx - 0.5) * W
                v = 496 - (b / nz) * Hh
                taper = 1 - 0.5 * max(0.0, (b / nz - 0.7) / 0.3) * abs(u) / (W / 2)
                return (u * (taper if b / nz > 0.7 else 1.0), s * 3 + 8 * math.sin(v * 0.05 + u * 0.03) + 0.0, v - 40 * max(0.0, (b / nz - 0.8) / 0.2) * (1 - abs(u) / (W / 2)))
            q = [pt(i, j, 1), pt(i + 1, j, 1), pt(i + 1, j + 1, 1), pt(i, j + 1, 1)]
            for s in (1, -1):
                q2 = [pt(i, j, s), pt(i + 1, j, s), pt(i + 1, j + 1, s), pt(i, j + 1, s)]
                vs = [pc.v(p) for p in (q2 if s > 0 else q2[::-1])]
                try:
                    pc.bm.faces.new(vs).material_index = BAN
                except ValueError:
                    pass
    pc.fix_since_mark()
    poly_extrude(pc, [(u, 400 + v) for u, v in leaf_poly(46, 130)], 4, 5.5, METAL)
    pc.hull_box(-12, 12, -12, 12, 0, 520)
    HEIGHT[name] = 560
    return pc.finish("Clutter")


# ---------------------------------------------------------------- build list
JOBS = []


def job(name):
    def deco(fn):
        JOBS.append((name, fn))
        return fn
    return deco


for _k, _n in (("straight", "Wall_Straight_400x800"), ("window", "Wall_Window_400x800"), ("postern", "Wall_Postern_400x800")):
    JOBS.append((P + _n, lambda n=P + _n, k=_k: make_wall(n, k)))


for _n, _k in (("Tower_Round_Door", "door"), ("Tower_Round_Base", "base"), ("Tower_Round_Mid", "mid")):
    JOBS.append((P + _n, lambda n=P + _n, k=_k: make_tower_round(n, k)))
for _n, _k in (("Tower_Star_Door", "door"), ("Tower_Star_Base", "base"), ("Tower_Star_Mid", "mid")):
    JOBS.append((P + _n, lambda n=P + _n, k=_k: make_tower_star(n, k)))
JOBS += [(P + "Tower_Star_Top", make_tower_star_top), (P + "Tower_Star_Spire", make_tower_star_spire)]
for _n, _k in (("Tower_Hex_Door", "door"), ("Tower_Hex_Base", "base"), ("Tower_Hex_Mid", "mid")):
    JOBS.append((P + _n, lambda n=P + _n, k=_k: make_tower_hex(n, k)))
JOBS += [(P + "Tower_Hex_Top", make_tower_hex_top), (P + "Tower_Hex_Spire", make_tower_hex_spire)]
JOBS += [(P + "Tower_Round_Top", make_tower_top), (P + "Tower_Round_Belvedere", make_tower_belvedere),
         (P + "Tower_Round_Spire", make_tower_spire_round), (P + "Spire_Needle", make_needle),
         (P + "Wall_Walk_400", lambda: make_walk(P + "Wall_Walk_400")), (P + "Stairs_Wall_800", lambda: make_stairs_wall(P + "Stairs_Wall_800"))]


JOBS += [
    (P + "Gate_Arch_800x800", lambda: make_wall_kind(P + "Gate_Arch_800x800", "gate", 800.0, 800.0, 400.0, left=False)),
    (P + "Gate_Walk_800x400", make_gate_walk),
    (P + "Palace_Wall_Straight_800x1200", lambda: make_wall_kind(P + "Palace_Wall_Straight_800x1200", "palace", 800.0, 1200.0, 160.0)),
    (P + "Palace_Wall_GreatWindow_800x1200", lambda: make_wall_kind(P + "Palace_Wall_GreatWindow_800x1200", "palace_window", 800.0, 1200.0, 160.0)),
    (P + "Palace_Arcade_Bay_800", make_arcade_bay),
    (P + "Palace_Pillar_800", lambda: make_pillar(P + "Palace_Pillar_800", 800.0)),
    (P + "Palace_Pillar_Tall_1200", lambda: make_pillar(P + "Palace_Pillar_Tall_1200", 1200.0)),
    (P + "Palace_Pillar_Vault_1200", lambda: make_pillar(P + "Palace_Pillar_Vault_1200", 1200.0, vault=True)),
    (P + "Palace_Buttress_Flying", make_buttress_flying),
    (P + "Palace_Roof_Gable_800", make_palace_roof),
    (P + "Stairs_Grand_Outer_800", make_grand_stairs),
    (P + "Bridge_Arch_800", make_bridge),
    (P + "Marble_Tree_Base", lambda: make_marble_tree(P + "Marble_Tree_Base", "base")),
    (P + "Marble_Tree_Mid", lambda: make_marble_tree(P + "Marble_Tree_Mid", "mid")),
    (P + "Marble_Tree_Crown", lambda: make_marble_tree(P + "Marble_Tree_Crown", "crown")),
    (P + "Fountain_Marble_Tree", make_fountain),
    (P + "Brazier_Marble", make_brazier),
    (P + "Banner_Tall", make_banner),
]


def build_all(only=None):
    for name, fn in JOBS:
        if only and not any(o in name for o in only):
            continue
        print("BUILD", name, flush=True)
        fn()


def hero_scene(path, samples):
    N = lambda k: P + k
    pl = []
    pl.append((N("Gate_Arch_800x800"), 0, 0, 0, 0))
    pl.append((N("Gate_Walk_800x400"), 0, 0, 800, 0))
    for i, k in enumerate(("Wall_Straight_400x800", "Wall_Window_400x800")):
        pl.append((N(k), 400 + 400 * i, 0, 0, 0))
        pl.append((N(k), -400 - 400 * i, 0, 0, 0, True))
        pl.append((N("Wall_Walk_400"), 400 + 400 * i, 0, 800, 0))
        pl.append((N("Wall_Walk_400"), -400 - 400 * i, 0, 800, 0, True))
    for sx in (-1, 1):
        x = sx * 1250
        pl += [(N("Tower_Round_Door"), x, 0, 0, 0 if sx < 0 else 0), (N("Tower_Round_Mid"), x, 0, 400, 0), (N("Tower_Round_Mid"), x, 0, 800, 0)]
        pl.append((N("Tower_Round_Belvedere" if sx < 0 else "Tower_Round_Top"), x, 0, 1200, 0))
        if sx > 0:
            pl.append((N("Tower_Round_Spire"), x, 0, 1200 + 0, 0))
    pl += [(N("Palace_Wall_GreatWindow_800x1200"), -400, 1100, 0, 0), (N("Palace_Wall_Straight_800x1200"), 400, 1100, 0, 0), (N("Palace_Wall_Straight_800x1200"), -1200, 1100, 0, 0)]
    pl += [(N("Palace_Pillar_Tall_1200"), x, 900, 0, 0) for x in (-800, 0, 800)]
    for x, y in ((-1900, 900), (1900, 900)):
        pl += [(N("Marble_Tree_Base"), x, y, 0, 0), (N("Marble_Tree_Mid"), x, y, 400, 0), (N("Marble_Tree_Mid"), x, y, 800, 0), (N("Marble_Tree_Crown"), x, y, 1200, 0)]
    pl += [(N("Fountain_Marble_Tree"), 0, 520, 0, 0), (N("Brazier_Marble"), -250, 260, 0, 0), (N("Brazier_Marble"), 250, 260, 0, 0),
           (N("Banner_Tall"), -520, -330, 0, 0), (N("Banner_Tall"), 520, -330, 0, 0), (N("Palace_Buttress_Flying"), -400, 1100 - 80, 0, 0)]
    pl.append((N("Palace_Arcade_Bay_800"), -800, 700, 0, 0))
    pl.append((N("Palace_Arcade_Bay_800"), 0, 700, 0, 0))
    pl.append((N("Palace_Pillar_800"), 800, 700, 0, 0))
    C.render_scene(path, pl, (1500, -3600, 1300), (0, 500, 650), lens=26, res=(2600, 1500), samples=samples, lights=(), sun=(4.2, (48, 6, -28)), gsize=14000)


def main():
    argv = sys.argv
    args = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    fbx_dir, render_dir = args[0], args[1]
    os.makedirs(render_dir, exist_ok=True)
    E.reset_scene()
    E.make_materials()
    only = os.environ.get("CASTLE_ONLY")
    build_all(only.split(",") if only else None)
    C.finalize_meshes()
    if os.environ.get("CASTLE_SCENE"):
        hero_scene(os.path.join(render_dir, "elf_castle_scene.png"), int(os.environ.get("ELF_SAMPLES", 48)))
        return
    E.export_all(fbx_dir)
    if len(args) > 2 and args[2] == "norender":
        return
    C.set_left_pivot((P + "Wall_", P + "Stairs_Wall", P + "Bridge", P + "Stairs_Grand"))
    names = [nm for _, nm, _o, _h in E.PIECES]
    layout = [names] if only else LAYOUT(names)
    C.render_layout(os.path.join(render_dir, os.environ.get("CASTLE_OUT", "elf_castle_sheet.png")), layout,
                    res=tuple(int(v) for v in os.environ.get("ELF_RES", "2600x2000").split("x")),
                    tilt=float(os.environ.get("ELF_TILT", 58)), samples=int(os.environ.get("ELF_SAMPLES", 32)))


def LAYOUT(names):
    N = lambda k: P + k
    return [
        [N("Wall_Straight_400x800"), N("Wall_Window_400x800"), N("Wall_Postern_400x800"), N("Wall_Walk_400"), N("Stairs_Wall_800"), N("Gate_Arch_800x800"), N("Gate_Walk_800x400")],
        [[N("Tower_Round_Door"), N("Tower_Round_Mid"), N("Tower_Round_Top")], [N("Tower_Round_Door"), N("Tower_Round_Mid"), N("Tower_Round_Belvedere")],
         [N("Tower_Round_Base"), N("Tower_Round_Mid"), N("Tower_Round_Spire")], N("Spire_Needle")],
        [[N("Tower_Star_Door"), N("Tower_Star_Mid"), N("Tower_Star_Top")], [N("Tower_Star_Base"), N("Tower_Star_Mid"), N("Tower_Star_Spire")]],
        [[N("Tower_Hex_Door"), N("Tower_Hex_Mid"), N("Tower_Hex_Top")], [N("Tower_Hex_Base"), N("Tower_Hex_Mid"), N("Tower_Hex_Spire")]],
        [N("Palace_Wall_Straight_800x1200"), N("Palace_Wall_GreatWindow_800x1200"), N("Palace_Arcade_Bay_800"), N("Palace_Pillar_800"), N("Palace_Pillar_Tall_1200"),
         N("Palace_Pillar_Vault_1200"), N("Palace_Buttress_Flying"), N("Palace_Roof_Gable_800")],
        [N("Stairs_Grand_Outer_800"), N("Bridge_Arch_800"), [N("Marble_Tree_Base"), N("Marble_Tree_Mid"), N("Marble_Tree_Crown")], N("Fountain_Marble_Tree"), N("Brazier_Marble"), N("Banner_Tall")],
    ]


if __name__ == "__main__":
    main()
