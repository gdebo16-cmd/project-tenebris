// The object editor's rules (O1–O2, spec: docs/specs/object-editor.md).
// Today's real models are one hex each, so these tests use a made-up two-hex piece and a three-hex piece.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { canSee } from '../src/sight.ts';
import {
    addTestModel, objectKeyAt, turnHex, footprintHexes, modelFootprint, featuresCovering, wallsOf, sightOf, stepCost,
    checkFacing, checkFeatureChange, hexKey, type BoardModel, type Feature, type Hex,
} from '../src/board.ts';

const TWO: Hex[] = [{ q: 0, r: 0 }, { q: 1, r: 0 }];
const GATE: BoardModel = { id: 'test_gate', name: 'Test Gate', file: '/models/test_gate.glb', footprint: TWO, blocksMovement: true, blocksSight: true };
const CORNER: BoardModel = { id: 'test_corner', name: 'Test Corner', file: '/models/test_corner.glb', footprint: [{ q: 0, r: 0 }, { q: 1, r: 0 }, { q: 1, r: -1 }], blocksMovement: true, blocksSight: true };
const keys = (hexes: Hex[]) => hexes.map(hexKey);

// run a test with the made-up models in the list, and take them out again afterwards
function withTestModels(run: () => void) {
    const removers = [addTestModel(GATE), addTestModel(CORNER)];
    try { run(); } finally { for (const remove of removers) remove(); }
}

test('turnHex goes once around the six sides, clockwise, and comes back', () => {
    const seen: string[] = [];
    let hex: Hex = { q: 1, r: 0 };
    for (let i = 0; i < 6; i++) { seen.push(hexKey(hex)); hex = turnHex(hex); }
    assert.deepEqual(seen, ['1,0', '0,1', '-1,1', '-1,0', '0,-1', '1,-1']);
    assert.deepEqual(hex, { q: 1, r: 0 });
    assert.deepEqual(turnHex({ q: 0, r: 0 }), { q: 0, r: 0 });   // the middle stays put (and is 0, not -0)
});

test('all six turns of a two-hex footprint', () => {
    const origin = { q: 2, r: 3 };
    const second = [0, 1, 2, 3, 4, 5].map((turn) => hexKey(footprintHexes(origin, TWO, turn)[1]));
    assert.deepEqual(second, ['3,3', '2,4', '1,4', '1,3', '2,2', '3,2']);
    // the first hex is the anchor: it never leaves the origin
    for (let turn = 0; turn < 6; turn++) assert.deepEqual(footprintHexes(origin, TWO, turn)[0], origin);
    // no turn given: exactly what it was before turns existed
    assert.deepEqual(footprintHexes(origin, TWO), [{ q: 2, r: 3 }, { q: 3, r: 3 }]);
});

test('an anchor on the second hex: that hex sits on the origin and the first swings around it', () => {
    const origin = { q: 2, r: 3 };
    assert.deepEqual(keys(footprintHexes(origin, TWO, 0, 1)), ['1,3', '2,3']);
    assert.deepEqual(keys(footprintHexes(origin, TWO, 1, 1)), ['2,2', '2,3']);
    assert.deepEqual(keys(footprintHexes(origin, TWO, 3, 1)), ['3,3', '2,3']);
});

test('modelFootprint reads turn and anchor from the saved object; an old object with neither is unchanged', () => {
    withTestModels(() => {
        const origin = { q: 0, r: 0 };
        assert.deepEqual(keys(modelFootprint(origin, { kind: 'model', model: 'test_gate' })), ['0,0', '1,0']);
        assert.deepEqual(keys(modelFootprint(origin, { kind: 'model', model: 'test_gate', turn: 1 })), ['0,0', '0,1']);
        assert.deepEqual(keys(modelFootprint(origin, { kind: 'model', model: 'test_gate', turn: 1, anchor: 1 })), ['0,-1', '0,0']);
        // a three-hex piece around its last hex
        assert.deepEqual(keys(modelFootprint(origin, { kind: 'model', model: 'test_corner', turn: 2, anchor: 2 })), ['0,-1', '-1,0', '0,0']);
    });
    // a one-hex object covers its own hex whichever way it faces
    for (let turn = 0; turn < 6; turn++) assert.deepEqual(modelFootprint({ q: 4, r: -2 }, { kind: 'boulder', turn }), [{ q: 4, r: -2 }]);
});

