// Afflictions (conditions) and exhaustion: what each does to a d20 in a fight (actions track, A2).
// Gabriel filled the table in on 2026-12-01 (the "Tenebris Condition Rules" chart). Only the roll effects live here:
// advantage, disadvantage, saves that fail on their own, and who can't act. Everything else a condition does
// (half speed, madness picking targets, poison spreading, bleeding saves...) is listed in docs/specs/actions.md
// as later work.
import { edgeFrom, rollToHit, rollDice, type Edge, type Rng } from './dice.ts';
import { STATS, type StatKey } from './stats.ts';
import type { Creature, WeaponAction } from './creature.ts';

// The 12 conditions, as stored in characters.conditions and campaign_monsters.conditions ({ blind: true, ... }).
// 'grabbed' was 'sleep' until 2026-12-01; cleanConditions() still reads an old 'sleep'.
export const CONDITIONS = ['blind', 'charm', 'deaf', 'lock', 'mad', 'disease', 'panic', 'out', 'bleed', 'ground', 'weak', 'grabbed'] as const;
export type ConditionName = (typeof CONDITIONS)[number];
export const MAX_EXHAUSTION = 8;

// What each is called in a sentence ("Pip is Blinded")
export const CONDITION_WORDS: Record<ConditionName, string> = {
    blind: 'Blinded', charm: 'Charmed', deaf: 'Deafened', lock: 'Paralyzed', mad: 'Mad', disease: 'Poisoned',
    panic: 'Panicked', out: 'Unconscious', bleed: 'Bleeding', ground: 'Grounded', weak: 'Weakened', grabbed: 'Grabbed',
};

// Who caused a condition (A2b-4): the creature's turn-order key ("character:3", "monster:5"), its name, and the DC its
// victim rolls against to shake it off (the turn buttons, A2b-2). A condition switched on by hand has no cause.
// The same object keeps a little of the condition's own state (A2b-2): Bleeding's turns so far, and whether a Weakened
// creature has picked its weapon up again. So every field is optional.
export type Cause = { by?: string; name?: string; dc?: number; turns?: number; held?: boolean;
    successes?: number; failures?: number;      // 'dying': the death roll marks so far (A2b-3)
};
// How conditions are stored: true / false, or the cause (which also means "on")
export type StoredConditions = Record<string, boolean | Cause>;
const isCause = (v: unknown): v is Cause => !!v && typeof v === 'object' && !Array.isArray(v);
export const causerKey = (c: { kind: string; id: number }) => `${c.kind}:${c.id}`;
// The cause a creature leaves when it causes a condition: its spell save DC
export const causeFrom = (c: Creature): Cause => ({ by: causerKey(c), name: c.name, dc: c.spellcasting.saveDc });

// Stored conditions as they are today: an old 'sleep' is read as 'grabbed' (an explicit 'grabbed' wins).
// Unknown names are kept, so nothing stored is ever lost by reading it. Causes are kept too.
export function storedConditions(raw: Record<string, unknown> | null | undefined): StoredConditions {
    const { sleep, ...rest } = (raw ?? {}) as StoredConditions;
    if (sleep !== undefined && rest.grabbed === undefined) rest.grabbed = sleep;
    return rest;
}
// The conditions as on / off, which is all most of the game needs
export function cleanConditions(raw: Record<string, unknown> | null | undefined): Record<string, boolean> {
    return Object.fromEntries(Object.entries(storedConditions(raw)).map(([name, v]) => [name, !!v]));
}
// The causes of the conditions that are on
export function causesOf(raw: Record<string, unknown> | null | undefined): Record<string, Cause> {
    return Object.fromEntries(Object.entries(storedConditions(raw)).filter(([, v]) => isCause(v))) as Record<string, Cause>;
}
// Back to how they are stored: a condition that is on keeps its cause
export function storeConditions(on: Record<string, boolean>, causes: Record<string, Cause>): StoredConditions {
    return Object.fromEntries(Object.entries(on).map(([name, v]) => [name, v && causes[name] ? causes[name] : v]));
}

