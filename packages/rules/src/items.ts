// Items that work (Gabriel, 2026-12-02): worn magic items add their bonuses to the sheet on their own, and potions,
// bombs and scrolls have a Use button. The item list is packages/content/source/items.json; each item says what it
// does in two small fields the game reads:
//   worn: what an equipped magic item adds while it's worn (up to ITEM_SLOTS at once, equipment.ts)
//   use:  what happens when a potion, bomb or scroll is used (one is used up)
import { rollDice, type Rng } from './dice.ts';
import { CONDITION_WORDS, type ConditionName } from './afflictions.ts';
import { statName } from './stats.ts';
import type { Creature, SheetItem, SheetSpell } from './creature.ts';

// ---- Worn magic items and potion boosts ----

// Everything an item or a potion can add. All numbers are bonuses; resist lists damage types.
export type Boosts = {
    armor: number;     // armour
    saves: number;     // every saving throw
    speed: number;     // feet
    hit: number;       // weapon (and Fists) to-hit
    damage: number;    // weapon (and Fists) damage
    spell: number;     // spell to-hit and spell save DC
    resist: string[];
    venom: string | null;   // Blade Poison: extra poison dice on weapon hits
};
export type ItemWorn = Partial<Omit<Boosts, 'venom'>>;

export const NO_BOOSTS: Boosts = { armor: 0, saves: 0, speed: 0, hit: 0, damage: 0, spell: 0, resist: [], venom: null };

function addBoosts(a: Boosts, b: Partial<Boosts>): Boosts {
    return {
        armor: a.armor + (b.armor ?? 0),
        saves: a.saves + (b.saves ?? 0),
        speed: a.speed + (b.speed ?? 0),
        hit: a.hit + (b.hit ?? 0),
        damage: a.damage + (b.damage ?? 0),
        spell: a.spell + (b.spell ?? 0),
        resist: [...new Set([...a.resist, ...(b.resist ?? [])])],
        venom: b.venom ?? a.venom,
    };
}

// ---- Potion boosts: they last until your next rest ----
// A boost potion is saved in rest_uses as "potion-<kind>": <its strength>. Every rest clears it (takeRest keeps only
// rune and Body Magic uses through a short rest), so "until your next rest" needs no new column.
export const BOOST_KINDS = ['strength', 'speed', 'warding', 'venom'] as const;
export type BoostKind = (typeof BOOST_KINDS)[number];
export const boostKey = (kind: BoostKind) => `potion-${kind}`;

// Blade Poison's extra damage by its strength (1 = Common … 4 = Mythical)
export const VENOM_DICE = ['', '1d4', '1d6', '2d6', '3d6'];

// What one boost of this strength adds
function boostOf(kind: BoostKind, n: number): Partial<Boosts> {
    if (kind === 'strength') return { hit: n, damage: n };
    if (kind === 'speed') return { speed: n };
    if (kind === 'warding') return { armor: n };
    return { venom: VENOM_DICE[Math.min(n, VENOM_DICE.length - 1)] || null };
}

// The boosts on right now: equipped magic items + potions drunk since the last rest
export function boostsFrom(items: SheetItem[], restUses: Record<string, number>): Boosts {
    let total = NO_BOOSTS;
    for (const i of items) if (i.is_equipped && i.worn) total = addBoosts(total, i.worn as ItemWorn);
    for (const kind of BOOST_KINDS) {
        const n = Number(restUses[boostKey(kind)] ?? 0);
        if (n > 0) total = addBoosts(total, boostOf(kind, n));
    }
    return total;
}

// The potions working right now, for the sheet: [{ kind: 'strength', strength: 2 }]
export function activePotions(restUses: Record<string, number>): { kind: BoostKind; strength: number }[] {
    return BOOST_KINDS.filter((k) => Number(restUses[boostKey(k)] ?? 0) > 0).map((kind) => ({ kind, strength: Number(restUses[boostKey(kind)]) }));
}

// A short line for what a worn item adds: "+1 armour, resists fire"
export function wornText(w: ItemWorn | null | undefined): string {
    if (!w) return '';
    const s = (n: number) => (n >= 0 ? `+${n}` : `${n}`);
    return [
        w.armor ? `${s(w.armor)} armour` : '',
        w.saves ? `${s(w.saves)} to every saving throw` : '',
        w.speed ? `${s(w.speed)} ft speed` : '',
        w.hit && w.hit === w.damage ? `${s(w.hit)} weapon to-hit and damage` : w.hit ? `${s(w.hit)} weapon to-hit` : '',
        w.damage && w.hit !== w.damage ? `${s(w.damage)} weapon damage` : '',
        w.spell ? `${s(w.spell)} spell to-hit and save DC` : '',
        w.resist?.length ? `resists ${w.resist.join(', ')}` : '',
    ].filter(Boolean).join(', ');
}

// ---- Using an item ----

