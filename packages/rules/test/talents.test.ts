import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { CONDITIONS } from '../src/afflictions.ts';
import { TALENT_POOLS, TALENT_WHEN, ROLE_TIERS, CALLING_TIERS, ROLE_CAPSTONE_LEVEL, CALLING_CAPSTONE_LEVEL, talentSlots, talentChoices,
    pickedTalents, talentBonuses, weaponTalentBonus, talentUsesAt, checkTalentPicks, trimTalentChoices, talentPicksFrom, slotLabel, talentFeatures, checkTalentSwap, lastSwapLevel, changedTalentSlots, type Talent } from '../src/talents.ts';
import { roleGuideFor, callingGuideFor } from '../src/characterOptions.ts';
import { characterToCreature, type SheetData } from '../src/creature.ts';
import { rollToHit } from '../src/dice.ts';
import { fixedDice } from './helpers.ts';

const read = (file: string) => JSON.parse(fs.readFileSync(new URL(`../../content/source/${file}`, import.meta.url), 'utf8'));
const TALENTS = read('talents.json') as Talent[];
const ROLES = read('roles.json') as { key: string; levels: { features: { name: string }[] }[]; callings: { key: string; features?: { name: string }[] }[] }[];
// Core and signature feature names (a "more uses" talent may point at one)
const CORE_NAMES = new Set(ROLES.flatMap((r) => [...r.levels.flatMap((l) => l.features.map((f) => f.name)), ...r.callings.flatMap((c) => (c.features ?? []).map((f) => f.name))]));

const roleKeys = new Set(ROLES.map((r) => r.key));
const callingKeys = new Set(ROLES.flatMap((r) => r.callings.map((c) => c.key)));
const EFFECT_KEYS = ['armor', 'saves', 'speed', 'hit', 'damage', 'spell', 'hp_per_level', 'crit', 'resist', 'immune'];

test('every talent has a unique key and belongs to a real role or calling', () => {
    const keys = TALENTS.map((t) => t.key);
    assert.equal(new Set(keys).size, keys.length);
    for (const t of TALENTS) {
        assert.ok(roleKeys.has(t.owner) || callingKeys.has(t.owner), `${t.name}: unknown owner ${t.owner}`);
        assert.ok(TALENT_POOLS.includes(t.pool), `${t.name}: unknown pool ${t.pool}`);
        assert.ok(t.text.length > 0, `${t.name}: no text`);
    }
});

test('talent levels sit on a tier start (role 2/6/10/14, calling 3/7/11/15) and capstones at 20 / 19', () => {
    for (const t of TALENTS) {
        const isRole = roleKeys.has(t.owner);
        if (t.pool === 'style') assert.equal(t.level, 1, t.name);
        if (t.pool === 'talent') assert.ok((isRole ? ROLE_TIERS : CALLING_TIERS).includes(t.level), `${t.name}: level ${t.level}`);
        if (t.pool === 'capstone') assert.equal(t.level, isRole ? ROLE_CAPSTONE_LEVEL : CALLING_CAPSTONE_LEVEL, t.name);
    }
});

test('effects, conditions and use counters use words the game knows', () => {
    const names = new Set(TALENTS.map((t) => t.name));
    for (const t of TALENTS) {
        for (const k of Object.keys(t.effect ?? {})) assert.ok(EFFECT_KEYS.includes(k), `${t.name}: effect ${k}`);
        for (const c of t.effect?.immune ?? []) assert.ok((CONDITIONS as readonly string[]).includes(c), `${t.name}: condition ${c}`);
        if (t.when) assert.ok(TALENT_WHEN.includes(t.when), `${t.name}: when ${t.when}`);
        if (t.uses) {
            assert.ok(t.uses.count === 'proficiency' || t.uses.count > 0, t.name);
            assert.ok(['short', 'long'].includes(t.uses.rest), t.name);
        }
        // "more uses" must point at a core feature or another talent
        if (t.more_uses) assert.ok(CORE_NAMES.has(t.more_uses.feature) || names.has(t.more_uses.feature), `${t.name}: ${t.more_uses.feature}`);
    }
});

