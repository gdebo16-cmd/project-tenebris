// What the table shows about each token, and telling everyone at the table when it changes (steps 14 and 16).
// Used by the scene controller (moves, paints) and by the sheet controllers (damage, healing, conditions), so a hit on
// a sheet shows on the token at once. Kept apart from sceneController so the sheet controllers can use it without
// importing each other.
import { monsterToCreature, healthWord } from '@tenebris/rules/monster';
import { cleanConditions } from '@tenebris/rules/afflictions';
import { initiativeOf } from '@tenebris/rules/initiative';
import { wallsOf, sightOf, hexKey, boardOf, waitingOf, groupOf } from '@tenebris/rules/board';
import { visibleFrom, areaHexes } from '@tenebris/rules/sight';
import { isHidden } from '@tenebris/rules/hiding';
import * as Scenes from '../models/sceneModel.js';
import * as Dm from '../models/dmModel.js';
import { getMonster } from '../models/monsterPack.js';

const onConditions = (conditions) => Object.entries(conditions ?? {}).filter(([, on]) => on).map(([name]) => name);

// What the board needs about one token. Everyone at the table gets the same picture, so a monster shows only its
// health word (the sheet rule: players never see a monster's exact HP); characters show their HP like on the party list.
export function tokenView(row) {
    const pack = row.monster_row ? getMonster(row.monster_row.monster_id) : null;
    const view = {
        id: row.id,
        kind: row.kind,
        q: row.q,
        r: row.r,
        ownerId: row.owner_id,
        name: row.name ?? row.character_name ?? row.monster_row?.nickname ?? pack?.name ?? 'Token',
        portrait: row.character_portrait ?? pack?.art_url ?? null,   // a character's picture, or the monster's from the pack
        monsterName: pack?.name ?? null,                      // what it is in the pack ("Bandit"), even when nicknamed: picks its figure
        size: row.character_size ?? pack?.size_id ?? null,   // the pack's size id (1 Tiny … 6 Titanic): how big the piece is drawn
        characterId: row.character_id ?? null,        // which creature this is, to match the turn order
        monsterId: row.campaign_monster_id ?? null,
        hp: null,
        health: null,
        conditions: [],
    };
    if (row.kind === 'character' && row.character_max_hp != null) {
        view.hp = { current: Number(row.character_hp), max: Number(row.character_max_hp), temp: Number(row.character_temp_hp ?? 0) };
        view.health = healthWord(view.hp.current, view.hp.max);
        view.conditions = onConditions(cleanConditions(row.character_conditions));   // an old 'sleep' reads as 'grabbed'
    } else if (pack) {
        const creature = monsterToCreature(pack, row.monster_row);
        view.health = healthWord(creature.hp.current, creature.hp.max);
        view.conditions = onConditions(creature.conditions);
        // a summon is on the party's side (E2c): its HP shows like a character's. A monster's never does.
        if (row.kind === 'summon') view.hp = { current: creature.hp.current, max: creature.hp.max, temp: creature.hp.temp };
    }
    return view;
}

// ---- the fog (step 18) ----
// The party's eyes: the players' characters, and summons a player owns. With the fog on, players only get what those
// eyes can see now (tokens) and what they have ever seen (terrain, ground, features): the server leaves the rest out,
// so nothing hidden ever reaches a player's browser. The DM always gets everything.
// Sight reaches right across the board, whatever its shape (light and darkvision come later)
const isEye = (row) => row.kind === 'character' || (row.kind === 'summon' && row.owner_id != null);

// What the party sees now and has seen so far, or null when the scene's fog is off. Saves "seen so far" when it grows.
export async function visionOf(scene, rows) {
    if (!scene?.look?.fog) return null;
    const blockers = sightOf(scene.terrain ?? {}, scene.features ?? {});
    const board = boardOf(scene.look);
    const reach = board.shape === 'hex' ? board.radius * 2 : board.cols + board.rows;      // far enough to cross the whole board
    const visible = visibleFrom(rows.filter(isEye).map((r) => ({ q: r.q, r: r.r })), blockers, reach, board);   // nothing beyond the board is tracked
    const explored = new Set(Object.keys(scene.explored ?? {}));
    let grew = false;
    for (const key of visible) if (!explored.has(key)) { explored.add(key); grew = true; }
    if (grew) {
        scene.explored = Object.fromEntries([...explored].map((key) => [key, 1]));
        await Scenes.saveExplored(scene.id, scene.explored);
    }
    return { visible, explored, grew };      // grew: the party saw new ground (its terrain is news for the players)
}

