// Opportunity attacks (actions A4, spec: docs/specs/actions.md). Gabriel (2026-12-02): as in 5e, a creature that moves
// out of a foe's reach BY ITS OWN MOVE gives that foe one melee attack, paid for with the foe's reaction. Being pushed
// or pulled doesn't count. The foe is asked with the reaction pop-up (for a monster, the DM is asked).
// These are the pure parts: which attacks are melee and how far they reach, who may strike, and where along a walk the
// mover first leaves someone's reach. The server pauses the walk there and asks
// (apps/server/src/controllers/opportunity.js).
import { lifeOf, whyCantAct, charmedBy } from './afflictions.ts';
import { reachFt } from './combat.ts';
import { distance, hexKey, type Hex } from './board/hex.ts';
import { FEET_PER_HEX } from './board/movement.ts';
import { canSee } from './sight.ts';
import type { Creature, WeaponAction } from './creature.ts';

// ---- which attacks are melee ----

// A monster's attack only says how far it reaches. Up to this far it counts as a melee attack; further it is shot,
// thrown or breathed. (In the pack, 20 and 25 ft are nearly all long limbs, tails and maws; from 30 ft up nearly all
// breaths, sparks and splashes.)
export const MONSTER_MELEE_MAX_FT = 25;

// How far this attack reaches as a melee attack, in feet, or null when it isn't one.
// A character: 10 ft with a reach weapon, else 5 ft (a thrown dagger, "20/60 ft", still stabs at 5 ft); never a bow.
export function meleeReachFt(c: Creature, a: WeaponAction): number | null {
    if (a.hands === 'Reaction') return null;
    if (c.kind === 'monster') {
        const ft = reachFt(a.range);
        return ft <= MONSTER_MELEE_MAX_FT ? ft : null;
    }
    if (a.ranged) return null;
    return a.range.includes('reach') ? 10 : 5;
}

export type OpportunityAttack = { key: string; name: string; reachFt: number };

// The melee attacks c could make at the mover as it leaves. None when c is down or dead, can't act (Paralyzed...),
// or is Charmed by the mover. Only attacks that take the action: an off-hand bonus attack isn't "one melee attack".
export function opportunityAttacksOf(c: Creature, mover: Creature | null): OpportunityAttack[] {
    if (lifeOf(c) !== 'alive' || c.hp.current <= 0) return [];
    if (mover && charmedBy(c, mover)) return [];
    return c.actions.flatMap((a) => {
        const ft = meleeReachFt(c, a);
        return ft == null || whyCantAct(c, a) ? [] : [{ key: a.key, name: a.name, reachFt: ft }];
    });
}

// ---- where along a walk ----

// A foe who may strike as the mover leaves: where it stands and how far its longest melee attack reaches.
// The server only lists foes whose reaction is unspent and who have an opportunity attack (opportunityAttacksOf).
export type Watcher = { tokenId: number; name: string; hex: Hex; reachFt: number };

export const longestReachFt = (attacks: OpportunityAttack[]): number => Math.max(0, ...attacks.map((a) => a.reachFt));

// The first moment a walk leaves someone's reach:
//   step    : the walk is at path[step] (inside the reach) and its next step goes outside
//   pauseAt : where the walk waits while they strike (path[step], unless another token stands there)
//   watchers: everyone it leaves at that same step
export type Leaving = { step: number; pauseAt: Hex; watchers: Watcher[] };

const inReach = (w: Watcher, h: Hex) => distance(w.hex, h) * FEET_PER_HEX <= w.reachFt;

// path      : the walk, from where the mover stands (path[0]) to where it means to go (findWalk in board/terrain.ts)
// taken     : the hexes other tokens stand on (a walk may pass them, but can't pause on them)
// blockers  : what blocks sight. A watcher must see the mover where it leaves from (5e: "a creature you can see").
// disengaged: Disengage (A5) is the one way out. Its walk this turn provokes nothing.
export function firstLeaving(path: Hex[], watchers: Watcher[], taken: Set<string>, blockers: Set<string>,
    { disengaged = false }: { disengaged?: boolean } = {}): Leaving | null {
    if (disengaged) return null;
    for (let step = 0; step + 1 < path.length; step++) {
        const here = path[step], next = path[step + 1];
        const left = watchers.filter((w) => inReach(w, here) && !inReach(w, next) && canSee(w.hex, here, blockers));
        if (left.length === 0) continue;
        const pauseAt = pauseHex(path, step, taken);
        const ready = left.filter((w) => inReach(w, pauseAt));     // all of them, unless it had to pause further back
        if (ready.length) return { step, pauseAt, watchers: ready };
    }
    return null;
}

// Where the walk waits for the attack: the hex it leaves from, or, when another token stands there, the nearest free
// hex before it. path[0] is where the mover stands, so it is always free for it.
function pauseHex(path: Hex[], step: number, taken: Set<string>): Hex {
    for (let i = step; i > 0; i--) if (!taken.has(hexKey(path[i]))) return path[i];
    return path[0];
}