test('a turned piece blocks the hexes it now covers, for movement and for sight, and not the ones it left', () => {
    withTestModels(() => {
        const features: Record<string, Feature> = { '0,0': { kind: 'model', model: 'test_gate', turn: 1 } };
        assert.deepEqual([...wallsOf({}, features)].sort(), ['0,0', '0,1']);
        assert.deepEqual([...sightOf({}, features)].sort(), ['0,0', '0,1']);
        assert.equal(stepCost({ features }, '-1,1', '0,1'), null);          // into the turned half: refused
        assert.equal(stepCost({ features }, '2,0', '1,0'), 1);              // where it stood before the turn: open
        assert.equal(featuresCovering(features, '0,1').length, 1);
        assert.equal(featuresCovering(features, '1,0').length, 0);
        assert.equal(canSee({ q: -1, r: 1 }, { q: 1, r: 1 }, sightOf({}, features)), false);   // through 0,1
        assert.equal(canSee({ q: 0, r: -1 }, { q: 2, r: -1 }, sightOf({}, features)), true);
    });
});

test('objectKeyAt finds the object on a hex: its own hex, or any hex its turned footprint covers (O3: Select)', () => {
    withTestModels(() => {
        const features: Record<string, Feature> = { '0,0': { kind: 'model', model: 'test_gate', turn: 1 }, '5,5': { kind: 'tree' } };
        assert.equal(objectKeyAt(features, '0,0'), '0,0');
        assert.equal(objectKeyAt(features, '0,1'), '0,0');      // the gate's second hex, after the turn
        assert.equal(objectKeyAt(features, '1,0'), null);       // where that hex was before the turn
        assert.equal(objectKeyAt(features, '5,5'), '5,5');
        assert.equal(objectKeyAt(features, '3,3'), null);       // empty ground
        // the object standing on the hex itself wins over a neighbour's footprint
        assert.equal(objectKeyAt({ ...features, '0,1': { kind: 'bush' } }, '0,1'), '0,1');
    });
});

// ---- O2: the checks the server runs before it saves ----

test('a turn, a resize and a move each change the object and survive a save and reload', () => {
    withTestModels(() => {
        const start: Record<string, Feature> = { '2,0': { kind: 'model', model: 'test_gate', size: 1 }, '5,5': { kind: 'tree' } };
        const reload = (features: Record<string, Feature>) => JSON.parse(JSON.stringify(features)) as Record<string, Feature>;

        const turned = checkFeatureChange(start, '2,0', { turn: 4 }, 12);
        assert.ok('features' in turned);
        assert.deepEqual(reload(turned.features)['2,0'], { kind: 'model', model: 'test_gate', size: 1, turn: 4 });
        assert.deepEqual(keys(modelFootprint({ q: 2, r: 0 }, reload(turned.features)['2,0'])), ['2,0', '2,-1']);

        const resized = checkFeatureChange(turned.features, '2,0', { size: 1.5 }, 12);
        assert.ok('features' in resized);
        assert.deepEqual(reload(resized.features)['2,0'], { kind: 'model', model: 'test_gate', size: 1.5, turn: 4 });

        const moved = checkFeatureChange(resized.features, '2,0', { moveTo: { q: -3, r: 1 } }, 12);
        assert.ok('features' in moved);
        const after = reload(moved.features);
        assert.equal(after['2,0'], undefined);                                   // gone from here
        assert.deepEqual(after['-3,1'], { kind: 'model', model: 'test_gate', size: 1.5, turn: 4 });   // standing there, facing kept
        assert.deepEqual(after['5,5'], { kind: 'tree' });                        // nothing else touched

        // several at once, and a simple shape can be turned too
        const both = checkFeatureChange(start, '5,5', { turn: 2, size: 0.5, moveTo: { q: 5, r: 6 } }, 12);
        assert.ok('features' in both);
        assert.deepEqual(both.features['5,6'], { kind: 'tree', turn: 2, size: 0.5 });
        // the board handed in is never changed in place
        assert.deepEqual(start, { '2,0': { kind: 'model', model: 'test_gate', size: 1 }, '5,5': { kind: 'tree' } });
    });
});

test('a bad turn, size or anchor is refused with a reason', () => {
    withTestModels(() => {
        const features: Record<string, Feature> = { '0,0': { kind: 'model', model: 'test_gate' }, '1,1': { kind: 'boulder' } };
        for (const turn of [6, -1, 1.5, '2', null]) {
            const answer = checkFeatureChange(features, '0,0', { turn }, 12);
            assert.ok('error' in answer, `turn ${String(turn)}`);
            assert.match(answer.error, /turn must be a whole number from 0 to 5/);
        }
        for (const size of [0.4, 2.1, '1', null]) assert.ok('error' in checkFeatureChange(features, '0,0', { size }, 12), `size ${String(size)}`);
        // an anchor has to be one of the footprint's own hexes
        assert.ok('features' in checkFeatureChange(features, '0,0', { anchor: 1 }, 12));
        assert.ok('error' in checkFeatureChange(features, '0,0', { anchor: 2 }, 12));
        assert.ok('error' in checkFeatureChange(features, '1,1', { anchor: 1 }, 12));       // a one-hex boulder has only hex 0
        assert.ok('error' in checkFeatureChange(features, '0,0', { anchor: 0.5 }, 12));
        // nothing there, nothing asked
        assert.deepEqual(checkFeatureChange(features, '9,9', { turn: 1 }, 12), { error: 'Nothing is placed on that hex' });
        assert.deepEqual(checkFeatureChange(features, 'banana', { turn: 1 }, 12), { error: 'Nothing is placed on that hex' });
        assert.deepEqual(checkFeatureChange(features, '0,0', {}, 12), { error: 'Nothing to change' });
        assert.deepEqual(checkFeatureChange(features, '0,0', { color: '#ffffff' }, 12), { error: 'Nothing to change' });
    });
});