test('every role: enough choice at every level', () => {
    for (const role of ROLES) {
        const of = (owner: string, pool: string) => TALENTS.filter((t) => t.owner === owner && t.pool === pool);
        assert.ok(of(role.key, 'talent').length >= 27, `${role.key}: role pool`);
        assert.equal(of(role.key, 'capstone').length, 3, role.key);
        for (const c of role.callings) {
            assert.equal(of(c.key, 'talent').length, 12, c.key);
            assert.equal(of(c.key, 'capstone').length, 2, c.key);
        }
    }
});

test('the Warrior pilot: enough choice at every level', () => {
    const of = (owner: string, pool: string) => TALENTS.filter((t) => t.owner === owner && t.pool === pool);
    assert.equal(of('warrior', 'style').length, 9);
    assert.ok(of('warrior', 'talent').length >= 9 * 3, 'role pool should be about 3x its 9 picks');
    assert.equal(of('warrior', 'capstone').length, 3);
    for (const calling of ['path_of_the_reaper', 'path_of_revenge', 'path_of_the_hero']) {
        assert.equal(of(calling, 'talent').length, 12, calling);
        assert.equal(of(calling, 'capstone').length, 2, calling);
        // the first calling pick (level 3) always has 3 to choose from
        assert.equal(of(calling, 'talent').filter((t) => t.level === 3).length, 3, calling);
    }
});

// ---- T2 rules ----

const REAPER = 'path_of_the_reaper';
const byKey = (key: string) => TALENTS.find((t) => t.key === key)!;
const ids = (level: number, calling: string | null = REAPER, picks = {}) => talentSlots(TALENTS, 'warrior', calling, level, picks).map((s) => s.id);

test('talentSlots: a style at 1, role picks on even levels, calling picks on odd levels from 3, capstones at 19 and 20', () => {
    assert.deepEqual(ids(1), ['style']);
    assert.deepEqual(ids(2), ['style', 'role-2']);
    assert.deepEqual(ids(5), ['style', 'role-2', 'calling-3', 'role-4', 'calling-5']);
    assert.deepEqual(ids(3, null), ['style', 'role-2']);   // no calling chosen yet: no calling picks
    const at20 = ids(20);
    assert.equal(at20.filter((id) => id.startsWith('role-')).length, 10);     // 9 talents + the capstone
    assert.equal(at20.filter((id) => id.startsWith('calling-')).length, 9);   // 8 talents + the capstone
    assert.ok(at20.includes('calling-19') && at20.includes('role-20'));
    // a role with no talents written yet gets no picks
    assert.deepEqual(talentSlots(TALENTS, 'nobody', null, 10), []);
});

test('talentSlots: Second Style opens one more Fighting Style pick', () => {
    assert.ok(ids(2, null, { 'role-2': 'second_style' }).includes('extra-style'));
    assert.ok(!ids(2, null, { 'role-2': 'hardy' }).includes('extra-style'));
});

test('talentChoices: only reached tiers, the right pool, and nothing picked twice', () => {
    const slots = talentSlots(TALENTS, 'warrior', REAPER, 6);
    const role6 = slots.find((s) => s.id === 'role-6')!;
    const choices = talentChoices(TALENTS, role6, { 'role-2': 'hardy', 'role-6': 'iron_will' }, 6).map((t) => t.key);
    assert.ok(choices.includes('iron_will'), 'the slot keeps its own pick');
    assert.ok(!choices.includes('hardy'), 'picked in another slot');
    assert.ok(choices.includes('second_swing'), 'a lower tier is fine');
    assert.ok(!choices.includes('sever'), 'tier III opens at 10');
    assert.ok(!choices.includes('defense'), 'styles are their own pool');
    const calling3 = slots.find((s) => s.id === 'calling-3')!;
    assert.deepEqual(talentChoices(TALENTS, calling3, {}, 6).map((t) => t.key).sort(), ['bloodletter', 'deaths_ward', 'dread_visage']);
    assert.ok(talentChoices(TALENTS, calling3, {}, 7).some((t) => t.key === 'harvest'), 'calling tier II opens at 7');
});

