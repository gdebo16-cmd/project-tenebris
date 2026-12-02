# Spec — Role and calling talents (versatile features, levels 1–20)

**Status:** Warrior pilot APPROVED by Gabriel (2026-12-02, with the changes in "Decided after review"). Building T1.
Gabriel's request (2026-12-02): features are mostly superficial or fixed, and he wants characters far more versatile, with far
more options from level 1 to 20 in both the role and the calling.

## Decided by Gabriel (2026-12-02)

1. **Picks at most levels.** A few fixed core features per role. A **role talent** pick on even levels, a **calling talent**
   pick on odd levels from 3.
2. **Talents really work.** Numbers apply to the sheet automatically, the same way equipped items' `worn` bonuses do (to-hit,
   damage, armour, saves, speed, resistances, HP, uses per rest). A situational talent stays rules text, with a use counter
   when it has uses.
3. **Warrior is the pilot:** the role pool and its 3 callings' pools. The other 15 roles come after his OK, a few at a time.
4. **Retraining:** at each level-up you may also swap **one** earlier talent for another you qualify for.

## What is wrong today (measured 2026-12-02)

- About 65 feature rows per role, **many empty placeholders** ("Subclass feature", "Calling Feature", "Divine Blessing").
- **Repeats** of one feature (Warrior: Power of Will at 2, 8, 14, 17; Draw Breath at 1 and 5; Sever at 14 and 20).
- Features at **levels 21–30**, but max level is 20.
- **Few choices:** only Warrior, Witch and Templar have option pools. Every calling is fully fixed (6 set features).

## The shape, for every role

| Level | Role | Calling |
|---|---|---|
| 1 | core features + the role's level-1 choice (Warrior: Fighting Style) | — |
| 2 | **role talent** | — |
| 3 | — | choose the calling: **signature feature** + **calling talent** |
| 4 | **role talent** + ability boost | — |
| 5 | core (Warrior: Extra Attack) | **calling talent** |
| 6 | **role talent** | — |
| 7 | — | **calling talent** |
| 8 | **role talent** + ability boost | — |
| 9 | — | **calling talent** |
| 10 | **role talent** | — |
| 11 | core (Warrior: Extra Attack) | **calling talent** |
| 12 | **role talent** + ability boost | — |
| 13 | — | **calling talent** |
| 14 | **role talent** | — |
| 15 | — | **calling talent** |
| 16 | **role talent** + ability boost | — |
| 17 | core (Warrior: Action Surge 2) | **calling talent** |
| 18 | **role talent** | — |
| 19 | — | **calling capstone** (choose 1 of 2) |
| 20 | **role capstone** (choose 1 of 3) + ability boost | — |

By level 20 that's **9 role talents from a pool of 31, and 9 calling talents from a pool of 12 plus the signature**, then
two capstones. Pools have **tiers**: a talent can be taken from its tier's level on. Role tiers start at 2, 6, 10 and 14.
Calling tiers start at 3, 7, 11 and 15. You can always take a lower-tier talent later. You can't take the same talent
twice.

Ability boosts stay where they are (4, 8, 12, 16, 20) and stay separate from talents.

Marks used below:
- **[auto]:** the sheet applies the number for you.
- **[uses]:** the sheet tracks uses and gives them back on the rest named.
- No mark: rules text the table plays by.

---

## Warrior pilot

### Core (every Warrior gets these)

- **1 · Draw Breath** — Bonus action: regain 1d10 + Warrior level HP. 1 use, back on a short rest; 2 uses from level 10. [uses]
- **1 · Preferred Arms** — Choose two weapon groups. Their weapons get +1 to hit, +2 from level 10. [auto]
- **1 · Fighting Style** (choose 1): Defense (+1 armour in armour) [auto] · Dueling (+2 damage with a one-handed weapon and
  nothing in the other hand) [auto] · Great Weapon (reroll 1s and 2s on two-handed damage dice) · Protection (reaction: give
  disadvantage to an attack against an ally within 5 ft; needs a shield) · Two-Weapon (add your stat to the off-hand hit's
  damage) · Archery (+2 to hit with ranged weapons) [auto] · Brawler (unarmed hits deal 1d6, and a hit can also Grab) ·
  Interception (reaction: cut the damage to an ally within 5 ft by 1d10 + proficiency) · Thrown (draw a thrown weapon as
  part of the attack; +2 damage with it)
- **2 · Action Surge** — Take one extra action on your turn. 1 use per short rest, 2 from level 17. [uses]
- **5 / 11 / 20 · Extra Attack** — When you take the Attack action you attack 2 times (level 5), 3 times (11), 4 times (20).

### Role talents (pick at 2, 4, 6, 8, 10, 12, 14, 16, 18)

