# Spec — Turns: movement, actions, the card and the sheet (side track)

Gabriel asked (2026-11-30) whether a token's speed limits how far it goes. Today (checked in `moveToken`,
`apps/server/src/controllers/sceneController.js`):

- **Each single move** by a player is capped by the token's speed (the character's sheet, the monster's stat block,
  30 ft for a summon), and ground costs count (rough +1, climbing / steep +2, deep water double without a swim speed).
  The DM isn't capped (200 hexes).
- **Nothing tracks movement already used**: a player can move a full speed, then again, as often as they like.
- **Moves aren't tied to whose turn it is.**
- The token's card is step 17's **Act menu**: it lists the token's attacks and spells and the board takes the target.

**Status: E1–E8 built and checked (2026-11-30, branch `feat/board-tune`); see "As built" at the end.**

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
11. **Reactions ask when their condition is met** (Gabriel, 2026-11-30): "Reactions should have an activation
    condition. When met, a pop up asks the player if they'd like to use it. Like when targeted or when another person
    is targeted or when a spell is cast." So a reaction is never picked from the action block on its own: the server
    sees its condition happen during someone else's act, pauses that act, and asks the player (if their reaction is
    unspent) whether to use it.
    - Claude's notes: the content pack has **no trigger field** today (about 225 reactions carry dice, saves, bonuses,
      nothing that says when). Each needs one, e.g. `trigger: 'targeted' | 'ally_targeted' | 'spell_cast'`, plus a
      range for "another person" (an ally within N ft). The pause needs a time limit (so a player who walked away
      doesn't hold up the table) and an answer the server waits on; the act's dice are rolled only after it.
      Gabriel (2026-11-30): the pop-up waits **10 seconds**; **monsters' reactions ask the DM the same way**.
12. **A summon gets its own turn and sheet** (Gabriel, 2026-11-30): its sheet is a **monster stat block from the
    pack**, picked when it's placed, and owned by the player who summoned it; it **rolls its own initiative** and
    takes its own turn, with its own movement, action, bonus action and reaction.
    - Claude's notes: a token already has `owner_id` and `campaign_monster_id`, so a summon can be a campaign monster
      owned by a player: its key in the turn order is then `monster:<id>`, and E2's code charges it like any monster.
      Its owner (not only the DM) may move and act with it on its turn, and its stat block shows in the owner's
      action block, not only in the DM window. Whether `campaign_monsters` needs an owner column (a migration, one at
      a time with Gabriel's OK) is to be checked when the step starts. Today's summons (name only, 30 ft) stay as
      they are until then.

## Steps

- **E1 Rules:** a per-turn record for each creature in the fight (feet moved, Dashes, action, bonus action,
  reaction used), movement left, what a move / an act / a Dash spends, the reset at the start of its turn, and who
  may act now (a player: on its turn, or when no fight is running; the DM: always). Pure functions with tests.
- **E2 Server:** the record lives with the turn order; moving checks whose turn it is and what's left, and spends it;
  acting spends the action / bonus action / reaction; a Dash route; the reset when the turn moves on.
  **Built** (2026-11-30, `0fa3efa`): see the Log in docs/PROGRESS.md. Today a summon has no record and goes on its
  owner's turn; E2c replaces that.
- **E2b Reactions on a trigger** (item 11): a `trigger` for each reaction in the content pack; the server finds whose
  unspent reaction an act sets off, pauses the act and asks that player (a pop-up, with a time limit); a yes spends
  the reaction and applies it before the act's dice. Reaction-cost acts leave the action block.
- **E2c Summons as creatures** (item 12): placing a summon picks a monster stat block from the pack for it, owned by
  the player; it's in the initiative roll; its owner moves and acts with it on its own turn, charged like anyone.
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

## As built (2026-11-30, Claude)

| Step | Commit | Where |
|---|---|---|
| E1 | `c9a7f00` | `packages/rules/src/turns.ts` |
| E2 | `0fa3efa` | `uses` in `campaigns.initiative` (no migration); `withTurnOrder` (row lock) in `dmModel.js`; `turnKeeper.js` (`chargeOf`); `POST /api/tokens/:id/dash` |
| E2c | `967b412` | a summon is a campaign monster (stat block from the pack) owned by the player: `monster:<id>` in the turn order; the summon form asks "What is it?" |
| E2b | `8c20400` | `packages/rules/src/reactions.ts` (`REACTIONS`: when each reaction happens and what it does, by name); `reactionAsk.js` (10 s, room `user:<id>` or the DM room); `POST /api/reactions/:id`; `ReactionAsk.tsx` |
| E3 | `75e4219` | `ActCard.tsx` (movement left, Dash, marks, Attack, Sheet); `turnBudget.ts`; the path preview is back **in a fight, on the token's turn only**, red past what's left |
| E4 | `cea0402` | `ActionBlock.tsx` (by action / bonus / reactions ready, Dash); `SheetDash.tsx` + `POST /api/characters/:id/dash` |
| E5 | `6e7972a` | `/campaign/:id/dm-window` (`DmWindowPage.tsx`, `Minimap.tsx`); "DM sheet" button on the board |
| E6 | `6259b8e` | "Players' view" on the DM's board (`?tv=1`): `GET …/scene?view=players`, `join-campaign` with `{ view: 'players' }` leaves the DM room |
| E7 | `4a0ff92` | `EyeCamera.tsx`; "Eyes" view button; the board hides what that token can't see (`visibleFrom`) |
| Look-through (2026-12-01) | `46c5e5b`…`4ff1803` | fixes after looking at it at real screen sizes: see the Log in docs/PROGRESS.md |
| E8 | see Log | `tests/e2e/turns.spec.js` (2 tests, local, smoke accounts, a throwaway tale) |

Decisions made while building (Gabriel can change any):
- **Who is charged** (`chargeOf`) — **kept by Gabriel 2026-12-01** ("used on the player/monster's own turn"): a player off their turn in a fight is refused; on a creature's own turn its moves and acts
  are counted, **the DM's too** (a monster has a real budget and can Dash); the DM off a creature's turn is free (fixing a
  token's place doesn't eat its next turn); out of a fight nothing is counted (one speed per move for a player).
- **Reactions not in `REACTIONS` are never offered** — **kept by Gabriel 2026-12-01** (stay hidden; spell work comes first). Left out on purpose: Downy Descent (falling), Rimeward and Ride
  the Bolt (need damage types), Crushing Undertow (moving away), Ochre's five (no effect written). A "damaged" reaction
  is decided on the act before armour reactions change it.
- **Nobody connected, no question** — **kept by Gabriel 2026-12-01**: a reaction's owner with no screen open isn't waited for.
- **The DM window's monster HP** — **kept by Gabriel 2026-12-01** — comes from the DM page's data; the board itself still never sends monster HP.
- **First person** — **kept by Gabriel 2026-12-01** — hides on this screen what the token can't see; the server's own fog still decides what reaches a player.
