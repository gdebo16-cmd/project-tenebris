// The unified character form (R4): one draft row per new character, one save per tab.
//
//   POST /api/characters                  create a draft from the header { name, level, portrait_url }  -> { id }
//   GET  /api/characters/:id/form         everything the form shows, plus the choices it may offer
//   PUT  /api/characters/:id/form/:tab    check and save one tab
//   POST /api/characters/:id/finish       check every tab is done, roll starting HP, stop being a draft
//
// The rules live in @tenebris/rules (characterOptions + characterForm); this file is the glue.
import { characterOptions } from '@tenebris/rules/characterOptions';
import { checkHeader, checkPersonalityTab, checkRoleTab, checkSpeciesTab, checkStatRollBody, checkTraitsTab, clearedCalling, emptyStatRolls, keepUnrelatedChoices, leveledMaxHp, missingForFinish, readStatRolls, rerollAllowed, scoreFromRolls, startingHp, writeRoll, FORM_TABS, STAT_COLUMNS } from '@tenebris/rules/characterForm';
import { CALLING_LEVEL } from '@tenebris/rules/characterOptions';
import { checkGearTab, defaultGear, gearChoices } from '@tenebris/rules/gear';
import { checkMoneyPreset, moneyPresetOf, purseOf, MONEY_PRESETS } from '@tenebris/rules/money';
import { roll4d6DropLowest, rollDice } from '@tenebris/rules/dice';
import { rng } from '../dice.js';
import formPack from '../models/formPack.js';
import { getRole, getCalling, hitDieSides } from '../models/content.js';
import { trimTalentChoices, talentPicksFrom, talentSlots, checkTalentSwap, lastSwapLevel, TALENT_SWAP_KEY } from '@tenebris/rules/talents';
import * as Form from '../models/characterFormModel.js';
import * as Characters from '../models/characterModel.js';

// The tabs that can be saved so far. Each later slice (R4.5-R4.8) adds its check here.
const TAB_CHECKS = {
    header: (_options, body, ch) => checkHeader(body, ch?.level),
    species: (options, body) => checkSpeciesTab(options, body),
    role: (options, body) => checkRoleTab(options, body),
    traits: (options, body, ch) => checkTraitsTab(options, ch.stat_rolls, body),
    personality: (options, body) => checkPersonalityTab(options, body),
};

// Sub-species are stored as the species id; the form wants the top-level species and the sub-species apart
function splitSpecies(speciesId) {
    const row = formPack.species.find((s) => s.id === speciesId);
    if (!row) return { species_id: null, subspecies_id: null };
    return row.parent_id == null
        ? { species_id: row.id, subspecies_id: null }
        : { species_id: row.parent_id, subspecies_id: row.id };
}

// The choices for this character's current picks (level and role decide callings, skills, gifts)
function optionsFor(ch) {
    return characterOptions(formPack, {
        level: ch.level ?? 1,
        species_id: splitSpecies(ch.species_id).species_id ?? undefined,
        role_id: ch.role_id ?? undefined,
        calling_id: ch.calling_id ?? undefined,
    });
}

// The role tab is checked against the role and calling in this save, not the ones already stored.
// Otherwise the first save would see an empty calling list.
function optionsForSave(ch, tab, body) {
    if (tab !== 'role' || !body || typeof body !== 'object') return optionsFor(ch);
    const roleId = Number(body.role_id);
    const rawCalling = body.calling_id;
    const callingId = rawCalling == null || rawCalling === '' ? undefined : Number(rawCalling);
    return characterOptions(formPack, {
        level: ch.level ?? 1,
        species_id: splitSpecies(ch.species_id).species_id ?? undefined,
        role_id: Number.isInteger(roleId) ? roleId : undefined,
        calling_id: Number.isInteger(callingId) ? callingId : undefined,
    });
}

