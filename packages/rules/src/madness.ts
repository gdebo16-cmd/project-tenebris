// Madness (actions A2b-5). Gabriel's chart: "Character gives into madness. Attack damage is guaranteed crit, but he is
// no longer in control. Every turn the character's piece selects a target and attack action at random, regardless of
// friend or foe." His answers (2026-12-01 and 12-02):
//   - it is a wheel of the pieces it can reach this turn (with any of its attacks, after using its movement)
//   - everyone sees the wheel spin (the TV too)
//   - lands on a FRIEND: the game plays the turn for it (walks into reach, a random attack on that friend)
//   - lands on a FOE: the player (or the DM, for a monster) plays the turn, but its attack must be on that foe
//   - monsters go mad the same way
// Pure functions: the server (apps/server/src/controllers/madness.js) finds the pieces and does the moving and acting.
import { lifeOf, whyCantAct } from './afflictions.ts';
import { reachFt, spellRangeFt } from './combat.ts';
import { hexKey, hexFromKey, distance, type Hex } from './board/hex.ts';
import { canSee } from './sight.ts';
import type { Creature } from './creature.ts';
import type { Rng } from './dice.ts';

// The crit ("attack damage is guaranteed crit") is madCritOf() in afflictions.ts, next to the other crit rule.

// ---- the attacks it picks from ----

export type MadAttack = { key: string; name: string; rangeFt: number };

// The attacks madness picks from: its weapon attacks (a monster's attacks) and its attack cantrips, the ones that take
// the action. Spells with a level are left out, so madness never spends a spell slot; healing never counts as an attack.
export function madAttacksOf(c: Creature): MadAttack[] {
    const weapons = c.actions
        .filter((a) => a.hands !== 'Reaction' && !whyCantAct(c, a))
        .map((a) => ({ key: a.key, name: a.name, rangeFt: reachFt(a.range) }));
    const cantrips = c.spells
        .filter((s) => s.base_level === 0 && s.tile === 'action' && (s.attack_type || s.opponent_save_roll) && spellRangeFt(s) > 0)
        .map((s) => ({ key: s.key, name: s.name, rangeFt: spellRangeFt(s) }));
    return [...weapons, ...cantrips];
}

// ---- the wheel ----

// A piece on the board. party: a character or a player's summon (true), or a monster (false).
export type WheelPiece = { tokenId: number; name: string; hex: Hex; creature: Creature | null; party: boolean };

// One slice of the wheel: a creature it can reach, whether it is a friend, and for each attack that can reach it the
// cheapest place to stand (feet of movement to get there; 0 = where it is now)
export type WheelSlice = {
    tokenId: number; name: string; friend: boolean;
    attacks: { key: string; name: string; standAt: Hex; costFt: number }[];
};

// Up and about: not dead and above 0 HP (a creature that is down isn't put on the wheel)
const isUp = (c: Creature) => lifeOf(c) !== 'dead' && c.hp.current > 0;

// The wheel for a Mad creature at the start of its turn.
//   reach   : every hex it can walk to this turn and what that costs, in hexes (reachableHexes in board/terrain.ts)
//   taken   : the hexes other tokens stand on (it can't stop there)
//   blockers: what blocks sight
// Empty when it can't act (Paralyzed...) or nobody is in reach.
export function madnessWheel(me: WheelPiece & { creature: Creature }, everyone: WheelPiece[], reach: Map<string, number>, taken: Set<string>, blockers: Set<string>): WheelSlice[] {
    if (whyCantAct(me.creature, null)) return [];
    const attacks = madAttacksOf(me.creature);
    // where it may stop: where it stands, or any free hex it can walk to
    const spots = [...reach.entries()]
        .filter(([key]) => key === hexKey(me.hex) || !taken.has(key))
        .map(([key, cost]) => ({ hex: hexFromKey(key)!, cost }))
        .sort((a, b) => a.cost - b.cost);
    const slices: WheelSlice[] = [];
    for (const p of everyone) {
        if (p.tokenId === me.tokenId || !p.creature || !isUp(p.creature)) continue;
        const usable: WheelSlice['attacks'] = [];
        for (const a of attacks) {
            const range = Math.max(a.rangeFt, 5);
            const spot = spots.find((s) => distance(s.hex, p.hex) * 5 <= range && canSee(s.hex, p.hex, blockers));
            if (spot) usable.push({ key: a.key, name: a.name, standAt: spot.hex, costFt: spot.cost * 5 });
        }
        if (usable.length) slices.push({ tokenId: p.tokenId, name: p.name, friend: p.party === me.party, attacks: usable });
    }
    return slices;
}

// Spin: every slice is as likely as any other
export function spinWheel(slices: WheelSlice[], rng: Rng): WheelSlice | null {
    return slices.length ? slices[rng(slices.length) - 1] : null;
}

// What the game does when the wheel lands on a friend: one of the attacks that reach them, at random, and where to
// stand for it (the cheapest place)
export function madPlan(slice: WheelSlice, rng: Rng): WheelSlice['attacks'][number] {
    return slice.attacks[rng(slice.attacks.length) - 1];
}

// ---- holding it to the wheel ----

// While the wheel's choice stands (madTarget in its turn record), its attacks must be on that creature: a refusal, or
// null when this act is allowed. target: the token the act names; inArea: the tokens an area covers.
export function madRefusal(name: string, madTarget: number | undefined, targetName: string, act: { target?: number; inArea?: number[] }): string | null {
    if (madTarget == null) return null;
    if (act.target === madTarget) return null;
    if (act.inArea?.includes(madTarget)) return null;
    return `${name} is Mad: its attack this turn is on ${targetName}`;
}
