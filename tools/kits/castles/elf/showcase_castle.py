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




# ================= the castle =================
OX, OY, IX, IY = 4800, 3600, 2400, 1200     # outer half-sizes and courtyard half-sizes (800 modules)
SH = 1200                                   # storey height; z 0..1200 is the undercroft (dungeon), storeys 1..3 above


def ns_at(x, y):
    """storeys (undercroft included) of the wing at a point: back/throne wing and west/chapel wing tall, front and east lower."""
    if y < -IY:
        return 4
    if y > IY:
        return 3
    return 4 if x < 0 else 3


def pw(i, x, y, z, yaw):
    a(X("Palace_Wall_GreatWindow_800x1200" if i % 2 == 0 else "Palace_Wall_Straight_800x1200"), x, y, z, yaw)


def front_cut(x):
    return CUT and abs(x - 400) <= 4000          # the front (+y) outer wall is cut away between the corner bays


# outer ring: s = 0 undercroft .. 3
for s in range(4):
    z = SH * s
    for k in range(12):                                   # front, +y, faces +y, travels -x
        x = OX - 800 * k
        if front_cut(x) or s >= ns_at(x - 400, OY):
            continue
        if s == 0 and k in (5, 6):
            continue
        pw(k + s, x, OY, z, 180)
    for k in range(12):                                   # back, -y
        if s < ns_at(0, -OY):
            pw(k + s, -OX + 800 * k, -OY, z, 0)
    for k in range(9):                                    # east, +x, travels +y
        if s < ns_at(OX - 1, -OY + 800 * k + 400):
            pw(k + s, OX, -OY + 800 * k, z, 90)
    for k in range(9):                                    # west, -x, travels -y
        if s < ns_at(-OX + 1, OY - 800 * k - 400):
            pw(k + s, -OX, OY - 800 * k, z, 270)
# courtyard faces: storeys 1..3
for s in range(1, 4):
    z = SH * s
    for k in range(6):
        x0 = -IX + 800 * k
        if s < ns_at(x0 + 400, OY):
            pw(k + s, x0, IY, z, 0)                               # front wing, faces -y
        x1 = IX - 800 * k
        if not (CUT and s < 3 and abs(x1 - 400) <= 1200) and s < 4:
            pw(k + s, x1, -IY, z, 180)                            # back wing, faces +y (cut: throne room)
    for k in range(3):
        if not (CUT and s < 3):
            pw(k + s, -IX, -IY + 800 * k, z, 90)                  # west wing, faces +x (cut: chapel)
        if s < 3:
            pw(k + s, IX, IY - 800 * k, z, 270)                       # east wing, faces -x
# the gate in the undercroft front, with a solid wall each side of it
a(X("Wall_Straight_400x800"), 800, OY, 0, 180)
a(X("Wall_Straight_400x800"), -400, OY, 0, 180)
if not CUT:
    a(X("Gate_Arch_800x800"), 0, OY, 0, 180)
    a(X("Gate_Walk_800x400"), 0, OY, 800, 180)

# roofline: Grove web roof over the four wings (cut over front, back and west wings), a lattice spire on every second bay
TOP = SH * 4
for ix in range(-12, 12):
    for iy in range(-9, 9):
        cx, cy = 200 + 400 * ix, 200 + 400 * iy
        if abs(cx) < IX and abs(cy) < IY:
            continue
        if CUT and (cy > IY or cy < -IY or cx < -IX):
            continue
        a("SM_Elf_Grove_Roof_Web_400", cx, cy, SH * ns_at(cx, cy))
for sx in range(-5, 6):
    for sy in (-4, 3):
        if not CUT or sx > 2:
            px_, py_ = 400 + 800 * sx, 400 + 800 * sy
            a("SM_Elf_Grove_Spire_Web_400", px_, py_, SH * ns_at(px_, py_) + 200)
for sy in range(-1, 1):
    a("SM_Elf_Grove_Spire_Web_400", 4400, 400 + 800 * sy, SH * 3 + 200)
    if not CUT:
        a("SM_Elf_Grove_Spire_Web_400", -4400, 400 + 800 * sy, SH * 4 + 200)


def hex_tower(x, y, levels):
    a(X("Tower_Hex_Door"), x, y, 0)
    for k in range(1, levels):
        a(X("Tower_Hex_Mid"), x, y, 400 * k)
    a(X("Tower_Hex_Top"), x, y, 400 * levels)
    S.web_roof(x, y, 400 * levels + 380, 0, 800, 800)


for (x, y) in ((-OX, -OY), (OX, -OY), (OX, OY), (-OX, OY)):
    if CUT and y > 0 and x < 0:
        continue
    hex_tower(x, y, {(-OX, -OY): 18, (OX, -OY): 15, (OX, OY): 13, (-OX, OY): 16}[(x, y)])
for (x, y, lv) in ((-IX, -OY, 14), (IX, -OY, 13), (OX, 0, 12), (-OX, 0, 16), (IX, OY, 11), (-IX, OY, 12), (0, -OY, 17)):
    if CUT and y > 0 and x < 0:
        continue
    hex_tower(x, y, lv)

# ---- the rock base
rock = E.material("RockC", [(0.2, (0.10, 0.09, 0.085)), (0.5, (0.20, 0.18, 0.16)), (0.9, (0.34, 0.31, 0.27))], 1.2, 0.95, 2.2, detail=12, wear=0.6)
PX0, PX1, PY0, PY1 = -6900, 6900, -5700, 5700
STEP = 150
gx = np.arange(-12000, 12000 + STEP, STEP)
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
        dx = max(PX0 - xv, 0, xv - PX1)
        dy = max(PY0 - yv, 0, yv - PY1)
        d = math.hypot(dx, dy)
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



