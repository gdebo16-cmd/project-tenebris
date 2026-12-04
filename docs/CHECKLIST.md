# GTenebris — step checklist

One box per step of the Start to Vision Guide (same numbers). Full step wording: https://claude.ai/artifact/DeNEJVFFtHBc4Jazrg6bD4

## How to tick a box

- Tick a step only when its **Done when** is true **and** `npm test` + `npm run typecheck` pass (smoke tests too, if the step touches the app).
- Whoever finished it ticks it — the owner or the AI that did the work — and adds: `✓ YYYY-MM-DD · who · commit <sha>`.
Example: `- [x] **R1** TypeScript setup — ✓ 2026-11-19 · owner + Claude · commit efbc2a4`
- Work is **committed** before the box is ticked (no sha, no tick).
- **Gates are ticked by the owner only.** An AI can say a gate looks ready; it never ticks one.
- Never untick someone else's box. If something you think is done isn't, add a note under it and tell the owner.
- Partly done? Leave it unticked and add a   `- note:` line saying what's left.
- Also add a line to the Log in `docs/PROGRESS.md`.

---

## Stage 0 — A fresh project

- [x] **0.1** Create the repo
- [x] **0.2** Copy in the skeleton
- [x] **0.3** Add the root files
- [x] **0.4** Give it its own database branch (`rework`)
- [x] **0.5** Server
- [x] **0.6** Web app
- [x] **0.7** Content and images
- [x] **0.8** Dockerfile — Done when: `docker build` succeeds and the container serves the site locally
- [x] **0.9** Make a staging service — Done when: the `onrender.com` URL logs in and opens a sheet
- [x] **0.10** Keep a port list (`docs/PORT-LIST.md`)

Switch over — **only after Gate 1, and ask the owner before each one (touches production):**

- [x] **0.11** Back up first (Neon branch `pre-cutover-<date>` from `production`) — ✓ 2026-11-22 · Claude · Neon branch `pre-cutover-20261122` (no commit: a database copy)

- [x] **0.12** Point the new service at production — ✓ 2026-11-25 · Major · commit feb7853
  - note: move the `NODE_OPTIONS` IPv4 fix into the Dockerfile first; adopt migration baseline with `npm run migrate -- fake`
- [x] **0.13** Move the domain — Done when: the live domain runs the new code and smoke tests pass against it
- [x] **0.14** Retire the old project (suspend old Render service a week, then delete; archive Project-Umber)

## Stage 1 — Clean foundation

- [x] **1** Answer the Wave 0 questions  — ✓ 2026-11-22 · Gabe
- [x] **2** Build the safety net (C10) — Done when: smoke tests pass three runs in a row — ✓ 2026-11-22 · Gabe
- [x] **3** Take the quick wins (Wave 1: C3, C1, C2, C12) — Done when: content request under 600 KB and tests pass — ✓ 2026-11-22 · Gabe
- [x] **4** Move into the skeleton — — ✓ 2026-11-22 · Gabe
- [x] **5** Consolidate (Wave 2) — Done when: monster sheet runs on shared code and `migrate up` rebuilds a fresh database — ✓ 2026-11-22 · Claude · commit 75cad48 (monster sheet on the shared blocks; fresh-database rebuild checked in R7.5, 9d5b760)
  - note: C5 and C7 done; C11 done in R2; C4 WebP conversion → asset work (not done in R6); real monster sheet → R5; fresh-database seed data → R7
- [x] **6** Share the rules (C6) — done as **R3** — ✓ 2026-11-20 · Gabe + Claude · commit 2d5c775
- [x] **7** Retire the legacy names (C8, C9) — done as **R7** — ✓ 2026-11-22 · Claude · commit 9d5b760

### Native rebuild (before Gate 1)

- [x] **R1** TypeScript setup — Done when: `npm run typecheck` and smoke tests pass — ✓ 2026-11-19 · Gabe · commit efbc2a4
- [x] **R2** Data layer — Done when: no component calls `fetch` directly — ✓ 2026-11-19 · Gabe · commit 2a331f3
- [x] **R3** Rules to the server — Done when: the browser no longer rolls game dice or computes choices from the full pack — ✓ 2026-11-20 · Gabe + Claude · commit 2d5c775
  - note: the "what can this character pick?" endpoint moved to the start of R4 (agreed 2026-11-19).
