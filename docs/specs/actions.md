# Spec: the other actions (Disengage, Dodge, Help, Hide, Search, Use an Object, Ready)

Gabriel asked (2026-12-01): "We can add the DnD features for disengage and hide on top of dash. (And if 5e has any
others)". This track follows the turn-economy track (docs/specs/turn-economy.md): Dash is built there, and every action
here uses the action that track keeps (`uses` in `campaigns.initiative`, `chargeOf`, `spendAct`).

**Status: A1, A2, A2b, A3, A4, A5, A6 and A7 done (2026-12-01 to 12-02, branch `feat/board-tune`); A8 and A9 not started.** Ask Gabriel before each step.

## What is there today (checked 2026-12-01)

- **No advantage or disadvantage anywhere.** Every d20 in a fight goes through one function, `rollToHit(bonus, rng)` in
  `packages/rules/src/dice.ts`: weapon attacks, spell attacks and saves (`combat.ts`). The only "disadvantage" in the
  project is the Stealth note on armour (`stealth_disadvantage`), shown on the sheet, changing no roll.
- **Conditions** (`CONDITIONS` in `packages/rules/src/sheetState.ts`: blind, charm, deaf, lock, mad, disease, panic, out,
  bleed, ground, weak, sleep) can be switched on and show on the sheet, but change no roll.
