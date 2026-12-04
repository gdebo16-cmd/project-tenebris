// Opportunity attacks (actions A4; the rules are in @tenebris/rules/opportunity, the spec in docs/specs/actions.md).
// When a creature's own move would take it out of a foe's reach (sceneController.moveToken):
//   1. the walk stops on the last hex inside the reach (moveToken, with firstLeaving from the rules)
//   2. each foe it leaves there is asked with the reaction pop-up (a player on their screens, the DM for a monster;
//      10 seconds); the mover's screens say they are waiting ('reaction-waiting'), as for any reaction
//   3. on a "yes": one melee attack at the mover through runAct() (the same code as a click), paid with the foe's reaction
//   4. moveToken carries the walk on, if the mover can still move
// Only in a fight, and only on the mover's own turn: a move that isn't counted (the DM fixing a token's place) provokes
// nothing. Being pushed or pulled never comes through moveToken, so it provokes nothing either.
import { opportunityAttacksOf, longestReachFt } from '@tenebris/rules/opportunity';
import { distance, FEET_PER_HEX, waitingOf, groupOf } from '@tenebris/rules/board';
import { useOf } from '@tenebris/rules/turns';
import * as Scenes from '../models/sceneModel.js';
import { creatureOfToken, runAct, sendPlainFeed } from './tableActController.js';
import { tokenView } from './tableNews.js';
import { keyOfToken } from './turnKeeper.js';
import { ask, ASK_SECONDS } from './reactionAsk.js';

// Everyone who might strike the mover as it leaves: the other side (characters and players' summons against monsters),
// with a sheet and at least one opportunity attack. Whether their reaction is still unspent is checked each time the
// walk is planned (stillReady), under the turn order's lock.
//   rows   : the scene's tokens, when the caller has them already (else they're read)
//   nearHexes: only foes this close to the mover can matter (it can't leave the reach of one it never comes near):
//          the most it can walk plus the longest reach. Their sheets are loaded side by side, not one after another
//          (Gabriel, 2026-12-03: performance is a core rule; five monsters were five sheet loads in a row per move).
const MAX_REACH_HEXES = 4;        // the longest opportunity reach a sheet could have (20 ft), a safe bound
export async function watchersOf(mover, moverCreature, { rows, nearHexes } = {}) {
    const foesOfMover = (r) => (r.kind === 'monster') !== (mover.kind === 'monster');
    const all = rows ?? await Scenes.listTokens(mover.scene_id);
    const waiting = waitingOf(mover.look);       // TV2: a monster still waiting in a Map Editor group isn't in play yet
    const foes = all.filter((row) => row.id !== mover.id && foesOfMover(row) && keyOfToken(row) && !groupOf(waiting, row.id)
        && (nearHexes == null || distance(mover, row) <= nearHexes + MAX_REACH_HEXES));
    const creatures = await Promise.all(foes.map((row) => creatureOfToken(row)));
    const out = [];
    foes.forEach((row, i) => {
        const creature = creatures[i];
        const attacks = creature ? opportunityAttacksOf(creature, moverCreature) : [];
        if (!attacks.length) return;
        out.push({ tokenId: row.id, name: creature.name, hex: { q: row.q, r: row.r }, reachFt: longestReachFt(attacks), row, attacks });
    });
    return out;
}

// The watchers whose reaction is still unspent in this turn order (state: initiativeOf the saved one)
export const stillReady = (watchers, state) => watchers.filter((w) => !useOf(state.uses, keyOfToken(w.row)).reaction);

// The walk has stopped where it leaves the watchers in `leaving` (firstLeaving). Ask them all at once, then make each
// "yes" attack in turn, while the mover is still up. mover: its token row where it stands now; moverName: for the words.
export async function askAndStrike(io, mover, moverName, leaving) {
    const campId = mover.campaign_id;
    const moverRoom = mover.owner_id ? `user:${mover.owner_id}` : `campaign:${campId}:dm`;
    const waitingOn = new Set();
    const answers = await Promise.all(leaving.watchers.map(async (w) => {
        // only the attacks that reach where the mover has stopped
        const options = w.attacks.filter((a) => distance(w.hex, leaving.pauseAt) * FEET_PER_HEX <= a.reachFt)
            .map((a) => ({ key: a.key, name: `Opportunity attack: ${a.name}`, detail: `one attack at ${moverName} as they move away (uses your reaction)` }));
        if (!options.length) return null;
        const to = w.row.owner_id ? { userId: w.row.owner_id } : { dmOf: campId };
        const key = await ask(io, to, { title: `${moverName} moves out of your reach`, reactor: w.name, options }, () => {
            waitingOn.add(w.row.owner_id ? w.name : 'the DM');      // a monster's choice isn't given away: "the DM"
            io.to(moverRoom).emit('reaction-waiting', { on: [...waitingOn], seconds: ASK_SECONDS });
        });
        return key ? { w, key } : null;
    }));
    if (waitingOn.size > 0) io.to(moverRoom).emit('reaction-waiting', { done: true });

    for (const yes of answers.filter(Boolean)) {
        if (await isDown(mover.id)) break;                         // nothing left to strike
        const token = await Scenes.getToken(yes.w.tokenId);        // the full row (campaign, scene), for the act
        const creature = token ? await creatureOfToken(token) : null;
        if (!creature) continue;
        // reaction: runAct pays with the reaction instead of the action, on someone else's turn
        const out = await runAct({ io, userId: token.owner_id ?? null, token, isDm: false, creature, reaction: { line: `Opportunity attack: ${moverName} moves out of reach` } },
            { actionKey: yes.key, target: mover.id, keepTurns: 0 });
        if (out.error) {
            const scene = await Scenes.getScene(token.scene_id);
            await sendPlainFeed(io, token, scene, await Scenes.listTokens(scene.id), `${creature.name}: opportunity attack`, [`It can't strike: ${out.error}`]);
        }
    }
}

// The mover at 0 HP (or dead): the walk ends here
export async function isDown(tokenId) {
    const row = await Scenes.getToken(tokenId);
    const creature = row ? await creatureOfToken(row) : null;
    return !!creature && creature.hp.current <= 0;
}

export const nameOf = (token, creature) => creature?.name ?? tokenView(token).name;