// Spells that cause conditions on whoever they hit, or who fails the save (or every target of a spell with neither).
// By the spell's name; Gabriel decides which (candidates from the spell texts are listed in docs/specs/actions.md).
// Example: 'Terror Wave': ['panic'],
export const SPELL_CAUSES: Record<string, ConditionName[]> = {};
// Stored exhaustion as a whole number from 0 to MAX_EXHAUSTION (the database allowed 10 before 2026-12-01)
export const cleanExhaustion = (n: unknown): number => Math.min(MAX_EXHAUSTION, Math.max(0, Math.floor(Number(n) || 0)));

// ---- the table ----

type SaveEffect = 'advantage' | 'disadvantage' | 'fail';
type Effect = {
    attacks?: 'disadvantage';                 // its own attacks
    against?: 'advantage' | 'close';          // attacks against it ('close': advantage from 5 ft, disadvantage further)
    saves?: Partial<Record<StatKey, SaveEffect>>;
    cantAct?: true;                           // takes no actions on the table
    noWeapons?: true;                         // can't attack with a weapon (fists and spells still work)
    // movement (A2b-1)
    halfSpeed?: true;                         // its speed is halved (once, however many say so)
    noMove?: true;                            // can't move at all
    closeCrits?: true;                        // an attack that hits it from 5 ft is a crit
    deathRolls?: 'disadvantage';              // its death rolls (A2b-3)
};
// "All saves" means all eight stats, Speed and Luck included
const ALL = (e: SaveEffect): Record<StatKey, SaveEffect> => Object.fromEntries(STATS.map((s) => [s.key, e])) as Record<StatKey, SaveEffect>;

export const AFFLICTIONS: Record<ConditionName, Effect> = {
    blind:   { attacks: 'disadvantage', halfSpeed: true },
    charm:   {},
    deaf:    { against: 'advantage', saves: { cha: 'disadvantage' } },
    lock:    { against: 'advantage', saves: { str: 'fail', dex: 'fail' }, cantAct: true, noMove: true },
    mad:     { saves: { str: 'advantage', con: 'advantage' } },
    disease: { attacks: 'disadvantage', saves: { str: 'disadvantage', dex: 'disadvantage', con: 'disadvantage', int: 'disadvantage' } },
    panic:   { attacks: 'disadvantage' },
    out:     { against: 'advantage', saves: { str: 'fail', dex: 'fail' }, cantAct: true, noMove: true, closeCrits: true },
    bleed:   { saves: { dex: 'disadvantage' } },
    ground:  { attacks: 'disadvantage', against: 'close' },
    weak:    { noWeapons: true, saves: { str: 'fail', con: 'fail', int: 'disadvantage', wis: 'disadvantage', cha: 'disadvantage' } },
    grabbed: { against: 'advantage', saves: { str: 'disadvantage', dex: 'disadvantage' }, noMove: true },
};

// Exhaustion: each level keeps everything from the levels below it. 6 (HP to 0), 7 (death rolls) and 8 (dead)
// change no attack or save, so they are not here yet.
export const EXHAUSTION_LEVELS: Record<number, Effect> = {
    1: { saves: ALL('disadvantage') },
    2: { attacks: 'disadvantage' },
    3: { against: 'advantage', halfSpeed: true },
    4: { saves: ALL('fail') },
    5: { cantAct: true, noMove: true },
    7: { deathRolls: 'disadvantage' },
    // 6 (HP drops to 0) and 8 (dead) are done by the server when the level is reached (exhaustionReached)
};

// Every effect a creature has right now, each with the words that say why ("Blinded", "Exhaustion 2").
// Takes only what it reads, so a sheet can use it while it is still working out the creature (its speed).
type Afflicted = { conditions?: Record<string, unknown> | null; exhaustion?: unknown; kind?: string; hp?: { current: number } };
function effectsOf(c: Afflicted): { why: string; fx: Effect }[] {
    const out: { why: string; fx: Effect }[] = [];
    // dead, or dying at 0 HP (a character: A2b-3), before anything else
    const life = lifeOf(c);
    if (life === 'dead') out.push({ why: 'Dead', fx: { cantAct: true, noMove: true } });
    if (life === 'dying') out.push({ why: 'Unconscious at 0 HP', fx: AFFLICTIONS.out });
    const on = cleanConditions(c.conditions);
    for (const name of CONDITIONS) if (on[name]) out.push({ why: CONDITION_WORDS[name], fx: AFFLICTIONS[name] });
    const level = cleanExhaustion(c.exhaustion);
    for (let n = 1; n <= level; n++) if (EXHAUSTION_LEVELS[n]) out.push({ why: `Exhaustion ${n}`, fx: EXHAUSTION_LEVELS[n] });
    return out;
}