const overlayKeys = (o) => areaHexes(o.shape.area, o.shape.from ?? o.shape.area.at).map(hexKey);

export function overlayView(o) {
    return { id: o.id, name: o.name, ownerId: o.owner_id, area: o.shape.area, from: o.shape.from ?? null,
        turnsLeft: o.turns_left, countsTokenId: o.counts_token_id };
}

// ---- hiding (actions A6) ----
// Who is hidden now (token id -> Stealth total), from the fight's turn order; {} out of a fight
export async function hiddenNow(campId) {
    return initiativeOf((await Dm.getDmState(campId))?.initiative)?.hidden ?? {};
}
// A hidden monster never reaches a player's (or the TV's) browser. A hidden character or summon still shows to its own
// side, marked hidden (drawn faintly); the DM sees everyone, hidden ones marked.
export const hiddenFromPlayers = (row, hidden) => row.kind === 'monster' && isHidden(hidden, row.id);
// BA4: Dash out of combat makes a piece glide faster (looks only). By token id; kept in memory, off when a fight starts.
const running = new Set();
export function toggleRunning(tokenId) {
    if (running.has(tokenId)) running.delete(tokenId); else running.add(tokenId);
    return running.has(tokenId);
}
export function stopRunning(tokenIds) { for (const id of tokenIds) running.delete(id); }
const viewOf = (row, hidden) => ({ ...tokenView(row), ...(isHidden(hidden, row.id) ? { hidden: true } : {}), ...(running.has(row.id) ? { running: true } : {}) });
// TV2: a monster waiting in a group (placed in the Map Editor, not revealed yet) is the DM's alone, marked with its group
const waitView = (view, waiting) => { const group = groupOf(waiting, view.id); return group ? { ...view, waiting: group } : view; };

// The table as one viewer sees it. dm: everything. A player with the fog on: only what the party has seen.
// hidden: who is hidden now (hiddenNow).
export function tableView(scene, rows, overlays, vision, dm, hidden = {}) {
    const fog = vision ? { visible: [...vision.visible], explored: [...vision.explored] } : null;
    const waiting = waitingOf(scene.look);
    const { waiting: _groups, ...look } = scene.look ?? {};     // the group names stay the DM's (players get the look without them)
    const full = {
        sceneId: scene.id, terrain: scene.terrain ?? {}, surfaces: scene.surfaces ?? {}, features: scene.features ?? {},
        look, tokens: rows.map((r) => viewOf(r, hidden)), overlays: overlays.map(overlayView), fog,
    };
    if (dm) return { ...full, look: scene.look ?? {}, tokens: full.tokens.map((t) => waitView(t, waiting)) };
    const shown = rows.filter((r) => !hiddenFromPlayers(r, hidden) && !groupOf(waiting, r.id));
    if (!vision) return { ...full, tokens: shown.map((r) => viewOf(r, hidden)) };
    const known = (map) => Object.fromEntries(Object.entries(map ?? {}).filter(([key]) => vision.explored.has(key)));
    return {
        ...full,
        terrain: known(scene.terrain), surfaces: known(scene.surfaces), features: known(scene.features),
        look: { ...look, heights: known(scene.look?.heights) },
        tokens: shown.filter((r) => isEye(r) || vision.visible.has(hexKey(r))).map((r) => viewOf(r, hidden)),
        overlays: overlays.filter((o) => overlayKeys(o).some((key) => vision.explored.has(key))).map(overlayView),
    };
}

