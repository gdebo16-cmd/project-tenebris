import { test } from 'node:test';
import assert from 'node:assert/strict';
import { canSee } from '../src/sight.ts';
import {
    BOARD_MODELS, pictureOf, footprintHexes, modelById, modelFootprint, modelOf, wallsOf, sightOf, stepCost, findWalk,
    type Board, type Feature,
} from '../src/board.ts';

test('the model library has a boulder with a one-hex footprint that blocks movement and sight', () => {
    const boulder = modelById('eclipse_boulder');
    assert.ok(boulder);
    assert.equal(boulder.file, '/models/eclipse_boulder/eclipse_boulder.glb');
    assert.deepEqual([...boulder.footprint], [{ q: 0, r: 0 }]);
    assert.equal(boulder.blocksMovement, true);
    assert.equal(boulder.blocksSight, true);
    assert.equal(modelOf({ kind: 'boulder' })?.id, 'eclipse_boulder');
    assert.ok(BOARD_MODELS.some((m) => m.id === 'eclipse_boulder'));
});

test('footprintHexes shifts a footprint to the origin hex', () => {
    assert.deepEqual(footprintHexes({ q: 2, r: 3 }, [{ q: 0, r: 0 }, { q: 1, r: 0 }]), [{ q: 2, r: 3 }, { q: 3, r: 3 }]);
    assert.deepEqual(modelFootprint({ q: 1, r: 0 }, { kind: 'boulder' }), [{ q: 1, r: 0 }]);
});

test('a boulder model placed on a hex blocks the move into it and sight through it', () => {
    const features: Record<string, Feature> = { '1,0': { kind: 'boulder' } };
    const board: Board = { features };
    assert.equal(stepCost(board, '0,0', '1,0'), null);
    assert.ok(wallsOf({}, features).has('1,0'));
    assert.ok(sightOf({}, features).has('1,0'));
    assert.equal(canSee({ q: 0, r: 0 }, { q: 2, r: 0 }, sightOf({}, features)), false);
    assert.equal(canSee({ q: 0, r: 0 }, { q: 1, r: 0 }, sightOf({}, features)), true);
    const walk = findWalk({ q: 0, r: 0 }, { q: 2, r: 0 }, board, 6);
    assert.ok(walk);
    assert.ok(!walk.path.some((h) => h.q === 1 && h.r === 0));
});

test('the rules use a model footprint, not just the origin hex', () => {
    const origin = { q: 0, r: 0 };
    const wide = footprintHexes(origin, [{ q: 0, r: 0 }, { q: 1, r: 0 }]);
    assert.deepEqual(wide.map((h) => `${h.q},${h.r}`), ['0,0', '1,0']);
    // a one-hex boulder still only occupies its own hex
    assert.ok(!wallsOf({}, { '0,0': { kind: 'boulder' } }).has('1,0'));
});

test('a removed or unknown library model is skipped and does not block or throw', () => {
    assert.equal(modelById('treasure_chest'), undefined);
    assert.equal(modelOf({ kind: 'model', model: 'Lantern_01' }), undefined);
    const features: Record<string, Feature> = { '1,0': { kind: 'model', model: 'treasure_chest' } };
    assert.equal(stepCost({ features }, '0,0', '1,0'), 1);
    assert.equal(wallsOf({}, features).has('1,0'), false);
});

test('a model placed as kind model uses its flags and footprint, and a removed Poly Haven model is skipped', () => {
    const pine = modelById('eclipse_pine');
    assert.ok(pine);
    assert.equal(pine.blocksMovement, true);
    assert.equal(modelOf({ kind: 'model', model: 'eclipse_pine' })?.id, 'eclipse_pine');
    const blocked = wallsOf({}, { '0,0': { kind: 'model', model: 'eclipse_pine' } });
    assert.ok(blocked.has('0,0'));

    // old boards may still name a Poly Haven model that was removed on 2026-11-29
    assert.equal(modelById('fir_tree_01'), undefined);
    const features: Record<string, Feature> = { '1,0': { kind: 'model', model: 'fir_tree_01' } };
    assert.equal(stepCost({ features }, '0,0', '1,0'), 1);
    assert.equal(wallsOf({}, features).has('1,0'), false);
});

test('the board style picks the picture: hex shapes on Tiles, models on Natural, and the rules do not change', () => {
    // a plain tree: simple shape on Tiles, the Eclipse pine on Natural
    assert.equal(pictureOf({ kind: 'tree' }, 'tiles').shape, 'tree');
    assert.equal(pictureOf({ kind: 'tree' }, 'natural').model?.id, 'eclipse_pine');
    // a placed Eclipse pine: its hex partner on Tiles, itself on Natural
    assert.equal(pictureOf({ kind: 'model', model: 'eclipse_pine' }, 'tiles').shape, 'tree');
    assert.equal(pictureOf({ kind: 'model', model: 'eclipse_pine' }, 'natural').model?.id, 'eclipse_pine');
    assert.equal(pictureOf({ kind: 'model', model: 'eclipse_boulder' }, 'tiles').shape, 'boulder');
    // no hex partner: the wall keeps its model on both boards
    assert.equal(pictureOf({ kind: 'model', model: 'eclipse_wall_straight' }, 'tiles').model?.id, 'eclipse_wall_straight');
    assert.equal(pictureOf({ kind: 'model', model: 'eclipse_wall_straight' }, 'natural').model?.id, 'eclipse_wall_straight');
    // no model: a crate is a simple shape on both
    assert.equal(pictureOf({ kind: 'crate' }, 'natural').shape, 'crate');
    // every partner blocks the same way as the model it stands in for (the rules never look at the style)
    for (const model of BOARD_MODELS) {
        if (!model.kind) continue;
        const asShape: Record<string, Feature> = { '1,0': { kind: model.kind } as Feature };
        const asModel: Record<string, Feature> = { '1,0': { kind: 'model', model: model.id } };
        assert.equal(wallsOf({}, asShape).has('1,0'), wallsOf({}, asModel).has('1,0'), model.id + ' walls');
        assert.equal(sightOf({}, asShape).has('1,0'), sightOf({}, asModel).has('1,0'), model.id + ' sight');
    }
});
