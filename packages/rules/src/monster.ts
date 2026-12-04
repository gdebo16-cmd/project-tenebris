// Monsters (R5.6): a content-pack monster plus its campaign row (HP, conditions) becomes the same Creature
// the character sheet reads, so the same blocks show it and the same resolveAct rolls for it.
//
// Monster math follows the character rules where the pack doesn't say otherwise:
//   to-hit   = the health band + the attack's own stat mod + the proficiency bonus + its to_hit_bonus (Gabriel,
//              2026-12-02: Precision used to be added to every attack through initiative, so fast monsters out-hit
//              stronger ones, and nothing grew with threat)
//   damage   = the attack's dice + its stat mod; extra_dice become a rider of extra_type
//   prof.    = the proficiency bonus at a level equal to the threat level
//   skills   = the two stats' mods, + the pack's skill_bonuses (a bonus marks the skill as trained)
//   distance = walking speed (speed.walk, else spd), scaled by how healthy it is, like a character's
import { modOf, healthInit, proficiencyBonus } from './math.ts';
import { STATS, SKILLS, statKey, type StatKey } from './stats.ts';
import { purseOf } from './money.ts';
import { utilityRuneEffects } from './runes.ts';
import { NO_BOOSTS } from './items.ts';
import { NO_TALENT_BONUSES } from './talents.ts';
import { cleanConditions, causesOf, cleanExhaustion, speedAfter } from './afflictions.ts';
import type { HpRequest, TempHpRequest } from './health.ts';
import type { Creature, CreatureFeature, WeaponAction } from './creature.ts';

// ---- What the content pack and the database hold ----

export type PackAttack = {
    name: string; stat?: string | null; to_hit_bonus?: number | null;
    damage_dice?: string | null; damage_type?: string | null; extra_dice?: string | null; extra_type?: string | null;
    reach?: number | null; range?: string | null; action_type?: string | null;
};
export type PackAbility = { name: string; action_type?: string | null; uses?: number | null; recharge?: string | null; description?: string | null };

export type PackMonster = {
    id: number; name: string; description?: string | null; art_url?: string | null; size_id?: number | null;
    type?: string | null; threat_level?: number | null; xp?: number | null;
    faction?: string | null; rank?: string | null;    // see MONSTER_FACTIONS and MONSTER_RANKS below
    str?: number; dex?: number; con?: number; int?: number; wis?: number; cha?: number; spd?: number; luc?: number;
    save_proficiencies?: string[] | null; skill_bonuses?: Record<string, number> | null;
    max_hp: number; hit_dice?: string | null; armor?: number | null;
    speed?: Record<string, number> | null; travel?: Record<string, number> | null;
    senses?: Record<string, number> | null; languages?: string[] | null;
    resistances?: string[] | null; immunities?: string[] | null; weaknesses?: string[] | null; condition_immunities?: string[] | null;
    attacks?: PackAttack[] | null; multiattack?: boolean | null;
    features?: PackAbility[] | null; reactions?: PackAbility[] | null; legendary_actions?: PackAbility[] | null;
};

// ---- Ranks and factions: how the DM's monster lists are grouped and filtered ----

// A monster's rank is its job in a fight (Gabriel's names, 2026-12-01), weakest to strongest
export const MONSTER_RANKS = [
    { key: 'chorus', label: 'Chorus', job: 'weak, comes in numbers' },
    { key: 'rook', label: 'Rook', job: 'large heavy hitter' },
    { key: 'whisper', label: 'Whisper', job: 'fast, slips away' },
    { key: 'sentry', label: 'Sentry', job: 'attacks from afar' },
    { key: 'bishop', label: 'Bishop', job: 'magic' },
    { key: 'herald', label: 'Herald', job: 'lieutenant' },
    { key: 'legend', label: 'Legend', job: 'the boss' },
    { key: 'origin', label: 'Origin', job: 'above legend: gods and their like' },
] as const;
export const rankLabel = (key: string | null | undefined): string =>
    MONSTER_RANKS.find((r) => r.key === key)?.label ?? 'Unranked';

