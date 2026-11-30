// Our own board models (made with Eclipse, not from Poly Haven). Written by hand:
// `npm run library:generate` never touches this file, so these entries survive a regenerate.
// `kind` is the model's hex partner: the simple shape it draws as on a Tiles board, and the plain feature
// (tree, boulder...) that draws as this model on a Natural board. Leave it out when there is no partner.
// To add one: run `npm run model` on the .glb, put the result in assets/models/<id>/, add a line here.
import { type BoardModel } from './models.ts';

export const OWN_MODELS: readonly BoardModel[] = [
    { id: "eclipse_boulder", name: "Eclipse Boulder", file: "/models/eclipse_boulder/eclipse_boulder.glb", lightFile: "/models/eclipse_boulder/eclipse_boulder.light.glb", footprint: [{ q: 0, r: 0 }], blocksMovement: true, blocksSight: true, category: "eclipse pilot", kind: "boulder" },
    { id: "eclipse_wall_straight", name: "Eclipse Stone Wall", file: "/models/eclipse_wall_straight/eclipse_wall_straight.glb", lightFile: "/models/eclipse_wall_straight/eclipse_wall_straight.light.glb", footprint: [{ q: 0, r: 0 }], blocksMovement: true, blocksSight: true, category: "eclipse pilot" },
    { id: "eclipse_pine", name: "Eclipse Pine", file: "/models/eclipse_pine/eclipse_pine.glb", lightFile: "/models/eclipse_pine/eclipse_pine.light.glb", footprint: [{ q: 0, r: 0 }], blocksMovement: true, blocksSight: true, category: "eclipse pilot", kind: "tree" },
];
