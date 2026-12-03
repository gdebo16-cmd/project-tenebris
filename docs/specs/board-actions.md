# Spec: the board does mechanics, the sheets do the rest (side track)

Gabriel (2026-12-02), after trying the combat: "There's no way for the dm to attack. There's no way to end your turn.
There's no setup for out of combat movement and actions." And: the board should offer only the action a creature
intends to take; everything else is done through the character sheet. "Monsters should work exactly like players.
Every player attacks through their sheet (which the dm can't see) and every monster attacks through the dm sheet. The
only thing done through the board are mechanics, movement, and action choice."

This replaces turn-economy decision 5 ("Attack pulls up the character sheet's action block beside the board") and the
action block that grew from it (weapons, spells, Help, Use an Object, condition rolls, Add affliction all on the board).

**Status: written 2026-12-02 (Claude); Gabriel answered its questions the same day. BA1 to BA6 done (branch `feat/board-ultra`); BA7 not started.** Ask before each step.

## What is there today (checked 2026-12-02)

- **The DM can attack only from the DM window**, a pop-up opened from the board's menu. On the main board a monster
  has no card at all (turn-economy decision 6).
- **Only the DM can move the turn on** ("Next turn" in the DM window and on the DM page). No one can end their own turn.
- **Out of combat** a move goes up to the creature's speed per click, attacks work, and Dash, Dodge, Disengage, Hide
  and Search refuse ("only works in a fight").
- **The board's action block** (`ActionBlock.tsx`, beside the board for a player, in the DM window for anyone) lists
  every weapon and spell, Dash, Dodge, Disengage, Hide, Search, Use an Object, Help, the condition rolls (Break free,
  Pick up weapon, Bleeding save, death roll) and the DM's Add affliction.
- **The sheet** has an Initiative tile ("tap to roll", `CoreStatsBlock.tsx`) and its own action panel. It has no death
  roll boxes.
- **Initiative**: the DM's "Roll initiative" rolls everyone at once, server side.

## Decided by Gabriel (2026-12-02)

1. **The board offers only the action choice**, the same for a player's character and a DM's monster: **Attack, Dash,
   Dodge, Disengage, Hide, Search, Help, Use an Object.** Movement is on the board too.
2. **Attack:** press Attack, click the target on the board. Then the attacker's sheet (the player's character sheet;
   the DM's monster sheet for a monster) shows the weapons and spells that can reach that target, and the roll is
   made there.
3. **Monsters work exactly like players.** The DM picks a monster on the board and gets the same action choice; its
   attack is rolled on the DM sheet. A player's sheet is theirs alone (the DM doesn't see it).
4. **Out of combat: free roam.** Move any distance. The action choice still works:
   - **Attack** starts combat: the attacker rolls to hit and plays out the attack, and then combat starts.
   - **Hide**: the DM decides whether it works (a pop-up for the DM). In combat, the Stealth roll against each foe's
     bar decides, as built in A6.
   - **Dash**: the piece moves faster.
