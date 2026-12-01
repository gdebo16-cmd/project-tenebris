// Where a token stands in its turn, as the card and the path preview show it (turn economy E3). The server decides
// for real (turnKeeper.js, chargeOf); this works it out the same way from the turn order everyone has, so the screen
// can say "15 of 30 ft left" and draw the path red past that before anything is sent.
import { combatantKey, useOf, movementLeftFt, FRESH_TURN, type TurnUse } from '@tenebris/rules/turns'
import { type Token, type Turns } from './tableQueries.ts'

export type TurnBudget = {
    fight: boolean;          // a turn order is running
    theirTurn: boolean;      // it's this token's turn
    counted: boolean;        // what it does now is counted against its turn (its own turn, in a fight)
    use: TurnUse;            // what it has used this turn
    speedFt: number | null;  // null: not known yet (its sheet is loading)
    leftFt: number | null;   // movement left this turn; null when it isn't counted
};

// The token's key in the turn order: a character's, or a stat block's (a monster's or a summon's)
export const tokenKey = (t: Token): string | null =>
    t.characterId != null ? combatantKey('character', t.characterId) : t.monsterId != null ? combatantKey('monster', t.monsterId) : null;

export function turnBudgetOf(token: Token, turns: Turns | null, speedFt: number | null): TurnBudget {
    const fight = !!turns && turns.order.length > 0;
    const key = tokenKey(token);
    const now = fight ? turns!.order[turns!.turn] : null;
    const theirTurn = !!now && key === combatantKey(now.kind, now.id);
    const counted = fight && theirTurn && key != null;
    const use = counted ? useOf(turns!.uses, key!) : FRESH_TURN;
    return { fight, theirTurn, counted, use, speedFt, leftFt: counted && speedFt != null ? movementLeftFt(use, speedFt) : null };
}