// Retraining (talents T5): a finished character may change one saved talent per level. New picks are free, and so
// is a new role (that's a rebuild). A new calling's picks are new, so only the old ones the save keeps are compared.
function talentSwapFor(ch, values) {
    if (Number(ch.role_id) !== Number(values.role_id)) return { swapped: false };
    const level = Number(ch.level) || 1;
    const role = getRole(values.role_id);
    const calling = level >= CALLING_LEVEL ? getCalling(role, values.calling_id) : undefined;
    const callingChanged = Number(ch.calling_id) !== Number(values.calling_id);
    const saved = Object.fromEntries(Object.entries(talentPicksFrom(ch.feature_choices))
        .filter(([slot]) => !(callingChanged && slot.startsWith('calling-'))));
    const next = talentPicksFrom(values.feature_choices);
    const slots = talentSlots(formPack.talents ?? [], role?.key ?? '', calling?.key ?? null, level, next);
    return checkTalentSwap(saved, next, slots, level, lastSwapLevel(ch.feature_choices));
}

// Every :id route starts here. Answers the character, or sends the error and answers null.
async function loadOwnCharacter(req, res) {
    if (!req.session.userId) {
        res.status(401).json({ error: 'Not logged in' });
        return null;
    }
    const id = Number(req.params.id);
    const ch = Number.isInteger(id) ? await Form.getFormCharacter(id) : undefined;
    if (!ch) {
        res.status(404).json({ error: 'Character not found' });
        return null;
    }
    // Only the owner for now; the DM gets edit rights with the sheet permissions in R5
    if (Number(ch.user_id) !== Number(req.session.userId)) {
        res.status(403).json({ error: "That isn't your character" });
        return null;
    }
    return ch;
}

// Rolls, where they were placed, and the bonuses. Scores are the columns the server wrote.
function traitsView(ch) {
    const state = readStatRolls(ch.stat_rolls);
    const scores = {};
    for (const stat of STAT_COLUMNS) scores[stat] = ch[stat] ?? null;
    return {
        rolls: state.rolls,
        placement: state.placement,
        gifts: state.gifts,
        plus2: ch.plus2_stat ?? null,
        plus1: ch.plus1_stat ?? null,
        scores,
    };
}

// Role proficiencies and the common gear lists. Callings are not added (see gear.ts).
function gearView(ch, owned) {
    const choices = gearChoices(formPack, getRole(ch.role_id));
    return {
        // Default money: which preset the coins match (null = none picked yet); only a draft may pick
        money_preset: moneyPresetOf(purseOf(ch)),
        purse: purseOf(ch),
        can_pick_money: Boolean(ch.is_draft),
        weapon_id: owned.weapon_id,
        armor_id: owned.armor_id,
        item_ids: owned.item_ids,
        proficiencies: choices.proficiencies,
        weapons: choices.weapons,
        armor: choices.armor,
        items: choices.items,
    };
}

// What GET /form answers, grouped the way the form's tabs are
async function formView(ch) {
    const owned = await Form.getFormGear(ch.id);
    return {
        id: ch.id,
        is_draft: ch.is_draft,
        header: { name: ch.name, level: ch.level, portrait_url: ch.portrait_url },
        species: { ...splitSpecies(ch.species_id), size_id: ch.size_id, variant: ch.variant, eye_color: ch.eye_color, look_description: ch.look_description },
        role: {
            role_id: ch.role_id,
            calling_id: ch.calling_id,
            skill_proficiencies: ch.skill_proficiencies ?? [],
            feature_choices: ch.feature_choices ?? {},
        },
        traits: traitsView(ch),
        personality: {
            alignment_code: ch.alignment_code ?? null,
            upbringing_id: ch.upbringing_id ?? null,
            lifestyle_id: ch.lifestyle_id ?? null,
            outlook_id: ch.outlook_id ?? null,
            upbringing_state: ch.upbringing_state ?? null,
            lifestyle_state: ch.lifestyle_state ?? null,
            outlook_state: ch.outlook_state ?? null,
        },
        gear: gearView(ch, owned),
        missing: missingForFinish(ch),
        options: optionsFor(ch),
    };
}

export async function createDraft(req, res) {
    if (!req.session.userId) return res.status(401).json({ error: 'Not logged in' });
    const checked = checkHeader(req.body);
    if ('error' in checked) return res.status(400).json({ error: checked.error });
    const id = await Form.createDraft(req.session.userId, checked.values);
    res.status(201).json({ id });
}

