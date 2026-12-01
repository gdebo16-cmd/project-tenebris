// T10.5 ready-made buildings (spec: docs/specs/real-terrain-t10.md)
import test from 'node:test';
import assert from 'node:assert/strict';
import { BUILDINGS, buildingById, stampBuilding, checkBuilding, hexKey, findWalk, type Board } from '../src/board.ts';

const keys = (hexes: { q: number; r: number }[]) => hexes.map(hexKey).sort();

test('each building: its door is in its wall line, and the walls close the roof in', () => {
    for (const shape of BUILDINGS) {
        const stamp = stampBuilding(shape, { q: 0, r: 0 });
        const doorKey = hexKey(stamp.door);
        const roof = new Set(keys(stamp.roof));
        assert.ok(!roof.has(doorKey), `${shape.id}: the door is not under the roof`);
        assert.ok(!keys(stamp.walls).includes(doorKey), `${shape.id}: no wall on the door`);
        // the door touches the roof, so it leads inside
        const touches = stamp.roof.some((h) => Math.max(Math.abs(h.q - stamp.door.q), Math.abs(h.r - stamp.door.r), Math.abs(h.q + h.r - stamp.door.q - stamp.door.r)) === 1);
        assert.ok(touches, `${shape.id}: the door opens into the building`);
    }
    assert.equal(stampBuilding(buildingById('hut')!, { q: 0, r: 0 }).walls.length, 5);       // 6 around, one is the door
    assert.equal(stampBuilding(buildingById('house')!, { q: 0, r: 0 }).walls.length, 11);    // 12 around, one is the door
});

test('a building turns and moves with its middle on the clicked hex', () => {
    const hut = buildingById('hut')!;
    assert.deepEqual(stampBuilding(hut, { q: 3, r: -1 }).roof, [{ q: 3, r: -1 }]);
    assert.deepEqual(stampBuilding(hut, { q: 0, r: 0 }, 1).door, { q: 0, r: 1 });              // one step round from 1,0
    assert.deepEqual(keys(stampBuilding(hut, { q: 0, r: 0 }, 6).walls), keys(stampBuilding(hut, { q: 0, r: 0 }, 0).walls));
});

test('placing is refused off the board, on a token, or for a shape that does not exist', () => {
    assert.ok('error' in checkBuilding('castle', { q: 0, r: 0 }, 0, 6, new Set()));
    assert.ok('error' in checkBuilding('house', { q: 6, r: 0 }, 0, 6, new Set()));            // its walls go past the edge
    assert.ok('error' in checkBuilding('hut', { q: 0, r: 0 }, 0, 6, new Set(['0,-1'])));      // a token where a wall goes
    assert.ok(!('error' in checkBuilding('hut', { q: 0, r: 0 }, 0, 6, new Set(['0,0', '1,0']))));   // inside and in the door is fine
    assert.ok('error' in checkBuilding('hut', { q: 0, r: 0 }, 7, 6, new Set()));
});

test('a placed house: a token walks in only through the door', () => {
    const stamp = stampBuilding(buildingById('house')!, { q: 0, r: 0 });
    const terrain: Record<string, string> = {};
    for (const hex of stamp.walls) terrain[hexKey(hex)] = 'block';
    const board: Board = { terrain, features: { [hexKey(stamp.door)]: { kind: 'door' } } };
    const walk = findWalk({ q: 4, r: -2 }, { q: 0, r: 0 }, board, 20);
    assert.ok(walk);
    assert.ok(walk.path.some((h) => hexKey(h) === hexKey(stamp.door)), 'the way in goes through the door');
});
