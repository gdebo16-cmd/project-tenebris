import { test } from 'node:test';
import assert from 'node:assert/strict';
import { isSurface, isCoreSurface, isLibraryPaint, paintById, LIBRARY_PAINTS, DEFAULT_SURFACE } from '../src/board.ts';

test('the core surfaces are valid, and a removed Poly Haven library paint is not', () => {
    // the extra Poly Haven library paints were removed on 2026-11-29; the library can be refilled later
    assert.equal(isCoreSurface('grass'), true);
    assert.equal(isSurface('grass'), true);
    assert.equal(isCoreSurface('forest_floor'), false);
    assert.equal(isLibraryPaint('forest_floor'), LIBRARY_PAINTS.some((p) => p.id === 'forest_floor'));
    assert.equal(isSurface('not-a-paint'), false);
    assert.equal(paintById('not-a-paint'), undefined);
    assert.equal(DEFAULT_SURFACE, 'grass');
});
