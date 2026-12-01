# Spec: the other actions (Disengage, Dodge, Help, Hide, Search, Use an Object, Ready)

Gabriel asked (2026-12-01): "We can add the DnD features for disengage and hide on top of dash. (And if 5e has any
others)". This track follows the turn-economy track (docs/specs/turn-economy.md): Dash is built there, and every action
here uses the action that track keeps (`uses` in `campaigns.initiative`, `chargeOf`, `spendAct`).

**Status: A1 done (2026-12-01, branch `feat/board-tune`); A2–A9 not started.** Ask Gabriel before each step.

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
- **A3 Dodge and Help:** buttons in the action block (and the DM window for monsters); both use the action. A mark in
  the turn record that lasts until the creature's next turn (Dodge) or until used / its next turn (Help).
- **A4 Opportunity attacks:** a new reaction trigger, "a foe leaves your reach", asked with the existing pop-up; the
  server pauses the move at the hex it leaves. Also unlocks Crushing Undertow later.
- **A5 Disengage:** a button; uses the action; no opportunity attacks against that creature this turn.
- **A6 Hide and Search:** Hide rolls Stealth against each foe's passive Awareness (10 + Awareness); the server leaves a
  hidden creature out of what the other side receives, as the fog does. Attacking or being found ends it; the first
  attack from hiding has advantage. Search rolls Awareness against the hider's Stealth.
- **A7 Use an Object:** a button that uses the action (and later the bonus action for things that say so).
- **A8 Ready:** pick an act and a trigger; the reaction pop-up asks when the trigger happens. Last, and only if wanted.
- **A9 Check:** e2e, as E8 did.

## Questions only Gabriel can answer (before the step that needs them)

1. (A1) Does your homebrew keep 5e's advantage (roll two, keep the higher), or something else (e.g. +2 / -2)?
   **Answered 2026-12-01:** 5e: roll two d20s, keep the higher (advantage) or the lower (disadvantage); both cancel.
2. (A2) Should conditions change rolls now (e.g. blind = disadvantage on attacks, ground = melee attacks against have
   advantage), or later with the spell work? And long range (past a bow's first number) = disadvantage?
3. (A4) Opportunity attacks: only when leaving reach by walking (5e), or also when moved past? Do monsters get them
   automatically or does the DM get the pop-up like other monster reactions?
4. (A6) Does a hidden creature show to its own side as a faint ghost? Does the DM's TV board (players' view) hide it?
   Is passive Awareness 10 + Awareness, as in 5e?
5. (A8) Build Ready at all?

## Not in this track

- Damage types, falling, Ochre's reactions (Gabriel 2026-12-01: those reactions stay hidden; spell work comes first).
- 3- and 7-hex creatures (Enormous, Titanic): later, its own spec.
