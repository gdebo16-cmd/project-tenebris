import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { characterToCreature, type SheetData, type SheetItem } from '../src/creature.ts';
import { useItem, boostsFrom, activePotions, wornText, checkUseItemRequest, boostKey } from '../src/items.ts';
import { scrollSpellRoll, takeRest } from '../src/sheetState.ts';
import { CONDITIONS } from '../src/afflictions.ts';
import { fixedDice } from './helpers.ts';

const ITEMS = JSON.parse(fs.readFileSync(new URL('../../content/source/items.json', import.meta.url), 'utf8')) as SheetItem[];
const item = (name: string, extra: Partial<SheetItem> = {}): SheetItem => {
    const found = ITEMS.find((i) => i.name === name);
    if (!found) throw new Error(`No item called ${name}`);
    return { ...found, quantity: 1, ...extra };
};

const sword = { id: 301, name: 'Longsword', category: 'melee', damage_dice: '1d8', properties: ['versatile'], is_equipped: true };
const make = (items: SheetItem[] = [], extra: Partial<SheetData['character']> = {}): SheetData => ({
    character: {
        id: 1, name: 'Vex', level: 10, max_hp: 40, current_hp: 20,
        str: 14, dex: 14, con: 12, int: 16, wis: 10, cha: 12, spd: 10, luc: 10, race_base_speed: 30,
        spell_stat: 'str', casting_stat: 'int', class_name: 'Mage', spell_slots: [4, 3, 2],
        ...extra,
    },
    ownedWeapons: [sword],
    ownedItems: items,
});

test('every item has a known tier, a level that matches it, and a use or a worn bonus where it should', () => {
    const LEVEL: Record<string, number> = { Common: 1, Magical: 5, Arcane: 10, Mythical: 15, 'Object of Power': 20 };
    for (const i of ITEMS) {
        assert.equal(i.level, LEVEL[String(i.rarity)], `${i.name}: level`);
        if (i.item_category === 'magical_item') assert.ok(i.worn, `${i.name}: a magic item adds something while worn`);
        if (i.item_category === 'potion' || i.item_category === 'spell_scroll') assert.ok(i.use && i.consumable, `${i.name}: can be used`);
        const cure = (i.use as { cure?: string[] } | null)?.cure ?? [];
        for (const c of cure) assert.ok((CONDITIONS as readonly string[]).includes(c), `${i.name}: ${c} is a condition`);
    }
    assert.equal(new Set(ITEMS.map((i) => i.id)).size, ITEMS.length, 'ids are unique');
});

test('worn magic items add their bonuses to the sheet only while equipped', () => {
    const bare = characterToCreature(make());
    const ring = item('Arcane Ring of Protection', { is_equipped: true });          // +2 armour
    const amulet = item('Magical Amulet of Warding', { is_equipped: true });         // +1 saves
    const boots = item('Mythical Boots of Striding', { is_equipped: true });         // +15 ft
    const gloves = item('Magical Gauntlets of Striking', { is_equipped: true });     // +1 to hit
    const c = characterToCreature(make([ring, amulet, boots, gloves, item('Ring of Fire Ward')]));   // the fire ring isn't equipped

    assert.equal(c.armorClass.value, bare.armorClass.value + 2);
    assert.equal(c.saves.dex, (bare.saves.dex ?? 0) + 1);
    assert.equal(c.speedFt, Math.round((30 + 10 + 15) / 2));   // (species 30 + Speed 10 + boots 15) at half HP
    assert.equal(c.actions[0].hit, bare.actions[0].hit + 1);
    assert.equal(c.actions[0].dmgMod, bare.actions[0].dmgMod);
    assert.deepEqual(c.armorClass.resist, []);

    const power = characterToCreature(make([item('Heartstone of Passage', { is_equipped: true })]));
    assert.equal(power.spellcasting.toHit, bare.spellcasting.toHit + 3);
    assert.equal(power.spellcasting.saveDc, bare.spellcasting.saveDc + 3);
    assert.deepEqual(power.armorClass.resist, ['radiant']);
});

test('a Healing Potion heals its dice; Phoenix Draught heals to full and ends conditions', () => {
    const c = characterToCreature(make([], { conditions: { bleed: true, blind: true } }));
    assert.deepEqual(useItem(c, item('Healing Potion'), fixedDice(3, 4)), { text: 'Vex drinks Healing Potion: heals 9 HP.', heal: 9, conditions: undefined });
    const phoenix = useItem(c, item('Phoenix Draught'), fixedDice());
    assert.ok(!('error' in phoenix));
    assert.equal(phoenix.heal, 20);
    assert.equal(phoenix.conditions?.bleed, false);
    assert.equal(phoenix.conditions?.blind, false);
});

