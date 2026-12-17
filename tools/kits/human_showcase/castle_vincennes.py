"""Human castle model after the Chateau de Vincennes (Paris), at about half scale on the 3 m grid.
Real plan (Wikipedia): rectangular enceinte 330 x 175 m with six towers and three gate towers (once 42 m), a deep stone-lined
moat; a walled enclosure (~50 m square, 11.5 m high, a turret at each corner) round a 50 m square keep (16.5 m a side,
corner towers the full height) on the west side; the Sainte-Chapelle in the ward; the two Le Vau pavilions at the south end.
Here: enceinte 78 x 144 m, keep enclosure 36 m square, keep 12.8 m square of five 6 m storeys from the castle INTERIOR kit,
shown as a cutaway (its south wall and the enclosure's south wall are left out of the render, flagged "cutaway" in the layout).
  python castle_vincennes.py <out dir> [quick]"""
import os, sys, json, math, random
ARGV = list(sys.argv); OUT_DIR = ARGV[1]; QUICK = "quick" in ARGV
_here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_here, "..", "interiors", "castle"))
import bpy
from castle_interior import build_all
import render as RI
iobjs, _ = build_all(report=False)                 # castle interior kit (resets the scene first)
for _, ob in iobjs.values():
    ob.hide_render = True
os.environ["SHOWCASE_DIR"] = _here; os.environ["KEEP_SCENE"] = "1"
exec(open(os.path.join(_here, "build_kits.py")).read())   # human house / castle / city kits
_t = open(os.path.join(_here, "human_town.py")).read()
exec(_t[_t.index("from mathutils import"):_t.index("if MODE ==")].replace("os.makedirs(OUT_DIR, exist_ok=True)", ""))
os.makedirs(OUT_DIR, exist_ok=True)
R = random.Random(5)


def I(name, x, y, z=0.0, rot=0.0, cut=False):
    """Castle-interior-kit piece."""
    rz = (rot + 180) % 360 - 180
    LAYOUT.append({"piece": "SM_CastleI_" + name, "location_m": [x, y, z], "rotation_z_deg": rz, "mirror_x": False, "cutaway": cut,
                   "unreal_loc_cm": [round(x * 100, 1), round(-y * 100, 1), round(z * 100, 1)], "unreal_yaw": -rz})
    if not cut:
        return RI.put(iobjs, "SM_CastleI_" + name, x, y, z, rot)


G = Frame(0, 0, 0)
CUT = set()          # HK placements to flag as cutaway: we simply skip them and log
def Gcut(name, x, y, z=0, turn=0):
    rz = (turn + 180) % 360 - 180
    LAYOUT.append({"piece": ALL[name].name, "location_m": [x, y, z], "rotation_z_deg": rz, "mirror_x": False, "cutaway": True,
                   "unreal_loc_cm": [round(x * 100, 1), round(-y * 100, 1), round(z * 100, 1)], "unreal_yaw": -rz})

# ------------------------------------------------------------------ ground, moat
def slab(x0, y0, x1, y1, z0, z1, name, dark, light, scale):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bm.transform(Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1)))
    ob = piece_object(name, bm, "Stone")
    ob.data.materials[0] = material(name, dark, light, scale)
    return ob
GR = ((0.04, 0.07, 0.025), (0.12, 0.17, 0.06), 1.8)
WARD = ((0.07, 0.06, 0.045), (0.2, 0.17, 0.12), 2.0)
M = 10                                   # moat width
slab(-2, -2, 80, 146, -4.0, -0.01, "Ward", *WARD)                       # the ward, its edge is the moat's stone inner face
for (a, b, c, d) in ((-150, -150, 230, -2 - M), (-150, 146 + M, 230, 300), (-150, -2 - M, -2 - M, 146 + M), (80 + M, -2 - M, 230, 146 + M)):
    slab(a, b, c, d, -4.0, -0.01, "Field", *GR)
water = slab(-2 - M, -2 - M, 80 + M, 146 + M, -4.2, -2.6, "Moat", (0.02, 0.035, 0.04), (0.05, 0.08, 0.08), 3.0)
wb = water.data.materials[0].node_tree.nodes["Principled BSDF"]; wb.inputs["Roughness"].default_value = 0.08
slab(-1.9 - M, -1.9 - M, 79.9 + M, 145.9 + M, -4.0, -2.65, "MoatWall", (0.12, 0.11, 0.1), (0.3, 0.28, 0.24), 3.0)  # stone lining seen above water
# the inner ward around the keep enclosure is paved
slab(6, 81, 42, 117, -0.2, 0.0, "Court", (0.09, 0.085, 0.075), (0.27, 0.25, 0.21), 4.0)