// ---- movement (A2b-1) ----

// Its speed after conditions: halved once if anything halves it (Blinded, Exhaustion 3)
export function speedAfter(c: Afflicted, speedFt: number): number {
    return effectsOf(c).some((e) => e.fx.halfSpeed) ? Math.floor(speedFt / 2) : speedFt;
}

// Why it can't move, or null when it can
export function whyCantMove(c: Creature): string | null {
    const stuck = effectsOf(c).find((e) => e.fx.noMove);
    return stuck ? `${c.name} can't move (${stuck.why})` : null;
}

// What getting up costs a Grounded creature: half its speed, in whole hexes (5 ft each), rounded up. 0 when standing.
export function standUpCostFt(c: Creature): number {
    if (!cleanConditions(c.conditions).ground) return 0;
    return Math.ceil(c.speedFt / 2 / 5) * 5;
}

// An attack that hits from 5 ft is a crit (Unconscious): the reason, or null
export function closeCritOf(target: Creature, feet: number): string | null {
    if (feet > 5) return null;
    const e = effectsOf(target).find((x) => x.fx.closeCrits);
    return e ? `${target.name}: ${e.why}, 5 ft away` : null;
}

// Mad (A2b-5): every hit it lands is a crit. The reason, or null.
export function madCritOf(attacker: Creature): string | null {
    return attacker.conditions.mad ? `${attacker.name}: Mad` : null;
}

// ---- asking the table ----

// Charmed (A2b-4): it can't attack whoever charmed it. The charmer's name, or null.
export function charmedBy(c: Creature, target: Creature): string | null {
    const cause = c.conditions.charm ? c.causes.charm : undefined;
    return cause?.by && cause.by === causerKey(target) ? (cause.name ?? 'someone') : null;
}

// Why this creature can't use this act on the table, or null when it can. A Weakened creature has dropped its
// weapon: Fists (and spells) still work. Monster attacks don't say which are weapons yet, so a Weakened monster
// keeps all of them (docs/specs/actions.md).
export function whyCantAct(c: Creature, weapon: WeaponAction | null): string | null {
    for (const { why, fx } of effectsOf(c)) {
        if (fx.cantAct) return `${c.name} can't act (${why})`;
        if (fx.noWeapons && !c.causes.weak?.held && weapon && c.kind === 'character' && weapon.key !== 'fists') return `${c.name} has dropped their weapon (${why}): only Fists or spells`;
    }
    return null;
}

// The edge on one attack roll and every reason for it. Both kinds of reason cancel out to a normal roll (5e), but
// the reasons are still kept so the feed can say so. feet: how far apart; normalFt: a weapon's first range
// number when it has two ("80/320 ft" -> 80), else null (spells and melee weapons have no long range).
export type EdgeWhy = { edge: Edge | null; advantage: string[]; disadvantage: string[] };

// marks (actions A3): the target took the Dodge; helpedBy names whoever took the Help against the target.
// A Dodge counts only while the dodger can act (5e: it ends when the creature is incapacitated).
// hiding (A6): the attacker is hidden (advantage), or the target is (disadvantage: it can't be seen)
export type AttackMarks = { dodging?: boolean; helpedBy?: string | null; attackerHidden?: boolean; targetHidden?: boolean };

