// Step 17: actions on the table. The browser names a token, one of its actions, and a target token or an area; the
// server checks who's asking, loads the sheets, and lets @tenebris/rules/combat decide everything: range, sight, the
// rolls, the saves, the damage, the spell slot. Then it saves the HP changes, tells the table's feed what happened
// ('table-feed') and sends everyone the new table (the tokens' HP, and any spell area left on the board).
import { checkTableAct, resolveTableAct, actChoices, outcomeLine, actCostOf } from '@tenebris/rules/combat';
import { madRefusal } from '@tenebris/rules/madness';
import { whoSees, rollHide, rollSearch, reveal, isHidden } from '@tenebris/rules/hiding';
import { noFight } from '@tenebris/rules/initiative';
import { combatFromAttack } from './dmController.js';
import { useOf, spendAct, dodge, disengage, help, objectWordsOf } from '@tenebris/rules/turns';
import { whyCantAct, storeConditions, causeFrom, hitWhileDying, conditionRollsOf, rollCondition, turnStartOf, poisonSpreads, POISON_SPREAD_FT, CONDITIONS, CONDITION_WORDS } from '@tenebris/rules/afflictions';
import { currentKey } from '@tenebris/rules/initiative';
import { saveConditionsOf } from '../models/conditionStore.js';
import { reactionOptions, reactionOffers, applyReactions, strikeDamage } from '@tenebris/rules/reactions';
import { spendSlot } from '@tenebris/rules/sheetState';
import { initiativeOf } from '@tenebris/rules/initiative';
import { areaHexes } from '@tenebris/rules/sight';
import { sightOf, hexKey, distance, waitingOf, groupOf } from '@tenebris/rules/board';
import { characterToCreature } from '@tenebris/rules/creature';
import { applyMonsterHp } from '@tenebris/rules/monster';
import * as Scenes from '../models/sceneModel.js';
import * as Monsters from '../models/monsterModel.js';
import * as Characters from '../models/characterModel.js';
import { loadSheetData } from './sheetController.js';
import { creatureOfRow } from './apiMonsterController.js';
import { tokenView, tellTable, tellTurns, turnsView, visionOf, hiddenNow, hiddenFromPlayers } from './tableNews.js';
import * as Dm from '../models/dmModel.js';
import { turnOfToken, chargeOf, keyOfToken, madHeld } from './turnKeeper.js';
import { ask, ASK_SECONDS } from './reactionAsk.js';
import { rng } from '../dice.js';
import { clearAttacksBy } from './attackController.js';

// A token's sheet as a Creature: a character's, or a stat block (a monster's or a summon's, E2c). An old summon
// placed before E2c has none (null).
export async function creatureOfToken(row) {
    if (row.kind === 'character' && row.character_id && row.owner_id) {
        const data = await loadSheetData(row.character_id, row.owner_id);
        return data ? characterToCreature(data) : null;
    }
    if (row.campaign_monster_id) {
        const m = await Monsters.getOne(row.campaign_monster_id);
        return m ? creatureOfRow(m) : null;
    }
    return null;
}

// Who may act for this token: its owner (a player's own character), or the DM (anyone, monsters included).
// Answers { token, isDm, creature } or null after sending an error.
// (the token comes with this person's role in the same database trip: getTokenFor)
export async function actorOf(req, res) {
    if (!req.session.userId) { res.status(401).json({ error: 'Not logged in' }); return null; }
    const token = await Scenes.getTokenFor(Number(req.params.id), req.session.userId);
    const role = token?.member_role ?? null;
    if (!token || !role) { res.status(404).json({ error: 'Token not found' }); return null; }
    const isDm = role === 'dm';
    if (!isDm && token.owner_id !== req.session.userId) { res.status(403).json({ error: "That token isn't yours" }); return null; }
    const creature = await creatureOfToken(token);
    if (!creature) { res.status(400).json({ error: `${tokenView(token).name} has no sheet to act from` }); return null; }
    return { token, isDm, creature };
}

// GET /api/tokens/:id/actions -> { tokenId, name, choices, slots, usedSlots, speedFt, reactions }   what the action
// block offers, the creature's speed (the card shows the movement left from it, turn economy E3), and the reactions it
// has ready (shown, not picked: they are offered when their moment comes, E2b)
export async function getActions(req, res) {
    const who = await actorOf(req, res);
    if (!who) return;
    const c = who.creature;
    res.json({ tokenId: who.token.id, name: c.name, choices: actChoices(c), slots: c.spellcasting.slots, usedSlots: c.spellcasting.usedSlots, speedFt: c.speedFt,
        reactions: reactionOptions(c).map((o) => ({ key: o.key, name: o.name, level: o.level })),
        conditionRolls: conditionRollsOf(c) });       // A2b-2: Break free, Pick up weapon, Bleeding save
}

// POST /api/tokens/:id/act  body { actionKey, castLevel?, target?: tokenId, area?: { kind, at, sizeFt }, keepTurns? }
// -> the feed entry as this person may see it
export async function act(req, res) {
    const who = await actorOf(req, res);
    if (!who) return;
    const checked = checkTableAct(req.body);
    if ('error' in checked) return res.status(400).json({ error: checked.error });
    const request = checked.request;
    if (request.actionKey === 'help') return helpAct(req, res, who, request);
    const out = await runAct({ ...who, io: req.app.get('io'), userId: req.session.userId }, request);
    if (out.error) return res.status(out.status ?? 400).json({ error: out.error });
    res.json(who.isDm ? out.forDm : out.forPlayers);
}

