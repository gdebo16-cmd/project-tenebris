// Death rolls from the sheet (board actions BA6, spec: docs/specs/board-actions.md). Gabriel (2026-12-02): "Death saves
// are supposed to appear in the health block in character sheet when a health bar hits zero. Tracked by 3 red and 3
// green boxes that check on success or failure. 1 roll on every turn following hitting 0 health."
// The roll itself is the rules' (A2b-3, rollCondition 'death' in @tenebris/rules/afflictions): 10 or more a success,
// a natural 20 two, a natural 1 two failures; 3 successes: back up at 1 HP; 3 failures: dead.
// In a fight it is made on the character's own turn, once (the turn record's deathRolled mark); out of a fight, any time.
import { characterToCreature } from '@tenebris/rules/creature';
import { rollCondition } from '@tenebris/rules/afflictions';
import { initiativeOf, currentKey } from '@tenebris/rules/initiative';
import { useOf } from '@tenebris/rules/turns';
import * as Characters from '../models/characterModel.js';
import * as Scenes from '../models/sceneModel.js';
import * as Dm from '../models/dmModel.js';
import { editorOf, loadSheetData } from './sheetController.js';
import { tellTablesAbout, tellTurns } from './tableNews.js';
import { sendPlainFeed } from './tableActController.js';
import { rng } from '../dice.js';

// POST /api/sheets/character/:id/death-roll  -> { text }   (the owner, or the campaign's DM)
export async function deathRollRoute(req, res) {
    const who = await editorOf(req, res);
    if (!who) return;
    const { charId, ownerId } = who;
    const data = await loadSheetData(charId, ownerId);
    if (!data) return res.status(404).json({ error: 'Character not found' });
    const creature = characterToCreature(data);
    const key = `character:${charId}`;

    // In a fight it is in (a tale where it stands on the board in play), only on its own turn, once. A character in two
    // running fights at once (rare: two tales) rolls if any of them allows it, and that one is marked (Gabriel,
    // 2026-12-03: "Any that allows it"); refused only when it is in a fight and none allows it.
    let rolled = null;
    let refusal = null;
    const fights = [];
    for (const campId of await Dm.campaignsWithCharacter(charId)) {
        const scene = await Scenes.activeScene(campId);
        if (!scene || !(await Scenes.listTokens(scene.id)).some((r) => r.character_id === charId)) continue;
        const out = await Dm.withTurnOrder(campId, async (raw) => {
            const now = initiativeOf(raw);
            if (!now || !now.order.some((e) => `${e.kind}:${e.id}` === key)) return {};
            const use = useOf(now.uses, key);
            if (currentKey(now) !== key) return { refused: `${creature.name} makes its death roll on its own turn` };
            if (use.deathRolled) return { refused: 'The death roll is already made this turn' };
            rolled ??= rollCondition(creature, 'death', rng);
            if ('error' in rolled) return { error: rolled.error };
            return { initiative: { ...now, uses: { ...now.uses, [key]: { ...use, deathRolled: true } } } };
        });
        if (out.error) return res.status(400).json({ error: out.error });
        if (out.refused) refusal ??= out.refused;
        if (out.initiative) fights.push({ campId, initiative: out.initiative });
    }
    if (!rolled && refusal) return res.status(400).json({ error: refusal });
    rolled ??= rollCondition(creature, 'death', rng);              // no fight: any time
    if ('error' in rolled) return res.status(400).json({ error: rolled.error });

    if (rolled.conditions) await Characters.updateSheetState(charId, ownerId, { conditions: rolled.conditions });
    if (rolled.setHp) await Characters.changeHp(charId, ownerId, rolled.setHp);        // three successes: up at 1 HP
    res.json({ text: rolled.line });

    // the table hears it: the feed line, the turn record, and the token's health
    const io = req.app.get('io');
    for (const f of fights) tellTurns(io, f.campId, f.initiative);
    for (const scene of await Scenes.scenesWith({ characterId: charId })) {
        const rows = await Scenes.listTokens(scene.id);
        const token = rows.find((r) => r.character_id === charId);
        if (token) await sendPlainFeed(io, token, scene, rows, `${creature.name}: death roll`, [rolled.line]);
    }
    await tellTablesAbout(req, { characterId: charId });
}
