// The DM page (R5.7): one screen for a campaign. Party (every player's character), Encounter (the campaign's
// monsters), turn order, private notes. DM only. HP and conditions change through the sheets' own routes
// (/api/sheets/character/:id/… and /api/sheets/monster/:id/…), which already let the DM do it.
import { characterToCreature } from '@tenebris/rules/creature';
import { healthWord, checkNotes } from '@tenebris/rules/monster';
import { checkInitiativeRequest, rollInitiative, nextTurn, initiativeOf, currentKey, openLineup, lineupToggle, lineupRoll, startFight, joinFight, joiningRoll } from '@tenebris/rules/initiative';
import { stopRunning } from './tableNews.js';
import * as Dm from '../models/dmModel.js';
import * as Monsters from '../models/monsterModel.js';
import { loadSheetData } from './sheetController.js';
import { creatureOfRow, monsterSummary } from './apiMonsterController.js';
import { rng } from '../dice.js';
import { rollToHit } from '@tenebris/rules/dice';
import { tellTurns, endOfTurn, tellTable } from './tableNews.js';
import * as Scenes from '../models/sceneModel.js';
import { startOfTurn } from './tableActController.js';
import { madnessTurn } from './madness.js';
import { keyOfToken } from './turnKeeper.js';
import { waitingOf, groupOf } from '@tenebris/rules/board';

// Answers the campaign id, or null after sending 401/403/404
async function dmOf(req, res) {
    if (!req.session.userId) { res.status(401).json({ error: 'Not logged in' }); return null; }
    const campId = Number(req.params.id);
    const role = Number.isInteger(campId) ? await Monsters.memberRole(campId, req.session.userId) : null;
    if (!role) { res.status(404).json({ error: 'Campaign not found' }); return null; }
    if (role !== 'dm') { res.status(403).json({ error: 'Only the DM can open the DM page' }); return null; }
    return campId;
}

// Every player's character and every monster, as Creatures
async function creaturesOf(campId) {
    // the party and the monsters at once, and every party sheet side by side (not one after another)
    const [members, monsterRows] = await Promise.all([Dm.partyOf(campId), Monsters.listForCampaign(campId)]);
    const sheets = await Promise.all(members.map((m) => loadSheetData(m.character_id, m.user_id)));
    const party = members.flatMap((m, i) => (sheets[i] ? [{ username: m.username, creature: characterToCreature(sheets[i]) }] : []));
    const monsters = monsterRows.map(creatureOfRow).filter(Boolean);
    return { party, monsters };
}

// One creature of this tale as a combatant for the turn order (Add to fight), by its key ("monster:5"), or null
async function combatantOf(campId, key) {
    const [kind, idText] = key.split(':');
    const id = Number(idText);
    if (!Number.isInteger(id)) return null;
    let creature = null;
    if (kind === 'monster') {
        const row = await Monsters.getOne(id);
        creature = row && Number(row.campaign_id) === Number(campId) ? creatureOfRow(row) : null;
    } else if (kind === 'character') {
        const member = (await Dm.partyOf(campId)).find((m) => Number(m.character_id) === id);
        const data = member ? await loadSheetData(member.character_id, member.user_id) : null;
        creature = data ? characterToCreature(data) : null;
    }
    return creature ? { kind, id, name: creature.name, bonus: creature.initiative } : null;
}

const onConditions = (c) => Object.entries(c.conditions).filter(([, on]) => on).map(([name]) => name);

// GET /api/campaigns/:id/dm -> { campaign, party, encounter, initiative, notes }
export async function getDmPage(req, res) {
    const campId = await dmOf(req, res);
    if (campId == null) return;
    const state = await Dm.getDmState(campId);
    const { party, monsters } = await creaturesOf(campId);
    res.json({
        campaign: { id: state.id, name: state.name },
        party: party.map(({ username, creature: c }) => ({
            id: c.id, name: c.name, username, portrait: c.portrait, role: c.role, level: c.level,
            hp: c.hp, armor: c.armorClass.value, initiative: c.initiative,
            health: healthWord(c.hp.current, c.hp.max), conditions: onConditions(c),
        })),
        encounter: monsters.map(monsterSummary),
        initiative: initiativeOf(state.initiative),
        notes: state.dm_notes ?? '',
    });
}