# ------------------------------------------------------------------ helpers from the castle kit
def curtain(x, y, turn, upper, high=False, cut=False):
    if cut:
        for n, z in (("C_Wall_Base", 0), (upper, 3), ("C_Parapet", 6)): Gcut(n, x, y, z, turn)
        return
    G.put("C_Wall_Base", x, y, 0, turn); G.put(upper, x, y, 3, turn)
    if high:
        G.put("C_Wall", x, y, 6, turn); G.put("C_Parapet", x, y, 9, turn)
    else:
        G.put("C_Parapet", x, y, 6, turn)
def great_tower(x, y, z0=0, n=5, roof=True):
    seq = ["Base", "Slit", "Window", "Slit", "Window", "Slit", "Window", "Slit"]
    for k in range(n):
        G.put("C_Tower_Great_" + (seq[k] if z0 == 0 else ("Slit", "Window")[k % 2]), x, y, z0 + 3 * k)
    G.put("C_Keep_Top", x, y, z0 + 3 * n)
    if roof: G.put("C_Keep_Roof", x, y, z0 + 3 * n + 0.2)
def sq_tower(x, y, n=4, roof=True):
    seq = ["Base", "Slit", "Window", "Slit", "Window", "Slit"]
    for k in range(n - 1):
        G.put("C_Tower_Square_" + seq[k], x, y, 3 * k)
    G.put("C_Tower_Square_Top", x, y, 3 * (n - 1))
    if roof: G.put("C_Tower_Square_Roof", x, y, 3 * (n - 1) + 0.2)
