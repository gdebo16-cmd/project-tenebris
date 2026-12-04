import { test } from 'node:test';
import assert from 'node:assert/strict';
import { rollInitiative, nextTurn, currentKey, checkInitiativeRequest, initiativeOf, openLineup, lineupRoll, lineupToggle, startFight, noFight, joinFight, joiningRoll, type Combatant, type InitiativeState } from '../src/initiative.ts';
import { fixedDice } from './helpers.ts';

const party: Combatant[] = [
    { kind: 'character', id: 1, name: 'Ash', bonus: 3 },
    { kind: 'monster', id: 7, name: 'Ash Hound', bonus: 6 },
    { kind: 'character', id: 2, name: 'Bram', bonus: 1 },
];

test('rollInitiative sorts by roll, then bonus, then characters first', () => {
    // Ash 10+3 = 13, Hound 7+6 = 13, Bram 15+1 = 16
    const s = rollInitiative(party, fixedDice(10, 7, 15));
    assert.equal(s.round, 1);
    assert.equal(s.turn, 0);
    assert.deepEqual(s.order.map((e) => [e.name, e.roll]), [['Bram', 16], ['Ash Hound', 13], ['Ash', 13]]);
});

test('ties on roll and bonus: characters before monsters', () => {
    const s = rollInitiative([{ kind: 'monster', id: 7, name: 'A', bonus: 2 }, { kind: 'character', id: 1, name: 'Z', bonus: 2 }], fixedDice(10, 10));
    assert.deepEqual(s.order.map((e) => e.name), ['Z', 'A']);
});

test('nextTurn wraps to a new round', () => {
    let s = rollInitiative(party, fixedDice(10, 7, 15));
    s = nextTurn(s); s = nextTurn(s);
    assert.deepEqual([s.round, s.turn], [1, 2]);
    s = nextTurn(s);
    assert.deepEqual([s.round, s.turn], [2, 0]);
    assert.deepEqual(nextTurn({ round: 1, turn: 0, order: [], uses: {}, hidden: {} }), { round: 1, turn: 0, order: [], uses: {}, hidden: {} });
});

test('checkInitiativeRequest and initiativeOf', () => {
    assert.deepEqual(checkInitiativeRequest({ op: 'next' }), { op: 'next' });
    assert.ok('error' in checkInitiativeRequest({ op: 'skip' }));
    assert.equal(initiativeOf(null), null);
    assert.equal(initiativeOf({ order: 'x' }), null);
    assert.deepEqual(initiativeOf({ round: 2, turn: 9, order: [{ name: 'a' }] }), { round: 2, turn: 0, order: [{ name: 'a' }], uses: {}, hidden: {} });
    // a stored record is cleaned on the way in
    assert.deepEqual(initiativeOf({ round: 1, turn: 0, order: [], uses: { 'character:1': { movedFt: -5, action: 'yes' } } })!.uses,
        { 'character:1': { movedFt: 0, dashes: 0, action: false, bonus: false, reaction: false } });
});

test('the turn moving on resets only the creature whose turn starts (E2)', () => {
    let s = rollInitiative(party, fixedDice(10, 7, 15));            // Bram, Ash Hound, Ash
    assert.equal(currentKey(s), 'character:2');
    const used = { movedFt: 30, dashes: 1, action: true, bonus: true, reaction: true };
    s = { ...s, uses: { 'character:2': used, 'monster:7': used } };
    s = nextTurn(s);                                                 // the Hound's turn
    assert.equal(currentKey(s), 'monster:7');
    assert.deepEqual(s.uses['monster:7'], { movedFt: 0, dashes: 0, action: false, bonus: false, reaction: false });
    assert.deepEqual(s.uses['character:2'], used);                   // Bram's reaction stays spent until his own turn
    assert.equal(currentKey({ round: 1, turn: 0, order: [], uses: {}, hidden: {} }), null);
});

test('Initiate combat: monsters roll at once, players wait for their sheet; the first roll counts (BA3)', () => {
    const s = openLineup(party, fixedDice(9));                       // only the Hound rolls: 9 + 6
    assert.deepEqual(s.order, []);                                    // no fight yet
    assert.deepEqual(s.lineup!.map((e) => [e.name, e.roll, e.out]), [['Ash', null, false], ['Ash Hound', 15, false], ['Bram', null, false]]);
    const rolled = lineupRoll(s, 'character:1', 18)!;
    assert.equal(rolled.lineup![0].roll, 18);
    assert.equal(lineupRoll(rolled, 'character:1', 3), null);         // already rolled
    assert.equal(lineupRoll(rolled, 'character:99', 3), null);        // not in it
    assert.deepEqual(checkInitiativeRequest({ op: 'out', key: 'monster:7' }), { op: 'out', key: 'monster:7' });
    assert.ok('error' in checkInitiativeRequest({ op: 'out' }));
});

