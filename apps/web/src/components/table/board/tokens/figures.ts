// Which 3D figure stands on a token, in place of its portrait card.
// For now a list written by hand, by portrait picture (a character's, or a monster's art from the pack). A monster
// with no picture yet can be matched by its name in the pack instead; the picture wins once it has one.
// Later a player will pick their own figure on their sheet; figureFor() will look at that choice first, and nothing
// else on the board needs to change.
//
// To add a figure: run `npm run model -- <eclipse .glb> assets/models/<id>/<id>.glb --high`, then
// `npm run model -- assets/models/<id>/<id>.glb assets/models/<id>/<id>.glb --light` (the light copy must be made
// from the finished file: made straight from a raw Eclipse figure it comes out broken), then add a line below.
import { type Token } from '../../../../features/table/hooks/tableQueries.ts'

export type Figure = {
    id: string;
    file: string;          // the full model (High graphics)
    lightFile: string;     // the small one (Medium and Low graphics)
    height: number;        // how tall it stands on the board, in hexes' units (the old card was 1.3)
};

// Bump this when a figure's .glb files are made again, so browsers don't keep the old copy
export const FIGURE_VERSION = '1';

const figure = (id: string, height: number): Figure =>
    ({ id, file: `/models/${id}/${id}.glb`, lightFile: `/models/${id}/${id}.light.glb`, height });

// portrait file name (the last part of its address) → figure
const BY_PORTRAIT: Record<string, Figure> = {
    'race-wyrdling.png': figure('fig_wyrdling', 1.3),
    'race-vellari-amethyst.png': figure('fig_vellari_amethyst', 1.5),
};

// a monster's name in the pack → figure (monsters have no portrait on the board)
const BY_MONSTER: Record<string, Figure> = {
    Bandit: figure('fig_bandit', 1.6),
};

export function figureFor(token: Token): Figure | null {
    // "/portraits/race-wyrdling.png?v=2" → "race-wyrdling.png"
    const picture = token.portrait?.split(/[?#]/)[0].split('/').pop();
    if (picture && BY_PORTRAIT[picture]) return BY_PORTRAIT[picture];
    return token.monsterName ? BY_MONSTER[token.monsterName] ?? null : null;
}