// One act on the table, from start to end: checked, paid for, rolled, reactions asked, saved, and told to everyone.
// Used by act() (someone clicked) and by madness (madness.js: the wheel landed on a friend and the game plays the turn).
// Also by opportunity attacks (opportunity.js), as a reaction.
//   who: { io, userId, token, isDm, creature, reaction? }   userId: whose screens hear "waiting for a reaction" (null: the DM's)
//   reaction: { line } for an opportunity attack (A4): it comes on someone else's turn and is paid with the reaction,
//             not the action; line goes on top of its feed entry
// Answers { forDm, forPlayers } (the feed entry each side was sent), or { status, error } when it is refused.
export async function runAct(who, request) {
    // the board and its tokens don't depend on each other: asked for at once (performance is a core rule)
    const [scene, allRows] = await Promise.all([Scenes.getScene(who.token.scene_id), Scenes.listTokens(who.token.scene_id)]);
    const rows = allRows.filter((r) => !groupOf(waitingOf(scene.look), r.id));     // TV2: a monster still waiting isn't in play yet
    const me = { q: who.token.q, r: who.token.r };

    // Load the sheets the action may touch: the one target, or everyone inside the area (side by side, not one by one)
    const inArea = request.area ? new Set(areaHexes(request.area, me).map(hexKey)) : null;
    const needs = (r) => (request.target != null ? r.id === request.target : inArea.has(hexKey(r)));
    const sheets = await Promise.all(rows.map((r) => (r.id === who.token.id ? who.creature : needs(r) ? creatureOfToken(r) : null)));
    const everyone = rows.map((r, i) => ({ tokenId: r.id, hex: { q: r.q, r: r.r }, name: tokenView(r).name, creature: sheets[i] }));
    const actor = everyone.find((p) => p.tokenId === who.token.id);

    // Turn economy E2: in a fight a player acts only on the token's turn, and the act uses its action, bonus action or
    // reaction (actCostOf), refused when that is already gone. Checked and spent under the turn order's lock BEFORE any
    // dice are rolled, so two quick clicks can't both use one action; if the act itself is refused (out of range,
    // can't see), nothing is spent.
    const blockers = sightOf(scene.terrain ?? {}, scene.features ?? {});
    const out = await Dm.withTurnOrder(who.token.campaign_id, async (raw) => {
        const turn = turnOfToken(raw, who.token, rows);
        if (who.reaction && (!turn.fight || !turn.key)) return { status: 400, error: 'The fight is over' };
        const charge = who.reaction ? 'spend' : chargeOf({ isDm: who.isDm, ...turn });
        if (charge === 'refuse') return { status: 403, error: "It isn't your turn" };
        // Mad (A2b-5): on its own turn, its attacks must be on the creature the wheel landed on
        const madTarget = charge === 'spend' && !who.reaction ? useOf(turn.state.uses, turn.key).madTarget : undefined;
        const held = madRefusal(who.creature.name, madTarget, everyone.find((p) => p.tokenId === madTarget)?.name ?? 'the one the wheel chose',
            { target: request.target, inArea: inArea ? everyone.filter((p) => inArea.has(hexKey(p.hex))).map((p) => p.tokenId) : undefined });
        if (held) return { status: 400, error: held };
        let initiative;
        const cost = who.reaction ? 'reaction' : actCostOf(who.creature, request.actionKey);
        if (cost === 'reaction' && !who.reaction) return { status: 400, error: 'A reaction is used when its moment comes: you will be asked' };
        if (charge === 'spend' && cost) {
            const spent = spendAct(useOf(turn.state.uses, turn.key), cost);
            if ('error' in spent) return { status: 400, error: spent.error };
            initiative = { ...turn.state, uses: { ...turn.state.uses, [turn.key]: spent } };
        }
        const result = resolveTableAct(actor, request, everyone, blockers, rng, marksOf(turn.state, rows));
        if ('error' in result) return { status: 400, error: result.error };
        // a Help that was used up is gone (A3): the helper's mark is cleared
        if (result.usedHelp?.length && turn.state) initiative = withoutHelp(initiative ?? turn.state, result.usedHelp);
        // A6: an attack or a spell from hiding gives the hider away (its advantage has already counted)
        const now = initiative ?? turn.state;
        const revealed = !!now && isHidden(now.hidden, who.token.id);
        if (revealed) initiative = { ...now, hidden: reveal(now.hidden, [who.token.id]) };
        return initiative ? { initiative, result, revealed } : { result };
    });
    if (out.error) return out;

    // ---- reactions it sets off (E2b): ask, wait up to 10 seconds, then change the result ----
    const reacted = await reactionsTo(who, rows, everyone, out.result, blockers);
    const result = reacted.result;

    // ---- save what happened ----
    if (result.usedSlots && who.token.kind === 'character') {
        await Characters.updateSheetState(who.token.character_id, who.token.owner_id, { used_slots: result.usedSlots });
    }
    for (const o of [...result.outcomes, ...reacted.backfire]) {
        if (o.damage === 0 && o.heal === 0) continue;
        // a character hit while dying (A2b-3): a failed death mark, two for a crit
        const target = o.damage > 0 ? everyone.find((p) => p.tokenId === o.tokenId)?.creature : null;
        const dying = target ? hitWhileDying(target, o.crit) : null;
        if (dying) {
            await saveConditionsOf(rows.find((r) => r.id === o.tokenId), dying.conditions);
            reacted.lines.push(dying.line);
        }
        await changeHpOf(rows.find((r) => r.id === o.tokenId), o);
    }
    // conditions the act caused (A2b-4): each remembers who caused it, and that creature's DC
    for (const o of result.outcomes) {
        const target = o.caused?.length ? everyone.find((p) => p.tokenId === o.tokenId)?.creature : null;
        if (!target) continue;
        const stored = storeConditions(target.conditions, target.causes);
        for (const name of o.caused) stored[name] = causeFrom(who.creature);
        await saveConditionsOf(rows.find((r) => r.id === o.tokenId), stored);
    }
    // an area the caster leaves on the board, counted down over their turns
    if (request.area && request.keepTurns > 0) {
        await Scenes.addOverlay(scene.id, { name: result.actionName, ownerId: who.userId,
            shape: { area: request.area, from: me }, turnsLeft: request.keepTurns, countsTokenId: who.token.id });
    }

    // ---- tell the table ----
    const vision = await visionOf(scene, rows);
    const id = `act-${Date.now()}-${who.token.id}`;
    const outOfHiding = out.revealed ? [`${actor.name} comes out of hiding`] : [];
    const told = { ...result, outcomes: [...result.outcomes, ...reacted.backfire], reactionLines: [...(who.reaction ? [who.reaction.line] : []), ...outOfHiding, ...reacted.lines] };
    const forDm = feedEntry(id, told, who.token, actor.name, rows, vision, true);
    const forPlayers = feedEntry(id, told, who.token, actor.name, rows, vision, false);
    const io = who.io;
    const room = `campaign:${who.token.campaign_id}`;
    io?.to(`${room}:dm`).emit('table-feed', forDm);
    io?.to(room).except(`${room}:dm`).emit('table-feed', forPlayers);
    const turnsNow = reacted.initiative ?? out.initiative;
    if (turnsNow) tellTurns(io, who.token.campaign_id, turnsNow);     // the action (or bonus / reaction) shows as used
    // BA2: the attack it declared on the board has been rolled (an opportunity attack is not that one). BA4: rolled out of
    // combat, it starts combat (the lineup opens)
    // (this comes before the answer: whoever attacked out of combat sees the lineup open as soon as they hear back)
    if (!who.reaction && clearAttacksBy(io, who.token.id) > 0) await combatFromAttack(io, who.token.campaign_id);
    // The pieces (HP, conditions) go to every board after the answer: the one who acted doesn't wait for that. The
    // board as loaded above is reused: an act doesn't change the ground (performance is a core rule).
    tellTable(io, who.token.campaign_id, scene, { piecesOnly: true })
        .catch((err) => console.error('After an act, telling the table failed:', err.message));
    return { forDm, forPlayers };
}