// Every faction in the order a DM looks for them: story factions, then peoples, the bestiary, and the gods
export const MONSTER_FACTIONS: { key: string; label: string; kind: 'Factions' | 'Peoples' | 'Bestiary' | 'Gods' }[] = [
    ...([
        ['hollows', 'Hollows'], ['bandits', 'Bandits'], ['cultists-of-sable', 'Cultists of Sable'], ['vaeliths-chapel', 'Vaelith\'s Chapel'],
        ['hollowmancers', 'Hollowmancers'], ['atherian-redsails', 'Atherian Redsails'], ['devil-houses', 'Devil Houses of Gehenna'],
        ['wildlands-beasts', 'Wildlands Beasts'], ['alchemists-circle', 'Alchemists\' Circle'], ['caldera-wyrmkin', 'Caldera Wyrmkin'],
        ['the-deep-tide', 'The Deep Tide'], ['the-wilted', 'The Wilted'], ['starfall', 'Starfall'], ['the-gale-court', 'The Gale Court'],
        ['lys-crown-guard', 'Lys Crown Guard'], ['umbras-wardens', 'Umbra\'s Wardens'], ['second-war-remnants', 'Second War Remnants'],
        ['grave-watch', 'Grave-Watch'],
    ] as const).map(([key, label]) => ({ key, label, kind: 'Factions' as const })),
    ...([
        ['orcs', 'Orcs'], ['gehennan', 'Gehennan'], ['lupine', 'Lupine'], ['igni', 'Igni'], ['ouros', 'Ouros'], ['morvyne', 'Morvyne'],
        ['vantus', 'Vantus'], ['elves', 'Elves'], ['dwarves', 'Dwarves'], ['dross', 'Dross'], ['uron', 'Uron'], ['gemine', 'Gemine'],
        ['radiants', 'Radiants'], ['vespar', 'Vespar'], ['vellari', 'Vellari'], ['homunculi', 'Homunculi'], ['halflings', 'Halflings'],
        ['quillary', 'Quillary'], ['ents', 'Ents'], ['wyrdlings', 'Wyrdlings'], ['lumen', 'Lumen'], ['humans', 'Humans'],
    ] as const).map(([key, label]) => ({ key, label, kind: 'Peoples' as const })),
    ...([
        ['bestiary-beasts', 'Beasts'], ['bestiary-undead', 'Undead'], ['bestiary-fey', 'Fey'], ['bestiary-elementals', 'Elementals'],
        ['bestiary-monstrosities', 'Monstrosities'], ['bestiary-aberrations', 'Aberrations'], ['bestiary-constructs', 'Constructs'],
        ['bestiary-oozes', 'Oozes'], ['bestiary-plants', 'Plants'], ['bestiary-giants', 'Giants'], ['bestiary-dragons', 'Dragons'],
        ['bestiary-celestials', 'Celestials'],
    ] as const).map(([key, label]) => ({ key, label, kind: 'Bestiary' as const })),
    { key: 'the-gods', label: 'The Gods', kind: 'Gods' },
];

// One monster as the pickers see it
export type CatalogMonster = { id: number; name: string; faction?: string | null; rank?: string | null; threat?: number | null; art_url?: string | null };
export type CatalogGroup = { label: string; monsters: CatalogMonster[] };

// The monsters a DM is looking for: every word typed must be in the name or the faction's name ("orc rook" finds the
// Orc Rooks... and any Orc whose faction or name says so), and only that faction ('' = every faction).
export function findInCatalog(list: CatalogMonster[], { search = '', faction = '' }: { search?: string; faction?: string } = {}): CatalogMonster[] {
    const words = search.toLowerCase().split(/\s+/).filter(Boolean);
    const factionName = (key: string | null | undefined) => MONSTER_FACTIONS.find((f) => f.key === key)?.label ?? '';
    return list.filter((m) => {
        if (faction && m.faction !== faction) return false;
        const text = `${m.name} ${factionName(m.faction)} ${rankLabel(m.rank)}`.toLowerCase();
        return words.every((w) => text.includes(w));
    });
}

