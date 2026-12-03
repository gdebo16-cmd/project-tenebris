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
    spell?: number;          // spell to-hit and spell save DC
    hp_per_level?: number;   // extra max HP for every level in the role
    crit?: number;           // weapon attacks crit on this roll or higher (19 = 19–20)
    resist?: string[];       // damage types
    immune?: ConditionName[];
};

// When an effect counts. No `when` means always.
export const TALENT_WHEN = ['armored', 'medium_heavy', 'unarmored', 'shield', 'one_handed', 'ranged'] as const;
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
    extra_pick?: string;                               // 'style': one more style pick (Second Style); other text: a pick the table tracks (Weapon Master)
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
    const second = pickedTalents(talents, picks).find((t) => t.extra_pick === 'style');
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
    spell: number;                       // spell to-hit and spell save DC
    hpPerLevel: number;
    critOn: number;                      // weapon attacks crit on this natural roll or higher (20 = only 20)
    resist: string[];
    immune: ConditionName[];
};
export const NO_TALENT_BONUSES: TalentBonuses = { armor: 0, saves: 0, speed: 0, hit: 0, damage: 0, spell: 0, hpPerLevel: 0, critOn: 20, resist: [], immune: [] };

// What the character is wearing, for talents that only count in armour (Defense, Thick Skin)
export type ArmorWorn = { any: boolean; mediumOrHeavy: boolean; shield?: boolean };

