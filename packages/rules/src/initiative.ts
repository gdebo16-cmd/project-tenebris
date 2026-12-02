// Turn order for the DM page (R5.7). The server rolls everyone's initiative (d20 + their Creature's initiative),
// sorts, and keeps whose turn it is and the round. The DM only says "roll", "next turn" or "clear".
// It also keeps what each creature has used of its turn (`uses`, turn economy E2): it lives here, with the order,
// and is reset for a creature when its turn comes round (turns.ts has the rules for spending it).
import { rollToHit, type Rng } from './dice.ts';
import { combatantKey, startTurn, turnUsesOf, type TurnUses } from './turns.ts';
import { hiddenOf, type Hidden } from './hiding.ts';

export type Combatant = { kind: 'character' | 'monster'; id: number; name: string; bonus: number };
export type InitiativeEntry = Combatant & { roll: number };
// hidden (actions A6): who has hidden, by token id, with its Stealth total; it lasts until found, or until it attacks
export type InitiativeState = { round: number; turn: number; order: InitiativeEntry[]; uses: TurnUses; hidden: Hidden };

export type InitiativeOp = 'roll' | 'next' | 'clear';
const OPS: InitiativeOp[] = ['roll', 'next', 'clear'];

export function checkInitiativeRequest(body: unknown): { error: string } | { op: InitiativeOp } {
    const op = ((body ?? {}) as Record<string, unknown>).op;
    if (!OPS.includes(op as InitiativeOp)) return { error: 'op must be roll, next or clear' };
    return { op: op as InitiativeOp };
}

// Highest roll first. Ties: the higher bonus, then characters before monsters, then by name.
export function rollInitiative(combatants: Combatant[], rng: Rng): InitiativeState {
    const order = combatants
        .map((c) => ({ ...c, roll: rollToHit(c.bonus, rng).total }))
        .sort((a, b) => b.roll - a.roll || b.bonus - a.bonus
            || (a.kind === b.kind ? 0 : a.kind === 'character' ? -1 : 1)
            || a.name.localeCompare(b.name));
    return { round: 1, turn: 0, order, uses: {}, hidden: {} };      // nobody has used anything yet
}

// Whose turn it is, as a combatant key ("character:12"), or null for an empty order
export function currentKey(state: InitiativeState): string | null {
    const e = state.order[state.turn];
    return e ? combatantKey(e.kind, e.id) : null;
}

// The next turn; after the last one, back to the top and a new round.
// The creature whose turn starts gets everything back (movement, action, bonus action, reaction).
export function nextTurn(state: InitiativeState): InitiativeState {
    if (state.order.length === 0) return state;
    const turn = state.turn + 1;
    const moved = turn >= state.order.length ? { ...state, turn: 0, round: state.round + 1 } : { ...state, turn };
    return { ...moved, uses: startTurn(state.uses, currentKey(moved)!) };
}

// A saved state from the database, or null if it isn't one (never trust a stored blob's shape)
export function initiativeOf(raw: unknown): InitiativeState | null {
    const s = raw as InitiativeState | null;
    if (!s || !Array.isArray(s.order) || !Number.isInteger(s.round) || !Number.isInteger(s.turn)) return null;
    return { round: s.round, turn: Math.min(Math.max(0, s.turn), Math.max(0, s.order.length - 1)), order: s.order, uses: turnUsesOf(s.uses), hidden: hiddenOf(s.hidden) };
}
