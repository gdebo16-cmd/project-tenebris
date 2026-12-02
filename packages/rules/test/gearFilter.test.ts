import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { filterGear, gearOptions, gearType, EMPTY_GEAR_FILTER } from '../src/gearFilter.ts';

const pack = (name: string) => JSON.parse(fs.readFileSync(new URL(`../../content/source/${name}.json`, import.meta.url), 'utf8'));
const ITEMS = pack('items');
const ARMOR = pack('armor');
const names = (groups: [string, { name: string }[]][]) => groups.map(([t, rows]) => [t, rows.map((r) => r.name)]);

test('armour is grouped Light, Medium, Heavy, Shields, best first inside each', () => {
    const groups = filterGear('armor', ARMOR, EMPTY_GEAR_FILTER);
    assert.deepEqual(groups.map(([t]) => t), ['Light', 'Medium', 'Heavy', 'Shields']);
    const light = groups[0][1].map((a: { name: string }) => a.name);
    assert.equal(light[0], 'Nightweave Leather');       // MasterCraft on top
    assert.equal(light[light.length - 1], 'Leather Armor');
});

test('search matches every word in the name or description', () => {
    const found = filterGear('item', ITEMS, { ...EMPTY_GEAR_FILTER, search: 'fire ring' });
    assert.deepEqual(names(found), [['Rings', ['Ring of Fire Ward']]]);
    assert.deepEqual(filterGear('item', ITEMS, { ...EMPTY_GEAR_FILTER, search: 'zzz' }), []);
});

test('type and tier narrow the list; A to Z sorts by name', () => {
    const potions = filterGear('item', ITEMS, { search: '', type: 'Healing', tier: 'Magical', sort: 'name' });
    assert.deepEqual(names(potions), [['Healing', ['Magical Healing Potion']]]);
    const camping = filterGear('item', ITEMS, { ...EMPTY_GEAR_FILTER, type: 'Camping', sort: 'name' });
    assert.ok(camping[0][1].some((i: { name: string }) => i.name === 'Canvas Tent (2-person)'));
});

test('the choices offered are only what the list has, in order', () => {
    const { types, tiers } = gearOptions('item', ITEMS);
    assert.equal(types[0], 'Healing');
    assert.ok(types.indexOf('Objects of Power') < types.indexOf('Medical'));
    assert.ok(!types.includes('Other'), 'every item has a known type');
    assert.deepEqual(tiers, ['Common', 'Magical', 'Arcane', 'Mythical', 'Object of Power']);
    assert.deepEqual(gearOptions('item', ITEMS.filter((i: { rarity: string }) => i.rarity === 'Common')).tiers, ['Common']);
});

test('the practical gear is there, and Bandages can be used', () => {
    for (const name of ['Bandages', 'Torch', 'Canvas Tent (2-person)', 'Hempen Rope (50 ft)', 'Backpack', 'Bedroll', "Thieves' Tools"]) {
        assert.ok(ITEMS.some((i: { name: string }) => i.name === name), name);
    }
    const bandages = ITEMS.find((i: { name: string }) => i.name === 'Bandages');
    assert.equal(gearType('item', bandages), 'Medical');
    assert.deepEqual(bandages.use, { cure: ['bleed'], heal: '1d4' });
    assert.equal(bandages.consumable, true);
});
