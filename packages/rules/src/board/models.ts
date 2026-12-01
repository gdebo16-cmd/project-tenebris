import { type Hex, hexKey, hexFromKey } from './hex.ts';
import { buildingById, buildingCells, type BuildingPart } from './buildings.ts';
import { LIBRARY_MODELS } from './modelsLibrary.ts';
import { OWN_MODELS } from './modelsOwn.ts';
import { type BoardStyle } from './scene.ts';

// T7: a model is only a picture. The footprint (which hexes it covers) is what the server uses
// for movement and sight. Today's simple-shape trees and boulders already work this way; a
// library entry swaps in a real .glb and can cover more than one hex later (T10).
export type BoardModel = {
    id: string;
    name: string;
    file: string;
    lightFile?: string;
    footprint: readonly Hex[];
    blocksMovement: boolean;
    blocksSight: boolean;
    kind?: string;
    category?: string;
};

export const BOARD_MODELS: readonly BoardModel[] = [...LIBRARY_MODELS, ...OWN_MODELS];

const BY_ID = new Map(BOARD_MODELS.map((m) => [m.id, m]));
const BY_KIND = new Map(BOARD_MODELS.filter((m) => m.kind).map((m) => [m.kind, m]));

// turn and anchor (object editor, O1): see footprintHexes below
export type Modeled = { kind: string; model?: string; building?: string; turn?: number; anchor?: number };

// Tests only: put a made-up model in the list (today's real models are one hex each). Answers a function that takes it out again.
export function addTestModel(model: BoardModel): () => void {
    BY_ID.set(model.id, model);
    return () => { BY_ID.delete(model.id); };
}

export function modelById(id: string): BoardModel | undefined {
    return BY_ID.get(id);
}

export function modelOf(feature: Modeled): BoardModel | undefined {
    if (feature.model) return BY_ID.get(feature.model);
    return feature.kind ? BY_KIND.get(feature.kind) : undefined;
}

// Which picture a feature draws. This is only about looks: movement and sight never depend on the board's style.
//   Natural board: the real model when there is one, otherwise the simple hex shape.
//   Tiles board:   the simple hex shape. A placed model draws as its hex partner (the model's `kind`);
//                  a model with no partner keeps its model, so nothing disappears.
export type FeaturePicture = { model: BoardModel; shape?: undefined } | { shape: string; model?: undefined };

export function pictureOf(feature: Modeled, style: BoardStyle): FeaturePicture {
    const model = modelOf(feature);
    if (style === 'natural') return model ? { model } : { shape: feature.kind };
    if (feature.kind !== 'model') return { shape: feature.kind };
    if (model?.kind) return { shape: model.kind };
    return model ? { model } : { shape: feature.kind };
}

export function modelFile(model: BoardModel, light: boolean): string {
    if (light) return model.lightFile ?? model.file.replace(/\.glb$/, '.light.glb');
    return model.file;
}

const ONE_HEX: readonly Hex[] = [{ q: 0, r: 0 }];
export const TURNS = 6;               // six facings, one per side of a hex

// One 60 degree step clockwise (seen from above) around the hex 0,0.
// (0 - r, not -r: -0 and 0 are different numbers to a strict compare.)
export function turnHex(hex: Hex): Hex {
    return { q: 0 - hex.r, r: hex.q + hex.r };
}

// The hexes an object covers. `anchor` is which footprint hex sits on the origin (the object's own hex);
// the others swing around it, `turn` steps of 60 degrees clockwise.
// For each footprint hex: subtract the anchor hex, turn it `turn` times, add the origin.
export function footprintHexes(origin: Hex, footprint: readonly Hex[] = ONE_HEX, turn = 0, anchor = 0): Hex[] {
    const pivot = footprint[anchor] ?? footprint[0] ?? { q: 0, r: 0 };   // the anchor hex (the first one if `anchor` is out of range)
    return footprint.map((cell) => {
        let hex: Hex = { q: cell.q - pivot.q, r: cell.r - pivot.r };
        for (let i = 0; i < turn; i++) hex = turnHex(hex);
        return { q: origin.q + hex.q, r: origin.r + hex.r };
    });
}

// A feature's footprint, before it is placed: a building's shape, its model's, or one hex
export function footprintOf(feature: Modeled): readonly Hex[] {
    if (feature.kind === 'building') {
        const shape = buildingById(feature.building);
        return shape ? buildingCells(shape).map((c) => c.hex) : ONE_HEX;
    }
    return modelOf(feature)?.footprint ?? ONE_HEX;
}

// A saved turn as a safe number of steps (missing or broken = 0: a never-turned object covers its plain footprint)
const stepsOf = (turn: unknown): number => (Number.isInteger(turn) ? (((turn as number) % TURNS) + TURNS) % TURNS : 0);

export function modelFootprint(origin: Hex, feature: Modeled): Hex[] {
    return footprintHexes(origin, footprintOf(feature), stepsOf(feature.turn), feature.anchor ?? 0);
}

// A placed building's hexes with their parts (wall / door / floor), in the same order as modelFootprint
export function buildingParts(origin: Hex, feature: Modeled): { hex: Hex; part: BuildingPart }[] {
    const shape = feature.kind === 'building' ? buildingById(feature.building) : undefined;
    if (!shape) return [];
    const cells = buildingCells(shape);
    return modelFootprint(origin, feature).map((hex, i) => ({ hex, part: cells[i].part }));
}

// Which object is on this hex? Answers the hexKey the object is saved under (its own hex), or null.
// The object standing on the hex itself wins; otherwise the first one whose footprint reaches it.
export function objectKeyAt(features: Record<string, Modeled>, key: string): string | null {
    if (features[key]) return key;
    for (const [originKey, feature] of Object.entries(features)) {
        if (!feature) continue;
        const origin = hexFromKey(originKey);
        if (origin && modelFootprint(origin, feature).some((hex) => hexKey(hex) === key)) return originKey;
    }
    return null;
}

export function featuresCovering<T extends Modeled>(features: Record<string, T>, key: string): T[] {
    const out: T[] = [];
    for (const [originKey, feature] of Object.entries(features)) {
        if (!feature) continue;
        if (originKey === key) {
            out.push(feature);
            continue;
        }
        const origin = hexFromKey(originKey);
        if (origin && modelFootprint(origin, feature).some((hex) => hexKey(hex) === key)) out.push(feature);
    }
    return out;
}