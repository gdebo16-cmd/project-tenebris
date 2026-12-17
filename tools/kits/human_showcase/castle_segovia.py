"""The human CASTLE model: one massive joined building after the Alcazar of Segovia (plan read from OpenStreetMap z18:
a ship-shaped castle on a cliff, prow to the north-west, the square keep and a moat at the broad front, palace ranges round
an enclosed courtyard, the royal palace narrowing toward the prow, slender towers with slate spires).
Built from the castle INTERIOR kit (walls, halls, vaults, floors, stairs, towers, furniture) with the human castle/house kit
for roofs, tower crowns, quoins, gate and bridge. Ship axis +X: prow at x -6, front at x 64, 32 m wide.
Rooms: gate passage and guardroom, THRONE ROOM above them; GREAT HALL (9 m, hammerbeam roof); CHAPEL (rib vaults);
kitchen, chambers and solar; GRAND STAIR HALL with galleries; royal palace with DUNGEON, library and bedchamber; the keep
and prow tower with spiral stairs; the enclosed COURTYARD.
Renders the complete castle, then a cutaway (south walls and two roofs hidden, flagged "cutaway" in the layout).
  python castle_segovia.py <out dir> [quick]"""
import os, sys, json, math, random
ARGV = list(sys.argv); OUT_DIR = ARGV[1]; QUICK = "quick" in ARGV
_here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_here, "..", "interiors", "castle"))
import bpy
from castle_interior import build_all
import render as RI
iobjs, _ = build_all(report=False)
for _, ob in iobjs.values():
    ob.hide_render = True
os.environ["SHOWCASE_DIR"] = _here; os.environ["KEEP_SCENE"] = "1"
exec(open(os.path.join(_here, "build_kits.py")).read())
_t = open(os.path.join(_here, "human_town.py")).read()
exec(_t[_t.index("from mathutils import"):_t.index("if MODE ==")].replace("os.makedirs(OUT_DIR, exist_ok=True)", ""))
os.makedirs(OUT_DIR, exist_ok=True)
from mathutils import noise as mnoise
G = Frame(0, 0, 0)
CUT = []


def I(name, x, y, z=0.0, rot=0.0, cut=False):
    """Castle-interior-kit piece; cut=True: hidden in the cutaway render."""
    rz = (rot + 180) % 360 - 180
    o = RI.put(iobjs, "SM_CastleI_" + name, x, y, z, rot)
    LAYOUT.append({"piece": "SM_CastleI_" + name, "location_m": [round(x, 3), round(y, 3), round(z, 3)], "rotation_z_deg": rz,
                   "mirror_x": False, "scale": [1, 1, 1], "cutaway": cut,
                   "unreal_loc_cm": [round(x * 100, 1), round(-y * 100, 1), round(z * 100, 1)], "unreal_yaw": -rz})
    if cut: CUT.append(o)
    return o


def H(name, x, y, z=0, turn=0, mirror=False, scale=(1, 1, 1), cut=False, f=None):
    o = (f or G).put(name, x, y, z, turn, mirror, scale)
    LAYOUT[-1]["cutaway"] = cut
    if cut: CUT.append(o)
    return o


# ---------------------------------------------------------------- preview colours: cream render, dark slate (as at Segovia)
def recolour(name, dark, light):
    for nd in MATS[name].node_tree.nodes:
        if nd.type == 'VALTORGB':
            nd.color_ramp.elements[0].color = (*dark, 1); nd.color_ramp.elements[-1].color = (*light, 1); break
recolour("Stone", (0.36, 0.31, 0.24), (0.78, 0.71, 0.58))
recolour("Shingle", (0.035, 0.04, 0.05), (0.15, 0.165, 0.19))
def cream(mname, k=0.5, tint=(0.86, 0.78, 0.63)):
    """Preview only: blend the interior kit's grey stone toward Segovia's cream render."""
    m = bpy.data.materials.get(mname)
    if not m: return
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    src = bsdf.inputs["Base Color"].links[0].from_socket
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (*[t * 2.0 for t in tint], 1)
    mx2 = nt.nodes.new("ShaderNodeMix"); mx2.data_type = 'RGBA'; mx2.blend_type = 'MIX'; mx2.inputs[0].default_value = k
    nt.links.new(mx.outputs[2], mx2.inputs[6]); mx2.inputs[7].default_value = (*tint, 1)
    nt.links.new(mx2.outputs[2], bsdf.inputs["Base Color"])
