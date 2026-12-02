// What each creature has used of its turn (spec: docs/specs/turn-economy.md, step E1). Pure functions: the server
// keeps one record per creature in the fight, next to the turn order (initiative.ts), and asks these before it lets a
// move or an act through.
//   movement : feet moved this turn, out of its speed; each Dash adds another full speed
//   action, bonus action : one of each per turn
//   reaction : one per round; it comes back at the start of the creature's own turn
// All four reset when the creature's turn starts. Who may act now: a player only on their creature's turn (or freely
// when no fight is running); the DM always.
import { FEET_PER_HEX } from './board/movement.ts';

export type TurnUse = {
    movedFt: number; dashes: number; action: boolean; bonus: boolean; reaction: boolean;
    // Marks that last until this creature's next turn starts (actions A3). Left out when not set.
    dodging?: true;                  // took the Dodge: attacks against it have disadvantage, its Precision saves advantage
    disengaged?: true;               // took the Disengage (A5): its movement provokes no opportunity attacks this turn
    helping?: number;                // took the Help against this token: the next attack on it by someone else has advantage
    bleedSaved?: true;               // made its bleeding save this turn (A2b-2)
    deathRolled?: true;              // made its death roll this turn (A2b-3)
    madTarget?: number;              // Mad (A2b-5): the token the wheel landed on; its attacks this turn must be on it
};
export type TurnUses = Record<string, TurnUse>;                 // by combatant key ("character:12", "monster:3")
export type ActCost = 'action' | 'bonus' | 'reaction';

export const FRESH_TURN: TurnUse = Object.freeze({ movedFt: 0, dashes: 0, action: false, bonus: false, reaction: false });
export const combatantKey = (kind: 'character' | 'monster', id: number) => `${kind}:${id}`;

// This creature's record (a fresh one if it hasn't done anything yet)
export const useOf = (uses: TurnUses | null | undefined, key: string): TurnUse => uses?.[key] ?? FRESH_TURN;

// How far it can still move this turn, in feet
export function movementLeftFt(use: TurnUse, speedFt: number): number {
    return Math.max(0, speedFt * (1 + use.dashes) - use.movedFt);
}

// A move that costs `costHexes` of movement (the walk's cost: rough, climbing and water already counted in)
export function spendMove(use: TurnUse, costHexes: number, speedFt: number): { error: string } | TurnUse {
    const feet = costHexes * FEET_PER_HEX;
    const left = movementLeftFt(use, speedFt);
    if (feet > left) return { error: `Not enough movement left: that costs ${feet} ft, ${left} ft left this turn` };
    return { ...use, movedFt: use.movedFt + feet };
}

// An attack, a spell or anything else that takes the action, the bonus action or the reaction
export function spendAct(use: TurnUse, cost: ActCost): { error: string } | TurnUse {
    const name = cost === 'action' ? 'action' : cost === 'bonus' ? 'bonus action' : 'reaction';
    if (use[cost]) return { error: `The ${name} is already used this ${cost === 'reaction' ? 'round' : 'turn'}` };
    return { ...use, [cost]: true };
}

// Dash: uses the action, and adds another full speed of movement this turn
export function dash(use: TurnUse): { error: string } | TurnUse {
    const spent = spendAct(use, 'action');
    if ('error' in spent) return spent;
    return { ...spent, dashes: use.dashes + 1 };
}

// Dodge (actions A3): uses the action; until its next turn, attacks against it have disadvantage
export function dodge(use: TurnUse): { error: string } | TurnUse {
    const spent = spendAct(use, 'action');
    if ('error' in spent) return spent;
    return { ...spent, dodging: true };
}

// Disengage (actions A5): uses the action; its movement provokes no opportunity attacks for the rest of this turn
export function disengage(use: TurnUse): { error: string } | TurnUse {
    const spent = spendAct(use, 'action');
    if ('error' in spent) return spent;
    return { ...spent, disengaged: true };
}

// Help (actions A3): uses the action, against one foe next to the helper (checked by the caller); until the helper's
// next turn, the next attack on that foe by someone else has advantage
export function help(use: TurnUse, foeTokenId: number): { error: string } | TurnUse {
    const spent = spendAct(use, 'action');
    if ('error' in spent) return spent;
    return { ...spent, helping: foeTokenId };
}

// Use an Object (actions A7): uses the action (spendAct). The person may say what in a few words ("drinks a potion");
// nothing else happens by itself: a potion's healing is still done on the sheet. Answers the words tidied ('' for none).
export const OBJECT_WORDS_MAX = 60;
export function objectWordsOf(body: unknown): { error: string } | { what: string } {
    const raw = ((body ?? {}) as Record<string, unknown>).what;
    if (raw == null) return { what: '' };
    if (typeof raw !== 'string') return { error: 'what must be words' };
    const what = raw.trim().replace(/\s+/g, ' ');
    if (what.length > OBJECT_WORDS_MAX) return { error: `Say what it uses in ${OBJECT_WORDS_MAX} letters or fewer` };
    return { what };
}

// The creature's turn starts: everything it used comes back
export function startTurn(uses: TurnUses | null | undefined, key: string): TurnUses {
    return { ...(uses ?? {}), [key]: { ...FRESH_TURN } };
}

// May this person move or act with this creature now?
//   fight: a turn order is running; theirTurn: it's this creature's turn; dm: the person is the DM
export function mayActNow({ fight, theirTurn, dm }: { fight: boolean; theirTurn: boolean; dm: boolean }): { error: string } | { ok: true } {
    if (dm || !fight || theirTurn) return { ok: true };
    return { error: "It isn't your turn" };
}

// A saved record from the database, or a clean one (never trust a stored blob's shape)
export function turnUsesOf(raw: unknown): TurnUses {
    const out: TurnUses = {};
    if (!raw || typeof raw !== 'object') return out;
    for (const [key, v] of Object.entries(raw as Record<string, unknown>)) {
        const u = (v ?? {}) as Record<string, unknown>;
        const num = (x: unknown) => (Number.isFinite(x) && (x as number) >= 0 ? (x as number) : 0);
        out[key] = { movedFt: num(u.movedFt), dashes: Math.floor(num(u.dashes)), action: u.action === true, bonus: u.bonus === true, reaction: u.reaction === true };
        if (u.dodging === true) out[key].dodging = true;
        if (u.disengaged === true) out[key].disengaged = true;
        if (Number.isInteger(u.helping)) out[key].helping = u.helping as number;
        if (u.bleedSaved === true) out[key].bleedSaved = true;
        if (u.deathRolled === true) out[key].deathRolled = true;
        if (Number.isInteger(u.madTarget)) out[key].madTarget = u.madTarget as number;
    }
    return out;
}
