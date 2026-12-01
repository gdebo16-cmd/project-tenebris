# Spec — Turns: movement, actions, the card and the sheet (side track)

Gabriel asked (2026-11-30) whether a token's speed limits how far it goes. Today (checked in `moveToken`,
`apps/server/src/controllers/sceneController.js`):

- **Each single move** by a player is capped by the token's speed (the character's sheet, the monster's stat block,
  30 ft for a summon), and ground costs count (rough +1, climbing / steep +2, deep water double without a swim speed).
  The DM isn't capped (200 hexes).
- **Nothing tracks movement already used**: a player can move a full speed, then again, as often as they like.
- **Moves aren't tied to whose turn it is.**
- The token's card is step 17's **Act menu**: it lists the token's attacks and spells and the board takes the target.

**Status: E1 (rules) and E2 (server) built; E3–E8 not started.**

## Decided by Gabriel (2026-11-30)

1. **A player moves their token only on its own turn, or freely when out of combat** (no turn order running). The DM
   can always move anything.
2. **Per turn, tracked and reset when the token's turn comes round:** movement (feet used out of its speed), the
   action, the bonus action, the reaction.
3. **Dash** is a button **on the card and on the character sheet**; it uses the action and adds another full speed of
   movement this turn.
4. **Movement left shows** on the card ("Movement: 15 of 30 ft left") and on the path preview (red past what's left).
5. **The card holds only movement, plus an Attack button:** Move, Dash, the movement left (and the action / bonus /
   reaction marks). **Attack** pulls up the character sheet's **action block** (its attacks and spells) in a side
   panel beside the board (Gabriel, 2026-11-30: "an attack button that pulls up the action block to the side on
   click"). Picking one there turns the board into "click the target" (or "click where the area goes"), as the Act
   menu does today; the server still rolls and applies it, and marks the action (or bonus action / reaction) used.
   A link to the full character sheet stays on the card too.

6. **The table (VTT) never shows monster abilities** (Gabriel, 2026-11-30): the DM has a separate DM screen with the
   monster sheets, and the table may be up on the TV. So on the table a monster's card holds only movement (move,
   movement left, Dash): no Attack button, no stat lines. Monster attacks and spells are picked on the DM screen.
   **Today's step 17 card leaks this:** it shows a monster's attacks to the DM on the table page. E3 fixes it.
   A player's Attack button opens only their own character's action block, on their own device.
7. **Where the phone controller fits (Stage 4):** the rules and server parts are the same for every screen; the
   action block is built as one piece the phone `/play` page reuses, and the table stops opening it for a player who
   is connected by phone (and never shows it on the TV host view).
8. **Gabriel's idea 1 (2026-11-30), how each person acts:**
   - **The DM** on the board has a button that opens the **DM sheet in a separate window**. The board shows what the
     players should see (monsters moving, hits, damage) but never monster health, abilities or stats.
   - **A player on their own screen:** their Attack button opens the parts of their sheet they need, beside the board.
   - **A player on the phone remote** (QR code, Stage 4): a button on the remote opens parts of their sheet by button.
   - Claude's notes: picking a monster's target can be the DM window telling the board window "click the target"
     (BroadcastChannel if both windows are in one browser, the live socket if they're on two machines). If the DM's
     board window is what's on the TV, it needs the players' fog and no DM-only details (step 21's TV view, early).
9. **One computer, two screens** (Gabriel, 2026-11-30): the board on the TV, the DM sheet window on the laptop.
10. **The DM window has a minimap** (Gabriel named it, 2026-11-30) (Gabriel: "a minimal view on the dm sheet, and that way the main board can
    have the fog of war and the dm still has a layout"). Claude's suggestion: a flat top-down map (2D, no 3D) showing
    everything: hexes, walls, doors, all tokens including hidden monsters, HP, with the party's fog as a dim shade.
    The DM picks a monster's attack beside it and clicks the target on that map, drags monsters on it, Dashes.
    **The TV board is the players' view:** their fog, no monster HP, nothing DM-only. The two windows don't need to
    talk to each other: each talks to the server, which already sends every change to every screen (step 14).

## Steps

- **E1 Rules:** a per-turn record for each creature in the fight (feet moved, Dashes, action, bonus action,
  reaction used), movement left, what a move / an act / a Dash spends, the reset at the start of its turn, and who
  may act now (a player: on its turn, or when no fight is running; the DM: always). Pure functions with tests.
- **E2 Server:** the record lives with the turn order; moving checks whose turn it is and what's left, and spends it;
  acting spends the action / bonus action / reaction; a Dash route; the reset when the turn moves on.
- **E3 The player's card:** movement left, Dash, action / bonus / reaction marks, an Attack button, a link to the
  sheet; the path preview turns red past what's left. Attacks and spells leave the card; monsters get no card on the
  table (their controls are in the DM window).
- **E4 The action block beside the board:** a player's Attack opens their own action block (attacks, spells, Dash)
  in a side panel; picking one starts the board's target picking; spent ones show as used. Built as one piece the
  phone remote reuses in Stage 4.
- **E5 The DM window:** a "DM sheet" button on the board opens it; the **minimap** (flat, top-down: everything,
  hidden monsters, HP, the party's fog as a shade); the monster sheets and action blocks; picking a monster's attack
  and clicking its target on the minimap; dragging monsters; Dash.
- **E6 The TV board is the players' view:** the DM's board shows the party's fog, no monster HP, nothing DM-only;
  the server doesn't send it what it mustn't show.
- **E7 First person** (camera C4, answers in docs/specs/board-camera.md).
- **E8 Check:** a fight on the live board, DM window on the laptop: budgets refuse overlong moves, Dash adds a speed
  and uses the action, a player's attack from the action block and a monster's from the minimap both land and use the
  action, the TV shows no monster stats, everything resets on the next turn.

## Not in this track

- Opportunity attacks, Disengage / Dodge as buttons, readied actions, legendary actions.