cream("M_CastleInt_Wall", 0.35); cream("M_CastleInt_Stone", 0.35)

# ---------------------------------------------------------------- building blocks
WN = {"3": {"plain": "Wall_Ashlar_Plain_4m", "window": "Wall_Ashlar_Window_4m", "door": "Wall_Ashlar_Door_4m", "arch": "Wall_Ashlar_Arch_4m",
            "arcade": "Wall_Ashlar_Arcade_4m", "slit": "Wall_Ashlar_ArrowSlit_4m", "rough": "Wall_Dungeon_Rough_4m",
            "barred": "Wall_Dungeon_BarredSlit_4m", "cell": "Wall_Dungeon_CellDoor_4m", "panel": "Wall_Panelled_Window_4m",
            "panelplain": "Wall_Panelled_Plain_4m"},
      "6": {"plain": "Wall_Hall_Plain_6m", "window": "Wall_Hall_Window_Tracery_6m", "door": "Wall_Hall_GreatDoor_6m",
            "arcade": "Wall_Hall_Arcade_Clerestory_6m", "fire": "Wall_Hall_Fireplace_6m"}}


def block(x0, x1, y0, y1, storeys, sides="NSEW", pick=None, cut_sides=(), floors=None):
    """Walls round a cell-aligned block. storeys: [(z, '3' or '6'), ...]. pick(side, i, n, z, h) -> kind key.
    Walls sit 0.4 m outside the block edge, room side in. floors: {z: floor piece} laid on every cell."""
    nx, ny = int((x1 - x0) / 4), int((y1 - y0) / 4)
    for (z, h) in storeys:
        for side in sides:
            n = nx if side in "NS" else ny
            for i in range(n):
                k = pick(side, i, n, z, h) if pick else "window"
                name = WN[h].get(k) or WN[h]["plain"]
                cut = (side, z) in cut_sides or (side, None) in cut_sides
                if side == "S": I(name, x0 + 2 + 4 * i, y0 - 0.4, z, 0, cut)
                if side == "N": I(name, x0 + 2 + 4 * i, y1 + 0.4, z, 180, cut)
                if side == "W": I(name, x0 - 0.4, y0 + 2 + 4 * i, z, -90, cut)
                if side == "E": I(name, x1 + 0.4, y0 + 2 + 4 * i, z, 90, cut)
    for z, fl in (floors or {}).items():
        for i in range(nx):
            for j in range(ny):
                I(fl, x0 + 2 + 4 * i, y0 + 2 + 4 * j, z)


def quoins(x, y, top):
    for z in range(0, int(top), 3):
        H("C_Corner_Pier", x, y, z)


def roof(x0, x1, y0, y1, zr, along="x", cut=False, dormers=False):
    """Steep slate roof from the house kit, stretched to the range's span (scale kept in the layout)."""
    if along == "x":
        f, L, D = G.sub(x0 - 0.4, y0 - 0.4), x1 - x0 + 0.8, y1 - y0 + 0.8
    else:
        f, L, D = G.sub(x1 + 0.4, y0 - 0.4, 90), y1 - y0 + 0.8, x1 - x0 + 0.8
    n = max(1, round(L / 3)); sx, sd = L / (3 * n), D / 6
    for i in range(n):
        H("Roof", 3 * sx * i, 0, zr, 0, scale=(sx, sd, sd), cut=cut, f=f)
        H("Roof", 3 * sx * (i + 1), D, zr, 180, scale=(sx, sd, sd), cut=cut, f=f)
        if dormers and i % 3 == 1:
            H("Dormer", 3 * sx * i + 1.5, 0.55 * sd, zr + roof_z(0.55) * sd + 0.02, cut=cut, f=f)
    H("Roof_Verge", 0, 0, zr, 0, scale=(1, sd, sd), cut=cut, f=f); H("Roof_Verge", L, 0, zr, 0, True, (1, sd, sd), cut, f)
    H("Roof_Verge", L, D, zr, 180, scale=(1, sd, sd), cut=cut, f=f); H("Roof_Verge", 0, D, zr, 180, True, (1, sd, sd), cut, f)
    H("Gable", L, 0, zr, 90, scale=(sd, 1, sd), cut=cut, f=f); H("Gable", L, D, zr, 90, True, (sd, 1, sd), cut, f)
    H("Gable", 0, 0, zr, -90, True, (sd, 1, sd), cut, f); H("Gable", 0, D, zr, -90, scale=(sd, 1, sd), cut=cut, f=f)