test('talentBonuses: plain numbers add up; armour-only ones need the armour', () => {
    const picked = pickedTalents(TALENTS, { style: 'defense', 'role-2': 'thick_skin', 'role-4': 'hardy', 'role-6': 'iron_will', 'role-10': 'superior_critical', 'role-12': 'steel_body' });
    const none = talentBonuses(picked, { any: false, mediumOrHeavy: false });
    assert.equal(none.armor, 0);
    assert.equal(none.saves, 1);
    assert.equal(none.hpPerLevel, 1);
    assert.equal(none.critOn, 19);
    assert.deepEqual(none.resist, ['poison']);
    assert.deepEqual(none.immune, ['disease', 'bleed', 'weak']);
    assert.equal(talentBonuses(picked, { any: true, mediumOrHeavy: false }).armor, 1);   // Defense only
    assert.equal(talentBonuses(picked, { any: true, mediumOrHeavy: true }).armor, 2);    // + Thick Skin
});

test('weaponTalentBonus: Archery on ranged weapons, Dueling one-handed with the other hand empty', () => {
    const picked = [byKey('archery'), byKey('dueling')];
    assert.deepEqual(weaponTalentBonus(picked, { ranged: true, oneHanded: false, otherHandEmpty: true }), { hit: 2, damage: 0 });
    assert.deepEqual(weaponTalentBonus(picked, { ranged: false, oneHanded: true, otherHandEmpty: true }), { hit: 0, damage: 2 });
    assert.deepEqual(weaponTalentBonus(picked, { ranged: false, oneHanded: true, otherHandEmpty: false }), { hit: 0, damage: 0 });
});

test('talentUsesAt: proficiency, fixed counts and growth by level', () => {
    assert.equal(talentUsesAt(byKey('second_swing'), 5, 3), 3);
    assert.equal(talentUsesAt(byKey('indomitable'), 6, 3), 1);
    assert.equal(talentUsesAt(byKey('indomitable'), 13, 5), 2);
    assert.equal(talentUsesAt(byKey('indomitable'), 17, 6), 3);
    assert.equal(talentUsesAt(byKey('hardy'), 10, 4), null);
});

test('characterToCreature: picked talents change armour, saves, speed, weapons and crits', () => {
    const base: SheetData = {
        character: {
            id: 1, name: 'Brann', level: 10, max_hp: 80, current_hp: 80, str: 16, dex: 14, con: 14, spd: 0,
            spell_stat: 'str', class_name: 'Warrior', race_base_speed: 30, class_saving_throws: ['STR', 'CON'],
        },
        ownedArmor: [{ id: 1, name: 'Plate', is_equipped: true, armor_type: 'heavy', ac_bonus: 6, con_cap: 0 }],
        ownedWeapons: [{ id: 10, name: 'Longsword', is_equipped: true, category: 'melee', damage_dice: '1d8', properties: [] }],
    };
    const before = characterToCreature(base);
    const after = characterToCreature({ ...base, talents: pickedTalents(TALENTS, {
        style: 'dueling', 'role-2': 'thick_skin', 'role-4': 'fleet_footed', 'role-6': 'iron_will', 'role-10': 'superior_critical',
    }) });
    assert.equal(after.armorClass.value, before.armorClass.value + 1);   // Thick Skin in heavy armour
    assert.equal(after.speedFt, before.speedFt + 10);                     // Fleet Footed
    assert.equal(after.saves.str, before.saves.str! + 1);                 // Iron Will
    const sword = (c: typeof after) => c.actions.find((a) => a.name === 'Longsword')!;
    assert.equal(sword(after).dmgMod, sword(before).dmgMod + 2);          // Dueling: one sword, no shield
    assert.equal(sword(after).critOn, 19);                                // Superior Critical
    assert.equal(after.talents.length, 5);
});

test('rollToHit: a natural 19 crits only when critOn is 19', () => {
    assert.equal(rollToHit(0, fixedDice(19)).crit, false);
    assert.equal(rollToHit(0, fixedDice(19), null, 19).crit, true);
});

// ---- T3 saving picks ----

