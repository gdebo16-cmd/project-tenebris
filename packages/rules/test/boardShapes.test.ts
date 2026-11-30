// Board shapes (B1, spec: docs/specs/board-shapes.md): hexagon, rectangle and square outlines.
import test from 'node:test';
import assert from 'node:assert/strict';
import { type BoardOutline, type Board, type Feature, onBoard, onRectBoard, boardHexes, boardOf, isRectSize, squareCols, hexesWithin, findWalk, keepOnBoard, hexesOutside, checkFeatureChange, checkLookChange, MAX_BOARD_HEXES } from '../src/board.ts';
import { visibleFrom } from '../src/sight.ts';

const on = (q: number, r: number, board: BoardOutline) => onBoard({ q, r }, board);

test('a hexagon board is the same board it always was', () => {
    const hex: BoardOutline = { shape: 'hex', radius: 10 };
    for (const h of hexesWithin({ q: 0, r: 0 }, 12)) assert.equal(onBoard(h, hex), onBoard(h, 10), `hex ${h.q},${h.r}`);
    assert.equal(boardHexes(hex).length, 331);
});

test('a board with no shape, or a shape or size that is not allowed, is the hexagon of its radius', () => {
    assert.deepEqual(boardOf({}), { shape: 'hex', radius: 12 });
    assert.deepEqual(boardOf(null), { shape: 'hex', radius: 12 });
    assert.deepEqual(boardOf({ radius: 18 }), { shape: 'hex', radius: 18 });
    assert.deepEqual(boardOf({ radius: 18, shape: 'hex', cols: 20, rows: 10 }), { shape: 'hex', radius: 18 });
    assert.deepEqual(boardOf({ radius: 18, shape: 'rect', cols: 5, rows: 10 }), { shape: 'hex', radius: 18 });      // 5 columns: too narrow
    assert.deepEqual(boardOf({ radius: 18, shape: 'rect', cols: 20 }), { shape: 'hex', radius: 18 });               // no rows
    assert.deepEqual(boardOf({ shape: 'triangle' as never, cols: 20, rows: 10 }), { shape: 'hex', radius: 12 });
});

test('a rect board keeps its own columns and rows', () => {
    assert.deepEqual(boardOf({ shape: 'rect', cols: 20, rows: 10, radius: 18 }), { shape: 'rect', cols: 20, rows: 10 });
});

test('a square is square in feet: it saves its rows and gets more columns than rows', () => {
    assert.equal(squareCols(20), 23);                       // 20 rows = 100 ft; 23 columns × 4.33 ft = 99.6 ft
    assert.deepEqual(boardOf({ shape: 'square', rows: 20 }), { shape: 'square', cols: 23, rows: 20 });
    assert.deepEqual(boardOf({ shape: 'square', rows: 20, cols: 7 }), { shape: 'square', cols: 23, rows: 20 });     // a saved cols is ignored
    assert.deepEqual(boardOf({ shape: 'square', rows: 60 }), { shape: 'hex', radius: 12 });                         // 69 columns: too wide
});

test('rect sizes: each side 6 to 60, and never more hexes than the biggest hexagon', () => {
    assert.equal(MAX_BOARD_HEXES, 2791);
    assert.equal(isRectSize(6, 6), true);
    assert.equal(isRectSize(5, 6), false);
    assert.equal(isRectSize(61, 6), false);
    assert.equal(isRectSize(20.5, 10), false);
    assert.equal(isRectSize('20', 10), false);
    assert.equal(isRectSize(60, 46), true);                 // 2,760 hexes
    assert.equal(isRectSize(60, 47), false);                // 2,820: more than the biggest hexagon
});

test('a rect of 5 columns and 3 rows: the columns are q -2..2, and each column holds 3 hexes', () => {
    const rect: BoardOutline = { shape: 'rect', cols: 5, rows: 3 };
    assert.equal(on(0, 0, rect), true);
    // the middle column (q = 0) holds r -1..1
    assert.equal(on(0, -1, rect), true);
    assert.equal(on(0, 1, rect), true);
    assert.equal(on(0, -2, rect), false);
    assert.equal(on(0, 2, rect), false);
    // the last column on each side is on the board, the one past it is not
    assert.equal(on(2, 0, rect), true);
    assert.equal(on(3, -1, rect), false);
    assert.equal(on(-2, 0, rect), true);
    assert.equal(on(-3, 1, rect), false);
    // the columns do not slide off diagonally: q = 2 holds r -2..0, and q = -2 holds r 0..2
    assert.equal(on(2, -2, rect), true);
    assert.equal(on(2, 1, rect), false);
    assert.equal(on(2, -3, rect), false);
    assert.equal(on(-2, 2, rect), true);
    assert.equal(on(-2, -1, rect), false);
    assert.equal(on(-2, 3, rect), false);
    // odd columns sit half a hex lower than their even neighbours: q = 1 holds r -1..1, q = -1 holds r 0..2
    assert.equal(on(1, 1, rect), true);
    assert.equal(on(1, 2, rect), false);
    assert.equal(on(-1, 2, rect), true);
    assert.equal(on(-1, -1, rect), false);
});