**Tier I — from level 2**
1. **Second Swing** — When you miss with a weapon attack, reroll it and keep the new roll. Uses = proficiency, long rest. [uses]
2. **Shield Bash** — After you hit with the Attack action, bonus action: push the target 5 ft or make it Grounded (it makes a Might roll vs your Might DC).
3. **Pressing Advance** — Reaction: when a creature you hit this turn moves away, follow it up to 10 ft without provoking.
4. **Iron Grip** — You can't be disarmed, and a creature you have Grabbed takes 1d6 at the start of its turn.
5. **Sweep** — Once per turn, when you drop a creature to 0 HP, make one attack against another creature within reach.
6. **Breather** — Draw Breath also ends Poisoned, Panicked or Blinded on you.
7. **Spotter** — Allies within 10 ft get +1 to hit against a creature you hit this turn.
8. **Shared Breath** — Draw Breath can heal an ally within 5 ft instead of you.
9. **Thick Skin** — +1 armour while wearing medium or heavy armour. [auto]
10. **Fleet Footed** — +10 ft speed, and heavy armour never slows you. [auto]
11. **Hardy** — +1 max HP per Warrior level. [auto]
12. **Weapon Master** — Choose a third Preferred Arms group. [auto]
13. **Second Style** — Choose a second Fighting Style.
14. **Steel Body** — You resist poison damage and can't be Poisoned, Bleeding or Weakened. [auto]

**Tier II — from level 6**
15. **Indomitable** — Reroll a failed saving throw. 1 use per long rest, 2 from level 13, 3 from level 17. [uses]
16. **Line Breaker** — You can move through hostile creatures' spaces. The first one you pass each turn takes Might modifier + proficiency damage.
17. **War Stride** — +5 ft speed [auto]. Once per short rest, Dash as a bonus action. [uses]
18. **Iron Will** — +1 to every saving throw. [auto]
19. **Cleave** — Once per turn, when you hit with a two-handed weapon, a different creature within 5 ft of the target takes your Might modifier.
20. **Guardian's Step** — Reaction: when an ally within 5 ft is hit, swap places with it and take the hit instead.
21. **Rallying Shout** — Bonus action: allies within 30 ft gain temporary HP equal to your Warrior level. Uses = proficiency, long rest. [uses]

**Tier III — from level 10**
22. **Push Onward** — When you drop to 0 HP but aren't killed outright, drop to 1 HP instead. Once per long rest. [uses]
23. **Sever** — Once per turn on a weapon hit: +2d8 damage and the target's speed is halved until the end of its next turn. Uses = proficiency, long rest. [uses]
24. **Superior Critical** — Your weapon attacks crit on 19–20. [auto]
25. **Deadly Edge** — +1 to hit and damage with weapons. [auto]
26. **Commander's Call** — When you use Action Surge, one ally within 30 ft can use its reaction to make one weapon attack.

**Tier IV — from level 14**
27. **Survivor** — At the start of your turn, below half HP and conscious: regain 5 + Endurance modifier HP.
28. **Relentless** — Action Surge gets one more use per short rest. [uses]
29. **Veteran's Read** — After a creature hits you, your next attack against it has advantage.
30. **Second Breath** — Draw Breath gets one more use per short rest. [uses]
31. **Unbreakable Line** — You and allies within 10 ft can't be Grounded or moved against your will.

### Role capstone (level 20, choose 1)
- **Unstoppable** — When you roll initiative with no Action Surge left, you get one back.
- **Last One Standing** — Once per long rest, when you drop to 0 HP, regain half your max HP instead. [uses]
- **Champion of the Line** — While you're conscious, allies within 10 ft get +1 armour and +1 to saving throws.

---

### Path of the Reaper — kill to keep fighting

**Signature (3) · Reaping Swing** — Once per turn, when you hit with a melee weapon: +1d8 damage (2d8 from level 11). If the
hit drops the target to 0 HP, regain HP equal to your Warrior level.

- **Tier I (from 3):** **Dread Visage** — when you drop a creature, one enemy within 30 ft that sees it makes a Judgment roll vs your Might DC or is Panicked until the end of its next turn · **Bloodletter** — Reaping Swing also makes the target Bleeding · **Death's Ward** — you resist necrotic damage [auto]
- **Tier II (from 7):** **Harvest** — when you drop a creature with a weapon attack, bonus action: move up to half your speed and make one melee attack against another creature · **Grim Momentum** — after you drop a creature, your next weapon attack before the end of your next turn has advantage · **Feast** — Reaping Swing's healing adds your Endurance modifier
- **Tier III (from 11):** **Scythe Arc** — action: one melee attack against each creature you choose within 10 ft, once per short rest [uses] · **Death's Cadence** — on a weapon crit, get back one Draw Breath use, or gain temporary HP equal to your Warrior level if none is spent · **Shroud of Dread** — enemies that are Panicked by you take +1d6 from your weapon hits
- **Tier IV (from 15):** **Reaping Storm** — Scythe Arc gets 2 uses per short rest and adds 1d8 to each hit [uses] · **Unending Harvest** — Reaping Swing can trigger twice per turn · **Grave Hunger** — +5 ft reach with melee weapons
- **Capstone (19, choose 1):** **Reaper's Toll** — once per long rest on a melee hit, the target makes an Endurance roll vs your Might DC: on a fail it drops to 0 if it has 100 HP or fewer, otherwise it takes 10d10 necrotic [uses] · **Death Incarnate** — once per long rest, for 1 minute every melee hit counts as Reaping Swing and you resist every damage type but radiant [uses]

