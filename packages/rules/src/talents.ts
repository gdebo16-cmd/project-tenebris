// Talents (docs/specs/talents.md): the choices a character makes as they level up.
// The list is packages/content/source/talents.json. Each talent belongs to a role ("warrior") or a calling
// ("path_of_the_reaper"), and sits in one pool:
//   style:    the role's level-1 choice (Warrior: Fighting Style)
//   talent:   picked on even levels (role) or odd levels from 3 (calling); `level` is the first level it can be taken
//   capstone: the last pick (calling at 19, role at 20)
import type { ConditionName } from './afflictions.ts';

export const TALENT_POOLS = ['style', 'talent', 'capstone'] as const;
export type TalentPool = (typeof TALENT_POOLS)[number];

// The numbers a talent adds to the sheet on its own, like an equipped item's `worn` (items.ts Boosts).
export type TalentEffect = {
    armor?: number;
    saves?: number;
    speed?: number;
    hit?: number;
    damage?: number;
    hp_per_level?: number;   // extra max HP for every level in the role
    crit?: number;           // weapon attacks crit on this roll or higher (19 = 19–20)
    resist?: string[];       // damage types
    immune?: ConditionName[];
};

// When an effect counts. No `when` means always.
export const TALENT_WHEN = ['armored', 'medium_heavy', 'one_handed', 'ranged'] as const;
export type TalentWhen = (typeof TALENT_WHEN)[number];

// A use counter: `count` uses (a number, or your proficiency), back on a short or long rest.
// `more` raises the count at higher levels.
export type TalentUses = {
    count: number | 'proficiency';
    rest: 'short' | 'long';
    more?: { level: number; count: number }[];
};

export type Talent = {
    key: string;
    name: string;
    owner: string;            // a role key or a calling key
    pool: TalentPool;
    level: number;
    text: string;
    effect?: TalentEffect;
    when?: TalentWhen;
    uses?: TalentUses;
    more_uses?: { feature: string; count: number };   // adds uses to another feature (Relentless: Action Surge)
    extra_pick?: string;                               // one more pick in another choice (Weapon Master: Preferred Arms)
};

// The first level of each tier. A role's talents open at 2, 6, 10, 14; a calling's at 3, 7, 11, 15.
export const ROLE_TIERS = [2, 6, 10, 14];
export const CALLING_TIERS = [3, 7, 11, 15];
export const ROLE_CAPSTONE_LEVEL = 20;
export const CALLING_CAPSTONE_LEVEL = 19;

// ---- Which levels give a pick (talentSlots) ----

// One open pick. `id` is where the pick is saved (picks[id] = a talent key):
//   "style", "role-2" … "role-18", "role-20" (capstone), "calling-3" … "calling-17", "calling-19" (capstone),
//   and "extra-style" when Second Style gives another Fighting Style.
export type TalentSlot = { id: string; owner: string; pool: TalentPool; level: number };
// Saved picks: slot id -> talent key
export type TalentPicks = Record<string, string>;

const has = (talents: readonly Talent[], owner: string, pool: TalentPool) => talents.some((t) => t.owner === owner && t.pool === pool);

// Every pick a character has at this level, in level order. A role or calling with no talents in the list gets no
// picks (the other 15 roles until they are written).
export function talentSlots(talents: readonly Talent[], roleKey: string, callingKey: string | null, level: number, picks: TalentPicks = {}): TalentSlot[] {
    const slots: TalentSlot[] = [];
    if (has(talents, roleKey, 'style')) slots.push({ id: 'style', owner: roleKey, pool: 'style', level: 1 });
    if (callingKey && has(talents, callingKey, 'talent')) slots.push({ id: 'calling-3', owner: callingKey, pool: 'talent', level: 3 });
    for (let lv = 2; lv <= Math.min(level, 18); lv++) {
        if (lv % 2 === 0 && has(talents, roleKey, 'talent')) slots.push({ id: `role-${lv}`, owner: roleKey, pool: 'talent', level: lv });
        if (lv % 2 === 1 && lv > 3 && callingKey && has(talents, callingKey, 'talent')) slots.push({ id: `calling-${lv}`, owner: callingKey, pool: 'talent', level: lv });
    }
    if (level >= CALLING_CAPSTONE_LEVEL && callingKey && has(talents, callingKey, 'capstone')) slots.push({ id: `calling-${CALLING_CAPSTONE_LEVEL}`, owner: callingKey, pool: 'capstone', level: CALLING_CAPSTONE_LEVEL });
    if (level >= ROLE_CAPSTONE_LEVEL && has(talents, roleKey, 'capstone')) slots.push({ id: `role-${ROLE_CAPSTONE_LEVEL}`, owner: roleKey, pool: 'capstone', level: ROLE_CAPSTONE_LEVEL });
    // Second Style: one more Fighting Style
    const second = pickedTalents(talents, picks).find((t) => t.extra_pick === 'Fighting Style');
    if (second) slots.push({ id: 'extra-style', owner: second.owner, pool: 'style', level: second.level });
    // only the picks this level has reached
    return slots.filter((s) => s.level <= level).sort((a, b) => a.level - b.level);
}