# ---- floors, courtyard, furniture, rooms
mar = E.material("MarbleFloorC", [(0.30, (0.55, 0.52, 0.47)), (0.60, (0.78, 0.75, 0.69)), (0.85, (0.92, 0.90, 0.85))], 3.0, 0.32, 0.4, detail=11, wear=0.2)
pav = E.material("PavingC", [(0.30, (0.30, 0.29, 0.27)), (0.60, (0.52, 0.50, 0.46)), (0.85, (0.70, 0.68, 0.62))], 3.0, 0.85, 0.7, detail=10, wear=0.2)
dark = E.material("DungeonFloor", [(0.30, (0.10, 0.10, 0.10)), (0.60, (0.20, 0.19, 0.18)), (0.85, (0.30, 0.29, 0.27))], 3.0, 0.9, 0.8, detail=10, wear=0.5)
S.plane("COURT", [(-IX, -IY), (IX, -IY), (IX, IY), (-IX, IY)], SH - 6, pav)
S.plane("FLOOR_FRONT_1", [(-OX, IY), (OX, IY), (OX, OY), (-OX, OY)], SH - 6, mar)
S.plane("FLOOR_BACK_1", [(-OX, -OY), (OX, -OY), (OX, -IY), (-OX, -IY)], SH - 6, mar)
S.plane("FLOOR_WEST_1", [(-OX, -IY), (-IX, -IY), (-IX, IY), (-OX, IY)], SH - 6, mar)
S.plane("FLOOR_EAST_1", [(IX, -IY), (OX, -IY), (OX, IY), (IX, IY)], SH - 6, mar)
S.plane("DUNGEON_FLOOR", [(-OX, IY), (OX, IY), (OX, OY), (-OX, OY)], 6.0, dark)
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


hall(0, 2000, SH, throne=False)          # great hall in the front wing
hall(0, -2860, SH, throne=True)          # throne room in the back wing
# chapel in the west wing: nave along y, altar arch at the north end, pews, banners
for y in (-800, 0, 800):
    for cxn in (-4400, -3600, -2800):
        a(K("Nave_High_800"), cxn, y, SH, 90)
for y in (-1000, -600, -200, 200, 600, 1000):
    for cxn in (-4000, -3200):
        a(K("Arcade_High_400"), cxn, y, SH, 90)
a(K("Grand_Arch_800"), -3600, -1250, SH, 90)
a(K("Grand_Arch_800"), -3600, 1250, SH, 270)
for k in range(4):
    for sx in (-3250, -3950):
        a(I("Bench_Long") if False else I("Table_Banquet_800"), sx, -600 + 400 * k, SH, 0)
for y in (-900, 900):
    a(X("Banner_Tall"), -3000, y, SH)
# dungeon cells in the front undercroft: partitions, braziers, a stair down from the great hall (spiral in the corner)
for x in (-3200, -1600, 0, 1600, 3200):
    for y in (1700, 2100, 2500, 2900):
        a(X("Wall_Straight_400x800"), x, y, 0, 90)
for x in (-2400, -800, 800, 2400, 4000):
    a(X("Brazier_Marble"), x, 3200, 0)
a(I("Stairs_Spiral_Tree"), -4100, 2300, 0)
# the courtyard
a(X("Fountain_Marble_Tree"), 0, 0, SH)
for x, y in ((-1700, -700), (1700, -700), (-1700, 700), (1700, 700)):
    a(X("Banner_Tall"), x, y, SH)
for x in range(-2000, 2400, 800):
    a(K("Lamp_Post"), x, 0, SH)
a(X("Stairs_Grand_Outer_800"), 1750, 0, SH, 270)
a(X("Stairs_Grand_Outer_800"), -1750, 0, SH, 90)
for x in (-1600, -800, 800, 1600):
    a(K("Arcade_High_400"), x, IY - 220, SH)


def main():
    pl = S.resolve()
    os.makedirs(OUT, exist_ok=True)
    S.write_layout(os.path.join(OUT, "elf_castle_cutaway_layout.json" if CUT else "elf_castle_hero_layout.json"),
                   "Elf castle: one joined building round a courtyard. Pieces are the exported castle/kit FBX, one actor per entry (CLIFF is the rock height field).")
    if MODE == "layout":
        return
    big = MODE in ("hero", "cutaway", "cutawayb")
    res, smp = ((2600, 1500), 48) if big else ((1500, 860), 16)
    lights = (((0, 2000, SH + 700), 900000), ((0, -2800, SH + 700), 900000), ((-3600, 0, SH + 900), 700000), ((0, 2200, 500), 400000),
              ((0, 0, SH + 1500), 600000), ((-1500, 2000, SH + 500), 500000), ((1500, -2800, SH + 500), 500000))
    cam = (12500, 15500, 9000) if CUT else (-15500, 18000, 6800)
    tgt = (-300, 300, 2800) if CUT else (0, 0, 3000)
    if MODE == "cutaway":
        cam, tgt = (5500, 10000, 5200), (0, 1800, 2200)
    if MODE == "cutawayb":
        cam, tgt = (3500, 7500, 9500), (-1500, -800, 1800)
    C.render_scene(os.path.join(OUT, {"cutawayb": "elf_castle_cutaway_b.png"}.get(MODE, "elf_castle_cutaway.png" if CUT else "elf_castle_hero.png")), pl, cam, tgt, lens=(30 if MODE == "cutaway" else 28) if CUT else 28, res=res, samples=smp,
                   lights=lights if CUT else (), sun=(2.8, (-55, 12, -30)), sky=(0.42, 0.5, 0.7, 0.8), gsize=80000, gz=-2700)


main()
