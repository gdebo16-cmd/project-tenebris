// Madness (actions A2b-5; the rules are in @tenebris/rules/madness, the spec in docs/specs/actions.md). At the start of
// a Mad creature's turn the server spins the wheel:
//   1. who can it reach this turn, with any of its attacks after using its movement? Those are the wheel's slices.
//   2. one is picked at random and kept in its turn record (madTarget): its attacks this turn must be on that creature
//   3. every screen sees the wheel spin (players only what the party can see), then the feed says where it landed
//   4. a FRIEND: the game plays the turn (walks into reach, one of its attacks at random on that friend)
//      a FOE: its player (or the DM, for a monster) plays the turn as usual, held to that foe
// Called by dmController.initiative after the turn moves on, once startOfTurn (bleeding, poison) is done.
import { madnessWheel, spinWheel, madPlan } from '@tenebris/rules/madness';
import { reachableHexes, findWalk, boardOf, sightOf, hexKey, FEET_PER_HEX } from '@tenebris/rules/board';
import { whyCantMove, standUpCostFt, storeConditions } from '@tenebris/rules/afflictions';
import { initiativeOf, currentKey } from '@tenebris/rules/initiative';
import { useOf, movementLeftFt, spendMove } from '@tenebris/rules/turns';
import * as Scenes from '../models/sceneModel.js';
import * as Dm from '../models/dmModel.js';
import { saveConditionsOf } from '../models/conditionStore.js';
import { creatureOfToken, runAct, sendPlainFeed } from './tableActController.js';
import { tokenView, tellTable, tellTurns, visionOf } from './tableNews.js';
import { keyOfToken, turnOfToken } from './turnKeeper.js';
import { rng } from '../dice.js';

export const SPIN_MS = 4000;          // how long the wheel turns on screen before it stops
const TAKEN = '23505';                // the database's "unique" error: one token per hex
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));

// The scene as the walking rules read it
const boardOfScene = (scene) => ({ terrain: scene.terrain, features: scene.features, heights: scene.look?.heights });

// How far it can walk this turn, in hexes: its speed, less getting up when Grounded; 0 when it can't move at all
function walkBudgetHexes(creature) {
    if (whyCantMove(creature)) return 0;
    return Math.max(0, Math.floor((creature.speedFt - standUpCostFt(creature)) / FEET_PER_HEX));
}

export async function madnessTurn(io, campId, rawState) {
    const state = initiativeOf(rawState);
    const key = state ? currentKey(state) : null;
    if (!key) return;
    const scene = await Scenes.activeScene(campId);
    if (!scene) return;
    const rows = await Scenes.listTokens(scene.id);
    const row = rows.find((r) => keyOfToken(r) === key);
    const creature = row ? await creatureOfToken(row) : null;
    if (!creature?.conditions.mad) return;
    const token = await Scenes.getToken(row.id);        // the full row (its campaign and scene), for the feed and the act

    // everyone on the board with their sheets; a character or a player's summon is on the party's side
    const everyone = [];
    for (const r of rows) {
        const c = r.id === row.id ? creature : await creatureOfToken(r);
        everyone.push({ tokenId: r.id, name: c?.name ?? tokenView(r).name, hex: { q: r.q, r: r.r }, creature: c, party: r.kind !== 'monster' });
    }
    const me = everyone.find((p) => p.tokenId === row.id);
    const reach = reachableHexes(me.hex, boardOfScene(scene), walkBudgetHexes(creature), { radius: boardOf(scene.look) });
    const taken = new Set(rows.filter((r) => r.id !== row.id).map(hexKey));
    const slices = madnessWheel(me, everyone, reach, taken, sightOf(scene.terrain ?? {}, scene.features ?? {}));
    const landed = spinWheel(slices, rng);
    if (!landed) {
        await sendPlainFeed(io, token, scene, rows, `${creature.name} is Mad`, ['Nobody is in reach of its attacks: no wheel this turn']);
        return;
    }

    // keep the choice in its turn record: its attacks this turn must be on that creature
    const saved = await Dm.withTurnOrder(campId, async (raw) => {
        const now = initiativeOf(raw);
        if (!now || currentKey(now) !== key) return { error: 'The turn moved on' };
        return { initiative: { ...now, uses: { ...now.uses, [key]: { ...useOf(now.uses, key), madTarget: landed.tokenId } } } };
    });
    if (saved.error) return;
    tellTurns(io, campId, saved.initiative);

    // the wheel turns on every screen, then the feed says where it stopped
    await showWheel(io, campId, scene, rows, token, creature.name, slices, landed);
    await sleep(SPIN_MS);
    await sendPlainFeed(io, token, scene, rows, `${creature.name} is Mad`, [landed.friend
        ? `The wheel lands on ${landed.name}, a friend: madness plays the turn`
        : `The wheel lands on ${landed.name}: ${creature.name}'s attack this turn must be on them`]);
    if (landed.friend) await playForIt(io, campId, scene, rows, token, creature, landed);
}

