// The object editor (O1–O2, spec: docs/specs/object-editor.md): the checks for turning, sizing, re-anchoring and
// moving an object the DM has placed. Pure functions: the server calls them before it saves, and the browser can
// call the same ones to preview. Each answers { error } with a reason, or the checked result.
import { type Hex, type BoardOutline, hexKey, hexFromKey, onBoard } from './hex.ts';
import { type Feature, featureBlocksMovement } from './terrain.ts';
import { TURNS, footprintOf, modelFootprint, buildingParts } from './models.ts';

export const MIN_FEATURE_SIZE = 0.5;
export const MAX_FEATURE_SIZE = 2;

// What a DM may set on a placed object. moveTo: the hex it should stand on instead.
export type FeatureChange = { turn?: number; size?: number; anchor?: number; moveTo?: Hex };

// Check the turn and anchor asked for on a feature (a new one, or a change). Answers only the ones that were given.
export function checkFacing(feature: Feature, asked: { turn?: unknown; anchor?: unknown }): { error: string } | { turn?: number; anchor?: number } {
    const out: { turn?: number; anchor?: number } = {};
    if (asked.turn !== undefined) {
        if (!Number.isInteger(asked.turn) || (asked.turn as number) < 0 || (asked.turn as number) >= TURNS) return { error: `turn must be a whole number from 0 to ${TURNS - 1}` };
        out.turn = asked.turn as number;
    }
    if (asked.anchor !== undefined) {
        const count = footprintOf(feature).length;
        if (!Number.isInteger(asked.anchor) || (asked.anchor as number) < 0 || (asked.anchor as number) >= count) {
            return { error: count === 1 ? 'anchor must be 0: this object covers one hex' : `anchor must be a whole number from 0 to ${count - 1}` };
        }
        out.anchor = asked.anchor as number;
    }
    return out;
}

// Does everything this object covers lie on this board? (its outline from boardOf, or a plain hexagon radius)
export function footprintOnBoard(origin: Hex, feature: Feature, board: BoardOutline | number): boolean {
    return modelFootprint(origin, feature).every((hex) => onBoard(hex, board));
}

// Would this object stand on a token? Only an object that blocks movement can't share a hex with one
// (Gabriel, 2026-11-29); a bush or a light can. tokenKeys: the hexKeys the board's tokens stand on.
export function coversToken(origin: Hex, feature: Feature, tokenKeys: ReadonlySet<string>): boolean {
    if (tokenKeys.size === 0) return false;
    // a building: only its walls (a token may stand in its door or inside it)
    if (feature.kind === 'building') return buildingParts(origin, feature).some((p) => p.part === 'wall' && tokenKeys.has(hexKey(p.hex)));
    if (!featureBlocksMovement(feature)) return false;
    return modelFootprint(origin, feature).some((hex) => tokenKeys.has(hexKey(hex)));
}
export const ON_A_TOKEN = "A token is standing there: move it first";

// Check a change to the object on hex `key`, and answer the board's features with the change made.
// Nothing is changed in place: on { error } the caller still has the features exactly as they were.
// A move is "gone from here, standing there" in the one answer, so it can be saved in one go.
export function checkFeatureChange(
    features: Record<string, Feature>, key: string, body: unknown, board: BoardOutline | number, tokenKeys: ReadonlySet<string> = new Set(),
): { error: string } | { features: Record<string, Feature> } {
    const feature = features[key];
    if (!hexFromKey(key) || !feature) return { error: 'Nothing is placed on that hex' };
    const b = (body ?? {}) as Record<string, unknown>;
    if (!['turn', 'size', 'anchor', 'moveTo'].some((name) => name in b)) return { error: 'Nothing to change' };

    const next: Feature = { ...feature };
    const facing = checkFacing(feature, { turn: b.turn, anchor: b.anchor });
    if ('error' in facing) return facing;
    if (facing.turn !== undefined) next.turn = facing.turn;
    if (facing.anchor !== undefined) next.anchor = facing.anchor;

    if ('size' in b) {
        const size = b.size;
        if (typeof size !== 'number' || !(size >= MIN_FEATURE_SIZE && size <= MAX_FEATURE_SIZE)) return { error: `size must be from ${MIN_FEATURE_SIZE} to ${MAX_FEATURE_SIZE}` };
        next.size = size;
    }

    let toKey = key;
    if ('moveTo' in b) {
        const to = b.moveTo as Partial<Hex> | null;
        if (!Number.isInteger(to?.q) || !Number.isInteger(to?.r)) return { error: 'moveTo must be a hex (q and r, whole numbers)' };
        toKey = hexKey(to as Hex);
        if (toKey !== key && features[toKey]) return { error: 'Something is already placed on that hex' };
    }

    const origin = hexFromKey(toKey) as Hex;
    if (!footprintOnBoard(origin, next, board)) return { error: "That would put part of it off the board" };
    // a change of shape or place may not land on a token (a resize alone covers the same hexes as before)
    const reshaped = ['turn', 'anchor', 'moveTo'].some((name) => name in b);
    if (reshaped && coversToken(origin, next, tokenKeys)) return { error: ON_A_TOKEN };

    const out = { ...features };
    delete out[key];
    out[toKey] = next;
    return { features: out };
}
