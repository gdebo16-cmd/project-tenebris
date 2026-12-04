// The table's scenes (steps 12–13): load the active scene, paint terrain, place / move / remove tokens.
// The server decides everything (hard rule): painting, placing and removing are DM only; moving is the token's
// owner or the DM, and a move must have a path around walls (findPath from @tenebris/rules/hex).
// Spec: docs/specs/table.md.
import { isTerrainKind, isSurface, isFeatureKind, LIGHT_FEATURES, WALL_OPENINGS, MAX_LIGHTS, MAX_HEIGHT, checkLookChange, applyLookChange, boardOf, keepOnBoard, paintCliffs, paintRoofs, paintWallTypes, isWallType, buildingById, buildingParts, findWalk, wallsOf, hexKey, hexFromKey, hexesForSpeed, onBoard, modelById, checkFacing, checkFeatureChange, footprintOnBoard, coversToken, ON_A_TOKEN, FEET_PER_HEX, sightOf, distance, waitingOf, groupOf, addWaiting, dropWaiting, cleanGroupName } from '@tenebris/rules/board';
import { characterToCreature } from '@tenebris/rules/creature';
import { whyCantMove, standUpCostFt, storeConditions } from '@tenebris/rules/afflictions';
import { canSee } from '@tenebris/rules/sight';
import { saveConditionsOf } from '../models/conditionStore.js';
import * as Scenes from '../models/sceneModel.js';
import * as Monsters from '../models/monsterModel.js';   // for memberRole(campId, userId)
import { getMonster } from '../models/monsterPack.js';
import { tokenView, tellTable as sendTable, turnsView, tellTurns, visionOf, tableView, overlayView, hiddenNow, toggleRunning } from './tableNews.js';
import { useOf, movementLeftFt, spendMove, dash } from '@tenebris/rules/turns';
import { turnOfToken, chargeOf, keyOfToken, madHeld } from './turnKeeper.js';
import { initiativeOf } from '@tenebris/rules/initiative';
import { checkArea } from '@tenebris/rules/sight';
import * as Dm from '../models/dmModel.js';
import { loadSheetData } from './sheetController.js';
import { creatureOfRow } from './apiMonsterController.js';
import { firstLeaving } from '@tenebris/rules/opportunity';
import { isHidden } from '@tenebris/rules/hiding';
import { watchersOf, stillReady, askAndStrike, isDown, nameOf } from './opportunity.js';

const TAKEN = '23505';                // the database's "unique" error: one token per hex
const DM_MAX_STEPS = 200;              // the DM isn't held to a speed, but the path search still needs a limit
const SUMMON_SPEED_FT = 30;            // summons have no sheet yet: 30 ft (6 hexes)

const isWholeNumber = (n) => Number.isInteger(n);

// Answers the person's role in the campaign ('dm' | 'player'), or null after sending 401/404
async function roleIn(req, res, campId) {
    if (!req.session.userId) { res.status(401).json({ error: 'Not logged in' }); return null; }
    const role = Number.isInteger(campId) ? await Monsters.memberRole(campId, req.session.userId) : null;
    if (!role) { res.status(404).json({ error: 'Campaign not found' }); return null; }
    return role;
}

// Step 14: tell everyone at the table what changed, so their boards update without a reload (tableNews.js).
const tellTable = (req, campId, scene, opts) => sendTable(req.app.get('io'), campId, scene, opts);
const PIECES = { piecesOnly: true };      // only the pieces, overlays and fog changed (tableNews.js tellTable)

// The scene answer: the scene, its tokens, who's asking; for the DM also what they can place
// tvDm (step 21, TV1): the DM asked for the players' view, for the TV. The board stays the players' (their fog, no
// monster HP, no hidden monsters), but the DM runs the session from it (Gabriel, 2026-12-03: "player display needs the
// same bar"): it says so (dmTools) and gets the party to place. No monster list: on the TV everyone would see it.
async function sceneAnswer(campId, role, userId, scene, { tvDm = false } = {}) {
    const dm = role === 'dm';
    // these don't depend on each other: ask the database for all of them at once (one wait instead of six)
    const [dmState, rows, overlays, hidden, party, monsters] = await Promise.all([
        Dm.getDmState(campId),
        scene ? Scenes.listTokens(scene.id) : [],
        scene ? Scenes.listOverlays(scene.id) : [],
        scene ? hiddenNow(campId) : {},
        dm || tvDm ? Scenes.partyForTable(campId) : [],
        dm ? Monsters.listForCampaign(campId) : [],
    ]);
    const answer = { scene: null, isDm: dm, userId, tokens: [], overlays: [], fog: null, turns: turnsView(dmState?.initiative),
        ...(tvDm ? { dmTools: true } : {}) };
    if (scene) {
        // the table as this person may see it (the fog leaves out what the party hasn't seen: tableView)
        const view = tableView(scene, rows, overlays, await visionOf(scene, rows), dm, hidden);
        answer.scene = { id: scene.id, name: scene.name, terrain: view.terrain, surfaces: view.surfaces, features: view.features, look: view.look };
        answer.tokens = view.tokens;
        answer.overlays = view.overlays;
        answer.fog = view.fog;
    }
    if (dm || tvDm) {
        answer.placeable = {
            party: party.map((p) => ({ characterId: p.character_id, name: p.name, ownerId: p.user_id, username: p.username })),
            monsters: monsters.map((m) => ({ id: m.id, name: m.nickname ?? getMonster(m.monster_id)?.name ?? 'Monster' })),
        };
    }
    return answer;
}

// GET /api/campaigns/:id/scene[?view=players] -> { scene, isDm, userId, tokens, placeable? }
// view=players (turn economy E6): the DM's screen that is up on the TV gets exactly what a player gets (the party's
// fog, no monster HP, nothing to place), so nothing DM-only ever reaches it.
export async function getActiveScene(req, res) {
    const campId = Number(req.params.id);
    const realRole = await roleIn(req, res, campId);
    if (!realRole) return;
    const role = req.query.view === 'players' ? 'player' : realRole;

    let scene = await Scenes.activeScene(campId);
    if (!scene && realRole === 'dm') {
        scene = await Scenes.createActiveScene(campId, 'Scene 1');
        req.app.get('io')?.to(`campaign:${campId}`).emit('table-opened', { sceneId: scene.id });
    }
    res.json(await sceneAnswer(campId, role, req.session.userId, scene, { tvDm: realRole === 'dm' && role !== 'dm' }));
}

