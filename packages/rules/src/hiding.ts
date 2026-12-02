// Hide and Search (actions A6, spec: docs/specs/actions.md). Gabriel (2026-12-02):
//   - There is no passive Awareness. Each foe has a fixed "bar" instead: its Awareness + its proficiency bonus (the
//     proficiency is added even when it is trained in Awareness).
//   - Hide uses the action, and only works where no foe can see the hider. It rolls d20 + Stealth, and must reach
//     every foe's bar. The total is kept: it is what a Search has to reach.
//   - Search uses the action: d20 + Awareness. Every hidden foe it could see (if it weren't hidden) whose Stealth total
//     it reaches is found.
//   - Hiding ends when the hider attacks or casts a spell, or is found. Its first attack from hiding has advantage.
// Who is hidden is kept in the turn order (`hidden`: token id -> Stealth total), so it ends with the fight.
import { rollToHit, type Rng, type ToHitRoll } from './dice.ts';
import { canSee } from './sight.ts';
import { lifeOf, cleanConditions } from './afflictions.ts';
import type { Hex } from './board/hex.ts';
import type { Creature } from './creature.ts';

export type Hidden = Record<string, number>;          // token id -> its Stealth total

// One creature on the board, as these rules need it
export type Seen = { tokenId: number; name: string; hex: Hex; creature: Creature };

const skillOf = (c: Creature, id: string): number => c.skills.find((s) => s.id === id)?.value ?? 0;
export const stealthOf = (c: Creature): number => skillOf(c, 'stealth');
export const awarenessOf = (c: Creature): number => skillOf(c, 'awareness');

// The bar a Hide must reach to slip past this foe
export const hideBarOf = (c: Creature): number => awarenessOf(c) + c.proficiency;

// A foe that is down, dead, unconscious or blinded notices nothing: it neither stops a Hide nor sets a bar
export function isWatching(c: Creature): boolean {
    const on = cleanConditions(c.conditions);
    return lifeOf(c) === 'alive' && c.hp.current > 0 && !on.out && !on.blind;
}

// The foes that can see this hex now (any one of them stops a Hide)
export function whoSees(at: Hex, foes: Seen[], blockers: Set<string>): Seen[] {
    return foes.filter((f) => isWatching(f.creature) && canSee(f.hex, at, blockers));
}

export type HideRoll = { hidden: boolean; total: number; roll: ToHitRoll; spottedBy: string[]; line: string };

// The Hide's roll, once the hider is out of every foe's sight (whoSees found nobody). spottedBy: the foes whose bar
// the roll didn't reach. A tie hides (the roll only has to reach the bar).
export function rollHide(hider: Creature, foes: Seen[], rng: Rng): HideRoll {
    const roll = rollToHit(stealthOf(hider), rng);
    const spottedBy = foes.filter((f) => isWatching(f.creature) && roll.total < hideBarOf(f.creature)).map((f) => f.name);
    const hidden = spottedBy.length === 0;
    const line = hidden
        ? `Stealth ${roll.total} (rolled ${roll.natural}): ${hider.name} is hidden`
        : `Stealth ${roll.total} (rolled ${roll.natural}): not hidden, noticed by ${spottedBy.join(', ')}`;
    return { hidden, total: roll.total, roll, spottedBy, line };
}

export type SearchRoll = { total: number; roll: ToHitRoll; found: number[]; line: string };

// A Search: d20 + Awareness against each hidden foe the searcher could see if it weren't hidden.
// hiddenFoes: the foes hidden now, each with its Stealth total.
export function rollSearch(searcher: Seen, hiddenFoes: (Seen & { stealth: number })[], blockers: Set<string>, rng: Rng): SearchRoll {
    const roll = rollToHit(awarenessOf(searcher.creature), rng);
    const found = hiddenFoes.filter((f) => canSee(searcher.hex, f.hex, blockers) && roll.total >= f.stealth);
    const names = found.map((f) => f.name);
    const line = `Awareness ${roll.total} (rolled ${roll.natural}): ${names.length ? `finds ${names.join(', ')}` : 'finds nothing'}`;
    return { total: roll.total, roll, found: found.map((f) => f.tokenId), line };
}

// ---- the record in the turn order ----

// A saved record, or a clean one (never trust a stored blob's shape)
export function hiddenOf(raw: unknown): Hidden {
    const out: Hidden = {};
    if (!raw || typeof raw !== 'object') return out;
    for (const [id, total] of Object.entries(raw as Record<string, unknown>)) {
        if (/^\d+$/.test(id) && Number.isFinite(total)) out[id] = total as number;
    }
    return out;
}

// The record with these tokens no longer hidden
export function reveal(hidden: Hidden, tokenIds: number[]): Hidden {
    const out = { ...hidden };
    for (const id of tokenIds) delete out[String(id)];
    return out;
}

export const isHidden = (hidden: Hidden | null | undefined, tokenId: number): boolean => hidden?.[String(tokenId)] != null;