5. **An "Initiate combat" button on the board** (the DM's). Monsters' initiative is rolled at once; each player rolls
   theirs on their own sheet (the Initiative tile), and the lineup fills in as they do. Then the turns are put in
   order. **Each one in the lineup has an x**, to take out a player or monster that isn't taking part.
6. **Help and Use an Object** are in the board's action options.
7. **Add affliction** is a **skull** in the board's toolbar, next to the area effects.
8. **Condition rolls were meant to be manual.** Break free, Pick up weapon and the Bleeding save come off the board
   (the DM handles them by hand). **Death rolls** live in the sheet's **health block**: when the health bar hits 0, it
   shows 3 green and 3 red boxes that fill on a success or a failure, with one roll on every turn after it hit 0.
9. **End turn** (Claude's suggestion, from the first complaint): a button on the token's card on its own turn; the DM
   can end any turn.

## Steps (Claude's suggested order)

- **BA1 The action choice on the board.** One card for any token the person may act for (a player's own character;
  any token for the DM, but never on the TV / players' view): movement left, the eight action buttons, **End turn**.
  The weapon and spell lists, the condition rolls and Add affliction leave the board. The DM window keeps its minimap
  and gets the same card. `End turn`: `POST /api/campaigns/:id/initiative { op: 'end' }` allowed for the creature
  whose turn it is (its owner) and the DM.
  **Done 2026-12-02 (Claude), `0cd43ae`.** `ActionChoice.tsx` is the action choice (the eight buttons, a small
  "What it uses" box for Use an Object, End turn on its own turn), shown on the board's card (`ActCard.tsx`) and in
  the DM window. The board's card now shows for any token the DM picks, monsters included, but not on the TV
  (`TablePanels.tsx`). End turn is `POST /api/campaigns/:id/end-turn { key }` (`endTurn` in `dmController.js`): the
  player who owns the creature whose turn it is, or the DM; `key` names the turn, so a double click can't end the
  next one (409). It runs the same turn-start work as the DM's Next turn (bleeding, poison, the madness wheel).
  `ActionBlock.tsx` is now only the weapons and spells; **Attack still opens it** (beside the board, or under the
  buttons in the DM window) until BA2 moves it to the sheet. Add affliction is `components/dm/AfflictionAdd.tsx` in
  the DM window until BA5. The condition rolls are off the board (their server route stays, for BA6's death roll).
  Out of combat the buttons other than Attack are greyed out ("Out of combat these come in the next steps") until BA4.
  Checks: `tests/e2e/actions.spec.js` (End turn: the player's, a second click refused, not a monster's, the DM's);
  the DM window's card seen by screenshot. **Not yet seen:** the card for a monster on the main 3D board.
  **Then (Gabriel, 2026-12-02: "Most of that card needs to go away", "use the new style of hud for the rest"):** the
  card is now the **action bar**, above the dock: one quiet line (movement left, the action / bonus / reaction dots,
  Dodging and the other marks) and the buttons as icon over word (`ActionBar.module.css`, icons in `HudIcon.tsx`);
  End turn in amber at its end. Gone: the name, the Sheet link, the hints (the HUD's hint line shows them and any
  refusal) and the Use an Object text box. The DM window shows the same bar inline. The attack list beside the board
  and the reaction pop-up's choices now use the HUD's menu rows. Seen by screenshot on a player's 3D board and in the
  DM window.
  **Then (Gabriel, 2026-12-02): the DM window is gone.** The board's "DM sheet" (More menu) opens the **DM page**
  (`/campaign/<id>/dm`: party, encounter with the monster sheets, turn order, notes) in its own window, and BA2 rolls
  a monster's attack there. The DM page now shows the monsters' reaction pop-ups (opportunity attacks included) and
  the madness wheel, as the DM window did. Deleted: `DmWindowPage.tsx`, `Minimap.tsx`, `DmWindow.module.css`, and
  `AfflictionAdd.tsx` (so **Add affliction is nowhere until BA5's skull**; conditions can still be switched on the
  sheets). The DM acts with a monster on the main board (its action bar) until BA2.
- **BA2 Attack through the sheet.** Attack, then a click on the target, makes a **declared attack** (attacker,
  target) that the server keeps and sends to the attacker's screens. The attacker's sheet (the character sheet, or the
  DM page's monster sheet) then shows "Attacking the Bandit" with only the weapons and spells that reach it; picking
  one rolls through the existing act route (range, sight, edges, reactions, the feed: all as now). It can be cancelled.
  Help also takes a target on the board, but needs no sheet.
  **Done 2026-12-02 (Claude; Gabriel: "Go for it").** Board: **Attack** (the action bar) puts the board into "click
  the target" (`DECLARE` in `features/table/hooks/attackQueries.ts`); the click sends `POST /api/tokens/:id/declare
  { target }`. While one is declared, Attack shows pressed, and pressing it again cancels it. Every board at the table
  (the TV too) shows "Pip attacks the Bandit" under the turn bar (`AttackBanner.tsx`, `GET /api/campaigns/:id/attacks`).
  Sheet: a card in the HUD's look at the bottom right (`components/sheets/PendingAttacks.tsx`, `GET /api/attacks/pending`):
  "Pip attacks the Bandit 5 ft", the weapons and spells that reach (`attacksReaching()` in `combat.ts`: in range, not
  Help, not a healing spell), Cancel. The character sheet shows its own character's; the DM sheet shows every one the
  DM declared at that table (monsters'). A click rolls it through `POST /api/tokens/:id/act` with the target, and the
  card shows the feed entry ("… uses Longsword", hit or miss, damage). `runAct` then clears the declaration (not for an
  opportunity attack). Server: `apps/server/src/controllers/attackController.js` (kept in memory; the declarer also
  hears about it on their own channel, as the sheet page doesn't join the table's). **The weapon and spell list beside
  the board is gone** (`ActionBlock.tsx`, `ActionSide.tsx` deleted). Checks: `packages/rules/test/combat.test.ts`, the
  BA2 test in `tests/e2e/actions.spec.js` (declare off its turn refused; the DM cancels one; the sheet's card rolls it);
  the card and the banner seen by screenshot.
  Decisions made while building (Gabriel to keep or change):
  - Declaring spends nothing; rolling it spends the action (or the bonus action for a bonus weapon or spell), as before.
  - A new declaration replaces the creature's last one. A player declares on its own turn in a fight; the DM any time.
  - Out of combat it works too (nothing is counted); BA4 makes such an attack start combat.
  - Spells are cast at their lowest level on the one target. **Area spells (a fireball's circle) have no place to be
    aimed now**; it needs an answer: aim the area on the board after picking it on the sheet, or cast it on the target's
    hex?
  - Declarations live in the server's memory: a restart forgets them (press Attack again).
- **BA3 Initiate combat.** A board button for the DM: the lineup appears with every creature on the board; monsters
  are rolled at once; each player's slot waits for the Initiative tile on their sheet; an x takes anyone out. The fight
  starts when every slot is filled (or the DM starts it early). Replaces the DM's one-press "Roll initiative".
  **Done 2026-12-03 (Claude; Gabriel: "Yes", and "Dm hits start").** Rules in `packages/rules/src/initiative.ts`:
  `openLineup()` (monsters rolled, players `roll: null`), `lineupRoll()` (a player's first roll fills their place),
  `lineupToggle()` (the x: out, or back in), `startFight()` (everyone still in, in order; round 1). The lineup lives in
  the turn order as `lineup` while its order is empty, so nothing counts as a fight until Start. Server: the DM's
  initiative route takes `lineup`, `out` (with the creature's key) and `start`; a check rolled on the sheet now answers
  its total (`actions.ts`), and an initiative roll fills the character's place in any open lineup before the sheet
  hears back (`initiativeRolled` in `dmController.js`). Every board gets the lineup in its turn order (a character's
  roll; a monster's only "rolled"). Board: **Initiate combat** for the DM, top centre where the turn bar goes; then
  the **lineup** panel (`CombatSetup.tsx`): each creature with its roll, "rolled" or "rolling…", the DM's x, Cancel and
  **Start**. Everyone sees it (the TV too). The DM page's Initiative tile says the fight is being gathered on the
  board. Checks: `packages/rules/test/initiative.test.ts`, the BA3 test in `tests/e2e/actions.spec.js`; the button and
  the lineup seen by screenshot.
  Decisions made while building (Gabriel to keep or change):
  - The lineup holds every creature **on the board in play** (a monster in the encounter but not placed stays out).
  - Start with someone still "rolling…" rolls for them (d20 + their initiative), so the DM never waits on a player.
  - Only a player's first roll counts while the lineup is open; rolling again on the sheet doesn't change it.
  - A monster's initiative number isn't shown on the board (only "rolled"); the DM page has it once the fight starts.
  - The DM page's "Roll initiative" (everyone at once, no lineup) is still there.
- **BA4 Out of combat.** Free roam (no distance limit). The action choice works uncounted: Attack rolls on the sheet
  as in BA2 and then opens BA3's lineup; Hide asks the DM (works / doesn't); Dash makes the piece glide faster; Search
  rolls; Dodge, Disengage, Help and Use an Object write their line in the feed.
  **Done 2026-12-03 (Claude; Gabriel: "Yes").** Moves: a move that isn't counted goes any distance (`walkLeg` in
  `sceneController.js`), for players too. The action choice works out of combat (`spendMark` answers `free`):
  - **Dodge, Disengage, Help**: their line in the feed, "Out of combat: nothing is counted"; Use an Object its words.
  - **Hide**: the Stealth roll is made and the DM gets the pop-up (on the DM sheet or the board): "Does Pip's Hide
    work?", with the roll, **It works** / **It doesn't**, 30 seconds (`hideOutOfCombat` in `tableActController.js`;
    the pop-up now takes its own question and "no", and its time, in `reactionAsk.js` / `ReactionAsk.tsx`). A monster
    the DM hides just works. No DM screen open, or no answer: it doesn't.
  - Who is hidden is **kept between fights** (`noFight()` in `initiative.ts`: a record with no order), and carried
    into the lineup and the fight, so a creature that hid before the fight is still hidden when it starts.
  - **Search** rolls against whoever is hidden between fights.
  - **Dash**: the piece **runs** (a step takes 0.07 s instead of 0.15 s, looks only; `running` on the token, kept in
    the server's memory); pressed again it walks. A fight starting (the lineup) stops it.
  - **Attack**: declared and rolled on the sheet as in BA2; once rolled, the **lineup opens by itself**
    (`combatFromAttack` in `dmController.js`), unless a fight or a lineup is already on. The DM then presses Start.
  The DM page's Initiative tile counts a record with no order as no fight. Checks: `packages/rules/test/initiative.test.ts`,
  the BA4 test in `tests/e2e/actions.spec.js` (a 55 ft walk, Dash on and off, the DM's pop-up answered "It works",
  Search, an attack opening the lineup); the older checks now expect Dodge and Hide to work out of combat.
  `turns.spec.js`'s first test has 150 s now (its 3D pages took up to 96 s).
  Decisions made while building (Gabriel to keep or change):
  - Out of combat Hide skips the "out of every foe's sight" rule: the DM judges that.
  - The DM has 30 seconds to answer a Hide; no answer is "it doesn't".
  - Only a declared attack (Attack on the board, rolled on the sheet) starts combat; a spell rolled from the sheet's
    own panel without a declaration doesn't.
  - The attack that starts combat counts nothing (it is out of combat); the lineup follows it.
- **BA5 The skull.** Add affliction from the toolbar: pick the affliction (and who caused it, optional), click the
  creature.
  **Done 2026-12-02 (Claude; Gabriel: "Yes").** A **skull** in the dock right after Measure (the area shapes), for the
  DM in a play session (tool `afflict` in `tableTypes.ts`, icon `skull` in `HudIcon.tsx`). Picked, the HUD's card
  above the dock (`toolbar/AfflictOptions.tsx`) holds Affliction and Caused by (Nobody, DC 10, or any token: its DC
  is what the condition rolls against), and the hint says "Click a creature to make it Grabbed". A click on the
  creature, or on its hex (a small figure is easy to miss), sends `POST /api/tokens/:id/affliction` (`afflict()` in
  `useTableController.ts`); the skull stays picked for the next one. Checked by hand on the 3D board (a bandit
  clicked, then Grabbed); the route itself is in `actions.spec.js`.
  **Also (Gabriel, 2026-12-02):** the DM sheet has the 2D map as a tile (`boardMap`, `components/dm/DmMapBlock.tsx`
  with `Minimap.tsx`): everything the DM may see, live; click a token to show its sheet on the page, drag one to move
  it. It takes the middle column of the default DM layout, over Party.
- **BA6 Death rolls in the health block.** At 0 HP the sheet's health block shows 3 green and 3 red boxes and a
  roll button, once a turn (in combat) after the turn it hit 0. The board's death roll button goes.
  **Done 2026-12-03 (Claude; Gabriel: "Do it").** The sheet's **health block** (`HealthBlock.tsx`), while a
  character is dying (0 HP): "Death rolls", 3 green boxes (successes) and 3 red (failures), filled as they come
  (`causes.dying`), and the **Death roll** button for whoever may change the sheet; "Dead" once it has died. The roll
  is the rules' (A2b-3: 10 or more a success, a natural 20 two, a natural 1 two failures; 3 successes: up at 1 HP;
  3 failures: dead). `POST /api/sheets/character/:id/death-roll` (`apps/server/src/controllers/deathRoll.js`): in a
  fight on a board where the character stands, only on its own turn and once (the `deathRolled` mark); out of a
  fight, any time. The table's feed and the token's health follow. A monster has no death rolls (at 0 HP it is down).
  Checks: the BA6 test in `tests/e2e/actions.spec.js` (nothing to roll above 0 HP; the boxes and the button on the
  sheet; a roll out of a fight; refused off its turn; once on it); the health block seen by screenshot.
  Decisions made while building (Gabriel to keep or change):
  - Out of a fight a death roll can be made any time (the DM keeps it fair).
  - A character in two running fights (two tales) rolls if any of them allows it, and that one is marked (Gabriel,
    2026-12-03: "Any that allows it").
  - The board's old death roll route (`condition-roll` with `death`) is still on the server, unused by the screens.
- **BA7 Check:** e2e for each step, and the old `actions.spec.js` / `turns.spec.js` changed to match.

## Questions only Gabriel can answer (before the step that needs them)

1. (BA3) Does the fight start by itself once every slot in the lineup has a roll, or does the DM press Start?
   **Answered 2026-12-02:** the DM presses Start.
2. (BA4) "Dash: the piece moves faster" out of combat: the piece glides across the board faster (looks only), or
   something else?
   **Answered 2026-12-02:** yes, it glides faster (looks only).
3. (BA2) While a player picks the weapon on their sheet, the board shows "Pip is attacking the Bandit". Should the
   target's owner see that before the roll, or only the result?
   **Answered 2026-12-02:** it shows on the board that Pip attacks the Bandit (everyone sees it).