def run(x0, y0, x1, y1, outside, skip=(), high=False, cut=False):
    turn = {"S": 0, "E": 90, "N": 180, "W": -90}[outside]
    L = int(round(abs(x1 - x0) + abs(y1 - y0))); dx, dy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
    for k in range(L // 3):
        a = (x0 + dx * 3 * k, y0 + dy * 3 * k); b = (x0 + dx * 3 * (k + 1), y0 + dy * 3 * (k + 1))
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if any(abs(mid[0] - s[0]) <= s[2] and abs(mid[1] - s[1]) <= s[2] for s in skip):
            continue
        piv = {"S": min(a, b), "E": min(a, b, key=lambda p: p[1]), "N": max(a, b), "W": max(a, b, key=lambda p: p[1])}[outside]
        curtain(piv[0], piv[1], turn, "C_Wall_Slit" if k % 3 == 1 else "C_Wall", high, cut)
def gate_tower(x, y, outside, storeys=6):
    """Twin square towers either side of the gate passage, a great tower riding over them (the gate towers of Vincennes)."""
    turn = {"S": 0, "E": 90, "N": 180, "W": -90}[outside]
    f = G.sub(x, y, turn)
    f.put("C_Gatehouse", -3, 0, 0)
    f.put("C_Portcullis", 0, -0.35, 2.4)
    for sx in (-6, 6):
        for k, n in enumerate(("Base", "Slit")):
            f.put("C_Tower_Square_" + n, sx, 0, 3 * k)
    for k in range(storeys):
        f.put("C_Tower_Great_" + ("Slit", "Window")[k % 2], 0, 0, 6 + 3 * k)
    f.put("C_Keep_Top", 0, 0, 6 + 3 * storeys); f.put("C_Keep_Roof", 0, 0, 6.2 + 3 * storeys)
    for k in range(4):              # timber bridge over the moat
        for sx in (-1.5, 1.5):
            f.put("Floor", sx - 1.5, -3.0 * (k + 1) - 0.9, 0.0)

# ------------------------------------------------------------------ the enceinte: 78 x 144, gates N, S and W, six great towers
GW = 9.1     # half span kept clear for a gate tower
run(0, 0, 78, 0, "S", skip=[(39, 0, GW)])
run(0, 144, 78, 144, "N", skip=[(39, 144, GW)])
run(0, 0, 0, 144, "W", skip=[(0, 36, GW)])
run(78, 0, 78, 144, "E")
for (x, y) in ((0, 0), (78, 0), (0, 144), (78, 144), (0, 87), (78, 72)):
    great_tower(x, y, n=6)
gate_tower(39, 144, "N", 8)       # Tour du Village, the tallest
gate_tower(39, 0, "S", 6)         # Tour du Bois
gate_tower(0, 36, "W", 5)

# ------------------------------------------------------------------ keep enclosure 36 x 36 (x 6..42, y 81..117), 9 m walls, corner turrets
run(6, 81, 42, 81, "S", high=True, cut=True)
run(6, 117, 42, 117, "N", high=True)
run(6, 81, 6, 117, "W", high=True)
run(42, 81, 42, 117, "E", high=True, skip=[(42, 99, 3.1)])
for (x, y) in ((6, 81), (42, 81), (6, 117), (42, 117)):
    for z in (0, 3, 6):
        G.put("C_Corner_Pier", x, y, z)
    G.put("C_Bartizan", x, y, 9)
ef = G.sub(42, 99, 90)               # the chatelet: a small twin-towered gate facing the ward
ef.put("C_Gatehouse", -3, 0, 0)
for sx in (-5, 5):
    sq = ef.sub(sx, 0)
    for k, n in enumerate(("Base", "Slit", "Window")): sq.put("C_Tower_Square_" + n, 0, 0, 3 * k)
    sq.put("C_Tower_Square_Top", 0, 0, 9); sq.put("C_Tower_Square_Roof", 0, 0, 9.2)

# ------------------------------------------------------------------ the keep: 12 m inside (3 x 3 cells), five 6 m storeys, interior kit
KX, KY = (20.0, 24.0, 28.0), (95.0, 99.0, 103.0)
X0, X1, Y0, Y1 = 18.0, 30.0, 93.0, 105.0
ROOMS = ["store", "hall", "chamber", "council", "chapel"]
for s, room in enumerate(ROOMS):
    z = 6.0 * s
    for x in KX:
        for y in KY:
            I("Floor_Marble_Checker_4x4" if room in ("hall", "chapel") else "Floor_Flagstone_4x4", x, y, z)
            I("Ceiling_Vault_Groin_Pointed_4x4", x, y, z + 3.2)
    for i, y in enumerate(KY):
        I("Wall_Hall_Window_Tracery_6m" if (s and i == 1) else "Wall_Hall_Plain_6m", X0 - 0.4, y, z, -90)
        I("Wall_Hall_Window_Tracery_6m" if (s and i == 1) else "Wall_Hall_Plain_6m", X1 + 0.4, y, z, 90)
    for i, x in enumerate(KX):
        I("Wall_Hall_Fireplace_6m" if (i == 0 and room in ("hall", "chamber")) else ("Wall_Hall_GreatDoor_6m" if s == 0 and i == 1 else "Wall_Hall_Plain_6m"), x, Y1 + 0.4, z, 180)
        I("Wall_Hall_Plain_6m", x, Y0 - 0.4, z, 0, cut=True)
    for (cx, cy) in ((X0, Y0), (X1, Y0), (X0, Y1), (X1, Y1)):
        I("WallShaft_Triple_6m", cx + (0.4 if cx == X0 else -0.4), cy, z, -90 if cx == X0 else 90)
    I("Column_Clustered_6m", 24.0, 99.0, z) if room in ("hall", "council") else None
    I("Chandelier_Iron_Ring", 24.0, 99.0 if room not in ("hall", "council") else 101.5, z + 5.0)
I("Floor_Flagstone_4x4", 20, 95, 30.0) if False else None
for x in KX:
    for y in KY:
        I("Floor_Flagstone_4x4", x, y, 30.0)                              # roof deck
# corner towers of the keep, the full height (square, per the kit rule)
for (cx, cy) in ((X0 - 3.3, Y0 - 3.3), (X1 + 3.3, Y0 - 3.3), (X0 - 3.3, Y1 + 3.3), (X1 + 3.3, Y1 + 3.3)):
    for k in range(10):
        G.put("C_Tower_Square_" + ("Base" if k == 0 else ("Slit", "Window")[k % 2]), cx, cy, 3 * k)
    G.put("C_Tower_Square_Top", cx, cy, 30); G.put("C_Tower_Square_Roof", cx, cy, 30.2)
# battlements round the keep top
for side in range(4):
    for k in range(4):
        if side == 0: G.put("C_Parapet", X0 + 0.4 + 3 * k, Y0 - 0.4, 30.0)
        if side == 1: G.put("C_Parapet", X1 - 0.4 - 3 * k, Y1 + 0.4, 30.0, 180)
        if side == 2: G.put("C_Parapet", X0 - 0.4, Y1 - 0.4 - 3 * k, 30.0, -90)
        if side == 3: G.put("C_Parapet", X1 + 0.4, Y0 + 0.4 + 3 * k, 30.0, 90)
# furnishing, storey by storey
z = 0      # stores and kitchen
I("Kitchen_Hearth_Spit_3m", 20.0, 104.95, z, 180); I("Cauldron_Hanging_Iron", 20.0, 104.0, z)
for (x, y) in ((28.6, 103.8), (29.2, 102.9), (28.4, 102.2), (27.6, 103.9)): I("Barrel_Oak_Hooped", x, y, z)
I("Sacks_Grain_Pile", 29.0, 96.5, z); I("Kitchen_Table_Butcher", 22.5, 99.5, z); I("Kitchen_Shelf_Pots", 18.05, 99.0, z, -90)
z = 6      # great hall of the king
I("Dais_Steps_6m", 24.0, 102.6, z); I("Throne_Carved_Oak", 24.0, 104.3, z + 0.6, 180)
I("Banner_Heraldic_Long", 22.0, 104.98, z + 2.2, 180); I("Banner_Heraldic_Long", 26.0, 104.98, z + 2.2, 180)
for x in (20.8, 27.2):
    I("Table_High_Carved_3m6", x, 98.0, z, 90); I("Table_Setting_Feast", x, 98.0, z + 0.83, 90)
    I("Bench_Long_Oak_3m6", x - 0.85, 98.0, z, 90); I("Bench_Long_Oak_3m6", x + 0.85, 98.0, z, 90)
I("Rug_Long_Woven_1x3", 24.0, 97.0, z + 0.01, 90); I("Brazier_Iron_Standing", 21.5, 102.0, z); I("Brazier_Iron_Standing", 26.5, 102.0, z)
z = 12     # king's chamber
I("Bed_FourPoster", 27.6, 103.6, z, 180); I("Chest_IronBound", 27.6, 101.7, z, 180)
I("Tapestry_Wall_2x3", 25.0, 104.98, z + 0.9, 180); I("Table_Round_1m4", 21.0, 97.5, z)
I("Chair_Armed_Oak", 20.2, 97.5, z, -90); I("Chair_Armed_Oak", 21.8, 97.5, z, 90); I("Rug_Long_Woven_1x3", 24.0, 99.0, z + 0.01)
I("Candelabra_Standing_Iron", 29.2, 96.0, z)
z = 18     # council chamber and library
I("Library_Bookcase_Wall_4m", 24.0, 104.98, z, 180); I("Library_Bookcase_Wall_4m", 28.0, 104.98, z, 180)
I("Table_High_Carved_3m6", 24.0, 96.6, z); I("Library_Globe_Stand", 20.0, 96.0, z); I("Library_Desk_Scholar", 28.0, 99.0, z, 90)
for x in (22.8, 24.0, 25.2): I("Chair_Armed_Oak", x, 95.9, z)
I("Library_Scroll_Rack", 18.4, 102.0, z, -90)
z = 24     # oratory
I("Chapel_Altar_Stone", 24.0, 104.3, z, 180); I("Wall_Niche_Saint", 20.0, 104.6, z, 180) if False else None
for y in (99.6, 101.2): I("Chapel_Pew_Oak_2m", 22.6, y, z, 180); I("Chapel_Pew_Oak_2m", 25.4, y, z, 180)
I("Candelabra_Standing_Iron", 22.4, 104.0, z); I("Candelabra_Standing_Iron", 25.6, 104.0, z)

# ------------------------------------------------------------------ Sainte-Chapelle: x 48..72, y 104..112, 6 m walls, rib vault, cutaway south side
CX = (50, 54, 58, 62, 66, 70)
for i, x in enumerate(CX):
    I("Floor_Marble_Checker_4x4", x, 106, 0); I("Floor_Marble_Checker_4x4", x, 110, 0)
    I("Wall_Hall_Window_Tracery_6m", x, 112.4, 0, 180)
    I("Wall_Hall_Window_Tracery_6m", x, 103.6, 0, 0, cut=True)
    I("Ceiling_Vault_Groin_Pointed_4x4", x, 106, 6.0); I("Ceiling_Vault_Groin_Pointed_4x4", x, 110, 6.0)
    I("WallShaft_Triple_6m", x - 2, 112.0, 0, 180)
for y in (106, 110):
    I("Wall_Hall_GreatDoor_6m" if y == 106 else "Wall_Hall_Window_Tracery_6m", 47.6, y, 0, -90)
    I("Wall_Hall_Window_Tracery_6m", 72.4, y, 0, 90)
I("Chapel_Altar_Stone", 71.3, 108, 0, 90); I("Chapel_Pulpit_Stone", 67.5, 111.0, 0)
for x in (55.0, 58.0, 61.0, 64.0):
    I("Chapel_Pew_Oak_2m", x, 106.8, 0, 90); I("Chapel_Pew_Oak_2m", x, 109.4, 0, 90)
I("Chapel_Tomb_Effigy", 51.0, 110.6, 0); I("Chapel_Font_Baptismal", 50.0, 106.2, 0)

# ------------------------------------------------------------------ the two pavilions at the south end (King's and Queen's), facing each other
for f in (G.sub(6, 15, -90 + 180), G.sub(72, 51, -90)):
    pass
for k in range(4):
    house(G.sub(15, 9 + 9 * k + 9, 90 + 180), W=9, D=6, floors=3, ridge="x", ground="stone", door=1, dormers=True, r=R) if False else None
# King's pavilion along the west side (front faces east), Queen's along the east side (front faces west)
y = 9
while y < 45:
    house(G.sub(12, y, 90), W=9, D=6, floors=3, ridge="x", ground="stone", door=1, dormers=True, r=R)
    house(G.sub(66, y + 9, -90), W=9, D=6, floors=3, ridge="x", ground="stone", door=1, dormers=True, r=R)
    y += 9
# a few ward buildings: stables and lodgings along the north-east wall
for k, x in enumerate((48, 57, 66)):
    house(G.sub(x, 138, 180), W=9 if k != 2 else 6, D=6, floors=2, ridge="x", ground="timber", door=1, r=R)
for k in range(3):
    G.put("Lantern_Post", 39 + (-4 if k % 2 else 4), 30 + 30 * k, 0, 0)

# ------------------------------------------------------------------ render
glow = MATS["Glass"].node_tree.nodes["Principled BSDF"]
glow.inputs["Emission Color"].default_value = (1.0, 0.55, 0.18, 1); glow.inputs["Emission Strength"].default_value = 2.2
scene.world = bpy.data.worlds.new("w"); scene.world.use_nodes = True
bg = scene.world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.42, 0.52, 0.72, 1); bg.inputs[1].default_value = 0.9
sun = bpy.data.lights.new("sun", 'SUN'); sun.energy, sun.color, sun.angle = 3.4, (1.0, 0.86, 0.68), 0.02
so = bpy.data.objects.new("sun", sun); so.rotation_euler = (math.radians(50), 0, math.radians(30)); scene.collection.objects.link(so)
for s in range(5):
    for (x, y) in ((21, 98), (27, 98), (24, 103)):
        L = bpy.data.lights.new("p", 'POINT'); L.energy, L.color, L.shadow_soft_size = 900, (1.0, 0.6, 0.3), 0.4
        o = bpy.data.objects.new("p", L); o.location = (x, y, 6 * s + 3.0); scene.collection.objects.link(o)
