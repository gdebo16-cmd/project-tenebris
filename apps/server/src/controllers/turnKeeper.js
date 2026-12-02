// Turn economy E2 (spec: docs/specs/turn-economy.md): where a token stands in the fight, and whether what it does now
// is counted against its turn. Moving (sceneController), acting (tableActController) and Dash all ask here, so the
// three follow one rule. The spending itself is in @tenebris/rules/turns; the record is saved with the turn order.
import { initiativeOf, currentKey } from '@tenebris/rules/initiative';
import { combatantKey, mayActNow } from '@tenebris/rules/turns';

// The token's key in the turn order ("character:12", "monster:3"), or null for an old summon (no stat block).
// A summon with a stat block (E2c) is a campaign monster, so it is in the order as "monster:<id>".
export function keyOfToken(token) {
    if (token.kind === 'character' && token.character_id) return combatantKey('character', token.character_id);
    if (token.campaign_monster_id) return combatantKey('monster', token.campaign_monster_id);
    return null;
}

// Where this token stands, from the saved turn order (raw):
//   state     : the turn order (null when no fight is running)
//   fight     : a turn order is running
//   key       : the token's own key, or null (a summon)
//   theirTurn : it is this token's turn. An old summon (no stat block) has no turn of its own: it goes on its
//               owner's character's turn, so sceneTokens (the scene's tokens) is needed to find that character.
export function turnOfToken(raw, token, sceneTokens = []) {
    const state = initiativeOf(raw);
    const fight = !!state && state.order.length > 0;
    const key = keyOfToken(token);
    const now = fight ? currentKey(state) : null;
    let theirTurn = key != null && key === now;
    if (!theirTurn && token.kind === 'summon' && key == null && now) {
        theirTurn = sceneTokens.some((t) => keyOfToken(t) === now && t.kind === 'character' && t.owner_id === token.owner_id);
    }
    return { state, fight, key, theirTurn };
}

// Does what this person does with this token now count against its turn?
//   'refuse' : not allowed now (send "It isn't your turn")
//   'spend'  : allowed, and paid for out of the token's record: a move must fit in the movement left, an act needs its
//              action / bonus action / reaction unspent. Dash only works here.
//   'free'   : allowed, and nothing is counted. A player's move is still held to one speed per move (as before E2);
//              the DM's to nothing at all.
// isDm: the person is the DM. fight / theirTurn / key: from turnOfToken.
// The DM is never refused. On a creature's own turn the DM's moves and acts count too (a monster has a real budget
// and can Dash); off its turn they don't (fixing a token's place mustn't eat its next turn). A summon has no record
// (key null), so it is never counted.
export function chargeOf({ isDm, fight, theirTurn, key }) {
    if ('error' in mayActNow({ fight, theirTurn, dm: isDm })) return 'refuse';
    return fight && theirTurn && key ? 'spend' : 'free';
}

// Mad (A2b-5): while the wheel's choice stands (madTarget in the turn record) and the action isn't used yet, the
// action is kept for that attack: Dash, Dodge, Help and the condition buttons that use the action are refused.
// The refusal, or null.
export function madHeld(use, name) {
    return use?.madTarget != null && !use.action ? `${name} is Mad: its action this turn is the attack the wheel chose` : null;
}
