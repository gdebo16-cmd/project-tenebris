// The DM page (R5.7): one screen for a campaign. Party (every player's character), Encounter (the campaign's
// monsters), turn order, private notes. DM only. HP and conditions change through the sheets' own routes
// (/api/sheets/character/:id/… and /api/sheets/monster/:id/…), which already let the DM do it.
import { characterToCreature } from '@tenebris/rules/creature';
import { healthWord, checkNotes } from '@tenebris/rules/monster';
import { checkInitiativeRequest, rollInitiative, nextTurn, initiativeOf } from '@tenebris/rules/initiative';
import * as Dm from '../models/dmModel.js';
import * as Monsters from '../models/monsterModel.js';
import { loadSheetData } from './sheetController.js';
import { creatureOfRow, monsterSummary } from './apiMonsterController.js';
import { rng } from '../dice.js';
import { tellTurns, endOfTurn, tellTable } from './tableNews.js';
import * as Scenes from '../models/sceneModel.js';
import { startOfTurn } from './tableActController.js';
import { madnessTurn } from './madness.js';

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
    const members = await Dm.partyOf(campId);
    const party = [];
    for (const m of members) {
        const data = await loadSheetData(m.character_id, m.user_id);
        if (data) party.push({ username: m.username, creature: characterToCreature(data) });
    }
    const monsters = (await Monsters.listForCampaign(campId)).map(creatureOfRow).filter(Boolean);
    return { party, monsters };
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

// POST /api/campaigns/:id/initiative   body: { op: 'roll' | 'next' | 'clear' }
// roll: the server rolls d20 + initiative for every character and monster and sorts them.
export async function initiative(req, res) {
    const campId = await dmOf(req, res);
    if (campId == null) return;
    const checked = checkInitiativeRequest(req.body);
    if ('error' in checked) return res.status(400).json({ error: checked.error });

    let next = null;
    let ended = null;
    if (checked.op === 'roll') {
        const { party, monsters } = await creaturesOf(campId);
        const combatants = [
            ...party.map(({ creature: c }) => ({ kind: 'character', id: c.id, name: c.name, bonus: c.initiative })),
            ...monsters.map((c) => ({ kind: 'monster', id: c.id, name: c.name, bonus: c.initiative })),
        ];
        if (combatants.length === 0) return res.status(400).json({ error: 'Nobody to roll initiative for yet' });
        next = rollInitiative(combatants, rng);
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
    tellTurns(req.app.get('io'), campId, saved.initiative);     // the table's portrait bar and spotlight follow along
    // A6: a new fight or no fight ends all hiding: the hidden come back on the players' boards
    if (checked.op !== 'next') await tellTable(req.app.get('io'), campId, await Scenes.activeScene(campId));
    if (ended) await endOfTurn(req.app.get('io'), campId, ended);     // overlays counting that creature's turns go down by one
    if (next) await startOfTurn(req.app.get('io'), campId, saved.initiative);     // A2b-2: bleeding counts, poison spreads
    if (next) await madnessTurn(req.app.get('io'), campId, saved.initiative);     // A2b-5: a Mad creature's wheel spins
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