// The catalog as groups for a picker: one group per faction, in MONSTER_FACTIONS order ("Peoples · Orcs"), each sorted
// weakest first. rank: only that rank ('' = every rank). A monster in a faction not listed above goes under "Other".
export function groupCatalog(list: CatalogMonster[], rank = ''): CatalogGroup[] {
    const shown = rank ? list.filter((m) => m.rank === rank) : list;
    const byThreat = (a: CatalogMonster, b: CatalogMonster) => (a.threat ?? 0) - (b.threat ?? 0) || a.name.localeCompare(b.name);
    const groups: CatalogGroup[] = MONSTER_FACTIONS.map((f) => ({
        label: f.kind === 'Factions' ? f.label : `${f.kind} · ${f.label}`,
        monsters: shown.filter((m) => m.faction === f.key).sort(byThreat),
    }));
    const known = new Set(MONSTER_FACTIONS.map((f) => f.key));
    groups.push({ label: 'Other', monsters: shown.filter((m) => !known.has(m.faction ?? '')).sort(byThreat) });
    return groups.filter((g) => g.monsters.length > 0);
}

// A row of campaign_monsters: one monster a DM added to a campaign
export type CampaignMonsterRow = {
    id: number; campaign_id: number; monster_id: number; nickname?: string | null;
    current_hp: number; temp_hp?: number | null; conditions?: Record<string, unknown> | null; exhaustion?: number | null;
    notes?: string | null;
};

// What only the monster has (the sheet's header and Traits block read this)
export type MonsterInfo = {
    rowId: number;
    campaignId: number;
    monsterId: number;
    packName: string;
    type: string | null;
    threat: number;
    xp: number;
    description: string | null;
    hitDice: string | null;
    saves: string[];                   // stat labels, e.g. ['Precision']
    senses: Record<string, number>;
    movement: Record<string, number>;  // walk / climb / fly / swim (only the ones it has)
    languages: string[];
    resistances: string[];
    immunities: string[];
    weaknesses: string[];
    conditionImmunities: string[];
    multiattack: boolean;
    notes: string;
};

const unique = (list: string[] | null | undefined): string[] => [...new Set((list ?? []).filter(Boolean))];
const positive = (rec: Record<string, number> | null | undefined): Record<string, number> =>
    Object.fromEntries(Object.entries(rec ?? {}).filter(([, v]) => Number(v) > 0).map(([k, v]) => [k, Number(v)]));

// ---- Health in words: what players see instead of the numbers ----

export type HealthWord = 'Unhurt' | 'Wounded' | 'Bloodied' | 'Near death' | 'Down';

export function healthWord(current: number, max: number): HealthWord {
    if (current <= 0) return 'Down';
    if (max <= 0 || current >= max) return 'Unhurt';
    const pct = current / max;
    if (pct >= 0.5) return 'Wounded';
    if (pct >= 0.25) return 'Bloodied';
    return 'Near death';
}

// ---- The adapter ----

