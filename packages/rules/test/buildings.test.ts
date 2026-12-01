// Buildings (spec: docs/specs/real-terrain-t10.md, "Rework: buildings as objects")
import test from 'node:test';
import assert from 'node:assert/strict';
import { BUILDINGS, buildingById, buildingCells, footprintOnBoard, hexKey, findWalk, type Board } from '../src/board.ts';

const near = (a: { q: number; r: number }, b: { q: number; r: number }) => Math.max(Math.abs(a.q - b.q), Math.abs(a.r - b.r), Math.abs(a.q + a.r - b.q - b.r)) === 1;

test('each shape: one door in its wall ring, leading inside, and walls all round the floor', () => {
    for (const shape of BUILDINGS) {
        const cells = buildingCells(shape);
        const floor = cells.filter((c) => c.part === 'floor').map((c) => c.hex);
        const doors = cells.filter((c) => c.part === 'door').map((c) => c.hex);
        const walls = new Set(cells.filter((c) => c.part === 'wall').map((c) => hexKey(c.hex)));
        assert.equal(doors.length, 1, `${shape.id}: one door`);
        assert.ok(floor.some((h) => near(h, doors[0])), `${shape.id}: the door opens into the building`);
        assert.ok(!walls.has(hexKey(doors[0])), `${shape.id}: no wall on the door`);
        assert.deepEqual(cells[0].hex, { q: 0, r: 0 }, `${shape.id}: it stands on its middle`);
    }
    const wallCount = (id: string) => buildingCells(buildingById(id)!).filter((c) => c.part === 'wall').length;
    assert.equal(wallCount('hut'), 5);        // 6 around, one is the door
    assert.equal(wallCount('house'), 11);     // 12 around, one is the door
});

test('a building is refused where part of it would be off the board', () => {
    assert.equal(footprintOnBoard({ q: 6, r: 0 }, { kind: 'building', building: 'house' }, 6), false);
    assert.equal(footprintOnBoard({ q: 0, r: 0 }, { kind: 'building', building: 'house' }, 6), true);
});

test('a building object: a token walks in only through the door', () => {
    const board: Board = { features: { '0,0': { kind: 'building', building: 'house' } } };
    const walk = findWalk({ q: 4, r: -2 }, { q: 0, r: 0 }, board, 20);
    assert.ok(walk);
    assert.ok(walk.path.some((h) => hexKey(h) === '2,-1'), 'the way in goes through the door');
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
