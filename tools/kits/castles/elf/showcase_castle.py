"""Elf castle: ONE massive joined building after Chateau de Chambord / Neuschwanstein: four wings round an enclosed courtyard on a vaulted
undercroft (dungeon), 3 storeys of palace walls, corner and side towers, one Grove web-vault roofline, a great hall, a throne room, a chapel,
staircases. The cutaway opens the front wing (great hall over the dungeon), the back wing (throne room) and the west wing (chapel).
  python3 showcase_castle.py <castle_ext_fbx> <castle_int_fbx> <elf_kit_fbx> <out_dir> [test|hero|herotest|cutaway|layout]"""
import math
import os
import sys
import numpy as np
from showcase_common import Scene, C, E
import bpy
import bmesh

EXT, INT, KIT, OUT = sys.argv[1:5]
MODE = sys.argv[5] if len(sys.argv) > 5 else "test"
CUT = MODE in ("cutaway", "cutawayb", "test", "layout")   # "hero" and "herotest" are the intact castle
S = Scene(EXT, INT, KIT)
X = lambda n: "SM_ElfCastle_" + n
K = lambda n: "SM_Elf_" + n
I = lambda n: "SM_ElfCastleInt_" + n
a = S.add
I2 = lambda n: "SM_Elf_Int_" + n




# ================= the castle =================
# An irregular plan of wings (rects on the 800 grid) that join into ONE building: tall throne wing along the back, a long tall chapel
# wing on the west, a lower east wing, the great-hall wing forward on the dungeon undercroft and a low gatehouse gallery. The wings enclose
# an uneven courtyard. Every wall bay is placed only where it is exposed, so wings merge and steps in height show.
SH = 1200
WINGS = {   # name: (x0, y0, x1, y1, storeys incl. undercroft)
    "throne": (-2400, -4000, 4000, -1600, 4),
    "chapel": (-4800, -4000, -2400, 800, 4),
    "east": (2400, -1600, 4800, 1600, 3),
    "great": (-1600, 800, 3200, 3200, 3),
    "gate": (-4800, 800, -1600, 1600, 2),
    "pavE": (6400, -800, 8000, 800, 3),         # Rivendell-style pavilions on their own rock, joined to the castle by bridges
    "pavW": (-8000, -1600, -6400, 0, 3),
}
# bays opened for the bridges: (wing, side, bay index, storey)
OPEN = {("east", "E", 1, 1), ("pavE", "W", 1, 1), ("chapel", "W", 2, 1), ("pavW", "E", 0, 1)}
COURT = (-2400, -1600, 2400, 800)
CUTW = {"great": CUT, "throne": CUT, "chapel": CUT}


def cover(x, y):
    """storeys of the tallest wing covering a point (0 = outside the building)"""
    n = 0
    for (x0, y0, x1, y1, ns) in WINGS.values():
        if x0 < x < x1 and y0 < y < y1:
            n = max(n, ns)
    return n


def in_court(x, y):
    return COURT[0] < x < COURT[2] and COURT[1] < y < COURT[3]


G = lambda n: "SM_Elf_Grove_" + n
TILE_ROWS = (   # three 400 rows per 800x1200 bay, bottom to top: high arcade arches, grand windows, paired lancets
    ("Wall_Arcade", "Wall_Window_Grand", "Wall_Window_Pair"),
    ("Wall_Window_Grand", "Wall_Window_Grand", "Wall_Window_Pair"),
    ("Wall_Door_Grand", "Wall_Window_Grand", "Wall_Window_Grand"),
)


