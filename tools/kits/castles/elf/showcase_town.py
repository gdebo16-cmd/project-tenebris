"""Elf model town laid out after the plan of Rothenburg ob der Tauber (a real walled town on a promontory):
an irregular wall ring (not a rectangle) with towers of different shapes, a heavier double wall on the north side, three gates,
a trapezoid market square with the town hall closing its north side and a fountain, a church with a tall tower on the spine street,
a street from the main gate to the square that bends with the ground, lanes to the other gates, and dense rows of varied houses.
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

# ---- wall ring: a closed curve with a bulge to the east and a narrower neck to the north-west (a promontory)
NS = 6000
T = np.linspace(0, 2 * math.pi, NS, endpoint=False)
RX = 4500 * (1 + 0.10 * np.cos(2 * T) + 0.05 * np.sin(3 * T))
RY = 3300 * (1 + 0.14 * np.sin(T) - 0.06 * np.cos(3 * T))
CX, CY = RX * np.cos(T), RY * np.sin(T)
seg = np.hypot(np.diff(np.append(CX, CX[0])), np.diff(np.append(CY, CY[0])))
CUM = np.concatenate([[0], np.cumsum(seg)])
PER = CUM[-1]


def pt(s):
    s = s % PER
    i = int(np.searchsorted(CUM, s, side="right") - 1)
    i = min(i, NS - 1)
    f = (s - CUM[i]) / max(seg[i], 1e-6)
    j = (i + 1) % NS
    return (CX[i] + (CX[j] - CX[i]) * f, CY[i] + (CY[j] - CY[i]) * f)


def tangent(s):
    a, b = pt(s - 60), pt(s + 60)
    return math.atan2(b[1] - a[1], b[0] - a[0])


N = int(round(PER / 400))
U = PER / N
# arc index of the south gate (the point nearest -y on the axis)
iS = int(np.argmin(np.hypot(CX, CY + 5000))) if False else int(np.argmin(np.abs(np.degrees(np.arctan2(CY, CX)) + 90)))
sS = CUM[iS]
sE = CUM[int(np.argmin(np.abs(np.degrees(np.arctan2(CY, CX)) - 0)))]
sN = CUM[int(np.argmin(np.abs(np.degrees(np.arctan2(CY, CX)) - 100)))]
gates = []
for sg in (sS, sE, sN):
    gates.append(round(sg / U))   # unit index where the 800-wide gate starts


def unit_s(i):
    return (i % N) * U


skip = set()
for g in gates:
    for d in (-1, 0, 1, 2):
        skip.add((g + d) % N)
TOWER_KINDS = ["Round", "Star", "Hex", "Round", "Hex", "Star"]


def tower(kind, x, y, yaw, levels=3):
    k = {"Round": "Round", "Star": "Star", "Hex": "Hex"}[kind]
    S.add(X(f"Tower_{k}_Door"), x, y, 0, yaw)
    for lv in range(1, levels):
        S.add(X(f"Tower_{k}_Mid"), x, y, 400 * lv, yaw)
    if k == "Round":
        S.add(X("Tower_Round_Spire" if (round(x + y) // 7) % 2 else "Tower_Round_Belvedere"), x, y, 400 * levels, yaw)
    else:
        S.add(X(f"Tower_{k}_Spire"), x, y, 400 * levels, yaw)


ti = 0
for i in range(N):
    if i in skip:
        continue
    s0, s1 = unit_s(i), unit_s(i) + U
    p0, p1 = pt(s0), pt(s1)
    yaw = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    S.add(X("Wall_Window_400x800" if i % 5 == 2 else "Wall_Straight_400x800"), p0[0], p0[1], 0, yaw)
    S.add(X("Wall_Walk_400"), p0[0], p0[1], 800, yaw)
    if i % 6 == 0:
        tower(TOWER_KINDS[ti % len(TOWER_KINDS)], p0[0], p0[1], yaw)
        ti += 1
# gates: arch centred on the 800 span, a hex tower either side
for g in gates:
    sa, sb = unit_s(g), unit_s(g) + 2 * U
    pa, pb = pt(sa), pt(sb)
    mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
    yaw = math.degrees(math.atan2(pb[1] - pa[1], pb[0] - pa[0]))
    S.add(X("Gate_Arch_800x800"), mid[0], mid[1], 0, yaw)
    S.add(X("Gate_Walk_800x400"), mid[0], mid[1], 800, yaw)
    for sgn in (-1, 1):
        sc = (sa - 360) if sgn < 0 else (sb + 360)
        p = pt(sc)
        tower("Hex", p[0], p[1], math.degrees(tangent(sc)))
# the north side is the most heavily fortified: a second, inner wall
for i in range(N):
    p0 = pt(unit_s(i))
    ang = math.degrees(math.atan2(p0[1], p0[0]))
    if 55 < ang < 140 and i not in skip:
        t = tangent(unit_s(i))
        nx, ny = math.sin(t), -math.cos(t)       # outward
        q = (p0[0] - nx * 800, p0[1] - ny * 800)
        S.add(X("Wall_Straight_400x800" if i % 3 else "Wall_Window_400x800"), q[0], q[1], 0, math.degrees(t))

# ---- inside the ring
ring = list(zip(CX[::12], CY[::12]))
RING = np.array(ring)


def inside(x, y):
    c = False
    n = len(ring)
    for i in range(n):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % n]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def ring_dist(x, y):
    return float(np.min(np.hypot(RING[:, 0] - x, RING[:, 1] - y)))


# streets (polylines): main spine from the south gate bends up to the square, lanes to the east and north gates, a lane west to the church
gS, gE, gN = [pt(unit_s(g) + U) for g in gates]
STREETS = [
    [(gS[0], gS[1] + 500), (gS[0] + 250, -1900), (gS[0] - 150, -1100), (0, -520)],
    [(1200, 260), (2600, 450), (gE[0] - 1300, gE[1] - 200), (gE[0] - 450, gE[1])],
    [(0, 1100), (250, 2300), (gN[0], gN[1] - 500)],
    [(-1200, 260), (-2200, -200), (-3600, -400)],
]
SQUARE = [(-1000, -600), (1100, -700), (1250, 900), (-1100, 900)]
HALL = (50, 1700)
CHURCH_X = -2500
for st in STREETS:
    pass
paving = E.material("PavingT", [(0.30, (0.30, 0.29, 0.27)), (0.60, (0.52, 0.50, 0.46)), (0.85, (0.70, 0.68, 0.62))], 3.0, 0.85, 0.7, detail=10, wear=0.2)
for si, st in enumerate(STREETS):
    for k in range(len(st) - 1):
        (x0, y0), (x1, y1) = st[k], st[k + 1]
        d = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / d * 260, (x1 - x0) / d * 260
        S.plane(f"PAVE_ST{si}_{k}", [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], 0.8 + 0.05 * si, paving)
S.plane("PAVE_SQUARE", SQUARE, 1.6, paving)
# town hall (north side of the square), fountain, church with tower
S.add(K("Star_Hall_Base"), HALL[0], HALL[1], 0, 0)
S.add(K("Star_Hall_Mid"), HALL[0], HALL[1], 400, 0)
S.add(K("Roof_Star_1200"), HALL[0], HALL[1], 400, 0)
S.add(K("Spire_Tower"), HALL[0] + 1250, HALL[1] + 100, 0, 0)
S.add(X("Fountain_Marble_Tree"), 0, 120, 0, 0)
for k, y in enumerate((-200, 600, 1400)):
    S.add(K("Nave_High_800"), CHURCH_X, y, 0, 0)
S.add(K("Grand_Arch_800"), CHURCH_X, -700, 0, 0)
S.add(K("Spire_Tower"), CHURCH_X, 2300, 0, 0)
S.add(K("Roof_LeafGable_800x800"), CHURCH_X, 2300 + 900, 400, 0) if False else None
LAMPS = []
for si in (0, 2):
    st = STREETS[si]
    for k in range(len(st) - 1):
        (x0, y0), (x1, y1) = st[k], st[k + 1]
        d = math.hypot(x1 - x0, y1 - y0)
        for j in range(int(d // 700)):
            u = (j + 0.5) * 700 / d
            nx, ny = -(y1 - y0) / d, (x1 - x0) / d
            S.add(K("Lamp_Post"), x0 + (x1 - x0) * u + nx * 330, y0 + (y1 - y0) * u + ny * 330, 0, math.degrees(math.atan2(ny, nx)))

# ---- houses: varied, packed along the streets and in the blocks between
TAKEN = [(HALL[0], HALL[1], 760), (HALL[0] + 1250, HALL[1] + 100, 560), (CHURCH_X, 500, 900), (CHURCH_X, 1600, 700), (CHURCH_X, 2300, 560), (0, 120, 420)]
SQ = np.array(SQUARE)


def blocked(x, y, r):
    for tx, ty, tr in TAKEN:
        if math.hypot(x - tx, y - ty) < tr * 0.8 + r * 0.8:
            globals().setdefault('BR', {}).setdefault('tk', 0); BR['tk'] += 1
            return True
    # market square and streets stay open
    if min(SQ[:, 0]) - r < x < max(SQ[:, 0]) + r and min(SQ[:, 1]) - r < y < max(SQ[:, 1]) + r:
        globals().setdefault('BR', {}).setdefault('sq', 0); BR['sq'] += 1
        return True
    for st in STREETS:
        for k in range(len(st) - 1):
            (x0, y0), (x1, y1) = st[k], st[k + 1]
            d2 = (x1 - x0) ** 2 + (y1 - y0) ** 2
            u = max(0, min(1, ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / d2))
            if math.hypot(x - (x0 + u * (x1 - x0)), y - (y0 + u * (y1 - y0))) < 270 + r * 0.75:
                globals().setdefault('BR', {}).setdefault('st', 0); BR['st'] += 1
                return True
    return False


def nearest_street_dir(x, y):
    best = (1e9, 0, 1)
    for st in STREETS:
        for k in range(len(st) - 1):
            (x0, y0), (x1, y1) = st[k], st[k + 1]
            d2 = (x1 - x0) ** 2 + (y1 - y0) ** 2
            u = max(0, min(1, ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / d2))
            qx, qy = x0 + u * (x1 - x0), y0 + u * (y1 - y0)
            d = math.hypot(x - qx, y - qy)
            if d < best[0]:
                best = (d, qx - x, qy - y)
    d, dx, dy = best
    m = math.hypot(dx, dy) or 1
    return dx / m, dy / m


KINDS = [("tree2", 490, 5), ("tree3", 490, 4), ("hall2", 650, 2), ("pod", 430, 3), ("tower", 480, 1), ("pavilion", 490, 1)]
WEIGHTS = [k[2] for k in KINDS]
ROOFS = ["Roof_Swept_800x800", "Roof_LeafGable_800x800"]
placed = 0


def put(kind, r, x, y, yaw):
    global placed
    if kind in ("tree2", "tree3"):
        lv = 2 if kind == "tree2" else 3
        S.add(K("Hollow_Tree_Door"), x, y, 0, yaw)
        for l in range(1, lv):
            S.add(K("Hollow_Tree_Mid"), x, y, 400 * l, yaw)
        S.add(K(rng.choice(ROOFS)), x, y, 400 * (lv - 1), yaw)
    elif kind == "hall2":
        S.add(K("Hollow_Tree_Hall_Door"), x, y, 0, yaw)
        S.add(K("Hollow_Tree_Hall_Mid"), x, y, 400, yaw)
        S.add(K(rng.choice(["Roof_Swept_1200x800", "Roof_LeafGable_1200x800"])), x, y, 400, yaw)
    elif kind == "pod":
        S.add(K("Pod_House"), x, y, 0, yaw)
    elif kind == "tower":
        S.add(K("Spire_Tower"), x, y, 0, yaw)
    else:
        S.add(K("Pavilion_Round"), x, y, 0, yaw)
        S.add(K("Roof_Swept_800x800"), x, y, 400, yaw)
    TAKEN.append((x, y, r))
    placed += 1


# rows of houses along every street, both sides, doors toward the street
for st in STREETS:
    for k in range(len(st) - 1):
        (x0, y0), (x1, y1) = st[k], st[k + 1]
        d = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / d, (y1 - y0) / d
        for side in (1, -1):
            nx, ny = -uy * side, ux * side
            pos = 250.0
            while pos < d - 250:
                kind, r, _w = rng.choices(KINDS, WEIGHTS)[0]
                off = 300 + r + rng.uniform(0, 60)
                x, y = x0 + ux * pos + nx * off, y0 + uy * pos + ny * off
                if inside(x, y) and ring_dist(x, y) > 420 + r * 0.7 and not blocked(x, y, r):
                    put(kind, r, x, y, math.degrees(math.atan2(-nx, ny)))
                    pos += 2 * r + rng.uniform(20, 90)
                else:
                    pos += 200
for attempt in range(40000):
    if placed >= 150:
        break
    kind, r, _w = rng.choices(KINDS, WEIGHTS)[0]
    x, y = rng.uniform(-4800, 5000), rng.uniform(-3000, 3800)
    if not inside(x, y) or ring_dist(x, y) < 420 + r * 0.7 or blocked(x, y, r):
        continue
    dx, dy = nearest_street_dir(x, y)
    put(kind, r, x, y, math.degrees(math.atan2(dx, -dy)))
print("houses placed", placed, "walls", N, "gates", gates, globals().get("BR"))


def main():
    pl = S.resolve()
    os.makedirs(OUT, exist_ok=True)
    S.write_layout(os.path.join(OUT, "elf_town_layout.json"), "Elf town after the plan of Rothenburg ob der Tauber. Pieces are the exported castle/kit FBX, one actor per entry.")
    if MODE == "layout":
        return
    big = MODE in ("final", "street")
    res, smp = ((2600, 1500), 40) if big else ((1500, 860), 12)
    sun = (4.0, (-50, 8, -35))
    if MODE != "street":
        C.render_scene(os.path.join(OUT, "elf_town_hero.png"), pl, (-900, -9300, 5200), (0, 150, 300), lens=30, res=res, samples=smp, lights=(), sun=sun, gsize=40000)
        S.clear_render_objects()
    C.render_scene(os.path.join(OUT, "elf_town_street.png"), pl, (gS[0] + 60, gS[1] + 1250, 240), (0, 200, 700), lens=22, res=res, samples=smp, lights=(), sun=sun, gsize=40000)


main()