// Send the table to everyone in the campaign: the DM's room gets everything, everyone else the players' view.
//   'table'        : the whole board (terrain, objects, looks, pieces, overlays, fog), after the board itself changed
//   'table-pieces' : only the pieces, overlays and fog (piecesOnly: a move, an act, an HP change). The board's ground
//                    stays as it is on every screen, so nothing redraws it (Gabriel, 2026-12-03: "make the computer lag
//                    out"; performance is a core rule). The players still get the whole board when a move showed the
//                    party new ground, since they need that ground's terrain.
// seq: news is numbered in the order it was asked for. Two moves close together can finish their reads out of order;
// a screen then skips news older than what it already has, so a piece never walks back a step (Gabriel, 2026-12-03:
// "juts around"). It starts again at 1 when the server restarts; screens start counting again when they reconnect.
let newsCount = 0;
export async function tellTable(io, campId, scene, { piecesOnly = false } = {}) {
    if (!io || !scene) return;
    const seq = ++newsCount;
    // everyone else at the table waits on this to see a move: ask for all of it at once
    const [activeId, rows, overlays, hidden] = await Promise.all([
        Scenes.activeSceneId(campId), Scenes.listTokens(scene.id), Scenes.listOverlays(scene.id), hiddenNow(campId),
    ]);
    if (activeId !== scene.id) return;     // a board in the editor that nobody is playing on
    const vision = await visionOf(scene, rows);
    const room = `campaign:${campId}`;
    const send = (to, dm) => {
        const view = tableView(scene, rows, overlays, vision, dm, hidden);
        if (piecesOnly && (dm || !vision?.grew)) to.emit('table-pieces', { seq, sceneId: view.sceneId, tokens: view.tokens, overlays: view.overlays, fog: view.fog });
        else to.emit('table', { seq, ...view });
    };
    send(io.to(`${room}:dm`), true);
    send(io.to(room).except(`${room}:dm`), false);
}

// A creature's turn just ended: count down the overlays that count its turns (step 17, spec: Overlays)
export async function endOfTurn(io, campId, ended) {
    if (!ended) return;
    const scene = await Scenes.activeScene(campId);
    if (!scene) return;
    const rows = await Scenes.listTokens(scene.id);
    const mine = rows.filter((r) => (ended.kind === 'character' ? r.character_id === ended.id : r.campaign_monster_id === ended.id));
    const changed = await Scenes.tickOverlays(mine.map((r) => r.id));
    if (changed.includes(scene.id)) await tellTable(io, campId, { ...scene, campaign_id: campId }, { piecesOnly: true });
}

// A character's or monster's HP or conditions changed: update every table it stands on
export async function tellTablesAbout(req, { characterId, campaignMonsterId }) {
    const io = req.app.get('io');
    if (!io) return;
    for (const scene of await Scenes.scenesWith({ characterId, campaignMonsterId })) {
        await tellTable(io, scene.campaign_id, scene, { piecesOnly: true });
    }
}

// The turn order as the table shows it (to everyone): who, in what order, whose turn, which round, and what each has
// used of its turn (feet moved, Dashes, action / bonus action / reaction; turn economy E2). No rolls or bonuses.
// Speeds aren't sent: a card works out the movement left from its own token's speed.
export function turnsView(raw) {
    const state = initiativeOf(raw);
    if (!state) return null;
    // BA3: while the lineup is open, who is in it and who has rolled (a character's roll; a monster's stays the DM's)
    const lineup = state.lineup?.map(({ kind, id, name, roll, out }) => ({ kind, id, name, out, rolled: roll != null, roll: kind === 'character' ? roll : null }));
    // Add to fight: players' characters waiting to roll before they slot into the order
    const joining = state.joining?.map(({ kind, id, name }) => ({ kind, id, name }));
    return { round: state.round, turn: state.turn, order: state.order.map(({ kind, id, name }) => ({ kind, id, name })), uses: state.uses,
        ...(lineup ? { lineup } : {}), ...(joining ? { joining } : {}) };
}

// The DM rolled, moved on or ended the fight: tell every board in the campaign ('turns')
export function tellTurns(io, campId, raw) {
    io?.to(`campaign:${campId}`).emit('turns', { campaignId: campId, turns: turnsView(raw) });
}