test('the x takes a creature out (and back in); Start rolls for anyone still waiting and orders the rest (BA3)', () => {
    let s: InitiativeState = openLineup(party, fixedDice(9));
    s = lineupRoll(s, 'character:1', 18)!;
    s = lineupToggle(s, 'monster:7')!;
    assert.equal(s.lineup![1].out, true);
    assert.equal(lineupToggle(s, 'monster:99'), null);
    const fight = startFight(s, fixedDice(4)) as InitiativeState;    // Bram hadn't rolled: 4 + 1
    assert.deepEqual(fight.order.map((e) => [e.name, e.roll]), [['Ash', 18], ['Bram', 5]]);
    assert.equal(fight.round, 1);
    assert.equal(fight.lineup, undefined);
    s = lineupToggle(lineupToggle(s, 'character:1')!, 'character:2')!;   // Ash and Bram out too
    assert.ok('error' in startFight(s, fixedDice()));
});

test('a stored lineup is cleaned, and kept only while the fight has not started (BA3)', () => {
    const raw = { round: 0, turn: 0, order: [], lineup: [{ kind: 'monster', id: '7', name: 'Hound', bonus: 6, roll: 'x', out: 'yes' }] };
    assert.deepEqual(initiativeOf(raw)!.lineup, [{ kind: 'monster', id: 7, name: 'Hound', bonus: 6, roll: null, out: false }]);
    const started = { round: 1, turn: 0, order: [{ kind: 'monster', id: 7, name: 'Hound', bonus: 6, roll: 9 }], lineup: [] };
    assert.equal(initiativeOf(started)!.lineup, undefined);
});

test('between fights: hiding is kept, through the lineup and into the fight (BA4)', () => {
    const between = noFight({ 5: 14 });
    assert.deepEqual(between.order, []);
    assert.deepEqual(initiativeOf(between)!.hidden, { 5: 14 });
    const lineup = openLineup(party, fixedDice(9), between.hidden);
    const fight = startFight(lineup, fixedDice(4, 4)) as InitiativeState;
    assert.deepEqual(fight.hidden, { 5: 14 });
});

// ---- Add to fight (Gabriel, 2026-12-03) ----
const fight = (): InitiativeState => ({
    round: 1, turn: 1, uses: {}, hidden: {},
    order: [
        { kind: 'character', id: 1, name: 'Pip', bonus: 2, roll: 18 },
        { kind: 'monster', id: 5, name: 'Bandit', bonus: 1, roll: 12 },
        { kind: 'monster', id: 6, name: 'Wolf', bonus: 2, roll: 6 },
    ],
});

test('joinFight: a monster with a roll slots in by it, and whoever has the turn keeps it', () => {
    const joined = joinFight(fight(), { kind: 'monster', id: 7, name: 'Ogre', bonus: 0 }, 15);
    if ('error' in joined) throw new Error(joined.error);
    assert.deepEqual(joined.order.map((e) => e.name), ['Pip', 'Ogre', 'Bandit', 'Wolf']);
    assert.equal(currentKey(joined), 'monster:5');      // still the Bandit's turn
});

test('joinFight: a character without a roll waits, then slots in when it rolls', () => {
    const waiting = joinFight(fight(), { kind: 'character', id: 2, name: 'Mira', bonus: 3 }, null);
    if ('error' in waiting) throw new Error(waiting.error);
    assert.equal(waiting.order.length, 3);
    assert.deepEqual(waiting.joining?.map((e) => e.name), ['Mira']);
    // it survives being saved and read back (initiativeOf)
    const read = initiativeOf(JSON.parse(JSON.stringify(waiting)))!;
    assert.deepEqual(read.joining?.map((e) => e.name), ['Mira']);
    const rolled = joiningRoll(read, 'character:2', 20)!;
    assert.deepEqual(rolled.order.map((e) => e.name), ['Mira', 'Pip', 'Bandit', 'Wolf']);
    assert.equal(rolled.joining, undefined);
    assert.equal(currentKey(rolled), 'monster:5');
    assert.equal(joiningRoll(rolled, 'character:2', 5), null);     // not waiting any more
});

test('joinFight refuses no fight, and someone already in it or joining', () => {
    const none: InitiativeState = { round: 1, turn: 0, order: [], uses: {}, hidden: {} };
    assert.ok('error' in joinFight(none, { kind: 'monster', id: 7, name: 'Ogre', bonus: 0 }, 10));
    assert.ok('error' in joinFight(fight(), { kind: 'monster', id: 5, name: 'Bandit', bonus: 1 }, 10));
    const waiting = joinFight(fight(), { kind: 'character', id: 2, name: 'Mira', bonus: 3 }, null) as InitiativeState;
    assert.ok('error' in joinFight(waiting, { kind: 'character', id: 2, name: 'Mira', bonus: 3 }, null));
    assert.deepEqual(checkInitiativeRequest({ op: 'join', key: 'monster:7' }), { op: 'join', key: 'monster:7' });
    assert.ok('error' in checkInitiativeRequest({ op: 'join' }));
});