// The bonuses that don't depend on which weapon is used. Weapon-only ones (Dueling, Archery) are weaponTalentBonus.
export function talentBonuses(picked: readonly Talent[], armor: ArmorWorn): TalentBonuses {
    let out = NO_TALENT_BONUSES;
    for (const t of picked) {
        const e = t.effect;
        if (!e) continue;
        if (t.when === 'one_handed' || t.when === 'ranged') continue;          // counted per weapon
        if (t.when === 'armored' && !armor.any) continue;
        if (t.when === 'medium_heavy' && !armor.mediumOrHeavy) continue;
        if (t.when === 'unarmored' && armor.any) continue;
        if (t.when === 'shield' && !armor.shield) continue;
        out = {
            armor: out.armor + (e.armor ?? 0),
            saves: out.saves + (e.saves ?? 0),
            speed: out.speed + (e.speed ?? 0),
            hit: out.hit + (e.hit ?? 0),
            damage: out.damage + (e.damage ?? 0),
            spell: out.spell + (e.spell ?? 0),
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

// ---- Saving picks (characters.feature_choices) ----
// Talent picks sit in feature_choices next to the older pickers, one entry per slot:
//   "talent:role-2": ["hardy"], "talent:calling-3": ["bloodletter"], "talent:style": ["defense"]
// So no new column is needed, and a calling's picks are easy to drop ("talent:calling-…").
export const TALENT_KEY_PREFIX = 'talent:';
export const isTalentKey = (key: string) => key.startsWith(TALENT_KEY_PREFIX);

// feature_choices -> { slot id: talent key }
export function talentPicksFrom(featureChoices: unknown): TalentPicks {
    const picks: TalentPicks = {};
    if (!featureChoices || typeof featureChoices !== 'object' || Array.isArray(featureChoices)) return picks;
    for (const [key, value] of Object.entries(featureChoices)) {
        const first = Array.isArray(value) ? value[0] : value;
        if (isTalentKey(key) && typeof first === 'string' && first) picks[key.slice(TALENT_KEY_PREFIX.length)] = first;
    }
    return picks;
}

// { slot id: talent key } -> feature_choices entries
export function talentChoiceEntries(picks: TalentPicks): Record<string, string[]> {
    return Object.fromEntries(Object.entries(picks).map(([slot, key]) => [`${TALENT_KEY_PREFIX}${slot}`, [key]]));
}

// Checks the talent picks the browser sent (the "talent:" entries of feature_choices). An empty slot is fine;
// a pick in a slot the character doesn't have, or a talent that slot can't hold, is refused.
export function checkTalentPicks(talents: readonly Talent[], roleKey: string, callingKey: string | null, level: number, sent: unknown):
    { error: string } | { choices: Record<string, string[]> } {
    const picks = talentPicksFrom(sent);
    const slots = talentSlots(talents, roleKey, callingKey, level, picks);
    for (const [slotId, key] of Object.entries(picks)) {
        const slot = slots.find((s) => s.id === slotId);
        if (!slot) return { error: 'One of those talent picks is not open at this level' };
        const talent = talents.find((t) => t.key === key);
        if (!talentChoices(talents, slot, picks, level).some((t) => t.key === key)) {
            return { error: talent ? `${talent.name} can't be picked there` : 'That is not a talent' };
        }
    }
    return { choices: talentChoiceEntries(picks) };
}

// After the level goes down: only the picks the new level still has (Second Style's extra pick goes with it)
export function keepTalentsUpTo(talents: readonly Talent[], roleKey: string, callingKey: string | null, level: number, picks: TalentPicks): TalentPicks {
    let kept = picks;
    // twice: dropping Second Style can close the extra-style slot
    for (let i = 0; i < 2; i++) {
        const open = new Set(talentSlots(talents, roleKey, callingKey, level, kept).map((s) => s.id));
        kept = Object.fromEntries(Object.entries(kept).filter(([slot]) => open.has(slot)));
    }
    return kept;
}

// feature_choices with only the talent picks this level still has (used when the level changes)
export function trimTalentChoices(talents: readonly Talent[], roleKey: string | null | undefined, callingKey: string | null, level: number, featureChoices: unknown): Record<string, unknown> {
    const all = featureChoices && typeof featureChoices === 'object' && !Array.isArray(featureChoices) ? featureChoices as Record<string, unknown> : {};
    const others = Object.fromEntries(Object.entries(all).filter(([key]) => !isTalentKey(key)));
    if (!roleKey) return others;
    const kept = keepTalentsUpTo(talents, roleKey, callingKey, level, talentPicksFrom(all));
    return { ...others, ...talentChoiceEntries(kept) };
}

// ---- Words for the screens ----

// What a role calls its level-1 style pick
const STYLE_NAMES: Record<string, string> = {
    warrior: 'Fighting Style', assassin: 'Trade', berserker: 'Wrath', knight: 'Knightly Code', lancer: 'Stance',
    mage: 'Discipline', priest: 'Rite', pugilist: 'Stance', ranger: "Hunter's Discipline", reaver: 'Brand Form',
    seer: 'Gift', songsmith: 'Instrument', summoner: 'Seal', templar: 'Vow', witch: 'Rite', wraith: 'Bond',
};
// What a role calls its role talents, when not "Role talent". The Wraith's are its siphons: powers it draws off the
// angels it has bound (Gabriel, 2026-12-03: no warlock words, so not "Pact" and "Invocation").
const TALENT_NAMES: Record<string, string> = { wraith: 'Siphon' };

// "Level 2 · Role talent", "Level 1 · Fighting Style", "Level 19 · Calling capstone"
export function slotLabel(slot: TalentSlot, roleKey: string): string {
    const whose = slot.owner === roleKey ? 'Role' : 'Calling';
    const style = STYLE_NAMES[slot.owner] ?? 'Style';
    const what = slot.id === 'extra-style' ? `Second ${style}`
        : slot.pool === 'style' ? style
            : slot.pool === 'capstone' ? `${whose} capstone`
                : slot.owner === roleKey && TALENT_NAMES[roleKey] ? TALENT_NAMES[roleKey] : `${whose} talent`;
    return `Level ${slot.level} · ${what}`;
}

// Short tags for a talent: "On the sheet" when its numbers apply on their own, and its uses ("1 per long rest")
export function talentTags(t: Talent): string[] {
    const tags: string[] = [];
    if (t.effect) tags.push('On the sheet');
    if (t.uses) tags.push(`${t.uses.count === 'proficiency' ? 'Proficiency' : t.uses.count} per ${t.uses.rest} rest`);
    return tags;
}

// ---- Talents on the sheet's Features ----

// A talent with uses, as a sheet feature row, so the Use button and rests work the way they do for features.
// Its key in rest_uses is "talent-<talent key>" (features.ts featureKey).
export type TalentFeature = {
    source: 'talent'; id: string; name: string; description: string; level: number;
    action_type: null; rest_uses: number; rest_lock: 'short' | 'long';
};
export function talentFeatures(picked: readonly Talent[], level: number, proficiency: number): TalentFeature[] {
    return picked.flatMap((t) => {
        const count = talentUsesAt(t, level, proficiency);
        if (count == null) return [];
        return [{ source: 'talent' as const, id: t.key, name: t.name, description: t.text, level: t.level, action_type: null, rest_uses: count, rest_lock: t.uses!.rest }];
    });
}

// Extra uses talents give other features, by feature name: { 'Action Surge': 1 }
export function extraUsesFrom(picked: readonly Talent[]): Record<string, number> {
    const out: Record<string, number> = {};
    for (const t of picked) if (t.more_uses) out[t.more_uses.feature] = (out[t.more_uses.feature] ?? 0) + t.more_uses.count;
    return out;
}

// ---- Retraining: one swap per level (T5) ----
// A draft can change any pick. A finished character fills new picks freely, but changes at most ONE pick it had
// already saved, once per level. The level of the last swap is kept in feature_choices["talent-swap"] = ["7"]
// (no "talent:" prefix, so it is never read as a pick). Lowering the level isn't a swap (trimTalentChoices).
export const TALENT_SWAP_KEY = 'talent-swap';

// The level of the last swap (0 = never)
export function lastSwapLevel(featureChoices: unknown): number {
    const all = featureChoices && typeof featureChoices === 'object' && !Array.isArray(featureChoices) ? featureChoices as Record<string, unknown> : {};
    const value = all[TALENT_SWAP_KEY];
    return Number(Array.isArray(value) ? value[0] : value) || 0;
}

// The saved picks this save changes. A slot that is gone (Second Style swapped away closes its extra pick) doesn't
// count: it follows the swap that closed it.
export function changedTalentSlots(saved: TalentPicks, next: TalentPicks, slotsNow: readonly TalentSlot[]): string[] {
    const open = new Set(slotsNow.map((s) => s.id));
    return Object.keys(saved).filter((id) => open.has(id) && next[id] !== saved[id]);
}

// May a finished character save these picks? { swapped: true } when this save uses the level's swap.
export function checkTalentSwap(saved: TalentPicks, next: TalentPicks, slotsNow: readonly TalentSlot[], level: number, lastSwap: number):
    { error: string } | { swapped: boolean } {
    const changed = changedTalentSlots(saved, next, slotsNow);
    if (changed.length === 0) return { swapped: false };
    if (changed.length > 1) return { error: 'A finished character swaps one talent per level. Change one earlier pick at a time.' };
    if (lastSwap >= level) return { error: `You already swapped a talent at level ${lastSwap}. The next swap comes at level ${lastSwap + 1}.` };
    return { swapped: true };
}