// ---- What may be picked (talentChoices) ----

// The talents this slot may hold now: the slot's owner and pool, a tier already reached, and not picked in another
// slot (the slot's own current pick stays on the list, so it can be shown as chosen).
export function talentChoices(talents: readonly Talent[], slot: TalentSlot, picks: TalentPicks, level: number): Talent[] {
    const takenElsewhere = new Set(Object.entries(picks).filter(([id]) => id !== slot.id).map(([, key]) => key));
    return talents.filter((t) => t.owner === slot.owner && t.pool === slot.pool && t.level <= level && !takenElsewhere.has(t.key));
}

// The talents a character has picked, in pick order (unknown keys are skipped)
export function pickedTalents(talents: readonly Talent[], picks: TalentPicks): Talent[] {
    return Object.values(picks).map((key) => talents.find((t) => t.key === key)).filter((t): t is Talent => !!t);
}

// ---- What picked talents add to the sheet ----

export type TalentBonuses = {
    armor: number; saves: number; speed: number;
    hit: number; damage: number;        // every weapon (and Fists)
    hpPerLevel: number;
    critOn: number;                      // weapon attacks crit on this natural roll or higher (20 = only 20)
    resist: string[];
    immune: ConditionName[];
};
export const NO_TALENT_BONUSES: TalentBonuses = { armor: 0, saves: 0, speed: 0, hit: 0, damage: 0, hpPerLevel: 0, critOn: 20, resist: [], immune: [] };

// What the character is wearing, for talents that only count in armour (Defense, Thick Skin)
export type ArmorWorn = { any: boolean; mediumOrHeavy: boolean };

// The bonuses that don't depend on which weapon is used. Weapon-only ones (Dueling, Archery) are weaponTalentBonus.
export function talentBonuses(picked: readonly Talent[], armor: ArmorWorn): TalentBonuses {
    let out = NO_TALENT_BONUSES;
    for (const t of picked) {
        const e = t.effect;
        if (!e) continue;
        if (t.when === 'one_handed' || t.when === 'ranged') continue;          // counted per weapon
        if (t.when === 'armored' && !armor.any) continue;
        if (t.when === 'medium_heavy' && !armor.mediumOrHeavy) continue;
        out = {
            armor: out.armor + (e.armor ?? 0),
            saves: out.saves + (e.saves ?? 0),
            speed: out.speed + (e.speed ?? 0),
            hit: out.hit + (e.hit ?? 0),
            damage: out.damage + (e.damage ?? 0),
            hpPerLevel: out.hpPerLevel + (e.hp_per_level ?? 0),
            critOn: Math.min(out.critOn, e.crit ?? 20),
            resist: [...new Set([...out.resist, ...(e.resist ?? [])])],
            immune: [...new Set([...out.immune, ...(e.immune ?? [])])],
        };
    }
    return out;
}

// One weapon's extra hit and damage from talents that care about the weapon:
// 'ranged' (Archery) and 'one_handed' with the other hand empty (Dueling).
export type WeaponUse = { ranged: boolean; oneHanded: boolean; otherHandEmpty: boolean };
export function weaponTalentBonus(picked: readonly Talent[], w: WeaponUse): { hit: number; damage: number } {
    let hit = 0;
    let damage = 0;
    for (const t of picked) {
        const counts = (t.when === 'ranged' && w.ranged) || (t.when === 'one_handed' && w.oneHanded && w.otherHandEmpty && !w.ranged);
        if (!counts) continue;
        hit += t.effect?.hit ?? 0;
        damage += t.effect?.damage ?? 0;
    }
    return { hit, damage };
}

// How many uses a talent has at this level (null = it has no counter)
export function talentUsesAt(t: Talent, level: number, proficiency: number): number | null {
    if (!t.uses) return null;
    let count = t.uses.count === 'proficiency' ? proficiency : t.uses.count;
    for (const step of t.uses.more ?? []) if (level >= step.level) count = step.count;
    return count;
}