// ---- Dodge and Help (actions A3) ----

// The marks in the turn order that change rolls, by token id (rules: TableMarks in combat.ts)
function marksOf(state, rows) {
    const dodging = new Set();
    const helped = new Map();
    if (!state) return { dodging, helped };
    const hidden = new Set(Object.keys(state.hidden).map(Number));       // A6
    for (const r of rows) {
        const use = state.uses[keyOfToken(r) ?? ''];
        if (use?.dodging) dodging.add(r.id);
        if (use?.helping != null) helped.set(use.helping, { helperTokenId: r.id, name: tokenView(r).name });
    }
    return { dodging, helped, hidden };
}

// The turn order with the Help against these tokens cleared
function withoutHelp(state, foeTokenIds) {
    const uses = { ...state.uses };
    for (const [key, use] of Object.entries(uses)) {
        if (use.helping != null && foeTokenIds.includes(use.helping)) {
            const { helping: _gone, ...rest } = use;
            uses[key] = rest;
        }
    }
    return { ...state, uses };
}

// Dodge, Help, Disengage, Hide and Search all use the action on the creature's own turn, in a fight (the first three
// last until its next turn). Out of combat (BA4) they work with nothing counted or marked: { initiative, free: true }.
// Answers { initiative } or { status, error }.
function spendMark(raw, who, rows, name, mark) {
    const turn = turnOfToken(raw, who.token, rows);
    if (!turn.fight) return { initiative: turn.state, free: true };
    const charge = chargeOf({ isDm: who.isDm, ...turn });
    if (charge === 'refuse') return { status: 403, error: "It isn't your turn" };
    if (charge !== 'spend') return { status: 400, error: `${tokenView(who.token).name} can only ${name} on its own turn` };
    const mad = madHeld(useOf(turn.state.uses, turn.key), who.creature.name);
    if (mad) return { status: 400, error: mad };
    const marked = mark(useOf(turn.state.uses, turn.key));
    if ('error' in marked) return { status: 400, error: marked.error };
    return { initiative: { ...turn.state, uses: { ...turn.state.uses, [turn.key]: marked } } };
}

// A feed entry with no rolls (Dodge, Help, the condition buttons). Players don't see it when they can't see the creature
// (in the fog, or a hidden monster, A6). playerLines: what players get instead of lines (a monster's numbers left out).
// Sends it, and answers the entry as the DM (dm true) or a player sees it.
export async function sendPlainFeed(io, token, scene, rows, title, lines, playerLines = lines) {
    const vision = await visionOf(scene, rows);
    const seen = (!vision || vision.visible.has(hexKey(token))) && !hiddenFromPlayers(token, await hiddenNow(token.campaign_id));
    const id = `act-${Date.now()}-${token.id}`;                     // one id: the actor gets this entry twice (news + answer)
    const at = Date.now();
    const entry = (dm) => ({ id, at, title: dm || seen ? title : 'Something unseen acts',
        lines: dm ? lines : seen ? playerLines : [], area: null, outcomes: [], actorTokenId: dm || seen ? token.id : null });
    const room = `campaign:${token.campaign_id}`;
    io?.to(`${room}:dm`).emit('table-feed', entry(true));
    io?.to(room).except(`${room}:dm`).emit('table-feed', entry(false));
    return entry;
}
async function tellPlainFeed(req, who, scene, rows, title, lines, playerLines = lines) {
    return (await sendPlainFeed(req.app.get('io'), who.token, scene, rows, title, lines, playerLines))(who.isDm);
}

