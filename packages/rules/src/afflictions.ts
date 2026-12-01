// Afflictions (conditions) and exhaustion: what each does to a d20 in a fight (actions track, A2).
// Gabriel filled the table in on 2026-12-01 (the "Tenebris Condition Rules" chart). Only the roll effects live here:
// advantage, disadvantage, saves that fail on their own, and who can't act. Everything else a condition does
// (half speed, madness picking targets, poison spreading, bleeding saves...) is listed in docs/specs/actions.md
// as later work.
import { edgeFrom, type Edge } from './dice.ts';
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

// Stored conditions as they are today: an old 'sleep' is read as 'grabbed' (an explicit 'grabbed' wins).
// Unknown names are kept, so nothing stored is ever lost by reading it.
export function cleanConditions(raw: Record<string, boolean> | null | undefined): Record<string, boolean> {
    const { sleep, ...rest } = raw ?? {};
    if (sleep !== undefined && rest.grabbed === undefined) rest.grabbed = sleep;
    return rest;
}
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
};

// Every effect a creature has right now, each with the words that say why ("Blinded", "Exhaustion 2").
// Takes only what it reads, so a sheet can use it while it is still working out the creature (its speed).
type Afflicted = { conditions?: Record<string, boolean> | null; exhaustion?: unknown };
function effectsOf(c: Afflicted): { why: string; fx: Effect }[] {
    const out: { why: string; fx: Effect }[] = [];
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

// ---- asking the table ----

// Why this creature can't use this act on the table, or null when it can. A Weakened creature has dropped its
// weapon: Fists (and spells) still work. Monster attacks don't say which are weapons yet, so a Weakened monster
// keeps all of them (docs/specs/actions.md).
export function whyCantAct(c: Creature, weapon: WeaponAction | null): string | null {
    for (const { why, fx } of effectsOf(c)) {
        if (fx.cantAct) return `${c.name} can't act (${why})`;
        if (fx.noWeapons && weapon && c.kind === 'character' && weapon.key !== 'fists') return `${c.name} has dropped their weapon (${why}): only Fists or spells`;
    }
    return null;
}

// The edge on one attack roll and every reason for it. Both kinds of reason cancel out to a normal roll (5e), but
// the reasons are still kept so the feed can say so. feet: how far apart; normalFt: a weapon's first range
// number when it has two ("80/320 ft" -> 80), else null (spells and melee weapons have no long range).
export type EdgeWhy = { edge: Edge | null; advantage: string[]; disadvantage: string[] };

// marks (actions A3): the target took the Dodge; helpedBy names whoever took the Help against the target.
// A Dodge counts only while the dodger can act (5e: it ends when the creature is incapacitated).
export type AttackMarks = { dodging?: boolean; helpedBy?: string | null };

export function attackEdge(attacker: Creature, target: Creature, feet: number, normalFt: number | null, marks: AttackMarks = {}): EdgeWhy {
    const advantage: string[] = [];
    const disadvantage: string[] = [];
    if (marks.dodging && !whyCantAct(target, null)) disadvantage.push(`${target.name}: Dodging`);
    if (marks.helpedBy) advantage.push(`helped by ${marks.helpedBy}`);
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
