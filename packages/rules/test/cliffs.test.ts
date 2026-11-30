// T8 cliffs (spec: docs/specs/real-terrain-t8.md): marked per hex, looks only.
import test from 'node:test';
import assert from 'node:assert/strict';
import { paintCliffs, keepOnBoard, stepCost, findWalk, type Board } from '../src/board.ts';

test('paintCliffs marks and unmarks hexes, and never changes the map it was given', () => {
    const before = { '0,0': 1 as const };
    const marked = paintCliffs(before, ['1,0', '2,0'], true);
    assert.deepEqual(marked, { '0,0': 1, '1,0': 1, '2,0': 1 });
    assert.deepEqual(before, { '0,0': 1 });
    assert.deepEqual(paintCliffs(marked, ['1,0', '9,9'], false), { '0,0': 1, '2,0': 1 });
    assert.deepEqual(paintCliffs(undefined, ['3,3'], true), { '3,3': 1 });
});

test('cliffs are trimmed with the board like heights', () => {
    assert.deepEqual(keepOnBoard({ '0,0': 1, '11,0': 1 }, 10), { '0,0': 1 });
});

test('cliffs change no rule: the same step costs and the same walk with or without them', () => {
    const heights = { '1,0': 2, '2,0': 2 };
    const plain: Board = { heights };
    const withCliffs = { heights, cliffs: { '1,0': 1, '2,0': 1 } } as Board;
    assert.deepEqual(stepCost(withCliffs, '0,0', '1,0'), stepCost(plain, '0,0', '1,0'));
    assert.deepEqual(stepCost(withCliffs, '1,0', '2,0'), stepCost(plain, '1,0', '2,0'));
    assert.deepEqual(findWalk({ q: 0, r: 0 }, { q: 3, r: 0 }, withCliffs, 10), findWalk({ q: 0, r: 0 }, { q: 3, r: 0 }, plain, 10));
});
