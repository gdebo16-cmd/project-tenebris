# Executed by human_town.py. Castle at y 0..18 (x 0..18, gate at x 9, faces -Y); street x 5..13 runs south from the gate;
# town wall around it with a second gate at the far end. All on the 3 m grid.
G = Frame(0, 0, 0)
ground(9, -33, 160, 140, "Grass", (0.04, 0.07, 0.025), (0.12, 0.17, 0.06), 1.8)
ground(9, -31, 8.4, 70, "Cobble", (0.05, 0.047, 0.042), (0.2, 0.185, 0.16), 4.0, z=0.0)
ground(9, 9, 22, 30, "CastleYard", (0.06, 0.05, 0.04), (0.18, 0.15, 0.11), 3.0, z=0.0)

# ---- castle (square towers only)
def curtain(x, y, turn, upper):
    G.put("C_Wall_Base", x, y, 0, turn); G.put(upper, x, y, 3, turn); G.put("C_Parapet", x, y, 6, turn)
def sq_tower(x, y, roof=True):
    for z, n in ((0, "Base"), (3, "Slit"), (6, "Window"), (9, "Top")):
        G.put("C_Tower_Square_" + n, x, y, z)
    if roof: G.put("C_Tower_Square_Roof", x, y, 9.2)
for x in (3, 12):
    curtain(x, 0, 0, "C_Wall_Slit")
G.put("C_Gatehouse", 6, 0, 0)
for x in (6, 9): G.put("C_Parapet", x, -0.3, 6)
G.put("C_Gate_Leaf", 7.5, 0.55, 0, 55); G.put("C_Gate_Leaf", 10.5, 0.55, 0, -55, True); G.put("C_Portcullis", 9, -0.35, 2.4)
for i in range(4):
    curtain(0, 15 - 3 * i, -90, "C_Wall" if i % 2 else "C_Wall_Slit")
    curtain(18, 3 + 3 * i, 90, "C_Wall" if i % 2 else "C_Wall_Slit")
    curtain(15 - 3 * i, 18, 180, "C_Wall")
for (x, y) in ((0, 0), (18, 0), (0, 18), (18, 18)): sq_tower(x, y)
for turn, ox, oy in ((0, 4.5, 8), (90, 13.5, 8), (180, 13.5, 17), (-90, 4.5, 17)):
    c, s_ = round(math.cos(math.radians(turn))), round(math.sin(math.radians(turn)))
    for i in range(3):
        x, y = ox + 3 * i * c, oy + 3 * i * s_
        G.put("C_Keep_Door" if (turn == 0 and i == 1) else "C_Wall_Base", x, y, 0, turn)
        G.put("C_Keep_Window", x, y, 3, turn)
        G.put("C_Keep_Window" if i == 1 else "C_Wall_Window", x, y, 6, turn)
        G.put("C_Keep_Window", x, y, 9, turn)
        if i in (0, 2): G.put("C_Buttress", x + (0 if i == 0 else 3 * c), y + (0 if i == 0 else 3 * s_), 0, turn)
    G.put("C_Corner_Pier", ox, oy, 0)
    for z in (3, 6, 9): G.put("C_Corner_Pier", ox, oy, z)
    G.put("C_Bartizan", ox, oy, 12)
G.put("C_Keep_Door_Leaf", 8.05, 7.7, 0)
G.put("C_Keep_Top", 9, 12.5, 12); G.put("C_Keep_Roof", 9, 12.5, 12.2)
G.put("C_Stair", 12, 0.5, 0)

# ---- town wall: west x=-9, east x=27, south y=-66, joined to the castle by short returns at y=0
YS = -66
for i in range(22):
    curtain(-9, -3 * i, -90, "C_Wall_Slit" if i % 3 == 1 else "C_Wall")
    curtain(27, YS + 3 * i, 90, "C_Wall_Slit" if i % 3 == 1 else "C_Wall")
for i in range(12):
    x = -9 + 3 * i
    if x in (6, 9): continue
    curtain(x, YS, 0, "C_Wall_Slit" if i % 3 == 1 else "C_Wall")
for i in range(3):
    curtain(-6 + 3 * i, 0, 0, "C_Wall"); curtain(21 + 3 * i, 0, 0, "C_Wall")
for (x, y) in ((-9, 0), (27, 0), (-9, YS), (27, YS)): sq_tower(x, y)
G.put("C_Gatehouse", 6, YS, 0)
for x in (6, 9): G.put("C_Parapet", x, YS - 0.3, 6)
G.put("C_Gate_Leaf", 7.5, YS + 0.55, 0, 55); G.put("C_Gate_Leaf", 10.5, YS + 0.55, 0, -55, True)

# ---- the street: houses face it from both sides, 6 x 6 m, a 3 m gap between
ys = [-6 - 9 * k for k in range(7)]      # house frames' front-left y
for k, y in enumerate(ys):
    fl = rng.choice((2, 2, 3))
    house(Frame(5, y, 90), floors=fl, door_x=rng.choice((0, 3)), win_side=rng.random() < 0.7)     # west side, faces +X
    fl = rng.choice((2, 3, 3))
    house(Frame(13, y + 6, -90), floors=fl, door_x=rng.choice((0, 3)), win_side=rng.random() < 0.7)  # east side, faces -X
# an overpass joining two upper floors, lanterns, market stalls
Frame(9, ys[3] + 3, 0, 3).put("Overpass", 0, 0, 0)
for k, y in enumerate(ys):
    G.put("Lantern_Post" if k % 2 else "Lantern_Post_Blue", 5.8, y - 1.5, 0, 90)
    G.put("Lantern_Post" if k % 2 == 0 else "Lantern_Post_Blue", 12.2, y - 1.5, 0, -90)
for y in (ys[1] + 3, ys[4] + 3):
    G.put("Stall", 7.2, y, 0, 90); G.put("Stall", 10.8, y, 0, -90)

SHOTS_LIST = [("hero", (-22, -108, 46), (9, -30, 5), 32),
              ("street", (9, -50, 2.4), (9, 4, 5), 28)]