// ---- the conditions' turn buttons, the DM's "Add affliction", the start of a turn (A2b-2) ----

// POST /api/tokens/:id/condition-roll  body { roll: 'breakFree' | 'pickUp' | 'bleed' }  -> the feed entry
// Break free and Pick up weapon use the action on its turn in a fight (free out of one); the bleeding save is once a
// turn, in a fight. A failed bleeding save costs 1d4 HP.
export async function conditionRoll(req, res) {
    const who = await actorOf(req, res);
    if (!who) return;
    const key = req.body?.roll;
    if (!['breakFree', 'pickUp', 'bleed', 'death'].includes(key)) return res.status(400).json({ error: 'roll must be breakFree, pickUp, bleed or death' });
    const choice = conditionRollsOf(who.creature).find((c) => c.key === key);
    if (!choice) return res.status(400).json({ error: `${who.creature.name} has nothing to roll for that now` });
    const [scene, rows] = await Promise.all([Scenes.getScene(who.token.scene_id), Scenes.listTokens(who.token.scene_id)]);     // at once
    const out = await Dm.withTurnOrder(who.token.campaign_id, async (raw) => {
        const turn = turnOfToken(raw, who.token, rows);
        const charge = chargeOf({ isDm: who.isDm, ...turn });
        if (charge === 'refuse') return { status: 403, error: "It isn't your turn" };
        let use = charge === 'spend' ? useOf(turn.state.uses, turn.key) : null;
        if (key === 'bleed' || key === 'death') {
            // once a turn, in a fight (bleedSaved / deathRolled in the turn record)
            const flag = key === 'bleed' ? 'bleedSaved' : 'deathRolled';
            const what = key === 'bleed' ? 'bleeding save' : 'death roll';
            if (!use) return { status: 400, error: `The ${what} is made on its own turn in a fight` };
            if (use[flag]) return { status: 400, error: `The ${what} is already made this turn` };
            use = { ...use, [flag]: true };
        } else if (use) {
            const mad = madHeld(use, who.creature.name);
            if (mad) return { status: 400, error: mad };
            const spent = spendAct(use, 'action');
            if ('error' in spent) return { status: 400, error: spent.error };
            use = spent;
        }
        const rolled = rollCondition(who.creature, key, rng);
        if ('error' in rolled) return { status: 400, error: rolled.error };
        return use ? { initiative: { ...turn.state, uses: { ...turn.state.uses, [turn.key]: use } }, rolled } : { rolled };
    });
    if (out.error) return res.status(out.status ?? 400).json({ error: out.error });
    if (out.rolled.conditions) await saveConditionsOf(who.token, out.rolled.conditions);
    if (out.rolled.damage > 0) await changeHpOf(who.token, { damage: out.rolled.damage, heal: 0 });
    if (out.rolled.setHp) await changeHpOf(who.token, { damage: 0, heal: out.rolled.setHp });      // three successes: up at 1 HP
    const entry = await tellPlainFeed(req, who, scene, rows, `${who.creature.name}: ${choice.name}`, [out.rolled.line]);
    res.json(entry);
    const io = req.app.get('io');
    if (out.initiative) tellTurns(io, who.token.campaign_id, out.initiative);
    await tellTable(io, who.token.campaign_id, await Scenes.getScene(scene.id), { piecesOnly: true });
}

// POST /api/tokens/:id/affliction  body { condition, by: tokenId | null }  -> the feed entry   (DM)
// The DM puts an affliction on a creature and says who caused it (the causer's DC is what the turn buttons roll
// against; Charmed and Panicked follow the causer). Spells that cause them will do this later.
export async function addAffliction(req, res) {
    const who = await actorOf(req, res);
    if (!who) return;
    if (!who.isDm) return res.status(403).json({ error: 'Only the DM adds afflictions here (players switch them on their sheet)' });
    const condition = req.body?.condition;
    if (!CONDITIONS.includes(condition)) return res.status(400).json({ error: `There is no affliction called "${condition}"` });
    const byId = req.body?.by ?? null;
    if (byId != null && !Number.isInteger(byId)) return res.status(400).json({ error: 'by must be a token id, or null' });
    const [scene, rows] = await Promise.all([Scenes.getScene(who.token.scene_id), Scenes.listTokens(who.token.scene_id)]);     // at once
    const byRow = byId != null ? rows.find((r) => r.id === byId) : null;
    if (byId != null && !byRow) return res.status(400).json({ error: "The one who caused it isn't on this scene" });
    const causer = byRow ? await creatureOfToken(byRow) : null;
    if (byRow && !causer) return res.status(400).json({ error: `${tokenView(byRow).name} has no sheet to take a DC from` });
    const stored = storeConditions(who.creature.conditions, who.creature.causes);
    stored[condition] = causer ? causeFrom(causer) : true;
    await saveConditionsOf(who.token, stored);
    const word = CONDITION_WORDS[condition];
    const entry = await tellPlainFeed(req, who, scene, rows, `${who.creature.name} is ${word}`,
        [causer ? `Caused by ${causer.name} (DC ${causer.spellcasting.saveDc})` : 'Added by the DM']);
    res.json(entry);
    await tellTable(req.app.get('io'), who.token.campaign_id, await Scenes.getScene(scene.id), { piecesOnly: true });
}