def tower(cx, cy, storeys, spiral=False, door_sides=(), crown=True, roof=True):
    """Interior-kit tower (4.6 m inside, 6 m outside) of 3 m storeys, quoined corners, battlements and a slate spire."""
    for s in range(storeys):
        z = 3 * s
        for (dx, dy, rot, side) in ((0, 2.6, 180, "N"), (2.6, 0, 90, "E"), (0, -2.6, 0, "S"), (-2.6, 0, -90, "W")):
            I("Tower_Wall_Door_4m6" if (side, s) in door_sides else "Tower_Wall_Plain_4m6", cx + dx, cy + dy, z, rot)
        I("Tower_Floor_Flagstone_4m6" if s == 0 else ("Tower_Floor_StairHole_4m6" if spiral else "Tower_Floor_StairLanding_4m6"), cx, cy, z)
        if spiral:
            I("Stair_Spiral_Newel_3m" if s % 2 == 0 else "Stair_Spiral_Newel_3m_Left", cx, cy, z)
    for (dx, dy) in ((-2.6, -2.6), (2.6, -2.6), (2.6, 2.6), (-2.6, 2.6)):
        quoins(cx + dx, cy + dy, 3 * storeys)
    top = 3 * storeys
    if crown: H("C_Tower_Square_Top", cx, cy, top)
    if roof: H("C_Tower_Square_Roof", cx, cy, top + 0.2)
    return top


# ================================================================ massing (x: prow -> front, y: north +)
# FRONT range x 56..64, y -16..16: gate passage + guardroom (3 m), THRONE ROOM over it (6 m)
def p_front(side, i, n, z, h):
    if z == 0: return "arch" if (side == "E" and i == 2) else ("slit" if side in "NSE" else ("arch" if i in (2, 5) else "plain"))
    return "window" if side in "NSE" else ("arcade" if i % 2 else "plain")
block(56, 64, -16, 16, [(0, "3"), (3, "6")], "NSEW", p_front, cut_sides=[("S", None), ("E", 3)],
      floors={0: "Floor_Flagstone_4x4", 3: "Floor_Marble_Checker_4x4"})
# NORTH range x 24..56, y 8..16: GREAT HALL, 9 m to its hammerbeam roof
def p_north(side, i, n, z, h):
    if side == "N": return ("fire" if i == 3 else "window") if h == "6" else "window"
    if side == "S": return ("door" if i == 4 else "window") if h == "6" else "window"
    return "plain"
block(24, 56, 8, 16, [(0, "6"), (6, "3")], "NS", p_north, floors={0: "Floor_Flagstone_4x4"})
# SOUTH range, west half x 24..40: CHAPEL (vaulted); east half x 40..56: kitchen, chambers, solar
block(24, 40, -16, -8, [(0, "6"), (6, "3")], "NS", lambda s, i, n, z, h: "window" if s == "S" else ("door" if i == 2 and h == "6" else "window"),
      cut_sides=[("S", None)], floors={0: "Floor_Marble_Checker_4x4"})
block(40, 56, -16, -8, [(0, "3"), (3, "3"), (6, "3")], "NSW", lambda s, i, n, z, h: "door" if (s == "W" and i == 1) else ("panel" if z else "window"),
      cut_sides=[("S", None)], floors={0: "Floor_Flagstone_4x4", 3: "Floor_Joisted_Oak_4x4", 6: "Floor_Joisted_Oak_4x4"})