test('an Antidote ends Poisoned (and does nothing to what it does not cure)', () => {
    const c = characterToCreature(make([], { conditions: { disease: true, blind: true } }));
    const r = useItem(c, item('Antidote'), fixedDice());
    assert.ok(!('error' in r));
    assert.equal(r.text, 'Vex drinks Antidote: no longer Poisoned.');
    assert.deepEqual(r.conditions, { disease: false, blind: true });
});

test('a Mana Potion gives back the highest spent slot it can, and refuses when none is spent', () => {
    const c = characterToCreature(make([], { used_slots: { 1: 2, 2: 1, 3: 1 } }));
    const r = useItem(c, item('Magical Mana Potion'), fixedDice());    // up to level 2
    assert.ok(!('error' in r));
    assert.deepEqual(r.usedSlots, { 1: 2, 2: 0, 3: 1 });
    const none = characterToCreature(make([], { used_slots: { 3: 1 } }));
    assert.ok('error' in useItem(none, item('Mana Potion'), fixedDice()));
});

test('boost potions last until the next rest, and a weaker one never undoes a stronger one', () => {
    const c = characterToCreature(make());
    const r = useItem(c, item('Arcane Strength Potion'), fixedDice());   // +3
    assert.ok(!('error' in r));
    assert.deepEqual(r.restUses, { [boostKey('strength')]: 3 });

    const boosted = characterToCreature(make([], { rest_uses: r.restUses }));
    assert.equal(boosted.actions[0].hit, c.actions[0].hit + 3);
    assert.equal(boosted.actions[0].dmgMod, c.actions[0].dmgMod + 3);
    assert.deepEqual(activePotions(boosted.restUses), [{ kind: 'strength', strength: 3 }]);

    const weaker = useItem(boosted, item('Strength Potion'), fixedDice());
    assert.ok(!('error' in weaker));
    assert.equal(weaker.restUses?.[boostKey('strength')], 3);

    // a short rest clears it (it keeps only rune and Body Magic uses)
    const rested = takeRest('short', { hp: c.hp, usedSlots: {}, conditions: {}, exhaustion: 0, restUses: r.restUses!, features: [] }, fixedDice(1));
    assert.deepEqual(rested.restUses, {});
});

test('Blade Poison adds poison dice to every weapon hit until the next rest', () => {
    const c = characterToCreature(make([], { rest_uses: { [boostKey('venom')]: 2 } }));
    assert.deepEqual(c.actions[0].riders, [{ name: 'Blade Poison', dice: '1d6', type: 'poison' }]);
    assert.deepEqual(boostsFrom([], { [boostKey('venom')]: 2 }).venom, '1d6');
});

test('a bomb rolls its damage once and says who rolls against what', () => {
    const c = characterToCreature(make());
    const r = useItem(c, item('Fire Bomb'), fixedDice(3, 5));   // 2d6
    assert.deepEqual(r, { text: 'Vex throws Fire Bomb! 8 fire damage to everyone within 10 ft: each makes a Precision roll against 12, half damage on a success.' });
});

test('a scroll casts its spell with the reader\'s own numbers and rolls the damage too', () => {
    const c = characterToCreature(make());
    const spell = { id: 25, name: 'Phoenix Fan', base_level: 1, opponent_save_roll: 'DEX', base_damage_dice: '2d6' };
    const r = useItem(c, item('Scroll of Phoenix Fan'), fixedDice(2, 6), { spell, roll: scrollSpellRoll });
    assert.deepEqual(r, { text: `Vex reads Scroll of Phoenix Fan! Phoenix Fan (level 1): Target makes a Precision roll against ${c.spellcasting.saveDc}. Damage: 8.` });
});

test('only potions, bombs and scrolls can be used, and only while you have one', () => {
    const c = characterToCreature(make());
    assert.ok('error' in useItem(c, item('Magical Ring of Protection'), fixedDice()));
    assert.ok('error' in useItem(c, item('Healing Potion', { quantity: 0 }), fixedDice()));
    assert.deepEqual(checkUseItemRequest({ itemId: 5 }), { itemId: 5 });
    assert.ok('error' in checkUseItemRequest({ itemId: 'x' }));
});

test('worn text says what an item adds', () => {
    assert.equal(wornText({ armor: 1 }), '+1 armour');
    assert.equal(wornText({ hit: 3, damage: 3 }), '+3 weapon to-hit and damage');
    assert.equal(wornText({ saves: 3, resist: ['necrotic', 'poison'] }), '+3 to every saving throw, resists necrotic, poison');
});