export function monsterToCreature(m: PackMonster, row: CampaignMonsterRow): Creature {
    const score = (key: StatKey): number => Number(m[key] ?? 10);
    const mod = (key: StatKey) => modOf(score(key));

    const threat = Math.max(0, Number(m.threat_level ?? 0));
    const prof = proficiencyBonus(Math.max(1, threat));
    const hpMax = Number(m.max_hp) || 0;
    const hpNow = Number(row.current_hp);
    const band = healthInit(hpNow, hpMax);
    const init = mod('dex') + band;

    const actions: WeaponAction[] = [];
    const bonusActions: WeaponAction[] = [];
    (m.attacks ?? []).forEach((a, i) => {
        const stat = statKey(a.stat) ?? 'str';
        const action: WeaponAction = {
            key: `a${i}`, weaponId: null, name: a.name,
            hit: band + mod(stat) + prof + Number(a.to_hit_bonus ?? 0),
            dice: a.damage_dice || '1',
            dmgMod: mod(stat),
            riders: a.extra_dice ? [{ name: a.name, dice: a.extra_dice, type: a.extra_type ?? 'extra' }] : [],
            stat: stat.toUpperCase(),
            hands: a.action_type === 'bonus' ? 'Bonus action' : a.action_type === 'reaction' ? 'Reaction' : 'Action',
            range: a.range ?? `${a.reach ?? 5} ft`,
            damageType: a.damage_type ?? null,
            oneHanded: true, dual: false, versatile: false, twoHand: false, branded: false, runed: false, marked: false, sigil: false,
            rarity: null, description: a.damage_type ? `${a.damage_type}${a.extra_dice ? ` + ${a.extra_dice} ${a.extra_type ?? ''}`.trimEnd() : ''}` : null,
            category: null,
        };
        (a.action_type === 'bonus' ? bonusActions : actions).push(action);
    });

    // Features, reactions and legendary actions, shown as features (no per-rest uses or dice yet)
    const abilities = [...(m.features ?? []), ...(m.reactions ?? []), ...(m.legendary_actions ?? [])];
    const features: CreatureFeature[] = abilities.map((f, i) => ({
        id: i, name: f.name, source: 'monster', action_type: f.action_type ?? null,
        description: f.description ?? null, recharge: f.recharge ?? null,
        key: `monster-${i}`, perRest: null, diceNow: null,
    }));

    const skillBonuses = m.skill_bonuses ?? {};
    const saves = (m.save_proficiencies ?? []).map((s) => statKey(s)).filter((k): k is StatKey => !!k);
    const movement = positive({ ...(m.speed ?? {}), ...(m.travel ?? {}) });
    const walk = Number(m.speed?.walk ?? m.spd ?? 0);
    const spellMod = mod('int');

    return {
        kind: 'monster',
        id: row.id,
        name: row.nickname || m.name,
        level: Math.max(1, threat),
        portrait: m.art_url ?? null,
        species: null,
        role: null,
        calling: null,
        hp: { current: hpNow, max: hpMax, temp: Number(row.temp_hp ?? 0), band },
        armorClass: { value: Number(m.armor ?? 10), resist: unique(m.resistances) },
        initiative: init,
        proficiency: prof,
        speedFt: speedAfter(row, Math.round(walk * (hpMax ? hpNow / hpMax : 1))),     // Blinded and Exhaustion 3 halve it
        stats: STATS.map((s) => ({ key: s.key, label: s.label, score: score(s.key), mod: mod(s.key) })),
        saves: Object.fromEntries(STATS.map((s) => [s.key, mod(s.key) + (saves.includes(s.key) ? prof : 0)])),
        skills: SKILLS.map((s) => {
            const bonus = Number(skillBonuses[s.id] ?? 0);
            return { id: s.id, name: s.name, proficient: bonus !== 0, value: mod(s.stats[0]) + mod(s.stats[1]) + bonus };
        }),
        conditions: cleanConditions(row.conditions),
        causes: causesOf(row.conditions),
        exhaustion: cleanExhaustion(row.exhaustion),
        spellcasting: { toHit: spellMod + prof, saveDc: 8 + spellMod + prof, slots: [], usedSlots: {} },
        spellLimits: null,
        restUses: {},
        purse: purseOf(null),
        classDc: 8 + prof + mod('cha'),
        embers: { max: 0, current: 0 },
        cracks: { current: 0, max: 0, breachDc: 0, conSave: 0 },
        actions,
        bonusActions,
        spells: [],
        strikes: { soulStrikeDice: '', runicStrikeDice: '' },
        gear: { armor: [], weapons: [], items: [] },
        allSpells: [],
        features,
        utilityRunes: utilityRuneEffects([], []),
        boosts: NO_BOOSTS,
        talents: [],
        talentBonuses: NO_TALENT_BONUSES,
        monster: {
            rowId: row.id,
            campaignId: row.campaign_id,
            monsterId: m.id,
            packName: m.name,
            type: m.type ?? null,
            threat,
            xp: Number(m.xp ?? 0),
            description: m.description ?? null,
            hitDice: m.hit_dice ?? null,
            saves: saves.map((k) => STATS.find((s) => s.key === k)?.label ?? k),
            senses: positive(m.senses),
            movement,
            languages: m.languages ?? [],
            resistances: unique(m.resistances),
            immunities: unique(m.immunities),
            weaknesses: unique(m.weaknesses),
            conditionImmunities: unique(m.condition_immunities),
            multiattack: !!m.multiattack,
            notes: row.notes ?? '',
        },
    };
}

