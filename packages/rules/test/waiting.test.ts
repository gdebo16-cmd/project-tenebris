import { test } from 'node:test';
import assert from 'node:assert/strict';
import { waitingOf, cleanGroupName, addWaiting, dropWaiting, groupOf, revealGroup, MAX_GROUP_NAME } from '../src/board/waiting.ts';

test('an old board has no waiting groups', () => {
    assert.deepEqual(waitingOf(null), {});
    assert.deepEqual(waitingOf({}), {});
    assert.deepEqual(waitingOf({ waiting: { Ambush: [3] } }), { Ambush: [3] });
});

test('a group name is trimmed and cut to length', () => {
    assert.equal(cleanGroupName('  Ambush '), 'Ambush');
    assert.equal(cleanGroupName('   '), '');
    assert.equal(cleanGroupName(7), '');
    assert.equal(cleanGroupName('x'.repeat(99)).length, MAX_GROUP_NAME);
});

test('a token waits in one group at a time', () => {
    let w = addWaiting({}, 'Ambush', 1);
    w = addWaiting(w, 'Ambush', 2);
    assert.deepEqual(w, { Ambush: [1, 2] });
    w = addWaiting(w, 'Boss room', 2);
    assert.deepEqual(w, { Ambush: [1], 'Boss room': [2] });
    assert.equal(groupOf(w, 2), 'Boss room');
    assert.equal(groupOf(w, 9), null);
});

test('a deleted token leaves its group, and an empty group is gone', () => {
    const w = dropWaiting({ Ambush: [1], 'Boss room': [2, 3] }, [1, 3]);
    assert.deepEqual(w, { 'Boss room': [2] });
});

test('revealing a group brings out its tokens and drops it', () => {
    const { waiting, revealed } = revealGroup({ Ambush: [1, 2], 'Boss room': [3] }, 'Ambush');
    assert.deepEqual(revealed, [1, 2]);
    assert.deepEqual(waiting, { 'Boss room': [3] });
    assert.deepEqual(revealGroup(waiting, 'Nope').revealed, []);
});
