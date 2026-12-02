// One search and filter for armour, weapons and items (Gabriel, 2026-12-02: "a more straightforward search/filter
// setup for all three"). The character form's Gear tab and the inventory shop both use it, with the same four
// controls: a search box, a type, a tier and a sort. Lists come back grouped by type, in a fixed order.
import { WEAPON_CATEGORIES } from './weapons.ts';

export type GearKind = 'armor' | 'weapon' | 'item';

// Every tier, weakest to strongest. Armour and weapons top out at MasterCraft, items at Object of Power.
export const GEAR_TIERS = ['Common', 'Magical', 'Arcane', 'Mythical', 'MasterCraft', 'Object of Power'] as const;

// ---- Types: what each row is grouped and filtered by ----

const ARMOR_TYPES: Record<string, string> = { light: 'Light', medium: 'Medium', heavy: 'Heavy', shield: 'Shields' };

// Items by item_subtype (items.json), in the order the lists show them
const ITEM_TYPES: Record<string, string> = {
    health: 'Healing', mana: 'Mana', cure: 'Antidotes', boost: 'Boost Potions', bomb: 'Bombs', poison: 'Poisons',
    scroll: 'Spell Scrolls',
    ring: 'Rings', necklace: 'Amulets', boots: 'Boots', gloves: 'Gauntlets', gem: 'Focus Gems',
    medical: 'Medical', light: 'Torches & Lanterns', camp: 'Camping', climb: 'Climbing', travel: 'Travel', tools: 'Tools',
};

// The type orders, so "Light" comes before "Heavy" and potions before gear
export const GEAR_TYPE_ORDER: Record<GearKind, string[]> = {
    armor: Object.values(ARMOR_TYPES),
    weapon: [...WEAPON_CATEGORIES],
    item: [...Object.values(ITEM_TYPES).slice(0, 12), 'Objects of Power', ...Object.values(ITEM_TYPES).slice(12)],
};

export type GearRow = {
    name: string; rarity?: string | null; description?: string | null;
    armor_type?: string | null;                           // armour
    weapon_category?: string | null;                      // weapons
    item_category?: string | null; item_subtype?: string | null;   // items
    ac_bonus?: number | string | null; attack_bonus?: number | string | null;
};

// "Light", "Elegant One-Handed", "Camping"…
export function gearType(kind: GearKind, row: GearRow): string {
    if (kind === 'armor') return ARMOR_TYPES[String(row.armor_type ?? '').toLowerCase()] ?? 'Other';
    if (kind === 'weapon') return row.weapon_category ?? 'Other';
    if (row.item_category === 'magical_item' && row.rarity === 'Object of Power') return 'Objects of Power';
    return ITEM_TYPES[String(row.item_subtype ?? '')] ?? 'Other';
}

// ---- The filter ----

export type GearSort = 'best' | 'name';
// search: words in the name or description; type and tier: '' = all
export type GearFilter = { search: string; type: string; tier: string; sort: GearSort };
export const EMPTY_GEAR_FILTER: GearFilter = { search: '', type: '', tier: '', sort: 'best' };

const rank = (list: readonly string[], v: string | null | undefined) => { const i = list.indexOf(v ?? ''); return i < 0 ? list.length : i; };

// Every word typed must be somewhere in the name or description ("fire ring" finds Ring of Fire Ward)
function matches(row: GearRow, search: string): boolean {
    const words = search.toLowerCase().split(/\s+/).filter(Boolean);
    const text = `${row.name} ${row.description ?? ''}`.toLowerCase();
    return words.every((w) => text.includes(w));
}

// The types and tiers this list has, in order: the choices the filter offers
export function gearOptions(kind: GearKind, rows: readonly GearRow[]): { types: string[]; tiers: string[] } {
    const types = [...new Set(rows.map((r) => gearType(kind, r)))].sort((a, b) => rank(GEAR_TYPE_ORDER[kind], a) - rank(GEAR_TYPE_ORDER[kind], b));
    const tiers = [...new Set(rows.map((r) => r.rarity ?? ''))].filter(Boolean).sort((a, b) => rank(GEAR_TIERS, a) - rank(GEAR_TIERS, b));
    return { types, tiers };
}

// The rows that match, grouped by type: [['Light', [...]], ['Heavy', [...]]].
// Within a type: best first (the highest tier, then the biggest bonus, then name), or by name.
export function filterGear<R extends GearRow>(kind: GearKind, rows: readonly R[], filter: Partial<GearFilter> = {}): [string, R[]][] {
    const { search = '', type = '', tier = '', sort = 'best' } = filter;
    const byName = (a: R, b: R) => a.name.localeCompare(b.name);
    const bonus = (r: R) => Number(r.ac_bonus ?? r.attack_bonus ?? 0) || 0;
    // no tier (or an unknown one) counts as the weakest
    const tierOf = (r: R) => (GEAR_TIERS as readonly string[]).indexOf(r.rarity ?? '');
    const order = sort === 'name' ? byName
        : (a: R, b: R) => tierOf(b) - tierOf(a) || bonus(b) - bonus(a) || byName(a, b);
    const kept = rows
        .filter((r) => (!type || gearType(kind, r) === type) && (!tier || r.rarity === tier) && matches(r, search))
        .sort((a, b) => rank(GEAR_TYPE_ORDER[kind], gearType(kind, a)) - rank(GEAR_TYPE_ORDER[kind], gearType(kind, b)) || order(a, b));
    const groups: [string, R[]][] = [];
    for (const r of kept) {
        const t = gearType(kind, r);
        const last = groups[groups.length - 1];
        if (last && last[0] === t) last[1].push(r); else groups.push([t, [r]]);
    }
    return groups;
}
