# Executed by human_town.py. Plan after Ludlow (a planned medieval town): the castle on the west edge, a wide market
# square at its gate, the High Street running east to the East Gate, Broad Street branching south to the South Gate,
# narrow burgage plots with houses packed along the frontages, gardens behind, a town wall with square towers.
G = Frame(0, 0, 0)
R = random.Random(23)
ground(15, -15, 220, 180, "Grass", (0.04, 0.07, 0.025), (0.12, 0.17, 0.06), 1.8)
COB = ((0.05, 0.047, 0.042), (0.2, 0.185, 0.16), 4.0)
ground(0, 0, 24, 18, "Cobble", *COB, z=0.0)          # market square x -12..12, y -9..9
ground(39, 0, 54, 8, "Cobble", *COB, z=0.0)          # High Street x 12..66, y -4..4
ground(34, -29, 8, 50, "Cobble", *COB, z=0.0)        # Broad Street x 30..38, y -4..-54
ground(7, -35, 6, 38, "Cobble", *COB, z=0.0)          # Mill Street
ground(56, -35, 6, 38, "Cobble", *COB, z=0.0)         # Old Street
ground(-21, 0, 22, 22, "CastleYard", (0.06, 0.05, 0.04), (0.18, 0.15, 0.11), 3.0, z=0.0)

# ---- castle: the kit's square-towered castle, gate turned to face the square (east)
C = Frame(-12, -9, 90)
def curtain(f, x, y, turn, upper):
    f.put("C_Wall_Base", x, y, 0, turn); f.put(upper, x, y, 3, turn); f.put("C_Parapet", x, y, 6, turn)
def sq_tower(f, x, y, roof=True):
    for z, n in ((0, "Base"), (3, "Slit"), (6, "Window"), (9, "Top")):
        f.put("C_Tower_Square_" + n, x, y, z)
    if roof: f.put("C_Tower_Square_Roof", x, y, 9.2)
for x in (3, 12): curtain(C, x, 0, 0, "C_Wall_Slit")
C.put("C_Gatehouse", 6, 0, 0)
for x in (6, 9): C.put("C_Parapet", x, -0.3, 6)
C.put("C_Gate_Leaf", 7.5, 0.55, 0, 55); C.put("C_Gate_Leaf", 10.5, 0.55, 0, -55, True); C.put("C_Portcullis", 9, -0.35, 2.4)
for i in range(4):
    curtain(C, 0, 15 - 3 * i, -90, "C_Wall" if i % 2 else "C_Wall_Slit")
    curtain(C, 18, 3 + 3 * i, 90, "C_Wall" if i % 2 else "C_Wall_Slit")
    curtain(C, 15 - 3 * i, 18, 180, "C_Wall")
for (x, y) in ((0, 0), (18, 0), (0, 18), (18, 18)): sq_tower(C, x, y)
for turn, ox, oy in ((0, 4.5, 8), (90, 13.5, 8), (180, 13.5, 17), (-90, 4.5, 17)):
    c, s_ = round(math.cos(math.radians(turn))), round(math.sin(math.radians(turn)))
    for i in range(3):
        x, y = ox + 3 * i * c, oy + 3 * i * s_
        C.put("C_Keep_Door" if (turn == 0 and i == 1) else "C_Wall_Base", x, y, 0, turn)
        C.put("C_Keep_Window", x, y, 3, turn)
        C.put("C_Keep_Window" if i == 1 else "C_Wall_Window", x, y, 6, turn)
        C.put("C_Keep_Window", x, y, 9, turn)
        if i in (0, 2): C.put("C_Buttress", x + (0 if i == 0 else 3 * c), y + (0 if i == 0 else 3 * s_), 0, turn)
    C.put("C_Corner_Pier", ox, oy, 0)
    for z in (3, 6, 9): C.put("C_Corner_Pier", ox, oy, z)
    C.put("C_Bartizan", ox, oy, 12)
C.put("C_Keep_Door_Leaf", 8.05, 7.7, 0); C.put("C_Keep_Top", 9, 12.5, 12); C.put("C_Keep_Roof", 9, 12.5, 12.2)

