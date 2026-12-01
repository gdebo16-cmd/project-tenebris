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

// ---- buildings as ONE object (rework R1): a rule per hex, and the object editor moves, turns and deletes it ----
import { buildingParts, objectKeyAt, wallsOf, sightOf, stepCost, checkFeatureChange, coversToken, type Feature } from '../src/board.ts';
import { canSee } from '../src/sight.ts';

const house: Feature = { kind: 'building', building: 'house', size: 1 };
const partsAt = (origin: { q: number; r: number }, f: Feature) => new Map(buildingParts(origin, f).map((p) => [hexKey(p.hex), p.part]));

test('a building object covers its whole shape: 7 floor, a door and 11 walls, standing on its middle', () => {
    const parts = buildingParts({ q: 0, r: 0 }, house);
    assert.equal(parts.length, 19);
    assert.deepEqual(parts[0], { hex: { q: 0, r: 0 }, part: 'floor' });
    assert.equal(parts.filter((p) => p.part === 'floor').length, 7);
    assert.equal(parts.filter((p) => p.part === 'door').length, 1);
    assert.equal(parts.filter((p) => p.part === 'wall').length, 11);
});

test('its walls block walking and sight; its door and inside do not', () => {
    const board: Board = { features: { '0,0': house } };
    const parts = partsAt({ q: 0, r: 0 }, house);
    const wall = [...parts].find(([, p]) => p === 'wall')![0];
    const blockers = wallsOf({}, board.features!);
    assert.ok(blockers.has(wall));
    assert.ok(!blockers.has('0,0') && !blockers.has('2,-1'));                   // the middle and the door
    assert.equal(stepCost(board, '3,-2', '2,-1'), 1);                           // into the doorway
    assert.equal(stepCost(board, '2,-1', '1,-1'), 1);                           // and on inside
    const walk = findWalk({ q: 4, r: -2 }, { q: 0, r: 0 }, board, 20);
    assert.ok(walk && walk.path.some((h) => hexKey(h) === '2,-1'), 'the way in is the door');
    assert.equal(canSee({ q: 3, r: -1 }, { q: 1, r: -1 }, sightOf({}, board.features!)), true);   // through the door
    assert.equal(canSee({ q: -3, r: 0 }, { q: 0, r: 0 }, sightOf({}, board.features!)), false);   // through a wall
});

test('one object: any of its hexes picks it, and taking it away takes the whole building', () => {
    const features: Record<string, Feature> = { '0,0': house, '5,5': { kind: 'tree' } };
    const wall = [...partsAt({ q: 0, r: 0 }, house)].find(([, p]) => p === 'wall')![0];
    assert.equal(objectKeyAt(features, wall), '0,0');
    assert.equal(objectKeyAt(features, '2,-1'), '0,0');                         // the door
    const { '0,0': _gone, ...rest } = features;
    assert.equal(wallsOf({}, rest).has(wall), false);
});

test('the object editor moves and turns a building as one; its walls may not land on a token, its inside may', () => {
    const features: Record<string, Feature> = { '0,0': house };
    const moved = checkFeatureChange(features, '0,0', { moveTo: { q: 3, r: 0 } }, 12);
    assert.ok(!('error' in moved));
    assert.ok('features' in moved && moved.features['3,0']?.kind === 'building' && !moved.features['0,0']);
    const turned = checkFeatureChange(features, '0,0', { turn: 1 }, 12);
    assert.ok('features' in turned);
    const door = buildingParts({ q: 0, r: 0 }, turned.features['0,0']).find((p) => p.part === 'door')!.hex;
    assert.notDeepEqual(door, { q: 2, r: -1 });                                  // the door went round with it
    assert.equal(coversToken({ q: 0, r: 0 }, house, new Set(['0,0', '2,-1'])), false);   // inside and in the door: fine
    const wall = [...partsAt({ q: 0, r: 0 }, house)].find(([, p]) => p === 'wall')![0];
    assert.equal(coversToken({ q: 0, r: 0 }, house, new Set([wall])), true);
    assert.ok('error' in checkFeatureChange(features, '0,0', { moveTo: { q: 11, r: 0 } }, 12));   // part off the board
});
