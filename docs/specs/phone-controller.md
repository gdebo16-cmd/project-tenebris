# Spec — The phone remote (`/play`), step 20

Stage 4, step 20: **Done when a player takes a full turn using only their phone.** The TV shows the board; each
player holds their phone like a game remote. Written 2026-12-03 (Claude, from Gabriel's answers).

## Decided by Gabriel (2026-12-03)

1. **It looks like a genuine remote**, not a web page: one screen, no scrolling, big thumb-sized controls.
2. **An arrow pad moves the token**, and on actions that need a target (Attack, Help) the same pad **cycles through
   the targets**.
3. **Targets are the creatures in reach**, nearest first ("Bandit · 15 ft").
4. **Round buttons with symbols open parts of the sheet** as **drawers that slide in**:
   **Actions** (spells, weapon attacks and features), **Rolls**, **Inventory**, **Spellbook**, **Rest**, and
   **Full sheet**.
5. **The health bar is part of the remote**, with buttons to change it (for when the board's rules don't work it out
   for any reason). **No conditions drawer:** the DM applies conditions; the remote shows them as small notes under
   the health bar ("Bleeding").
6. **The board's actions are on the remote too:** Attack, Hide, End turn and the rest of the action bar.
7. **Joining is by a QR code on the TV**: scanning it opens the remote for that campaign.
8. **Up on the pad is up on the TV right now:** the TV tells the server which way its camera faces (rounded to a hex
   side), and the phone turns its arrows to match.
9. **Stepping through targets:** any arrow; up-right / down-right / down = next, the others = previous.
10. **While a player's remote is open, they act only from it:** their laptop's board doesn't offer them the action
    bar or moves (it says "Playing from your phone").
11. **The phone stays awake** while the remote is open (the screen wake lock).
12. **A buzz when your turn starts** where the phone can (Android); on every phone the top line turns amber.
13. **A trackpad, not arrow buttons** (Gabriel, after P4): "holding your finger in a direction moves the piece
    continuously in the closest angle to your finger ... swiping cycles the options, like attack target". Trackpad
    only, no arrows. (Built: see "Trackpad" under P4. The arrow wording below is from before this.)

Already decided earlier (`turn-economy.md` point 7): the server rules are the same for every screen; the phone reuses
the action pieces; the TV never shows a player's actions or sheet.

## What it looks like (portrait phone)

```
 ┌──────────────────────────────────────┐
 │ Pip · Level 3              YOUR TURN │  name, and whose turn it is (amber on your turn)
 │ ████████████░░░░░     18 / 24   +4   │  health bar (temp HP after it)
 │ Bleeding · Prone                     │  conditions as small notes
 │      [ − ]     [ 5 ]     [ + ]       │  amount, damage, heal
 │ 15 of 30 ft · ● action ● bonus ● reaction │
 │                                      │
 │               ▲                      │
 │           ◤       ◥                  │  the pad: a hexagon with six arrows,
 │               OK                     │  one per side of a flat-top hex
 │           ◣       ◢                  │
 │               ▼                      │
 │                                      │
 │  Attack Dash Dodge Help Hide …       │  the board's actions (BA1's action bar),
 │                      [ End turn ]    │  icon over word, End turn in amber
 │                                      │
 │  (⚔) (🎲) (🎒) (📖) (☾) (▤)            │  drawers: Actions, Rolls, Inventory,
 └──────────────────────────────────────┘  Spellbook, Rest, Full sheet
```

- **The pad** has six arrows because the grid is flat-top hexes: up, up-right, down-right, down, down-left, up-left
  (a flat-top hex has no straight left or right side). **One press = one hex.** OK in the middle confirms.
- **Move mode** (the normal one): each arrow press asks the server to move one hex; the server checks it as for the
  board (whose turn, movement left, walls, ground costs). The phone moves the token at once and puts it back if the
  server says no (the optimistic moves from the board). Movement left updates on every press.
- **Target mode** (after Attack or Help): the arrows step through the creatures in reach, nearest first; the **TV
  rings the one picked**, so the player can look up at the TV, not down at the phone; OK declares the attack (BA2's
  declared attack), and the Actions drawer opens with the weapons and spells that reach that target (BA2's card).
  Back (or Attack again) cancels.
- **The drawers** slide up from the bottom over the pad, holding the sheet's own blocks (the same code as the sheet,
  not a copy). A swipe down or the button again closes one. **Full sheet** opens the character sheet page itself.
- **Reactions and the death boxes** show on the remote too: a reaction asks in a pop-up (as on the sheet); at 0 HP
  the health bar turns into the 3 + 3 death boxes and the death roll button.

## Steps

- **P1 The page and joining.** A new page `/campaign/:campId/play` (phone layout only), with the player's character
  for that campaign (each player has one character per tale, chosen on the tale's page). The TV's dock has a **Join**
  button that opens a big QR code linking to it in the middle of the screen (Gabriel, 2026-12-03); the campaign page
  gets a **Remote** button for players. Logged out → the login page, then back to the remote.
  The screen wake lock.
  **Done when:** scanning the QR on the TV opens the remote for your character.
- **P2 Health on the remote.** The health bar (current, max, temp), the amount and − / + buttons, through the same
  server routes as the sheet; conditions as small notes under it. At 0 HP: the death boxes and the death roll.
  **Done when:** a change on the phone shows on the sheet and the TV at once, and back.
  **Built 2026-12-03 (Claude):** `features/play/RemoteHealth.tsx` (the bar with the numbers on it, the notes, − amount +
  and Ward, the death boxes and Death roll at 0 HP) and `features/play/useLiveSheet.ts` (the remote listens to the
  table's news and reloads the sheet when its token's HP or conditions change). Checked in a throwaway tale: phone
  Damage 1 -> the board's token 8/9; the DM's Heal 1 -> the phone 9/9 without a reload; the DM's Bleeding -> the note;
  0 HP -> the death boxes. Not covered: the sheet page itself still only reloads on focus (as before the remote).
- **P3 The pad moves.** The six arrows, one hex per press, movement left; up follows the TV's camera.
  **Done when:** a player walks round a wall to a spot using only the pad, and is stopped when out of movement.
  **Built 2026-12-03 (Claude):** `features/play/RemotePad.tsx` (the hexagon pad, movement left and the action / bonus /
  reaction dots above it; one step at a time through the board's move route; off your turn in a fight the arrows wait).
  Up: `sideAlong` / `padSteps` in `@tenebris/rules` (board/hex.ts, unit-tested); the TV's `components/table/board/TvUp.tsx`
  sends the side that points up its screen (it switches only 10° past halfway, so the director's sway doesn't flick
  it), the server passes it on as `tv-up` (kept in memory, sent to a phone as it joins); `features/play/useTvUp.ts`.
  Checked in a throwaway tale, in a fight: up into a wall refused ("A token can't stand there"); up-right, up, up-left
  round it to the hex behind; walking on stopped at "0 ft left"; up on the phone walked the token up the TV screen.
- **P4 The board's actions and targets.** The action bar's buttons and End turn on the remote; Attack and Help switch
  the pad to target mode; the TV rings the pick; OK declares; the attack card rolls. The turn-start buzz and amber
  line. While the remote is open, the player's laptop board doesn't offer them actions or moves.
  **Done when (step 20's own line):** a player moves, attacks and ends their turn using only their phone.
  **Built 2026-12-03 (Claude):** `features/play/RemoteActions.tsx` (the board's own `ActionChoice`, in a 5 x 2 grid; its
  Attack and Help switch the pad to aiming instead of waiting for a board click), `features/play/useAim.ts` (targets in
  reach, foes first then nearest; for Attack as far as the longest single-target weapon or spell, for Help the foes next
  to you; OK declares the attack or helps), the attack card and the reaction pop-up on the remote, `useYourTurn.ts`
  (amber "Your turn", a buzz on Android). Server: `POST /api/tokens/:id/aim` (news only) -> `moments/AimRing.tsx`, a red
  ring on every board (colour: Tune.tsx, 'Turn' aim*); `apps/server/src/remoteSockets.js` (the TV's up, moved out of
  index.js, and who has a remote open) -> `features/table/hooks/remoteQueries.ts`: the player's laptop board says
  "Playing from your phone" instead of selecting their token. `ActionChoice` now takes `messageOf` from sheetTools.ts
  (tableUtils.ts would put the 3D engine in the remote's download).
  Checked in a throwaway tale, in a fight, on an iPhone-sized screen: the top line said "Your turn"; Move down -> 5 ft
  used; Attack -> "Attack Bandit · 5 ft"; a socket standing in for the TV heard the aim; OK -> the attack card; a weapon
  rolled (action used, the aim ring cleared); End turn -> the Bandit's turn, top line "Bandit's turn"; the server's
  remote list went 0 -> 1 -> 0 as the remote opened and closed. The whole remote fits one 390 x 664 screen.
  Not seen: the red ring by eye on the TV; the laptop's "Playing from your phone" (the list it reads was checked).
  **Trackpad (Gabriel, decision 13; built 2026-12-03):** `features/play/useTrackpad.ts` (the touch handling) and
  `RemotePad.tsx` (the hexagon, faint marks for the six sides, the held one lit). Moving: hold off the middle; the side
  nearest the thumb is the way; one hex at once, then one every 280 ms while held, each after the server's answer; slide
  round to turn; a refused step stops walking that way until you turn or lift; the middle does nothing; a buzz per step
  (Android). Aiming: a swipe right / down = the next target, left / up = back; a tap anywhere = OK.
  Checked (mouse as the thumb, iPhone-sized screen, throwaway tale): held up 2 s -> two hexes, then stopped at a wall
  with the server's reason; a quick touch down-right -> one hex; hold down then slide to down-left -> turned; the middle
  -> nothing; aiming between two bandits: swipe right -> the other one, swipe left -> back, tap -> the attack card.
- **P5 The drawers.** Actions (spells, weapon attacks, features), Rolls, Inventory, Spellbook, Rest, Full sheet.
  **Done when:** everything a player does during a fight can be done from the remote.
  **Built 2026-12-03 (Claude):** `features/play/RemoteDrawers.tsx`: six round buttons (icon over word: Actions, Rolls,
  Inventory, Spellbook, Rest, Sheet; new HUD icons dice, bag, book, moon). A drawer slides up over the pad, above the
  buttons (they stay, to switch drawers), with the sheet's own blocks from `blocks/registry.tsx` inside the sheet
  context: Actions = Dash + the actions block + the spells to cast + features; Rolls = core stats, stats, skills;
  Inventory = money and gear; Spellbook = the spell book; Rest = rest. Tile blocks get a height of their own in the
  drawer (`RemoteDrawers.module.css`: core 110, stats 230, skills 400 px). The last roll's result shows at the drawer's
  top. Closes with its button again, the ×, a tap above it, or a swipe down on the handle.
  Checked (iPhone-sized, throwaway tale): each drawer opens with its blocks; Might rolled from Rolls ("Might roll: 11",
  shown in the drawer); the button again and the × close it; no page errors. Not tried: casting a spell (the test
  character has none), using a potion, and resting (they'd change the shared test character).
- **P6 The check.** An e2e test on a phone-sized screen: join, move, attack, end turn, take damage.