# WEST range x 16..24, y -16..16: GRAND STAIR HALL, galleries at z 3
block(16, 24, -16, 16, [(0, "3"), (3, "6")], "NSEW",
      lambda s, i, n, z, h: ("door" if (s in "EW" and i in (3, 4) and z == 0) else ("arcade" if z else "window")) if s in "EW" else "window",
      cut_sides=[("S", None)], floors={0: "Floor_Flagstone_4x4"})
for j in (0, 1, 2, 5, 6, 7):
    for i in (0, 1):
        I("Floor_Joisted_Oak_4x4", 18 + 4 * i, -14 + 4 * j, 3.0)
# ROYAL PALACE x 0..16, y -8..8: DUNGEON, library, bedchamber
def p_pal(side, i, n, z, h):
    if z == 0: return "cell" if (side == "N") else ("barred" if side in "SW" else "rough")
    return "window" if z == 3 else "panel"
block(0, 16, -8, 8, [(0, "3"), (3, "3"), (6, "3")], "NSW", p_pal, cut_sides=[("S", None)],
      floors={0: "Floor_Flagstone_4x4", 3: "Floor_Joisted_Oak_4x4", 6: "Floor_Joisted_Oak_4x4"})
# the enclosed COURTYARD x 24..56, y -8..8, paved, with a cloister arcade on its short sides
for i in range(8):
    for j in range(4):
        I("Floor_Flagstone_4x4", 26 + 4 * i, -6 + 4 * j, 0)

# ---------------------------------------------------------------- roofs and quoins
roof(56, 64, -16, 16, 9, along="y", dormers=True)
roof(24, 56, 8, 16, 9, cut=True)
roof(24, 56, -16, -8, 9, cut=True)
roof(16, 24, -16, 16, 9, along="y", dormers=True)
roof(0, 16, -8, 8, 9, cut=True, dormers=True)
for (x, y) in ((15.6, -16.4), (15.6, 16.4), (64.4, -16.4), (64.4, 16.4), (-0.4, -8.4), (-0.4, 8.4), (24.4, 16.4), (24.4, -16.4),
               (55.6, 16.4), (55.6, -16.4), (16, -8.4), (16, 8.4)):
    quoins(x, y, 9)
for x in (26, 30, 34, 38, 42, 46, 50, 54):
    I("Truss_Hammerbeam_8m", x, 12, 9.0)

# ---------------------------------------------------------------- towers: keep at the front, four corner towers, prow tower
KEEPX = 67.4
tower(KEEPX, 0, 9, spiral=True, door_sides=[("W", 1), ("W", 2)])
for (bx, by) in ((-3.0, -3.0), (3.0, -3.0), (3.0, 3.0), (-3.0, 3.0)):
    H("C_Bartizan", KEEPX + bx, by, 27)
tower(66.6, -18.6, 6); tower(66.6, 18.6, 6)
tower(13.4, -18.6, 6); tower(13.4, 18.6, 6)
tower(-3.4, 0, 7, spiral=True, door_sides=[("E", 1), ("E", 2)])

# ---------------------------------------------------------------- the rooms
# guardroom + gate passage (front, ground)
I("WeaponRack_Wall_Swords_Spears", 63.95, 10.0, 0.0, 90); I("Armour_Stand_Plate", 62.6, 13.5, 0, -90); I("Armour_Stand_Plate", 62.6, 12.0, 0, -90)
I("Table_Round_1m4", 59.5, 11.0, 0); I("Stool_Turned", 58.6, 11.4); I("Brazier_Iron_Standing", 59.0, 7.0); I("Chest_IronBound", 57.0, 14.8)
I("Portcullis_Iron_2m5", 63.2, -6.0, 0, 90)
# throne room (front, z 3)
z = 3.0
I("Dais_Steps_6m", 60.0, 13.0, z); I("Throne_Carved_Oak", 60.0, 14.9, z + 0.6, 180)
I("Banner_Heraldic_Long", 57.6, 15.98, z + 2.4, 180); I("Banner_Heraldic_Long", 62.4, 15.98, z + 2.4, 180)
I("Shield_Heater_Wall", 60.0, 15.98, z + 3.8, 180)
for y in (-12, -6, 0, 6):
    I("Candelabra_Standing_Iron", 57.0, y, z); I("Candelabra_Standing_Iron", 63.0, y, z)
    I("Chandelier_Iron_Ring", 60.0, y + 2, z + 5.4)