test('checkTalentPicks: keeps good picks as "talent:" entries and refuses wrong ones', () => {
    const ok = checkTalentPicks(TALENTS, 'warrior', REAPER, 6, { 'talent:style': ['defense'], 'talent:role-2': ['hardy'], 'talent:calling-3': ['bloodletter'], 'class:x': ['y'] });
    assert.deepEqual(ok, { choices: { 'talent:style': ['defense'], 'talent:role-2': ['hardy'], 'talent:calling-3': ['bloodletter'] } });
    assert.ok('error' in checkTalentPicks(TALENTS, 'warrior', REAPER, 6, { 'talent:role-8': ['hardy'] }), 'level 8 not reached');
    assert.ok('error' in checkTalentPicks(TALENTS, 'warrior', REAPER, 6, { 'talent:role-2': ['sever'] }), 'tier III at level 6');
    assert.ok('error' in checkTalentPicks(TALENTS, 'warrior', REAPER, 6, { 'talent:role-2': ['hardy'], 'talent:role-4': ['hardy'] }), 'twice');
    assert.ok('error' in checkTalentPicks(TALENTS, 'warrior', REAPER, 6, { 'talent:role-2': ['harvest'] }), "a calling's talent in a role pick");
    assert.ok('error' in checkTalentPicks(TALENTS, 'warrior', null, 6, { 'talent:calling-3': ['bloodletter'] }), 'no calling');
    assert.ok('error' in checkTalentPicks(TALENTS, 'warrior', null, 6, { 'talent:extra-style': ['archery'] }), 'no Second Style');
    assert.ok('choices' in checkTalentPicks(TALENTS, 'warrior', null, 6, { 'talent:role-2': ['second_style'], 'talent:extra-style': ['archery'] }));
});

test('trimTalentChoices: a lower level drops the picks above it (and Second Style takes its extra pick along)', () => {
    const saved = { 'class:warrior:Preferred Arms:1': ['Great', 'Reach'], 'talent:style': ['defense'], 'talent:role-2': ['hardy'],
        'talent:role-4': ['second_style'], 'talent:extra-style': ['archery'], 'talent:calling-3': ['bloodletter'] };
    assert.deepEqual(talentPicksFrom(trimTalentChoices(TALENTS, 'warrior', REAPER, 3, saved)), { style: 'defense', 'role-2': 'hardy', 'calling-3': 'bloodletter' });
    assert.deepEqual(trimTalentChoices(TALENTS, 'warrior', REAPER, 3, saved)['class:warrior:Preferred Arms:1'], ['Great', 'Reach']);
    assert.deepEqual(talentPicksFrom(trimTalentChoices(TALENTS, 'warrior', null, 2, saved)), { style: 'defense', 'role-2': 'hardy' });
});

test('slotLabel names each pick', () => {
    const slots = talentSlots(TALENTS, 'warrior', REAPER, 20, { 'role-2': 'second_style' });
    const label = (id: string) => slotLabel(slots.find((s) => s.id === id)!, 'warrior');
    assert.equal(label('style'), 'Level 1 · Fighting Style');
    assert.equal(label('extra-style'), 'Level 2 · Second Fighting Style');
    assert.equal(label('calling-3'), 'Level 3 · Calling talent');
    assert.equal(label('role-20'), 'Level 20 · Role capstone');
});

test('characterToCreature: Steel Body keeps Poisoned off', () => {
    const c = characterToCreature({
        character: { id: 1, name: 'Brann', level: 4, max_hp: 30, current_hp: 30, conditions: { disease: true, blind: true } },
        talents: [byKey('steel_body')],
    });
    assert.equal(c.conditions.disease, false);
    assert.equal(c.conditions.blind, true);
});

// ---- T4 on the sheet ----

test('talentFeatures: only talents with uses, with the count and rest at this level', () => {
    const rows = talentFeatures([byKey('hardy'), byKey('second_swing'), byKey('war_stride')], 9, 4);
    assert.deepEqual(rows.map((r) => [r.id, r.rest_uses, r.rest_lock]), [['second_swing', 4, 'long'], ['war_stride', 1, 'short']]);
});

test('characterToCreature: talent counters on the features, and Relentless adds an Action Surge use', () => {
    const c = characterToCreature({
        character: { id: 1, name: 'Brann', level: 14, max_hp: 100, current_hp: 100, rest_uses: { 'talent-second_swing': 2 } },
        actionFeatures: [{ id: 4030, source: 'class', name: 'Action Surge', rest_uses: 1, rest_lock: 'short', uses_scaling: [{ level: 17, uses: 2 }] }],
        talents: [byKey('second_swing'), byKey('relentless')],
    });
    const swing = c.features.find((f) => f.key === 'talent-second_swing')!;
    assert.deepEqual(swing.perRest, { max: 5, used: 2, left: 3, rest: 'long' });   // proficiency 5 at level 14
    assert.equal(c.features.find((f) => f.key === 'class-4030')!.perRest!.max, 2);  // 1 + Relentless
});

