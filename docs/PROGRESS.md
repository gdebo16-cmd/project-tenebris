# Progress — handoff between AIs

Every AI reads this first and adds a Log entry last. Newest entry on top.

## Now

*(Brought up to date 2026-11-29 from the git history and the code; see the Log entry of that date.)*

- **Stages 0–2:** done through Gate 2 (ticked 2026-11-23). Cutover: 0.11 and 0.12 done; **0.13 (move eldridtales.com) and 0.14 are open** (Gabriel, Render dashboard).
- **Stage 3, live play:** 14, 15, 16 ticked; **17 and 18 ticked 2026-11-30** (Claude, after a check; fixes on branch `fix/table-act-fog`). Gate 3 (a one-shot of three or four encounters) is next, and only Gabriel ticks it.
- **Side track, Real terrain:** **T0–T7 are built and on `main`** (T0–T3 `cdf1669`, T4–T5 `67b8ed5`, T6–T7 `fb07c96`, all 2026-11-26, Gabriel + grokbot). T4–T7 are ticked; T0–T3 are not ticked yet. **T8 and T9 are done and ticked** on branches `feat/t8-slopes-cliffs` and `feat/t9-walls` (not merged, not pushed). T10 and T11 not started.
- **Asset source changed (2026-11-29):** Gabriel removed the Poly Haven models and library paints (they didn't render / broke the table). Board models are now **his own, made with Eclipse** (image-to-3D in his Illumination-Intelligence suite; figures in `C:\Users\gdebo\.cursor\Illumination-Intelligence\apps\suite\data\eclipse\`), cleaned with `npm run model` and listed by hand in `packages/rules/src/board/modelsOwn.ts`. Three pilot models are in: `eclipse_boulder`, `eclipse_wall_straight`, `eclipse_pine`. **Still Poly Haven:** the 14 base ground textures (`assets/textures/surfaces`, `terrain`, `wall`) and the 5 sky lights (`assets/hdri`), kept until replaced.
- **Web restructure (MAJ-30):** batches 1–11 and 14–16 landed on `main` 2026-11-27 (12 and 13 skipped); see `docs/restructure-plan.md`.
- **Also landed 2026-11-26:** separate mobile sheet layout (blocks move between phone tabs), mobile page layout fixes, Calling box fix.
- **Uncommitted in Gabriel's main folder:** `HexGrid.tsx`, `TableNatural.tsx`, `BoardAtmosphere.tsx`, `BoardWorld.tsx`, `BoardModels.tsx`, `main.jsx`, `board_models.json`, `modelsLibrary.ts`, new `Lighting.css`, and `assets/models/pine_tree_01/pine_tree_01.full.glb` (43 MB, untracked).
- **Known bug:** `scripts/model.mjs` makes a broken `.light.glb` from a raw Eclipse figure (most of the shape is lost). Workaround used: run `--light` on the finished high file. The light pine is still lopsided.
- **Paused by Gabriel:** nothing.
- **Side track, Object editor:** **O1–O5 are done and ticked** (`adac0a4`, plus the fixes in `d00b84a`, all on `main`). Gabriel saw a second window follow an object turn on 2026-11-30, which ticked O4. The DM can use it in a Play Session as well as the Map Editor (his decision, 2026-11-30); its controls are a card by the board (TB4). O6 (anchor for uneven pieces) is not started: the spec says it can wait for the first model that covers more than one hex, and he has not said build or wait.
- **Side track, Board shapes:** **B1–B4 are done and ticked**, merged into `main` by Gabriel (not pushed). A board can be a hexagon, a rectangle or a square, picked in Settings → Board shape. Spec `docs/specs/board-shapes.md`. Gabriel saw a second window follow a shape change on the live board on 2026-11-30, which ticked B4. Unseen: the tilted view on a rectangle (he has an uncommitted `TILT` change in `BoardCamera.tsx`), weather on a rectangle, the token refusal in the picker.
- **Side track, Table toolbar rebuild:** **TB1–TB6 are done and ticked**, on branch `feat/toolbar-rebuild` (not merged, not pushed; Gabriel merges). The buttons are Move, Select, Delete (tools: they never change the panel), then Paint, Object, Character, Settings (tabs). Spec `docs/specs/table-toolbar.md`. Gabriel saw the mood change, an object turn and a token Delete in a Play Session, each followed by a second window. Open in the spec: remember the open tab; keys for the tools. Shapes and Measure icons are placeholders.
- **Side track, Turn economy:** **E1–E8 built and checked** on branch `feat/board-tune` (not merged, not pushed), plus E2b (reactions) and E2c (summons). Spec `docs/specs/turn-economy.md`; check `tests/e2e/turns.spec.js`. Gabriel kept all five "Decisions made while building" (2026-12-01). Not yet seen by Gabriel on a real board.
- **Board tokens (2026-12-01, same branch):** no floating name/health labels (Gabriel); 3D **figures** stand on the base in place of the card (`tokens/figures.ts`: by portrait, a monster without a picture by its pack name; Wyrdling, Amethyst Vellari, Bandit); the piece is **sized** by the creature (Tiny … Titanic, all on one hex for now).
- **Side track, Actions:** the other 5e actions (Dodge, Help, Disengage, Hide, Search, Use an Object, Ready), spec `docs/specs/actions.md`, steps A1–A9. **A1, A2, A2b (all the conditions' effects, death rolls, the madness wheel), A3 (Dodge, Help), A4 (opportunity attacks), A5 (Disengage), A6 (Hide and Search) and A7 (Use an Object) done** on `feat/board-tune`, with `sleep` renamed `grabbed` and exhaustion capped at 8. **After merging into `main`, run `npm run migrate`** (`1796159537552_conditions-grabbed-exhaustion-8`, plus the gear rework's `simple-armor`, `simple-weapons` and `simple-items`; written, not run). A1–A6 are in `main`; A7 is on `feat/dice-raytrace` and `feat/board-ultra`. **On hold** (Gabriel, 2026-12-02) for the board-actions track below; A8 Ready waits for spec question 5.
- **Side track, Board actions** (`docs/specs/board-actions.md`): the board does mechanics only (movement, the action choice, End turn); attacks are rolled on the sheets; Initiate combat with a lineup; free roam out of combat; the skull for afflictions; death rolls in the health block. **BA1–BA6 done** on `feat/board-ultra` (the DM sheet is the DM page, with a 2D map tile; the DM window is gone). Next: BA7, the check of the whole track (ask Gabriel first). Open question in the spec: where an area spell is aimed now that attacks are rolled on the sheet.
- **In progress:** Claude — Stage 4 step 20, the phone remote (`/play`), branch `feat/phone-controller` in `tenebris-claude`; spec `docs/specs/phone-controller.md` (P1–P6), answered by Gabriel 2026-12-03; **P1–P4 done** (the page, Join on the TV, the Remote button, the wake lock; health with − / + / Ward, condition notes, death rolls, live; the hexagon pad, up following the TV; the board's actions, aiming with the pad and a red ring on the TV, the attack card, Your turn + buzz, "Playing from your phone" on the laptop; then the pad became a trackpad: hold to walk, swipe for targets, tap = OK); **P5 done** (six round buttons: Actions, Rolls, Inventory, Spellbook, Rest drawers with the sheet's own blocks, and Sheet). Step 20's "Done when" met in a check (not ticked: Gabriel tries it on a real phone first). P6 (an e2e test of the remote) next, ask first.

## Next

1. Gabriel: commit or drop the uncommitted board work above; decide on the 43 MB pine (keep the 3 MB file, or re-run `npm run model`).
2. Gabriel: look at the three Eclipse pilot models on a board (Map Editor → Objects → Eclipse Pilot) and decide if the look is right. Then make more with Eclipse; fix the light step in `scripts/model.mjs`.
3. Check and tick T0–T3, then 17 and 18 (their "Done when" lines are in `docs/CHECKLIST.md`). Run `npm run typecheck` on Windows first.
4. Gate 3: play a one-shot of three or four encounters on the table.
5. Gabriel: merge `feat/t8-slopes-cliffs` and `feat/t9-walls`. Then T10 (buildings) → T11 (performance check).
6. Cutover 0.13 (move the domain; the old site is broken until then), then 0.14.
- Small: delete merged branches (`major/t0-t3`, `coder/t0`, `coder/t2`, `aider/t1`); `coder/t0-10` (4 commits) and `coder/t3` (3 commits) are not in `main`: keep or delete; `git worktree prune`; staging auto-deploy; Neon branch `scratch-r7-drop-test`; PNG→WebP still open.

## Status by step

See `docs/CHECKLIST.md` — the one place steps get ticked off.

## Log

### 2026-12-23 · Claude (cloud) · TenebrisUE weapons and shields

- New folder `tools/gear`: Blender scripts that build 36 weapons and shields for TenebrisUE (short, long and great sword, hand axe, battle axe, hammer, spear, bow, shield; one per rarity: Common, Magical, Arcane, Mythical). Read `tools/gear/README.md`.
- Nothing in the web app changed. The models and textures are not in git; they are in the project's shared files.
- Left: Gabriel looks at the previews, then the import into Unreal.

### 2026-12-03 (lighter graphics: the four suggestions) — Claude (Gabriel: "I was told to look at these things too", then "yes")
- No visible change: the canvas smooths edges itself only when the effects don't (they multisample already; `Tune.tsx` Canvas `antialias`). The shadow map is rebuilt only on busy pictures (`frameDriver.tsx`: `shadowMap.autoUpdate = false`, `needsUpdate` while busy); the sun's glide between times of day keeps the board busy (`Lights`, `useFramesWhile(busy, gliding)`).
- High is now the fast setting, Ultra the full look (`graphicsSettings.ts`): High has 2048 shadows (was 4096), the light trees and figures, and draws at most `HIGH_PIXELS` (4 million; a 5120 x 1440 ultrawide draws at 3771 x 1060 and is scaled up, `useCappedDpr` in `Tune.tsx`). Low and Medium have the cap too. Ultra is unchanged (4096, full models, every pixel, photo mode). The Settings > Graphics hint says so.
- Measured at 5120 x 1440, busy: page CPU 13.2% (old way) → 11.2% of a core. The GPU timer reads 0 in the test browser, so the GPU savings aren't measured here: Gabriel can compare High and Ultra with `?perf` (its panel shows GPU time).
- Checked: typecheck, 373/373, e2e 24 pass + 1 skip.

### 2026-12-03 (the board draws only when it needs to) — Claude (Gabriel: "it seems to be pushing my CPU pretty hard", then "do both": a 60 cap and drawing only on change)
- His chrome://gpu: the RTX 5080 is used (hardware WebGL), but both screens run at 240 Hz, so the board built 240 pictures a second, nonstop. New `apps/web/src/components/table/board/frameDriver.tsx`: the canvas is `frameloop="demand"`, and one clock asks for pictures: busy 60 a second for 3 s after anything happens (mouse, keys, a board change via `WakeOnChange`, news) and while a piece walks or the camera moves faster than 0.25 units a second; gentle 30 while something moves by itself (`useFramesWhile`: fire lights, rain, snow, fog, water, the turn and selection rings); 20 for the dust; none when still. Showcase, the TV director and photo mode keep 60. Pictures come on every Nth screen refresh (even pacing at 240/144/60 Hz); after a still spell the clock restarts so a walk doesn't leap. `?always` in the address brings back the old way (to compare, or if anything ever looks frozen).
- Measured (real GPU, 60 Hz test browser, still board): 60 → 20 pictures a second, the page's CPU 7.1% → 3.4% of a core (at 240 Hz the old way was 240 a second). With dust off (Show) a still board draws nothing.
- Seen while measuring: the camera's opening glide creeps on for ~30 s after a page loads (too slow to see). Left as is.
- Checked: typecheck, 373/373, e2e 24 pass + 1 skip.

### 2026-12-03 (the jolt when you click to move) — Claude (Gabriel: "the second you click where you want to go is when the jitter happens")
- A click moves the token at once, while its piece walks there. The turn ring jumped to the target, the spotlight raced ahead, the camera glided to the target then was pulled back to the walking piece, and in a fight every move re-framed the whole view. Now each piece writes where it is drawn every frame (`followTarget.ts drawnAt` / `spotOf`); the ring, spotlight, aim ring and Shoulder camera follow that; `BoardCamera` glides on a new pick or a new turn only when it is a different token (`focusId`, `turnId`).
- Checked: typecheck, `turns.spec.js` (1 pass, 1 skip). Not measurable in the test browser (no graphics card, ~4 frames a second): Gabriel to check by eye.

### 2026-12-03 (pieces jumping back) — Claude (Gabriel: "whenever the server is updated, the character fazes back ... every couple moves, the character piece jumps back but its reported position is where the light is")
- Three causes, three fixes:
  - `TokenOnBoard.tsx`: the piece's first position was worked out again on every draw (its height). On raised ground it changed, and the board put the piece back where it first appeared. It is now worked out once.
  - `tableQueries.ts`: news sent before the server saved your own move pulled the piece back. A move under way (`movesUnderWay`) now keeps the piece where it is going until the answer comes.
  - `tableNews.tellTable` numbers its news (`seq`); screens skip pieces news older than what they have (a late `table` still brings its ground). It counts again from 0 on every reconnect, since a restarted server starts from 1.
- Checked: typecheck, 373/373, e2e 24 pass + 1 skip, and a scratch walk (onto raised ground, then five quick moves: the piece ends where the server has it).

### 2026-12-03 (TV2: waiting groups in the Map Editor) — Claude (Gabriel: "yes" to TV2)
- Step 21 TV2 (`docs/specs/tv-host.md`): a monster placed in the Map Editor goes in a named group ("Ambush") and waits: on the DM's board (faint, its group's name over it), not on a player's or the TV's, not in the lineup, area effects or opportunity attacks. Rules `packages/rules/src/board/waiting.ts` (+ tests); server `tableNews.tableView`, `sceneController` place/remove, `dmController.lineupNow`, `tableActController.runAct`, `opportunity.watchersOf`, `sceneModel.createScene` (a copy drops the groups); web `AddPanel` (the group field), `TokenOnBoard` (faint + tag), `useTableController` (`placeGroup`). Toolbar text boxes now fit their panel (`box-sizing`).
- Stored on `scenes.look.waiting`: no migration.
- Next: TV3, the session's Reveal button (ask first).