I("Rug_Long_Woven_1x3", 60.0, 9.6, z + 0.61, 0); I("Rug_Long_Woven_1x3", 60.0, 5.0, z + 0.01, 0); I("Rug_Long_Woven_1x3", 60.0, -1.0, z + 0.01, 0)
I("Tapestry_Wall_2x3", 56.02, 4.0, z + 1.2, -90)
# great hall (north)
I("Dais_Steps_6m", 52.6, 12.0, 0, 90); I("Table_High_Carved_3m6", 54.0, 12.0, 0.6, 90); I("Table_Setting_Feast", 54.0, 12.0, 0.69, 90)
I("Chair_Armed_Oak", 54.7, 11.0, 0.6, 90); I("Chair_Armed_Oak", 54.7, 13.0, 0.6, 90)
for x in (30.0, 36.0, 42.0, 48.0):
    I("Table_High_Carved_3m6", x, 10.6, 0); I("Table_Setting_Feast", x, 10.6, 0.83)
    I("Bench_Long_Oak_3m6", x, 9.75, 0); I("Bench_Long_Oak_3m6", x, 11.45, 0)
    I("Table_High_Carved_3m6", x, 13.8, 0); I("Bench_Long_Oak_3m6", x, 12.95, 0); I("Bench_Long_Oak_3m6", x, 14.65, 0)
for x in (30, 40, 50):
    I("Chandelier_Iron_Ring", x, 12, 7.5)
# chapel (south-west)
for x in (26, 30, 34, 38):
    for y in (-14, -10):
        I("Ceiling_Vault_Groin_Pointed_4x4", x, y, 6.0)
I("Chapel_Altar_Stone", 25.4, -12.0, 0, -90); I("Chapel_Pulpit_Stone", 28.0, -9.4, 0)
for x in (30.0, 33.0, 36.0):
    I("Chapel_Pew_Oak_2m", x, -13.3, 0, -90); I("Chapel_Pew_Oak_2m", x, -10.7, 0, -90)
I("Chapel_Font_Baptismal", 38.6, -12.0, 0); I("Chapel_Tomb_Effigy", 27.0, -14.9, 0); I("Candelabra_Standing_Iron", 25.8, -14.2); I("Candelabra_Standing_Iron", 25.8, -9.8)
# kitchen (south-east ground), chamber (z 3), solar (z 6)
I("Kitchen_Hearth_Spit_3m", 50.0, -8.05, 0, 0); I("Cauldron_Hanging_Iron", 50.0, -9.0, 0); I("Kitchen_Table_Butcher", 46.0, -12.0, 0)
I("Kitchen_Shelf_Pots", 54.0, -8.05, 0, 0); I("Kitchen_Hanging_Hams_Rack", 46.0, -13.5, 0.6); I("Sacks_Grain_Pile", 42.0, -14.5, 0)
for (x, y) in ((54.5, -14.6), (53.7, -14.9), (55.2, -13.7)): I("Barrel_Oak_Hooped", x, y, 0)
z = 3.0
I("Bed_FourPoster", 53.6, -9.6, z, 0); I("Chest_IronBound", 53.6, -11.4, z, 0); I("Tapestry_Wall_2x3", 48.0, -8.02, z + 0.4, 0)
I("Rug_Long_Woven_1x3", 47.0, -12.0, z + 0.01, 90); I("Table_Round_1m4", 43.0, -12.0, z); I("Chair_Armed_Oak", 42.2, -12.0, z, -90)
z = 6.0
I("Table_High_Carved_3m6", 48.0, -12.0, z); I("Chair_Armed_Oak", 48.0, -11.3, z, 180); I("Chair_Armed_Oak", 46.6, -12.7, z)
I("Bookshelf_Tall_Oak", 44.0, -8.25, z, 0); I("Lectern_Book", 52.0, -10.0, z); I("Candelabra_Standing_Iron", 54.8, -14.8, z)
# grand stair hall (west range)
I("Stair_Grand_Imperial_8x7", 20.0, -1.0, 0)
I("Chandelier_Iron_Ring", 20.0, 0.0, 8.0)
for y in (-12.0, 12.0):
    I("Chandelier_Iron_Ring", 20.0, y, 8.0); I("Tapestry_Wall_2x3", 16.02, y, 3.6, -90)