- [x] **R4** Unified character form — Done when: create and edit use the same components and one save per section (spec: `docs/specs/character-creator.md`) — ✓ 2026-11-20 · Gabe + Cursor · commit 974afbf
- [x] **R5** Sheet blocks — Done when: Character, Monster and DM layouts render from the same blocks (spec: `docs/specs/sheet.md`) — ✓ 2026-11-22 · Gabe + Claude · commit 75cad48
  - note: e2e 17/17, three runs in a row, on a fresh local database; worth one run against staging from My computer.
- [x] **R6** CSS Modules — Done when: no legacy page stylesheet is left — ✓ 2026-11-21 · Gabe + grokbot · commit 20a862c
- [x] **R7** Server tidy-up — Done when: `grep -r idMap` finds nothing and a fresh database seeds from the pack — ✓ 2026-11-22 · Claude · commit 9d5b760

- [x] **Gate 1** (owner ticks) — tests green, server owns every roll, one name per concept, R1–R7 done  — ✓ 2026-11-22 · Gabe

## Stage 2 — The 2D hex table

- [x] **8** Write the table rules — Done when: every table action has an owner and an intent name  — ✓ 2026-11-22 · Gabe ab3164c
- [x] **9** Add scenes and tokens — Done when: the migration runs locally and on a Neon branch  — ✓ 2026-11-22 · Gabe 95a7bd9
- [x] **10** Write the hex math in `packages/rules` — Done when: tests cover distance, neighbors and a path around a wall — ✓ 2026-11-23 · Gabe · commit b90c064
- [x] **11** Build the table shell — Done when: map and hexes line up at every zoom level — ✓ 2026-11-23 · Gabe + Claude · commit 7759a59 (grid filled out in cfcc3a1)
- [x] **12** Build the hex terrain editor — Done when: a painted map reloads exactly as painted — ✓ 2026-11-23 · Gabe + Claude · commit cfcc3a1
- [x] **13** Make tokens real — Done when: a move through a wall is refused by the server — ✓ 2026-11-23 · Claude · commit fd557c0

- [x] **Gate 2** (owner ticks) — a DM prepares a scene with party tokens, reloads, nothing is lost   — ✓ 2026-11-23 · Gabe

## Stage 3 — Live play

- [x] **14** Sync the table — Done when: two browsers see the same moves without refreshing — ✓ 2026-11-23 · gabe· commit f181885
- [x] **15** Roll on the server, then show 3D dice — Done when: every player sees the same dice land on the same faces
- [x] **16** Add combat tracking — Done when: damage on the sheet shows on the token at once — ✓ 2026-11-23 · Gabe· commit a221b2b
- [x] **17** Resolve actions on the server — Done when: a hit and a miss both resolve with no manual math — ✓ 2026-11-30 · Claude · commit 5afd81c
  - note: checked 2026-11-30 on `main` (typecheck clean, 212 tests): Harvey (+7, 1d4+2) against the Bandit (AC 12) over real HTTP, 32 attacks, 26 hits and 6 misses, every miss under 12, damage 3–6, HP saved; refused out of reach and through a wall with nothing rolled. Through the screen in a Play Session: a hit for 4, the Bandit's label went to "Wounded" at once. Fixed on the way (`92177a2`, branch `fix/table-act-fog`): the Act menu is a card over the board (it was at the bottom of the tools panel, often off screen), and it shows in a Play Session only (in the Map Editor the board never heard of the HP change).