export function attackEdge(attacker: Creature, target: Creature, feet: number, normalFt: number | null, marks: AttackMarks = {}): EdgeWhy {
    const advantage: string[] = [];
    const disadvantage: string[] = [];
    if (marks.dodging && !whyCantAct(target, null)) disadvantage.push(`${target.name}: Dodging`);
    if (marks.helpedBy) advantage.push(`helped by ${marks.helpedBy}`);
    if (marks.attackerHidden) advantage.push(`${attacker.name}: hidden`);
    if (marks.targetHidden) disadvantage.push(`${target.name} is hidden`);
    for (const { why, fx } of effectsOf(attacker)) {
        if (fx.attacks === 'disadvantage') disadvantage.push(`${attacker.name}: ${why}`);
    }
    for (const { why, fx } of effectsOf(target)) {
        if (fx.against === 'advantage') advantage.push(`${target.name}: ${why}`);
        if (fx.against === 'close') (feet <= 5 ? advantage : disadvantage).push(`${target.name}: ${why}${feet <= 5 ? ', 5 ft away' : `, ${feet} ft away`}`);
    }
    if (normalFt != null && feet > normalFt) disadvantage.push(`long range (past ${normalFt} ft)`);
    return { edge: edgeFrom(advantage.length > 0, disadvantage.length > 0), advantage, disadvantage };
}

// A saving throw: fails on its own (fail names why), or rolls with an edge
export type SaveWhy = EdgeWhy & { fail: string | null };

// dodging (actions A3): a creature that took the Dodge has advantage on Precision (DEX) saves
export function saveEdge(c: Creature, stat: StatKey | null, dodging = false): SaveWhy {
    const advantage: string[] = [];
    const disadvantage: string[] = [];
    let fail: string | null = null;
    if (dodging && stat === 'dex' && !whyCantAct(c, null)) advantage.push(`${c.name}: Dodging`);
    if (stat) {
        for (const { why, fx } of effectsOf(c)) {
            const e = fx.saves?.[stat];
            if (e === 'fail') fail ??= `${c.name}: ${why}`;
            else if (e === 'advantage') advantage.push(`${c.name}: ${why}`);
            else if (e === 'disadvantage') disadvantage.push(`${c.name}: ${why}`);
        }
    }
    return { edge: edgeFrom(advantage.length > 0, disadvantage.length > 0), advantage, disadvantage, fail };
}

// " with advantage (Hound: Paralyzed)" / " (advantage and disadvantage cancel: ...)" / "" for the feed.
// dice: both d20s, shown only to whoever sees the numbers.
export function edgeText(w: EdgeWhy, dice: [number, number] | null): string {
    const reasons = [...w.advantage, ...w.disadvantage];
    if (reasons.length === 0) return '';
    if (!w.edge) return ` (advantage and disadvantage cancel: ${reasons.join('; ')})`;
    const rolled = dice ? `rolled ${dice[0]} and ${dice[1]}; ` : '';
    return ` with ${w.edge} (${rolled}${(w.edge === 'advantage' ? w.advantage : w.disadvantage).join('; ')})`;
}

// ---- turn buttons and the start of a turn (A2b-2) ----

// The DC to shake a condition off: its causer's, or 10 when nothing caused it
export const dcOf = (c: Creature, name: string): number => c.causes[name]?.dc ?? 10;
export const BLEED_SAVE_FROM_TURN = 4;           // Bleeding: the Endurance save starts on its 4th turn
export const POISON_SPREAD_PERCENT = 25;         // Poisoned: the chance, each of its turns, to spread to each piece
export const POISON_SPREAD_FT = 10;              //   ... within this many feet

export type ConditionRollKey = 'breakFree' | 'pickUp' | 'bleed' | 'death';
export type ConditionRollChoice = { key: ConditionRollKey; name: string; detail: string; cost: 'action' | null };