test('the role and calling guides list the talent picks', () => {
    const roles = read('roles.json');
    const warrior = roles.find((r: { key: string }) => r.key === 'warrior');
    const guide = roleGuideFor(warrior, TALENTS)!;
    const at = (lv: number) => guide.levels.find((l) => l.level === lv)?.features.map((f) => f.name) ?? [];
    assert.ok(at(2).includes('Role talent') && at(2).includes('Action Surge'));
    assert.ok(at(20).includes('Role capstone'));
    const reaper = warrior.callings.find((c: { key: string }) => c.key === REAPER);
    const cg = callingGuideFor(warrior, reaper.id, TALENTS)!;
    assert.deepEqual(cg.levels.find((l) => l.level === 3)!.features.map((f) => f.name), ['Reaping Swing', 'Calling talent']);
    assert.ok(cg.levels.find((l) => l.level === 19)!.features.some((f) => f.name === 'Calling capstone'));
});

// ---- T5 retraining ----

test('checkTalentSwap: new picks are free; one saved pick may change once per level', () => {
    const saved = { style: 'defense', 'role-2': 'hardy', 'role-4': 'iron_grip' };
    const slotsFor = (picks: Record<string, string>) => talentSlots(TALENTS, 'warrior', REAPER, 6, picks);
    const swap = (next: Record<string, string>, lastSwap = 0) => checkTalentSwap(saved, next, slotsFor(next), 6, lastSwap);
    assert.deepEqual(swap({ ...saved, 'role-6': 'iron_will', 'calling-3': 'bloodletter' }), { swapped: false });   // only new picks
    assert.deepEqual(swap({ ...saved, 'role-2': 'sweep', 'role-6': 'iron_will' }), { swapped: true });
    assert.ok('error' in swap({ ...saved, 'role-2': 'sweep', 'role-4': 'spotter' }), 'two swaps at once');
    assert.ok('error' in swap({ ...saved, 'role-2': 'sweep' }, 6), 'already swapped at this level');
    assert.deepEqual(swap({ ...saved, 'role-2': 'sweep' }, 5), { swapped: true });   // swapped at 5, now 6
});

test('changedTalentSlots: a pick that closes with the swap does not count twice', () => {
    const saved = { 'role-2': 'second_style', 'extra-style': 'archery' };
    const next = { 'role-2': 'hardy' };
    assert.deepEqual(changedTalentSlots(saved, next, talentSlots(TALENTS, 'warrior', null, 6, next)), ['role-2']);
});

test('lastSwapLevel reads the swap marker', () => {
    assert.equal(lastSwapLevel({ 'talent-swap': ['7'] }), 7);
    assert.equal(lastSwapLevel({}), 0);
    assert.equal(lastSwapLevel(null), 0);
    assert.deepEqual(talentPicksFrom({ 'talent-swap': ['7'], 'talent:style': ['defense'] }), { style: 'defense' });
});

// ---- T7 shared pieces: spell bonus, shield / unarmored, Pact Magic ----

test('talentBonuses: spell bonus, and shield / unarmored talents', () => {
    const fake = (when: Talent['when'], effect: Talent['effect']): Talent => ({ key: `k${when}`, name: 'x', owner: 'warrior', pool: 'talent', level: 2, text: 'x', effect, when });
    const picked = [fake(undefined, { spell: 1 }), fake('shield', { armor: 1 }), fake('unarmored', { armor: 2 })];
    assert.equal(talentBonuses(picked, { any: false, mediumOrHeavy: false }).spell, 1);
    assert.equal(talentBonuses(picked, { any: false, mediumOrHeavy: false }).armor, 2);              // no armour, no shield
    assert.equal(talentBonuses(picked, { any: true, mediumOrHeavy: false, shield: true }).armor, 1); // armour and a shield
});
