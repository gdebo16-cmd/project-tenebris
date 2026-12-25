"""Elf model town laid out after the plan of Cesky Krumlov (a real town in a tight S-bend of the Vltava):
the town sits on a peninsula inside a river loop, so the water is its wall; only the narrow neck is walled and gated.
Curving lanes follow the river and climb to a small irregular square; a castle (our hall, towers) stands on the far bank,
joined by bridges; houses are packed along the lanes. Wooded outskirts across the water.
  python3 showcase_town.py <castle_ext_fbx> <castle_int_fbx> <elf_kit_fbx> <out_dir> [test|final|street|layout]"""
import math
import os
import random
import sys
import numpy as np
from showcase_common import Scene, C, E

EXT, INT, KIT, OUT = sys.argv[1:5]
MODE = sys.argv[5] if len(sys.argv) > 5 else "test"
S = Scene(EXT, INT, KIT)
X = lambda n: "SM_ElfCastle_" + n
K = lambda n: "SM_Elf_" + n
rng = random.Random(16)


RP = 4000   # peninsula radius
RW0, RW1 = 4150, 4950   # river bank radii (800 wide)
A0 = math.radians(158)  # river covers angles -A0..A0; the neck is open to the west
P = lambda r, a: (r * math.cos(a), r * math.sin(a))
def hex_spire(x, y, levels=6, yaw=0):
    """Tall stone hex tower with a Grove web cap (replaces the round vine Spire_Tower)."""
    S.add(X("Tower_Hex_Door"), x, y, 0, yaw)
    for lv in range(1, levels):
        S.add(X("Tower_Hex_Mid"), x, y, 400 * lv, yaw)
    S.add(X("Tower_Hex_Top"), x, y, 400 * levels, yaw)
    S.web_roof(x, y, 400 * levels + 380, yaw, 800, 800)