def wall(i, x, y, z, yaw):
    # a less regular rhythm than strict alternation, and about two in five bays are built from the Grove tracery walls (high arches, big windows)
    h = (int(x // 800) * 7 + int(y // 800) * 13 + int(z // 1200) * 5 + i) % 5
    c_, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    if h in (0, 3) and z >= SH:
        rows = TILE_ROWS[(int(x // 800) + int(y // 800)) % 3]
        for r_, nm in enumerate(rows):
            for cc in range(2):
                lx, ly = 200 + 400 * cc, -120
                a(G(nm), x + lx * c_ - ly * s_, y + lx * s_ + ly * c_, z + 400 * r_, yaw)
        return
    win = (0, 1, 0, 0, 1, 0, 1, 1)[(i * 3 + (round(z) // 1200) * 5 + (round(x // 800) + round(y // 800)) % 3) % 8] == 0
    a(X("Palace_Wall_GreatWindow_800x1200" if win else "Palace_Wall_Straight_800x1200"), x, y, z, yaw)


for name, (x0, y0, x1, y1, ns) in WINGS.items():
    sides = []
    for k in range((x1 - x0) // 800):
        sides.append(("S", x0 + 800 * k, y0, 0, x0 + 800 * k + 400, y0 - 200, k))
        sides.append(("N", x1 - 800 * k, y1, 180, x1 - 800 * k - 400, y1 + 200, k))
    for k in range((y1 - y0) // 800):
        sides.append(("E", x1, y0 + 800 * k, 90, x1 + 200, y0 + 800 * k + 400, k))
        sides.append(("W", x0, y1 - 800 * k, 270, x0 - 200, y1 - 800 * k - 400, k))
    for (d, px, py, yaw, ox, oy, k) in sides:
        other = cover(ox, oy)
        court = in_court(ox, oy)
        for s in range(ns):
            if s < other:
                continue
            if court and s == 0:
                continue
            # cutaway: open the great hall's front, the throne room's courtyard side, the chapel's courtyard side
            if CUT and name == "great" and d == "N" and -1600 <= ox <= 2400:
                continue
            if CUT and name == "throne" and d == "N" and s in (1, 2) and -400 <= ox <= 2000:
                continue
            if CUT and name == "chapel" and d == "E" and s in (1, 2) and oy > -4000 and ox > -2400:
                continue
            if (name, d, k, s) in OPEN:
                continue
            wall(k + s, px, py, SH * s, yaw)
            # balconies on the outer faces of the upper storeys
            if s >= 2 and not court and other == 0 and k % 3 == 1 and name not in ("gate",):
                c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                lx, ly = 400, -245
                a(I2("Balcony_Outer_400"), px + lx * c - ly * sn, py + lx * sn + ly * c, SH * s + 560, yaw)
            # roofline: pediments along the eaves of every outer bay, and corbelled roof turrets with their own web roofs
            if s == ns - 1 and not court and other == 0:
                c2, s2 = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                top = SH * ns
                gab = (k + len(name)) % 4 == 2
                if gab:    # a steep closed slate cross-gable with a lancet window, flush with the outer wall face
                    a(G("Gable_Slate_800"), px + 400 * c2 - 200 * s2 * -1 * 0 + (-1) * (200) * -s2 * 0 - 200 * s2 * 0 + 0, 0, 0, 0) if False else None
                    a(G("Gable_Slate_800"), px + 400 * c2 - 200 * s2, py + 400 * s2 + 200 * c2, top, yaw)
                else:
                    for lx in (200, 600):
                        a(G("Gable_Web_400" if (k + (lx > 300)) % 2 == 0 else "Gable_Web_400_Vesica"), px + lx * c2 + 120 * s2, py + lx * s2 - 120 * c2, top, yaw)
                    if k % 4 == 0:
                        a(G("Dormer_Slate"), px + 400 * c2 - 80 * s2, py + 400 * s2 + 80 * c2, top + 40, yaw)
                if k % 5 == 3:
                    a(G("Chimney_Stack"), px + 250 * c2 - 260 * s2, py + 250 * s2 + 260 * c2, top, yaw)
                nbays = (x1 - x0) // 800 if d in ("S", "N") else (y1 - y0) // 800
                if 0 < k < nbays - 1 and (k + len(name)) % 3 == 1 and not gab:
                    tx, ty = px + 100 * s2 * 0 + 120 * s2, py - 120 * c2
                    lv = 2 + (k % 2)
                    for q in range(lv):
                        a(X("Tower_Hex_Mid"), tx, ty, top + 400 * q)
                    a(X("Tower_Hex_Top"), tx, ty, top + 400 * lv)
                    S.web_roof(tx, ty, top + 400 * lv + 380, 0, 800, 800)
            if s == 1 and not court and other == 0 and name in ("great", "throne") and k % 4 == 2:
                c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                a(I2("Balcony_Outer_400"), px + 400 * c + 245 * sn, py + 400 * sn - 245 * c, SH * s + 560, yaw)

# bridges (two spans each) at storey-1 floor level, and a gable-roofed landing on each pavilion
for (bx, by, byaw) in ((4800, -400, 0), (5600, -400, 0), (-4800, -1200, 180), (-5600, -1200, 180)):
    a(X("Bridge_Arch_800"), bx, by, SH - 300, byaw)
# arcaded porch: deep recessed loggia bays in front of the gate and along the great-hall wing's ground storey
if not CUT:
    for px_ in (-1400, -2200):
        a(X("Palace_Arcade_Bay_800"), px_, 2063, 0, 180)
    for px_ in range(3000, -1800, -800):
        a(X("Palace_Arcade_Bay_800"), px_, 3663, 0, 180)
# the gate in the gatehouse gallery's front, opening on the courtyard corner
a(X("Wall_Straight_400x800"), -1600 - 800, 1600, 0, 180) if False else None
if not CUT:
    a(X("Gate_Arch_800x800"), -1600, 1600, 0, 180)
    a(X("Gate_Walk_800x400"), -1600, 1600, 800, 180)

# roofline: Grove web roof on every covered 400 cell, a lattice spire on every second bay; cut wings are left open
for ix in range(-14, 14):
    for iy in range(-12, 10):
        cx, cy = 200 + 400 * ix, 200 + 400 * iy
        n = cover(cx, cy)
        if n == 0:
            continue
        if CUT and any(x0 < cx < x1 and y0 < cy < y1 and CUTW.get(nm) for nm, (x0, y0, x1, y1, _) in WINGS.items()):
            continue
        a("SM_Elf_Grove_Roof_Web_400", cx, cy, SH * n)
        if ix % 2 == 0 and iy % 2 == 0 and cover(cx + 400, cy) and cover(cx, cy + 400) and cover(cx - 400, cy) and cover(cx, cy - 400):
            a("SM_Elf_Grove_Spire_Web_400", cx + 200, cy + 200, SH * n + 200)


def hex_tower(x, y, levels):
    a(X("Tower_Hex_Door"), x, y, 0)
    for k in range(1, levels):
        a(X("Tower_Hex_Mid"), x, y, 400 * k)
    a(X("Tower_Hex_Top"), x, y, 400 * levels)
    S.web_roof(x, y, 400 * levels + 380, 0, 800, 800)


# a hex tower on every exposed outside corner, heights varied
seen = set()
for name, (x0, y0, x1, y1, ns) in WINGS.items():
    for (cx, cy, sx, sy) in ((x0, y0, -1, -1), (x1, y0, 1, -1), (x1, y1, 1, 1), (x0, y1, -1, 1)):
        if (cx, cy) in seen or cover(cx + 200 * sx, cy + 200 * sy) or cover(cx + 200 * sx, cy - 200 * sy) and cover(cx - 200 * sx, cy + 200 * sy):
            continue
        seen.add((cx, cy))
        lv = 3 * ns + 2 + (abs(cx // 800) * 3 + abs(cy // 800) * 5) % 5
        if (cx, cy) == (-4800, -4000):
            lv = 20
        if CUT and name == "great" and cy == 3200 and cx == -1600:
            continue
        hex_tower(cx, cy, lv)
# extra towers breaking the long runs
for (tx, ty, lv) in ((800, -4000, 17), (4000, -4000, 15), (3200, 3200, 12)):
    if (tx, ty) not in seen:
        hex_tower(tx, ty, lv)

# ---- the rock base
from showcase_common import rock_real
rock = rock_real("RockC")
PX0, PX1, PY0, PY1 = -5400, 5300, -5400, 4700
PLATS = [(PX0, PX1, PY0, PY1), (6200, 9000, -1800, 1800), (-8800, -6200, -2400, 800)]
STEP = 110
gx = np.arange(-14000, 14000 + STEP, STEP)
gy = np.arange(-10500, 10500 + STEP, STEP)
rr = np.random.RandomState(7)
ph = rr.uniform(0, 6.28, 12)


def noise(x, y):
    v = 0
    for k in range(6):
        f = 0.0006 * (1.9 ** k)
        v += math.sin(x * f + ph[k]) * math.cos(y * f * 1.3 + ph[k + 6]) / (1.7 ** k)
    return v


me = bpy.data.meshes.new("CLIFF")
bm = bmesh.new()
grid = []
for yv in gy:
    row = []
    for xv in gx:
        d = min(math.hypot(max(p0 - xv, 0, xv - p1), max(q0 - yv, 0, yv - q1)) for (p0, p1, q0, q1) in PLATS)
        n = noise(xv, yv)
        z = -26.0
        if d > 0:
            d = d + 380 * noise(xv * 1.7, yv * 1.7) * min(1.0, d / 400.0)          # ragged edge
            d = max(d, 1.0)
            ridge = 1.0 - abs(math.sin(xv * 0.0011 + 2.0 * n) * math.cos(yv * 0.0009 - n))   # ridged crags
            raw = d * 2.6 + 1100 * ridge * min(1.0, d / 600.0) + 650 * abs(n) * min(1.0, d / 500.0)
            terr = math.floor(raw / 420.0) * 420.0                                  # rock strata: stepped ledges
            fr = (raw / 420.0) % 1.0
            raw = terr + 420.0 * (fr ** 3) * 0.9 + 0.1 * (raw - terr)
            z = -26 - min(2900.0, raw)
            z += 60 * noise(xv * 4.0, yv * 4.0)
        z = max(z, -2900)
        row.append(bm.verts.new((xv, yv, z)))
    grid.append(row)
for r in range(len(gy) - 1):
    for c in range(len(gx) - 1):
        bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))
lay = bm.loops.layers.color.new("Shade")
for fc in bm.faces:
    for lp in fc.loops:
        lp[lay] = (1.0, 0.0, 0.0, 1.0)
bm.to_mesh(me)
me.materials.append(rock)
ob = bpy.data.objects.new("CLIFF", me)
bpy.context.scene.collection.objects.link(ob)
E.PIECES.append(("Showcase", "CLIFF", ob, 1))
S.placed.append(("CLIFF", 0, 0, 0, 0, False))



mar = E.material("MarbleFloorC", [(0.30, (0.55, 0.52, 0.47)), (0.60, (0.78, 0.75, 0.69)), (0.85, (0.92, 0.90, 0.85))], 3.0, 0.32, 0.4, detail=11, wear=0.2)
pav = E.material("PavingC", [(0.30, (0.30, 0.29, 0.27)), (0.60, (0.52, 0.50, 0.46)), (0.85, (0.70, 0.68, 0.62))], 3.0, 0.85, 0.7, detail=10, wear=0.2)
dark = E.material("DungeonFloor", [(0.30, (0.10, 0.10, 0.10)), (0.60, (0.20, 0.19, 0.18)), (0.85, (0.30, 0.29, 0.27))], 3.0, 0.9, 0.8, detail=10, wear=0.5)
S.plane("COURT", [(COURT[0], COURT[1]), (COURT[2], COURT[1]), (COURT[2], COURT[3]), (COURT[0], COURT[3])], SH - 6, pav)
for nm, (x0, y0, x1, y1, ns) in WINGS.items():
    S.plane("FLOOR_" + nm, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], SH - 6, mar)
x0, y0, x1, y1, _ = WINGS["great"]
S.plane("DUNGEON_FLOOR", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 6.0, dark)
def hall(cx, cy, z0, throne=True):
    """Hall bay set (floor, walls, pillars, vault, gallery, stair). Back wall at -y, open at +y."""
    def hh(name, x, y, z=0.0, yaw=0.0):
        S.add(name, x + cx, y + cy, z + z0, yaw)
    for x in (-600, -200, 200, 600):
        for y in (-200, 200):
            hh(I("Floor_Marble_Inlay_400" if (x in (-200, 200) and y == 200) else "Floor_Marble_Slab_400"), x, y, 0)
    for x, k in ((-600, "Wall_Hall_Straight_400x800"), (-200, "Wall_Hall_Window_400x800"), (200, "Wall_Hall_Window_400x800"), (600, "Wall_Hall_Straight_400x800")):
        hh(I(k), x, -440, 0)
    for y, k in ((-200, "Wall_Hall_Window_400x800"), (200, "Wall_Hall_Gallery_400x800")):
        hh(I(k), -840, y, 0, -90)
    for x in (-800, 0, 800):
        for y in (-400, 400):
            hh(I("Pillar_Tree_800"), x, y, 0)
    hh(I("Vault_Bay_800"), -400, 0, 800)      # the right vault bay is left off: the cutaway
    hh(I("Chandelier_Grand"), -400, 0, 1130)
    hh(I("Chandelier_Grand"), 400, 0, 1130)
    if throne: hh(I("Floor_Dais_Steps_800"), 0, -200, 0, 180)
    if throne: hh(I("Throne_Backdrop_Arch_800"), 0, -398)
    if throne: hh(I("Throne_Living_Tree"), 0, -300, 180)
    for x in (-380, 380):
        hh(I("Brazier_Stand_Tall"), x, -120)
    hh(I("Carpet_Runner_400"), 0, 200, 1)
    hh(I("Carpet_Runner_400"), 0, 600, 1)
    for x in (-430, 430):
        hh(I("Table_Banquet_800"), x, 150, 0, 90)
    for y in (-40, 150, 340):
        hh(I("Chair_High"), -330, y, 0, 90)
        hh(I("Chair_High"), 330, y, 0, -90)
    for x in (-600, 600):
        hh(I("Banner_Hall_Long"), x, -396, 800)
    hh(I("Gallery_Floor_Edge_400"), -600, -200, 400, -90)
    hh(I("Gallery_Floor_Edge_400"), -600, 200, 400, -90)
    for y in (-200, 200):
        hh(I("Gallery_Balustrade_400"), -400, y, 400, 90)
    hh(I("Stairs_Grand_Straight_400"), -600, 1204, 0, 180)
    hh(I("Stairs_Spiral_Tree"), 640, 330, 0)


hall(800, 1600, SH, throne=False)          # great hall in the front wing
hall(800, -3260, SH, throne=True)          # throne room in the back wing
# grand chapel in the long west wing: 3 x 6 nave bays, aisle arcades, two altar arches, pews, banners
for y in (-3600, -2800, -2000, -1200, -400, 400):
    for cxn in (-4400, -3600, -2800):
        a(K("Nave_High_800"), cxn, y, SH, 90)
for y in range(-3800, 800, 400):
    for cxn in (-4000, -3200):
        a(K("Arcade_High_400"), cxn, y, SH, 90)
a(K("Grand_Arch_800"), -3600, -3950, SH, 90)
a(K("Grand_Arch_800"), -3600, 750, SH, 270)
for k in range(8):
    for sx in (-3950, -3250):
        a(I("Table_Banquet_800"), sx, -3000 + 400 * k, SH, 0)
for y in (-3400, -400):
    a(X("Banner_Tall"), -2600, y, SH)
# dungeon cells under the great hall
for x in (-800, 800, 2400):
    for y in (1100, 1500, 1900, 2300, 2700):
        a(X("Wall_Straight_400x800"), x, y, 0, 90)
for x in (-400, 1200, 2800):
    a(X("Brazier_Marble"), x, 2950, 0)
a(I("Stairs_Spiral_Tree"), -1300, 1300, 0)
# the courtyard
a(X("Fountain_Marble_Tree"), 0, -400, SH)
for x, y in ((-1700, -1100), (1700, -1100), (-1700, 400), (1700, 400)):
    a(X("Banner_Tall"), x, y, SH)
for x in range(-2000, 2400, 800):
    a(K("Lamp_Post"), x, -400, SH)
a(X("Stairs_Grand_Outer_800"), 1750, -400, SH, 270)
a(X("Stairs_Grand_Outer_800"), -1750, -400, SH, 90)
for x in (-2000, -1200, -400, 400, 1200):
    a(X("Palace_Arcade_Bay_800"), x, 330, SH)
for x in (-2000, 2000):
    a(X("Palace_Buttress_Flying"), x, -1330, SH, 180)


def main():
    pl = S.resolve()
    os.makedirs(OUT, exist_ok=True)
    S.write_layout(os.path.join(OUT, "elf_castle_cutaway_layout.json" if CUT else "elf_castle_hero_layout.json"),
                   "Elf castle: one joined building round a courtyard. Pieces are the exported castle/kit FBX, one actor per entry (CLIFF is the rock height field).")
    if MODE == "layout":
        return
    big = MODE in ("hero", "cutaway", "cutawayb")
    res, smp = ((2600, 1500), 48) if big else ((1500, 860), 16)
    lights = (((800, 1600, SH + 700), 900000), ((800, -3200, SH + 700), 900000), ((-3600, -1600, SH + 900), 900000), ((800, 1800, 500), 400000),
              ((0, -400, SH + 1500), 600000), ((-500, 1600, SH + 500), 500000), ((2000, -3200, SH + 500), 500000))
    cam = (12500, 15500, 9000) if CUT else (-4000, 24000, 9500)
    tgt = (-300, -300, 2800) if CUT else (0, -400, 2800)
    if MODE == "cutaway":
        cam, tgt = (6500, 9500, 5200), (800, 1800, 2200)
    if MODE == "cutawayb":
        cam, tgt = (4500, 4500, 9000), (-1000, -2200, 1800)
    C.render_scene(os.path.join(OUT, {"cutawayb": "elf_castle_cutaway_b.png"}.get(MODE, "elf_castle_cutaway.png" if CUT else "elf_castle_hero.png")), pl, cam, tgt, lens=(30 if MODE == "cutaway" else 28) if CUT else 28, res=res, samples=smp,
                   lights=lights if CUT else (), sun=(2.8, (-55, 12, -30)), sky=(0.42, 0.5, 0.7, 0.8), gsize=80000, gz=-2700)


main()
