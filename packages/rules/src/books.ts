// The reference books (Players Handbook, Monster Manual, Eldrathar Compendium): the pure parts shared by the three
// book pages. Building a table of contents, finding entries in it, putting the Monster Manual A to Z, and saying in
// words what a condition or an exhaustion level does (read from the afflictions table, so the book never disagrees
// with the game).

import { AFFLICTIONS, CONDITION_WORDS, CONDITIONS, EXHAUSTION_LEVELS, MAX_EXHAUSTION, type ConditionName } from './afflictions.ts';
import { STATS, type StatKey } from './stats.ts';

// ---- the table of contents ----

// One line in a book's contents. `group` is the heading it sits under (a part, a chapter, a letter); `text` is what
// the entry says, used only for searching (not shown).
export type TocEntry = { id: string; title: string; group?: string; note?: string; text?: string };
export type TocGroup = { label: string; entries: TocEntry[] };

const words = (search: string): string[] => search.toLowerCase().split(/\s+/).filter(Boolean);

// Does this entry match every word typed? Looks in its title, its group, its note and its text.
export function tocMatches(entry: TocEntry, search: string): boolean {
    const all = words(search);
    if (all.length === 0) return true;
    const hay = `${entry.title} ${entry.group ?? ''} ${entry.note ?? ''} ${entry.text ?? ''}`.toLowerCase();
    return all.every((w) => hay.includes(w));
}

// The contents as groups, in the order the entries come, keeping only the entries that match the search.
// Entries without a group go in one group with an empty label.
export function groupToc(entries: TocEntry[], search = ''): TocGroup[] {
    const groups: TocGroup[] = [];
    for (const e of entries) {
        if (!tocMatches(e, search)) continue;
        const label = e.group ?? '';
        let g = groups.find((x) => x.label === label);
        if (!g) { g = { label, entries: [] }; groups.push(g); }
        g.entries.push(e);
    }
    return groups;
}

export const countToc = (groups: TocGroup[]): number => groups.reduce((n, g) => n + g.entries.length, 0);

// ---- the Monster Manual: A to Z ----

// A to Z by name, ignoring case and a leading "The " ("The Hollow" sits under H, as in a printed manual)
const sortName = (name: string) => name.replace(/^the\s+/i, '').toLowerCase();
export function alphabetical<T extends { name: string }>(list: T[]): T[] {
    return [...list].sort((a, b) => sortName(a.name).localeCompare(sortName(b.name)) || a.name.localeCompare(b.name));
}
export const letterOf = (name: string): string => (sortName(name)[0] ?? '#').toUpperCase();

// ---- conditions and exhaustion, in words ----

type SaveEffect = 'advantage' | 'disadvantage' | 'fail';
type Effect = {
    attacks?: 'disadvantage';
    against?: 'advantage' | 'close';
    saves?: Partial<Record<StatKey, SaveEffect>>;
    cantAct?: true;
    noWeapons?: true;
    halfSpeed?: true;
    noMove?: true;
    closeCrits?: true;
    deathRolls?: 'disadvantage';
};

const statLabel = (key: string) => STATS.find((s) => s.key === key)?.label ?? key;

// The saves an effect changes, as one phrase: "all saves", or "Might and Precision saves"
function savesPhrase(saves: Partial<Record<StatKey, SaveEffect>>, kind: SaveEffect): string | null {
    const keys = STATS.filter((s) => saves[s.key] === kind).map((s) => statLabel(s.key));
    if (keys.length === 0) return null;
    if (keys.length === STATS.length) return 'all saves';
    if (keys.length === 1) return `${keys[0]} saves`;
    return `${keys.slice(0, -1).join(', ')} and ${keys[keys.length - 1]} saves`;
}

// What one effect does, one sentence each
export function effectLines(fx: Effect): string[] {
    const out: string[] = [];
    if (fx.attacks) out.push('Disadvantage on its own attacks.');
    if (fx.against === 'advantage') out.push('Attacks against it have advantage.');
    if (fx.against === 'close') out.push('Attacks against it have advantage from 5 ft, and disadvantage from farther away.');
    if (fx.closeCrits) out.push('An attack that hits it from 5 ft is a critical hit.');
    if (fx.saves) {
        const dis = savesPhrase(fx.saves, 'disadvantage');
        const adv = savesPhrase(fx.saves, 'advantage');
        const fail = savesPhrase(fx.saves, 'fail');
        if (dis) out.push(`Disadvantage on ${dis}.`);
        if (adv) out.push(`Advantage on ${adv}.`);
        if (fail) out.push(`It fails ${fail} automatically.`);
    }
    if (fx.halfSpeed) out.push('Its speed is halved.');
    if (fx.noMove) out.push("It can't move.");
    if (fx.cantAct) out.push("It can't take actions.");
    if (fx.noWeapons) out.push("It can't attack with a weapon (fists and spells still work).");
    if (fx.deathRolls) out.push('Disadvantage on its death rolls.');
    return out;
}

export type ConditionEntry = { key: ConditionName; name: string; lines: string[] };

// The 12 conditions with what each does on a roll
export function conditionEntries(): ConditionEntry[] {
    return CONDITIONS.map((key) => {
        const lines = effectLines(AFFLICTIONS[key] as Effect);
        if (key === 'charm') lines.push("It can't attack whoever charmed it.");
        return { key, name: CONDITION_WORDS[key], lines };
    });
}

export type ExhaustionEntry = { level: number; lines: string[] };

// Exhaustion 1 to 8. Each level keeps everything from the levels below it. Levels 6 and 8 are done by the server
// (exhaustionReached): 6 drops HP to 0, 8 is dead.
export function exhaustionEntries(): ExhaustionEntry[] {
    const out: ExhaustionEntry[] = [];
    for (let level = 1; level <= MAX_EXHAUSTION; level++) {
        const lines = effectLines((EXHAUSTION_LEVELS[level] ?? {}) as Effect);
        if (level === 6) lines.push('Its HP drops to 0.');
        if (level === 8) lines.push('It dies (a character; a monster just drops to 0 HP).');
        out.push({ level, lines });
    }
    return out;
}