def grove_house(x, y, yaw, w=800, storeys=2):
    """Interior-style Grove house: sculpted tracery walls on a 400 bay grid, branch pillars rising into a web-vault roof."""
    c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    R = lambda lx, ly: (x + lx * c - ly * sn, y + lx * sn + ly * c)
    nx, ny = int(w // 400), 2
    sides = [(-(nx - 1) / 2 * 400 + i * 400, -ny * 200, 0) for i in range(nx)] + [(nx * 200, -(ny - 1) / 2 * 400 + j * 400, 90) for j in range(ny)] + \
            [((nx - 1) / 2 * 400 - i * 400, ny * 200, 180) for i in range(nx)] + [(-nx * 200, (ny - 1) / 2 * 400 - j * 400, 270) for j in range(ny)]
    kinds = ["Window_Grand", "Window_Pair", "Arcade", "Window", "Plain"]
    for s, (lx, ly, wy) in enumerate(sides):
        px, py = R(lx, ly)
        for st in range(storeys):
            if s == 0 and st == 0:
                nm = "Wall_Door"
            else:
                nm = "Wall_" + kinds[(s + st + int(abs(x) // 100)) % 5]
            S.add("SM_Elf_Grove_" + nm, px, py, 400 * st, yaw + wy)
    for lx, ly in ((-nx * 200, -ny * 200), (nx * 200, -ny * 200), (nx * 200, ny * 200), (-nx * 200, ny * 200)):
        px, py = R(lx, ly)
        S.add("SM_Elf_Grove_Pillar_Branch", px, py, 400 * storeys - 400, yaw)
    S.web_roof(x, y, 400 * storeys, yaw, nx * 400, ny * 400)


def tower(kind, x, y, yaw, levels=3):
    S.add(X(f"Tower_{kind}_Door"), x, y, 0, yaw)
    for lv in range(1, levels):
        S.add(X(f"Tower_{kind}_Mid"), x, y, 400 * lv, yaw)
    S.add(X(f"Tower_{kind}_Top"), x, y, 400 * levels, yaw)
    S.web_roof(x, y, 400 * levels + 380, yaw, 800, 800)


# ---- river (water ring with open west end) and its banks
water = E.material("WaterT", [(0.3, (0.07, 0.16, 0.2)), (0.7, (0.12, 0.26, 0.3))], 4.0, 0.08, 0.1, detail=6, wear=0.0)
NSEG = 48
for k in range(NSEG):
    a, b = -A0 + 2 * A0 * k / NSEG, -A0 + 2 * A0 * (k + 1) / NSEG
    S.plane(f"RIVER_{k}", [P(RW0, a), P(RW1, a), P(RW1, b), P(RW0, b)], 1.0 + 0.01 * k, water)
# bridges: north, east, south-east (each crosses the 800 water)
BR = []
for ang in (96, 0, -62):
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    x0, y0 = P(RW0 - 20, a)
    S.add(X("Bridge_Arch_800"), x0, y0, 0, math.degrees(a))
    BR.append((ang, P(RP - 100, a), P(RW1 + 600, a)))

# ---- the walled neck: a curved wall across the open west with a gate, towers at both ends
WALL_R = 4000
angs = [math.radians(a) for a in np.linspace(160, 200, 33)]
pts = [P(WALL_R, a) for a in angs]
CUMW = [0]
for i in range(1, len(pts)):
    CUMW.append(CUMW[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
def wpt(s):
    s = max(0, min(CUMW[-1], s))
    i = max(0, min(len(pts) - 2, int(np.searchsorted(CUMW, s, side="right") - 1)))
    f = (s - CUMW[i]) / (CUMW[i + 1] - CUMW[i])
    return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f)
LW = CUMW[-1]
NW = int(LW // 400)
UW = LW / NW
mid = NW // 2
kinds = ["Hex", "Star", "Hex", "Star", "Hex"]
ti = 0
for i in range(NW):
    if i in (mid - 1, mid):
        continue
    p0, p1 = wpt(i * UW), wpt((i + 1) * UW)
    yaw = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    S.add(X("Wall_Window_400x800" if i % 4 == 1 else "Wall_Straight_400x800"), p0[0], p0[1], 0, yaw)
    S.add(X("Wall_Walk_400"), p0[0], p0[1], 800, yaw)
    if i % 5 == 0 or i == NW - 1:
        t = wpt(i * UW)
        tower(kinds[ti % 5], t[0], t[1], yaw)
        ti += 1
pa, pb = wpt((mid - 1) * UW), wpt((mid + 1) * UW)
gm = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
gyaw = math.degrees(math.atan2(pb[1] - pa[1], pb[0] - pa[0]))
S.add(X("Gate_Arch_800x800"), gm[0], gm[1], 0, gyaw)
S.add(X("Gate_Walk_800x400"), gm[0], gm[1], 800, gyaw)
for sgn, sp in ((-1, (mid - 1) * UW - 340), (1, (mid + 1) * UW + 340)):
    q = wpt(sp)
    tower("Hex", q[0], q[1], gyaw)

# ---- curving lanes (Catmull-Rom through hand-placed points that follow the river bend)
def curve(ctrl, step=330):
    out = []
    c = [ctrl[0]] + ctrl + [ctrl[-1]]
    for i in range(1, len(c) - 2):
        p0, p1, p2, p3 = [np.array(q, float) for q in c[i - 1:i + 3]]
        n = max(2, int(np.linalg.norm(p2 - p1) // step))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)))
    out.append(tuple(c[-2]))
    return out
SQ_C = (-100, -150)
STREETS = [
    curve([(gm[0] + 300, gm[1]), (-3000, 150), (-2300, -350), (-1400, -250), SQ_C]),                       # gate to the square
    curve([SQ_C, (700, 250), (1500, 900), (1700, 1800), (1000, 2700), P(RP - 100, math.radians(96))]),    # square to the north bridge
    curve([SQ_C, (900, -300), (1800, -550), (2600, -250), P(RP - 100, 0)]),                               # square to the east bridge
    curve([(-900, -600), (-300, -1500), (500, -2300), (1300, -2700), P(RP - 100, math.radians(-62))]),    # south lane along the water
    curve([(-2300, -350), (-2500, 700), (-2000, 1700), (-1000, 2500), (200, 3000)]),                     # northwest lane up the hill
    curve([(-1400, -250), (-1700, -1300), (-1200, -2200), (-300, -3000)]),                               # southwest lane
    curve([(1700, 1800), (2600, 1900), (3000, 1400)]),
]
if MODE == "dusk":   # wet, dark, reflective paving
    paving = E.material("PavingT", [(0.30, (0.05, 0.05, 0.055)), (0.60, (0.11, 0.11, 0.12)), (0.85, (0.20, 0.20, 0.21))], 3.0, 0.10, 0.9, detail=11, wear=0.3)
else:
    paving = E.material("PavingT", [(0.30, (0.30, 0.29, 0.27)), (0.60, (0.52, 0.50, 0.46)), (0.85, (0.70, 0.68, 0.62))], 3.0, 0.85, 0.7, detail=10, wear=0.2)
for si, st in enumerate(STREETS):
    for k in range(len(st) - 1):
        (x0, y0), (x1, y1) = st[k], st[k + 1]
        d = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / d * 240, (x1 - x0) / d * 240
        S.plane(f"PAVE_ST{si}_{k}", [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], 0.8 + 0.013 * (si * 40 + k), paving)
SQUARE = [(-700, -650), (350, -750), (650, 250), (-500, 450)]
S.plane("PAVE_SQUARE", SQUARE, 1.7, paving)
S.add(X("Fountain_Marble_Tree"), -100, -150, 0, 0)

# ---- the castle on the far (north) bank above the bridge: hall, towers, a short wall
CAS = P(RW1 + 1500, math.radians(96))
S.add(K("Star_Hall_Base"), CAS[0], CAS[1], 0, 180)
S.add(K("Star_Hall_Mid"), CAS[0], CAS[1], 400, 180)
S.add(K("Roof_Star_1200"), CAS[0], CAS[1], 400, 180)
hex_spire(CAS[0] + 1300, CAS[1] + 100, 6)
for dx, kd in ((-1500, "Star"), (-900, "Hex"), (1900, "Hex")):
    tower(kd, CAS[0] + dx, CAS[1] - 200 + (150 if dx > 0 else 0), 0, 4)
# church with a tall tower near the square, on the lane up the hill
CH = (-1500, 1500)
for k in range(3):
    S.add(K("Nave_High_800"), CH[0] + 0, CH[1] + 800 * k - 800, 0, 0)
S.add(K("Grand_Arch_800"), CH[0], CH[1] - 1500, 0, 0)
hex_spire(CH[0], CH[1] + 1700, 7)
HALL = (900, -900)
S.add(K("Star_Hall_Base"), HALL[0], HALL[1], 0, 90)
S.add(K("Star_Hall_Mid"), HALL[0], HALL[1], 400, 90)
S.web_roof(HALL[0], HALL[1], 830, 90, 1200, 800)
for st in STREETS[:2]:
    for j in range(2, len(st) - 1, 2):
        (x0, y0), (x1, y1) = st[j], st[j + 1]
        d = math.hypot(x1 - x0, y1 - y0) or 1
        S.add(K("Lamp_Post"), x0 - (y1 - y0) / d * 300, y0 + (x1 - x0) / d * 300, 0, 0)

# ---- houses: packed along the lanes, smaller footprints, plus the wooded outskirts
TAKEN = [(CAS[0], CAS[1], 1000), (CAS[0] + 1300, CAS[1] + 100, 600), (CH[0], CH[1], 1500), (CH[0], CH[1] + 1700, 560), (HALL[0], HALL[1], 700), (-100, -150, 450)]
for dx in (-1500, -900, 1900):
    TAKEN.append((CAS[0] + dx, CAS[1] - 200, 500))
SQA = np.array(SQUARE)
FLAT = [(q[0], q[1]) for st in STREETS for q in st]
STA = np.array(FLAT)


def street_dist(x, y):
    d = np.hypot(STA[:, 0] - x, STA[:, 1] - y)
    i = int(np.argmin(d))
    return float(d[i]), STA[i]


def on_land(x, y):
    r = math.hypot(x, y)
    return r < RP - 220 and not (math.degrees(math.atan2(y, x)) > 168 and False)


def blocked(x, y, r):
    for tx, ty, tr in TAKEN:
        if math.hypot(x - tx, y - ty) < tr * 0.8 + r * 0.8:
            return True
    if min(SQA[:, 0]) - r < x < max(SQA[:, 0]) + r and min(SQA[:, 1]) - r < y < max(SQA[:, 1]) + r:
        return True
    d, _ = street_dist(x, y)
    return d < 250 + r * 0.7


KINDS = [("gh", 560, 6), ("gh3", 560, 3), ("gh2", 700, 4), ("pal", 600, 3), ("hexh", 520, 3), ("starh", 560, 3), ("nave", 650, 3), ("star", 700, 2), ("tower", 520, 1)]
WEIGHTS = [k[2] for k in KINDS]
ROOFS = ["Roof_Swept_800x800", "Roof_LeafGable_800x800"]
placed = 0


def put(kind, r, x, y, yaw):
    global placed
    if kind == "gh":
        grove_house(x, y, yaw, 800, 2)
    elif kind == "gh3":
        grove_house(x, y, yaw, 800, 3)
    elif kind == "gh2":
        grove_house(x, y, yaw, 1200, 2)
    elif kind in ("pal", "pal2"):
        c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for side, (lx, ly) in enumerate(((-400, -400), (400, -400), (400, 400), (-400, 400))):
            wx, wy = x + lx * c - ly * sn, y + lx * sn + ly * c
            for st in range(1 if kind == "pal" else 2):
                if side == 0:
                    nm = "Palace_Wall_Straight_800x1200" if st else "Palace_Wall_GreatWindow_800x1200"
                    if st == 0:
                        S.add(X("Wall_Postern_400x800"), wx, wy, 0, yaw + 90 * side)
                        px, py = wx + 400 * math.cos(math.radians(yaw)), wy + 400 * math.sin(math.radians(yaw))
                        S.add(X("Wall_Straight_400x800"), px, py, 0, yaw + 90 * side)
                        continue
                else:
                    nm = "Palace_Wall_GreatWindow_800x1200" if (side + st) % 2 else "Palace_Wall_Straight_800x1200"
                S.add(X(nm), wx, wy, 1200 * st, yaw + 90 * side)
        S.web_roof(x, y, 1200 * (1 if kind == "pal" else 2), yaw, 800, 800)
    elif kind in ("hexh", "starh"):
        k = "Hex" if kind == "hexh" else "Star"
        lv = rng.choice([2, 3])
        S.add(X(f"Tower_{k}_Door"), x, y, 0, yaw)
        for l in range(1, lv):
            S.add(X(f"Tower_{k}_Mid"), x, y, 400 * l, yaw)
        S.add(X(f"Tower_{k}_Top"), x, y, 400 * lv, yaw)
        S.web_roof(x, y, 400 * lv + 380, yaw, 800, 800)
    elif kind in ("tree2", "tree3"):
        lv = 2 if kind == "tree2" else 3
        S.add(K("Hollow_Tree_Door"), x, y, 0, yaw)
        for l in range(1, lv):
            S.add(K("Hollow_Tree_Mid"), x, y, 400 * l, yaw)
        S.web_roof(x, y, 400 * lv + 30, yaw, 800, 800)
    elif kind == "hall2":
        S.add(K("Hollow_Tree_Hall_Door"), x, y, 0, yaw)
        S.add(K("Hollow_Tree_Hall_Mid"), x, y, 400, yaw)
        S.web_roof(x, y, 830, yaw, 1200, 800)
    elif kind == "nave":
        S.add(K("Nave_High_800"), x, y, 0, yaw)
    elif kind == "star":
        S.add(K("Star_Hall_Base"), x, y, 0, yaw)
        S.add(K("Star_Hall_Mid"), x, y, 400, yaw)
        S.web_roof(x, y, 830, yaw, 1200, 800)
    elif kind == "arch":
        S.add(K("Grand_Arch_800"), x, y, 0, yaw)
        S.add(K("Wall_High_Window"), x, y + 40, 0, yaw)
    elif kind == "pod":
        S.add(K("Pod_House"), x, y, 0, yaw)
    elif kind == "tower":
        hex_spire(x, y, 4, yaw)
    else:
        S.add(K("Pavilion_Round"), x, y, 0, yaw)
        S.web_roof(x, y, 430, yaw, 800, 800)
    TAKEN.append((x, y, r))
    placed += 1


for st in STREETS:
    for side in (1, -1):
        pos = 0
        k = 0
        while k < len(st) - 1:
            (x0, y0), (x1, y1) = st[k], st[k + 1]
            d = math.hypot(x1 - x0, y1 - y0) or 1
            ux, uy = (x1 - x0) / d, (y1 - y0) / d
            nx, ny = -uy * side, ux * side
            kind, r, _w = rng.choices(KINDS, WEIGHTS)[0]
            off = 240 + r * 0.8 + rng.uniform(0, 40)
            x, y = x0 + ux * d * 0.5 + nx * off, y0 + uy * d * 0.5 + ny * off
            if on_land(x, y) and not blocked(x, y, r):
                put(kind, r, x, y, math.degrees(math.atan2(-nx, ny)))
            k += 1
# fill the blocks between lanes (doors toward the nearest lane)
for attempt in range(60000):
    if placed >= 140:
        break
    kind, r, _w = rng.choices(KINDS, WEIGHTS)[0]
    ang = rng.uniform(0, 2 * math.pi)
    rr = RP * math.sqrt(rng.random())
    x, y = rr * math.cos(ang), rr * math.sin(ang)
    if not on_land(x, y) or blocked(x, y, r) or math.hypot(x + WALL_R, y) < 700 and abs(y) < 700:
        continue
    if x < -WALL_R + 500 + r * 0.7:
        continue
    d, q = street_dist(x, y)
    dx, dy = q[0] - x, q[1] - y
    m = math.hypot(dx, dy) or 1
    put(kind, r, x, y, math.degrees(math.atan2(dx / m, -dy / m)))
# wooded outskirts: tree houses scattered on the far bank west and south
for attempt in range(4000):
    kind, r, _w = rng.choices([KINDS[0], KINDS[2], KINDS[5]], [3, 3, 3])[0]
    ang = rng.uniform(0, 2 * math.pi)
    rr = rng.uniform(RW1 + 500, RW1 + 2600)
    x, y = rr * math.cos(ang), rr * math.sin(ang)
    if abs(ang - math.radians(96)) < 0.5 or math.sin(ang) < -0.2 or math.cos(ang) < -0.6 or blocked(x, y, r) or placed >= 175:
        continue
    put(kind, r, x, y, rng.uniform(0, 360))
print("houses placed", placed)
gS = STREETS[0][0]

def main():
    pl = S.resolve()
    os.makedirs(OUT, exist_ok=True)
    S.write_layout(os.path.join(OUT, "elf_town_layout.json"), "Elf town after the plan of Cesky Krumlov (river-loop town). Pieces are the exported castle/kit FBX, one actor per entry.")
    if MODE == "layout":
        return
    if MODE == "dusk":
        DR, DS = ((1300, 750), 16) if os.environ.get("DUSK_TEST") else ((2600, 1500), 64)
        lamps = []
        for it in S.items:
            if it[0] == "SM_Elf_Lamp_Post":
                lamps.append((it[1], it[2], 300))
        st1 = STREETS[1]
        cam = (st1[-7][0], st1[-7][1], 175)
        tgt = (CAS[0], CAS[1], 900)
        print("DUSKCAM", cam, tgt, [tuple(round(v) for v in p) for p in st1[:8]])
        lamps.sort(key=lambda p: (p[0] - cam[0]) ** 2 + (p[1] - cam[1]) ** 2)
        lights = tuple(((x, y, z), 40000) for x, y, z in lamps[:14])
        C.render_scene(os.path.join(OUT, "elf_town_hero_dusk.png"), pl, cam, tgt, lens=20, res=DR, samples=DS, lights=lights,
                       sun=(0.5, (-78, 8, -35)), sky=(0.05, 0.09, 0.2, 0.9), gsize=40000)
        return
    big = MODE in ("final", "street", "hero")
    res, smp = ((2600, 1500), 40) if big else ((1500, 860), 12)
    sun = (4.0, (-50, 8, -35))
    if MODE != "street":
        C.render_scene(os.path.join(OUT, "elf_town_hero.png"), pl, (-2500, -13500, 10500), (200, 700, 0), lens=34, res=res, samples=smp, lights=(), sun=sun, gsize=40000)
        S.clear_render_objects()
    if MODE == "hero":
        return
    C.render_scene(os.path.join(OUT, "elf_town_street.png"), pl, (gm[0] + 1500, gm[1] - 150, 330), (gm[0] - 200, gm[1], 550), lens=24, res=res, samples=smp, lights=(), sun=sun, gsize=40000)


main()
