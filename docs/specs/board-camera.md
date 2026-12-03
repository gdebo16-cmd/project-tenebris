# Spec — Board camera and the world around the board (side track)

## Today (2026-12-02, later): five styles and three helpers

Gabriel asked what other cameras there are, then: "Do em all". Replaces the two-style list below (the controls there
still hold for 3D and Map).

- **Styles** (camera menu; the dock switch and **V** go round 3D -> Isometric -> Map):
  **3D**, **Isometric** (a flat camera, no perspective, fixed lean; TUNE 'View: iso'), **Map**, **Shoulder** (behind and
  above the selected token, else whoever's turn it is, following it; TUNE 'View: shoulder') and **Fly** (drag to look,
  W A S D to fly, Q E down and up, Shift faster; TUNE 'View: fly').
- **Helpers** (on or off in the menu): **Follow the turn** (on: a new turn glides in on them, TUNE 'Follow'),
  **Showcase when idle** (a slow circle after a while untouched, TUNE 'Showcase') and **TV director** (on by default in
  the players' view: frames each turn, a close-up on a hit, a slow circle between fights; pauses when someone moves the
  camera; TUNE 'Director').
- Framing note for whoever works here next: `fitToBox` measures from the nearest quarter turn and straight angle to
  where the camera is heading. `frame()` therefore heads for straight above at the shot's own turn first (with the lean
  lock lifted while measuring), so every framing of a style comes out the same.


Gabriel: "I'd rather have 'switch camera style' and full control rather than a ton of angles to click", and "a better
starting look". The four angles (Overview, Across, Close, Top-down) are gone; this replaces them:

- **3D** (Play Session starts here; its framing: TUNE 'View: overview') and **Map** (straight down; the Map Editor
  starts here; TUNE 'View: top'). One dock button switches, or **V**. Switching keeps where you look and how close you
  are; only the lean changes.
- **Full control:** 3D: left-drag turns, right-drag pans; Map: left-drag pans, right-drag turns the map. The wheel
  zooms towards the mouse. **W A S D** or the arrows pan, **+ / -** zoom. **F** (Reset view) glides back to the
  style's framing of the whole board.
- **The first look:** from high above, turned a quarter away, a slow swoop down into the 3D framing
  (TUNE Camera.introGlide).


Gabriel wants to tune the cameras from `Tune.tsx` like everything else about the board's look, have several camera
angles (play will almost never be top-down), and a world around the board (ground, distance, sky).

**Status: decisions made, nothing built.**

## How it works today

- `BoardCamera.tsx`: an **orthographic** camera (no perspective) with drei `CameraControls`. Two views fixed in code:
  **Tilted** (about 43° from straight down, `TILT = 2.15`) and **Top-down**, switched by one button by the board.
  It frames the whole board, glides between views, slides to whoever's turn it is, and lets the DM turn, pan, zoom.
- Nothing about the camera is in `Tune.tsx` yet.
- Beyond the board there is only the felt (or the Room's floor when the scene's Room is on) and a flat background colour.

## Decided by Gabriel (2026-11-30)

1. **Both camera types, picked with a switch in Tune:** perspective (real depth, a horizon) or orthographic (the flat
   diorama look). Lens width (perspective) and the rest are Tune sliders.
2. **Angles, each a preset with its own values in Tune and a button by the board:**
   - **Overview:** the whole board at a medium lean (about 45°), the general play view.
   - **Across the table:** low, as if sitting at the table (about 65° lean); the far side and the world beyond show.
   - **Close on the turn:** closer in on whoever's turn it is, following them as they move.
   - **Top-down:** straight down, for painting in the **Map Editor** (its default there).
3. **First person** (Gabriel's idea): seeing the board from a token's eyes. Later step, with its own questions.
4. **The world around the board:** ground beyond the table, distance fade (fog to the background colour), horizon
   shapes, a sky dome. Claude's suggestion: it follows the scene's mood (grass by day, earth at night, stone in a
   dungeon); a per-board "setting" (Field / Forest / Cave…) can come later.

## Steps

- **C1 Camera in Tune:** a 'Camera' group (perspective or orthographic, lens width, how fast it glides, how close and
  how far it may zoom); `BoardCamera` reads it. Both camera types frame the board, glide, turn and pan as today.
- **C2 Angles:** the presets above in Tune (lean, turn, distance, lens each); a view picker by the board replaces the
  Tilted / Top-down button; Map Editor starts top-down, a Play Session starts on Overview; Close on the turn follows.
- **C3 World around the board:** Ground, Distance (fog), Horizon and Sky groups in Tune, each with a Show switch.
- **C4 First person:** answered by Gabriel (2026-11-30):
  1. **Whose eyes: both.** The DM can look through any token; each player through their own.
  2. **Fog of war: yes.** First person shows only what that token can see.
  3. **Moving: it follows the token, and you can also look around** (turn the view while standing).

## Not in this track

- Cinematic camera moves (fly-throughs), camera shake, a DM "show the players this" camera.