// The start of a creature's turn (called after the DM moves the turn on, or rolls initiative): Bleeding counts a turn
// (or stops when it is Unconscious), and Poisoned may spread to each creature within 10 ft (25% each).
export async function startOfTurn(io, campId, rawState) {
    const state = initiativeOf(rawState);
    const key = state ? currentKey(state) : null;
    if (!key) return;
    const scene = await Scenes.activeScene(campId);
    if (!scene) return;
    const rows = await Scenes.listTokens(scene.id);
    const row = rows.find((r) => keyOfToken(r) === key);
    const creature = row ? await creatureOfToken(row) : null;
    if (!creature) return;
    const lines = [];
    const start = turnStartOf(creature);
    if (start.conditions) await saveConditionsOf(row, start.conditions);
    lines.push(...start.lines);
    if (creature.conditions.disease) {
        const near = [];
        for (const r of rows) {
            if (r.id === row.id || distance(row, r) * 5 > POISON_SPREAD_FT) continue;
            const c = await creatureOfToken(r);
            if (c && !c.conditions.disease) near.push({ row: r, creature: c });
        }
        for (const n of poisonSpreads(near, rng)) {
            const stored = storeConditions(n.creature.conditions, n.creature.causes);
            stored.disease = creature.causes.disease ?? true;
            await saveConditionsOf(n.row, stored);
            lines.push(`The poison spreads from ${creature.name} to ${n.creature.name}`);
        }
    }
    if (lines.length === 0) return;
    await sendPlainFeed(io, row, scene, rows, `${creature.name}'s turn starts`, lines);
    await tellTable(io, campId, await Scenes.getScene(scene.id), { piecesOnly: true });
}

// POST /api/tokens/:id/dodge  -> { turns, entry }
export async function dodgeAct(req, res) {
    const who = await actorOf(req, res);
    if (!who) return;
    const cant = whyCantAct(who.creature, null);
    if (cant) return res.status(400).json({ error: cant });
    const [scene, rows] = await Promise.all([Scenes.getScene(who.token.scene_id), Scenes.listTokens(who.token.scene_id)]);     // at once
    const out = await Dm.withTurnOrder(who.token.campaign_id, async (raw) => spendMark(raw, who, rows, 'Dodge', dodge));
    if (out.error) return res.status(out.status ?? 400).json({ error: out.error });
    const name = who.creature.name;
    const entry = await tellPlainFeed(req, who, scene, rows, `${name} takes the Dodge`,
        [out.free ? OUT_OF_COMBAT : `Attacks against ${name} have disadvantage, and its Precision saves advantage, until its next turn`]);
    res.json({ turns: turnsView(out.initiative), entry });
    tellTurns(req.app.get('io'), who.token.campaign_id, out.initiative);
}

// POST /api/tokens/:id/disengage  -> { turns, entry }
// Disengage (actions A5): uses the action; its movement provokes no opportunity attacks for the rest of this turn
// (planLeg in sceneController.js reads the mark).
export async function disengageAct(req, res) {
    const who = await actorOf(req, res);
    if (!who) return;
    const cant = whyCantAct(who.creature, null);
    if (cant) return res.status(400).json({ error: cant });
    const [scene, rows] = await Promise.all([Scenes.getScene(who.token.scene_id), Scenes.listTokens(who.token.scene_id)]);     // at once
    const out = await Dm.withTurnOrder(who.token.campaign_id, async (raw) => spendMark(raw, who, rows, 'Disengage', disengage));
    if (out.error) return res.status(out.status ?? 400).json({ error: out.error });
    const name = who.creature.name;
    const entry = await tellPlainFeed(req, who, scene, rows, `${name} disengages`,
        [out.free ? OUT_OF_COMBAT : `${name} can move away this turn without opportunity attacks`]);
    res.json({ turns: turnsView(out.initiative), entry });
    tellTurns(req.app.get('io'), who.token.campaign_id, out.initiative);
}

// ---- Hide and Search (actions A6; the rules are in @tenebris/rules/hiding) ----

// The other side's creatures on this scene (monsters against characters and summons), with their sheets
async function foesOf(token, rows) {
    const out = [];
    for (const r of rows) {
        if (r.id === token.id || (r.kind === 'monster') === (token.kind === 'monster')) continue;
        const creature = await creatureOfToken(r);
        if (creature) out.push({ tokenId: r.id, name: creature.name, hex: { q: r.q, r: r.r }, creature });
    }
    return out;
}

// POST /api/tokens/:id/hide  -> { turns, entry }
// Hide: uses the action, only where no foe can see it. d20 + Stealth must reach every foe's bar (Awareness +
// proficiency); then it is hidden until it attacks, casts or is found. A monster's roll is the DM's alone.
export async function hideAct(req, res) {
    const who = await actorOf(req, res);
    if (!who) return;
    const cant = whyCantAct(who.creature, null);
    if (cant) return res.status(400).json({ error: cant });
    const [scene, rows] = await Promise.all([Scenes.getScene(who.token.scene_id), Scenes.listTokens(who.token.scene_id)]);     // at once
    const foes = await foesOf(who.token, rows);
    const name = who.creature.name;
    if (!turnOfToken((await Dm.getDmState(who.token.campaign_id))?.initiative, who.token, rows).fight) return hideOutOfCombat(req, res, who, scene, rows);
    const seers = whoSees({ q: who.token.q, r: who.token.r }, foes, sightOf(scene.terrain ?? {}, scene.features ?? {}));
    if (seers.length) return res.status(400).json({ error: `${name} can't hide here: ${seers.map((f) => f.name).join(', ')} can see it. Get out of every foe's sight first.` });
    let rolled;
    const out = await Dm.withTurnOrder(who.token.campaign_id, async (raw) => {
        const spent = spendMark(raw, who, rows, 'Hide', (use) => spendAct(use, 'action'));
        if (spent.error) return spent;
        rolled = rollHide(who.creature, foes, rng);
        const st = spent.initiative;
        return { initiative: rolled.hidden ? { ...st, hidden: { ...st.hidden, [who.token.id]: rolled.total } } : st };
    });
    if (out.error) return res.status(out.status ?? 400).json({ error: out.error });
    const noticed = `Noticed by ${rolled.spottedBy.join(', ')}`;
    const entry = await tellPlainFeed(req, who, scene, rows, rolled.hidden ? `${name} hides` : `${name} tries to hide`,
        [rolled.line], who.token.kind === 'monster' ? [rolled.hidden ? 'It slips out of sight' : noticed] : [rolled.line]);
    res.json({ turns: turnsView(out.initiative), entry });
    const io = req.app.get('io');
    tellTurns(io, who.token.campaign_id, out.initiative);
    await tellTable(io, who.token.campaign_id, scene, { piecesOnly: true });
}