// ---- What a player sees of a monster ----
// Name, type, a health word and the conditions it has. Exact HP, stats and actions stay with the DM.

export type MonsterGlimpse = {
    id: number; name: string; type: string | null; portrait: string | null;
    health: HealthWord; conditions: string[];
};

export function monsterGlimpse(c: Creature): MonsterGlimpse {
    return {
        id: c.id,
        name: c.name,
        type: c.monster?.type ?? null,
        portrait: c.portrait,
        health: healthWord(c.hp.current, c.hp.max),
        conditions: Object.entries(c.conditions).filter(([, on]) => on).map(([name]) => name),
    };
}

// ---- HP changes (the DM's Damage / Heal / Ward) ----
// Same rules as a character's: damage eats temporary HP first and stops at 0, healing stops at max HP,
// and temporary HP doesn't stack (the higher one stays).

export type MonsterHp = { current_hp: number; temp_hp: number };

export function applyMonsterHp(now: MonsterHp, max: number, r: HpRequest): MonsterHp {
    if (r.action === 'heal') return { current_hp: Math.min(max, now.current_hp + r.amount), temp_hp: now.temp_hp };
    const fromTemp = Math.min(now.temp_hp, r.amount);
    return { current_hp: Math.max(0, now.current_hp - (r.amount - fromTemp)), temp_hp: now.temp_hp - fromTemp };
}

export function applyMonsterTempHp(now: MonsterHp, r: TempHpRequest): MonsterHp {
    return { current_hp: now.current_hp, temp_hp: r.clear ? 0 : Math.max(now.temp_hp, r.amount) };
}

// ---- Adding a monster and its notes ----

export const MAX_NICKNAME = 60;
export const MAX_NOTES = 20000;

// { monster_id, nickname? }
export function checkAddMonster(body: unknown): { error: string } | { monsterId: number; nickname: string | null } {
    const b = (body ?? {}) as Record<string, unknown>;
    const monsterId = Number(b.monster_id);
    if (!Number.isInteger(monsterId) || monsterId < 1) return { error: 'Which monster?' };
    if (b.nickname != null && typeof b.nickname !== 'string') return { error: 'nickname must be text' };
    const nickname = typeof b.nickname === 'string' ? b.nickname.trim() : '';
    if (nickname.length > MAX_NICKNAME) return { error: `nickname is at most ${MAX_NICKNAME} characters` };
    return { monsterId, nickname: nickname || null };
}

// { notes }
export function checkNotes(body: unknown): { error: string } | { notes: string } {
    const notes = ((body ?? {}) as Record<string, unknown>).notes;
    if (typeof notes !== 'string') return { error: 'notes must be text' };
    if (notes.length > MAX_NOTES) return { error: `notes are at most ${MAX_NOTES} characters` };
    return { notes };
}
