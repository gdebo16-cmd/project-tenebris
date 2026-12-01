// T9 gates (spec: docs/specs/real-terrain-t9.md): an open gate in a wall lets tokens walk through and sight pass.
import test from 'node:test';
import assert from 'node:assert/strict';
import { findWalk, wallsOf, sightOf, stepCost, WALL_OPENINGS, type Board } from '../src/board.ts';
import { canSee } from '../src/sight.ts';

// a wall down column q = 1 from r = -3 to r = 3, with a gate at 1,0 instead of a wall
const terrain: Record<string, string> = {};
for (let r = -3; r <= 3; r++) if (r !== 0) terrain[`1,${r}`] = 'block';
const features = { '1,0': { kind: 'gate' as const } };
const board: Board = { terrain, features };

test('a gate is walked through at plain cost, and a wall beside it still blocks', () => {
    assert.equal(stepCost(board, '0,0', '1,0'), 1);
    assert.equal(stepCost(board, '0,1', '1,1'), null);
    const walk = findWalk({ q: 0, r: 0 }, { q: 2, r: 0 }, board, 2);
    assert.ok(walk);
    assert.deepEqual(walk.path.map((h) => `${h.q},${h.r}`), ['0,0', '1,0', '2,0']);
});

test('sight passes through a gate, and not through the wall beside it', () => {
    const blockers = sightOf(terrain, features);
    assert.equal(blockers.has('1,0'), false);
    assert.equal(wallsOf(terrain, features).has('1,0'), false);
    assert.equal(canSee({ q: 0, r: 0 }, { q: 2, r: 0 }, blockers), true);
    assert.equal(canSee({ q: 0, r: 2 }, { q: 2, r: 2 }, blockers), false);
});

// T10 doors (spec: docs/specs/real-terrain-t10.md): a house door, standing open, is the same as a gate for the rules
test('a door in a wall is walked and seen through like a gate', () => {
    const doorFeatures = { '1,0': { kind: 'door' as const } };
    const doorBoard: Board = { terrain, features: doorFeatures };
    assert.equal(stepCost(doorBoard, '0,0', '1,0'), 1);
    assert.equal(stepCost(doorBoard, '0,1', '1,1'), null);
    assert.equal(canSee({ q: 0, r: 0 }, { q: 2, r: 0 }, sightOf(terrain, doorFeatures)), true);
    assert.deepEqual([...WALL_OPENINGS], ['gate', 'door']);
});