// Hide out of combat (board actions BA4, Gabriel: "If a player hides the dm decides if it works or not"): the Stealth
// roll is still made (it is what a Search has to reach) and the DM is asked, with the roll, whether it works. A monster
// the DM hides just does. Who is hidden is kept between fights (noFight), and into the next one.
const HIDE_ASK_SECONDS = 30;
async function hideOutOfCombat(req, res, who, scene, rows) {
    const name = who.creature.name;
    const campId = who.token.campaign_id;
    const { total } = rollHide(who.creature, [], rng);
    const works = who.isDm || 'works' === await ask(req.app.get('io'), { dmOf: campId }, {
        title: `${name} tries to hide: Stealth ${total}`, reactor: name, ask: `Does ${name}'s Hide work?`, no: "It doesn't",
        options: [{ key: 'works', name: 'It works', detail: `${name} stays hidden until it attacks, casts or is found` }],
    }, () => {}, HIDE_ASK_SECONDS);
    if (works) {
        await Dm.withTurnOrder(campId, async (raw) => {
            const now = initiativeOf(raw) ?? noFight();
            return { initiative: { ...now, hidden: { ...now.hidden, [who.token.id]: total } } };
        });
    }
    const line = works ? `Stealth ${total}: ${name} is hidden` : `Stealth ${total}: the DM says it doesn't work`;
    const entry = await tellPlainFeed(req, who, scene, rows, works ? `${name} hides` : `${name} tries to hide`,
        [line], who.token.kind === 'monster' ? [] : [line]);
    res.json({ turns: turnsView((await Dm.getDmState(campId))?.initiative), entry });
    await tellTable(req.app.get('io'), campId, scene, { piecesOnly: true });
}

// POST /api/tokens/:id/search  -> { turns, entry }
// Search: uses the action; d20 + Awareness finds every hidden foe it could see whose Stealth total it reaches.
export async function searchAct(req, res) {
    const who = await actorOf(req, res);
    if (!who) return;
    const cant = whyCantAct(who.creature, null);
    if (cant) return res.status(400).json({ error: cant });
    const [scene, rows] = await Promise.all([Scenes.getScene(who.token.scene_id), Scenes.listTokens(who.token.scene_id)]);     // at once
    const foes = await foesOf(who.token, rows);
    const me = { tokenId: who.token.id, name: who.creature.name, hex: { q: who.token.q, r: who.token.r }, creature: who.creature };
    let rolled;
    const out = await Dm.withTurnOrder(who.token.campaign_id, async (raw) => {
        const spent = spendMark(raw, who, rows, 'Search', (use) => spendAct(use, 'action'));
        if (spent.error) return spent;
        const st = spent.initiative ?? noFight();          // BA4: out of combat, who hid between fights
        const hiddenFoes = foes.filter((f) => isHidden(st.hidden, f.tokenId)).map((f) => ({ ...f, stealth: st.hidden[f.tokenId] }));
        rolled = rollSearch(me, hiddenFoes, sightOf(scene.terrain ?? {}, scene.features ?? {}), rng);
        return { initiative: { ...st, hidden: reveal(st.hidden, rolled.found) } };
    });
    if (out.error) return res.status(out.status ?? 400).json({ error: out.error });
    const found = foes.filter((f) => rolled.found.includes(f.tokenId)).map((f) => f.name);
    const entry = await tellPlainFeed(req, who, scene, rows, `${me.name} searches`,
        [rolled.line], who.token.kind === 'monster' ? [found.length ? `Finds ${found.join(', ')}` : 'Finds nothing'] : [rolled.line]);
    res.json({ turns: turnsView(out.initiative), entry });
    const io = req.app.get('io');
    tellTurns(io, who.token.campaign_id, out.initiative);
    await tellTable(io, who.token.campaign_id, scene, { piecesOnly: true });
}

// POST /api/tokens/:id/use-object  body { what? }  -> { turns, entry }
// Use an Object (actions A7): uses the action, on its own turn in a fight; what: a few words for the feed ("drinks a
// potion"). Nothing else changes by itself (a potion's healing is still done on the sheet).
export async function useObjectAct(req, res) {
    const who = await actorOf(req, res);
    if (!who) return;
    const words = objectWordsOf(req.body);
    if ('error' in words) return res.status(400).json({ error: words.error });
    const cant = whyCantAct(who.creature, null);
    if (cant) return res.status(400).json({ error: cant });
    const [scene, rows] = await Promise.all([Scenes.getScene(who.token.scene_id), Scenes.listTokens(who.token.scene_id)]);     // at once
    const out = await Dm.withTurnOrder(who.token.campaign_id, async (raw) => spendMark(raw, who, rows, 'Use an Object', (use) => spendAct(use, 'action')));
    if (out.error) return res.status(out.status ?? 400).json({ error: out.error });
    const name = who.creature.name;
    const entry = await tellPlainFeed(req, who, scene, rows, `${name} uses an object`, [words.what || 'Its action is used']);
    res.json({ turns: turnsView(out.initiative), entry });
    tellTurns(req.app.get('io'), who.token.campaign_id, out.initiative);
}