### 2026-12-03 (TV1: the DM's bar on the TV) — Claude (Gabriel: "Do it")
- Step 21 TV1 (`docs/specs/tv-host.md`): on the TV (`?tv=1`) the DM keeps the whole Play Session toolbar, Join, the camera, Initiate / End combat and the board switch, while the board stays the players' view. Server `sceneAnswer(..., { tvDm })` adds `dmTools` and lists only the party to place; web `useTableController` splits `seesAsDm` (fog, drawing) from `isDm` (tools); the TV skips copying DM answers into its data and the DM-only feed lines. The board pill's menu is now a labelled **Menu** button (`HudMenu wordy`, a new `menu` icon).
- Checked: typecheck, 368/368, `turns.spec.js` (1 pass, 1 skip as before; it now finds the board's Menu with `exact: true`, as the site has an "Open menu" too), and a scratch run as the DM on `?tv=1` (no monster HP sent, no monsters to place, End combat shows). Restart the API tab: the server changed.
- Next: TV2 (named monster groups in the Map Editor) and TV3 (Reveal), ask first.

### 2026-12-03 (play-through fixes, fights, speed) — Claude (Gabriel playing on PC + phone: "a few fixes", "do those, then do 1-3 of the lag list")
`feat/phone-controller`, not pushed. Commits: `e6c62ea` square trackpad, `02d2936` spotlight follows the turn,
`901d547` only the turn's piece moves (DM too; a summon only on its own turn), the piece stays picked, no jump back,
Click/Sweep editor-only, `f3c4362` faster moves, `72ac22e` End combat + Add to fight, `24f01a8` less lag in play.
- **Speed (Gabriel: "performance is a core rule"):** a move 13 DB trips -> 4-5 (0.6-0.9 s -> 0.14-0.2 s on the test
  setup); attack 0.69 -> 0.40 s; End turn 0.30 -> 0.18 s. How: `getTokenFor` (token + role + turn order), reads in
  parallel, `Dm.saveMove` / `withTurnOrder` save with a guard ("only if unchanged", re-planned on a clash; a work taking
  `client` still gets the old lock), `sessionCache.js` (logins from memory), pool keeps idle connections 5 min
  (`db.js`), small move answer `{ moved, turns }`, `tellTable(..., { piecesOnly })` -> 'table-pieces' (the ground isn't
  re-sent or redrawn; players still get the full board when the fog shows new ground).
- **Fights:** End combat on the turn bar (asks first); Add to fight: the DM picks a piece not in the fight -> card ->
  op 'join' (rules `joinFight` / `joiningRoll`, 3 tests): a monster rolls at once; a character waits ("rolling…") until
  it rolls initiative on its sheet or remote. Whose turn it is never changes.
- Checks: typecheck, 368/368, full e2e 24 pass + 1 skip (data). Gabriel's test servers (4001/5174) run from this
  folder: restart his "phone test API" tab for server changes. Next on the lag list: TV frame rate (Gabriel measures).

### 2026-12-03 (phone remote P2–P4 and the trackpad) — Claude (Gabriel: "Go for it" each step; "go track pad instead of dial arrows")
`feat/phone-controller`, not pushed: P2 `e04972c` (health), P3 `cf898dd` (pad, up follows the TV), P4 `604132e` (the
board's actions, aiming, ring on the TV, one device at a time), then the trackpad. Details and checks: the spec's P2–P4
notes. New server bits: `POST /api/tokens/:id/aim`, `apps/server/src/remoteSockets.js` ('tv-up', 'remote-open'/
'remote-closed' -> 'remotes'). Rules: `sideAlong`, `padSteps` (board/hex.ts, 3 tests). Tune: 'Turn' aimColor/aimGlow/aimOpacity.
- **For every AI:** `npm run dev` in apps/server is `node --watch`; ending the server by its port leaves the watcher,
  which restarts the server on the next file change (it grabbed 4001 again and gave empty 502s mid-test). For checks,
  start it as `node --env-file=../../.env src/index.js`. 14 orphan watchers from today are left on this PC (folder
  unknown, none serving); Gabriel decides whether to end them. Port 4000's server (12-01) is Gabriel's: untouched.
- Next: P5 (the drawers), then P6 (an e2e test). Step 20 not ticked: Gabriel tries it on a real phone first.

### 2026-12-03 (phone remote P1) — Claude (Gabriel: "Let's start the remote track", "go ahead and start")
Branch `feat/phone-controller` (from `feat/site-restyle` at `aaa3e93`), not pushed. Spec `docs/specs/phone-controller.md`
(Gabriel's answers: a real remote, hex arrow pad that also steps through targets, drawers Actions / Rolls / Inventory /
Spellbook / Rest / Full sheet, health with − / + and conditions as notes, the board's actions on it, one device at a time,
up = up on the TV, wake lock, a buzz on your turn). **P1:**
- `features/play/PlayPage.tsx` at `/campaign/:campId/play`: outside `AppLayout` (no site menus), inside `RequireLogin`
  (logged out -> login -> back). Shows the player's character (one per tale) and the tale; the DM and a player with no
  character get a message. Controls come in P2–P5. `features/play/useWakeLock.ts` keeps the screen on.
- **Join** on the TV's dock (`hud/RemoteJoin.tsx`; `CameraDock` takes children): a big QR code in the middle, drawn into
  `<body>` with a portal (the dock's transform/blur would pin a fixed child to the dock). New dependency `qrcode-generator`.
- The tale's page: a **Remote** button for players. New HUD icon `phone`.
- Checked: typecheck, 361/361, screenshots (iPhone-sized remote in a throwaway tale, deleted after; the TV's Join code).
- Note: the QR holds the TV page's address, so on a home network open the board on the laptop's IP, not localhost.
- Test data: in the leftover "Smoke Test Campaign" tales, `smoketest` is the DM and `smoketest2` (no characters) a player.

### 2026-12-03 (status bar seam) — Claude (Gabriel: "some of the themes header doesn't quite match the status bar")
`feat/site-restyle`, pushed. The status bar is solid (theme-color) but the top bar was 82% see-through, so the
backdrop shifted its shade by theme. On touch screens (`pointer: coarse`) the bar is solid `--bg` now; theme-color
is `--bg` too (usePageTheme.js reads it directly). Removed `useHeaderStatusBar` (sheets and DM page set the status
bar to `--surface` for the old page header the redesign replaced) and its base.css rule. Checked: all 27 themes,
Home and a sheet, status colour = bar colour; desktop keeps the frosted bar.
### 2026-12-03 (character form on phones) — Claude (Gabriel: "You can't scroll to the save button in character form", then "have it auto save? ... Do it")
Branch `fix/form-save-phone` (from `main` at `49fd636`), separate from the phone remote so it can ship now.
- `3522c0b`: on phones (640px and under) the form leaves room under itself for the app's fixed tab bar
  (`CharacterForm.module.css`); before, each tab's Save and Create character stayed under it, so no character could
  be made on a phone.
- Auto-save: `features/character-form/useAutoSave.ts` + `components/character-form/SaveStatus.tsx`. Each tab's Save
  button is gone: about a second after the last change the tab saves itself, and again when the tab closes or the page
  is left. The server checks a whole tab, so a half-done one shows "Not saved yet: <the server's reason>" and saves
  once complete. Create character waits for any pending save first. e2e: `autoSaved(page)` in helpers.js waits for
  "Saved ✓" (character, form-species, form-role, form-personality specs).
- Checked: typecheck, 361/361, the 7 form e2e tests pass (incl. the whole create-a-character journey); phone-sized
  screenshots. Note: `smoketest`'s character has a stored size its species no longer allows (old data), so its
  Species tab says "Not saved yet: That size is not allowed for this species" until a size is picked.

### 2026-12-03 (speed) — Claude (Gabriel: "Do 2-5" of the speed list; #1, a paid Render instance, is his)
`feat/site-restyle`, pushed. Four commits, each measured:
- **Pictures (90fca44):** `scripts/webp.js` makes `x.png.webp` next to every big picture (754, 371 MB -> 43 MB;
  run it again after adding pictures). `apps/server/src/webpPictures.js` sends the copy to browsers that show WebP,
  so no path changes (content pack, saved portraits, CSS). Cache headers: built code 1 year, pictures 1 day,
  index.html always checked. The site's files are served before the session (no DB read per picture).
  Not textures/hdri/models (they go to the graphics card). The desktop backdrop (3840 px, 815 KB) was left as is.
- **Code (0566c51):** every page's code 710 KB -> 172 KB gzipped. PendingAttacks and DmMapBlock took `messageOf`
  from the table's tableUtils.ts, which pulled three.js into every page; they use sheetTools.ts's now. three.js is
  its own chunk, loaded only by the table, map editor and dice lab.
- **Content pack (5f77149):** loads after login (ContentProvider moved into RequireLogin.jsx), not on the login page.
- **Server (this):** independent reads run together: sceneAnswer (7 -> 2 waits), the move's plan, and tellTable
  (what other players wait on to see a move). Locally: a move 733 -> 476 ms, a scene 381 -> 172 ms.
- Checks: typecheck, 361/361, full e2e 24 passed / 1 skipped; production build checked for pictures and the split.

### 2026-12-03 (sheet corners) — Claude (Gabriel: "some weirdness with the sheet corners")
`feat/site-restyle`, pushed. The grid cell (`.item`, SheetLayout.module.css) clips its block at 16 px, but the blocks
drew their own corners at 8 px (24 px for Core stats and Traits), so the cell cut across them. Now the cell and all 17
blocks (the 15 `.block` rules, ActionPanel `.panel`, SheetHeader `.headerBlock`) use `--ui-radius` (14 px), one
place. Checked: every cell matches its block on the phone tabs and the desktop grid.
Noticed, left alone: on a 390 px phone, Afflictions needs a third row of chips and scrolls inside its cell.

### 2026-12-03 (iPhone fixes) — Claude (Gabriel's screenshots: Safari and the Home Screen app)
`feat/site-restyle`, pushed.
- **Blur over the top of the Home Screen app:** iOS 26.1+ blurs the part of the page under a `black-translucent`
  status bar, and a page can't turn that off. `index.html` now uses `default`: a solid status bar in the theme-color,
  the page starting below it. **An app already on the Home Screen keeps the old style until it's removed and added again.**
- **theme-color was black:** usePageTheme read `color(srgb 0.07 …)` (a color-mix) as 0–255. Fixed; it's now the bar's colour.
- **Safari's bottom strip:** the page background showed under the tab bar. On phones `html` and the tab bar are both
  `--surface` now (frost.css, AppBar.module.css).
- **Zoom on tapping boxes:** GearFilter's dropdowns were 14 px (`font: inherit` beat the global 16 px); now 16 px. On
  iPhone/iPad only, the viewport gets `maximum-scale=1` (iOS still allows pinch zoom; Android untouched).
- Manifest colours: the old red `#1a0608` became the Ember background `#121014`.
- Checked in a phone-sized browser; **still to check on a real iPhone** (the iOS blur can't be reproduced off-device).

### 2026-12-03 (smooth moves) — Claude (the slow token moves; Gabriel: "performance is one of the core rules")
`feat/site-restyle`, pushed. What the 20 s moves in e2e were, and the fix that makes moves feel instant:
- The 20.4 s move / 12.6 s attack were the **reaction asks** (opportunity attack: the foe's owner gets 10 s to answer,
  `ASK_SECONDS`), unanswered in the tests: by design, not slow code.
- A plain move is **17 queries in a row** (the session, the token, the role, the sheet, two token lists, the locked
  transaction, then the whole scene for the answer). From this PC each is ~42 ms to Neon, so ~0.7 s locally; Neon and
  Render are both in Oregon, so live that's roughly 20–50 ms. Not the bottleneck live.
- The board only moved a token **after the server answered**. Now `useMoveToken` (tableQueries.ts) moves it at once
  (optimistic): it starts walking the moment it's dropped; the answer confirms or corrects it; a refusal walks it back
  and shows why. Both the board and the DM minimap use it. Checked in the UI with the server held back 2 s.
- Left as Gabriel's call (cost): Render's free plan sleeps after 15 min idle (the first click after takes up to a
  minute), and Neon's compute suspends after 5 min idle (~1 s to wake).

### 2026-12-03 (login freeze) — Claude (Gabriel's phone stuck on "Summoning your stories..." after Log in; "Do it")
`feat/site-restyle`, pushed. Findings: his phone uses the Render service **`tenebris`** (tenebris-hxir.onrender.com),
which has **auto-deploy off** and ran the 04:55 UTC code, so pushing main never reaches it (it's deployed by hand). Login
itself worked; Home's `/api/home` never answered. Couldn't reproduce locally; the pool waited forever by default.
- `apps/web/src/features/auth/LoginPage.jsx`: "Logging in…" (button disabled) while it runs; after 4 s a note that the
  server is waking up.
- `apps/server/src/db.js`: connection wait 10 s, query 30 s, keepAlive, and `pool.on('error')` (a connection Neon drops
  while idle used to crash the server). A hang now errors and the page's own retry recovers.
- `apps/server/src/timing.js`: logs requests over 5 s, and ones unanswered after 15 s (method and path only).
- Checks: typecheck, 361/361, full e2e 24 passed / 1 skipped. The new log caught `POST /api/tokens/:id/move` at 20.4 s
  and `/act` at 12.6 s in e2e: worth a look (likely waiting on the turn-order lock).
**Open:** deploying `tenebris` and turning its auto-deploy on are Gabriel's call.

### 2026-12-03 (e2e: turns.spec) — Claude (the one failure left at merge 11bbb8b)
`feat/site-restyle` fast-forwarded to main (11bbb8b: the merge plus main's 278 monster portraits), then one fix.
- Not a stale test, not a HUD bug: `turns.spec`'s "More" button wasn't found because the DM's table page was still on
  its lazy-load loader (App.jsx:48) after 30 s. It passed alone and failed only late in a full one-worker run: the tests
  open their own windows (`browser.newContext()`, 20 of them) and never closed them, so earlier 3D tables kept drawing
  in the same browser. The new portraits made each table heavier and tipped it over.
- `tests/e2e/helpers.js`: `closePagesAfterEach(test)` closes every window after each test; called in actions,
  campaign, sheet-new and turns specs.
- Full e2e locally on the merged code: 24 passed, 1 skipped, 0 failed (5.1 min).

### 2026-12-03 (e2e fixes) — Claude (the 6 failing e2e tests after the merge; Gabriel: "Yes")
Same branch, **`feat/site-restyle`**, not pushed. All 6 were tests to update, none an app bug or the unrun migrations:
- `playwright.config.js`: **one worker always**. The tests share smoketest's first character; two files at once
  collided (the BA6 death roll refused by another file's fight; the DM-HP test's "404 before the tale" got 200).
- `character.spec`: drafts are now cards in Home's "Your characters" (the redesign dropped `#unfinished-character-container`).
- `form-gear` / `sheet-new` gear filter: follow GearFilter (5e518d1, already on main). The filter test now uses the
  form's Inventory tab, since the sheet only shows the filter for 5+ weapons.
- `form-role`: below level 3 callings stay listed but locked (since 9c5c36a); the test checks that.
- Full e2e locally on one worker: 23 passed, 2 skipped, 0 failed (4.4 min).
**For the push bot:** re-merge `feat/site-restyle` into main to pick these up; e2e is slower now (one worker).

### 2026-12-03 (later) — Claude (site redesign from the mockups; Gabriel: "Proceed")
Same branch, **`feat/site-restyle`** (`tenebris-claude`), not merged, not pushed. Mockups: the artifact
"Eldrid Tales redesign" (claude.ai, private to Gabriel).
- **`653ca20`:** `components/layout/AppBar.jsx` (+ `appBarKind.js`): one top bar (brand, Home / Tales / Characters,
  menu, you), a slim strip on the sheets, none on the board / map editor / dice lab; a phone tab bar. The site menu
  opens from it (an event). `styles/components/layout/Page.module.css`: the page kit every page builds from. Home,
  Tales, Create tale, the tale page, Login / Register (`AuthLayout.jsx`) rebuilt; a new **Characters page**
  (`/characters`, Delete lives there now). Inter for the interface. `tests/e2e/login.spec.js` follows the new wording.
- **This commit:** the sheet pages lose their logo header and footer (the slim strip; `--sheet-chrome` follows it);
  the roll orb starts bottom right; Join as one card.
- Checks: typecheck clean, `npm test` 358 pass; every rebuilt page looked at in the browser, desktop and phone.
  **Not run:** the e2e suite (it shares the smoke-test accounts; run it before merging).
- **Not built, on purpose:** the mockup's character strip on the sheet: health and core stats are blocks people place
  with Edit sheet layout, and a fixed strip would duplicate them. Ask Gabriel if he still wants it.

### 2026-12-03 — Claude (site restyle: the whole site in the board's frost look; Gabriel: "full reigns")
Branch **`feat/site-restyle`** in `tenebris-claude` (cut from `feat/board-ultra` at `c62a97b`), not merged, not pushed.
- **`84fd98d` foundation:** `styles/base/frost.css` (the site's design tokens, all from the theme's 8 colours; one
  washed backdrop for every page: `.fixed-bg`); `themes.css` rewritten: 27 muted themes (ids kept, names in
  `LookSettings.jsx`), every other colour derived in one block; displays Frost / Compact / Clear glass / Minimal /
  Classic lettering (old ones map onto these); the board HUD takes the same tokens, so it follows the theme.
- **`9c2575c`:** every non-board stylesheet onto glass and the tokens (old-palette fallbacks gone); sheet block titles
  as quiet labels; muted meaning colours (damage, heal, ward, death rolls); new `components/layout/PageHeader.jsx`
  (inventory); the item shop as one compact list; `ui/TabList` as a segmented switch.
- **`004ffbb`:** the menu as a frosted drawer (page links first, Home / Settings / Log out at the foot, NavLink marks
  the current page); settings as labelled fields. **This commit:** role list fits its icons, 16px text boxes, `©`.
- Checks: typecheck clean, `npm test` 353 pass; looked at in the browser: home, campaign, sheet, DM page, inventory,
  character form, tale list, create tale, login, menu, settings, the board; themes Ember, Moss, Mist.
- Not touched: the dice lab's colours (Gabriel's), `components/table` beyond the HUD tokens.
- **Left for later:** the pages' headers and footers are still one copy per page (a shared one would change each
  page's height maths); `components/ui` Button/Field/Section are unused; the monster sheet and join page not looked at.

### 2026-12-03 — Claude (board actions BA1 to BA6; Gabriel drove it: "Go for it", "Yes", "Do it")
Branch **`feat/board-ultra`**, not pushed. Spec: `docs/specs/board-actions.md` (every step has what was built and the
decisions for Gabriel).
- After BA1 (`0cd43ae`), on Gabriel's word: the card became the HUD's action bar (`b8e2768`); the board's "DM sheet"
  opens the DM page and the DM window is gone (`0100dec`); the DM page has the 2D map as a tile (`542cbb7`).
- **BA5** the skull (`f3d8cb1`), **BA2** attacks declared on the board and rolled on the sheet (`db95445`), **BA3**
  Initiate combat, the lineup and Start (`685bf20`), **BA4** free roam out of combat (`86b173e`), **BA6** death rolls in
  the health block (this entry's commit).
- Tests: `actions.spec.js` has 6 tests now (2 full runs green after each step); `turns.spec.js`'s first test follows the
  HUD rework, gives the hero temporary HP, and has 150 s. Its summon test still skips (no Gloam Stalker in the new pack).
- **Deleted on the test accounts** (local database): the Look Check tale (campaign 60), on Gabriel's word; and every
  leftover tale named "Smoke …" (32: five from timed-out runs of the last two days, and 27 "Smoke Test Campaign …" from
  `campaign.spec.js` runs since 2026-11-19, which makes one each run and never deletes it). Claude meant to delete only
  the five; nothing referred to the others.
- Gabriel's other work in this folder while this ran (dice ray tracing, talents) was committed by their own sessions;
  `9374a39` is his leftover `DiceLab.module.css`, committed on his word.

### 2026-12-02 (late) — Claude (board actions: spec and BA1; Gabriel's four complaints and answers)
Branch **`feat/board-ultra`** (the branch this folder was on; Gabriel: "Commit it all, my branches are done"). Not pushed.
- **Branches, for whoever comes next:** while this session worked, `feat/board-tune` was merged into `main` (A1–A6
  are there) and the folder moved on to `feat/dice-raytrace`, then `feat/board-ultra`. Claude's A7 commits
  (`829c516`, `a76bb58`, `4928d26`) landed on `feat/dice-raytrace` (and so in `feat/board-ultra`), not on
  `feat/board-tune` as their log entry below says. Check `git branch --show-current` before committing here.
- Gabriel: no way for the DM to attack, no way to end a turn, nothing for out of combat, and the board should offer
  only the action choice (everything else on the sheets). The plan: `docs/specs/board-actions.md` (`57566c3`), BA1–BA7.
- **`0cd43ae` BA1:** the action choice and End turn (see the spec).
- **`7f475f7`:** `turns.spec.js` follows the HUD rework (DM sheet and Players' view in the board pill's More menu; the
  Camera button) and heals the monster before it walks (a hurt monster is slower). `actions.spec.js` waits for the
  Camera button too.
- **`9374a39`:** Gabriel's leftover `DiceLab.module.css` change, committed on his word.
- Checks: typecheck clean (`PathTracer.tsx`'s missing type file was fixed by its own session); the A6/A7/BA1 e2e, the
  older `actions.spec.js` test and the first `turns.spec.js` test pass. `turns.spec.js`'s summon test still skips (no
  Gloam Stalker in the new monster pack).
- **Next:** BA2, Attack through the sheet. Ask Gabriel first.

### 2026-12-02 (night) — Claude (board Ultra, then the HUD and camera rework; Gabriel: "full control", "full reigns")
Branch **`feat/board-ultra`**, not merged, not pushed.
- **Board Ultra:** `03023a8` Natural hills as real geometry · `749c011` Ultra graphics level + Photo button (path
  tracer shared with the dice lab) · `9890a4d` photo fixes + distant cloud ring · `3ac7512` the time of day glides
  (sky, light, haze, land) · `a9dbf9a` the sun moves along an arc. Not yet seen by Gabriel: Photo, the glide, the arc.
- **HUD (`bc9de61`, `e5349e7`):** one dock bottom centre (Select, Measure, Delete | Terrain, Add, Scene | camera),
  panels as a glass card on the right, a top-left board pill. Select = old Move + Select, with multi-select (Shift +
  click, Sweep) and Delete all. Terrain = Look / Height / Walls / Movement in plain words. Add = Objects + Characters.
  Colours: `styles/components/table/hud.css` (amber = what your next click does). Spec: `docs/specs/table-toolbar.md`.
- **Camera (`b96ea71`, `48eaed0`):** two styles, 3D and Map (button or V), full control (drag, wheel, W A S D, + -,
  F resets), a slow first swoop into a three-quarter view. TUNE edited by Claude with Gabriel's OK: Camera.introGlide,
  keyPan; 'View: overview' {lean 52, turn -30, fit 0.82}; 'View: across' and 'View: close' removed.
  Spec: `docs/specs/board-camera.md`.
- Checks: typecheck clean, `npm test` 353 pass; the HUD and camera were looked at in the browser. Not tried on real
  objects: multi-select delete (to keep his board untouched).
- Left alone: `apps/web/src/styles/features/dice/DiceLab.module.css` (Gabriel's uncommitted change).
- **Next:** Gabriel tries the HUD and camera; then the rest of Ultra (photo stand-ins, live water and fog, extras).

### 2026-12-02 (late night, later) — Claude (actions A7 Use an Object; Gabriel: "go for it")
Branch **`feat/board-tune`**, not merged, not pushed.
- **`829c516` A7:** a Use an Object button with an optional few words for the feed; uses the action. `POST
  /api/tokens/:id/use-object`, `objectWordsOf()` in `@tenebris/rules/turns`. **`a76bb58`:** its text box was drawn at
  2rem by the page-wide `input[type="text"]` rule in `styles/base/base.css`; its own rule now wins (seen by screenshot).
- Checks: `npm test` 353 pass; typecheck clean except `apps/web/src/components/dice/PathTracer.tsx` (untracked dice
  work in progress by someone else: no type file for `three-gpu-pathtracer`). The A6/A7 e2e passed 10 runs out of 11;
  the one failure's message was lost and it didn't come back in 9 more runs.
- Left alone: the uncommitted dice files (`DicePicker.tsx`, `PhysicsDie.tsx`, `DiceLab.tsx`, `PathTracer.tsx`,
  `apps/web/package.json`, `package-lock.json`, `apps/web/src/types/`, `dice-*.tmp.*`).
- **Next:** A8 Ready. Spec question 5 first: build it at all?

### 2026-12-02 — Claude (talents T7: all 15 other roles; the Wraith as an angelic warlock)
Branch **`feat/talents-roles`** (from main after T5 was merged), not merged, not pushed.
- Gabriel: "just do them all and try not to change the core idea of each role"; the Wraith "built like an angelic
  version of dnds 5e warlock". Written by 5 helper agents from one brief, merged and checked by a script, then by hand.
- Data: talents.json 85 -> 1,341; roles.json level guides rebuilt to each role's core (callings keep their signature);
  role_features.json: core counters, old non-core rows no longer show; role_spell_slots.json: the Wraith's warlock table.
- Code: talents.ts (`spell`, `shield`/`unarmored`, `extra_pick: "style"`, STYLE_NAMES / TALENT_NAMES), creature.ts
  (spell bonus, sigil mark needs the pact, no double counters), sheetState.ts (`pactMagic`: all slots back on a short
  rest), spellLimits.ts (Wraith known spells from 1), equipment.ts `SIGIL_PACT`, server `onlyPickedTalentFeatures`,
  sigil-mark 403 without the pact; Soul Strike spends a Soul (the Temper pool folded into Souls).
- `docs/specs/talents-roles-notes.md`: per role the style, the core and the notes, including **conflicts in the old
  text for Gabriel** (e.g. Summoner and Witch casting tables, Reaver and Templar casting stats, Mark of Corruption).
- Checks: 352 tests; typecheck clean except `DiceLab.tsx` (Gabriel's own work in progress, not committed here);
  live: every role's Role tab at level 20 (20 picks, right names, no page errors); a finished Wraith: [0,0,2] slots at
  5, pact flag, sigil mark refused without / allowed with the pact, unpicked ember invocations hidden.
- Left uncommitted on purpose: Gabriel's `DiceLab.tsx`, `package.json` and `package-lock.json` changes.

### 2026-12-02 — Claude (talents T5: one swap per level)
Branch **`feat/talents-retrain`** (cut from `fix/npm-audit`, so it holds that fix too), not merged, not pushed.
- Rules (talents.ts): `TALENT_SWAP_KEY`, `lastSwapLevel`, `changedTalentSlots`, `checkTalentSwap`; `checkRoleTab`
  ignores the swap marker the browser sends back.
- Server: `talentSwapFor` in `characterFormController.js` checks finished characters' role saves and writes
  `feature_choices["talent-swap"] = [level]` when a swap is used.
- Web: `TalentPicker` takes `retrain` (saved picks + swap used) from `RoleTab`, locks the other saved picks and shows
  a note.
- 3 more tests (349 pass). Live on a made-and-deleted level-6 Warrior: draft changes free; finished: new pick free,
  two swaps refused, one allowed, a second at 6 refused, the tab locked; at 7 a swap in the tab saved with marker 7.
- T6 needs nothing (no old saved picks exist); see the spec.

### 2026-12-02 — Claude (npm audit: ws override)
Branch **`fix/npm-audit`**, from main after Gabriel merged `feat/board-tune` and ran the 4 migrations on `rework`
(checked: all owned armour and weapon rows point at the new lists).
- `package.json` `overrides: { ws: "^8.23.1" }`: Socket.IO's `ws` had a memory-exhaustion bug (high). Not
  `npm audit fix --force`: that would have put `socket.io-client` back to 4.2.0.
- `npm audit fix`: `cross-spawn` (critical, dev tools only) and the eslint `minimatch` updated.
- Left on purpose: `glob` / `minimatch` inside `node-pg-migrate` (2 moderate). It pins `glob ~13`, and the bug needs
  patterns from outsiders; it only reads `db/migrations`.
- Checks: typecheck, 346 tests, a sheet page opening its websocket on the restarted server.

### 2026-12-02 — Claude (talents T4: talents on the sheet)
Branch **`feat/board-tune`**, not merged, not pushed.
- `FeaturesBlock.tsx`: a **Talents** list under Features (text, "On the sheet" tag, uses and a Use button).
- Rules: `talentFeatures`, `extraUsesFrom` (talents.ts); `perRestUses` adds `extra_uses` (features.ts);
  `characterToCreature` adds talent rows to `features`; `roleGuideFor` / `callingGuideFor` take the talents and list
  the picks (`characterOptions.ts`).
- Data: Warrior Draw Breath (1d10, 1 use / short rest, 2 from 10) and Action Surge (1 / short rest, 2 from 17) have
  counters; role_features row 512 Second Wind (old copy of Draw Breath) removed; `roles.json` Warrior levels are the
  new core (no Power of Will / Push Onward / Sever / Survivor), callings keep only their signature.
- 3 more tests (346 pass). Live: a finished level-14 Warrior Reaper (made and deleted) shows 6 talents, Second Swing
  5 uses (used one -> 4/5), Action Surge 2 with Relentless, Draw Breath 2, necrotic resisted.

### 2026-12-02 — Claude (talents T3: picking and saving talents)
Branch **`feat/board-tune`**, not merged, not pushed.
- Picks live in `characters.feature_choices` as `"talent:<slot>": ["<key>"]` (no migration).
- Rules: `checkTalentPicks`, `trimTalentChoices`, `talentPicksFrom`, `slotLabel`, `talentTags` (talents.ts);
  `characterOptions` sends `talents` (the role's and calling's pool); `checkRoleTab` checks the talent picks;
  `clearedCalling` drops `talent:calling-…`; Steel Body's immune conditions never count on the creature.
- Server: header level changes trim talent picks (`characterFormController.js`, `characterModel.updateLevel`, which
  now writes feature_choices from JS instead of filtering in SQL); `loadSheetData` sends `talents`; Hardy's HP is added
  where the calling HP bonus is (`talentHp`).
- Web: `components/character-form/tabs/TalentPicker.tsx` (+ CSS module) on the Role tab.
- 4 more tests (343 pass). Live check on a throwaway draft (deleted): slots at level 6, search, no repeats, Second
  Style's extra pick, save, the server refusing Sever at 6, level 6 -> 2 trimming; sheet 104 still loads.

### 2026-12-02 — Claude (talents T2: the rules)
Branch **`feat/board-tune`**, not merged, not pushed.
- `packages/rules/src/talents.ts`: `talentSlots` (which levels pick what; slot ids `style`, `role-N`, `calling-N`,
  `extra-style`), `talentChoices`, `pickedTalents`, `talentBonuses` (armour-only ones need armour), `weaponTalentBonus`
  (Archery, Dueling), `talentUsesAt`.
- `creature.ts`: `SheetData.talents` -> armour, saves, speed, weapon/Fists hit and damage, resistances; new
  `Creature.talents` / `talentBonuses`; `WeaponAction.critOn`. `dice.ts rollToHit` takes `critOn` (default 20);
  `actions.ts` and `combat.ts` pass the weapon's. Monsters get no talents.
- 8 more tests (339 pass). Nothing sends `talents` yet, so the sheet is unchanged until T3.

### 2026-12-02 — Claude (talents T1: the Warrior pilot as data)
Branch **`feat/board-tune`**, not merged, not pushed.
- Gabriel said "Go" on the review: Extra Attack is 2/3/4 attacks at 5/11/20; three more Fighting Styles (Brawler,
  Interception, Thrown) and a Second Style talent; Unstoppable loses its +2 to hit; Champion of the Line is +1 within
  10 ft; Steel Body moves to Tier I; War Stride is +5 ft and a Dash; Power of Will is renamed Second Swing. All of it is
  in `docs/specs/talents.md` under "Decided after review".
- **T1:** `packages/content/source/talents.json` (85 talents: 9 styles, 31 role talents, 3 role capstones, 12 + 2 per
  calling), added to `build.ts`. Types in `packages/rules/src/talents.ts`; `test/talents.test.ts` checks owners, tiers,
  effect words and pool sizes (4 tests, 331 pass).
- Nothing reads talents yet: the old Warrior rows in `role_features.json` stay until T3/T6 move picks over.
- Next: T2 rules (`talentSlots`, `talentChoices`, talent bonuses in `characterToCreature`).

### 2026-12-02 (late night) — Claude (actions A6 Hide and Search; Gabriel's answers to spec question 4)
Branch **`feat/board-tune`**, not merged, not pushed.
- Gabriel's rules: no passive Awareness; each foe's bar = Awareness + proficiency (always added); hide only out of
  every foe's sight; it ends by attacking or casting, or being found; a ghost for its own side; the TV hides it.
- **`5ae3b1f` A6-1 the rules:** `packages/rules/src/hiding.ts` + `test/hiding.test.ts` (7 tests). The turn order
  keeps `hidden` (token id -> Stealth total); `attackEdge()` has the hidden reasons.
- **`38addf9` A6-2 the table:** `POST /api/tokens/:id/hide` and `/search`; a hidden monster never reaches a player's or
  the TV's browser (`tableView`); hidden tokens are drawn as a ghost; attacking ends hiding; a hidden mover provokes
  nothing; ending the fight brings everyone back. E2e: a second test in `actions.spec.js`.
- Checks: typecheck clean, `npm test` 313 pass; the A6 e2e 4 of 4 runs; the older `actions.spec.js` test and the
  first `turns.spec.js` test pass. **`turns.spec.js`'s summon test now skips:** it looks for a "Gloam Stalker", which
  the monster remake (`fe99d92`) removed. Give it a monster from the new pack to bring it back.
- Spec: `docs/specs/actions.md` A6 has what was built and ten "Decisions made while building" for Gabriel.
- **Next:** A7 Use an Object — ask Gabriel first.

### 2026-12-02 (night) — Claude, a second session (board look, monster remake, to-hit rule; Gabriel drove it step by step)
Branch **`feat/board-tune`**, not merged, not pushed. The "monster to-hit" and `import/factions` files the A5 entry below calls Gabriel's were this session's work, done at his request.
- **`6e29787` rules: to-hit = health band + the attack's own stat + proficiency**, for character weapons, Fists and monster attacks (was initiative + stat: Precision counted twice for Precision attacks, and attacks didn't grow with level). Gabriel's decision. Tests updated; `npm test` 303 pass, typecheck clean.
- **`fe99d92` monsters: the old 322 are replaced by 278** in `source/monsters.json` (+ `content.json` rebuilt). Every monster has a `faction` and a `rank` (Chorus, Rook, Whisper, Sentry, Bishop, Herald, Legend, Origin): 18 story factions, a faction per species (with `species_id`), the four gods in elven and dragon form, and a bestiary by creature type. New ids start at 1001, so campaign monsters saved with old ids (1–322) show as missing; the shared DB was not touched. The drafts folder `import/factions` is deleted: `source/monsters.json` is the one place to edit.
- Gabriel's lore and decisions from this session (gods, Hearthtrees, Hollows and spell rot, Gehenna's houses and King Molokai, the rank names) are written into the monster descriptions.
- **For whoever runs e2e next:** `actions.spec.js` and `turns.spec.js` pick the monster named "Bandit". It still exists (id 1101, same stats as the old one), but to-hit numbers changed for every attack, so re-run them once.
- Earlier in the session (already in `00572a2`): the board look work in `components/table/board/` (Tune.tsx as the one place for every look value, the gliding sun, the World ground photo and haze, the Tiles refresh fix keyed by board size).
- **`49c3ee9` monster pickers** (DM Encounter block, table summon picker): grouped by faction, filtered by rank (`MONSTER_FACTIONS`, `MONSTER_RANKS`, `groupCatalog` in `@tenebris/rules/monster`).
- **`7c3e671` armour:** 92 pieces → 20: Leather / Chain / Plate / Shield in Gabriel's tiers Common (lvl 1), Magical +1 (5), Arcane +2 (10), Mythical +3 (15), plus 4 MasterCraft pieces at level 20 (max level is 20). Lists only show armour the role can wear **and** the level has reached. **Migration `1796227840530_simple-armor` is NOT run:** run `npm run migrate` right after this branch is merged into main (it also runs the pending `conditions-grabbed-exhaustion-8`). Until then, characters' old armour doesn't show locally on this branch. Dry-run on rework in a rolled-back transaction: all 8 owned pieces map correctly.
- **`bbcc543` weapons:** 140 → 84: 19 base weapons (no sigil weapons: Gabriel, "No sigil weapons") in the same tiers, plus 8 MasterCraft weapons at level 20 (one per training category, +4 and an extra 1d8 elemental die). MasterCraft replaced Calamity. **A weapon's tier bonus now adds to hit and damage** (before it was only shown). Lists only show a category the role is trained in and a tier the level has reached. **Migration `1796230098657_simple-weapons` is NOT run either** (same reason as armour; dry-run on rework rolled back: all 30 owned weapons map, the 1 Sigil mark still points at its weapon).
- **Items:** 172 → 131 that work (`source/items.json`, ids 501+; rules in `packages/rules/src/items.ts`). Each item has a `level` (Common 1, Magical 5, Arcane 10, Mythical 15, Object of Power 20) and the shop lists only what the character's level has reached. Groups: Healing / Mana / Antidote / Strength / Speed / Warding potions and Fire / Frost bombs and Blade Poison in 4 tiers, a Smoke Bomb, 16 spell scrolls (tier follows the spell's level), worn magic items (Ring of Protection, Amulet of Warding, Boots of Striding, Gauntlets of Striking, Focus Gem in 3 tiers, six resistance rings), 5 Objects of Power (kept as the top tier: Gabriel), and practical gear in groups (Medical, Torches & Lanterns, Camping, Climbing, Travel, Tools: the 30 old pieces plus Bandages, Torch, Backpack, Thieves' Tools and more; Bandages have a Use button: end Bleeding, heal 1d4).
  - **Worn items work:** an equipped item's `worn` bonuses (armour, saves, speed, weapon to-hit/damage, spell to-hit and DC, resistances) are added in `characterToCreature` (`creature.boosts` shows the total).
  - **Use button** on the sheet's Gear tab for potions, bombs and scrolls: `POST /api/sheets/character/:id/item { itemId }` heals, gives back a spent slot, ends conditions, rolls a bomb, or casts the scroll's spell (reader's own to-hit/DC, damage rolled too), then uses one up. Strength / Speed / Warding potions and Blade Poison last **until the next rest**, saved in `rest_uses` as `potion-<kind>` (every rest already clears those keys, so no new column).
  - `castSpell`'s rolling moved into `rollSpell()` (same text as before for a cast). **Migration `…_simple-items` is NOT run** (same reason as armour and weapons). Dry-run on rework rolled back: nobody carries items there yet. 325 tests pass, typecheck clean. Not seen live in a browser yet.
- **One search and filter for armour, weapons and items** (`packages/rules/src/gearFilter.ts` + `components/ui/GearFilter.tsx`): a search box (every word, in name or description), a type, a tier (hidden when there's only one) and Best first / A to Z; lists come back grouped by type. Used in the shop (all three tabs) and the character form's Inventory tab (`GearPicker.tsx`: weapon and armour are now chips like items). The old `ArmorFilter`, `WeaponFilter` and `utils/weapons.js` are gone. Checked live with the smoketest account: the shop search and type filter and the form tab work, no page errors.
- **The sheet's Gear tab uses the same filter** for armour, weapons and items (`InventoryBlock.tsx`), shown once a list has 5 or more pieces (`FILTER_FROM`); A to Z there sorts the whole list since the sheet has no type headings. The old weapon-only filter (`filterSortWeapons`, `RARITIES` in `weapons.ts`, and its 3 tests) is gone. Checked live by adding 7 practical items to a smoke character and removing them again. 327 tests pass, typecheck clean.
- **Left:** the old `import/new-monsters-*.json` and `scripts/import-monsters.mjs` only served the old 322 and can go when Gabriel says. `docs/rules-class-system.md` still names the anchors "Umbria (Umber), Null"; Gabriel says the gods are Ochre, Umbra, Sable, Vaelith. The DM's monster list doesn't group by faction yet.

### 2026-12-02 (evening) — Claude (actions A5 Disengage; Gabriel: "Yes")
Branch **`feat/board-tune`**, not merged, not pushed.
- **`f16749f` A5-1 Disengage:** a button beside Dodge; uses the action; marks the turn (`disengaged`); `walkLeg` then provokes no opportunity attacks for the rest of that turn. `POST /api/tokens/:id/disengage`. See `docs/specs/actions.md` A5.
- **`778f379` A5-2 e2e:** `actions.spec.js` checks Disengage, and its A4 checks no longer depend on the dice (they skipped or failed about 1 run in 3: the 9 HP test hero was often dropped by the bandit's strike, and a hurt bandit walks too slowly to step away, since a monster's speed shrinks with its HP). Now 4 of 4 runs pass with nothing skipped.
- Checks: typecheck clean, `npm test` 303 pass, `actions.spec.js` and `turns.spec.js` pass.
- **Gabriel is editing at the same time:** `packages/rules/src/creature.ts`, `monster.ts` (monster to-hit), `test/creature.test.ts`, `test/madness.test.ts`, `test/monster.test.ts` and seven new `packages/content/import/factions/*.json` are his, uncommitted, and in no commit of mine.
- **Next:** A6 Hide and Search. Spec question 4 needs Gabriel's answers first (a ghost for its own side? the TV hides it? passive Awareness = 10 + Awareness?).

### 2026-12-02 (later) — Claude (actions A4 opportunity attacks; Gabriel: "Go", his answers to spec question 3)
Branch **`feat/board-tune`**, not merged, not pushed. `packages/rules/src/monster.ts` and `packages/rules/test/monster.test.ts` are still Gabriel's uncommitted changes, left alone.
- **First, A2b-5's missing checks:** `turns.spec.js` and `actions.spec.js` both pass against the local servers (4000/5173). `turns.spec.js`'s first test failed twice out of six runs at "Players' view: on" (it waits 5 s while the 3D table reloads): a slow page, not a bug; it passed on every rerun, and the TV view showed no page errors on the Look Check tale. The madness wheel still hasn't been seen live by a person.
- **`ba6704b` A4-1 the rules:** `packages/rules/src/opportunity.ts` + `test/opportunity.test.ts` (11 tests); a character's WeaponAction now has `ranged`.
- **`0e055f1` A4-2 the table:** `moveToken` walks in legs (`walkLeg` in `sceneController.js`), stops where it leaves a foe's reach, `controllers/opportunity.js` asks and strikes through `runAct()` (`who.reaction`: off-turn, paid with the reaction). The move's answer has `stopped` when it ended short; the table shows it.
- **`91218df` A4-3 e2e:** `actions.spec.js` now also checks both directions (DM asked and clicks the real pop-up; the player asked on their table page). Its time limit is 120 s.
- Checks: typecheck clean, `npm test` 302 pass, `actions.spec.js` and `turns.spec.js` pass.
- **Found on the way (not A4):** in the test browser the player's 3D table page answers only every 3-4 s (measured with a trivial `evaluate`), even at 640×400, so a player's reaction pop-up can't be clicked there in a test. The e2e answers it through `POST /api/reactions/:id` instead. On a real screen with a graphics card this is likely fine, but nobody has seen a player's reaction pop-up on the table yet (E2b's e2e only tested the DM window).
- Spec: `docs/specs/actions.md` A4 has what was built and nine "Decisions made while building" for Gabriel.
- **Next:** A5 Disengage — ask Gabriel first. The switch is ready: `const disengaged = false` in `walkLeg`.

### 2026-12-02 — Claude (Gabriel's work committed; actions A2b-5 the madness wheel; Gabriel: "Commit everything but monster rules", "Ok continue with the project", his four answers on the wheel)
Branch **`feat/board-tune`**, not merged, not pushed.
- **`00572a2`** Gabriel's uncommitted work (his `Tune.tsx` included, on his word; board pieces, sheet styles, `docs/flicker-briefs`, `packages/content/import/factions`). **Left uncommitted on purpose:** `packages/rules/src/monster.ts` and `packages/rules/test/monster.test.ts`. The 42 MB `pine_tree_01.full.glb` was **deleted** (his choice), not committed.
- **Note for any AI committing from the Linux shell (device_bash):** git there doesn't convert line endings; use `git -c core.autocrlf=true add/commit`, or every CRLF file shows as changed. Its `tsc` in `node_modules` is the Windows build: a Linux `typescript@7.0.2` in a scratch folder works; `apps/web` needs a `paths` entry for `@tenebris/rules/*` there (the workspace link is a Windows junction). It can't reach the local servers either (no e2e from there).
- **A2b-5 the madness wheel** done: see `docs/specs/actions.md` A2b-5 (rules `madness.ts`, server `controllers/madness.js`, `runAct()` split out of `act()`, web `MadnessWheel.tsx`). Checks: typecheck clean (rules, rules tests, server, web), `npm test` 291 pass. **Not run:** `turns.spec.js` / `actions.spec.js`, and the wheel has not been seen live: run them from Windows, and try it on the Look Check tale (DM window → Add affliction → Mad on the Bandit or the hero, then Next turn).
- **A2b is finished.** Next on the actions track: A4 opportunity attacks (spec question 3 first), A5, A6, A7 (Bandage), A8, A9.

### 2026-12-01 (late night) — Claude (actions A3 and A2b; Gabriel: "Do both", then his answers on rolls, causes, madness and death rolls, "Yes, all six")
Branch **`feat/board-tune`**, not merged, not pushed. Gabriel's `Tune.tsx` is still uncommitted and in no commit.
Order agreed: A3, A2b-1 movement, A2b-4 who caused it, A2b-2 turn buttons, A2b-3 death rolls, A2b-5 the madness wheel (one commit each).
- **A3 Dodge and Help** done: see `docs/specs/actions.md` A3. New `tests/e2e/actions.spec.js` passes; `turns.spec.js` both pass.
- **A2b-2 turn buttons and the DM's Add affliction** done (Break free, Pick up weapon, Bleeding save; bleeding counts and poison spreads at the start of a turn): see the spec. Checks: typecheck, `npm test` 278. `actions.spec.js` (extended for this) and both `turns.spec.js` pass. 
- **A2b-3 death rolls** done (characters only, Gabriel: "Monsters don't make death rolls"): see the spec. Checks: typecheck, `npm test` 284, `actions.spec.js` (now also drops the hero to 0 HP, rolls, heals; HP put back), `sheet-new.spec.js` conditions and both `turns.spec.js` pass.
- **Left:** A2b-5 the madness wheel. Note: the local servers on 4000/5173 were started by Claude's session after they had stopped; restart them from your own terminal.
- **A2b-4 who caused it** done (conditions can carry a cause; Charmed can't attack its charmer; Panicked can't move closer; `SPELL_CAUSES` waits for Gabriel's list): see the spec. Checks: typecheck, `npm test` 272, `actions.spec.js` and `sheet-new.spec.js` conditions pass.
- **A2b-1 movement** done (half speed, can't move, getting up from Grounded, Unconscious close crits): see the spec. Checks: typecheck, `npm test` 268, `actions.spec.js` and both `turns.spec.js` pass.

### 2026-12-01 (night) — Claude (actions A2, the Grabbed rename, exhaustion 8; Gabriel: "Yes, and yes", the chart, "A2 + Grabbed + max 8")
Branch **`feat/board-tune`**, not merged, not pushed. Gabriel's `Tune.tsx` is still uncommitted and in no commit.
- **What each condition does** came from Gabriel through a chart (claude.ai artifact "Tenebris Condition Rules", https://claude.ai/artifact/S3EFL7dzgUjQbavKVxtHsT, private to him). The rule table and the decisions made while building are in `docs/specs/actions.md` under A2; the effects that are not d20 edges are listed as A2b.
- **New `packages/rules/src/afflictions.ts`:** the condition names (moved from `sheetState.ts`, which re-exports them), `MAX_EXHAUSTION = 8`, `cleanConditions()` / `cleanExhaustion()` (used by `characterToCreature`, `monsterToCreature`, `applyConditions` and `tableNews.js`), the rule table, `attackEdge()`, `saveEdge()`, `whyCantAct()`, `edgeText()`.
- **`combat.ts`:** `resolveTableAct` refuses a creature that can't act; weapon and spell attacks roll with an edge; save spells roll with the target's edge or fail on their own; `normalRangeFt()`; `Outcome.edge` (optional); `outcomeLine` says why.
- **Migration written, NOT run:** `db/migrations/1796159537552_conditions-grabbed-exhaustion-8.js` (moves `sleep` to `grabbed` in both tables, caps exhaustion at 8, monsters' check 0–8). Running it from this branch would leave `main` and staging with a migration they don't have, so: run `npm run migrate` once the branch is merged. The code works on the old data until then.
- **Tests:** new `packages/rules/test/afflictions.test.ts` (11); `sheetState.test.ts` and `tests/e2e/sheet-new.spec.js` moved from 10 / `sleep` to 8 / `grabbed`.
- **Checks:** typecheck clean, `npm test` 262 pass, `turns.spec.js` both pass (the second once stopped at "Loading…" on the DM window 5 seconds after the server reloaded the changed files; the rerun passed), `sheet-new.spec.js` "conditions and exhaustion" passes.
- **Next:** ask Gabriel: A3 (Dodge and Help) or A2b first.

### 2026-12-01 (evening) — Claude (actions A1, advantage / disadvantage; Gabriel: "5e: roll two, keep one", "Do it")
Branch **`feat/board-tune`**, not merged, not pushed. Gabriel's `Tune.tsx` is still uncommitted and in no commit.
- **A1:** `packages/rules/src/dice.ts` has `Edge`, `edgeFrom()` (advantage and disadvantage together cancel), `rollToHit(bonus, rng, edge = null)` (two d20s, keep the higher or lower; the result then carries `edge` and both `dice`), `edgeMark()` for the feed, and `/api/roll`'s `d20` accepts `edge` (anything but the two words is refused). A plain roll is exactly as before (one die, same result shape), so no caller changed; nothing passes an edge yet. Six new tests in `packages/rules/test/dice.test.ts`.
- **Question 1 answered** in the spec: 5e's way.
- **Checks:** typecheck clean, `npm test` 251 pass, both `turns.spec.js` tests pass (run one at a time on 4000/5173). The first run stopped in the login set-up before any test ran; the rerun logged in and passed.
- **Next:** A2 (`edgeOf()` on the server, the feed says why). Ask Gabriel the spec's question 2 first (conditions and long range now or later).

### 2026-12-01 (later) — Claude (labels, figures, sizes, the decisions, the actions spec; Gabriel: "Go for it")
Branch **`feat/board-tune`**, not merged, not pushed. Gabriel's `Tune.tsx` is still uncommitted and in no commit.
- **Token labels:** tried "full label only for selected / whose turn / hovered" (`f6cfbe3`), then Gabriel removed them all (`9a2eec3`): names and health are on the sheet and the turn bar; the health ring at the feet stays; hit numbers still float up.
- **Figures on tokens** (`eb28a87`, `bcc11ab`, `a0e8c96`): `apps/web/src/components/table/board/tokens/figures.ts` is the hand-written list (Gabriel: by portrait for now; later players pick their own figure, which `figureFor()` will check first). A monster token now carries its pack art as its portrait and its pack name (`monsterName`); a monster with no picture is matched by name. Figures: `assets/models/fig_wyrdling` (from Eclipse `IMG_1878`, portrait `race-wyrdling.png`), `fig_vellari_amethyst` (`IMG_2152`, `race-vellari-amethyst.png`), `fig_bandit` (made today: Prism, Eldrid Tales style, then Eclipse Best; its hood came out near white). Each has a `SOURCE.txt`. The figure is scaled to a height in the list, turns the way it walks, lies down when Down; the card shows while it loads.
- **Piece size** (`2e076c9`): the token carries `size` (a character's `size_id` from the form, a monster's from the pack); `PIECE_SCALE` in `TokenOnBoard.tsx` (Tiny 0.6 … Large 1.3, Enormous and Titanic 1.5, all one hex). Gabriel: **Enormous (Huge) = 3 hexes, Titanic (Gargantuan) = 7**, later, its own spec.
- **Fists = Battleaxe numbers** was not a bug: same +2 (Might and main stat) and the full-HP fist die is 1d8.
- **Decisions:** all five in turn-economy.md kept by Gabriel (`b2ee10e`, `f38a9b5`, this commit). The seven unknown reactions stay hidden (spell work first).
- **Pack monster art** (`/images/monsters/ochre.png`, `ash_hound.png`) points at files that don't exist; the card falls back to its letter.
- **Checks:** typecheck clean, `npm test` 245 pass, both `turns.spec.js` tests pass. Once the first test failed where the DM moves the monster on its turn, then passed twice: maybe the dice (the hero's hit drops the Bandit) or the watch-mode restart; watch for it.
- **Next:** the actions track (`docs/specs/actions.md`), A1 advantage / disadvantage first, after Gabriel answers its question 1. Ask before each step.

### 2026-12-01 — Claude (turn economy looked at as a person would, then fixed; Gabriel picked all four groups of fixes)
Branch **`feat/board-tune`**, not merged, not pushed. A throwaway tale **"Look Check (Claude, delete me)"** (campaign 60: `smoketest2` the DM, `smoketest` the player, a Gloam Stalker, a Bandit, the summon Pip) is still up for Gabriel to try; delete it when done (the test character's HP is untouched).
- **Looked at** with screenshots at real sizes: the DM's board in Players' view at 1920×1080, the DM window at 1440×900 and 1366×768, the player's board at 1440×900 (card, action block, red path, minimap, reaction pop-up, Eyes).
- **Fixed:** `46c5e5b` the minimap fits the window (the page grew past the screen). `fd84bd2` the reaction pop-up named the attacker "Token". `5b999a9` Eyes opens facing the nearest creature it sees (a token on the board's middle faced nothing). `ce549b2` path footprints: far ones lost to the grass (z-fighting, 0.005 above the tiles), a longer path's extra prints never drawn (drei `Instances` keeps its first `limit`), brighter red. `0241160` "60 ft · 15 ft too far" by the path's end. `faf91a6` "Waiting for the DM to react… 6s" on the attacker's screen (`reaction-waiting`; a monster's reactor is named only "the DM"). `c25b783` turn bar no longer cut off at the left, action block on the left (it covered the tools panel), feed and card one row above the view buttons, "Eyes: on", no tools panel in the players' view. `4ff1803` token labels on one line, the selected one on top.
- **Checks:** typecheck clean; `npm test` 245 pass; `tests/e2e/turns.spec.js` 2 pass.
- **Still open:** labels in a tight melee still overlap a little (the selected one is always readable). Fists show the Battleaxe's numbers (to hit +9, 1d8+2): probably a rules bug outside this track. Long dark streaks seen twice, in the headless test browser only: check on a real screen. How it FEELS on the TV and a phone is still Gabriel's to judge.
- Gabriel's `Tune.tsx` was never committed.

### 2026-11-30 — Claude (turns E2b, E2c, E3–E8; Gabriel: "10 seconds. And yes. Continue through all of e")
Branch **`feat/board-tune`**, not merged, not pushed. All of the turn-economy track is built; the table in `docs/specs/turn-economy.md` ("As built") says where each step lives.
- **E2c** `967b412` summons are creatures (stat block from the pack, own initiative and turn, owner plays it). **E2b** `8c20400` reactions ask their owner when set off (10 s pop-up; monsters ask the DM). **E3** `75e4219` the card (movement left, Dash, marks, Attack, Sheet; path preview back in a fight only). **E4** `cea0402` the action block beside the board; Dash on the character sheet. **E5** `6e7972a` the DM window with the minimap. **E6** `6259b8e` "Players' view" for the TV. **E7** `4a0ff92` first person ("Eyes").
- **E8 check:** `tests/e2e/turns.spec.js`, 2 tests against the local servers (Gabriel's, ports 4000/5173, in watch mode), smoke accounts, a throwaway tale deleted at the end, the character's HP put back. Both pass (and passed 4 runs in a row one at a time). Covered: budgets refuse overlong moves, a short move is counted, attack uses the action (second refused, Dash refused), off-turn move refused, the DM's monster attacks on its turn, round 2 resets, Dash allows more than a speed, the TV view has no monster HP, the DM window and its minimap open, a summon takes its own turn, a monster reaction's pop-up in the DM window is answered and shows in the feed, the table page draws without errors in both views.
- **Not seen by a person yet:** how the card, the action block, the path preview, the minimap and first person LOOK and feel (the tests check they work, not that they look right); a player's reaction pop-up on a phone; first person on a big board.
- **Choices Gabriel may want to change** are listed in the spec under "Decisions made while building" (who is charged, which reactions are known, the 10 s wait skipped when nobody is connected).
- The E8 runs restarted nothing of Gabriel's; once his server was mid-restart (watch mode) and a run got a 502, so run it again if that happens. Gabriel's `Tune.tsx` was never touched or committed.

### 2026-11-30 — Claude (turns E2, the server side; Gabriel: "Start E2", "No learn by doing. Get it done")
Branch **`feat/board-tune`**, not merged, not pushed.
- **Where the record lives:** `uses` is a fourth field of `campaigns.initiative` (jsonb), next to `round`, `turn`, `order`. **No migration.** `rollInitiative` starts it empty; `nextTurn` resets the creature whose turn starts (others keep a spent reaction until their own turn); `initiativeOf` cleans it; `currentKey()` says whose turn. `actCostOf()` in `combat.ts` (weapon in `bonusActions` → bonus, spell → its `tile`, else action). Tests: 240.
- **One lock for every change:** `withTurnOrder(campId, work)` in `dmModel.js` (`SELECT … FOR UPDATE`, one transaction). Move, act, Dash and the DM's "next" all go through it, so two quick requests can't both spend the same feet / action. A move's token update runs inside it (`Scenes.moveToken(…, client)`): a taken hex spends nothing.
- **Who is charged:** `apps/server/src/controllers/turnKeeper.js`. `chargeOf`: a player off their turn in a fight → refused; on a creature's own turn (player **or DM**) → spent; otherwise free (DM off-turn drags, anything out of a fight, summons). A summon goes on its owner's character's turn but has no record of its own (one speed per move, as before).
- **Move** (`sceneController.moveToken`): in a fight, the walk must fit in the movement left (`"No way there with 15 ft of movement left this turn"`). **Act** (`tableActController.act`): the cost is checked and spent before any dice; a refused act (range, sight) spends nothing. **Dash:** `POST /api/tokens/:id/dash` → `{ turns }`, only on the creature's turn in a fight.
- **The table hears it:** `turnsView` now carries `uses`, and `tellTurns` goes out after each spend, for E3's card.
- **Not checked yet:** a live run against the database (the transaction, a real move refused). typecheck, tests and a by-hand run of `chargeOf` pass. Do a smoke test before E8.
- **Gabriel's new decisions (spec items 11–12, new steps E2b and E2c):** reactions get an activation condition and, when it's met during someone else's act, a pop-up asks the player whether to use theirs (the pack has no trigger field yet); a summon gets a monster stat block from the pack, owned by the player, and rolls its own initiative.
- **Next:** E2b, E2c or E3, only when Gabriel says which.

### 2026-11-30 — Claude (turns E1, the turn-economy plan, first-person answers; Gabriel: "Both", "Yes", "Minimap", "Do 1 and 2")
Branch **`feat/board-tune`**, not merged, not pushed. Moving to a new chat to save usage; this entry is the handoff.
- **Plan:** `docs/specs/turn-economy.md`, Gabriel's decisions in items 1–10, steps **E1–E8**. In short: a player moves / acts only on their creature's turn (or freely out of a fight); movement, action, bonus action, reaction are tracked per turn; **Dash** on the card and the sheet; the table card holds only movement plus an **Attack** button that opens the player's own **action block** beside the board; **monster abilities never show on the table (VTT)**: the DM opens a **DM window** (separate window, laptop screen) with the **minimap** (flat top-down view of everything, hidden monsters, HP, the party's fog as a shade), the monster sheets and controls; the **TV board is the players' view** (their fog, no monster HP). The phone remote (Stage 4) reuses the action block.
- **Today's leak to fix in E3:** step 17's card shows a monster's attacks to the DM on the table page.
- **E1 done** (this commit): `packages/rules/src/turns.ts` (`movementLeftFt`, `spendMove`, `spendAct`, `dash`, `startTurn`, `mayActNow`, `turnUsesOf`) and 7 tests in `packages/rules/test/turns.test.ts` (238 in all).
- **Next: E2** (server: the per-turn record lives with the turn order in `campaigns.initiative`; `moveToken` checks whose turn and what's left; acts spend the action / bonus / reaction; a Dash route; reset when the turn moves on in `dmController.initiative`).
- **First person (camera C4 / turn step E7):** answers in `docs/specs/board-camera.md` (DM any token, players their own; fog of war applies; follows the token and can look around).
- **Gabriel's `Tune.tsx`** has uncommitted changes of his own: commit only your own lines from it (committed file + your change, staged as a blob), as every commit today did.

### 2026-11-30 — Claude (buildings R3–R4, wall types W3/W6, camera C3, town houses H1–H5; Gabriel: "Do all three", "Yes, do all of H", "Download whatever you need")
Branch **`feat/board-tune`**, not merged, not pushed. Specs: `real-terrain-t10.md` (rework), `wall-types-castle.md`, `board-camera.md`, `town-houses.md` (all with "As built").
- **Buildings:** the Object tab places one building object (R3 `07ff200`); a building opens painted walls under its door and floor (R4 `f686098`).
- **Castle set done:** stone / wood pictures (W3 `166d509`, Poly Haven CC0), check passed (W6 `0417a2c`).
- **World around the board** (C3 `c53d15b`): land, distance fade, hills, sky; Tune → World.
- **Token scale and town houses** (H1 `58018ea`, H2–H4 `bcdc9fd`, slate `bcb519c`): walls 2.6 tall; buildings are two-storey medieval town houses with a cutaway. **A token is ~1.6 tall: size new pieces to that.**
- New picture sets (CC0, credited in `assets/textures/CREDITS.md`): `wood/medieval`, `wood/dark-planks`, `roof/slate`.
- Left: camera **C4** (first person) needs Gabriel's answers (whose eyes, fog of war, how it moves). Gabriel's own `Tune.tsx` changes are uncommitted; my commits took only my lines.

### 2026-11-30 — Claude (camera C1–C2, buildings rework R1–R2, wall types W1–W2, towers W4; Gabriel: "Yes, start C1" … "Yes, start W4", "Looks right, commit", "Looks great")
Branch **`feat/board-tune`**, not merged, not pushed. T11 ticked on Gabriel's word (`80fa19b`).
- **Camera** (spec `docs/specs/board-camera.md`): C1 `6b0e7e3` the camera lives in `Tune.tsx` (`TuneCamera`, orthographic or perspective, Tune → Camera); C2 `a22f107` four angles (Overview / Across / Close on the turn / Top-down), each a 'View: …' group in Tune, a picker by the board; editor starts top-down, play on Overview. Left: C3 world around the board, C4 first person.
- **Buildings rework** (spec `docs/specs/real-terrain-t10.md`, "Rework"): R1 `93a7574` a building is **one object** (`kind: 'building'`) with a part per hex (wall blocks, door / floor don't); R2 `be5c230` drawn as plaster-and-timber houses with windows, door, chimney, and the fading roof (`models/Houses.tsx`). Left: **R3** (Object → Buildings still lays down the old paint version) and R4 check.
- **Wall types and castle set** (spec `docs/specs/wall-types-castle.md`, with an **Art style** section: keep to Gabriel's Prism diorama): W1 `ccb4545` the type on the Block brush (`look.wallTypes`, looks only); W2 `4c7f575` castle (ashlar blocks, capped merlons), ruin, palisade, plaster, with moss (`ground/wallKinds.ts`); W4 `b891950` towers (crenellated / slate roof, `models/Towers.tsx`). Left: **W3** textures (waiting on Gabriel's Prism stone and wood pictures), W5 gatehouse, W6 check.
- **Tune.tsx:** Gabriel keeps uncommitted experiments in it; every commit of mine took only my own lines (the committed file plus my change, staged as a blob). Other AIs: do the same, or ask him first.
- Scene 11 (scratch) holds test pieces of all of the above.

### 2026-11-30 — Claude (T10 Buildings done and ticked; Gabriel: "Yes, start T10.2" … "Yes, start T10.5", "Yes, go ahead", "Looks right, commit")
Branch **`feat/board-tune`** (stacks on T8 → T9 → T10.1 → Tune): `75089b0` Door, `19b66e9` roof, `6265bce` fade, `0773ef0` ready-made buildings, plus this docs commit. Not merged, not pushed. **T10 ticked.**
- Door object (opens a wall like the Gate), a sloped roof over each Roof patch that fades while a token is under it (faint in the Map Editor), plain wall tops under roofs, and Hut / House / Long hall in Object → Buildings. Spec "As built" in `docs/specs/real-terrain-t10.md`.
- Check: scene 11 was put live with Gabriel's OK, then **"Test" (scene 5) put back live**. Scene 11 now holds a small house (door -1,0) and a long hall (door 5,2).
- **Gabriel's uncommitted `Tune.tsx` experiment** (no sky light; bare `<directionalLight />` / `<pointLight />`, so the sun and lamp ignore the Lights and mood values; MeshTransmissionMaterial) stays his; my commits only took my own lines from that file.
- Next: T11 (performance check), or a building outline under the mouse.

### 2026-11-30 — Claude (T10.1 Roof brush; Board look in Tune.tsx; Gabriel: "go for it", "Yes, start T10.1", "We can get rid of all three", "Looks right, commit")
Branches stack: `feat/t10-buildings` (from `feat/t9-walls`) → `feat/board-tune`. Not merged, not pushed.
- **T10 spec** `docs/specs/real-terrain-t10.md` with his answers (paint a building **or** place a ready-made one that lays down the same walls / door / roof; Door like the Gate; roof sloped on every side; it fades for everyone while a token is inside; plain-topped walls under roofs). **T10.1 Roof brush** done: `4790894` (`look.roofs`, Paint → Effects → Roof; flat slate plates until T10.3). T10.2–T10.6 not started.
- **Board look** `d2c0d19`: **`apps/web/src/components/table/board/Tune.tsx` is where the board's look lives now** (canvas, sky, lights, moods, table/room, weather, dust, grid, turn spotlight, object lights, the one `EffectComposer`). `TUNE` at its top holds every value; `?tune` in the address opens a leva slider panel ("Copy values" → paste over `TUNE`). `Lighting.css`, `BoardAtmosphere.tsx` and the old automatic torches are gone; `BoardCanvas.tsx` is only the game. **Other AIs: change looks in `Tune.tsx`, never add a second `EffectComposer`.** New package `leva` 0.10.1.
- Gabriel's own stash `stash@{0}` (his 0.13/0.14 ticks, older tuning attempts) is untouched; he asked to drop the tuning attempts.
- Not in Tune yet: the camera, walls/roofs/ground looks.

### 2026-11-30 — Claude (Wall torch; T8 height; Real terrain T9 walls and gates; Gabriel: "Torches as objects", "Yes, start walls", "Yes, start the gate", "Yes, start T9.4", "Looks right, commit")
Branch **`feat/t9-walls`** (from the T8 branch): `5a572cd` Wall torch, `e37159c` walls, `7b49965` gate, `cd8caaf` gate opens the wall, plus this docs commit. Not merged, not pushed. **T9 ticked.**
- **Wall torch** (`5a572cd`): a new `torch` object hung on a hex side; the automatic torches on Block walls are gone. Light and Brazier stay as they were.
- **Walls** (spec `docs/specs/real-terrain-t9.md`, his five answers): a Block line is one joined stone wall with posts and battlements, 1.2 tall, the same in Tiles and Natural. Rules unchanged.
- **Gate**: a `gate` object, walkable, sight passes, drawn as an arch joined to the wall. Placing it on a Block hex now removes that Block paint (his choice).
- **Scene 11** (scratch) has a bent wall with a gate at -4,-1 and a gate in the q = 2 wall at 2,-3.
- **Kept out of my commits, still in Gabriel's folder:** his `BoardCanvas.tsx` cleanup (it also drops `<AreaFlash>`, the step 17 hit flash, worth a look), `BoardWorld.tsx` (his look beyond the board, ask 3), `package.json`/lock, his 0.13/0.14 ticks in `CHECKLIST.md`, `assets/models/pine_tree_01/`, `docs/flicker-briefs/`.
- Left for polish: painting Block on a gate keeps the gate; T8 slivers in inward cliff corners; Gabriel does not want "Learn by Doing" code tasks.

### 2026-11-30 — Claude (Real terrain T8: cliffs; Gabriel: "Lets start T8", "Yes, use them", "Looks right, commit")
Branch **`feat/t8-slopes-cliffs`**, commit `0504412`, not merged, not pushed. Spec `docs/specs/real-terrain-t8.md` with his four answers (Cliff brush; a level about 0.6 tall, by eye; rock sides in Tiles too; plain rock first).
- Built: `look.cliffs` + `paintCliffs` (rules, 3 tests: cliffs change no step cost or walk); `paint` takes `{ cliff }`; Cliff brush in Paint → Effects; `ground/CliffFaces.tsx` (rock walls, both styles); the Natural ground and grid stop blending at a cliff edge and pull nearby points onto it. Seen on scene 11 (a 7-hex plateau marked Cliff, a smooth hill beside it) in Natural and Tiles; Gabriel approved the look.
- **Not done:** the taller height scale (still 0.35); T8 not ticked until that is tried. Small left-overs: a sliver in some inward corners, a smeared band on the plateau's top edge in Natural.
- **Kept out of the commit, still in Gabriel's folder:** his clouds / post-processing experiment in `BoardCanvas.tsx` and his staged `CHECKLIST.md` change.
- **Gabriel's three asks, not started:** (1) no automatic torches on Block walls; Light, Brazier and a new Wall torch object instead; (2) Block becomes a real wall in Natural, with a wall look to pick later (most of T9); (3) a designed look beyond the board (he is trying clouds).

### 2026-11-30 — Claude (steps 17 and 18 checked and ticked; three fixes; Gabriel: "move forward with checking steps 17-18", "Yes, go ahead", "Yes, fix them")
Branch **`fix/table-act-fog`** (from `main` after Gabriel merged board shapes and the toolbar), commit `92177a2`, not merged, not pushed.
- **Step 17 ticked.** On scene 11, Harvey (+7, 1d4+2) against the Bandit (AC 12, 11 HP): 32 attacks over real HTTP, 26 hits and 6 misses, misses all under 12, damage 3–6, HP saved. Refused with nothing rolled: out of reach, through a wall, not his action, himself. In a Play Session through the new card: a hit for 4, the label went to "Wounded" at once. The Bandit was healed back to 11 each time.
- **Step 18 ticked.** A 7-hex wall: from in front the party can't see behind it; round its end the room is seen and explored; back again it stays explored. Server and live table. Scene 11 was put on the table twice with Gabriel's OK and "Test" put back each time. **Not seen: a player's own screen** (no player login).
- **Fixed (`92177a2`):** (1) the fog's hex batches kept their first size, so after "Cover the map again" most hidden hexes went undrawn until a reload (`BoardActs.tsx`, a shared `room` helper, as `HexPatches` had); (2) the Act menu is now `panels/ActCard.tsx`, a card over the board with the hint and the refusal reason (it was at the bottom of the tools panel, often off screen); (3) it shows in a Play Session only (in the Map Editor the board never heard of the HP change, and the editor prepares boards).
- **Seen, not fixed:** the feed's newest entry sits on top of the "Board" picker at the bottom left of a Play Session. The DM's veil over places the party has left is faint by design (0.22).
- Gabriel ticked 0.13, 0.14 and T0–T3 himself; those ticks are uncommitted in his folder and were kept out of Claude's commit.

### 2026-11-30 — Claude (object editor O2–O5 checked for real, three fixes; Gabriel asked: check O2 to O5, then "Yes, fix them")
In Gabriel's main folder, on a new branch **`fix/object-editor-check`** (his choice), committed there (`d00b84a`), not merged, not pushed. No migration.
- **Checked** on the local app (web 5173, server 4000, Neon `rework`), Gabriel logged in as the DM, on a scratch board **"O-check (Claude)"** (scene 11, campaign 40 "Test"; it holds a few objects and one Bandit token: delete it when done).
  - O2 over real HTTP: turn, resize and move each read back from the database. Refused with nothing changed: bad turn (6, -1, 1.5, text), bad size, anchor 1 on a one-hex piece, off the board, onto another object, an empty hex, a missing scene (404), another campaign's scene (403), not logged in (401). Wall and pine onto a token refused; a bush allowed.
  - O3–O5 in the browser: Select (tint, ring, name), deselect on empty ground, a brush drops the selection and still paints; Q / E and the buttons; **"Turn right" is clockwise from above** (no swap needed); facing and size the same after a reload; the slider saves once; Move, Duplicate, Delete from keys and buttons; Esc cancels then deselects.
- **Fixed** (seen working in the browser afterwards):
  - The refusal reason was only in the status line at the bottom of the toolbar, below the long Objects panel and off the screen. It now also shows under the Move / Duplicate / Delete buttons (`ObjectsPanel.tsx`).
  - After the size slider was used, Q / E / M / D / Delete / Esc did nothing until the board was clicked (the key handler skipped every `INPUT`, and a slider is one). A slider no longer blocks the keys (`useTableController.ts`).
  - Three fast E presses turned one step. `turnObject` now remembers the facing wanted (`turning` ref) and sends one more save when the first comes back (`saveTurn`), so every press counts and saves never overlap.
- Checks: `npm test` 198 pass; `npm run typecheck`: only the 3 old `className` errors (`RemovePanel.tsx`, `ShapesRow.tsx`).
- **Ticked** O1, O2, O3, O5 (commit `adac0a4`). **O4 not ticked:** "a second browser sees it turn" is unchecked. Only the live board is sent to other browsers, and the live board is Gabriel's "Test" board, which Claude did not edit. To check: open the table in a second window, turn an object on the live board in the Map Editor.
- **Not checked:** a move off the board by clicking (there is nothing to click out there; the server refusal is checked). An object with no saved `turn` taking its first Turn press from the facing on show.
- **Differs from the handoff note:** `main` was already level with `origin/main` (`adac0a4` is on GitHub), so staging may already have O1–O5. Nothing was pushed in this session.
- **Open for Gabriel:** if one hex of a dragged object-brush stroke lands on a token, the whole stroke is refused: skip that hex and place the rest? O6: build now or wait for the first model of more than one hex?
- **Later the same day:** Gabriel merged `fix/object-editor-check` into `main` himself (fast-forward). Then, at his request ("Can you make that change?", "Yes, commit it"): with the Select tool on, a left-drag no longer turns or pans the map (`BoardCanvas.tsx`, the camera's `painting` switch now includes `select`). Commit `e390e82`, **made on `main`** because his folder was on `main` by then (Claude did not check the branch first). `main` is 4 ahead of GitHub, not pushed. Gabriel tried it and said it works; Claude could not see it (the Browser pane was hidden).
- **Board shapes planned, nothing built (Gabriel: "do it" to drafting the spec):** `docs/specs/board-shapes.md` and steps B1–B4 in `docs/CHECKLIST.md`. Hex, rectangle or square from a dropdown beside Board size; the hexes stay, only which ones are on the board changes. Gabriel took Claude's four suggestions ("Yes, use them"): a square is square in feet, a rectangle is any width and height inside limits, a shape change trims like a resize (with a confirm), the rim runs straight. The limits (6 to 60 each way) and "a square stores rows only" are Claude's assumptions, listed as such in the spec.
- **B1 built (Gabriel: "Yes, start B1", then "You write it" for the rectangle rule):** branch `feat/board-shapes`, commit `bd8dc6c`. `hex.ts`: `BoardOutline`, `onRectBoard`, `onBoard(hex, outline or radius)`, `boardHexes`, `squareCols`, the limits. `scene.ts`: `shape` / `cols` / `rows` on `SceneLook`, `isRectSize`, `boardOf`, `checkLookChange` accepts a shape. `keepOnBoard`, `footprintOnBoard`, `checkFeatureChange`, `Walker.radius` and `visibleFrom` accept an outline. Old callers pass a number and are unchanged. `npm test` 211 pass (13 new); typecheck: only the 3 old errors. No screens or server code changed. See "As built" in the spec.
- **B1 built (Gabriel: "Yes, start B1", then "You write it" for the rectangle rule):** branch `feat/board-shapes`, uncommitted. `hex.ts`: `BoardOutline`, `onRectBoard`, `onBoard(hex, outline or radius)`, `boardHexes`, `squareCols`, the limits. `scene.ts`: `shape` / `cols` / `rows` on `SceneLook`, `isRectSize`, `boardOf`, and `checkLookChange` accepts a shape. `keepOnBoard`, `footprintOnBoard`, `checkFeatureChange`, `Walker.radius` and `visibleFrom` accept an outline. Old callers pass a number and are unchanged. `npm test` 211 pass (13 new); typecheck: only the 3 old errors. No screens or server code changed. See "As built" in the spec.
- **B2 built (Gabriel: "Yes, start B2"):** same branch, commit `88f2062`. `sceneController.js` passes `boardOf(look)` to every board check; `setLook` trims by outline and refuses while a token would be left outside; `tableNews.js` fog sight uses the board. Checked over real HTTP on the scratch board (scene 11), which is a radius-12 hexagon again and lost its pine to the trim test. `npm test` 211 pass; typecheck: only the 3 old errors. **Correction:** Claude said earlier that `tableNews.js` had a `.filter(onBoard)` bug. It did not: that was the file's own key-taking helper. Nobody has seen a rectangle drawn yet: the browser still draws a hexagon whatever the saved shape (that is B3).
- **B3 built (Gabriel: "Yes, start B3", then "Looks right, commit"):** same branch, commit `3fc3c7b`, ticked. The board draws its outline: `frameOf` / `sheetOf` in `ground/hexMath.ts`; the controller hands out `frame`; rim, Natural ground, grid, hover, brush and camera Fit follow it (9 web files). `radius` is now the board's reach, so lights, weather, dust and the room were not touched. Seen top-down in the browser on scene 11: rectangle (Tiles and Natural), square (Tiles), hexagon unchanged. Not seen: the tilted view, weather / room / fog on a rectangle. `npm test` 211 pass; typecheck: only the 3 old errors. Gabriel's own `TILT` / `MAX_LEAN` change in `BoardCamera.tsx` was kept out of the commit and is still uncommitted in his folder. Scene 11 is a radius-12 hexagon in Tiles again: delete the board when done.
- **B4 built (Gabriel: "Yes, start B4"):** same branch, commit `59abee2`. `BoardSize.tsx` is the board picker (Shape, then radius / columns and rows / rows, feet shown, **Apply** to send). `hexesOutside` (rules, tested) counts what a change would remove and the browser asks first. `useSetLook` refetches the board after a size or shape change. Seen on scene 11: hexagon → rectangle → square, reload keeps it, the confirm fires and the trim shows at once. `npm test` 212 pass; typecheck: only the 3 old errors. **Not ticked:** a second browser on the live board is unchecked (Gabriel to try: it needs the live board). Scene 11 is a radius-12 hexagon again.
- **Board shapes merged:** Gabriel merged `feat/board-shapes` into `main` himself (stash, switch, merge, stash pop, after a plain `git switch main` was refused: Claude had wrongly said his `BoardCamera.tsx` edit would travel). `main` is 12 ahead of GitHub, not pushed.
- **Toolbar rebuild planned, nothing built (Gabriel listed the seven buttons, then "Use your suggestions"):** `docs/specs/table-toolbar.md`, steps TB1–TB6, branch `feat/toolbar-rebuild`, uncommitted. Rule: a tool changes what a click does, a tab changes what the panel shows, no button does both. His decisions and the four suggestions he took are in the spec; three questions stay open there. The rebuild removes `RemovePanel.tsx` and reworks `ShapesRow.tsx`, which is where the 3 old `className` typecheck errors are.
- **TB1 built and ticked (Gabriel: "Yes, start TB1", then "Looks right, commit"):** branch `feat/toolbar-rebuild`, commit `a94ac48`. `Toolbar.tsx` rewritten: tool buttons and tabs are two groups, a tab never picks a tool, the `scene` tool is removed. Old panels sit under the new buttons until TB2–TB6. `RemovePanel.tsx` and `ShapesRow.tsx` deleted, so **`npm run typecheck` is fully clean for the first time** (the 3 old errors lived there). Three new icons. Seen in the browser in the editor and in a session. `npm test` 212 pass. See "As built" in `docs/specs/table-toolbar.md` for what is temporary (Delete is still the eraser; Select is editor-only).
- **TB2 built and ticked (Gabriel: "Yes, start TB2", then "Looks right, commit"):** same branch, commit `7388c43`. `PaintPanel.tsx` is the one Paint panel (Effects, then Surfaces, one shared brush-size row); `EffectsPanel.tsx` deleted. Seen in the browser: a terrain rule, a height and a ground look each painted and read back from the database. Typecheck clean, `npm test` 212 pass. Scene 11 now has one rough hex, one raised hex and one cobble hex from the test.
- **Gabriel's Character icon** (`assets/icons/toolbar/Character.svg`, his file from Downloads) replaced Claude's placeholder: commit `3e73d1d`. Shapes and Measure are still Claude's drawings; Delete and Settings reuse the old Remove and Scene icons.
- **TB3 built and ticked (Gabriel: "Yes, start TB3", then "Looks right, commit"):** same branch, commit `b1a24a2`. New `CharacterPanel.tsx` (Place, Remove); `ObjectsPanel.tsx` holds only objects. A monster, a party member and a summon placed from Character; a pine from Object. Fixed on the way: the summon's name box drew at the site's large base font and pushed the panel wide. Typecheck clean, `npm test` 212 pass. Scene 11 gained a pine at 5,5; the test tokens were removed.
- **Decision reversed by Gabriel ("Sessions too"):** the object editor now works for the DM in a Play Session as well as the Map Editor. Recorded in `docs/specs/table-toolbar.md` and `docs/specs/object-editor.md`.
- **TB4 built and ticked (the decision above was the go-ahead; then "Looks right, commit"):** same branch, commit `4932381`. New `SelectedObjectCard.tsx`: Select's controls are a card over the bottom of the board, shown only while an object is selected, whatever tab is open. `ObjectsPanel.tsx` lost its Edit section. All O3–O5 checks re-run through the card in the Map Editor. **Not seen in a Play Session** beyond the Select button (no object to aim at on the live board). Typecheck clean. Scene 11's wall is now at -6,7, size 0.8, turn 3.
- **TB5 built and ticked (Gabriel: "Yes, start TB5", then "Looks right, commit"):** same branch, commit `6ab753a`. Delete removes the top thing clicked (token with a confirm, else object, else paint); a drag erases paint only; in a session it removes tokens and objects only. Files: `useTableController.ts` (`deleteAt`, `strokeOn`), `HoverLayer.tsx` (click vs drag), `Toolbar.tsx`, `StatusLine.tsx`, `tableQueries.ts`, and **one server change**: `paint` accepts `clear: 'paint'` (`sceneController.js`). Seen layer by layer in the Map Editor on scene 11. Typecheck clean, `npm test` 212 pass. Scene 11 lost its Bandit token, its pine and two cobble hexes to the test.
- **TB6 built (Gabriel chose "Wider tool panel", then "Looks right, commit"):** same branch, commit `d487f92`, ticked after Gabriel's second-window check. New `SettingsPanel.tsx` (grouped, two columns, chips); `ScenePanel.tsx` deleted; the toolbar widens while Settings is open. **Found and fixed:** two look changes sent close together saved over each other on the server (five fast clicks kept one); the browser now sends them one at a time (`sendLook` in `TablePanels.tsx`). Seen in the editor and looked at in a session. Typecheck clean, `npm test` 212 pass. Not ticked: the second-browser check. Scene 11's look was put back to Day, Clear, grid On, Tiles.
- **Gabriel's two-window check (2026-11-30, "Yes, tick TB6", then "All three worked"):** on the live board he saw a second window follow a mood change, an object turned with Select in a Play Session, a token removed with Delete in a Play Session, and a board-shape change. That ticked **TB6, O4 and B4**, and settled the Play Session halves of TB4 and TB5. Claude did not see these; the ticks carry his name.
- Camera notes given in chat, nothing built: per-mode camera settings (editor vs session) would be a settings table in `BoardCamera.tsx` keyed by `mode`. Gabriel has an uncommitted change of his own in `BoardCamera.tsx`.
- Seen in passing: `checkFeatureChange` refuses a move only when the target hex itself holds an object; a piece of more than one hex could still overlap a neighbour's footprint. Fine for today's one-hex models; look at it with O6.

### 2026-11-29 — Claude (object editor O1 and O2 built; Gabriel asked: "build the Object editor side track, start with O1 and O2, stop after O2 and report")
All in Gabriel's main folder at his request, uncommitted at the time; **committed since in `adac0a4`** (O1–O5). No screens changed, no migration.
- **O1 rules** (`packages/rules/src/board/models.ts`, `terrain.ts`): `turn` and `anchor` on `Feature` (and `Modeled`, `PlacedObject`); `turnHex` (one 60° step clockwise, `(q, r) -> (-r, q + r)`); `footprintHexes(origin, footprint, turn, anchor)`; `footprintOf(feature)`; `modelFootprint` passes the saved turn and anchor, so `wallsOf`, `sightOf`, `featuresCovering` and `stepCost` follow the turned shape. A missing `turn` counts as 0 for the rules (the random facing is only a picture). `addTestModel` (tests only) puts a made-up model in the list, since today's three are one hex each.
- `npm test`: 196 pass (187 + 9 new, in `packages/rules/test/objects.test.ts`).
- **O2 server:** new `packages/rules/src/board/objects.ts` with `checkFacing`, `footprintOnBoard` and `checkFeatureChange(features, hexKey, body, radius)` → `{ error }` or `{ features }` (never changes the board handed in). `sceneController.js`: `paint` accepts optional `turn` / `anchor` on `feature` and now checks the whole footprint is on the board; new `changeFeature` = `PATCH /api/scenes/:id/features/:hexKey` with any of `{ turn, size, anchor, moveTo }` (401 / 404 / 403 like `paint`, 400 with the reason, one `saveFeatures`, then `tellTable`). Route in `routes/scenes.js`.
- **Judgment calls, Gabriel to confirm:** a move onto a hex that already holds an object is refused ("Something is already placed on that hex"), where `paint` would overwrite; a player and someone from another campaign both get 403 "You are not the DM", as `paint` does; `size` must be a real number (the text "1" is refused).
- Checked: `npm test`; `npm run typecheck` on Windows (rules, rules tests and server clean; `apps/web` has the same 3 old `className` errors); the controller driven with a stand-in database (place with a turn, bad turn, not logged in, player, other campaign, missing scene, off the board, then turn / resize / move each one save). **Not checked:** against a real database or over HTTP, and the socket message (only the live board is told, as with `paint`).
- **Tokens (Gabriel, same day: "block object player overlap"):** an object that blocks movement can't be placed, moved or turned onto a hex a token stands on (`coversToken`, `ON_A_TOKEN` in `objects.ts`; checked in `paint` and in the `PATCH` route). A bush or a light still can. A resize alone is never refused for it. Moving onto another object stays refused.
- **O3 Select, built, not seen in a browser:** tool `{ type: 'select' }` (`tableTypes.ts`); `useTableController.ts` keeps `pickedObject` (the object's own hexKey) and answers `selectedObject` `{ key, hex, feature, covers }`, cleared when another tool is picked or the object is gone; `objectKeyAt(features, key)` in rules finds the object from any hex it covers. Board: `overlays/SelectedObject.tsx` (tint on covered hexes, ring on the anchor hex). Panel: "Edit → Select" at the top of the Objects tab with the object's name (`ObjectsPanel.tsx`); status line text. Editor and DM only. `npm test` 198 pass; typecheck: only the 3 old `className` errors. Claude could not log in to look (the test password is in `.env`), so the "Done when" is unchecked.
- **O4 Turn and size, built, not seen in a browser:** `useChangeFeature` in `tableQueries.ts` (the `PATCH` route); `useTableController.ts` has `turnObject(1 | -1)`, `sizeObject(size)` and the keys Q / E (turn) and Esc (deselect), ignored while typing in a box. `ObjectsPanel.tsx`: Turn left / Turn right buttons and a size slider that sends one change when let go. Drawing: `facingOf(hex, feature)` and `shownTurn` in `BoardModels.tsx`, used by `BoardFeatures.tsx` too: a saved `turn` draws at exactly `-turn × 60°` (the minus matches `turnHex` to three.js), no saved turn keeps the old random facing; the first Turn press steps from the facing on show. `npm test` 198 pass; typecheck: only the 3 old errors. The "Done when" (six facings reload, a second browser sees it) is unchecked: Claude can't log in, and only the live board is sent to other browsers.
- **O5 Move, duplicate, delete, built, not seen in a browser:** `useTableController.ts` has `objectMode` (`'move' | 'copy' | null`: the next board click moves the object or places a copy), `moveObjectTo` (the `PATCH` route's `moveTo`; the selection follows the object), `copyObjectTo` (`paint` with the original's size, colour and the facing on show; refused in the browser if the hex already holds an object, since `paint` itself would overwrite), `deleteObject` (`paint` with `feature: null`), and the keys M, D, Delete; Esc leaves Move / Duplicate first, then deselects. A refusal shows the server's reason and changes nothing. Panel buttons in `ObjectsPanel.tsx`. `npm test` 198 pass; typecheck: only the 3 old errors.
- For O3–O6: a multi-hex piece with no saved `turn` must not be drawn at a random facing (its footprint is unturned); the picture has to shift by the anchor's offset before turning (spec, "The picture must match the rules").

### 2026-11-29 — Claude (Eclipse pilot models in, Poly Haven models and library paints out; Gabriel asked: "Run it as a pilot", "Add them", "1 and 2 as you suggested")
All in Gabriel's main folder, **uncommitted** (he commits).
- **Added:** `assets/models/eclipse_boulder`, `eclipse_wall_straight`, `eclipse_pine` (high about 40–49K triangles, 2.6–4.2 MB; light under 0.5 MB), each with `SOURCE.txt`. New `packages/rules/src/board/modelsOwn.ts` (hand-written list); `models.ts` now uses `[...LIBRARY_MODELS, ...OWN_MODELS]`. `eclipse_boulder` carries `kind: "boulder"`, so plain boulder features draw it.
- **Removed:** all 29 Poly Haven model folders and all 40 `assets/textures/library` paints (assets 631 MB → 387 MB). `scripts/library-manifest.json` now has empty item lists; `npm run library:generate` was run, so `modelsLibrary.ts`, `paintLibrary.ts`, `board_models.json`, `board_paints.json` are empty lists; `content:build` run. The import scripts and `library-deferred.json` are untouched.
- **Old boards:** a removed model id is skipped (no block, no error); a removed paint id now draws as grass (`groundTextures.ts`, `surfaceSet`). The server refuses the removed ids for new paints and objects.
- **Left in place:** `assets/models/pine_tree_01/pine_tree_01.full.glb` (43 MB, untracked, Gabriel's file; nothing uses it now).
- Checked: `npm test` 186 pass (two test files updated), `models:check` passes. **Not checked:** `npm run typecheck` (Windows only) and the browser. Nobody has seen the Eclipse models on a board yet.
- **Style swap (later the same day; Gabriel: "Let's do that"):** the board's style now picks each object's picture. `pictureOf(feature, style)` in `packages/rules/src/board/models.ts`: Tiles draws the simple hex shapes, Natural draws the models. A model's `kind` in `modelsOwn.ts` is its hex partner (`eclipse_pine` ↔ `tree`, `eclipse_boulder` ↔ `boulder`); a model with no partner (the wall) keeps its model on both. `BoardFeatures.tsx`, `BoardModels.tsx` and `BoardCanvas.tsx` pass `style` through. Rules are the same on both styles (new test). 187 tests pass.
- **Typecheck, run on Linux with a temp tsconfig:** rules, rules tests and server are clean; `apps/web` has 3 errors that were already there (`className` missing in `RemovePanel.tsx` line 16 and `ShapesRow.tsx` lines 19–20).
- Gabriel confirmed the Eclipse models render (better on High, a little sticky on Low).
- **Object editor planned, nothing built:** spec `docs/specs/object-editor.md`, steps O1–O6 in `docs/CHECKLIST.md`. Gabriel's decisions: 60° turns; a multi-hex piece turns around an anchor hex the DM picks; DM only. O1 (rules: turn and anchor) is next, with his go-ahead.
- Connecting pieces (walls): advice given was posts and panels (one straight panel + one post from Eclipse, ends trimmed flat in Blender, a post on each hex centre hides the joints). No brief written yet.
- Open question: Gabriel reported that no Poly Haven model rendered. `BoardModels.tsx` has no error boundary, so one model that fails to load can stop all of them; if the Eclipse models don't show either, look there first.

### 2026-11-29 — Claude (docs brought up to date; Gabriel asked: "figure out where exactly we are and get the plan and everything current")
- Docs only, **uncommitted** in Gabriel's main folder: this file (Now, Next), `docs/CHECKLIST.md` (notes under 17, 18, T0–T3, T6; no boxes ticked), `docs/PLAN.md` (decisions, stage status).
- Read from git: T0–T7 landed 2026-11-26 (`cdf1669`, `67b8ed5`, `fb07c96`) and the web restructure 2026-11-27, with no Log entries here. Steps 17–18 were committed in `5afd81c`.
- Checked: `npm test` 186 pass. `npm run models:check` fails on the Pine (see Now). `textures:check` and `typecheck` can't run in the Linux sandbox (workspace link, Windows-only `tsc`): run them on Windows.
- Gabriel's decision: Poly Haven is not structured well for the app; find a new set to use until he makes his own. The app today has a curated library (40 paints, 29 models, `scripts/library-manifest.json`), not the "any Poly Haven texture, downloaded when first painted" idea from 2026-11-24.

### 2026-11-25 — grokbot (cutover 0.12; Gabriel asked: "Do it", "YES, run all 12 migrations")
- Backup: Neon snapshot `pre-cutover-20261125` (`snap-nameless-river-ar053ae3`) of `production` (branch limit reached, so a snapshot, not a branch).
- Production migrated: baseline faked alone (count 1), then the other 12 applied (incl. drop-legacy-character-ids and drop-legacy-tables). `pgmigrations` has 13 rows; 15 tables; users/characters/campaigns kept (9/13/4).
- Render `tenebris` (`srv-dc1sje6c6qcc73bocm7g`, https://tenebris-hxir.onrender.com) now on production `DATABASE_URL`, `NODE_ENV=production`; deployed `feb7853`, live. Smoke: home 200, `/health` ok, `/api/content` returns data, `/api/me` 401, bad login 401. No logged-in smoke: `smoketest` users are not in production.
- Note: `npm run migrate -- fake` fakes EVERY pending migration (count Infinity); do not use it on a database that only has the baseline.
- Not done: 0.13 domain (Gabriel moves eldridtales.com in the Render dashboard; old site is broken until then), 0.14. `elldridtales` untouched.

### 2026-11-24 — Claude (Map Editor / Play Session split, editor tools, monsters, frost; real-terrain plan; Gabriel asked: "Do it", "go for it")
All in Gabriel's main folder, **uncommitted** (he commits). No new migrations (look + explored from 2026-11-23 already run on `rework`).
- **Map Editor / Play Session split:** the campaign page now has **Play Session** (`/campaign/:id/table`) and, for the DM,
  **Map Editor** (`/campaign/:id/maps`, `/maps/:sceneId`). Editor = terrain brushes, Eraser, Surface, Features, Height, Place, Look,
  Clear map, map picture. Session = Move, Place, Shapes, **Measure** (new: hexes · feet), Scene (mood, weather, fog) + a **board selector**
  that puts a board on everyone's table at once. Files: `BoardLibrary.tsx` (+ `.module.css`), `MapEditorPage.tsx`, `TablePage.tsx`
  (`mode`, `editSceneId`, board key `"41"` live / `"41@7"` editing), `tableQueries.ts` (board hooks, `table-switch`), `App.jsx`, `CampaignPage.jsx`.
- **Server boards:** `GET/POST /campaigns/:id/scenes`, `PUT /campaigns/:id/active-scene`, `GET /scenes/:id/edit`, `PATCH`/`DELETE /scenes/:id`
  (the live board can't be deleted), `POST /scenes/:id/clear`; batch paint (a whole stroke in one request). `tellTable` only broadcasts the live board.
- **Editor fixes:** board radius 12 (`BOARD_RADIUS`, `onBoard`); one plane click handler (placing one tree made ~100 before); drag painting with
  `hexLine` fill-in; brushes; hex patches turned the right way; `HexPatches` makes room as a list grows (the Measure line showed one hex).
- **Content:** 322 monsters (`scripts/import-monsters.mjs`, `packages/content/import/new-monsters-*.json`); **Frost replaces cold** everywhere in content + rules.
  Production still has cold warding runes: convert at cutover.
- Checked: typecheck, 151 rules tests, board routes request by request on a local Postgres, editor + session + selector + Measure in the browser.
- **Planned (Gabriel's decisions, nothing built):** side track **T0–T11 Real terrain** added to `docs/CHECKLIST.md`, alongside Stage 3, before Unreal.
  Guide: https://claude.ai/artifact/UbeSb4hBMicUMUZ5tpwYL6 . T0 = one terrain model: ground looks (cosmetic) / ground rules (rough, slick,
  deep water, steep — steep automatic from heights) / objects with their own rules (walls, thin + thick trees, bushes…), stacking per hex.
  Ground looks = **any Poly Haven texture** (library in the paint menu, downloaded the first time it's painted, "Powered by Poly Haven" credit,
  app named in the User-Agent), **16 textures max per board**. Hiding, deep water, Balance prompts and TV-only dice are recorded in the guide
  and the project's ideas doc.
- Known / left: campaign 41 (on `rework`) has a "Test Cave" board and ~96 stray trees on Scene 1; the turn bar is per campaign, not per board;
  test switches `?nofx` / `?off=` can go; TS 7's `tsc` is Windows-only, so the Linux sandbox can't typecheck in place (copy out to check).

### 2026-11-23 — Claude (table polish, flash + lag fixes, steps 17 and 18; Gabriel asked: "do them all", "You can do 17 and 18")
All in Gabriel's main folder, **uncommitted** (he commits). Two migrations to run: `add-scene-look`, `add-scene-explored`.
- **Table polish:** scene moods (day/dawn/dusk/night/dungeon), weather (fog/rain/snow), room with candles, map picture link,
  raised ground (Height tool, looks only), turn bar with portraits + spotlight + camera glide, hover glow, footprints,
  hit/heal bursts with floating numbers, swaying grass, wobbly hex edges, fly-in. Files: `BoardWorld.tsx`, `BoardMoments.tsx`, `TurnBar.tsx`.
- **The black flash:** drei `Sparkles` (the dust) divided by zero on a pixel centre; Bloom smeared the broken pixel into a black
  box. Replaced with our own dust shader (`BoardAtmosphere.tsx`). `?perf` turns on a frame counter + console recorder
  (`tableDebug.ts`); `?nofx` / `?off=ao,bloom,vignette` switch effects off for testing (can be removed now).
- **Lag on move:** the whole board redrew on every change; board pieces are now `memo` with stable click handlers (~600 → ~150 ms).
- **Step 17** (`packages/rules/src/combat.ts`, `sight.ts`; server `tableActController.js`; board `BoardActs.tsx`): select your token →
  Act menu → weapon or spell → click a target or (spells) an area. Server checks range + line of sight, rolls to hit / saves,
  applies damage or healing, spends the slot, sends a `table-feed` entry (players never see a monster's own rolls). Overlays:
  `POST /scenes/:id/overlays`, `DELETE /overlays/:id`, count down on the DM's Next. Creatures now carry `saves`.
- **Step 18** (`tableNews.js`): Scene → Fog. Party sight computed on the server, `scenes.explored` remembers what was seen; players
  get only explored terrain and visible tokens. Gabriel's rules are in `docs/specs/table.md` ("Decided by Gabriel").
- Checked: typecheck, 149 unit tests (11 new), the server request by request on a local Postgres (hit, miss, out of range,
  not yours, save/fail, cone, overlay countdown, fog hiding a monster, no attacking what you can't see), screenshots of DM and player views.
- Not done / known: turn bar still names monsters hidden in fog; weapon extras (Soul/Runic Strike) only from the sheet; long range has no
  disadvantage; area spells don't need line of effect from the centre. Steps 17/18 not ticked (Gabriel commits first).

### 2026-11-23 — Claude (Stage 3: steps 14 and 16; Gabriel asked "deploy, and keep going")
- Staging deployed with PR #17 (Stage 2); the IPv4 Dockerfile build works. Gabriel's main folder: his uncommitted step 12 copies stashed (`stash@{0}`, with his OK) and `main` pulled.
- Step 14 (PR #18): after every paint / place / move / remove the server sends `table` (terrain + tokens) to `campaign:<id>`; `useTableSync` puts it straight into the stored scene. `table-opened` tells waiting players the DM opened the table. Two-browser test: moves and paints show on the other board without a reload.
- Step 16 (commit a221b2b): `controllers/tableNews.js` (tokenView + tellTable + tellTablesAbout). Tokens carry HP (characters) or the health word (monsters) and conditions; character hp / temp-hp / conditions / rest and monster hp / temp-hp / conditions tell every table the creature is on. Board label: name, then `13/20` or `Bloodied`, plus conditions; downed tokens are grey. Tested: DM-page damage shows on the player's and the DM's boards at once; a condition from the sheet shows too.
- Step 15 deliberately not started: the 3D dice are the R3F piece Gabriel wants to learn on. The server already rolls (`/api/roll`, `crypto.randomInt`); 15 needs the results sent to the table and dice that land on the server's faces.
- Note for step 18: everyone at the table gets the same token list (monsters only show health words); with fog each player will need a filtered copy (comments in tableNews.js / sceneController.js).

### 2026-11-23 — Claude (steps 11–13 finished, Gate 2 ready; Gabriel asked: "finish 11 and 12, then work through gate 2")
- Gabriel built step 9 (scenes/tokens/overlays migration), step 10 (hex math: distance, neighbors, findPath with a step limit) and most of 11–12 himself (R3F board, terrain colours, scene model/controller/routes, scene queries). His uncommitted step 12 work was copied unchanged into `bot/claude` (commit 7409f88) before anything was added.
- `packages/rules/src/hex.ts`: `hexesWithin`, `TERRAIN_KINDS` / `isTerrainKind`, `BLOCKING_TERRAIN` / `wallsOf`, `hexesForSpeed` (5 ft per hex); 4 new tests.
- Server (`sceneController.js`, `sceneModel.js`, `routes/scenes.js`): the scene answer carries tokens, `userId` and (DM only) `placeable`; token place / move / remove with the table spec's rules. Moves use `findPath` around walls; players are held to the token's speed. Judgment calls listed in `docs/specs/table.md` (Tokens → As built).
- Board (`features/table/`): grid of radius 8, see-through open hexes, DM toolbar (Move, brushes, Eraser, Place, Remove), tokens with name labels, click to select / click a hex to move, refusals shown. The table page is lazy-loaded (three.js only downloads there). Labels use drei `Html` with `portal` (without it the first label was lost) and don't take clicks.
- `docs/PLAN.md`: decision row "2D table renderer = R3F, top-down orthographic" (Gabriel's decision today).
- Checked: typecheck, 136 unit tests, web build; server rules request by request (DM/player, walls, speed, one per hex, reload); the Gate 2 flow by clicking in Chrome (DM paints, places, moves; reload keeps everything; player refused through a wall, moves legally, can't move others'); phone size. No page errors.
- Not done: `token.update` (owner change for charms), overlays (table exists, no routes), real-time sync (Stage 3), map uploads (storage undecided). Neon scratch branches `scratch-step9`, `scratch-r7-drop-test`, `scratch-cutover-rehearsal` still exist (delete when Gabriel says).

### 2026-11-22 — Claude (step 8: table spec written from Gabriel's answers; DM page layout; cutover prep)
- `docs/specs/table.md`: every table action with who can do it and its intent name (scenes, maps, tokens, measuring, overlays with turn counters). Decisions are Gabriel's (2026-11-22); undecided items listed under **Open**. Step 8 left unticked for Gabriel's review.
- PR #14 (merged, on staging): the DM page is an editable layout (`dm` kind) with current-monster / current-player blocks.
- Cutover prep (asked by Gabriel): **0.11 done** — Neon branch `pre-cutover-20261122` (copy of production). Rehearsal on `scratch-cutover-rehearsal` (a copy of production): baseline marked as run, the other 7 migrations applied cleanly; resulting schema identical to `rework`. Production itself untouched. **Not done:** Gate 1 (Gabriel), Dockerfile `NODE_OPTIONS` fix, new Render service, migrating production, moving the domain. Note: migrating production breaks the old site at once (it drops the old content tables), so migrate and move the domain together.
- Delete `scratch-cutover-rehearsal` and `scratch-r7-drop-test` when Gabriel says.

### 2026-11-22 — Claude (roll speed: fewer database waits per roll, bot/claude; Gabriel asked for fixes 1–3)
- `apps/server/src/timing.js` + `index.js`: every response carries `Server-Timing: total;dur=…` (DevTools → Network → a request → Timing). Mounted before the session middleware so the session read counts.
- `sheetController.js` `loadSheetData`: after the character loads, armor, weapons, items, learned spells, slots and action features load together (`Promise.all`). Used by the sheet, `/act`, feature/rune/rest/cast/conditions and the DM page.
- `index.js` PgStore `disableTouch: true`: no session `UPDATE` at the end of every request. No change for players: `rolling` is off, so the cookie's expiry was already fixed at the last save; touch only moved the database row's date.
- Measured with Postgres statement logging on one `/act` roll: before = 9 database waits in a row (session read, access, character, armor, weapons, items, 2 spell queries, session touch); after = 5 (session read, access, character, one parallel wave, the second spell query). Each wait is a full trip to Neon, so this roughly halves the database part of a roll.
- Checked: typecheck, 125 unit tests, e2e 17/17 three runs in a row on a fresh local Postgres 16 (all migrations from nothing; smoketest + smoketest2 each with a finished warrior with a weapon).
- Not done (by design): actions over the socket (fits step 14) and an in-memory sheet cache (after the write paths settle).

### 2026-11-22 — Claude (sheet polish PRs #2–#4, e2e tests updated and green, R5/R7 ticked)
- PR #2: `Fit` (SheetLayout.tsx) stops scaling a block up when anything inside would spill sideways, not only at its height (Rest in a narrow column, Health buttons, stat labels).
- PR #3: Skills as a 5×3 tile grid (name over bonus); solid phone tab bar; stat / core-stat / skill tile labels size to their tile (`container-type` + `cqi`).
- PR #4: Afflictions as a 4×3 tile grid, exhaustion as one wide tile (− n / 10 +); every block's corners 1.5rem (block modules, Sheet.module.css, the layout grid's clip); Health buttons wrap instead of being cut. All three merged by Gabriel and deployed to staging.
- This commit: e2e tests caught up with Gabriel's form and sheet redesign — role cards are named with their hit die (`/^Warrior\b/`), callings and skills are buttons (`aria-pressed`), the traits step in character.spec goes through the server like form-traits.spec does, the sheet title is `heading level 1` (the sidebar also lists the name), a player's rolls show in the roll orb, and the Features region is matched exactly (the action panel's name contains "features"). App fix: the exhaustion tile reads "Exhaustion 1 / 10" (a space between label and number).
- Checked: typecheck, 125 unit tests; e2e 17/17 three runs in a row on a fresh local database (PGlite; smoketest + smoketest2 each with a finished character, smoketest's with a weapon). Staging couldn't be reached from Claude's machines, so one run there from Gabriel's computer is still worth doing.
- Ticked R5, R7 and steps 5 and 7. Gate 1 left for Gabriel.

### 2026-11-22 — Claude (Gabriel's main-folder work + phone layouts, committed on bot/claude at his request)
- Gabriel worked in the main folder with Claude; this commit carries all of it over to bot/claude (he merges to main).
- Site menu: `Sidebar.jsx` (hamburger + panel) replaces SiteNav; Settings live in it (`components/settings/`); Profile/Settings pages removed. Sidebar sections: `SidebarCharacter` (edit links), `SidebarCampaign` (tale page, DM page), `SidebarSheetLayout` (Edit sheet layout, wide screens).
- Sheet layout (L1–L6, grid v2): `packages/rules/src/layout.ts` (12×16 grid, checkLayout, place/nudge/add/remove; tests, 125 total), `blocks/registry.tsx`, `SheetLayout.tsx` (Fit zoom, drag/resize/keyboard editor), `LayoutEditor.tsx`, `layouts.ts` (defaults + saved per user). Server: `/api/layouts` (GET/PUT/DELETE). Migration `1795400000200_add-user-sheet-layouts` — already run on rework with Gabriel's OK.
- Every sheet block has its own CSS module; ActionPanel is a real component; DetailsPanel (side panel / bottom sheet) back for weapons, armor, items, spells.
- Phones: sheet header fixed with the status bar in the header color (`hooks/useHeaderStatusBar.ts`, base.css), only the sheet area scrolls, no footer. Phone tabs on character and monster sheets (Stats/Combat/Condition), DM page (Initiative/Party/Encounter/Notes/Rolls) and campaign page (tab classes fixed + restyled panels). Monster sheet and DM page got the sheet header/footer.
- Checked: typecheck, 125 tests, build; browser run on a fresh PGlite database at 390×844 and 1366×900 (no page errors).
- Left: Gabriel merges bot/claude → main (staging deploys); e2e on staging, then tick R5/R7. Layout decisions (12×16, phones follow one layout, drag + keyboard) are Gabriel's, not yet written in DECISIONS.md. Scratch Neon branch `scratch-r7-drop-test` still to delete.

### 2026-11-22 — Claude (staging deploy + migrations on rework, with Gabriel's OK)
- Staging hadn't deployed since 2026-11-19 (auto-deploy not firing); deployed `6b47f10` by hand, live.
- Ran the four new migrations on `rework` (same SQL node-pg-migrate generates, recorded in pgmigrations in file order): old id columns, 61 old tables, `campaign_monsters`, `campaigns.dm_notes`/`initiative`. `rework` now has the 11 app tables + pgmigrations; `npm run migrate` has nothing left to run. Backup of the old tables: Neon branch `rework-backup-pre-r7`.

### 2026-11-22 — Claude (R5.6 monsters + R5.7 DM page, bot/claude; Gabriel unpaused both)
- Rules: `monster.ts` (`monsterToCreature` → the same Creature the sheet blocks read; `healthWord`, `monsterGlimpse` for players, monster HP/ward rules) and `initiative.ts` (server rolls d20 + initiative, sorts, next turn / round). 12 new tests (113 total).
- Migrations (NOT run on rework yet — run after R7's): `1795400000000_create-campaign-monsters` (HP, ward, conditions, exhaustion, notes; cascades with the campaign) and `1795400000100_add-campaign-dm-page` (`campaigns.dm_notes`, `campaigns.initiative`).
- Server: `/api/sheets/monster/:id` (+ /act, /hp, /temp-hp, /conditions, /notes, DELETE). DM sees everything; other members get a glimpse (name, type, health word, conditions). Monster rolls go to a DM-only socket room `campaign:<id>:dm`. DM page: `/api/campaigns/:id/dm`, `/initiative`, `/dm-notes` (DM only).
- Web: `/monsters/:id` (MonsterSheetPage + TraitsBlock, same blocks as the character sheet), `/campaign/:id/dm` (Initiative, Notes, Rolls | Party, Encounter with quick ±, add/remove monster). DM page link on the campaign page.
- Checked on a brand-new empty database (PGlite): every migration up from nothing (= R7.5 fresh-database check, 11 tables + pgmigrations), then an API run as DM and player (permissions, rolls, HP, conditions, notes, initiative, cascade delete), migrations down and up again, and screenshots of both pages on desktop and phone (no page errors).

### 2026-11-22 — Claude (R7.5 content single source, bot/claude; Gabriel chose option A)
- `packages/content/source/` now holds one file per section of `content.json` / `spells.json`, exactly as the server reads it (added `roles.json`, `scaling_rules.json`; four files refreshed from the built pack). `build.ts` just merges them and fails on a file it doesn't know. Rebuilt pack is byte-for-byte identical.
- `npm run content:build` added. Deleted `export.ts`, `type.ts`, `roles_info.json` (old DB-export pipeline). `docs/CONTENT_GUIDE.md` rewritten for the new layout.

### 2026-11-22 — Claude (R7.1, R7.3, R7.4 on bot/claude; Gabriel's names and OKs given in chat)
- R7.1 `cd475a2`: names recorded in DECISIONS.md (Templar, Seer, Tome of Inscription). `RUNE_CALLING = 'Tome of Inscription'` replaces the Rune Weaver aliases (rules, rune model, sheet) — fixes the block sheet never giving Tome of Inscription characters their runed-weapon bonuses.
- R7.3a `9ad1d05`: removed the old creator/editor server code nothing called (~1,300 lines: magicModel, raceModel, classModel, choiceRules, old create/edit functions, notes files).
- R7.3 `8c5aec6`: server reads/writes species_id/role_id/calling_id only; idMap.js deleted; migration `1795360000000_drop-legacy-character-ids` drops race_id, subrace_id, class_id, subclass_id. Every finished character already had species_id/role_id.
- R7.4: `docs/LEGACY-TABLES.md` lists the 61 tables nothing reads (server SQL touches only users, session, characters, character_*, item_runes, campaigns, campaign_members); migration `1795360000100_drop-legacy-tables` drops them (irreversible: `down = false`).
- Neon: backup branch `rework-backup-pre-r7` (br-weathered-fire-ar6nblk0, no compute) made from rework before any migration. Both migrations' SQL tested on throwaway branch `scratch-r7-drop-test` (br-misty-field-arh1pph5): 11 tables left, character/sheet queries work. Delete the scratch branch when done.
- RUN ORDER: merge bot/claude to main and let staging deploy FIRST, then `npm run migrate` on rework (old code still reads class_id).
- Left in R7: R7.5 content single source + fresh-database check (needs a decision on how source/ and content.json relate). Other unused character columns (armor_id, shield_id, spell_slot_level, spell_slots, spell_slots_used, save_proficiencies, rest_locks, boost_*) could go in a later migration.

### 2026-11-22 — Claude (R7.2 one router per resource, bot/claude)
- `routes/api.js` now only mounts one router per resource: auth, account, rolls, characterForm, sheets, characters, inventory, campaigns, content, monsters (+ the JSON error handler). Routes moved, not changed: checked old vs new route lists, 67 = 67, none missing. 101/101 rules tests, typecheck clean.
- Controllers stay `.js` for now (converting them needs `@types/express`).
- R7 next: R7.1 needs Gabriel's names in DECISIONS.md (Paladin/Templar, Druid/Seer, Rune Weaver/Tome of Inscription); R7.3 idMap, R7.4 legacy tables and R7.5 seed involve migrations — ask first.

### 2026-11-21 - grokbot (R6.1 local class names, main `f1f54db`..`c4e2b2a`, not pushed)
- Class and id names in the page modules are local now (camelCase, `styles.x` in the JSX). Page modules no longer use `:global` except `:global(.fixed-bg)` (that div is in index.html). Rules that name a local class need no page check; rules that only name elements keep `:where(html:has(.page))`, and html/body rules use `html:where(:has(.page))` / `body:where(:has(.page))`. Styled ids stay ids (`id={styles.siteTitle}`) so specificity is unchanged; unstyled class names and ids nothing refers to were removed from the JSX (ids used by labels, aria or tests stay). Each page's dead rules (old nav copies, old sheet leftovers) are gone; the stale char_create.css comment is gone.
- Shared components have their own modules: `SiteNav.module.css` (the nav rules the 6 nav pages used to copy), `TabList.module.css`, `features/inventory/ItemShop.module.css`. SiteNav, TabList and LogoutLink take `className`; WeaponFilter and ArmorFilter take `className` / `selectClassName` (ItemShop passes its `.filterContainer` / `.field`). The nav drift between pages is kept through `<SiteNav className={styles.nav} />` and a few rules at the end of the page module: Home (desktop width 85vw, no padding, `margin: 1em 0`), CampaignPage (mobile text colour), Profile (mobile dropdown border, no desktop hover colour on dropdown links). Unifying those is Gabriel's call.
- campaign.spec finds the invite code by its "Invite code" label (the class is hashed now).
- Checks: typecheck + build after every commit; rules 101/101; Playwright 17/17. The SiteNav and TabList commits were checked with computed-style dumps and screenshots (no differences); per Gabriel, the later commits were not screenshot-checked because the layout is going to change.

### 2026-11-21 - grokbot (R6 CSS Modules, main `bf2b641`..`20a862c`, not pushed)
- Every page that used `usePageStyle` now imports its own `pages/<Page>.module.css` (CampaignList, CampaignPage, CreateCampaign, HomePage, InventoryPage, JoinCampaign, LoginPage, ProfilePage, RegisterPage, SettingsPage). One commit per page; `usePageStyle.js` is deleted.
- How the page sheets are scoped: each page puts `styles.page` on its `<main>` (and on its error `<p>` and `<Loader>`), and every rule is written `:global :where(html:has(:local(.page))) <old selector>`. `html` / `body` / `*` rules hang the check on that element instead (`body:where(:has(.page))`), and `body.subpage` became `body:has(.page)`. `:where()` adds no specificity, so every rule weighs what it did, and a page's rules only apply while it is on screen, as before. Class and id names stay global because SiteNav, TabList, ItemShop and the filters are styled by whichever page shows them. Turning those into local names is follow-up work, page by page.
- Shared CSS: `components.css` split into `styles/base.css` (global input/select rules, still imported in main.jsx) and `features/inventory/ItemDetails.module.css` (the details popup, local class names). `loader.css` became `components/Loader.module.css`; Loader takes an optional `className`. `themes.css` stays global. Dead rules dropped: `.tile-icon`, `.spell-build-box`.
- `charSheet.css` + `sheet-subpage.css` became `InventoryPage.module.css`: the 340 of 452 rules that name a class or id used nowhere in `src/` or `index.html` were dropped (old sheet leftovers). `char_create.css` was imported by nothing and is deleted.
- Checks: before/after Playwright screenshots of all 10 pages at 1440×900 and 390×844 (plus the inventory tabs and details popup, the block sheet and the character form), in dev and in production builds: identical apart from 2–72 px of anti-aliasing noise that also shows up between two runs of the same build. Typecheck and build clean after every commit; rules 101/101; Playwright 17/17.
- Bundle: the CSS moved out of the JS (JS 621 → 451 KB, CSS 55 → 214 KB; about the same in total).

### 2026-11-21 - grokbot (R5.5 money, conditions, sheet swap; bot/claude `e7fd9ae`, `f94cf65`, `46ec4b5`)
- Money: owner's migration `1795282460378_add-character-money` (copper, silver, gold, crowns, oracles). Rules `money.ts` (purse, checks, presets). POST `/api/sheets/character/:id/money` (owner or DM, one atomic UPDATE, "Not enough silver."). Character form Gear tab: three default money buttons (Impoverished 10 cp, Average +10 sp, Wealthy +10 gp), drafts only; a finished character's money changes on the sheet. PurseBlock on the sheet's Gear tab.
- Conditions: POST `/api/sheets/character/:id/conditions` { conditions?, exhaustion? } (owner or DM; rules `checkConditionsRequest` / `applyConditions`). PATCH `/api/characters/:id/state` is gone. The Sigil hit button no longer spends embers.
- Swap: `/characters/:id` is the block sheet (`?new=1` is ignored). Deleted `apps/web/src/sheet/`, SheetSwitch, `apps/web/src/dice.ts`, the web utils only the old sheet used (background, glyphs, runes, stats) and the old spell book routes. ItemShop / ItemDetails moved to `features/inventory` (inventory page).
- Kept, though the web no longer calls them: `/api/roll`, GET `/api/characters/:id` (e2e tests read it), equip/unequip, dual-wield / two-hands / soul-brand / sigil-mark and the rune routes. The block sheet has no equip or rune controls yet. The old sheet's rules in `charSheet.css` stay (the inventory page loads that file).
- Checks: 91/91 rules tests, typecheck, build, e2e 13/13 on 4001/5174.
- Next: equip and rune controls on the block sheet (or drop those routes); R5.6/R5.7 need the owner's OK for their migrations.

### 2026-11-21 - grokbot (R5.4-R5.5 missing pieces, bot/claude `e7fd9ae`)
- Owner's calls: embers, cracks and breach saves are gone; Body Magic (its once-per-rest spells, Lantern/Mending runes) is stashed; money is the owner's to write.
- Rules: `packages/rules/src/features.ts` (uses per rest), `sheetState.ts` (spendFeatureUse, takeRest ported from the old rest(), spendSlot, castSpell), `spellbook.ts` (learn/prepare caps, moved out of apiSpellController). Creature gains `restUses`, `spellLimits` and per-feature `key` / `perRest` / `diceNow`. Tests: `sheetState.test.ts`, `spellbook.test.ts` (82/82).
- Server: POST `/api/sheets/character/:id/feature` | `/rest` | `/cast`, GET+POST `/spellbook` (owner or DM). Old spell routes now share `changeSpellbook()`. No migration: uses `rest_uses`, `used_slots`, `conditions`, `exhaustion`, `character_spells`.
- Web: FeaturesBlock (uses left + Use), RestBlock, SpellsBlock casts through `/cast` (the browser no longer spends slots), SpellBookBlock (prepare / action / forget / learn). e2e `sheet-new.spec.js` passes on 4001/5174.
- Left: money (owner); then swap the default sheet. ConditionsBlock/exhaustion still save through PATCH /state (owner only).

### 2026-11-20 — Claude (R5.4–R5.5, bot/claude `e185d8e`)
- New sheet at `/characters/:id?new=1` (old sheet stays the default): `apps/web/src/features/sheet/` — CharacterSheetPage + blocks SheetHeader, HealthBlock, CoreStatsBlock, StatsBlock (stats + skills), ConditionsBlock (+ exhaustion), ActionsBlock (weapons, bonus actions, Soul/Runic/Sigil), SpellsBlock (slots, cast level, cast/damage), InventoryBlock, FeaturesBlock, RollFeed. One `Sheet.module.css` with theme variables, laid out like the sheet mockup.
- Every roll goes through `/act`; initiative, stats and skills are `kind: 'check'` (bonus from the Creature). 68/68 rules tests, typecheck, build OK. New e2e `sheet-new.spec.js`. Not yet seen in a browser.
- Still on the old sheet only (do before swapping): feature activation (embers, per-rest uses, cracks/breach), rests, Body Magic once-per-rest spells, lanterns/Mending runes, spell book (learn/prepare), money. Spell slots are still spent from the browser.
- Next: owner compares ?new=1 with the old sheet; then the missing pieces, the swap (R5.5 end), and R5.6/R5.7 (need migration OK).

### 2026-11-20 — Claude (R5.1–R5.3, bot/claude)
- Based on bot/cursor `bbd0db9` (R4 + review fixes 1–3), since main is mid-merge.
- R5.1 `e7d32db`: `packages/rules/src/creature.ts` (Creature type + characterToCreature: AC, initiative, weapons incl. versatile/dual wield/Soul Brand/runed/sigil, fists, skills, spells, embers, cracks, speed), `stats.ts` and `runes.ts` moved into rules (web utils re-export them). Tests check every number against the old sheet's math.
- R5.2–R5.3 `a11ee9a`: `GET /api/sheets/character/:id` -> { creature, canEdit, access } (owner/DM edit, other campaign players view) and `POST /api/sheets/character/:id/act` { actionKey, kind, castLevel?, extra?, featureKey? } — server finds the action, rolls, remembers a natural 20 (in memory) for the next damage. Rules in `actions.ts`.
- 67/67 rules tests, typecheck clean, routes load. NOT run against the database from here (this shell can't reach Neon): needs a check on port 4001.
- The old sheet still rolls through /api/roll; the new blocks (R5.4–R5.5) will use /act. Spell slot spending is still client state.
- Next: R5.4 blocks + R5.5 Character layout. R5.6/R5.7 need the owner's OK for their migrations.

### 2026-11-20 — Cursor (R4 review: finished role and Endurance)
- A finished character's role save also writes `class_id` and `subclass_id`, the same way finish does. A draft still waits until finish. Those columns go away in R7.
- Changing Endurance on a finished character recomputes the stored max with the same gain as a level change: the level-1 CON mod and every later step. Current HP is clamped.
- Checked on ports 4003 / 5176: typecheck, `npm test` (54), form e2e (7 passed, smoke accounts in use).
- R5 is not started.

### 2026-11-20 — Cursor (R4 review: level-up)
- A finished character can change level from the header, up to 20, and down. The gain is the old editor's: hit die / 2 + 1 + CON mod, at least 1. `leveledMaxHp` matches `startingHp`. Stored max stays the base; current HP is clamped and not refilled. Drafts still get HP only when they finish.
- Checked on ports 4003 / 5176: typecheck, `npm test` (54), form e2e (7 passed, smoke accounts in use). A finished warrior gained one hit-die step at level 2 and lost it again at level 1.
- R5 is not started.

### 2026-11-20 — Cursor (R4 review: max level 20)
- Owner's decision: maximum level is 20. Recorded in `docs/DECISIONS.md` and `docs/PLAN.md`. One constant, `MAX_LEVEL` in `packages/rules/src/characterForm.ts`. The model, the options check, and the header dropdown use it.
- Level 21 is refused. A character already above 20 keeps that level (it stays in the dropdown as one extra option) and can be saved or lowered. It cannot be raised. The two characters on `rework` above 20 were not changed.
- Checked on ports 4003 / 5176: typecheck, `npm test` (53), form e2e (7 passed, smoke accounts in use).
- R5 is not started.

### 2026-11-20 — Cursor (R4.9)
- Home "New character" and the sheet Edit link open the new form. `/api/home` lists draft rows under Unfinished (delete uses the existing character delete). The old `/create_char` pages, `/edit-old`, and `req.session.charDraft` are gone.
- A finished character can save role, traits, and gear on this form. Rerolls stay locked after finish. Changing the level of a finished character is refused ("not ready yet") — this slice does not add level-up math.
- PLACEHOLDER until `docs/DECISIONS.md` (unchanged): gifts 1, plus 1 at levels 4 and 8; rerolls unlimited while `is_draft`; callings do not add proficiencies; starting money is 10. Gift ids still live inside `stat_rolls`.
- Left in place because other code still shares the file, and nothing else imported the deleted pages: `createCharacter`, `getEditCharacter`, `updateLevel`, `updateAbilities`, `applyBoostResult` in `characterModel.js`; `listStartingGearForRole` in `content.js`; `utils/choiceRules.js`; `apps/web/src/styles/char_create.css`. Kept `background.js` and `glyphs.js`.
- Checked on ports 4003 / 5176: typecheck, `npm test` (53), `npm run test:e2e` (9 passed, smoke accounts `smoketest` and `smoketest2` in use). The new character test walks the form, finishes, and rolls to hit.
- R4 is done. R5 is not started.

### 2026-11-20 — Cursor (R4.8)
- Inventory tab. Proficiencies come from the role. `armorTypesFromProf` and `weaponCategoryNamesFromProf` now live in `packages/rules/gear.ts`; the server re-exports them. Weapon and armor options are marked proficient or not.
- PLACEHOLDER until `docs/DECISIONS.md`: callings do not add proficiencies, and a new character starts with 10 money. The browser cannot send a different amount.
- Auto default (`POST /api/characters/:id/form/gear/default`) fills this tab only: first proficient weapon and armor, equipped. Finish shows the missing lines when it refuses, and opens the sheet when it succeeds. The equipped weapon is on the sheet.
- Checked on ports 4003 / 5176: typecheck, `npm test` (54), `npm run test:e2e` (9 passed, smoke accounts in use).
- Next is R4.9.

### 2026-11-20 — Cursor (R4.7)
- Personality tab. The alignment chart is the real 3 by 3 (law axis by good axis). Upbringing, lifestyle and outlook save with the state each pick gives. A wildcard pick sends its chosen state; every other pick's state comes from the pack.
- Two matching states are refused in the rules, before the database constraint `characters_personality_states_differ` can turn the save into a 500. No race element and no race spell.
- Checked on ports 4003 / 5176: typecheck, `npm test` (50), `npm run test:e2e` (8 passed, smoke accounts in use). Lawful Good, Orphan, Solitary and Confident survived a reload. A second pick forced onto the same state was refused.
- Next is R4.8.

### 2026-11-20 — Cursor (R4.5 fix, after R4.6)
- Finished characters keep the old editor at `/characters/:id/edit-old`. The sheet Edit link goes there when `is_draft` is false. Drafts still use `/characters/:id/edit`.
- Role-tab saves and every traits save (rolls, placements, bonuses, gifts) are refused on a finished character until R4.9. The role tab shows a failed load instead of a blank page.
- Next is still R4.7.

### 2026-11-20 — Cursor (R4.6)
- Traits tab. `POST /api/characters/:id/stat-rolls` rolls one 4d6-drop-lowest (or resets placements / all 8 rolls). The traits save sends roll indexes, the +2, the +1, and gift ids. The server looks up the dice and writes the scores. Same stat may take both bonuses.
- Gift ids are stored inside `stat_rolls` (with the rolls and the placement). There is no gifts column, and this slice does not add one.
- PLACEHOLDER until `docs/DECISIONS.md`: rerolls are unlimited while `is_draft`, and refused after finish.
- Checked on ports 4003 / 5176: typecheck, `npm test` (48), `npm run test:e2e` (7 passed, smoke accounts in use). A saved Might score was the stored roll + 3, not a number sent by the browser. A repeated index and too many gifts were refused. After finish, another roll was refused.
- Next is R4.7.

### 2026-11-20 — Cursor (R4.5)
- Role & calling tab. `checkRoleTab` in `packages/rules`: a calling below level 3 is refused, skills must be exactly the role's list, feature picks are checked. Saving the header below level 3 clears the calling and its picks. The role's other picks stay.
- Choice features moved into `choiceFeaturesFor` / `checkChoicePicks` (`packages/rules`). The server and the old creator call those instead of keeping a second copy. Divine Blessing rows are still added by the server before the check, because they are not create-time features.
- Rune thumbnails: `node scripts/thumbs.js assets/glyphs/classes` (18 WebP files).
- No new placeholder. Checked on ports 4003 / 5176: typecheck, `npm test` (45), `npm run test:e2e` (6 passed, smoke accounts in use). A role save survived reload. Level 3→2 hid the calling. A hand-edited calling and a skill outside the list were refused.
- Next is R4.6.

### 2026-11-20 — Cursor (R4.4)
- Species & look tab: species, sub-species or variant, eye color, that species' sizes, optional look. The picture is an 88px WebP thumbnail; a tap shows the full PNG and a second tap closes it. Picking a sub-species switches the picture.
- `scripts/thumbs.js` (sharp) wrote 176px WebP copies to `assets/races/thumbs/` (44 files, about 1.6 KB each). The picker does not load the big PNGs until the picture is opened.
- No new placeholder. Sizes above Large were already refused by `sizeOptions` / `checkSpeciesTab`. Checked again with a hand-edited `size_id: 5` (Enormous) — the server answers 400.
- Checked on ports 4003 / 5176: typecheck, `npm test` (40), `npm run test:e2e` (5 passed, smoke accounts in use). A species save survived reload. A hand-edited size of Enormous was refused.
- Next is R4.5.

### 2026-11-20 — Cursor (R4.3)
- Form shell in `apps/web/src/features/character-form/`: header (name, level, portrait), five tabs in the URL (`?tab=`), `/characters/new` creates a draft and `/characters/:id/edit` edits it. Server errors show under Save.
- Old `/create_char` routes still work. `/characters/:id/edit` is the new form now, so the sheet's Edit link already opens it. The old editor files stay until R4.9.
- Checked on this worktree (ports 4003 / 5176): `npm run typecheck`, `npm test` (40), `npm run test:e2e` against `http://localhost:5176` — 4 passed. Smoke accounts were in use for that run. A draft survived a tab change and a reload; an empty name shows the server's error.
- Next is R4.4.

### 2026-11-20 — Claude (R4.2, in the main folder at the owner's request, left uncommitted for him)
- Rules: `packages/rules/src/characterForm.ts` (checkHeader, checkSpeciesTab, missingForFinish, startingHp) + `test/characterForm.test.ts` — 40/40 tests, typecheck clean.
- Server: `models/formPack.js` (pack + looks, shared), `models/characterFormModel.js`, `controllers/characterFormController.js`; routes in `routes/characterForm.js`: POST /characters, GET /characters/:id/form, PUT /characters/:id/form/:tab (header + species so far), POST /characters/:id/finish. Home hides drafts.
- Migration `1795226573999_character-form` is applied on `rework` (checked). SQL checked with EXPLAIN on rework; endpoints NOT run end-to-end (this shell can't reach Neon) — the owner tests them in the browser.
- Finish can't succeed yet: it needs a role and stats, which come with R4.5/R4.6.

### 2026-11-20 — Claude (setup commit)
- Committed R3 (`2d5c775`) with the owner's OK; ticked R3 and Stage 1 step 6.
- Parallel work: one worktree + branch + ports per AI (table in `AGENTS.md`), `scripts/new-worktree.ps1` to make them, Vite reads `PORT`/`WEB_PORT` from `.env`, `.gitattributes` merges this log without conflicts.
- Worktrees not created yet — the owner (or grokbot) runs the script on Windows.

### 2026-11-20 — Claude (later)
- Added `docs/CHECKLIST.md`: one box per guide step and gate, with tick rules. AGENTS.md now tells every AI to use it.

### 2026-11-20 — Claude
- Added `AGENTS.md`, `CLAUDE.md`, `docs/PROGRESS.md`, `docs/PLAN.md`, `docs/specs/` so Claude and grokbot share one plan.
- Repo moved to `C:\Users\gdebo\Projects\project-tenebris` (by grokbot). Checked after the move: git history and uncommitted R3 work intact, `.env` on `rework`, 24/24 tests, typecheck clean.
- No code changed.