for x in (52, 60, 68):
    L = bpy.data.lights.new("p", 'POINT'); L.energy, L.color = 1200, (1.0, 0.6, 0.3)
    o = bpy.data.objects.new("p", L); o.location = (x, 108, 4.0); scene.collection.objects.link(o)
cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); scene.collection.objects.link(co); scene.camera = co
scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'
scene.cycles.samples = 16 if QUICK else 32; scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'
SHOTS = [("hero", (128, -58, 92), (39, 76, 4), 31),
         ("keep_cutaway", (38, 40, 26), (24, 99, 14), 30),
         ("plan", (39, 72, 330), (39, 72.1, 0), 36)]
for name, eye, target, lens in SHOTS:
    co.location, cam.lens = eye, lens
    co.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x, scene.render.resolution_y = ((900, 600) if QUICK else (1800, 1200)) if name != "plan" else ((500, 900) if QUICK else (800, 1440))
    scene.render.filepath = os.path.join(OUT_DIR, "vincennes_" + name + ".png")
    bpy.ops.render.render(write_still=True)
json.dump({"note": "Human castle model after the Chateau de Vincennes. location_m: Blender metres, Z up. unreal_loc_cm: X=x*100, Y=-y*100; unreal_yaw=-rotation. SM_HK_* = human castle/house kit, SM_CastleI_* = castle interior kit. cutaway pieces were left out of the render; place them to close the keep, its enclosure and the chapel.",
           "pieces": LAYOUT}, open(os.path.join(OUT_DIR, "vincennes_layout.json"), "w"), indent=1)
print("LAYOUT", len(LAYOUT), "cut", sum(1 for p in LAYOUT if p.get("cutaway")))