I("Banner_Heraldic_Long", 18.0, 15.98, 0.2, 180); I("Banner_Heraldic_Long", 22.0, 15.98, 0.2, 180)
I("Candelabra_Standing_Iron", 17.0, -6.0); I("Candelabra_Standing_Iron", 23.0, -6.0)
# royal palace: dungeon, library, bedchamber
I("Dungeon_Cot_Stone_Straw", 2.0, 7.4, 0, 180); I("Wall_Shackles_Chains", 0.05, 2.0, 0, -90); I("Wall_Shackles_Chains", 0.05, -2.0, 0, -90)
I("Stocks_Oak", 8.0, -2.0); I("Bucket_Wood_Hooped", 4.0, 6.6); I("Floor_DrainGrate_1m", 8.0, 2.0); I("Brazier_Iron_Standing", 13.0, -5.0)
z = 3.0
I("Library_Bookcase_Wall_4m", 2.0, 7.98, z, 180); I("Library_Bookcase_Wall_4m", 6.0, 7.98, z, 180); I("Library_Bookcase_Wall_4m", 10.0, 7.98, z, 180)
I("Library_Desk_Scholar", 6.0, 2.0, z); I("Chair_Armed_Oak", 6.0, 2.7, z, 180); I("Library_Globe_Stand", 11.0, -3.0, z)
I("Library_Scroll_Rack", 0.4, -2.0, z, -90); I("Lectern_Book", 2.0, -5.0, z)
z = 6.0
I("Bed_FourPoster", 6.0, 6.6, z, 180); I("Chest_IronBound", 6.0, 4.8, z, 180); I("Rug_Long_Woven_1x3", 6.0, 1.0, z + 0.01, 90)
I("Tapestry_Wall_2x3", 10.5, 7.98, z + 0.4, 180); I("Table_Round_1m4", 11.0, -4.0, z); I("Chair_Armed_Oak", 10.2, -4.0, z, -90)
I("Candelabra_Standing_Iron", 2.0, 7.0, z); I("Brazier_Iron_Standing", 2.5, -5.5, z)
# courtyard
for x in (30, 40, 50):
    I("Brazier_Iron_Standing", x, 0.0, 0)