- **No opportunity attacks.** Leaving an enemy's reach costs nothing. So Disengage would do nothing yet.
- **Skills:** Stealth and Awareness (the game's Perception) exist (`SKILLS` in `stats.ts`). There is no passive Awareness.
- **Hiding things from players already works** for the fog of war: the server leaves out of a player's data whatever
  the party can't see (`visionOf` in `apps/server/src/controllers/tableNews.js`). A hidden creature can use the same road.
- **Reactions ask their owner** with a 10 second pop-up (E2b, `reactionAsk.js`); a "trigger" says when.

## 5e's actions and what each needs

| Action | What it does (5e) | Needs first |
|---|---|---|
| Dash | double movement | built (turn economy) |
| Dodge | attacks on you have disadvantage, your DEX saves advantage, until your next turn | advantage / disadvantage |
| Help | an ally's next attack on a foe next to you has advantage | advantage / disadvantage |
| Disengage | your movement provokes no opportunity attacks this turn | opportunity attacks |
| Hide | a Stealth roll; foes who don't beat it can't see you; your next attack has advantage | advantage, a "hidden" state |
| Search | an Awareness roll to find a hidden creature | Hide |
| Use an Object | drink a potion, pull a lever | only marks the action used |
| Ready | hold an action until a trigger you name | the reaction pop-up; the biggest |

The 2024 rules rename some (Utilize, Study, Influence, Magic) and add nothing a fight needs beyond this list.

## Steps (Claude's suggested order)

- **A1 Advantage and disadvantage (rules):** `rollToHit` takes an edge (`'advantage' | 'disadvantage' | null`): roll two
  d20s and keep the higher or the lower; both = neither (5e). The feed shows both dice. Pure functions with tests.
  **Done 2026-12-01 (Claude).** In `packages/rules/src/dice.ts`: `Edge`, `edgeFrom(advantage, disadvantage)` (both
  cancel), `rollToHit(bonus, rng, edge = null)` (with an edge the result also has `edge` and `dice: [first, second]`;
  a plain roll is unchanged and still rolls one die), `edgeMark(r)` for the feed (" with advantage (7, 15)"), and
  `/api/roll`'s `d20` takes `edge`. Crit and natural 1 are judged on the kept die. No caller passes an edge yet: A2 does.
- **A2 Where an edge comes from (server):** one place (`edgeOf(attacker, target, …)`) collects the reasons: Dodge,
  Help, hidden, and later conditions and long range. The feed says why ("with advantage: Helped by Pip").
  **Done 2026-12-01 (Claude), conditions, exhaustion and long range.** Gabriel filled in what each condition does in a
  chart (claude.ai artifact "Tenebris Condition Rules"); it is now data in `packages/rules/src/afflictions.ts`
  (`AFFLICTIONS`, `EXHAUSTION_LEVELS`) with `attackEdge()`, `saveEdge()`, `whyCantAct()` and `edgeText()`.
  `resolveTableAct` (`combat.ts`) uses them for weapon attacks, attack spells (every beam), save spells and the
  reactions that strike back. Dodge, Help and hidden add their reasons to `attackEdge()` in A3 and A6.
  Feed: "Hound: miss (9) with disadvantage (rolled 18 and 1; Pip: Blinded)"; players who don't see a roll's numbers get
  the reasons without the dice. Both kinds of reason: "(advantage and disadvantage cancel: ...)".
  Also in this round (Gabriel's OK): `sleep` renamed **`grabbed`**, and the exhaustion cap is **8** (was 10 since R5.5;
  8 is the homebrew's). Old stored data is read through `cleanConditions()` / `cleanExhaustion()`; the migration
  `1796159537552_conditions-grabbed-exhaustion-8` tidies it and sets the monsters table's check to 0–8. **Not run yet:
  run `npm run migrate` after `feat/board-tune` is merged into `main`.**

  | Condition (stored id) | Its attacks | Attacks against it | Its saves |
  |---|---|---|---|
  | Blinded (`blind`) | disadvantage | — | — |
  | Charmed (`charm`) | — | — | — |
  | Deafened (`deaf`) | — | advantage | CHA disadvantage |
  | Paralyzed (`lock`) | can't act | advantage | STR, DEX fail |
  | Mad (`mad`) | — | — | STR, CON advantage |
  | Poisoned (`disease`) | disadvantage | — | STR, DEX, CON, INT disadvantage |
  | Panicked (`panic`) | disadvantage | — | — |
  | Unconscious (`out`) | can't act | advantage | STR, DEX fail |
  | Bleeding (`bleed`) | — | — | DEX disadvantage |
  | Grounded (`ground`) | disadvantage | advantage from 5 ft, disadvantage further | — |
  | Weakened (`weak`) | no weapons (Fists and spells only) | — | STR, CON fail; INT, WIS, CHA disadvantage |
  | Grabbed (`grabbed`, was `sleep`) | — | advantage | STR, DEX disadvantage |
  | Exhaustion 1 | — | — | all eight disadvantage |
  | Exhaustion 2 | disadvantage | — | — |
  | Exhaustion 3 | — | advantage | — |
  | Exhaustion 4 | — | — | all eight fail |
  | Exhaustion 5 | can't act | — | — |
  | Any weapon past its first range number | disadvantage | | |

  Exhaustion levels add up (level 3 has 1, 2 and 3). "Can't act" refuses every table act (attacks, spells, healing)
  before anything is spent.

  Decisions made while building (Gabriel to keep or change):
  - "All saves" (Exhaustion 1 and 4) includes Speed and Luck, the game's seventh and eighth stats.
  - A Weakened **monster** keeps all its attacks: the pack doesn't say which monster attacks are weapons and which are
    claws or bites. A character keeps Fists.
  - Paralyzed, Unconscious and Exhaustion 5 block every act, not only attacks (the chart said "can't attack at all";
    Exhaustion 5's note said "unable to move or take action").
  - Rolls made from the sheet (not on the table) have no edge yet: they have no target.
  - The sheet's tiles still show the short ids ("Lock", "Disease"); only `grabbed` reads as its new name.

- **A2b-1 Movement: done 2026-12-01 (Claude).** In `afflictions.ts`: `speedAfter()` halves speed once for Blinded or
  Exhaustion 3 (used where a character's and a monster's speed are worked out, so the card, moves and Dash follow);
  `whyCantMove()` for Paralyzed, Grabbed, Unconscious and Exhaustion 5; `standUpCostFt()`: a Grounded creature's move
  first gets it up, which costs half its speed (rounded up to whole hexes) in a fight, and then Grounded is switched off
  (`moveToken` in `sceneController.js`); out of a fight getting up costs nothing. `closeCritOf()`: an attack that hits
  an Unconscious creature from 5 ft is a crit (it never turns a miss into a hit). Check: `tests/e2e/actions.spec.js`.
- Gabriel's answers for the rest of A2b (2026-12-01): turn rolls (Break free, Pick up weapon, the Bleeding save) are
  **buttons**, against **the DC of whoever caused the condition** (DC 10 when nobody did); Poisoned spreading rolls by
  itself; the Bleeding save is an **Endurance** save; Charmed and Panicked can still be switched by hand, and a spell or
  item that causes one asks for targets and records the caster; madness is **a wheel** of the pieces in range (a friend:
  its turn is played for it; a foe: the player plays the turn); at 0 HP a creature makes **death rolls** (3 successes:
  up with 1 HP; 3 failures: dead; a natural 20 counts two successes, a natural 1 two failures). Built in this order:
  A2b-4 who caused it, A2b-2 turn buttons, A2b-3 death rolls, A2b-5 the madness wheel.
- **A2b-4 Who caused it: done 2026-12-01 (Claude).** A stored condition is `true` / `false` or its **cause**
  `{ by: "character:3", name, dc }` (`Cause`, `storedConditions()`, `causesOf()`, `storeConditions()` in
  `afflictions.ts`); the game still sees on / off (`cleanConditions()`), and a Creature carries `causes`. Switching one
  by hand works as before (no cause) and keeps the others' causes (`applyConditions`). A spell listed in
  **`SPELL_CAUSES`** (by name, in `afflictions.ts`; **empty until Gabriel picks**) leaves its conditions, caused by the
  caster with the caster's spell save DC, on whoever it hit or who failed the save (every target when it has neither);
  the feed adds "; now Panicked" and the server saves it (`apps/server/src/models/conditionStore.js`). Charmed: an
  attack on the charmer is refused (`charmedBy()`); an area that covers the charmer is not stopped. Panicked: while it
  can see whoever scared it, a move may not end closer to them (`panicRefusal` in `sceneController.js`); nothing forces
  it to move away. The sheet's tile says "Caused by ..." on hover. Items that cause a condition wait for A7 (Use an
  Object). Not checked live (no spell is listed yet); unit tests cover it.
  Candidate spells for `SPELL_CAUSES`, from words in their descriptions (Gabriel to confirm):
  Numbing Bite (Paralyzed, Poisoned), Eternal Prison (Grabbed), Terror Wave (Panicked), Frozen Moment (Paralyzed),
  Infernal Mandate (Charmed, Panicked), War Trance (Panicked), Soul Link (Weakened), Tribunal of Souls (Charmed,
  Panicked), Briarchain (Grabbed), Verdant Uprising (Grabbed), Grit Storm (Blinded), Mountain's Root (Grounded),
  Bloodread (Panicked), Venomsip (Poisoned), Mirrorflash (Blinded), Glare of the Sunken Eye (Blinded), Groundsplit
  (Grounded), Viper's Kiss (Poisoned), Starfall Snare (Grabbed), Grave Ward (Charmed), Cinderveil Flash (Blinded),
  Grave Lantern (Panicked), Poison Pool (Poisoned), Runelock (Grabbed), Toad Rain (Poisoned), Thunder Dome (Deafened),
  Icestorm Squall (Blinded), Ghostly Mist (Panicked), Sun Burst (Blinded), Blood Ram (Weakened), Death Fog (Poisoned),
  Solar Flare (Blinded), Slow Rot (Poisoned), Prism Burst (Blinded), Hexcurse (Weakened), Deepquake (Deafened),
  Nightmare Shade (Panicked), Skyfall Bolt (Grounded, Deafened), Sapping Beam (Weakened). Left out because their text
  names a condition they cure or guard against (Antivenom, Valor, Purge Ailment ...) — 59 spells mention one in all.
- **A2b-2 Turn buttons and "Add affliction": done 2026-12-01 (Claude).** Gabriel (2026-12-01): wait on the spells;
  let the DM add afflictions for now. So `SPELL_CAUSES` stays empty (parked), and the **DM** has **Add affliction** at
  the bottom of a creature's action block (table and DM window): an affliction and who caused it (any token on the
  board, or nobody = DC 10); `POST /api/tokens/:id/affliction`. The buttons (`conditionRollsOf()`, `rollCondition()`
  in `afflictions.ts`; `POST /api/tokens/:id/condition-roll`), all against the causer's DC (`dcOf()`):
  **Break free** (Grabbed: a Might check, uses the action; success ends Grabbed), **Pick up weapon** (Weakened, a
  character: a Might check, uses the action; success sets `held` on Weakened, which keeps its saves but lets weapons
  attack again), **Bleeding save** (from the 4th bleeding turn, once a turn in a fight, `bleedSaved` in the turn record;
  an Endurance save with its own edges; a fail costs 1d4 HP). At the start of each turn (`startOfTurn` in
  `tableActController.js`, after the DM's Next or the initiative roll): Bleeding counts its turns (kept on the stored
  condition, `{ turns }`) and stops when Unconscious; Poisoned spreads to each creature within 10 ft on 1-25 of a d100,
  carrying its cause. Decisions made while building: Break free and Pick up weapon use the action (5e's escape is an
  action); out of a fight they cost nothing; the bleeding save is only in a fight. **Bandage:** Gabriel wants it to be
  an inventory item that uses the action, on yourself or a creature next to you: built with A7 (Use an Object); there
  is no plain Bandage item in the content yet (Bandage Brew is a potion).
- **A2b-3 Death rolls: done 2026-12-01 (Claude).** Characters only (Gabriel: monsters don't make them; a monster at
  0 HP is down as before). `lifeOf()` in `afflictions.ts`: **dead** (the stored condition `dead`), **dying** (a
  character at 0 HP, which counts as Unconscious: can't act or move, attacks have advantage, close hits crit, Might and
  Precision saves fail), or alive. The **Death roll** button (`conditionRollsOf`, once a turn in a fight, `deathRolled`
  in the turn record): a d20, 10 or more a success, a natural 20 two successes, a natural 1 two failures; 3 successes
  = up at 1 HP, 3 failures = dead. The marks are kept on the stored condition `dying` (`{ successes, failures }`).
  Exhaustion 7: disadvantage on them. Hit while dying (on the table): a failure, a crit two (`hitWhileDying`). Exhaustion
  6 drops HP to 0, 8 is dead (`exhaustionReached`, in the sheet's conditions route; a monster just drops to 0 HP).
  `changeHp` in `characterModel.js` clears the marks whenever HP crosses 0, and clears `dead` when HP goes above 0:
  healing a dead character is how the DM brings them back. Not done: damage from the sheet's Damage button doesn't count
  as a hit while dying (only the table's attacks do).
- **A2b-5 The madness wheel: done 2026-12-02 (Claude).** Gabriel (2026-12-02): a friend's turn is played by the game,
  a foe's by the player but held to that foe; the wheel holds whoever it can reach this turn; everyone sees it (the TV
  too); monsters go mad the same way. Rules in **`packages/rules/src/madness.ts`**: `madAttacksOf()` (its weapon
  attacks and attack cantrips that take the action), `madnessWheel()` (each creature it can reach with one of them
  after walking, using `reachableHexes()` in `board/terrain.ts`, with the cheapest free hex to stand on), `spinWheel()`,
  `madPlan()` (a random attack among those that reach), `madRefusal()`. **`madCritOf()`** in `afflictions.ts`: every hit
  a Mad creature lands is a crit (`combat.ts`, next to the Unconscious close crit). Server:
  **`apps/server/src/controllers/madness.js`** `madnessTurn()`, after `startOfTurn` when the DM moves the turn on:
  keeps the choice as `madTarget` in the turn record, sends every screen **`madness-wheel`** (players only when the
  party can see the Mad creature; a slice they can't see reads "Someone unseen"), waits 4 s while it turns, writes the
  feed line, and on a friend walks (paid out of its movement) and attacks through **`runAct()`** in
  `tableActController.js` (the same code as a click; reactions are asked as usual). While `madTarget` stands, an act
  on anyone else is refused, and until the action is used Dash, Dodge, Help and the action's condition buttons are
  refused (`madHeld()` in `turnKeeper.js`). Web: `components/table/panels/MadnessWheel.tsx` (table, TV, DM window);
  the card and the action block say "Mad: its attack this turn must be on …". Tests: `packages/rules/test/madness.test.ts`.
  Decisions made while building (Gabriel to keep or change):
  - Madness never spends a spell slot: the wheel's attacks are weapons (a monster's attacks) and attack cantrips that
    take the action. A foe result still lets the player pick any act, as long as it lands on that foe.
  - Nobody in reach: no wheel; the feed says so and the turn is played as usual.
  - A creature at 0 HP or dead is never on the wheel; an old summon with no stat block isn't either.
  - Sides: characters and players' summons are one side, monsters the other.
  - The wheel spins only when the DM moves the turn on (or rolls initiative); switching Mad on mid-turn waits for the
    next turn. A Paralyzed / Unconscious Mad creature gets no wheel (it can't act).
  - Panicked isn't taken into account when madness walks it.
  - Not checked live yet (no e2e run: this session couldn't reach the local servers).
- **A2b What else the conditions do:** from Gabriel's chart notes, none of these is a d20 edge:
  Blinded halves speed; Charmed can't attack whoever charmed it; Paralyzed and Grabbed can't move, Grabbed makes a Might
  check each turn to break free; Mad: every hit is a crit, and each turn it picks a target and an attack at random,
  friend or foe; Poisoned: 25% each turn to spread to pieces within 10 ft; Panicked must move as far as it can from
  the caster while the caster is in sight; Unconscious: a melee hit from 5 ft is a crit (5e); Bleeding: after 3 turns a
  Resistance save every turn until cured, bandaged or Unconscious; Grounded spends half its movement to get up;
  Weakened drops its weapon when it starts and picks it up again with a Might roll. Exhaustion 3 halves movement,
  6 drops HP to 0, 7 gives disadvantage on death rolls, 8 is dead.
- **A3 Dodge and Help:** buttons in the action block (and the DM window for monsters); both use the action. A mark in
  the turn record that lasts until the creature's next turn (Dodge) or until used / its next turn (Help).
  **Done 2026-12-01 (Claude).** The turn record (`TurnUse` in `turns.ts`) has two optional marks, `dodging` and
  `helping` (the foe's token id), set by `dodge()` / `help()`; both go when the creature's next turn starts. Dodge:
  `POST /api/tokens/:id/dodge`; attacks against it have disadvantage and its Precision saves advantage, while it can
  act. Help: `POST /api/tokens/:id/act` with `actionKey: 'help'` and a foe next to the helper (5 ft); the next attack on
  that foe by anyone but the helper has advantage ("helped by Pip") and uses it up (`usedHelp` in the act's result).
  Both need a fight and the creature's own turn, like Dash, and write a line in the feed. The action block (table and
  DM window) has Dodge and Help beside Dash; the turn card shows "Dodging" / "Helping". Check: `tests/e2e/actions.spec.js`.
  Not done: Dodge and Help from the character sheet (only Dash is there); the 5e rule that Dodge needs the attacker to
  be seen.
- **A4 Opportunity attacks:** a new reaction trigger, "a foe leaves your reach", asked with the existing pop-up; the
  server pauses the move at the hex it leaves. Also unlocks Crushing Undertow later.
  **Done 2026-12-02 (Claude).** Gabriel (2026-12-02): when a creature moves out of a foe's reach by its own move (5e);
  pushed or pulled doesn't count; a monster's is a pop-up for the DM, a player's for that player.
  Rules in **`packages/rules/src/opportunity.ts`**: `meleeReachFt()` (a character: 5 ft, 10 ft with a reach weapon,
  never a bow, `ranged` on its WeaponAction; a monster: any attack reaching up to `MONSTER_MELEE_MAX_FT` = 25 ft),
  `opportunityAttacksOf()` (none when down or dead, unable to act, or Charmed by the mover), `firstLeaving()` (the
  first step of a walk that leaves a watcher's reach, the hex to pause on, and everyone left at that step; the watcher
  must see the mover where it leaves from). Server: `moveToken` in `sceneController.js` walks in legs (`walkLeg`, each
  one locked and paid for like any move); a leg stops on the last hex inside the reach, and
  **`apps/server/src/controllers/opportunity.js`** `askAndStrike()` asks every foe left there at once (the reaction
  pop-up, 10 s; "Opportunity attack: Scimitar", one option per melee attack that reaches; the mover's screens say
  "Waiting for … to react"). Each yes is one attack through **`runAct()`** with `who.reaction`: allowed off its turn,
  paid with the reaction (refused if it is already spent), and the feed's first line says "Opportunity attack: Pip
  moves out of reach". Then the next leg carries on from there. The move's answer has `stopped` when it ended short
  ("Pip is down"); the table shows it. **Disengage (A5)** switches it off in `walkLeg`.
  Tests: `packages/rules/test/opportunity.test.ts`, `tests/e2e/actions.spec.js` (the DM's pop-up says yes for a
  bandit; a bandit leaving the hero asks the player).
  Decisions made while building (Gabriel to keep or change):
  - Only in a fight, and only a move counted against the mover's turn: the DM dragging a token off its turn (fixing its
    place) provokes nothing, nor does any move outside a fight.
  - Madness walking a creature (A2b-5) doesn't provoke yet: it uses its own walk. Easy to add if wanted.
  - Monster attacks reaching 25 ft or less count as melee. A few of those are thrown (Slag Javelin, Hand Axe at 20 ft);
    the pack doesn't say which.
  - A character's thrown melee weapons (daggers, "20/60 ft") strike at 5 ft; Fists count.
  - Only attacks that take the action: a dual-wield off-hand weapon (a bonus attack) isn't offered.
  - Each foe is asked once per move: saying "Don't" (or no answer) means it won't be asked again until the next move.
  - When another token stands on the hex it leaves from, the walk pauses on the free hex before; if that one is out of
    the foe's reach, that foe gets no attack (rare).
  - Strikes are made one after another, and stop when the mover is down (a later "yes" then does nothing and keeps its
    reaction).
  - The move is held while the foes are asked, so a move that provokes takes up to 10 s more.
  - Not checked live by a person yet. In a test browser the player's 3D table page is too slow to click the pop-up
    (it answers every 3-4 s), so the e2e answers the player's question through the pop-up's route; the DM side clicks
    the real pop-up. Worth a look on a real screen that a player sees it.
- **A5 Disengage:** a button; uses the action; no opportunity attacks against that creature this turn.
  **Done 2026-12-02 (Claude).** A **Disengage** button beside Dodge in the action block (table and DM window). On the
  creature's own turn in a fight it uses the action and marks the turn record (`disengaged`, `disengage()` in
  `packages/rules/src/turns.ts`), through `POST /api/tokens/:id/disengage` (`disengageAct` in `tableActController.js`,
  built like Dodge with `spendMark`). `walkLeg` in `sceneController.js` passes the mark to `firstLeaving()`, so its
  moves for the rest of that turn provoke nothing. The turn card shows "Disengaged"; the feed says "Pip disengages".
  Refused like Dodge: out of a fight, off its turn, when the action is used, when it can't act, and while Mad holds the
  action. The next turn clears the mark. Tests: `packages/rules/test/turns.test.ts`, `tests/e2e/actions.spec.js`.
  Decisions made while building (Gabriel to keep or change):
  - Like Dash and Dodge, only in a fight (out of one nothing provokes anyway). Not on the character sheet yet (Dodge isn't
    either).
  - It covers only the moves made after it is pressed (as in 5e): a move made earlier that turn was already asked about.
- **A6 Hide and Search:** Hide rolls Stealth against each foe's passive Awareness (10 + Awareness); the server leaves a
  hidden creature out of what the other side receives, as the fog does. Attacking or being found ends it; the first
  attack from hiding has advantage. Search rolls Awareness against the hider's Stealth.
  **Done 2026-12-02 (Claude).** Gabriel (2026-12-02): no passive Awareness; each foe has a **bar** of its Awareness +
  its proficiency bonus (added even when it is trained in Awareness); a creature can hide only **out of every foe's
  sight**; hiding ends when it **attacks or casts**, or is **found by a Search**; a hidden creature shows to its own
  side as a faint ghost, and the TV (players' view) hides it.
  Rules in **`packages/rules/src/hiding.ts`**: `hideBarOf()`, `whoSees()`, `rollHide()` (d20 + Stealth must reach
  every watching foe's bar), `rollSearch()` (d20 + Awareness, against each hidden foe it could see), and the record
  `hidden` (token id -> Stealth total) in the turn order (`InitiativeState`, cleaned by `hiddenOf()`). `attackEdge()`
  gains two reasons: "Pip: hidden" (advantage) and "Pip is hidden" (disadvantage).
  Server: `POST /api/tokens/:id/hide` and `/search` (`hideAct`, `searchAct` in `tableActController.js`); both use
  the action on its own turn in a fight, like Dodge. `tableView()` in `tableNews.js` leaves a hidden monster out of
  what players and the TV get, and marks hidden tokens (`hidden: true`) for whoever does get them; `runAct()` ends
  hiding after an attack or a spell ("Pip comes out of hiding" in the feed); `walkLeg` lets a hidden creature walk
  away with no opportunity attacks; the DM's roll and clear re-send the table, so the hidden come back. Web: Hide and
  Search buttons beside Disengage (table and DM window), "Hidden" on the turn card, and the piece drawn at 35% (the
  `Ghost` wrapper in `TokenOnBoard.tsx`). Tests: `packages/rules/test/hiding.test.ts`, `tests/e2e/actions.spec.js`
  ("Hide and Search (A6)": a wall, a hide that may need retrying, a hidden bandit missing from the player's and the
  TV's data, a Search through the wall that finds nothing, the walk round the wall and the attack from hiding). The
  ghost was checked by screenshot on a player's table.
  Decisions made while building (Gabriel to keep or change):
  - Ties go to the one rolling: a Stealth roll equal to a foe's bar hides; an Awareness roll equal to the Stealth
    total finds.
  - A foe that is down, dead, Unconscious or Blinded neither stops a Hide nor sets a bar.
  - Only in a fight (like Dodge), and the fight's end ends all hiding (it is kept in the turn order).
  - Walking out into the open keeps it hidden; only an attack, a spell or a Search ends it. Help, Dodge, Dash and the
    condition buttons don't give it away.
  - A hidden creature can still make an opportunity attack (with advantage), and that gives it away.
  - Search finds only foes it could see if they weren't hidden (walls block it), at any distance.
  - A monster's Stealth and Awareness numbers are the DM's alone; players read "Noticed by Pip", "Finds Pip" or
    nothing at all (a hidden monster's feed lines become "Something unseen acts").
  - The DM attacking a hidden hero has disadvantage ("Pip is hidden"). Players can't pick a hidden monster: it isn't on
    their board.
  - Not covered: an area spell that catches a hidden monster names it in the players' feed; armour's Stealth
    disadvantage still changes no roll; Hide and Search aren't on the character sheet.
- **A7 Use an Object:** a button that uses the action (and later the bonus action for things that say so).
  **Done 2026-12-02 (Claude; Gabriel: "go for it").** A **Use an Object** button after Search in the action block (table
  and DM window), with a small optional text box under it: "What it uses (optional)", up to 60 letters. It uses the
  action on the creature's own turn in a fight (refused like Dodge), and the feed says "Pip uses an object" with the
  words ("drinks a potion"), or "Its action is used" with none. `POST /api/tokens/:id/use-object` (`useObjectAct` in
  `tableActController.js`); the words are checked by `objectWordsOf()` in `packages/rules/src/turns.ts`. Tests:
  `packages/rules/test/turns.test.ts`, the A6/A7 test in `tests/e2e/actions.spec.js`. Seen by screenshot in the DM window.
  Decisions made while building (Gabriel to keep or change):
  - It only uses the action and writes the line: nothing happens by itself. A potion's healing is still done on the
    sheet; the inventory isn't touched.
  - Always the action. Nothing yet says an item is a bonus action, so there is no bonus-action version.
  - It doesn't give a hidden creature away.
  - Not on the character sheet (like Dodge and the others).
- **A8 Ready:** pick an act and a trigger; the reaction pop-up asks when the trigger happens. Last, and only if wanted.
- **A9 Check:** e2e, as E8 did.

## Questions only Gabriel can answer (before the step that needs them)

1. (A1) Does your homebrew keep 5e's advantage (roll two, keep the higher), or something else (e.g. +2 / -2)?
   **Answered 2026-12-01:** 5e: roll two d20s, keep the higher (advantage) or the lower (disadvantage); both cancel.
2. (A2) Should conditions change rolls now (e.g. blind = disadvantage on attacks, ground = melee attacks against have
   advantage), or later with the spell work? And long range (past a bow's first number) = disadvantage?
   **Answered 2026-12-01:** yes, conditions change rolls now; and yes, long range = disadvantage. What each condition does: see A2.
3. (A4) Opportunity attacks: only when leaving reach by walking (5e), or also when moved past? Do monsters get them
   automatically or does the DM get the pop-up like other monster reactions?
   **Answered 2026-12-02:** when a creature moves out of reach (its own move, as in 5e); a monster's opportunity attack
   is a pop-up for the DM, like its other reactions.
4. (A6) Does a hidden creature show to its own side as a faint ghost? Does the DM's TV board (players' view) hide it?
   Is passive Awareness 10 + Awareness, as in 5e?
   **Answered 2026-12-02:** yes, a ghost; yes, the TV hides it; no passives: each foe's bar is Awareness + proficiency.
   Also: only out of every foe's sight; it ends by attacking or casting, or being found.
5. (A8) Build Ready at all?

## Not in this track

- Damage types, falling, Ochre's reactions (Gabriel 2026-12-01: those reactions stay hidden; spell work comes first).
- 3- and 7-hex creatures (Enormous, Titanic): later, its own spec.