// POST /api/campaigns/:id/initiative   body: { op: 'roll' | 'next' | 'clear' | 'lineup' | 'out' | 'start', key? }
// roll: the server rolls d20 + initiative for every character and monster and sorts them (the DM page's quick roll).
// Initiate combat (board actions BA3): lineup opens the lineup (monsters rolled, players wait for their sheet's roll),
// out (with key) is the x on one creature, start orders everyone still in and begins round 1.
export async function initiative(req, res) {
    const campId = await dmOf(req, res);
    if (campId == null) return;
    const checked = checkInitiativeRequest(req.body);
    if ('error' in checked) return res.status(400).json({ error: checked.error });

    let next = null;
    let ended = null;
    if (checked.op === 'roll' || checked.op === 'lineup') {
        const { party, monsters } = await creaturesOf(campId);
        const combatants = [
            ...party.map(({ creature: c }) => ({ kind: 'character', id: c.id, name: c.name, bonus: c.initiative })),
            ...monsters.map((c) => ({ kind: 'monster', id: c.id, name: c.name, bonus: c.initiative })),
        ];
        if (combatants.length === 0) return res.status(400).json({ error: 'Nobody to roll initiative for yet' });
        if (checked.op === 'roll') next = rollInitiative(combatants, rng);
        else {
            const opened = await lineupNow(campId, combatants);
            if ('error' in opened) return res.status(400).json({ error: opened.error });
            next = opened.initiative;
        }
    } else if (checked.op === 'out' || checked.op === 'start') {
        const out = await Dm.withTurnOrder(campId, async (raw) => {
            const now = initiativeOf(raw);
            if (!now?.lineup) return { error: 'Press Initiate combat first' };
            const changed = checked.op === 'out' ? lineupToggle(now, checked.key) ?? { error: "That creature isn't in the lineup" } : startFight(now, rng);
            return 'error' in changed ? changed : { initiative: changed };
        });
        if (out.error) return res.status(400).json({ error: out.error });
        res.json({ initiative: initiativeOf(out.initiative) });
        if (checked.op === 'out') return tellTurns(req.app.get('io'), campId, out.initiative);
        await tellTable(req.app.get('io'), campId, await Scenes.activeScene(campId), { piecesOnly: true });      // A6: a new fight, nobody hidden
        return turnsChanged(req.app.get('io'), campId, out.initiative, null, out.initiative);
    } else if (checked.op === 'join') {
        // Add to fight (Gabriel, 2026-12-03): a monster rolls at once and slots in; a player's character waits in
        // `joining` until it rolls initiative on its sheet or remote (initiativeRolled). Whose turn it is doesn't change.
        const who = await combatantOf(campId, checked.key);
        if (!who) return res.status(404).json({ error: "That creature isn't in this tale" });
        const roll = who.kind === 'monster' ? rollToHit(who.bonus, rng).total : null;
        const out = await Dm.withTurnOrder(campId, async (raw) => {
            const now = initiativeOf(raw);
            if (!now) return { error: 'There is no fight running: Initiate combat first' };
            const joined = joinFight(now, who, roll);
            return 'error' in joined ? joined : { initiative: joined };
        });
        if (out.error) return res.status(400).json({ error: out.error });
        res.json({ initiative: initiativeOf(out.initiative) });
        return tellTurns(req.app.get('io'), campId, out.initiative);
    } else if (checked.op === 'next') {
        // under the turn order's lock (E2): the creature whose turn starts gets its movement and actions back
        // (nextTurn), and a move being spent at that same moment isn't lost
        const out = await Dm.withTurnOrder(campId, async (raw) => {
            const now = initiativeOf(raw);
            if (!now) return { error: 'Roll initiative first' };
            return { initiative: nextTurn(now), ended: now.order[now.turn] };
        });
        if (out.error) return res.status(400).json({ error: out.error });
        next = out.initiative;
        ended = out.ended;
    }
    const saved = checked.op === 'next' ? { initiative: next } : await Dm.saveInitiative(campId, next);
    res.json({ initiative: initiativeOf(saved.initiative) });
    // A6: a new fight or no fight ends all hiding: the hidden come back on the players' boards
    if (checked.op !== 'next') await tellTable(req.app.get('io'), campId, await Scenes.activeScene(campId), { piecesOnly: true });
    const started = next && next.order.length > 0 ? saved.initiative : null;         // a lineup hasn't started anything
    await turnsChanged(req.app.get('io'), campId, started, ended, saved.initiative);
}

// BA3: a lineup of everyone standing on the board in play (the encounter may hold monsters not placed yet). Who hid
// before the fight stays hidden (BA4), and the pieces stop running (Dash out of combat). A monster still waiting in a
// Map Editor group (TV2) isn't in it: the players would see it in the turn order. Reveal it first, or Add to fight.
async function lineupNow(campId, combatants) {
    const scene = await Scenes.activeScene(campId);
    const rows = scene ? await Scenes.listTokens(scene.id) : null;
    const waiting = waitingOf(scene?.look);
    const onBoard = rows ? new Set(rows.filter((r) => !groupOf(waiting, r.id)).map(keyOfToken).filter(Boolean)) : null;
    const here = onBoard ? combatants.filter((c) => onBoard.has(`${c.kind}:${c.id}`)) : combatants;
    if (here.length === 0) return { error: 'Nobody is on the board yet' };
    if (rows) stopRunning(rows.map((r) => r.id));
    const hidden = initiativeOf((await Dm.getDmState(campId))?.initiative)?.hidden ?? {};
    return { initiative: openLineup(here, rng, hidden) };
}