# ---------------------------------------------------------------- rock, moat, bridge, valley
def prism_rock(pts, ztop, zbot, name, dark, light, jag=1.2):
    bm = bmesh.new(); n = len(pts); rows = 8; ring = []
    cx = sum(p[0] for p in pts) / n; cy = sum(p[1] for p in pts) / n
    for k in range(rows + 1):
        zz = ztop + (zbot - ztop) * k / rows; grow = 1.0 + 0.9 * (k / rows) ** 1.6
        r_ = []
        for (x, y) in pts:
            vx, vy = x - cx, y - cy; L = math.hypot(vx, vy)
            g = (L * grow - L) * 0.5 if k else 0
            off = jag * mnoise.noise(Vector((x * 0.2, y * 0.2, zz * 0.25))) if k else 0
            s_ = (L + g + off) / max(L, 1e-6)
            r_.append(bm.verts.new((cx + vx * s_, cy + vy * s_, zz + (0.6 * mnoise.noise(Vector((x * 0.3, y * 0.3, 7))) if 0 < k < rows else 0))))
        ring.append(r_)
    for k in range(rows):
        for i in range(n):
            j = (i + 1) % n; bm.faces.new((ring[k][i], ring[k][j], ring[k + 1][j], ring[k + 1][i]))
    bm.faces.new(ring[0]); bm.faces.new(ring[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = piece_object(name, bm, "Stone"); ob.data.materials[0] = material(name, dark, light, 0.9)
    return ob
def outline(poly, step=1.5):
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, int(L / step))
        out += [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in range(n)]
    return out
prism_rock(outline([(-8.5, 0), (-6.8, -6.5), (0, -9.6), (9.6, -10.0), (10.0, -22.2), (70.6, -22.2), (70.6, 22.2), (10.0, 22.2), (9.6, 10.0), (0, 9.6), (-6.8, 6.5)], 1.0), -0.45, -26,
           "Rock", (0.16, 0.14, 0.11), (0.42, 0.38, 0.31))
prism_rock(outline([(80, -34), (150, -34), (150, 34), (80, 34)], 3), -0.02, -26, "Plaza", (0.1, 0.09, 0.07), (0.3, 0.27, 0.21), jag=0.6)
ground(40, 0, 460, 360, "Valley", (0.04, 0.07, 0.025), (0.12, 0.17, 0.06), 1.8, z=-24)
for x in (64.8, 67.8, 70.8, 73.8, 76.8):
    H("Floor", x, -7.5, 0.0)

# ---------------------------------------------------------------- render: complete castle, then the cutaway
glow = MATS["Glass"].node_tree.nodes["Principled BSDF"]
glow.inputs["Emission Color"].default_value = (1.0, 0.6, 0.25, 1); glow.inputs["Emission Strength"].default_value = 0.8
scene.world = bpy.data.worlds.new("w"); scene.world.use_nodes = True
bg = scene.world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.45, 0.58, 0.82, 1); bg.inputs[1].default_value = 1.0
sun = bpy.data.lights.new("sun", 'SUN'); sun.energy, sun.color, sun.angle = 3.6, (1.0, 0.88, 0.72), 0.02
so = bpy.data.objects.new("sun", sun); so.rotation_euler = (math.radians(52), 0, math.radians(30)); scene.collection.objects.link(so)
for (x, y, zz, e) in ((60, -6, 1.6, 500), (60, 4, 6.5, 1500), (60, -8, 6.5, 1500), (40, 12, 6.0, 2500), (32, -12, 4.0, 1200),
                      (48, -12, 1.8, 700), (48, -12, 4.8, 700), (48, -12, 7.8, 700), (20, 0, 6.0, 1600), (20, -12, 6.0, 900),
                      (8, 0, 1.6, 500), (8, 0, 4.6, 700), (8, 0, 7.6, 700)):
    L = bpy.data.lights.new("p", 'POINT'); L.energy, L.color, L.shadow_soft_size = e, (1.0, 0.62, 0.32), 0.4
    o = bpy.data.objects.new("p", L); o.location = (x, y, zz); scene.collection.objects.link(o)
cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); scene.collection.objects.link(co); scene.camera = co
cam.clip_end = 2000
scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'
scene.cycles.samples = 16 if QUICK else 32; scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'
SHOTS = [("castle_prow", (-46, 38, -10), (30, 0, 9), 28, False),
         ("castle_front", (122, 40, 10), (40, 0, 9), 30, False),
         ("castle_cutaway", (64, -66, 42), (31, 0, 3), 32, True)]
for name, eye, target, lens, cutaway in SHOTS:
    for o in CUT: o.hide_render = cutaway
    co.location, cam.lens = eye, lens
    co.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x, scene.render.resolution_y = (900, 600) if QUICK else (1800, 1200)
    scene.render.filepath = os.path.join(OUT_DIR, "segovia_" + name + ".png")
    bpy.ops.render.render(write_still=True)
json.dump({"note": "Human castle model: one joined building after the Alcazar of Segovia. location_m: Blender metres, Z up (castle floor z 0). unreal_loc_cm: X=x*100, Y=-y*100; unreal_yaw=-rotation; scale applies to the stretched house-kit roofs. SM_CastleI_* = castle interior kit, SM_HK_* = human castle/house kit. cutaway=true pieces were hidden for the cutaway render only. Rock, plaza and valley are preview ground.",
           "pieces": LAYOUT}, open(os.path.join(OUT_DIR, "segovia_layout.json"), "w"), indent=1)
print("LAYOUT", len(LAYOUT), "cut", len(CUT))
