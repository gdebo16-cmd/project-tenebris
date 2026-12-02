// Weapon list helpers: the 8 categories and the rarity tiers in display order, and the category / rarity
// filter with a sort, used by the shop and the sheet's Gear tab (moved here from apps/web/src/utils/weapons.js).
export const WEAPON_CATEGORIES = [
    'Minor', 'Elegant One-Handed', 'Broad One-Handed', 'Ranged One-Handed',
    'Versatile', 'Reach', 'Great', 'Ranged Two-Handed',
] as const;
// Gabriel's tiers, weakest to strongest (each unlocks at a level: 1, 5, 10, 15); MasterCraft is the unique gear at
// the max level, 20 (2026-12-02: it replaced Calamity, the same top tier as armour)
export const RARITIES = ['Common', 'Magical', 'Arcane', 'Mythical', 'MasterCraft'] as const;

export type WeaponSort = 'best' | 'name' | 'category' | 'rarity';
// category / rarity: '' = all
export type WeaponFilter = { category: string; rarity: string; sort: WeaponSort };
export const EMPTY_WEAPON_FILTER: WeaponFilter = { category: '', rarity: '', sort: 'best' };

type Listed = { name: string; weapon_category?: string | null; rarity?: string | null };

const rank = (list: readonly string[], v: string | null | undefined) => { const i = list.indexOf(v ?? ''); return i < 0 ? list.length : i; };
// how strong a tier is (no tier, or an unknown one, counts as the weakest)
const tierOf = (rarity: string | null | undefined) => (RARITIES as readonly string[]).indexOf(rarity ?? '');

// Keeps the weapons that match the category and rarity, sorted best first (the highest tier, then by category and
// name), or by name, category or rarity (then name).
// Returns a new list; the one passed in is not changed.
export function filterSortWeapons<W extends Listed>(weapons: readonly W[], { category = '', rarity = '', sort = 'best' }: Partial<WeaponFilter> = {}): W[] {
    const byName = (a: W, b: W) => a.name.localeCompare(b.name);
    const keyed: Record<WeaponSort, (a: W, b: W) => number> = {
        best: (a, b) => tierOf(b.rarity) - tierOf(a.rarity)
            || rank(WEAPON_CATEGORIES, a.weapon_category) - rank(WEAPON_CATEGORIES, b.weapon_category) || byName(a, b),
        name: byName,
        category: (a, b) => rank(WEAPON_CATEGORIES, a.weapon_category) - rank(WEAPON_CATEGORIES, b.weapon_category) || byName(a, b),
        rarity: (a, b) => rank(RARITIES, a.rarity) - rank(RARITIES, b.rarity) || byName(a, b),
    };
    return weapons
        .filter((w) => (!category || w.weapon_category === category) && (!rarity || w.rarity === rarity))
        .sort(keyed[sort] ?? byName);
}