export async function getForm(req, res) {
    const ch = await loadOwnCharacter(req, res);
    if (!ch) return;
    res.json(await formView(ch));
}

export async function saveTab(req, res) {
    const ch = await loadOwnCharacter(req, res);
    if (!ch) return;

    const tab = req.params.tab;
    if (!FORM_TABS.includes(tab)) return res.status(404).json({ error: `There is no "${tab}" tab` });
    if (tab === 'gear') return saveGear(ch, req, res);
    const check = TAB_CHECKS[tab];
    if (!check) return res.status(400).json({ error: `The ${tab} tab can't be saved yet` });

    const options = optionsForSave(ch, tab, req.body);
    const checked = check(options, req.body, ch);
    if ('error' in checked) return res.status(400).json({ error: checked.error });

    // A finished character's level change recomputes the stored base max. Current HP is clamped, not refilled.
    // Drafts have no HP until finish, so a draft's level is only a number.
    if (!ch.is_draft && tab === 'header' && checked.values.level !== undefined && Number(checked.values.level) !== Number(ch.level)) {
        const info = await Characters.getLevelInfo(ch.id, req.session.userId);
        if (!info) return res.status(404).json({ error: 'Character not found' });
        const newMax = leveledMaxHp(
            Number(info.hitpoint_die) || 0,
            Number(info.con),
            Number(info.level) || 1,
            Number(info.max_hp),
            Number(checked.values.level),
        );
        await Characters.updateLevel(ch.id, req.session.userId, Number(checked.values.level), newMax);
    }

    // Endurance changes the CON mod inside the level-1 HP and inside every later gain.
    if (!ch.is_draft && tab === 'traits' && checked.values.con !== undefined && Number(checked.values.con) !== Number(ch.con)) {
        const info = await Characters.getLevelInfo(ch.id, req.session.userId);
        if (!info) return res.status(404).json({ error: 'Character not found' });
        const newMax = leveledMaxHp(
            Number(info.hitpoint_die) || 0,
            Number(info.con),
            Number(info.level) || 1,
            Number(info.max_hp),
            Number(info.level) || 1,
            Number(checked.values.con),
        );
        await Characters.updateLevel(ch.id, req.session.userId, Number(info.level) || 1, newMax);
    }

    // The server decides: below level 3 the calling is gone, even if the browser still sends one on the header.
    if (tab === 'header' && Number(checked.values.level) < CALLING_LEVEL) {
        Object.assign(checked.values, clearedCalling(ch.feature_choices));
    }
    // A level change keeps only the talent picks the new level has (and the calling's from level 3)
    if (tab === 'header' && checked.values.level !== undefined) {
        const level = Number(checked.values.level);
        const role = getRole(ch.role_id);
        const calling = level >= CALLING_LEVEL ? getCalling(role, ch.calling_id) : undefined;
        checked.values.feature_choices = trimTalentChoices(formPack.talents ?? [], role?.key, calling?.key ?? null, level,
            checked.values.feature_choices ?? ch.feature_choices);
    }
    if (tab === 'role') {
        const roleChanged = Number(ch.role_id) !== Number(checked.values.role_id);
        checked.values.feature_choices = keepUnrelatedChoices(ch.feature_choices, checked.values.feature_choices, options.features, roleChanged);
        if (!ch.is_draft) {
            const swap = talentSwapFor(ch, checked.values);
            if ('error' in swap) return res.status(400).json({ error: swap.error });
            if (swap.swapped) checked.values.feature_choices[TALENT_SWAP_KEY] = [String(ch.level)];
        }
    }

    await Form.updateCharacterFields(ch.id, checked.values);
    res.json(await formView(await Form.getFormCharacter(ch.id)));
}

// Default money: a draft's coins become the preset's coins (all five columns). A finished character's money
// only changes on the sheet, so this refuses.
async function writeMoneyPreset(ch, key) {
    if (!ch.is_draft) return { error: 'Money is set when the character is made. Change it on the sheet.' };
    await Form.updateCharacterFields(ch.id, { ...MONEY_PRESETS[key].purse });
    return {};
}

