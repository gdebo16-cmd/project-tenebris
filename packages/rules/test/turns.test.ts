// What a creature has used of its turn (spec: docs/specs/turn-economy.md, E1)
import test from 'node:test';
import assert from 'node:assert/strict';
import { FRESH_TURN, combatantKey, useOf, movementLeftFt, spendMove, spendAct, dash, dodge, disengage, help, objectWordsOf, OBJECT_WORDS_MAX, startTurn, mayActNow, turnUsesOf, type TurnUse } from '../src/turns.ts';

const ok = (r: { error: string } | TurnUse): TurnUse => { if ('error' in r) throw new Error(r.error); return r; };

test('movement: each move spends from the speed, and a move past what is left is refused', () => {
    let use = { ...FRESH_TURN };
    assert.equal(movementLeftFt(use, 30), 30);
    use = ok(spendMove(use, 3, 30));                     // 3 hexes = 15 ft
    assert.equal(movementLeftFt(use, 30), 15);
    use = ok(spendMove(use, 3, 30));
    assert.equal(movementLeftFt(use, 30), 0);
    const refused = spendMove(use, 1, 30);
    assert.ok('error' in refused && refused.error.includes('0 ft left'));
});

test('a walk over rough ground costs its full cost (the walk already counts it)', () => {
    const r = spendMove({ ...FRESH_TURN }, 7, 30);       // 7 hexes of cost = 35 ft, more than 30
    assert.ok('error' in r);
});

test('Dash uses the action and adds another speed; a second Dash in the turn is refused', () => {
    let use = ok(spendMove({ ...FRESH_TURN }, 6, 30));   // all 30 ft used
    use = ok(dash(use));
    assert.equal(use.action, true);
    assert.equal(movementLeftFt(use, 30), 30);
    assert.ok('error' in dash(use));                     // the action is gone
    assert.ok('error' in spendAct(use, 'action'));        // and no attack after Dashing
    assert.ok(!('error' in spendAct(use, 'bonus')));      // the bonus action is still there
});

test('action, bonus action and reaction: one each, then refused', () => {
    let use = { ...FRESH_TURN };
    for (const cost of ['action', 'bonus', 'reaction'] as const) {
        use = ok(spendAct(use, cost));
        const again = spendAct(use, cost);
        assert.ok('error' in again, cost);
    }
    assert.match((spendAct(use, 'reaction') as { error: string }).error, /round/);
});

test('the turn starting brings everything back, for that creature only', () => {
    const a = combatantKey('character', 12), b = combatantKey('monster', 3);
    const uses = { [a]: ok(dash({ ...FRESH_TURN })), [b]: ok(spendAct({ ...FRESH_TURN }, 'reaction')) };
    const after = startTurn(uses, a);
    assert.deepEqual(useOf(after, a), FRESH_TURN);
    assert.equal(useOf(after, b).reaction, true);       // the monster's reaction stays used until its own turn
    assert.deepEqual(useOf({}, 'character:99'), FRESH_TURN);
});

test('who may act now: a player on their turn or out of a fight; the DM always', () => {
    assert.ok('ok' in mayActNow({ fight: false, theirTurn: false, dm: false }));
    assert.ok('ok' in mayActNow({ fight: true, theirTurn: true, dm: false }));
    assert.ok('error' in mayActNow({ fight: true, theirTurn: false, dm: false }));
    assert.ok('ok' in mayActNow({ fight: true, theirTurn: false, dm: true }));
});

test('a stored record is cleaned up: bad numbers become 0, anything but true is false', () => {
    const clean = turnUsesOf({ 'character:1': { movedFt: -5, dashes: 1.7, action: 'yes', bonus: true }, junk: null });
    assert.deepEqual(clean['character:1'], { movedFt: 0, dashes: 1, action: false, bonus: true, reaction: false });
    assert.deepEqual(clean.junk, FRESH_TURN);
    assert.deepEqual(turnUsesOf('nonsense'), {});
});

test('Dodge and Help use the action and leave a mark until the next turn (actions A3)', () => {
    const dodged = dodge({ ...FRESH_TURN });
    assert.ok(!('error' in dodged));
    assert.deepEqual(dodged, { ...FRESH_TURN, action: true, dodging: true });
    assert.ok('error' in dodge(dodged as TurnUse));                        // the action is gone
    const helped = help({ ...FRESH_TURN }, 7);
    assert.deepEqual(helped, { ...FRESH_TURN, action: true, helping: 7 });
    assert.deepEqual(useOf(startTurn({ a: dodged as TurnUse }, 'a'), 'a'), FRESH_TURN);   // its next turn clears it
    const kept = turnUsesOf({ a: { ...FRESH_TURN, dodging: true, helping: 4 }, b: { dodging: 'yes', helping: 1.5 } });
    assert.equal(kept.a.dodging, true);
    assert.equal(kept.a.helping, 4);
    assert.deepEqual(kept.b, FRESH_TURN);
});

test('Disengage uses the action and marks the turn; the next turn clears it (actions A5)', () => {
    const out = disengage({ ...FRESH_TURN, movedFt: 10 });
    assert.deepEqual(out, { ...FRESH_TURN, movedFt: 10, action: true, disengaged: true });
    assert.ok('error' in disengage(out as TurnUse));                       // the action is gone
    assert.ok('error' in disengage(dodge({ ...FRESH_TURN }) as TurnUse));  // ... or used for something else
    assert.deepEqual(useOf(startTurn({ a: out as TurnUse }, 'a'), 'a'), FRESH_TURN);
    assert.equal(turnUsesOf({ a: out, b: { disengaged: 1 } }).a.disengaged, true);
    assert.equal(turnUsesOf({ b: { disengaged: 1 } }).b.disengaged, undefined);
});

test('Use an Object: the words are optional, tidied, and kept short (actions A7)', () => {
    assert.deepEqual(objectWordsOf({}), { what: '' });
    assert.deepEqual(objectWordsOf(null), { what: '' });
    assert.deepEqual(objectWordsOf({ what: '  drinks   a potion ' }), { what: 'drinks a potion' });
    assert.ok('error' in objectWordsOf({ what: 5 }));
    assert.ok('error' in objectWordsOf({ what: 'x'.repeat(OBJECT_WORDS_MAX + 1) }));
    assert.deepEqual(objectWordsOf({ what: 'x'.repeat(OBJECT_WORDS_MAX) }), { what: 'x'.repeat(OBJECT_WORDS_MAX) });
});