// BA4: what Dodge, Disengage and Help say out of combat, where they change nothing
const OUT_OF_COMBAT = 'Out of combat: nothing is counted';

// The Help (POST /api/tokens/:id/act with actionKey 'help' and a target): against a foe next to the helper
async function helpAct(req, res, who, request) {
    if (request.target == null) return res.status(400).json({ error: 'Help: pick the foe next to you' });
    const cant = whyCantAct(who.creature, null);
    if (cant) return res.status(400).json({ error: cant });
    const [scene, rows] = await Promise.all([Scenes.getScene(who.token.scene_id), Scenes.listTokens(who.token.scene_id)]);     // at once
    const foe = rows.find((r) => r.id === request.target);
    if (!foe) return res.status(400).json({ error: "That token isn't on this scene" });
    if (foe.id === who.token.id) return res.status(400).json({ error: 'Help is against a foe next to you: pick one' });
    const foeName = tokenView(foe).name;
    if (distance(who.token, foe) > 1) return res.status(400).json({ error: `${foeName} must be next to ${who.creature.name} (5 ft) to Help against it` });
    const out = await Dm.withTurnOrder(who.token.campaign_id, async (raw) => spendMark(raw, who, rows, 'Help', (use) => help(use, foe.id)));
    if (out.error) return res.status(out.status ?? 400).json({ error: out.error });
    const entry = await tellPlainFeed(req, who, scene, rows, `${who.creature.name} helps against ${foeName}`,
        [out.free ? OUT_OF_COMBAT : `The next attack on ${foeName} by someone else has advantage (until ${who.creature.name}'s next turn)`]);
    res.json(entry);
    tellTurns(req.app.get('io'), who.token.campaign_id, out.initiative);
}

// One entry for the table's feed. The DM sees every number. Players see their own rolls but never a monster's
// (its to-hit and its saves would give away its bonuses), and with the fog on, nothing about what the party can't see.
function feedEntry(id, result, actorRow, actorName, rows, vision, dm) {
    const seen = (row) => dm || !vision || vision.visible.has(hexKey(row));
    const isMonster = (tokenId) => rows.find((r) => r.id === tokenId)?.kind === 'monster';
    const outcomes = result.outcomes.filter((o) => seen(rows.find((r) => r.id === o.tokenId)));
    const numbers = (o) => dm || (actorRow.kind !== 'monster' && !((o.result === 'saved' || o.result === 'failed') && isMonster(o.tokenId)));
    const actorSeen = seen(actorRow);
    const level = result.castLevel ? ` (level ${result.castLevel})` : '';
    return {
        id, at: Date.now(),
        title: `${actorSeen ? actorName : 'Something unseen'} uses ${result.actionName}${level}`,
        lines: [...(result.reactionLines ?? []), ...(outcomes.length ? outcomes.map((o) => outcomeLine(o, numbers(o))) : [result.area ? 'Nobody in the area' : 'No effect'])],
        area: result.area ? result.area.map(hexKey).filter((key) => dm || !vision || vision.visible.has(key)) : null,
        outcomes: outcomes.map(({ tokenId, result: r, damage, heal }) => ({ tokenId, result: r, damage, heal })),
        actorTokenId: actorSeen ? actorRow.id : null,
    };
}

// A token's HP goes up or down by one outcome. A monster's (or summon's) row is read fresh each time, so two changes
// to the same creature in one act (a hit, then a strike back) both count.
async function changeHpOf(row, o) {
    if (!row) return;
    if (row.kind === 'character') {
        await Characters.changeHp(row.character_id, row.owner_id, o.heal - o.damage);    // temporary HP first, healing up to max
    } else if (row.campaign_monster_id) {        // a monster or a summon
        const m = await Monsters.getOne(row.campaign_monster_id);
        const target = m ? creatureOfRow(m) : null;
        if (!target) return;
        const now = { current_hp: target.hp.current, temp_hp: target.hp.temp };
        const change = o.heal > 0 ? { action: 'heal', amount: o.heal } : { action: 'damage', amount: o.damage };
        await Monsters.saveState(row.campaign_monster_id, applyMonsterHp(now, target.hp.max, change));
    }
}