// Writes the kit, and the default money when a preset is sent. Gear rows are not character columns.
async function saveGear(ch, req, res) {
    if (!ch.role_id) return res.status(400).json({ error: 'Pick a role first' });

    const choices = gearChoices(formPack, getRole(ch.role_id));
    const checked = checkGearTab(choices, req.body);
    if ('error' in checked) return res.status(400).json({ error: checked.error });

    if (checked.money_preset) {
        const wrote = await writeMoneyPreset(ch, checked.money_preset);
        if ('error' in wrote) return res.status(400).json({ error: wrote.error });
    }
    await Form.replaceFormGear(ch.id, checked);
    res.json(await formView(await Form.getFormCharacter(ch.id)));
}

// POST /api/characters/:id/form/gear/default — the role's first proficient weapon and armor. This tab only.
export async function defaultGearFor(req, res) {
    const ch = await loadOwnCharacter(req, res);
    if (!ch) return;
    if (!ch.role_id) return res.status(400).json({ error: 'Pick a role first' });

    const picked = defaultGear(gearChoices(formPack, getRole(ch.role_id)));
    if ('error' in picked) return res.status(400).json({ error: picked.error });

    await Form.replaceFormGear(ch.id, { ...picked, item_ids: [] });
    res.json(await formView(await Form.getFormCharacter(ch.id)));
}

// POST /api/characters/:id/stat-rolls
// { index: 0..7 } rolls one 4d6-drop-lowest. { reset: 'placements' | 'rolls' } clears placement or every roll.
export async function rollStat(req, res) {
    const ch = await loadOwnCharacter(req, res);
    if (!ch) return;

    const request = checkStatRollBody(req.body);
    if ('error' in request) return res.status(400).json({ error: request.error });

    // Rolling again, and clearing the dice, are rerolls. Moving a roll to another stat is not.
    const reroll = 'index' in request || request.reset === 'rolls';
    if (reroll) {
        const allowed = rerollAllowed(Boolean(ch.is_draft));
        if ('error' in allowed) return res.status(400).json({ error: allowed.error });
    }

    let state = readStatRolls(ch.stat_rolls);
    const values = {};
    if ('index' in request) {
        state = writeRoll(state, request.index, roll4d6DropLowest(rng));
        for (const stat of STAT_COLUMNS) {
            if (state.placement[stat] === request.index) values[stat] = scoreFromRolls(state, stat, ch.plus2_stat, ch.plus1_stat);
        }
    } else if (request.reset === 'placements') {
        state = { ...state, placement: {} };
        for (const stat of STAT_COLUMNS) values[stat] = null;
    } else {
        state = { ...emptyStatRolls(), gifts: state.gifts };
        for (const stat of STAT_COLUMNS) values[stat] = null;
    }
    values.stat_rolls = state;
    await Form.updateCharacterFields(ch.id, values);
    res.json(await formView(await Form.getFormCharacter(ch.id)));
}

// POST /api/characters/:id/finish   body (optional): { money_preset } — the default money picked but not saved yet
export async function finish(req, res) {
    let ch = await loadOwnCharacter(req, res);
    if (!ch) return;
    if (!ch.is_draft) return res.status(400).json({ error: 'This character is already finished' });

    const rawPreset = req.body?.money_preset;
    if (rawPreset != null && rawPreset !== '') {
        const preset = checkMoneyPreset(rawPreset);
        if ('error' in preset) return res.status(400).json({ error: preset.error });
        await writeMoneyPreset(ch, preset.key);
        ch = await Form.getFormCharacter(ch.id);
    }

    const missing = missingForFinish(ch);
    if (missing.length > 0) return res.status(400).json({ error: 'Some tabs are not done yet', missing });

    const sides = hitDieSides(getRole(ch.role_id)?.hit_die);
    if (!sides) return res.status(400).json({ error: 'That role has no hit die' });
    const firstRoll = rollDice(`1d${sides}`, rng).total;   // the server rolls, as always
    await Form.finishCharacter(ch, startingHp(sides, ch.con, ch.level, firstRoll));
    res.json({ id: ch.id });
}