// POST /api/scenes/:id/paint  body: the hexes, then ONE brush  -> { terrain, surfaces, features, look }
//   hexes: [{ q, r }, ...] (a whole drag stroke, up to MAX_STROKE), or a single q, r
//   brush: { terrain } the rules (wall, water...; a Block wall may add { wallType: 'castle' ... }) | { surface } the look (grass, cobble...) | { feature } a tree, a light...
//          | { height } raised ground 0..3 | { cliff } / { roof } true or false (marks, looks only) | { clear: true } everything on those hexes goes | { clear: 'paint' } what is
//          painted goes and objects stay (the Delete tool's drag). null erases that one brush.
// The whole stroke is checked first, then saved once and sent to the table once.
const MAX_STROKE = 1000;
export async function paint(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const scene = await Scenes.getScene(Number(req.params.id));
    if (!scene) return res.status(404).json({ error: 'Scene not found' });
    const role = await Monsters.memberRole(scene.campaign_id, req.session.userId);
    if (role !== 'dm') return res.status(403).json({ error: 'You are not the DM' });

    // which hexes
    const list = Array.isArray(req.body?.hexes) ? req.body.hexes : [{ q: req.body?.q, r: req.body?.r }];
    if (list.length === 0 || list.length > MAX_STROKE) return res.status(400).json({ error: `Paint 1 to ${MAX_STROKE} hexes at a time` });
    for (const h of list) {
        if (!Number.isInteger(h?.q) || !Number.isInteger(h?.r)) return res.status(400).json({ error: 'q and r must be whole numbers' });
        if (!onBoard(h, boardOf(scene.look))) return res.status(400).json({ error: "That hex isn't on the board" });
    }
    const keys = [...new Set(list.map(hexKey))];
    const body = req.body;

    if (body.clear === true || body.clear === 'paint') {  // the eraser. true: everything on these hexes.
        const paintOnly = body.clear === 'paint';          // 'paint': what is painted (terrain, ground, height); objects stay
        const heights = { ...(scene.look.heights ?? {}) };
        for (const key of keys) {
            delete scene.terrain[key]; delete scene.surfaces[key]; delete heights[key];      // cliffs and roofs are paint too (below)
            if (!paintOnly) delete scene.features[key];
        }
        scene.look = { ...scene.look, heights, cliffs: paintCliffs(scene.look.cliffs, keys, false), roofs: paintRoofs(scene.look.roofs, keys, false), wallTypes: paintWallTypes(scene.look.wallTypes, keys, null) };
        await Scenes.saveTerrain(scene.id, scene.terrain);
        await Scenes.saveSurfaces(scene.id, scene.surfaces);
        if (!paintOnly) await Scenes.saveFeatures(scene.id, scene.features);
        await Scenes.saveLook(scene.id, scene.look);
    } else if ('height' in body) {                        // raised ground (looks only for now)
        const height = body.height;
        if (!Number.isInteger(height) || height < 0 || height > MAX_HEIGHT) return res.status(400).json({ error: `height must be 0 to ${MAX_HEIGHT}` });
        const heights = { ...(scene.look.heights ?? {}) };
        for (const key of keys) { if (height === 0) delete heights[key]; else heights[key] = height; }
        scene.look = { ...scene.look, heights };
        await Scenes.saveLook(scene.id, scene.look);
    } else if ('cliff' in body) {                         // T8: mark hexes as cliffs (looks only)
        if (typeof body.cliff !== 'boolean') return res.status(400).json({ error: 'cliff must be true or false' });
        scene.look = { ...scene.look, cliffs: paintCliffs(scene.look.cliffs, keys, body.cliff) };
        await Scenes.saveLook(scene.id, scene.look);
    } else if ('roof' in body) {                          // T10: mark hexes as under a roof (looks only)
        if (typeof body.roof !== 'boolean') return res.status(400).json({ error: 'roof must be true or false' });
        scene.look = { ...scene.look, roofs: paintRoofs(scene.look.roofs, keys, body.roof) };
        await Scenes.saveLook(scene.id, scene.look);
    } else if ('feature' in body) {                       // something placed on the hex
        const { feature } = body;
        if (feature === null) for (const key of keys) delete scene.features[key];
        else {
            if (!isFeatureKind(feature?.kind)) return res.status(400).json({ error: 'Invalid feature' });
            const size = feature.size === undefined ? 1 : Number(feature.size);
            if (!(size >= 0.5 && size <= 2)) return res.status(400).json({ error: 'size must be from 0.5 to 2' });
            const color = feature.color;
            if (color !== undefined && !/^#[0-9a-f]{6}$/i.test(color)) return res.status(400).json({ error: 'color must look like #ffcc88' });
            // lights are real lights: keep a scene to a handful (counting the ones this stroke would add)
            if (LIGHT_FEATURES.includes(feature.kind)) {
                const others = Object.entries(scene.features).filter(([k, f]) => !keys.includes(k) && LIGHT_FEATURES.includes(f.kind)).length;
                if (others + keys.length > MAX_LIGHTS) return res.status(400).json({ error: `At most ${MAX_LIGHTS} lights in a scene` });
            }
            let placed;
            if (feature.kind === 'model') {
                if (typeof feature.model !== 'string' || !modelById(feature.model)) return res.status(400).json({ error: 'Invalid model' });
                placed = { kind: 'model', model: feature.model, size };
            } else if (feature.kind === 'building') {       // one object over several hexes; which shape: buildings.ts
                if (!buildingById(feature.building)) return res.status(400).json({ error: 'Unknown building' });
                placed = { kind: 'building', building: feature.building, size: 1 };
            } else {
                placed = { kind: feature.kind, size, ...(color ? { color } : {}) };
            }
            // object editor (O2): an optional facing. Left out, the object is saved as before (no turn = the old random facing).
            const facing = checkFacing(placed, { turn: feature.turn, anchor: feature.anchor });
            if ('error' in facing) return res.status(400).json({ error: facing.error });
            placed = { ...placed, ...facing };
            // everything it covers must be on the board, not only the hex it stands on
            // and an object that blocks movement can't be put on a token
            const tokenKeys = new Set((await Scenes.listTokens(scene.id)).map((t) => hexKey({ q: t.q, r: t.r })));
            for (const key of keys) {
                if (!footprintOnBoard(hexFromKey(key), placed, boardOf(scene.look))) return res.status(400).json({ error: 'That would put part of it off the board' });
                if (coversToken(hexFromKey(key), placed, tokenKeys)) return res.status(400).json({ error: ON_A_TOKEN });
            }
            for (const key of keys) scene.features[key] = { ...placed };
            // T9 / T10: a Gate or a Door put on a wall opens the wall there (Gabriel, 2026-11-30)
            if (WALL_OPENINGS.includes(placed.kind)) {
                for (const key of keys) if (scene.terrain[key] === 'block') delete scene.terrain[key];
                await Scenes.saveTerrain(scene.id, scene.terrain);
            }
            if (placed.kind === 'building' && openBuildings(scene, keys)) await Scenes.saveTerrain(scene.id, scene.terrain);
        }
        await Scenes.saveFeatures(scene.id, scene.features);
    } else if ('surface' in body) {                       // the look
        const { surface } = body;
        if (surface !== null && !isSurface(surface)) return res.status(400).json({ error: 'Invalid surface' });
        for (const key of keys) { if (surface === null) delete scene.surfaces[key]; else scene.surfaces[key] = surface; }
        await Scenes.saveSurfaces(scene.id, scene.surfaces);
    } else if ('terrain' in body) {                       // the rules
        const { terrain } = body;
        if (terrain !== null && !isTerrainKind(terrain)) return res.status(400).json({ error: 'Invalid terrain' });
        // a Block wall can carry a type (castle, palisade...): looks only, saved in the look; anything else drops it
        const wallType = terrain === 'block' ? (body.wallType ?? 'stone') : null;
        if (wallType !== null && !isWallType(wallType)) return res.status(400).json({ error: 'Invalid wall type' });
        for (const key of keys) { if (terrain === null) delete scene.terrain[key]; else scene.terrain[key] = terrain; }
        await Scenes.saveTerrain(scene.id, scene.terrain);
        scene.look = { ...scene.look, wallTypes: paintWallTypes(scene.look.wallTypes, keys, wallType) };
        await Scenes.saveLook(scene.id, scene.look);
    } else {
        return res.status(400).json({ error: 'Pick a brush: terrain, surface, feature, height, cliff, roof or clear' });
    }
    res.json({ terrain: scene.terrain, surfaces: scene.surfaces, features: scene.features, look: scene.look });
    await tellTable(req, scene.campaign_id, scene);
}

// PATCH /api/scenes/:id/features/:hexKey  body: any of { turn, size, anchor, moveTo: { q, r } }  -> { terrain, surfaces, features, look }
// The object editor (O2, spec: docs/specs/object-editor.md): the DM turns, sizes, re-anchors or moves the object standing
// on that hex ("2,-1"). checkFeatureChange (rules) checks all of it and answers the new features; a move is "gone from
// here, standing there" in that one answer, so it is one save. On any refusal nothing is saved.
export async function changeFeature(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const scene = await Scenes.getScene(Number(req.params.id));
    if (!scene) return res.status(404).json({ error: 'Scene not found' });
    const role = await Monsters.memberRole(scene.campaign_id, req.session.userId);
    if (role !== 'dm') return res.status(403).json({ error: 'You are not the DM' });

    const tokenKeys = new Set((await Scenes.listTokens(scene.id)).map((t) => hexKey({ q: t.q, r: t.r })));
    const checked = checkFeatureChange(scene.features, req.params.hexKey, req.body, boardOf(scene.look), tokenKeys);
    if ('error' in checked) return res.status(400).json({ error: checked.error });
    scene.features = checked.features;
    await Scenes.saveFeatures(scene.id, scene.features);
    // a building moved or turned onto painted walls opens them under its door and floor, as when it was placed
    const to = req.body?.moveTo ? hexKey(req.body.moveTo) : req.params.hexKey;
    if (scene.features[to]?.kind === 'building' && openBuildings(scene, [to])) await Scenes.saveTerrain(scene.id, scene.terrain);
    res.json({ terrain: scene.terrain, surfaces: scene.surfaces, features: scene.features, look: scene.look });
    await tellTable(req, scene.campaign_id, scene);
}

// A building's door and floor are walkable: Block paint under them would seal the house, so it comes off (like a Gate
// put on a wall; Gabriel's rule for openings, 2026-11-30). Its own walls block anyway. Answers whether anything changed.
function openBuildings(scene, keys) {
    let changed = false;
    for (const key of keys) {
        const feature = scene.features[key], origin = hexFromKey(key);
        if (feature?.kind !== 'building' || !origin) continue;
        for (const { hex, part } of buildingParts(origin, feature)) {
            const k = hexKey(hex);
            if (part !== 'wall' && scene.terrain[k] === 'block') { delete scene.terrain[k]; changed = true; }
        }
    }
    return changed;
}

// POST /api/scenes/:id/clear  (DM) -> { terrain, surfaces, features, look }
// Start the map over: terrain, ground, everything placed, raised ground, shapes and what the fog remembers all go.
// Tokens stay where they are, and the scene's mood, weather, room and map picture are kept.
export async function clearMap(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const scene = await Scenes.getScene(Number(req.params.id));
    if (!scene) return res.status(404).json({ error: 'Scene not found' });
    if (await Monsters.memberRole(scene.campaign_id, req.session.userId) !== 'dm') return res.status(403).json({ error: 'You are not the DM' });
    scene.terrain = {}; scene.surfaces = {}; scene.features = {};
    scene.look = { ...scene.look, heights: {}, cliffs: {}, roofs: {}, wallTypes: {} };
    scene.explored = {};
    await Scenes.saveTerrain(scene.id, {});
    await Scenes.saveSurfaces(scene.id, {});
    await Scenes.saveFeatures(scene.id, {});
    await Scenes.saveLook(scene.id, scene.look);
    await Scenes.saveExplored(scene.id, {});
    await Scenes.removeAllOverlays(scene.id);
    res.json({ terrain: scene.terrain, surfaces: scene.surfaces, features: scene.features, look: scene.look });
    await tellTable(req, scene.campaign_id, scene);
}

// POST /api/scenes/:id/tokens  body { kind, characterId?, campaignMonsterId?, monsterId?, name?, ownerId?, q, r }  -> the scene answer
// token.place: DM only. A character's token belongs to its player; a monster's to the DM (no owner);
// a summon gets the owner the DM picks (or none). Turn economy E2c: a summon is a creature of its own: it gets a stat
// block from the monster pack (monsterId), kept as a campaign monster like any other (its HP, conditions), so it rolls
// initiative, takes its own turn and acts from its own sheet. Its owner moves it and acts with it.
export async function placeToken(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const scene = await Scenes.getScene(Number(req.params.id));
    if (!scene) return res.status(404).json({ error: 'Scene not found' });
    const role = await Monsters.memberRole(scene.campaign_id, req.session.userId);
    if (role !== 'dm') return res.status(403).json({ error: 'Only the DM can place tokens' });

    const { kind, characterId, campaignMonsterId, monsterId, name, ownerId, q, r, group } = req.body ?? {};
    if (!isWholeNumber(q) || !isWholeNumber(r)) return res.status(400).json({ error: 'q and r must be whole numbers' });
    if (!onBoard({ q, r }, boardOf(scene.look))) return res.status(400).json({ error: "That hex isn't on the board" });
    if (wallsOf(scene.terrain, scene.features).has(hexKey({ q, r }))) return res.status(400).json({ error: "A token can't stand there (a wall, tree, boulder or pillar)" });

    let token;
    if (kind === 'character') {
        const member = (await Scenes.partyForTable(scene.campaign_id)).find((p) => p.character_id === characterId);
        if (!member) return res.status(400).json({ error: "That character isn't in this campaign" });
        token = { kind, characterId, ownerId: member.user_id };
    } else if (kind === 'monster') {
        const monster = isWholeNumber(campaignMonsterId) ? await Monsters.getOne(campaignMonsterId) : null;
        if (!monster || monster.campaign_id !== scene.campaign_id) return res.status(400).json({ error: "That monster isn't in this campaign" });
        token = { kind, campaignMonsterId, ownerId: null };
    } else if (kind === 'summon') {
        const pack = Number.isInteger(monsterId) ? getMonster(monsterId) : null;
        if (!pack) return res.status(400).json({ error: 'Pick what the summon is (a creature from the monster list)' });
        const cleanName = (typeof name === 'string' ? name.trim().slice(0, 60) : '') || pack.name;
        if (ownerId != null && !(isWholeNumber(ownerId) && await Monsters.memberRole(scene.campaign_id, ownerId))) {
            return res.status(400).json({ error: "The owner isn't in this campaign" });
        }
        token = { kind, name: cleanName, ownerId: ownerId ?? null, monsterPackId: pack.id, hp: pack.max_hp };
    } else {
        return res.status(400).json({ error: 'kind must be character, monster or summon' });
    }

    // A character or monster stands in one place: refuse a second token for the same one on this scene
    const existing = await Scenes.listTokens(scene.id);
    if ((token.characterId && existing.some((t) => t.character_id === token.characterId))
        || (token.campaignMonsterId && existing.some((t) => t.campaign_monster_id === token.campaignMonsterId))) {
        return res.status(409).json({ error: 'That one is already on the table' });
    }

    if (existing.some((t) => t.q === q && t.r === r)) return res.status(409).json({ error: 'Another token is already on that hex' });
    // a summon's stat block: its own campaign monster (its HP and conditions live there, as a monster's do)
    if (token.monsterPackId) token.campaignMonsterId = (await Monsters.add(scene.campaign_id, token.monsterPackId, token.name, token.hp)).id;
    let tokenId;
    try {
        tokenId = await Scenes.addToken(scene.id, { ...token, q, r });
    } catch (err) {
        if (token.monsterPackId) await Monsters.remove(token.campaignMonsterId);
        if (err.code === TAKEN) return res.status(409).json({ error: 'Another token is already on that hex' });
        throw err;
    }
    // TV2: a monster placed in the Map Editor waits in the group the DM named, off the players' and the TV's boards
    const groupName = kind === 'monster' ? cleanGroupName(group) : '';
    if (groupName) {
        scene.look = { ...scene.look, waiting: addWaiting(waitingOf(scene.look), groupName, tokenId) };
        await Scenes.saveLook(scene.id, scene.look);
    }
    res.json(await sceneAnswer(scene.campaign_id, role, req.session.userId, scene));
    await tellTable(req, scene.campaign_id, scene, PIECES);
}

// A token's walking speed in feet: the character's sheet, the stat block (a monster's or a summon's), 30 ft for an
// old summon placed before E2c (a name and nothing else)
async function moverSheetOf(token) {
    if (token.kind === 'character' && token.character_id && token.owner_id) {
        const data = await loadSheetData(token.character_id, token.owner_id);
        const creature = data ? characterToCreature(data) : null;
        return { creature, speedFt: creature?.speedFt ?? 0 };
    }
    if (token.campaign_monster_id) {
        const row = await Monsters.getOne(token.campaign_monster_id);
        const creature = row ? creatureOfRow(row) : null;
        return { creature, speedFt: creature?.speedFt ?? 0 };
    }
    return { creature: null, speedFt: SUMMON_SPEED_FT };
}


// The token, after checking the person may move it (its owner, or the DM). Answers { token, role, isDm } or null
// after sending an error. One database trip: the token comes with this person's role and the tale's turn order
// (token.initiative; getTokenFor).
async function moverOf(req, res) {
    if (!req.session.userId) { res.status(401).json({ error: 'Not logged in' }); return null; }
    const token = await Scenes.getTokenFor(Number(req.params.id), req.session.userId);
    const role = token?.member_role ?? null;
    if (!token || !role) { res.status(404).json({ error: 'Token not found' }); return null; }
    const isDm = role === 'dm';
    if (!isDm && token.owner_id !== req.session.userId) { res.status(403).json({ error: "That token isn't yours" }); return null; }
    return { token, role, isDm };
}

// POST /api/tokens/:id/move  body { q, r }  -> { moved: { tokenId, q, r }, turns, stopped? } (stopped: why it ended short)
// token.move: the token's owner, or the DM. The walk must go around walls and objects that block, and pays for the
// ground on the way (findWalk, T0: rough +1, steep and short props +2, deep water costs double without a swim speed).
// Turn economy E2: in a fight only the creature whose turn it is moves, and the walk must fit in the movement it has
// left this turn, which it then uses up (chargeOf in turnKeeper.js says when a move is counted). Out of a fight a
// player walks up to one speed per move; the DM as far as they like. Ending on another token is refused (one per hex).
// Opportunity attacks (A4, opportunity.js): leaving a foe's reach on its own turn pauses the move while that foe is asked.
//
// Fast (Gabriel, 2026-12-03: "as few database trips as possible ... performance is a core rule"). A move was 13 trips
// in a row; now: the token, its role and the turn order (1); the mover's sheet and the scene's tokens, at once (1);
// in a fight, the sheets of the foes it can come near, at once (1); the move and the movement it spends, saved in one
// guarded update (1: Dm.saveMove, which refuses if the turn order changed since it was read, so two quick moves can't
// spend the same feet; then it's read again and planned again). The answer goes before the other screens are told.
export async function moveToken(req, res) {
    const who = await moverOf(req, res);
    if (!who) return;
    const { token, isDm } = who;
    const campId = token.campaign_id;

    const { q, r } = req.body ?? {};
    if (!isWholeNumber(q) || !isWholeNumber(r)) return res.status(400).json({ error: 'q and r must be whole numbers' });
    if (!onBoard({ q, r }, boardOf(token.look))) return res.status(400).json({ error: "That hex isn't on the board" });

    const walls = wallsOf(token.terrain, token.features);
    if (walls.has(hexKey({ q, r }))) return res.status(400).json({ error: "A token can't stand there (a wall, tree, boulder or pillar)" });
    // the mover's sheet and the scene's tokens don't depend on each other: asked for at once
    const [{ creature, speedFt }, rows] = await Promise.all([moverSheetOf(token), Scenes.listTokens(token.scene_id)]);
    // A2b-1: Paralyzed, Grabbed, Unconscious (and Exhaustion 5) can't move; a Grounded creature gets up first, which
    // costs half its speed in a fight, and then it isn't Grounded any more
    const stuck = creature ? whyCantMove(creature) : null;
    if (stuck) return res.status(400).json({ error: stuck });
    const standFt = creature ? standUpCostFt(creature) : 0;
    const scared = creature ? panicRefusal(token, creature, { q, r }, rows) : null;
    if (scared) return res.status(400).json({ error: scared });
    const io = req.app.get('io');

    let raw = token.initiative ?? null;           // the turn order, as read with the token
    // A4: foes who may strike as it leaves their reach: only in a fight (only a counted move provokes), and only those
    // it can come near (it walks at most twice its speed in a turn, with Dash)
    const fight = (initiativeOf(raw)?.order.length ?? 0) > 0;
    const watchers = fight && creature ? await watchersOf(token, creature, { rows, nearHexes: Math.ceil((2 * speedFt) / FEET_PER_HEX) }) : [];
    const plan = { isDm, speedFt, goal: { q, r }, watchers, taken: new Set(rows.filter((t) => t.id !== token.id).map(hexKey)) };

    // A4: the walk goes in legs. A leg stops early where the mover leaves a foe's reach; that foe is asked, may strike,
    // and the next leg carries on from there (paid out of what movement is left). Each foe is asked once per move.
    let here = token, moved = { q: token.q, r: token.r }, stopped = null, retries = 0;
    for (let leg = 0; leg < MAX_LEGS;) {
        let out = planLeg(here, raw, { ...plan, standFt: leg === 0 ? standFt : 0 });
        if (!out.error) {
            try {
                const unmoved = hexKey(out.to) === hexKey(here) && out.initiative === undefined;
                const saved = unmoved || await Dm.saveMove(campId, { tokenId: token.id, q: out.to.q, r: out.to.r, before: raw, after: out.initiative });
                if (!saved) {
                    // the turn order changed since it was read (another move, the DM's Next turn): read it, plan again
                    if (++retries <= 3) { raw = (await Dm.getDmState(campId))?.initiative ?? null; continue; }
                    out = { status: 409, error: 'The turn changed while moving: try again' };
                }
            } catch (err) {
                if (err.code !== TAKEN) throw err;
                out = { status: 409, error: 'Another token is already on that hex' };
            }
        }
        if (out.error && leg === 0) return res.status(out.status ?? 400).json({ error: out.error });
        if (out.error) { stopped = `${nameOf(token, creature)} stopped: ${out.error}`; break; }
        moved = out.to;
        if (out.initiative !== undefined) { raw = out.initiative; tellTurns(io, campId, out.initiative); }     // movement left, for every card
        if (leg === 0 && standFt > 0) await saveConditionsOf(token, { ...storeConditions(creature.conditions, creature.causes), ground: false });     // it got up
        if (!out.leaving) break;

        // it stands where it leaves their reach: everyone sees it there, then they are asked
        await tellTable(req, campId, await Scenes.getScene(token.scene_id), PIECES);
        here = { ...here, q: out.to.q, r: out.to.r };
        await askAndStrike(io, here, nameOf(token, creature), out.leaving);
        raw = (await Dm.getDmState(campId))?.initiative ?? null;              // the reactions they spent
        for (const w of out.leaving.watchers) plan.watchers = plan.watchers.filter((x) => x.tokenId !== w.tokenId);
        if (await isDown(token.id)) { stopped = `${nameOf(token, creature)} is down`; break; }
        leg++;
        retries = 0;
    }

    // the mover's own screen already shows it there (it moved at once); the turn order comes with the answer
    res.json({ moved: { tokenId: token.id, q: moved.q, r: moved.r }, turns: turnsView(raw), ...(stopped ? { stopped } : {}) });
    await tellTable(req, campId, await Scenes.getScene(token.scene_id), PIECES);
}

const MAX_LEGS = 20;            // A4: a move pauses once per foe it leaves, so this is far more than a board ever needs

// One leg of a move, planned from where the token stands (`from`) towards plan.goal and the turn order `raw` (no
// database: moveToken saves it). In a counted move (a fight, its own turn) the leg stops early on the hex where it
// first leaves the reach of a foe in plan.watchers whose reaction is unspent (A4).
// Answers { to, initiative, leaving } (initiative: the new turn order with the movement spent, or undefined when the
// move isn't counted; leaving: firstLeaving's answer, when it stops early) or { status, error }.
function planLeg(from, raw, { isDm, speedFt, standFt, goal, watchers, taken }) {
    const board = { terrain: from.terrain, features: from.features, heights: from.look?.heights };
    const radius = boardOf(from.look);
    const turn = turnOfToken(raw, from);
    const charge = chargeOf({ isDm, ...turn });
    if (charge === 'refuse') return { status: 403, error: "It isn't your turn" };
    // In a fight only the creature whose turn it is moves: the DM's pieces too (Gabriel, 2026-12-03: "you shouldn't
    // be able to move other pieces when it's not their turn"). Out of a fight the DM still moves anything.
    if (isDm && turn.fight && !turn.theirTurn) return { status: 403, error: "It isn't that creature's turn" };
    let use = charge === 'spend' ? useOf(turn.state.uses, turn.key) : null;
    if (use && standFt > 0) {
        const before = movementLeftFt(use, speedFt);
        if (before < standFt) return { status: 400, error: `Getting up costs ${standFt} ft; ${before} ft of movement left this turn` };
        use = { ...use, movedFt: use.movedFt + standFt };
    }
    const leftFt = use ? movementLeftFt(use, speedFt) : null;
    // BA4, free roam: a move that isn't counted (out of combat) goes any distance
    const maxSteps = use ? Math.floor(leftFt / FEET_PER_HEX) : DM_MAX_STEPS;
    const start = { q: from.q, r: from.r };
    let walk = findWalk(start, goal, board, maxSteps, { radius });
    if (!walk) {
        return {
            status: 400,
            error: use ? `No way there with ${leftFt} ft of movement left this turn (walls block the way, rough ground, climbing and water cost extra, or it's too far)`
                : isDm ? 'No way around the walls to that hex'
                : `No way there with ${maxSteps} hexes of movement (walls block the way, rough ground, climbing and water cost extra, or it's too far)`,
        };
    }
    // A4: only a counted move provokes; A5: nor one after Disengage; A6: nor a hidden creature's (no foe sees it go)
    const leaving = use && !isHidden(turn.state.hidden, from.id) ? firstLeaving(walk.path, stillReady(watchers, turn.state), taken, sightOf(from.terrain ?? {}, from.features ?? {}), { disengaged: !!use.disengaged }) : null;
    const to = leaving ? leaving.pauseAt : goal;
    if (leaving) walk = findWalk(start, to, board, maxSteps, { radius });      // pay only for the walk to where it stops
    if (!use) return { to, initiative: undefined, leaving: null };
    const spent = spendMove(use, walk.cost, speedFt);
    if ('error' in spent) return { status: 400, error: spent.error };
    return { to, initiative: { ...turn.state, uses: { ...turn.state.uses, [turn.key]: spent } }, leaving };
}

// Panicked (A2b-4): while it can see whoever scared it, a move may not end closer to them. A refusal, or null.
// rows: the scene's tokens (already read by the move)
function panicRefusal(token, creature, to, rows) {
    const cause = creature.conditions.panic ? creature.causes.panic : null;
    if (!cause) return null;
    const scarer = rows.find((t) => keyOfToken(t) === cause.by);
    if (!scarer) return null;
    const from = { q: token.q, r: token.r };
    const sees = canSee(from, scarer, sightOf(token.terrain ?? {}, token.features ?? {}));
    if (!sees || distance(to, scarer) >= distance(from, scarer)) return null;
    return `${creature.name} is Panicked: it can't move closer to ${cause.name ?? tokenView(scarer).name} while it can see them`;
}


// POST /api/characters/:id/dash  -> { turns }
// Dash from the character sheet (E4): the character's token on the board in play, Dashed as the card does it.
export async function dashCharacter(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const characterId = Number(req.params.id);
    for (const scene of await Scenes.scenesWith({ characterId })) {
        if (await Scenes.activeSceneId(scene.campaign_id) !== scene.id) continue;
        const row = (await Scenes.listTokens(scene.id)).find((t) => t.character_id === characterId);
        if (!row) continue;
        req.params.id = String(row.id);          // from here it is the token's Dash (who may: its owner or the DM)
        return dashToken(req, res);
    }
    res.status(400).json({ error: "This character isn't on a board in play" });
}

// POST /api/tokens/:id/dash  -> { turns }
// Dash (turn economy E2, spec item 3): on the token's turn in a fight, uses its action and gives it another full speed
// of movement this turn. Out of a fight movement isn't counted, so there is nothing to Dash for.
export async function dashToken(req, res) {
    const who = await moverOf(req, res);
    if (!who) return;
    const { token, isDm } = who;
    const out = await Dm.withTurnOrder(token.campaign_id, async (raw) => {
        const turn = turnOfToken(raw, token);
        // BA4: out of combat Dash only makes the piece glide faster (looks only), until it is pressed again or a fight starts
        if (!turn.fight) return { running: toggleRunning(token.id) };
        const charge = chargeOf({ isDm, ...turn });
        if (charge === 'refuse') return { status: 403, error: "It isn't your turn" };
        if (charge !== 'spend') return { status: 400, error: `${tokenView(token).name} can only Dash on its own turn` };
        const mad = madHeld(useOf(turn.state.uses, turn.key), tokenView(token).name);
        if (mad) return { status: 400, error: mad };
        const dashed = dash(useOf(turn.state.uses, turn.key));
        if ('error' in dashed) return { status: 400, error: dashed.error };
        return { initiative: { ...turn.state, uses: { ...turn.state.uses, [turn.key]: dashed } } };
    });
    if (out.error) return res.status(out.status ?? 400).json({ error: out.error });
    if ('running' in out) {
        res.json({ turns: turnsView((await Dm.getDmState(token.campaign_id))?.initiative), running: out.running });
        return tellTable(req, token.campaign_id, await Scenes.getScene(token.scene_id), PIECES);
    }
    res.json({ turns: turnsView(out.initiative) });
    tellTurns(req.app.get('io'), token.campaign_id, out.initiative);
}

// DELETE /api/tokens/:id  -> the scene answer.  token.remove: DM only.
export async function removeToken(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const token = await Scenes.getToken(Number(req.params.id));
    if (!token) return res.status(404).json({ error: 'Token not found' });
    const role = await Monsters.memberRole(token.campaign_id, req.session.userId);
    if (role !== 'dm') return res.status(403).json({ error: 'Only the DM can remove tokens' });
    await Scenes.removeToken(token.id);
    if (token.kind === 'summon' && token.campaign_monster_id) await Monsters.remove(token.campaign_monster_id);     // a summon is gone for good
    const scene = await Scenes.getScene(token.scene_id);
    if (groupOf(waitingOf(scene.look), token.id)) {       // TV2: it leaves its waiting group (an empty group is gone)
        scene.look = { ...scene.look, waiting: dropWaiting(waitingOf(scene.look), [token.id]) };
        await Scenes.saveLook(scene.id, scene.look);
    }
    res.json(await sceneAnswer(token.campaign_id, role, req.session.userId, scene));
    await tellTable(req, token.campaign_id, scene, PIECES);
}

// PUT /api/scenes/:id/look  body: any of { mood, weather, room, map, radius, shape + cols + rows, ... }  -> the scene's look
// The DM sets the scene's mood, weather, the room around the table and a map picture (checkLookChange in rules/hex).
export async function setLook(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const scene = await Scenes.getScene(Number(req.params.id));
    if (!scene) return res.status(404).json({ error: 'Scene not found' });
    const role = await Monsters.memberRole(scene.campaign_id, req.session.userId);
    if (role !== 'dm') return res.status(403).json({ error: 'You are not the DM' });
    const checked = checkLookChange(req.body);
    if ('error' in checked) return res.status(400).json({ error: checked.error });
    // a new size or shape (board shapes B2): nothing may be left outside it. Tokens must be moved first; painted hexes
    // beyond the new outline are dropped. Compared as outlines, so a radius sent to a rectangle board trims nothing.
    const board = boardOf(applyLookChange(scene.look, checked.change));
    if (JSON.stringify(board) !== JSON.stringify(boardOf(scene.look))) {
        const tokens = await Scenes.listTokens(scene.id);
        if (tokens.some((t) => !onBoard({ q: t.q, r: t.r }, board))) return res.status(400).json({ error: 'Move the tokens inside the new board first' });
        scene.terrain = keepOnBoard(scene.terrain, board);
        scene.surfaces = keepOnBoard(scene.surfaces, board);
        scene.features = keepOnBoard(scene.features, board);
        scene.explored = keepOnBoard(scene.explored, board);
        scene.look = { ...scene.look, heights: keepOnBoard(scene.look?.heights, board), cliffs: keepOnBoard(scene.look?.cliffs, board), roofs: keepOnBoard(scene.look?.roofs, board), wallTypes: keepOnBoard(scene.look?.wallTypes, board) };
        await Scenes.saveTerrain(scene.id, scene.terrain);
        await Scenes.saveSurfaces(scene.id, scene.surfaces);
        await Scenes.saveFeatures(scene.id, scene.features);
        await Scenes.saveExplored(scene.id, scene.explored);
    }
    scene.look = applyLookChange(scene.look, checked.change);      // a style switch (T1) changes only look.style
    await Scenes.saveLook(scene.id, scene.look);
    res.json(scene.look);
    await tellTable(req, scene.campaign_id, scene);
}

// POST /api/scenes/:id/fog/reset  (DM) -> 204. Forget what the party has seen: the whole map goes dark again.
export async function resetFog(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const scene = await Scenes.getScene(Number(req.params.id));
    if (!scene) return res.status(404).json({ error: 'Scene not found' });
    if (await Monsters.memberRole(scene.campaign_id, req.session.userId) !== 'dm') return res.status(403).json({ error: 'You are not the DM' });
    scene.explored = {};
    await Scenes.saveExplored(scene.id, {});
    res.status(204).end();
    await tellTable(req, scene.campaign_id, scene);
}

// ---- Overlays (spec: Overlays) ----

const MAX_OVERLAY_TURNS = 100;

// POST /api/scenes/:id/overlays  body { name?, area: { kind, at, sizeFt }, from?: { q, r }, turns?, countsTokenId? }
// overlay.add: anyone at the table. turns: count it down over that many of a creature's turns (a player's: their own
// character's; the DM picks whose). No turns = it stays until someone removes it.
export async function addOverlay(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const scene = await Scenes.getScene(Number(req.params.id));
    if (!scene) return res.status(404).json({ error: 'Scene not found' });
    const role = await Monsters.memberRole(scene.campaign_id, req.session.userId);
    if (!role) return res.status(404).json({ error: 'Scene not found' });

    const checked = checkArea(req.body?.area);
    if ('error' in checked) return res.status(400).json({ error: checked.error });
    const from = req.body?.from;
    if (from != null && !(isWholeNumber(from.q) && isWholeNumber(from.r))) return res.status(400).json({ error: 'from must be a hex (q and r)' });
    const name = (typeof req.body?.name === 'string' ? req.body.name.trim() : '').slice(0, 40) || checked.area.kind[0].toUpperCase() + checked.area.kind.slice(1);
    const turns = req.body?.turns == null ? null : Number(req.body.turns);
    if (turns !== null && !(isWholeNumber(turns) && turns >= 1 && turns <= MAX_OVERLAY_TURNS)) return res.status(400).json({ error: `turns must be 1 to ${MAX_OVERLAY_TURNS}` });

    // whose turns count it down: the DM may pick any token; a player's counts their own character's turns
    const rows = await Scenes.listTokens(scene.id);
    let countsTokenId = null;
    if (turns !== null) {
        if (role === 'dm') countsTokenId = rows.some((r) => r.id === req.body?.countsTokenId) ? req.body.countsTokenId : null;
        else countsTokenId = rows.find((r) => r.kind === 'character' && r.owner_id === req.session.userId)?.id ?? null;
    }
    await Scenes.addOverlay(scene.id, { name, ownerId: req.session.userId, shape: { area: checked.area, from: from ?? checked.area.at }, turnsLeft: turns, countsTokenId });
    res.status(201).json({ overlays: (await Scenes.listOverlays(scene.id)).map(overlayView) });
    await tellTable(req, scene.campaign_id, scene, PIECES);
}

// DELETE /api/overlays/:id  overlay.remove: whoever placed it, or the DM. The DM removing someone else's tells the feed.
export async function removeOverlay(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const overlay = await Scenes.getOverlay(Number(req.params.id));
    if (!overlay) return res.status(404).json({ error: 'Overlay not found' });
    const role = await Monsters.memberRole(overlay.campaign_id, req.session.userId);
    if (!role) return res.status(404).json({ error: 'Overlay not found' });
    const mine = overlay.owner_id === req.session.userId;
    if (!mine && role !== 'dm') return res.status(403).json({ error: 'Only whoever placed it, or the DM, can remove it' });
    await Scenes.removeOverlay(overlay.id);
    res.status(204).end();
    if (!mine) {
        const note = { id: `note-${Date.now()}`, at: Date.now(), title: `DM removed ${overlay.name}`, lines: [], area: null, outcomes: [], actorTokenId: null };
        req.app.get('io')?.to(`campaign:${overlay.campaign_id}`).emit('table-feed', note);
    }
    await tellTable(req, overlay.campaign_id, await Scenes.getScene(overlay.scene_id), PIECES);
}

// ---- The board library (map editor, DM only) and the live board (play session) ----

const MAX_BOARD_NAME = 60;
const boardName = (raw) => (typeof raw === 'string' ? raw.trim().slice(0, MAX_BOARD_NAME) : '');

// GET /api/campaigns/:id/scenes -> { scenes: [{ id, name, isActive, tokenCount }] }  (everyone: the session's selector)
export async function listBoards(req, res) {
    const campId = Number(req.params.id);
    if (!await roleIn(req, res, campId)) return;
    const rows = await Scenes.listScenes(campId);
    res.json({ scenes: rows.map((s) => ({ id: s.id, name: s.name, isActive: !!s.is_active, tokenCount: s.token_count })) });
}

// POST /api/campaigns/:id/scenes  body { name, copyFrom? } -> { id, name }   a new board (DM); it isn't live until chosen
export async function createBoard(req, res) {
    const campId = Number(req.params.id);
    const role = await roleIn(req, res, campId);
    if (!role) return;
    if (role !== 'dm') return res.status(403).json({ error: 'You are not the DM' });
    const name = boardName(req.body?.name);
    if (!name) return res.status(400).json({ error: 'Give the board a name' });
    const copyFrom = req.body?.copyFrom == null ? null : Number(req.body.copyFrom);
    if (copyFrom !== null && !Number.isInteger(copyFrom)) return res.status(400).json({ error: 'copyFrom must be a board id' });
    const made = await Scenes.createScene(campId, name, copyFrom);
    if (!made) return res.status(404).json({ error: 'Board to copy not found' });
    if (!await Scenes.activeSceneId(campId)) await Scenes.setActiveScene(campId, made.id);   // the first board is live at once
    res.status(201).json(made);
}

// A board and the DM check, for the routes below
async function dmBoard(req, res) {
    if (!req.session.userId) { res.status(401).json({ error: 'Not logged in' }); return null; }
    const scene = await Scenes.getScene(Number(req.params.id));
    if (!scene) { res.status(404).json({ error: 'Board not found' }); return null; }
    if (await Monsters.memberRole(scene.campaign_id, req.session.userId) !== 'dm') { res.status(403).json({ error: 'You are not the DM' }); return null; }
    return scene;
}

// GET /api/scenes/:id/edit -> the scene answer for that board, whether or not it's live (the map editor)
export async function editBoard(req, res) {
    const scene = await dmBoard(req, res);
    if (!scene) return;
    res.json({ ...(await sceneAnswer(scene.campaign_id, 'dm', req.session.userId, scene)), isLive: await Scenes.activeSceneId(scene.campaign_id) === scene.id });
}

// PATCH /api/scenes/:id  body { name } -> 204   rename a board
export async function renameBoard(req, res) {
    const scene = await dmBoard(req, res);
    if (!scene) return;
    const name = boardName(req.body?.name);
    if (!name) return res.status(400).json({ error: 'Give the board a name' });
    await Scenes.renameScene(scene.id, name);
    res.status(204).end();
}

// DELETE /api/scenes/:id -> 204   delete a board, with its tokens and shapes. The live board can't be deleted.
export async function deleteBoard(req, res) {
    const scene = await dmBoard(req, res);
    if (!scene) return;
    if (await Scenes.activeSceneId(scene.campaign_id) === scene.id) return res.status(400).json({ error: 'That board is being played: switch to another one first' });
    await Scenes.deleteScene(scene.id);
    res.status(204).end();
}

// PUT /api/campaigns/:id/active-scene  body { sceneId } -> 204   the DM switches the table to another board.
// Everyone's session loads the new board ('table-switch').
export async function setLiveBoard(req, res) {
    const campId = Number(req.params.id);
    const role = await roleIn(req, res, campId);
    if (!role) return;
    if (role !== 'dm') return res.status(403).json({ error: 'You are not the DM' });
    const scene = await Scenes.getScene(Number(req.body?.sceneId));
    if (!scene || scene.campaign_id !== campId) return res.status(404).json({ error: 'Board not found' });
    await Scenes.setActiveScene(campId, scene.id);
    res.status(204).end();
    req.app.get('io')?.to(`campaign:${campId}`).emit('table-switch', { campaignId: campId, sceneId: scene.id });
}