test('an even number of columns or rows puts the extra one on the low side (4 columns: q -2..1)', () => {
    assert.equal(onRectBoard({ q: -2, r: 1 }, 4, 2), true);
    assert.equal(onRectBoard({ q: 1, r: 0 }, 4, 2), true);
    assert.equal(onRectBoard({ q: 2, r: -1 }, 4, 2), false);
    assert.equal(onRectBoard({ q: 0, r: -1 }, 4, 2), true);     // 2 rows: places -1 and 0
    assert.equal(onRectBoard({ q: 0, r: 1 }, 4, 2), false);
});

test('a rect board holds exactly cols × rows hexes', () => {
    assert.equal(boardHexes({ shape: 'rect', cols: 5, rows: 3 }).length, 15);
    assert.equal(boardHexes({ shape: 'rect', cols: 8, rows: 6 }).length, 48);
    assert.equal(boardHexes({ shape: 'square', cols: 23, rows: 20 }).length, 460);
});

// ---- the other rules follow the outline ----
const ROOM: BoardOutline = { shape: 'rect', cols: 6, rows: 6 };     // columns q -3..2, six hexes in each

test('a walk stops at a rectangle\'s edge', () => {
    const open: Board = {};
    assert.ok(findWalk({ q: 0, r: 0 }, { q: 2, r: -1 }, open, 10, { radius: ROOM }));              // the last column: fine
    assert.equal(findWalk({ q: 0, r: 0 }, { q: 3, r: -1 }, open, 10, { radius: ROOM }), null);     // one column past it
    assert.ok(findWalk({ q: 0, r: 0 }, { q: 3, r: -1 }, open, 10, { radius: 12 }));                // a hexagon board reaches it
    // and no walk leaves the board on the way: every step is on it
    const walk = findWalk({ q: -3, r: -1 }, { q: 2, r: 1 }, open, 20, { radius: ROOM });
    assert.ok(walk);
    for (const h of walk.path) assert.equal(onBoard(h, ROOM), true, `step ${h.q},${h.r}`);
});

test('sight stops at a rectangle\'s edge', () => {
    const seen = visibleFrom([{ q: 0, r: 0 }], new Set(), 10, ROOM);
    assert.equal(seen.size, 36);                            // the whole open room, and nothing past its edge
    assert.equal(seen.has('2,-1'), true);
    assert.equal(seen.has('3,-1'), false);
    assert.equal(visibleFrom([{ q: 0, r: 0 }], new Set(), 10).has('3,-1'), true);      // no board given: as before
});

test('keepOnBoard trims to a rectangle', () => {
    const map = { '0,0': 'a', '2,-1': 'b', '3,-1': 'c', '0,3': 'd' };
    assert.deepEqual(keepOnBoard(map, ROOM), { '0,0': 'a', '2,-1': 'b' });
});

test('an object cannot be moved off a rectangle', () => {
    const features: Record<string, Feature> = { '0,0': { kind: 'boulder' } };
    const off = checkFeatureChange(features, '0,0', { moveTo: { q: 3, r: -1 } }, ROOM);
    assert.deepEqual(off, { error: 'That would put part of it off the board' });
    const moved = checkFeatureChange(features, '0,0', { moveTo: { q: 2, r: -1 } }, ROOM);
    assert.ok('features' in moved && moved.features['2,-1']);
});

test('the look change accepts a shape with its size, and refuses the rest', () => {
    assert.deepEqual(checkLookChange({ shape: 'hex' }), { change: { shape: 'hex' } });
    assert.deepEqual(checkLookChange({ shape: 'rect', cols: 20, rows: 10 }), { change: { shape: 'rect', cols: 20, rows: 10 } });
    assert.deepEqual(checkLookChange({ shape: 'square', rows: 20 }), { change: { shape: 'square', rows: 20 } });
    assert.ok('error' in checkLookChange({ shape: 'circle' }));
    assert.ok('error' in checkLookChange({ cols: 20, rows: 10 }));              // a size with no shape
    assert.ok('error' in checkLookChange({ shape: 'rect', cols: 20 }));         // a rectangle with no rows
    assert.ok('error' in checkLookChange({ shape: 'rect', cols: 60, rows: 47 }));
    assert.ok('error' in checkLookChange({ shape: 'square', rows: 60 }));
    assert.ok('error' in checkLookChange({ shape: 'square' }));
});

test('hexesOutside counts the hexes of work a new board would remove, each hex once', () => {
    const terrain = { '0,0': 'rough', '3,-1': 'rough', '9,0': 'deep' };
    const features = { '3,-1': { kind: 'boulder' }, '2,-1': { kind: 'bush' }, '0,5': { kind: 'tree' } };
    assert.equal(hexesOutside([terrain, features], ROOM), 3);          // 3,-1 (counted once), 9,0 and 0,5
    assert.equal(hexesOutside([terrain, features, null, undefined], 12), 0);
    assert.equal(hexesOutside([], ROOM), 0);
});
