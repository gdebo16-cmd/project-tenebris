// T10 roofs (spec: docs/specs/real-terrain-t10.md): marked per hex like cliffs, looks only.
import test from 'node:test';
import assert from 'node:assert/strict';
import { paintRoofs, keepOnBoard, findWalk, type Board } from '../src/board.ts';

test('paintRoofs marks and unmarks hexes, and never changes the map it was given', () => {
    const before = { '0,0': 1 as const };
    const marked = paintRoofs(before, ['1,0', '2,0'], true);
    assert.deepEqual(before, { '0,0': 1 });
    assert.deepEqual(marked, { '0,0': 1, '1,0': 1, '2,0': 1 });
    assert.deepEqual(paintRoofs(marked, ['1,0'], false), { '0,0': 1, '2,0': 1 });
});

test('roofs are trimmed with the board', () => {
    assert.deepEqual(keepOnBoard({ '0,0': 1, '9,9': 1 }, 3), { '0,0': 1 });
});

// (sight has no way to read roofs at all: sightOf takes only the terrain and the objects)
test('roofs change no rule: the same walk with or without them', () => {
    const terrain = { '1,0': 'block' };
    const plain: Board = { terrain };
    const roofed = { terrain, roofs: { '0,0': 1, '2,0': 1 } } as Board;
    assert.deepEqual(findWalk({ q: 0, r: 0 }, { q: 2, r: 0 }, roofed, 10), findWalk({ q: 0, r: 0 }, { q: 2, r: 0 }, plain, 10));
});