### Path of Revenge — mark one foe and never let go

**Signature (3) · Grudge** — Bonus action: mark a creature within 60 ft for 1 minute. +1d6 damage on your weapon hits against
it (+1d6 more at 8, 13 and 18). One mark at a time; a new one ends the old.

- **Tier I (from 3):** **Hunter's Eye** — your Grudge target can't hide from you within 30 ft · **Long Grudge** — Grudge lasts 1 hour · **Sworn Pursuit** — +10 ft speed when you move toward your Grudge target
- **Tier II (from 7):** **Retaliate** — reaction: when your Grudge target hits you, make one weapon attack against it · **Blood Debt** — the first time each turn your Grudge target damages you, it takes necrotic damage equal to your proficiency · **Marked Weakness** — your Grudge target has −1 armour against your attacks
- **Tier III (from 11):** **Spite** — on a hit against your Grudge target, give up the Grudge dice to give it disadvantage on its next attack · **Unforgiving** — when your Grudge target dies, move the mark to a new creature for free and regain HP equal to your proficiency · **Avenger's Oath** — reaction: when an ally within 30 ft is hit, mark the attacker as your Grudge
- **Tier IV (from 15):** **Vendetta** — keep two Grudge marks at once · **Relentless Hunter** — Grudge dice become d10s · **Final Reckoning** — your Retaliate attacks crit on 18–20
- **Capstone (19, choose 1):** **Wrath Unbound** — once per long rest, when your Grudge target drops you below half HP, your next Attack action against it crits on 18–20 and adds 3d8 per hit [uses] · **Nemesis** — once per long rest, for 1 minute your Grudge target can't regain HP and your attacks against it crit on 19–20 [uses]

### Path of the Hero — keep the party standing

**Signature (3) · Heroic Surge** — Bonus action: you and one ally within 30 ft gain temporary HP equal to 1d8 + Confidence
modifier (1d10 at 10, 2d8 at 15). Uses = proficiency, long rest. [uses]

- **Tier I (from 3):** **Banner Bearer** — allies within 10 ft can't be Panicked while you're conscious · **Shieldmate** — reaction: an ally within 5 ft gets +2 armour against one attack · **Heartening Words** — Heroic Surge also ends Panicked or Charmed on its targets
- **Tier II (from 7):** **Inspire** — action: you and allies within 30 ft add 1d4 to attack rolls and rolls against fear until the start of your next turn, once per short rest [uses] · **Stand Firm** — you and allies within 10 ft roll with advantage against shoves, fear and forced movement · **Rescue** — reaction: when an ally within 30 ft drops to 0 HP, move up to half your speed toward it without provoking
- **Tier III (from 11):** **Last Stand** — reaction: when an ally within 30 ft drops to 0 HP, it drops to 1 HP instead, once per long rest [uses] · **Lifeline** — when you use Draw Breath, allies within 10 ft regain half as much · **Champion's Call** — Heroic Surge reaches up to three allies
- **Tier IV (from 15):** **Undaunted** — you and allies within 10 ft get +1 to saving throws · **Paragon** — Heroic Surge's temporary HP is doubled · **Shining Example** — when you crit, every ally within 30 ft gains Heroic Surge's temporary HP without spending a use
- **Capstone (19, choose 1):** **Legend Born** — once per long rest, action: for 1 minute you and allies within 30 ft add your Confidence modifier (at least +1) to damage and can't be Panicked [uses] · **Undying Hero** — once per long rest, when you drop to 0 HP, you and allies within 30 ft regain HP equal to twice your Warrior level [uses]

---

## Decided after review (Gabriel, 2026-12-02: "Go" on these recommendations)

1. **Extra Attack:** 2 / 3 / 4 attacks in total at levels 5 / 11 / 20 (the old "three times total at 5" text was wrong).
2. **Fighting Style:** three more styles (Brawler, Interception, Thrown), and a Tier I talent **Second Style**.
3. **Balance and names:**
   - Unstoppable lost its +2 to hit (flat to-hit was stacking to +5 with Preferred Arms and Deadly Edge).
   - Champion of the Line is +1 armour and saves within 10 ft (was +2 within 30 ft).
   - Steel Body moved to Tier I and also blocks Bleeding and Weakened.
   - War Stride is +5 ft speed and the bonus-action Dash (it repeated Fleet Footed).
   - Power of Will is renamed **Second Swing**.