// An attack declared on the board was rolled out of combat (board actions BA4, Gabriel: "If a player attacks, it
// initiates combat"): the lineup opens by itself, as if the DM had pressed Initiate combat. Nothing happens when a
// fight or a lineup is already on. Called by runAct.
export async function combatFromAttack(io, campId) {
    const now = initiativeOf((await Dm.getDmState(campId))?.initiative);
    if (now && (now.order.length > 0 || now.lineup)) return;
    const { party, monsters } = await creaturesOf(campId);
    const combatants = [
        ...party.map(({ creature: c }) => ({ kind: 'character', id: c.id, name: c.name, bonus: c.initiative })),
        ...monsters.map((c) => ({ kind: 'monster', id: c.id, name: c.name, bonus: c.initiative })),
    ];
    const opened = await lineupNow(campId, combatants);
    if ('error' in opened) return;
    await Dm.saveInitiative(campId, opened.initiative);
    tellTurns(io, campId, opened.initiative);
    await tellTable(io, campId, await Scenes.activeScene(campId), { piecesOnly: true });
}

// A player rolled initiative on their sheet (sheetController.act): it fills their place in any lineup that waits for
// it (board actions BA3), or slots them into a running fight they were added to (Add to fight). Only the first roll counts.
export async function initiativeRolled(io, characterId, total) {
    for (const campId of await Dm.campaignsWithCharacter(characterId)) {
        const out = await Dm.withTurnOrder(campId, async (raw) => {
            const now = initiativeOf(raw);
            const key = `character:${characterId}`;
            const next = now?.lineup ? lineupRoll(now, key, total) : now?.joining ? joiningRoll(now, key, total) : null;
            return next ? { initiative: next } : {};
        });
        if (out?.initiative) tellTurns(io, campId, out.initiative);
    }
}

// The turn order changed: tell every board, and run what comes with a turn ending and the next one starting.
// started: the new turn order when a turn has started (null when the fight ended); ended: whose turn just ended.
async function turnsChanged(io, campId, started, ended, raw) {
    tellTurns(io, campId, raw);                                  // the table's portrait bar and spotlight follow along
    if (ended) await endOfTurn(io, campId, ended);               // overlays counting that creature's turns go down by one
    if (started) await startOfTurn(io, campId, started);         // A2b-2: bleeding counts, poison spreads
    if (started) await madnessTurn(io, campId, started);         // A2b-5: a Mad creature's wheel spins
}

// POST /api/campaigns/:id/end-turn  body { key }  -> { initiative }
// End turn (board actions BA1, spec: docs/specs/board-actions.md): the player whose creature's turn it is ends it, or
// the DM ends anyone's. key: the turn the person means to end ("character:12"), so a second click on a slow
// connection can't end the next creature's turn too.
export async function endTurn(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const campId = Number(req.params.id);
    const key = req.body?.key;
    if (typeof key !== 'string') return res.status(400).json({ error: 'key must name the turn to end' });
    // who's asking and the board in play, at once; the pieces only for a player (to check it's their creature's turn)
    const [role, scene] = Number.isInteger(campId) ? await Promise.all([Monsters.memberRole(campId, req.session.userId), Scenes.activeScene(campId)]) : [null, null];
    if (!role) return res.status(404).json({ error: 'Campaign not found' });
    const rows = scene && role !== 'dm' ? await Scenes.listTokens(scene.id) : [];
    const out = await Dm.withTurnOrder(campId, async (raw) => {
        const now = initiativeOf(raw);
        if (!now || now.order.length === 0) return { error: 'No fight is running', status: 400 };
        if (currentKey(now) !== key) return { error: 'That turn has already ended', status: 409 };
        const mine = rows.some((r) => keyOfToken(r) === key && r.owner_id === req.session.userId);
        if (role !== 'dm' && !mine) return { error: "It isn't your turn", status: 403 };
        return { initiative: nextTurn(now), ended: now.order[now.turn] };
    });
    if (out.error) return res.status(out.status ?? 400).json({ error: out.error });
    res.json({ initiative: out.initiative });
    await turnsChanged(req.app.get('io'), campId, out.initiative, out.ended, out.initiative);
}

// PUT /api/campaigns/:id/dm-notes   body: { notes }
export async function notes(req, res) {
    const campId = await dmOf(req, res);
    if (campId == null) return;
    const checked = checkNotes(req.body);
    if ('error' in checked) return res.status(400).json({ error: checked.error });
    const saved = await Dm.saveNotes(campId, checked.notes);
    res.json({ notes: saved.dm_notes });
}