// 'madness-wheel' to every screen in the campaign: the slices, which one it stops on, and how long it turns.
// Players get it only when the party can see the Mad creature, and a slice they can't see reads "Someone unseen".
async function showWheel(io, campId, scene, rows, token, name, slices, landed) {
    const vision = await visionOf(scene, rows);
    const seen = (tokenId) => {
        const r = rows.find((x) => x.id === tokenId);
        return !vision || (!!r && vision.visible.has(hexKey(r)));
    };
    const id = `mad-${Date.now()}-${token.id}`;
    const wheel = (dm) => ({
        id, tokenId: token.id, name, spinMs: SPIN_MS, landed: slices.indexOf(landed),
        slices: slices.map((s) => ({ name: dm || seen(s.tokenId) ? s.name : 'Someone unseen', friend: s.friend })),
    });
    const room = `campaign:${campId}`;
    io?.to(`${room}:dm`).emit('madness-wheel', wheel(true));
    if (seen(token.id)) io?.to(room).except(`${room}:dm`).emit('madness-wheel', wheel(false));
}

// The wheel landed on a friend: walk to where one of its attacks (picked at random) reaches them, then attack
async function playForIt(io, campId, scene, rows, token, creature, landed) {
    const plan = madPlan(landed, rng);
    const fail = (why) => sendPlainFeed(io, token, scene, rows, `${creature.name} is Mad`, [`${creature.name} can't get at ${landed.name}: ${why}`]);
    if (hexKey(plan.standAt) !== hexKey(token)) {
        const walked = await walkTo(io, campId, scene, token, creature, plan.standAt);
        if (walked.error) return fail(walked.error);
    }
    const now = await Scenes.getToken(token.id);         // where it stands now
    const sheet = await creatureOfToken(now);
    if (!sheet) return;
    const out = await runAct({ io, userId: now.owner_id ?? null, token: now, isDm: false, creature: sheet },
        { actionKey: plan.key, target: landed.tokenId, keepTurns: 0 });
    if (out.error) await fail(out.error);
}

// The walk, paid for out of its turn like any move (sceneController.moveToken does the same for a click)
async function walkTo(io, campId, scene, token, creature, to) {
    const standFt = standUpCostFt(creature);
    let out;
    try {
        out = await Dm.withTurnOrder(campId, async (raw, client) => {
            const turn = turnOfToken(raw, token);
            if (!turn.fight || !turn.theirTurn) return { error: 'its turn is over' };
            let use = useOf(turn.state.uses, turn.key);
            const leftFt = movementLeftFt(use, creature.speedFt) - standFt;
            if (leftFt < 0) return { error: 'no movement left to get up' };
            if (standFt > 0) use = { ...use, movedFt: use.movedFt + standFt };
            const walk = findWalk({ q: token.q, r: token.r }, to, boardOfScene(scene), Math.floor(leftFt / FEET_PER_HEX), { radius: boardOf(scene.look) });
            if (!walk) return { error: 'no way there' };
            await Scenes.moveToken(token.id, to.q, to.r, client);
            const spent = spendMove(use, walk.cost, creature.speedFt);
            if ('error' in spent) return { error: spent.error };
            return { initiative: { ...turn.state, uses: { ...turn.state.uses, [turn.key]: spent } } };
        });
    } catch (err) {
        if (err.code === TAKEN) return { error: 'someone is standing where it meant to go' };
        throw err;
    }
    if (out.error) return out;
    if (standFt > 0) await saveConditionsOf(token, { ...storeConditions(creature.conditions, creature.causes), ground: false });     // it got up
    tellTurns(io, campId, out.initiative);
    await tellTable(io, campId, await Scenes.getScene(scene.id), { piecesOnly: true });
    return {};
}