## How it will be built (after his OK on the pilot)

- **T1 Data:** one source file `packages/content/source/talents.json`. Each talent has an owner (a role or a calling), a tier
  level, its text, and the data the sheet reads: `effect` (the same bonus shape as items: armour, saves, speed, hit, damage,
  resist, HP per level, crit range) and `uses` / `rest` for counters. The Warrior's old rows above 20, the placeholders and
  the repeats are removed from `role_features.json` / `calling_features.json`.
- **T2 Rules:** in `@tenebris/rules`, `talentSlots(level)` (which levels pick what), `talentChoices(...)` (what you may pick
  now: owner, tier, not taken), and the talent bonuses added in `characterToCreature` next to the item bonuses. Unit tests.
  *Done (2026-12-02):* `talentSlots`, `talentChoices`, `pickedTalents`, `talentBonuses`, `weaponTalentBonus`,
  `talentUsesAt` in `packages/rules/src/talents.ts`; `SheetData.talents` feeds armour, saves, speed, to-hit, damage,
  resistances and the crit range (`WeaponAction.critOn`, `rollToHit`'s `critOn`). Left for T3 on the server: Hardy's
  `hpPerLevel` goes into max HP where `hp_bonus` is added (`characterModel.js`), and `immune` stops those conditions
  being switched on.
- **T3 Picks:** stored in the existing `characters.feature_choices` (no new column). The character form and the level-up
  screen show each open slot as a picker, with the same search box as the gear lists.
  *Done (2026-12-02):* picks are `feature_choices` entries `"talent:<slot>": ["<talent key>"]`. The Role tab of the
  character form shows a Talents box (`TalentPicker.tsx`): one row per open pick, a list with search, the same
  `talentChoices` rule as the save check (`checkTalentPicks` in `checkRoleTab`). A level change keeps only the picks the
  new level has (`trimTalentChoices`). The sheet data carries `talents`; Hardy's HP is added with the calling HP bonus
  (`characterModel.js talentHp`); immune conditions never count on the creature. The character form is also where a
  level-up happens today, so there is no separate level-up screen to change.
- **T4 Sheet:** talents listed in the Features tab with their use counters, like features today.
  *Done (2026-12-02):* the Features block lists the picked talents under **Talents**; a talent with uses is also a
  feature row (`talentFeatures`, key `talent-<key>`), so its Use button and rests work like any feature's. "More uses"
  talents add `extra_uses` to the feature they name (Relentless: Action Surge). Warrior data: Draw Breath and Action
  Surge got counters (short rest; 2 uses from 10 / 17), the old Second Wind copy is gone, the "Learn about your role /
  calling" guides list the core features plus "Role talent" / "Calling talent" / capstone rows (`talentGuideRows`).
  Calling guides keep only the signature as a fixed feature. Older rows in `role_features.json` above 20 stay until T7
  (the Extra Attack rows there are still read by `abilityBoosts.js`).
- **T5 Retrain:** at level-up, an optional "swap one talent" step.
  *Done (2026-12-02):* a draft changes any pick. A finished character fills new picks freely and changes at most one
  saved pick per level (`checkTalentSwap`); the level of the last swap is `feature_choices["talent-swap"]`. A new role
  is a rebuild (no limit); a new calling's picks are all new. The Role tab locks the other saved picks once one is
  changed, or all of them once the level's swap is used, and says why.
- **T6 Old characters:** existing Fighting Style and Battle Drills picks are kept as talent picks; empty slots show as
  "choose a talent".
  *Checked (2026-12-02):* nothing to move. The old Fighting Style / Battle Drills pickers were only in
  `role_features.json`, never on the form, so no character has saved picks for them; Preferred Arms is unchanged.
- **T7 The other 15 roles**, a few at a time, each batch shown to Gabriel before it goes in.
  *Done (2026-12-02):* Gabriel: "just do them all and try not to change the core idea of each role", and the Wraith as an
  angelic 5e warlock. 1,256 more talents (1,341 in all); per role a style pick, about 30 role talents, 3 capstones, and
  12 + 2 per calling. What changed per role, and the conflicts in the old text, are in `talents-roles-notes.md`.
  Shared code: the `spell` effect, `when` `shield` / `unarmored`, `extra_pick: "style"` for every role, style and talent
  names per role (`STYLE_NAMES`, `TALENT_NAMES` in talents.ts), a feature row that is also a talent shows only once
  picked (`onlyPickedTalentFeatures`), Pact Magic for the Wraith (warlock slot table in role_spell_slots.json, every
  slot back on a short rest, spells known), and the Wraith's sigil mark needs its Pact of the Sigil Blade.