test('a change that would put any part of the footprint off the board is refused', () => {
    withTestModels(() => {
        // on the east edge of a radius-12 board, facing inward (turn 3): 12,0 and 11,0
        const features: Record<string, Feature> = { '12,0': { kind: 'model', model: 'test_gate', turn: 3 }, '0,0': { kind: 'boulder' } };
        assert.ok('features' in checkFeatureChange(features, '12,0', { size: 2 }, 12));
        const outward = checkFeatureChange(features, '12,0', { turn: 0 }, 12);         // would cover 13,0
        assert.deepEqual(outward, { error: 'That would put part of it off the board' });
        assert.ok('error' in checkFeatureChange(features, '12,0', { anchor: 1 }, 12)); // would cover 13,0 the other way
        assert.ok('error' in checkFeatureChange(features, '0,0', { moveTo: { q: 13, r: 0 } }, 12));
        assert.ok('error' in checkFeatureChange(features, '12,0', { moveTo: { q: -12, r: 0 } }, 12));   // its second hex: -13,0
        assert.ok('features' in checkFeatureChange(features, '12,0', { moveTo: { q: -12, r: 0 }, turn: 0 }, 12));   // turned to fit
        // a bigger board has room
        assert.ok('features' in checkFeatureChange(features, '12,0', { turn: 0 }, 14));
        // a move needs a real hex, and an empty one
        assert.ok('error' in checkFeatureChange(features, '0,0', { moveTo: { q: 1.5, r: 0 } }, 12));
        assert.ok('error' in checkFeatureChange(features, '0,0', { moveTo: null }, 12));
        assert.deepEqual(checkFeatureChange(features, '0,0', { moveTo: { q: 12, r: 0 } }, 12), { error: 'Something is already placed on that hex' });
        assert.ok('features' in checkFeatureChange(features, '0,0', { moveTo: { q: 0, r: 0 }, turn: 1 }, 12));   // "moving" to its own hex is fine
    });
});

test('an object that blocks movement cannot be moved or turned onto a token; one that does not block can', () => {
    withTestModels(() => {
        const features: Record<string, Feature> = { '0,0': { kind: 'model', model: 'test_gate' }, '3,3': { kind: 'bush' }, '4,4': { kind: 'boulder' } };
        const tokens = new Set(['0,1', '6,0']);
        const refused = { error: 'A token is standing there: move it first' };
        assert.deepEqual(checkFeatureChange(features, '4,4', { moveTo: { q: 6, r: 0 } }, 12, tokens), refused);
        assert.deepEqual(checkFeatureChange(features, '0,0', { turn: 1 }, 12, tokens), refused);              // its second hex would swing onto 0,1
        assert.deepEqual(checkFeatureChange(features, '0,0', { moveTo: { q: 5, r: 0 } }, 12, tokens), refused); // second hex on 6,0
        assert.ok('features' in checkFeatureChange(features, '0,0', { turn: 2 }, 12, tokens));
        assert.ok('features' in checkFeatureChange(features, '3,3', { moveTo: { q: 6, r: 0 } }, 12, tokens));   // a bush shares the hex
        // a resize covers the same hexes, so it is never refused for a token already there
        assert.ok('features' in checkFeatureChange({ '6,0': { kind: 'boulder' } }, '6,0', { size: 2 }, 12, tokens));
    });
});

test('checkFacing answers only what was asked, for a new object too', () => {
    withTestModels(() => {
        assert.deepEqual(checkFacing({ kind: 'tree' }, {}), {});
        assert.deepEqual(checkFacing({ kind: 'tree' }, { turn: 5 }), { turn: 5 });
        assert.deepEqual(checkFacing({ kind: 'model', model: 'test_corner' }, { turn: 0, anchor: 2 }), { turn: 0, anchor: 2 });
        assert.ok('error' in checkFacing({ kind: 'model', model: 'test_corner' }, { anchor: 3 }));
    });
});