# ---- town wall (castle closes the west side between y -9 and 9)
def wall_line(x0, y0, x1, y1, outside, gates=(), towers_every=24):
    """Curtain from (x0,y0) to (x1,y1) on the 3 m grid; outside = 'N','S','E','W'."""
    turn = {"S": 0, "E": 90, "N": 180, "W": -90}[outside]
    L = int(round(abs(x1 - x0) + abs(y1 - y0))); dx, dy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
    for k in range(L // 3):
        a = (x0 + dx * 3 * k, y0 + dy * 3 * k)            # segment start
        b = (x0 + dx * 3 * (k + 1), y0 + dy * 3 * (k + 1))
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if any(abs(mid[0] - g[0]) + abs(mid[1] - g[1]) < 3.1 for g in gates):
            continue
        # pivot is where the piece starts in its own +X direction
        piv = {"S": min(a, b), "E": min(a, b, key=lambda p: p[1]), "N": max(a, b), "W": max(a, b, key=lambda p: p[1])}[outside]
        curtain(G, piv[0], piv[1], turn, "C_Wall_Slit" if k % 3 == 1 else "C_Wall")
    n = max(1, L // towers_every)
    for k in range(1, n):
        t = (x0 + dx * L * k / n, y0 + dy * L * k / n)
        t = (3 * round(t[0] / 3), 3 * round(t[1] / 3))
        if not any(abs(t[0] - g[0]) + abs(t[1] - g[1]) < 6 for g in gates):
            sq_tower(G, *t)
def gate(x, y, outside):
    turn = {"S": 0, "E": 90, "N": 180, "W": -90}[outside]
    f = G.sub(x, y, turn)          # gate centred on (x, y)
    f.put("C_Gatehouse", -3, 0, 0)
    for xx in (-3, 0): f.put("C_Parapet", xx, -0.3, 6)
    f.put("C_Gate_Leaf", -1.5, 0.55, 0, 70); f.put("C_Gate_Leaf", 1.5, 0.55, 0, -70, True)
wall_line(-12, 21, 66, 21, "N")
wall_line(66, -54, 66, 21, "E", gates=[(66, 0)])
wall_line(-12, -54, 66, -54, "S", gates=[(34, -54)])
wall_line(-12, -54, -12, -9, "W", towers_every=48); wall_line(-12, 9, -12, 21, "W", towers_every=48)
for t in ((-12, 21), (66, 21), (66, -54), (-12, -54)): sq_tower(G, *t)
gate(66, 0, "E"); gate(34, -54, "S")
for g in ((66, -6), (66, 6), (28, -54), (40, -54)): sq_tower(G, *g)

# ---- houses along the frontages: narrow plots, mixed widths, gable-fronted and eave-fronted, stone or timber ground floors
def frontage(f, length, max_depth=12, start=0):
    """f: local +x runs along the street, local -y faces the street."""
    x = start
    while x < length - 5.9:
        kind = R.random()
        if kind < 0.45:                     # gable to the street
            W, D, ridge = 6, R.choice((6, 9, 12)), "y"
        else:                               # eaves to the street
            W, D, ridge = R.choice((6, 9, 9, 12)), 6, "x"
        if x + W > length: W, D, ridge = 6, 6, "x"
        D = min(D, max_depth)
        floors = R.choice((2, 2, 3, 3, 3)) if ridge == "x" else R.choice((2, 3))
        house(f.sub(x, 0), W=W, D=D, floors=floors, ridge=ridge, ground="stone" if R.random() < 0.6 else "timber",
              door=R.randrange(W // 3), turret=(R.choice(("left", "right")) if floors == 3 and W >= 9 and R.random() < 0.5 else None),
              dormers=R.random() < 0.6, r=R)
        x += W + (3 if R.random() < 0.18 else 0)       # an occasional alley between plots

frontage(G.sub(-12, 9, 0), 24, 9)                # square, north side
frontage(G.sub(12, 4, 0), 51, 12)                # High Street, north side
frontage(G.sub(12, -9, 180), 21, 9, start=0)      # square south side (east part): runs west from x 12 ... to x -9
frontage(G.sub(63, -4, 180), 25, 12)             # High Street south, east of Broad Street (x 63 -> 38)
frontage(G.sub(30, -4, 180), 15, 12)             # High Street south, west of Broad Street (x 30 -> 15)
frontage(G.sub(30, -51, 90), 32, 9)              # Broad Street west side, from the south gate north
frontage(G.sub(38, -19, -90), 32, 9)             # Broad Street east side, south from the High Street corner
frontage(G.sub(4, -51, 90), 30, 9)               # Mill Street (x 4..10), west side
frontage(G.sub(10, -21, -90), 30, 9)             # Mill Street, east side
frontage(G.sub(53, -51, 90), 32, 6)              # Old Street (x 53..59), west side
frontage(G.sub(59, -19, -90), 32, 6)             # Old Street, east side
# market: stalls, lanterns, a well-placed overpass on Broad Street
for i, (x, y, t) in enumerate(((-6, 3, 0), (-1, 3, 0), (4, 3, 0), (-6, -3, 180), (-1, -3, 180), (4, -3, 180))):
    G.put("Stall", x, y, 0, t)
for x in range(15, 63, 9):
    G.put("Lantern_Post" if x % 2 else "Lantern_Post_Blue", x, 3.6, 0, 180); G.put("Lantern_Post", x + 4.5, -3.6, 0, 0)
for y in range(-48, -8, 9):
    G.put("Lantern_Post", 30.6, y, 0, -90); G.put("Lantern_Post_Blue", 37.4, y + 4.5, 0, 90)
Frame(34, -36, 0, 3).put("Overpass", 0, 0, 0)

SHOTS_LIST = [("hero", (92, -98, 58), (24, -14, 3), 32),
              ("street", (60, 0.4, 2.0), (-14, 0.0, 6.0), 26),
              ("broad", (34, -50, 2.2), (34, 0, 6.0), 26)]