export type ItemUse =
    | { heal: string; cure?: ConditionName[] }        // heal dice ('full' = all the way); cure = conditions it ends
    | { cure: ConditionName[]; heal?: string }
    | { slot: number }                                // gives back one spent spell slot of this level or lower
    | { boost: BoostKind; strength: number }           // lasts until your next rest
    | { bomb: string; type: string; save: string; dc: number; area: number; note?: string }   // area in feet
    | { smoke: number }                               // a cloud this many feet across
    | { cast: true };                                 // a scroll: casts its spell (spell_id) without a slot

// What using it changes. The server saves only what's there and uses one up.
export type ItemUseResult = { error: string } | {
    text: string;
    heal?: number;                      // HP to add (the server clamps to max)
    usedSlots?: Record<string, number>;
    conditions?: Record<string, boolean>;
    restUses?: Record<string, number>;
};

const BOOST_WORDS: Record<BoostKind, (n: number) => string> = {
    strength: (n) => `+${n} weapon to-hit and damage`,
    speed: (n) => `+${n} ft speed`,
    warding: (n) => `+${n} armour`,
    venom: (n) => `+${VENOM_DICE[n]} poison damage on weapon hits`,
};

// The spell roll a scroll makes. The scroll's spell uses the reader's own spell to-hit and save DC.
export type SpellRoll = (creature: Creature, spell: SheetSpell, rng: Rng) => string;

export function useItem(creature: Creature, item: SheetItem, rng: Rng, scroll?: { spell: SheetSpell | null; roll: SpellRoll }): ItemUseResult {
    const use = item.use as ItemUse | null | undefined;
    if (!item.consumable || !use) return { error: `${item.name} isn't something you use up` };
    if (Number(item.quantity ?? 1) < 1) return { error: `No ${item.name} left` };
    const who = creature.name;

    if ('cast' in use) {
        const spell = scroll?.spell;
        if (!spell || !scroll) return { error: `${item.name} has no spell on it` };
        return { text: `${who} reads ${item.name}! ${scroll.roll(creature, spell, rng)}`.trim() };
    }

    if ('slot' in use) {
        // the highest spent slot it can give back
        const spent = Object.entries(creature.spellcasting.usedSlots)
            .map(([lvl, used]) => [Number(lvl), Number(used)] as const)
            .filter(([lvl, used]) => used > 0 && lvl <= use.slot)
            .sort((a, b) => b[0] - a[0]);
        if (!spent.length) return { error: `No spent spell slot of level ${use.slot} or lower to give back` };
        const [lvl, used] = spent[0];
        return { text: `${who} drinks ${item.name}: a level ${lvl} spell slot comes back.`, usedSlots: { ...creature.spellcasting.usedSlots, [lvl]: used - 1 } };
    }

    if ('boost' in use) {
        const key = boostKey(use.boost);
        const before = Number(creature.restUses[key] ?? 0);
        // drinking a weaker one doesn't undo a stronger one already working
        const strength = Math.max(before, use.strength);
        return {
            text: `${who} drinks ${item.name}: ${BOOST_WORDS[use.boost](strength)} until the next rest.`,
            restUses: { ...creature.restUses, [key]: strength },
        };
    }

    if ('bomb' in use) {
        const dmg = rollDice(use.bomb, rng).total;
        return {
            text: `${who} throws ${item.name}! ${dmg} ${use.type} damage to everyone within ${use.area} ft: each makes a ${statName(use.save)} roll`
                + ` against ${use.dc}, half damage on a success.${use.note ? ` ${use.note}` : ''}`,
        };
    }

    if ('smoke' in use) return { text: `${who} throws ${item.name}: a ${use.smoke} ft cloud of smoke blocks all sight through it for 1 minute.` };

    // healing and curing
    const parts: string[] = [];
    let heal = 0;
    if (use.heal === 'full') heal = Math.max(0, creature.hp.max - creature.hp.current);
    else if (use.heal) heal = Math.max(0, rollDice(use.heal, rng).total);
    if (use.heal) parts.push(`heals ${heal} HP`);
    let conditions: Record<string, boolean> | undefined;
    if (use.cure?.length) {
        const ended = use.cure.filter((c) => creature.conditions[c]);
        conditions = { ...creature.conditions };
        for (const c of use.cure) conditions[c] = false;
        parts.push(ended.length ? `no longer ${ended.map((c) => CONDITION_WORDS[c]).join(', ')}` : 'nothing to cure');
    }
    return { text: `${who} drinks ${item.name}: ${parts.join(', ')}.`, heal, conditions };
}

// The browser names the item: { itemId }
export function checkUseItemRequest(body: unknown): { error: string } | { itemId: number } {
    const id = (body as { itemId?: unknown } | null)?.itemId;
    if (typeof id !== 'number' || !Number.isInteger(id) || id < 1) return { error: 'Which item?' };
    return { itemId: id };
}
