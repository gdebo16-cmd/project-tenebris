import { test } from 'node:test';
import assert from 'node:assert/strict';
import { distance, neighbors, hexKey, findPath, hexesWithin, wallsOf, hexesForSpeed, isTerrainKind, checkLookChange, waterShoreEdges, sideAlong, padSteps, UP_SIDE } from '../src/board.ts';

test('distance counts the fewest steps between two hexes', () => {
    assert.equal(distance({q:0,r:0}, {q:2,r:2}), 4)
    assert.equal(distance({q:0,r:0}, {q:2,r:-2}), 2);
    assert.equal(distance({q:1,r:0}, {q:2,r:0}), 1);
    assert.equal(distance({q:0,r:0}, {q:0,r:0}), 0);
});

test('neighbors are the six hexes one step away', () => {
    assert.equal(neighbors({ q: 0, r: 0 }).length, 6);
    assert.deepEqual(neighbors({ q: 2, r: 1 }), [
        { q: 3, r: 1 }, { q: 3, r: 0 }, { q: 2, r: 0 },
        { q: 1, r: 1 }, { q: 1, r: 2 }, { q: 2, r: 2 },
    ]);
});

test('hexKey turns a hex into text', () => {
    assert.equal(hexKey({ q: -1, r: 1 }), '-1,1');
});

test('findPath walks around a wall', () => {
    const walls = new Set(['1,0', '1,-1', '0,1']);
    const path = findPath({ q: 0, r: 0 }, { q: 2, r: 0 }, walls, 10);

    assert.ok(path);                                            // a path was found
    assert.deepEqual(path[0], { q: 0, r: 0 });                  // starts at the start
    assert.deepEqual(path[path.length - 1], { q: 2, r: 0 });    // ends at the goal
    assert.equal(path.length, 6);                               // 5 steps, plus the start
    assert.ok(path.every((h) => !walls.has(hexKey(h))));        // never steps on a wall
});

test('findPath gives up when the start is walled in', () => {
    const walls = new Set(neighbors({ q: 0, r: 0 }).map(hexKey));   // all six ways out blocked
    assert.equal(findPath({ q: 0, r: 0 }, { q: 3, r: 0 }, walls, 10), null);
});

test('findPath stops at the max steps', () => {
    const walls = new Set(['1,0', '1,-1', '0,1']);
    assert.equal(findPath({ q: 0, r: 0 }, { q: 2, r: 0 }, walls, 3), null);
});

test('hexesWithin fills a hexagon: 1, 7, 19 hexes for radius 0, 1, 2', () => {
    assert.equal(hexesWithin({ q: 0, r: 0 }, 0).length, 1);
    assert.equal(hexesWithin({ q: 0, r: 0 }, 1).length, 7);
    assert.equal(hexesWithin({ q: 0, r: 0 }, 2).length, 19);
    assert.ok(hexesWithin({ q: 3, r: -1 }, 2).every((h) => distance({ q: 3, r: -1 }, h) <= 2));
});

test('checkLookChange keeps good changes and refuses bad ones', () => {
    assert.deepEqual(checkLookChange({ mood: 'night', room: true }), { change: { mood: 'night', room: true } });
    assert.deepEqual(checkLookChange({ map: { url: 'https://x.test/map.jpg' } }), { change: { map: { url: 'https://x.test/map.jpg', size: 30 } } });
    assert.ok('error' in checkLookChange({ mood: 'disco' }));
    assert.ok('error' in checkLookChange({ map: { url: 'javascript:alert(1)' } }));
    assert.ok('error' in checkLookChange({ map: { url: 'https://x.test/a.png', size: 500 } }));
    assert.ok('error' in checkLookChange({}));
});

test('wallsOf adds features that block (trees, boulders, pillars) but not the rest', () => {
    const walls = wallsOf({ '1,0': 'block' }, { '2,0': { kind: 'tree' }, '3,0': { kind: 'crate' }, '4,0': { kind: 'light', color: '#ffffff' } });
    assert.deepEqual([...walls].sort(), ['1,0', '2,0']);
});

test('wallsOf keeps only the terrain that blocks movement', () => {
    const walls = wallsOf({ '1,0': 'block', '2,0': 'deep', '3,0': 'rough', '0,1': 'block' });
    assert.deepEqual([...walls].sort(), ['0,1', '1,0']);
});

test('hexesForSpeed: 5 ft per hex, rounded down, never below 0', () => {
    assert.equal(hexesForSpeed(30), 6);
    assert.equal(hexesForSpeed(32), 6);
    assert.equal(hexesForSpeed(0), 0);
    assert.equal(hexesForSpeed(-10), 0);
});

test('isTerrainKind accepts only the paintable kinds', () => {
    assert.ok(isTerrainKind('block'));
    assert.ok(!isTerrainKind('lava'));
    assert.ok(!isTerrainKind(null));
});

test('waterShoreEdges foams only sides that face land', () => {
    const alone = new Set(['0,0']);
    assert.equal(waterShoreEdges({ q: 0, r: 0 }, alone), 63);   // all six sides face land

    const surrounded = new Set(['0,0', ...neighbors({ q: 0, r: 0 }).map(hexKey)]);
    assert.equal(waterShoreEdges({ q: 0, r: 0 }, surrounded), 0);   // no land sides

    // a 1-hex-wide river along +q: the middle hex still has water on two sides
    const river = new Set(['-1,0', '0,0', '1,0']);
    assert.equal(waterShoreEdges({ q: 0, r: 0 }, river), 54);       // bits 0 and 3 (the river) are off; 63-1-8=54
    assert.ok((waterShoreEdges({ q: 0, r: 0 }, river) & 1) === 0);
    assert.ok((waterShoreEdges({ q: 0, r: 0 }, river) & 8) === 0);
});

// ---- the phone remote's pad (step 20 P3) ----

test('sideAlong picks the hex side nearest a direction on the board', () => {
    assert.equal(sideAlong(0, -1), 2);                 // north (away from a camera in the south): { q: 0, r: -1 }
    assert.equal(sideAlong(0, 1), 5);                  // south: { q: 0, r: 1 }
    assert.equal(sideAlong(1, 0.2), 0);                // east, a little south: { q: 1, r: 0 }
    assert.equal(sideAlong(-1, -0.2), 3);              // west, a little north: { q: -1, r: 0 }
});

test('padSteps: the default view has up = north and the arrows go clockwise', () => {
    assert.deepEqual(padSteps(UP_SIDE), [
        { q: 0, r: -1 },     // up
        { q: 1, r: -1 },     // up-right
        { q: 1, r: 0 },      // down-right
        { q: 0, r: 1 },      // down
        { q: -1, r: 1 },     // down-left
        { q: -1, r: 0 },     // up-left
    ]);
});

test('padSteps: up follows the TV when its camera has turned', () => {
    // the camera in the north looking south: up on the pad walks south
    assert.deepEqual(padSteps(sideAlong(0, 1))[0], { q: 0, r: 1 });
    // up and down are always opposite sides
    for (let up = 0; up < 6; up++) {
        const [u, , , d] = padSteps(up);
        assert.deepEqual({ q: u.q + d.q, r: u.r + d.r }, { q: 0, r: 0 });
    }
});