// The buttons its conditions give it now. The bleeding save is due from its 4th bleeding turn, once a turn (the
// turn record's bleedSaved says it was made; the caller greys it out).
export function conditionRollsOf(c: Creature): ConditionRollChoice[] {
    const out: ConditionRollChoice[] = [];
    if (c.conditions.grabbed) out.push({ key: 'breakFree', name: 'Break free', detail: `Might check, DC ${dcOf(c, 'grabbed')}: no longer Grabbed`, cost: 'action' });
    if (c.conditions.weak && !c.causes.weak?.held && c.kind === 'character') {
        out.push({ key: 'pickUp', name: 'Pick up weapon', detail: `Might check, DC ${dcOf(c, 'weak')}: weapons again`, cost: 'action' });
    }
    if (c.conditions.bleed && (c.causes.bleed?.turns ?? 0) >= BLEED_SAVE_FROM_TURN) {
        out.push({ key: 'bleed', name: 'Bleeding save', detail: `Endurance save, DC ${dcOf(c, 'bleed')}: a fail costs 1d4 HP`, cost: null });
    }
    if (lifeOf(c) === 'dying') {
        const m = marksOf(c);
        out.push({ key: 'death', name: 'Death roll', detail: `10 or more succeeds · ${m.successes} of 3 successes, ${m.failures} of 3 failures`, cost: null });
    }
    return out;
}

const statModOf = (c: Creature, key: StatKey) => c.stats.find((s) => s.key === key)?.mod ?? 0;

// One button pressed: the roll, what it changes, and a line for the feed.
//   conditions: the whole stored list after it (null: nothing changed)   damage: HP it loses (the bleeding save)
export type ConditionRollResult = { error: string } | {
    success: boolean; total: number; dc: number; line: string; conditions: StoredConditions | null; damage: number;
    setHp?: number;                // the death rolls: back up with this much HP
};

export function rollCondition(c: Creature, key: ConditionRollKey, rng: Rng): ConditionRollResult {
    const choice = conditionRollsOf(c).find((x) => x.key === key);
    if (!choice) return { error: `${c.name} has nothing to roll for that now` };
    const stored = storeConditions(c.conditions, c.causes);
    if (key === 'death') return deathRoll(c, stored, rng);
    if (key === 'breakFree' || key === 'pickUp') {
        const name = key === 'breakFree' ? 'grabbed' : 'weak';
        const dc = dcOf(c, name);
        const r = rollToHit(statModOf(c, 'str'), rng);
        const success = r.total >= dc;
        if (success) stored[name] = key === 'breakFree' ? false : { ...c.causes.weak, held: true };
        const line = key === 'breakFree'
            ? `${c.name} tries to break free: Might ${r.total} against DC ${dc}, ${success ? 'free' : 'still Grabbed'}`
            : `${c.name} reaches for their weapon: Might ${r.total} against DC ${dc}, ${success ? 'it is back in hand' : 'still out of reach'}`;
        return { success, total: r.total, dc, line, conditions: success ? stored : null, damage: 0 };
    }
    // the bleeding save: Endurance, with its own edges (Poisoned gives disadvantage, ...)
    const dc = dcOf(c, 'bleed');
    const why = saveEdge(c, 'con');
    if (why.fail) {
        const damage = rollDice('1d4', rng).total;
        return { success: false, total: 0, dc, damage, conditions: null, line: `${c.name} fails the bleeding save on its own (${why.fail}) and loses ${damage} HP` };
    }
    const r = rollToHit(c.saves.con ?? 0, rng, why.edge);
    const success = r.total >= dc;
    const damage = success ? 0 : rollDice('1d4', rng).total;
    const line = `${c.name}'s bleeding save: Endurance ${r.total}${edgeText(why, r.dice ?? null)} against DC ${dc}, ${success ? 'holds on' : `loses ${damage} HP`}`;
    return { success, total: r.total, dc, line, conditions: null, damage };
}

// What happens to its conditions as its turn starts: Bleeding counts one more turn, and stops when it is Unconscious.
// The stored list after it (null: nothing changed) and lines for the feed.
export function turnStartOf(c: Creature): { conditions: StoredConditions | null; lines: string[] } {
    if (!c.conditions.bleed) return { conditions: null, lines: [] };
    const stored = storeConditions(c.conditions, c.causes);
    if (c.conditions.out) {
        stored.bleed = false;
        return { conditions: stored, lines: [`${c.name} stops bleeding (Unconscious)`] };
    }
    const turns = (c.causes.bleed?.turns ?? 0) + 1;
    stored.bleed = { ...c.causes.bleed, turns };
    const lines = turns >= BLEED_SAVE_FROM_TURN ? [`${c.name} is still bleeding: an Endurance save is due this turn`] : [];
    return { conditions: stored, lines };
}

