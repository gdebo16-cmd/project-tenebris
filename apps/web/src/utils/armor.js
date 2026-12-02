export const ARMOR_CATEGORIES = [
    'light', 'medium', 'heavy', 'shield',
];

// Gabriel's tiers, weakest to strongest (each unlocks at a level: 1, 5, 10, 15). MasterCraft is the unique gear at
// the max level, 20.
export const RARITIES = ['Common', 'Magical', 'Arcane', 'Mythical', 'MasterCraft'];

// How much of your Endurance still counts toward your armour in this piece, in words
export const enduranceText = (cap) => (cap == null ? 'all of it' : Number(cap) === 0 ? 'none' : `up to +${cap}`);

const rank = (list, v) => { const i = list.indexOf(v); return i < 0 ? list.length : i; };

// filter = { category: '' | name, rarity: '' | name, sort: 'best' | 'name' | 'category' | 'rarity' }
export function filterSortArmor(armor, { category = '', rarity = '', sort = 'best' } = {}) {
    const byName = (a, b) => a.name.localeCompare(b.name);
    const keyed = {
        // the most armour first, so the obvious pick is on top
        best: (a, b) => Number(b.ac_bonus ?? 0) - Number(a.ac_bonus ?? 0)
            || rank(ARMOR_CATEGORIES, a.armor_category) - rank(ARMOR_CATEGORIES, b.armor_category),
        name: byName,
        category: (a, b) => rank(ARMOR_CATEGORIES, a.armor_category) - rank(ARMOR_CATEGORIES, b.armor_category) || byName(a, b),
        rarity: (a, b) => rank(RARITIES, a.rarity) - rank(RARITIES, b.rarity) || byName(a, b),
    };
    return armor
        .filter((a) => (!category || a.armor_category === category) && (!rarity || a.rarity === rarity))
        .sort(keyed[sort] ?? keyed.best);
}
export const EMPTY_ARMOR_FILTER = { category: '', rarity: '', sort: 'best' };
