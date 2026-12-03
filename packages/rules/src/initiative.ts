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
// lineup (board actions BA3): while the DM is gathering the fight ("Initiate combat"), before it starts; the order is
// empty until then, so nothing counts as a fight yet
export type InitiativeState = { round: number; turn: number; order: InitiativeEntry[]; uses: TurnUses; hidden: Hidden; lineup?: LineupEntry[] };
// one creature in the lineup: its roll (null: a player who hasn't rolled on their sheet yet), and out (the DM's x)
export type LineupEntry = Combatant & { roll: number | null; out: boolean };

// lineup: open the lineup (Initiate combat); out: the x on one creature (key); start: the DM's Start
export type InitiativeOp = 'roll' | 'next' | 'clear' | 'lineup' | 'out' | 'start';
const OPS: InitiativeOp[] = ['roll', 'next', 'clear', 'lineup', 'out', 'start'];

export function checkInitiativeRequest(body: unknown): { error: string } | { op: InitiativeOp; key?: string } {
    const { op, key } = (body ?? {}) as Record<string, unknown>;
    if (!OPS.includes(op as InitiativeOp)) return { error: 'op must be roll, next, clear, lineup, out or start' };
    if (op === 'out' && typeof key !== 'string') return { error: 'out needs the key of the creature ("character:12")' };
    return op === 'out' ? { op, key: key as string } : { op: op as InitiativeOp };
}

// Highest roll first. Ties: the higher bonus, then characters before monsters, then by name.
const inOrder = (entries: InitiativeEntry[]): InitiativeEntry[] => [...entries].sort((a, b) => b.roll - a.roll || b.bonus - a.bonus
    || (a.kind === b.kind ? 0 : a.kind === 'character' ? -1 : 1)
    || a.name.localeCompare(b.name));

export function rollInitiative(combatants: Combatant[], rng: Rng): InitiativeState {
    const order = inOrder(combatants.map((c) => ({ ...c, roll: rollToHit(c.bonus, rng).total })));
    return { round: 1, turn: 0, order, uses: {}, hidden: {} };      // nobody has used anything yet
}

// ---- Initiate combat (board actions BA3, spec: docs/specs/board-actions.md) ----
// Gabriel (2026-12-02): an "Initiate combat" button on the board; monsters' initiative is rolled at once, each player
// rolls theirs on their own sheet and the lineup fills in; an x takes out anyone not taking part; the DM presses Start.

// Between fights (board actions BA4): no order, nothing counted, but who is hidden is kept (a creature that hid out of
// combat is still hidden when the fight starts)
export const noFight = (hidden: Hidden = {}): InitiativeState => ({ round: 0, turn: 0, order: [], uses: {}, hidden });

// The lineup, with every monster rolled and every player waiting for their sheet's roll. hidden: kept from before.
export function openLineup(combatants: Combatant[], rng: Rng, hidden: Hidden = {}): InitiativeState {
    const lineup = combatants.map((c): LineupEntry => ({ ...c, roll: c.kind === 'monster' ? rollToHit(c.bonus, rng).total : null, out: false }));
    return { ...noFight(hidden), lineup };
}

// A player rolled initiative on their sheet: it fills their place (only the first roll counts). null: nothing to fill.
export function lineupRoll(state: InitiativeState, key: string, total: number): InitiativeState | null {
    const at = (state.lineup ?? []).findIndex((e) => combatantKey(e.kind, e.id) === key && e.roll == null);
    if (at < 0) return null;
    return { ...state, lineup: state.lineup!.map((e, i) => (i === at ? { ...e, roll: total } : e)) };
}

// The DM's x: out of the fight (or, pressed again, back in). null: no such creature in the lineup.
export function lineupToggle(state: InitiativeState, key: string): InitiativeState | null {
    if (!(state.lineup ?? []).some((e) => combatantKey(e.kind, e.id) === key)) return null;
    return { ...state, lineup: state.lineup!.map((e) => (combatantKey(e.kind, e.id) === key ? { ...e, out: !e.out } : e)) };
}

// The DM's Start: everyone still in, in order. Anyone who hasn't rolled yet is rolled for (d20 + their initiative).
export function startFight(state: InitiativeState, rng: Rng): { error: string } | InitiativeState {
    const taking = (state.lineup ?? []).filter((e) => !e.out);
    if (taking.length === 0) return { error: 'Nobody is in the fight: put someone back in first' };
    const order = inOrder(taking.map(({ kind, id, name, bonus, roll }) => ({ kind, id, name, bonus, roll: roll ?? rollToHit(bonus, rng).total })));
    return { round: 1, turn: 0, order, uses: {}, hidden: state.hidden };      // whoever hid before the fight stays hidden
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

const cleanEntry = (e: LineupEntry): LineupEntry => ({ kind: e.kind === 'monster' ? 'monster' : 'character', id: Number(e.id), name: String(e.name ?? ''),
    bonus: Number(e.bonus) || 0, roll: Number.isFinite(e.roll) ? e.roll : null, out: e.out === true });

// A saved state from the database, or null if it isn't one (never trust a stored blob's shape)
export function initiativeOf(raw: unknown): InitiativeState | null {
    const s = raw as InitiativeState | null;
    if (!s || !Array.isArray(s.order) || !Number.isInteger(s.round) || !Number.isInteger(s.turn)) return null;
    const state: InitiativeState = { round: s.round, turn: Math.min(Math.max(0, s.turn), Math.max(0, s.order.length - 1)), order: s.order, uses: turnUsesOf(s.uses), hidden: hiddenOf(s.hidden) };
    return Array.isArray(s.lineup) && s.order.length === 0 ? { ...state, lineup: s.lineup.map(cleanEntry) } : state;
}