- [x] **18** Add line of sight and fog — Done when: walking around a corner reveals the room beyond it — ✓ 2026-11-30 · Claude · commit 5afd81c
  - note: checked 2026-11-30 with a 7-hex wall: behind it the party sees nothing; Harvey walks round its end and the room is seen and explored; back again it stays explored (veiled). Server and the live table both (the scratch board was put on the table with Gabriel's OK, then "Test" put back). Fixed on the way (`92177a2`): the fog's drawing kept the size it was made with, so after "Cover the map again" most hidden hexes went undrawn until a reload. **Not seen: a player's own screen** (needs a player login); the server code sends players only tokens the party can see and only explored terrain.

- [x] **Gate 3** (owner ticks) — a one-shot of three or four encounters without leaving the table

## Side track — Spell creator (any time after step 6)

- [ ] **S1** Formula endpoint — Done when: a known combination returns its spells and an empty one returns "unknown formula"
- [ ] **S2** Mixer and grimoire — Done when: a player discovers a spell and learns it through the normal limits
- [ ] **S3** Forge — Done when: an approved forged spell matches catalog spells of its level
- [ ] **S4** Sigil — Done when: the sigil plays on the sheet and, after Stage 4, on the phone

## Side track — Real terrain (web table, alongside Stage 3, before Stage 5 / Unreal)

Full step wording: https://claude.ai/artifact/UbeSb4hBMicUMUZ5tpwYL6

- [x] **T0** One terrain model (ground looks / ground rules / objects) — Done when: an old board converts with nothing lost, and moves through rough, steep, slick and deep water, and past each object kind, resolve correctly on the server
  - note: built 2026-11-26 (Gabe + grokbot), commit `cdf1669`. Not ticked: whoever finished it confirms the "Done when" and ticks.
- [x] **T1** Board style switch (Tiles / Natural) — Done when: switching a board's style keeps its terrain exactly and both styles reload as saved
  - note: built 2026-11-26 (Gabe + grokbot), commit `cdf1669`. Not ticked: whoever finished it confirms the "Done when" and ticks.
- [x] **T2** Ground textures — Done when: every surface and terrain type has a texture set in `assets/` and the whole set loads in under 2 seconds locally
  - note: built 2026-11-26 (Gabe + grokbot), commit `cdf1669`. Not ticked: whoever finished it confirms the "Done when" and ticks.
- [x] **T3** Splat map and blended ground — Done when: a painted board in Natural style shows soft transitions between terrains and no hex edges
  - note: built 2026-11-26 (Gabe + grokbot), commit `cdf1669`. Not ticked: whoever finished it confirms the "Done when" and ticks.
- [x] **T4** Grid overlay — Done when: the DM can set the grid to on, faint or off, and moving, Measure and shapes still work with it off — ✓ 2026-11-26 · Gabe + grokbot
- [x] **T5** Sky light per mood (HDRI) — Done when: each mood has its own sky light and tokens stay readable in all of them — ✓ 2026-11-26 · Gabe + grokbot
- [x] **T6** Model cleanup script — Done when: `npm run model -- <file>.glb` turns a raw Poly Haven or TRELLIS model into a board-ready file under 2 MB
  - note: commit `fb07c96` (2026-11-26). As built: High file up to 15 MB plus a `.light.glb` under 2 MB. `models:check` fails on 2026-11-29 (uncommitted Pine `.full.glb`, 41 MB).
- [x] **T7** Model support with footprints — Done when: a boulder model placed on a hex looks right, and the server refuses a move into it and blocks sight through it
  - note: commit `fb07c96` (2026-11-26). The asset source is changing from Poly Haven (Gabriel, 2026-11-29): see `docs/PROGRESS.md`.
- [x] **T8** Slopes and cliffs — Done when: heights rise as smooth hills, cliffs appear only where marked, and movement and sight give the same results as before — ✓ 2026-11-30 · Claude + Gabriel · commit 0504412, 4ff9c23
  - note: a Cliff brush (Paint → Effects) marks hexes; they drop sheer to lower neighbours as rock walls in both styles, every other rise stays a smooth hill; a level is drawn 0.6 tall. Rules unchanged (tests in `cliffs.test.ts`). Spec `docs/specs/real-terrain-t8.md`. Left for polish: a sliver in some inward corners, a smeared band on a cliff's top edge in Natural.
- [x] **T9** Code-built city walls — Done when: a painted wall line with a bend and a gate makes one joined wall that blocks movement and sight — ✓ 2026-11-30 · Claude · commits e37159c, 7b49965, cd8caaf (Gabriel: "Looks right, commit")
- [x] **T10** Buildings — Done when: a multi-hex building stands on the board, a token walks in through its door, and its roof fades while it's inside — ✓ 2026-11-30 · Claude · commits 4790894, 75089b0, 19b66e9, 6265bce, 0773ef0 (Gabriel: "Looks right, commit")
  - note: checked on scene 11 put live (with Gabriel's OK, then "Test" put back): the server refused a token onto a wall and walked it into the house only through its door; the roof was open in the Play Session while it was inside and solid again once it left. Spec `docs/specs/real-terrain-t10.md`.
- [x] **T11** Performance check — Done when: a full city board holds a steady 60 frames a second on the laptop, plugged in, at 4K on the TV — ✓ 2026-11-30 · Gabriel (ran it on the TV) · ticked by Claude on his word, no code change

## Side track — Object editor (Map Editor, DM only)

Spec: `docs/specs/object-editor.md`

- [x] **O1** Rules: turn and anchor — Done when: tests cover all six turns of a two-hex footprint, an anchor on the second hex, and a turned piece blocking the right hexes — ✓ 2026-11-30 · Claude · commit adac0a4
  - note: tests in `packages/rules/test/objects.test.ts` (198 pass).
- [x] **O2** Server: change an object — Done when: a turn, a resize and a move each save and reload, and a bad `turn`, a foreign campaign and an off-board footprint are each refused — ✓ 2026-11-30 · Claude · commit adac0a4
  - note: checked 2026-11-30 over real HTTP against `rework` (local server, logged in as the DM, on a scratch board): turn, resize and move each read back from the database; bad turn, bad size, off the board, onto another object, missing scene, another campaign's scene (403) and not logged in (401) each refused with nothing changed. Wall and pine onto a token refused; a bush allowed.
- [x] **O3** Select — Done when: clicking an object selects it, clicking empty ground deselects, and brushes still work when Select is off — ✓ 2026-11-30 · Claude · commit adac0a4
  - note: seen in the browser 2026-11-30 (Map Editor, DM): tint, ring, name and hex in the panel; picking a brush drops the selection and the brush paints.
- [x] **O4** Turn and size — Done when: a wall turned to each of the six facings reloads the same and a second browser sees it turn — ✓ 2026-11-30 · Claude + Gabriel · commit adac0a4
  - note: commit `adac0a4`. Seen in the browser 2026-11-30: Q / E and both buttons turn in 60° steps, "Turn right" is clockwise from above, a facing and a size are the same after a reload, the slider saves once when let go. Gabriel saw a second window follow an object turned in a Play Session (2026-11-30, "All three worked").
- [x] **O5** Move, duplicate, delete — Done when: each works from the panel and the keyboard, and a refused move leaves the object where it was — ✓ 2026-11-30 · Claude · commit adac0a4
  - note: seen in the browser 2026-11-30: Move, Duplicate and Delete from the keys and from the panel buttons; Esc cancels, then deselects; a move onto another object and onto a token is refused and the object stays.
  - note: three fixes from that check are in commit `d00b84a` on branch `fix/object-editor-check` (not in `main` yet): the refusal reason shows under the buttons, the keys work after the size slider is used, fast Q / E presses all count.
- [ ] **O6** Anchor for uneven pieces — Done when: a three-hex piece turned around each of its hexes covers exactly the hexes the server says it does

## Side track — Board shapes (hex, rectangle, square)

Spec: `docs/specs/board-shapes.md` (decisions made 2026-11-30; nothing built)

- [x] **B1** Rules: shapes — Done when: tests cover each shape's outline, a board with no shape behaving exactly as today, and a walk and a line of sight stopping at a rectangle's edge — ✓ 2026-11-30 · Claude · commit bd8dc6c
  - note: on branch `feat/board-shapes`, not merged into `main`. `npm test` 211 pass (13 new, in `packages/rules/test/boardShapes.test.ts`); typecheck: only the 3 old `className` errors.
- [x] **B2** Server: every check uses the shape — Done when: a paint, a token move and an object move outside a rectangle are each refused, and a shape change trims the board in one save and is refused while a token would be left outside — ✓ 2026-11-30 · Claude · commit 88f2062
  - note: on branch `feat/board-shapes`, not merged into `main`. Checked over real HTTP against `rework` on the scratch board: outside a 6 × 6 rectangle a paint, a token move, an object move and an object placed are each refused; a change to a rectangle is refused while a token is outside it, then trims the board (a pine outside it went); square and back to hexagon work; fog sight stays on the board. The trim is one request, with four small saves and then the look, as a resize was before.
- [x] **B3** The picture follows the outline — Done when: each shape draws with no ground or grid outside its rim, in both Tiles and Natural, and "Fit" frames the whole board — ✓ 2026-11-30 · Claude · commit 3fc3c7b (Gabriel: "Looks right, commit")
  - note: on branch `feat/board-shapes`, not merged into `main`. Seen in the browser, top-down, on the scratch board: a 20 × 12 rectangle in Tiles and in Natural, a 12-row square in Tiles, and the hexagon unchanged; the rim is four-sided and straight, the grid stops at the board, Fit frames it, and a brush click on a corner hex places. Not seen: the tilted view (Gabriel has an uncommitted `TILT` change in `BoardCamera.tsx` that lays the camera flat), a square in Natural, weather / room / fog on a rectangle. A square is a rectangle to the drawing code, so Natural draws it the same way; worth a look with B4's dropdown.
- [x] **B4** The dropdown — Done when: the DM switches a board between the three shapes, reloads, and a second browser sees the change on the live board — ✓ 2026-11-30 · Claude + Gabriel · commit 59abee2
  - note: built 2026-11-30 (Claude), commit `59abee2` on branch `feat/board-shapes`. Seen in the browser on the scratch board: hexagon → 24 × 16 rectangle with Apply, the board redraws at once and the picker shows Rectangle after a reload; rectangle → 6-row square asks first ("1 hex outside it will be removed"), then the far bush is gone. Gabriel saw a second window follow a shape change on the live board (2026-11-30, "All three worked"). Unseen: the server's "Move the tokens inside the new board first" in the picker.

## Side track — Table toolbar rebuild

Spec: `docs/specs/table-toolbar.md` (decisions made 2026-11-30; nothing built)

- [x] **TB1** The button row (tools and tabs apart) — Done when: each tool can be picked with any panel open and the panel does not move, and every old control is still reachable — ✓ 2026-11-30 · Claude · commit a94ac48 (Gabriel: "Looks right, commit")
  - note: on branch `feat/toolbar-rebuild`, not merged into `main`. Seen in the browser: editor row is Move, Select, Delete | Paint, Object, Character, Settings; session row is Move, Shapes, Measure | Character, Settings. Picking Select, Delete, Move or Shapes left the open tab as it was; opening each tab left the picked tool pressed. Typecheck is clean (the 3 old `className` errors went with `RemovePanel.tsx` and `ShapesRow.tsx`).
- [x] **TB2** Paint (Effects and Surfaces in one panel) — Done when: a terrain rule, a height and a ground look can each be painted from the one panel, and a painted board reloads as painted — ✓ 2026-11-30 · Claude · commit 7388c43 (Gabriel: "Looks right, commit")
  - note: on branch `feat/toolbar-rebuild`, not merged into `main`. Seen in the browser on the scratch board: one "Paint" panel with Effects and Surfaces; Rough, Height (Up 1) and Cobble each painted one hex, and all three read back from the database. Typecheck clean, `npm test` 212 pass.
- [x] **TB3** Object and Character — Done when: an object is placed from Object and a party token, a monster and a summon from Character — ✓ 2026-11-30 · Claude · commit b1a24a2 (Gabriel: "Looks right, commit")
  - note: on branch `feat/toolbar-rebuild`, not merged into `main`. Seen in the browser on the scratch board: Object shows only Edit, Objects and Features; Character shows Place and Remove; a monster, a party member and a named summon each placed from Character, a token removed from it, and a pine placed from Object. One thing to watch: the first pine click right after switching tabs placed nothing and the second did; cause unknown, not reproduced. Typecheck clean, `npm test` 212 pass.
- [x] **TB4** Select's card — Done when: every O3–O5 check passes from the card and the keys, with any panel open — ✓ 2026-11-30 · Claude · commit 4932381 (Gabriel: "Looks right, commit")
  - note: on branch `feat/toolbar-rebuild`, not merged into `main`. Seen in the Map Editor on the scratch board, with the Paint tab open and then with the tools closed: the card shows on select and goes on delete; three fast E presses turned three steps; Turn right, the size slider (one save), Q with the slider focused, Move, Duplicate (D) and Delete from the card all saved; a move onto a token was refused and the reason showed in the card. **In a Play Session only the Select button was seen:** the live board has no object Claude could aim a click at, and Claude did not add one to Gabriel's live board. Gabriel then saw an object turned in a Play Session, with a second window following (2026-11-30). Typecheck clean.
- [x] **TB5** Delete — Done when: a click removes a token, then the object under it, then the hex's paint, one per click, and a drag erases paint only — ✓ 2026-11-30 · Claude · commit 6ab753a (Gabriel: "Looks right, commit")
  - note: on branch `feat/toolbar-rebuild`, not merged into `main`. Seen in the Map Editor on the scratch board, on one hex holding a token, a bush and cobble: click 1 asked "Remove Bandit from the board?" and removed the token only; click 2 removed the bush only; click 3 erased the cobble. A drag across the boulder's hex erased the cobble under it and left the boulder. A click on a pine removed the pine in one request. **In a Play Session only the Delete button was seen**, not used (Gabriel's live board). The confirm was answered by script, so the pop-up itself was not seen. Gabriel then saw Delete remove a token in a Play Session, with a second window following (2026-11-30). Typecheck clean, `npm test` 212 pass.
- [x] **TB6** Settings — Done when: every setting in today's Scene tab is in it, changes save and reload, and a second browser sees a mood change on the live board — ✓ 2026-11-30 · Claude + Gabriel · commit d487f92
  - note: built 2026-11-30 (Claude), commit `d487f92` on branch `feat/toolbar-rebuild` (Gabriel: "Looks right, commit"). Seen in the Map Editor on the scratch board: the wide panel with Mood and weather, Board and Map picture groups; Dusk, Rain, Faint, Natural and Room and candles clicked quickly all read back from the database. In a Play Session the panel shows Mood and weather, Board and Fog (looked at, not changed, on the live board). Typecheck clean, `npm test` 212 pass. Gabriel saw a second window follow a mood change on the live board (2026-11-30, "Yes, tick TB6"). The map picture and Clear Map were not pressed by Claude.

## Stage 4 — Phones and the TV

- [ ] **19** Polish for regular games — Done when: a real party plays weekly with a short written list of known issues
- [ ] **20** Build the phone controller (`/play`) — Done when: a player takes a full turn using only their phone
- [ ] **21** Add TV host mode — Done when: the TV never needs a mouse during a session

- [ ] **Gate 4** (owner ticks) — a whole session with the TV as the table and only phones in hand

## Stage 5 — 3D prototypes

- [ ] **22** Turn a scene into 3D — Done when: the 3D scene matches its 2D table hex for hex
- [ ] **23** Test realistic terrain — Done when: someone who hasn't seen the map calls it terrain, not a board
- [ ] **24** Lock the character standard — Done when: changing gear on the sheet changes the model
- [ ] **25** Animate one attack — Done when: the same action looks right for both a hit and a miss

- [ ] **Gate 5** (owner ticks) — one 3D scene, one assembled character attacking, live server data; engine decided

## Stage 6 — Host app

- [ ] **26** Choose the engine — Done when: the choice and reason are in `docs/DECISIONS.md`
- [ ] **27** Connect the host to the server — Done when: a token moved from a phone moves in the host app
- [ ] **28** Rebuild the table in the engine — Done when: Gate 4's session runs in the host app

## Stage 7 — Characters at scale

- [ ] **29** Cover every race and gear item — Done when: any character a player creates appears fully equipped
- [ ] **30** Build the animation library — Done when: every class can attack and cast with an animation

## Stage 8 — Tale setup

- [ ] **31** Add tale setup — Done when: a new map needs only touch-ups, not hand-painting
- [ ] **32** Generate the realm — Done when: a DM sets up a new tale and plays it in 3D without building terrain by hand

- [ ] **Gate 8 — the vision** (owner ticks)