// Poisoned spreading: which of the creatures near it catch it (each rolls 1-100; up to 25 catches it). nearby: the
// creatures within 10 ft that aren't Poisoned yet. The poison carries its cause (the same DC).
export function poisonSpreads<T>(nearby: T[], rng: Rng): T[] {
    return nearby.filter(() => rng(100) <= POISON_SPREAD_PERCENT);
}

// ---- death rolls (A2b-3): characters only; a monster at 0 HP is down ----

export const DEATH_MARKS_NEEDED = 3;
export type Life = 'alive' | 'dying' | 'dead';

// Dead (stored as the condition 'dead'), dying (a character at 0 HP), or alive
export function lifeOf(c: Afflicted): Life {
    if (cleanConditions(c.conditions).dead) return 'dead';
    if (c.kind === 'character' && c.hp && c.hp.current <= 0) return 'dying';
    return 'alive';
}
// The death roll marks so far (kept on the stored condition 'dying')
const marksOf = (c: Creature) => ({ successes: c.causes.dying?.successes ?? 0, failures: c.causes.dying?.failures ?? 0 });

// Where the marks lead: back up (3 successes), dead (3 failures), or still dying with the new marks
function afterMarks(c: Creature, stored: StoredConditions, successes: number, failures: number): { conditions: StoredConditions; setHp?: number; end: string } {
    if (successes >= DEATH_MARKS_NEEDED) {
        delete stored.dying;
        return { conditions: stored, setHp: 1, end: `${c.name} gets back up with 1 HP` };
    }
    if (failures >= DEATH_MARKS_NEEDED) {
        delete stored.dying;
        stored.dead = true;
        return { conditions: stored, end: `${c.name} dies` };
    }
    stored.dying = { successes, failures };
    return { conditions: stored, end: `${successes} of 3 successes, ${failures} of 3 failures` };
}

// One death roll: a d20 (disadvantage from Exhaustion 7). 10 or more is a success, a natural 20 two successes, a
// natural 1 two failures.
function deathRoll(c: Creature, stored: StoredConditions, rng: Rng): ConditionRollResult {
    const advantage: string[] = [];
    const disadvantage: string[] = [];
    for (const { why, fx } of effectsOf(c)) if (fx.deathRolls === 'disadvantage') disadvantage.push(`${c.name}: ${why}`);
    const why: EdgeWhy = { edge: edgeFrom(advantage.length > 0, disadvantage.length > 0), advantage, disadvantage };
    const r = rollToHit(0, rng, why.edge);
    const m = marksOf(c);
    const success = r.natural >= 10;
    const add = r.natural === 20 || r.natural === 1 ? 2 : 1;
    const after = afterMarks(c, stored, m.successes + (success ? add : 0), m.failures + (success ? 0 : add));
    const what = r.natural === 20 ? 'a natural 20: two successes' : r.natural === 1 ? 'a natural 1: two failures' : success ? 'a success' : 'a failure';
    return { success, total: r.natural, dc: 10, damage: 0, conditions: after.conditions, setHp: after.setHp,
        line: `${c.name}'s death roll: ${r.natural}${edgeText(why, r.dice ?? null)}, ${what}. ${after.end}` };
}

// Hit while dying (5e): a failure, a crit two. The stored list after it and a line, or null when it isn't dying.
export function hitWhileDying(c: Creature, crit: boolean): { conditions: StoredConditions; line: string } | null {
    if (lifeOf(c) !== 'dying') return null;
    const m = marksOf(c);
    const after = afterMarks(c, storeConditions(c.conditions, c.causes), m.successes, m.failures + (crit ? 2 : 1));
    return { conditions: after.conditions, line: `${c.name} is hit while dying: ${crit ? 'two failures' : 'a failure'}. ${after.end}` };
}

// Exhaustion reaching 6 drops HP to 0; reaching 8 is dead (a character; a monster just drops to 0 HP)
export function exhaustionReached(before: number, after: number): { toZero: boolean; dies: boolean } {
    return { toZero: before < 6 && after >= 6, dies: before < 8 && after >= 8 };
}
