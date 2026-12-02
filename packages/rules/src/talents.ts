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
