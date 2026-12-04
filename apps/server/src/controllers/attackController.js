// Declared attacks (board actions BA2, spec: docs/specs/board-actions.md). Gabriel (2026-12-02): the board only says what
// a creature intends to do; the attack itself is rolled on the attacker's sheet (a player's character sheet, the DM
// sheet for a monster). So Attack on the board, then a click on the target, makes a declared attack:
//   1. POST /api/tokens/:id/declare { target }   kept here, and shown to everyone at the table ("Pip attacks the Bandit")
//   2. GET  /api/attacks/pending                 the declarer's sheet asks what it has to roll, with only the weapons
//                                                and spells that reach the target (attacksReaching)
//   3. the sheet rolls one through the ordinary act route (POST /api/tokens/:id/act with the target); runAct then
//      clears the declaration (clearAttacksBy)
//   DELETE /api/attacks/:id                      cancels it
// Kept in memory: a declaration lasts minutes, so a server restart losing one only means pressing Attack again.
import { actChoices, attacksReaching } from '@tenebris/rules/combat';
import { distance, FEET_PER_HEX } from '@tenebris/rules/board';
import * as Scenes from '../models/sceneModel.js';
import * as Monsters from '../models/monsterModel.js';
import { actorOf, creatureOfToken } from './tableActController.js';
import { tokenView } from './tableNews.js';
import { turnOfToken, chargeOf } from './turnKeeper.js';

const declared = new Map();          // id -> { id, campaignId, attackerTokenId, targetTokenId, byUserId, attacker, target }
let nextId = 1;

// What everyone at the table may know about one: who attacks whom
const publicView = (d) => ({ id: d.id, attackerTokenId: d.attackerTokenId, targetTokenId: d.targetTokenId, attacker: d.attacker, target: d.target });

// Everyone at the table hears it (the board's banner), and the one who declared it on their own channel too: their
// sheet may be open on a page that hasn't joined the table's channel
function tell(io, d, event, body) {
    io?.to(`campaign:${d.campaignId}`).to(`user:${d.byUserId}`).emit(event, { campaignId: d.campaignId, ...body });
}

// An attack was rolled (or the attacker is gone): its declaration is done. Called by runAct. Answers how many it cleared.
export function clearAttacksBy(io, attackerTokenId) {
    let cleared = 0;
    for (const d of [...declared.values()]) {
        if (d.attackerTokenId !== attackerTokenId) continue;
        declared.delete(d.id);
        tell(io, d, 'attack-cleared', { id: d.id });
        cleared++;
    }
    return cleared;
}

// POST /api/tokens/:id/declare  body { target }  -> the declaration
// On its turn in a fight (a player), or any time for the DM. A new declaration replaces the creature's last one.
export async function declareAttack(req, res) {
    const who = await actorOf(req, res);
    if (!who) return;
    const targetId = req.body?.target;
    if (!Number.isInteger(targetId)) return res.status(400).json({ error: 'Pick the target on the board' });
    // the target and the board's pieces at once; the turn order came with the attacker's token (getTokenFor)
    const [target, rows] = await Promise.all([Scenes.getToken(targetId), Scenes.listTokens(who.token.scene_id)]);
    if (!target || target.scene_id !== who.token.scene_id) return res.status(400).json({ error: "That target isn't on this board" });
    if (target.id === who.token.id) return res.status(400).json({ error: `${who.creature.name} can't attack itself` });
    const turn = turnOfToken(who.token.initiative ?? null, who.token, rows);
    if (chargeOf({ isDm: who.isDm, ...turn }) === 'refuse') return res.status(403).json({ error: "It isn't your turn" });

    clearAttacksBy(req.app.get('io'), who.token.id);
    const targetName = (await creatureOfToken(target))?.name ?? tokenView(target).name;
    const d = { id: nextId++, campaignId: who.token.campaign_id, attackerTokenId: who.token.id, targetTokenId: target.id,
        byUserId: req.session.userId, attacker: who.creature.name, target: targetName };
    declared.set(d.id, d);
    tell(req.app.get('io'), d, 'attack-declared', publicView(d));
    res.json(publicView(d));
}

// POST /api/tokens/:id/aim  body { target: token id | null }  -> { ok: true }
// The phone remote (step 20 P4): while a player steps through targets with the pad, every board at the table (the TV
// too) rings the one they're on (AimRing.tsx). Nothing is kept: it's only news. null = stopped aiming.
export async function aimAt(req, res) {
    const who = await actorOf(req, res);
    if (!who) return;
    const target = req.body?.target ?? null;
    if (target !== null && !Number.isInteger(target)) return res.status(400).json({ error: 'Pick a target' });
    req.app.get('io')?.to(`campaign:${who.token.campaign_id}`)
        .emit('aim', { campaignId: who.token.campaign_id, tokenId: who.token.id, targetTokenId: target });
    res.json({ ok: true });
}

// GET /api/attacks/pending  -> [{ ...declaration, campaignId, characterId, monsterId, feet, choices }]
// The attacks this person declared and still has to roll, each with what can reach its target.
export async function pendingAttacks(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const out = [];
    for (const d of declared.values()) {
        if (d.byUserId !== req.session.userId) continue;
        const attacker = await Scenes.getToken(d.attackerTokenId);
        const target = await Scenes.getToken(d.targetTokenId);
        const creature = attacker ? await creatureOfToken(attacker) : null;
        if (!attacker || !target || !creature) { declared.delete(d.id); continue; }     // gone from the board
        const feet = distance(attacker, target) * FEET_PER_HEX;
        out.push({ ...publicView(d), campaignId: d.campaignId, characterId: attacker.character_id ?? null,
            monsterId: attacker.campaign_monster_id ?? null, feet, choices: attacksReaching(actChoices(creature), feet) });
    }
    res.json(out);
}

// GET /api/campaigns/:id/attacks  -> the declarations at this table (who attacks whom), for the board
export async function campaignAttacks(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const campId = Number(req.params.id);
    if (!Number.isInteger(campId) || !(await Monsters.memberRole(campId, req.session.userId))) return res.status(404).json({ error: 'Campaign not found' });
    res.json([...declared.values()].filter((d) => d.campaignId === campId).map(publicView));
}

// DELETE /api/attacks/:id  -> { ok }   the one who declared it, or the DM
export async function cancelAttack(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const d = declared.get(Number(req.params.id));
    if (!d) return res.json({ ok: true });                                       // already rolled or cancelled
    const role = await Monsters.memberRole(d.campaignId, req.session.userId);
    if (d.byUserId !== req.session.userId && role !== 'dm') return res.status(403).json({ error: "That attack isn't yours" });
    declared.delete(d.id);
    tell(req.app.get('io'), d, 'attack-cleared', { id: d.id });
    res.json({ ok: true });
}
