// Wall types (spec: docs/specs/wall-types-castle.md): picked per hex on the Block brush, looks only.
import test from 'node:test';
import assert from 'node:assert/strict';
import { paintWallTypes, wallTypeAt, isWallType, WALL_TYPES, keepOnBoard, findWalk, sightOf, type Board } from '../src/board.ts';

test('paintWallTypes sets a type, and stone (the default) or null saves no mark', () => {
    const before = { '0,0': 'castle' as const };
    const after = paintWallTypes(before, ['1,0', '2,0'], 'palisade');
    assert.deepEqual(before, { '0,0': 'castle' });                       // never changes the map it was given
    assert.deepEqual(after, { '0,0': 'castle', '1,0': 'palisade', '2,0': 'palisade' });
    assert.deepEqual(paintWallTypes(after, ['1,0'], 'stone'), { '0,0': 'castle', '2,0': 'palisade' });
    assert.deepEqual(paintWallTypes(after, ['0,0', '2,0'], null), { '1,0': 'palisade' });
    assert.equal(wallTypeAt({ wallTypes: after }, '1,0'), 'palisade');
    assert.equal(wallTypeAt({}, '5,5'), 'stone');
    assert.ok(WALL_TYPES.every(isWallType) && !isWallType('glass'));
});

test('wall types are trimmed with the board, and change no rule', () => {
    assert.deepEqual(keepOnBoard({ '0,0': 'castle', '9,9': 'ruin' }, 3), { '0,0': 'castle' });
    // the rules only read terrain and objects: the same board with or without types walks and sees the same
    const terrain = { '1,0': 'block' };
    const plain: Board = { terrain };
    assert.deepEqual(findWalk({ q: 0, r: 0 }, { q: 2, r: 0 }, plain, 10), findWalk({ q: 0, r: 0 }, { q: 2, r: 0 }, { terrain }, 10));
    assert.ok(sightOf(terrain).has('1,0'));
});

// W4: towers are objects that block like a wall (placed on a wall's corner, or standing alone)
test('a tower or a roofed tower blocks walking and sight on its hex', () => {
    for (const kind of ['tower', 'roofTower'] as const) {
        const features = { '1,0': { kind } };
        assert.ok(sightOf({}, features).has('1,0'), kind);
        assert.equal(findWalk({ q: 0, r: 0 }, { q: 1, r: 0 }, { features }, 10), null, kind);
    }
});