// Reactions an act sets off (turn economy E2b, spec item 11). Finds whose unspent reactions the act's result sets off
// (@tenebris/rules/reactions), asks each owner at once (a player on their screens, the DM for a monster; up to 10
// seconds), spends the reaction (and its spell slot) of each "yes" under the turn order's lock, and changes the result:
// armour, cut damage, a spell that fizzles. Strikes back and retort spells hurt the actor: `backfire` outcomes.
// Answers { result, lines, backfire, initiative? } (initiative: the turn order after the reactions were spent).
async function reactionsTo(who, rows, everyone, result, blockers) {
    const none = { result, lines: [], backfire: [] };
    const campId = who.token.campaign_id;
    const state = initiativeOf((await Dm.getDmState(campId))?.initiative);
    const sheets = new Map(everyone.map((p) => [p.tokenId, p.creature]));
    for (const r of rows) if (!sheets.get(r.id)) sheets.set(r.id, await creatureOfToken(r));
    const reactors = rows.filter((r) => sheets.get(r.id)).map((r) => {
        const key = keyOfToken(r);
        return {
            tokenId: r.id, hex: { q: r.q, r: r.r }, name: tokenView(r).name, side: r.kind === 'monster' ? 'foe' : 'party',
            free: !state || !key || !useOf(state.uses, key).reaction, options: reactionOptions(sheets.get(r.id)),
        };
    });
    // the bare token row has no character name joined in (it read "Token"): take it from the fight's creatures, as the feed does
    const actorName = everyone.find((p) => p.tokenId === who.token.id)?.name ?? tokenView(who.token).name;
    const offers = reactionOffers({ actorTokenId: who.token.id, actorHex: { q: who.token.q, r: who.token.r }, kind: result.kind, outcomes: result.outcomes }, reactors);
    if (offers.length === 0) return none;

    // ask everyone at once
    const io = who.io;
    const named = (ids) => ids.map((id) => rows.find((r) => r.id === id)).filter(Boolean).map((r) => tokenView(r).name).join(', ');
    const title = result.kind === 'spell' ? `${actorName} casts ${result.actionName}` : `${actorName} attacks ${named(result.outcomes.map((o) => o.tokenId))} (${result.actionName})`;
    // the actor's own screens hear that the act is waiting, and on whom: a player by their creature's name, a monster's
    // reaction only as "the DM" (so a reaction the DM turns down isn't given away). 'reaction-waiting' with done: true
    // when every answer is in.
    const actorRoom = who.userId ? `user:${who.userId}` : `campaign:${campId}:dm`;
    const waitingOn = new Set();
    const answers = await Promise.all(offers.map(async (offer) => {
        const row = rows.find((r) => r.id === offer.tokenId);
        const to = row.owner_id ? { userId: row.owner_id } : { dmOf: campId };
        const key = await ask(io, to, {
            title, reactor: tokenView(row).name,
            options: offer.options.map((o) => ({ key: o.key, name: o.name, detail: reactionDetail(o, named([o.forTokenId])) })),
        }, () => {
            waitingOn.add(row.owner_id ? tokenView(row).name : 'the DM');
            io.to(actorRoom).emit('reaction-waiting', { on: [...waitingOn], seconds: ASK_SECONDS });
        });
        const option = offer.options.find((o) => o.key === key);
        return option ? { row, option } : null;
    }));
    if (waitingOn.size > 0) io.to(actorRoom).emit('reaction-waiting', { done: true });

    // spend each "yes": the reaction (in a fight) and a reaction spell's slot
    const chosen = [];
    let initiative;
    for (const a of answers.filter(Boolean)) {
        const key = keyOfToken(a.row);
        const spent = await Dm.withTurnOrder(campId, async (raw) => {
            const now = initiativeOf(raw);
            if (!now || !key) return {};
            const use = spendAct(useOf(now.uses, key), 'reaction');
            if ('error' in use) return { error: use.error };
            return { initiative: { ...now, uses: { ...now.uses, [key]: use } } };
        });
        if (spent.error) continue;
        if (spent.initiative) initiative = spent.initiative;
        const sheet = sheets.get(a.row.id);
        if (a.option.source === 'spell' && a.option.level > 0 && !a.option.rule.retort && a.row.kind === 'character') {
            const slot = spendSlot(sheet.spellcasting.slots, sheet.spellcasting.usedSlots, a.option.level);
            if ('error' in slot) continue;
            await Characters.updateSheetState(a.row.character_id, a.row.owner_id, { used_slots: slot.usedSlots });
        }
        chosen.push({ reactorName: tokenView(a.row).name, option: a.option, row: a.row });
    }
    if (chosen.length === 0) return { ...none, initiative };

    const applied = applyReactions(result, chosen, (id) => sheets.get(id)?.armorClass.value ?? 10);
    const lines = [...applied.lines];
    const backfire = [];
    for (const c of chosen) {
        if (c.option.rule.strike) {
            const damage = strikeDamage(c.option.rule.strike, rng);
            backfire.push({ tokenId: who.token.id, name: actorName, result: 'damage', toHit: null, save: null, crit: false, damage, heal: 0, beams: null });
            lines.push(`${c.reactorName} strikes back: ${actorName} takes ${damage} damage`);
        }
        if (c.option.rule.retort) {
            const placed = (r) => ({ tokenId: r.id, hex: { q: r.q, r: r.r }, name: tokenView(r).name, creature: sheets.get(r.id) ?? null });
            const back = resolveTableAct(placed(c.row), { actionKey: c.option.key, target: who.token.id, keepTurns: 0 }, rows.map(placed), blockers, rng);
            if ('error' in back) { lines.push(`${c.reactorName}'s ${c.option.name} can't reach: ${back.error}`); continue; }
            if (back.usedSlots && c.row.kind === 'character') await Characters.updateSheetState(c.row.character_id, c.row.owner_id, { used_slots: back.usedSlots });
            backfire.push(...back.outcomes);
            lines.push(`${c.reactorName} answers with ${c.option.name}`);
        }
    }
    return { result: applied.result, lines, backfire, initiative };
}

// One line under a reaction's name in the pop-up: what it would do
function reactionDetail(option, forName) {
    const r = option.rule;
    const bits = [];
    if (r.counter) bits.push('the spell does nothing');
    if (r.ac) bits.push(`+${r.ac} AC against it`);
    if (r.reduce) bits.push(`${r.reduce} less damage`);
    if (r.strike) bits.push(`${r.strike} damage back`);
    if (r.retort) bits.push('cast it back at them');
    const level = option.source === 'spell' && option.level > 0 ? ` (uses a level ${option.level} slot)` : '';
    return `${bits.join(', ') || 'use it'}${forName ? ` (for ${forName})` : ''}${level}`;
}
