// Reactions on a trigger (turn economy E2b, spec: docs/specs/turn-economy.md item 11). A reaction is never picked on its
// own: when someone else's act sets off a reaction's condition (being targeted, being hit, taking damage, a spell being
// cast nearby, an attack being made nearby), the server pauses that act and asks the reaction's owner (the player, or the
// DM for a monster) whether to use it. These are the pure parts: which reactions an act sets off, and what a "yes" does
// to the act's result. The pausing, asking and saving are the server's (apps/server/src/controllers/reactionAsk.js).
//
// The content pack says nothing about WHEN a reaction happens, so REACTIONS below says it, by name. A reaction that
// isn't listed is never offered. To add one: a line here (its name in lower case), nothing else.
import { distance, type Hex } from './board/hex.ts';
import { rollDice, type Rng } from './dice.ts';
import { spendSlot } from './sheetState.ts';
import type { Creature } from './creature.ts';
import type { ActResolved, Outcome } from './combat.ts';

export type ReactionTrigger =
    | 'targeted'        // the subject is targeted by an attack or a spell
    | 'hit'             // the subject is hit by an attack (weapon or spell attack)
    | 'damaged'         // the subject takes damage
    | 'spell_cast'      // someone within reach casts a spell (the subject is the caster)
    | 'attack_made';    // someone within reach makes an attack roll (the subject is the attacker)

export type ReactionRule = {
    trigger: ReactionTrigger;
    // targeted / hit / damaged: whose being targeted sets it off. 'self': the reactor's own; 'ally': the reactor or anyone
    // on its side within reachFt of it.
    who: 'self' | 'ally';
    reachFt: number;              // ally: how near the ally; spell_cast / attack_made: how near the actor; self: how
                                  // near the actor must be (0: any distance)
    only?: 'weapon' | 'spell';    // only an act of this kind sets it off
    ac?: number;                  // + AC against the triggering attack (a hit can become a miss)
    reduce?: number;              // the triggering damage is cut by this much
    strike?: string;              // the actor takes this much damage (dice)
    counter?: true;               // the triggering spell does nothing (its slot is still spent)
    retort?: true;                // the reactor casts its own reaction spell at the actor (a target act, rolled as usual)
};

const self = (trigger: ReactionTrigger, extra: Partial<ReactionRule> = {}): ReactionRule => ({ trigger, who: 'self', reachFt: 0, ...extra });

export const REACTIONS: Record<string, ReactionRule> = {
    // spells
    'pebble shield':       { trigger: 'hit', who: 'ally', reachFt: 5, ac: 2 },
    'force aegis':         self('hit', { ac: 5 }),
    'spellbreak':          { trigger: 'spell_cast', who: 'self', reachFt: 60, counter: true },
    'infernal retort':     self('damaged', { reachFt: 60, retort: true }),
    // monsters
    'flash of cinders':    self('hit', { reachFt: 5 }),
    'sudden stillness':    self('targeted', { only: 'weapon', ac: 2 }),
    'papery evasion':      self('targeted', { only: 'weapon', ac: 2 }),
    'sidestep':            self('targeted', { only: 'weapon', ac: 2 }),
    'interposing plate':   { trigger: 'targeted', who: 'ally', reachFt: 5, only: 'weapon', ac: 2 },
    'granular guard':      self('hit', { ac: 2 }),
    'spore burst':         self('damaged', { reachFt: 10, strike: '2d6' }),
    'tempered rebuke':     self('damaged', { reachFt: 5, only: 'weapon', strike: '3d8' }),
    'return to sender':    self('hit', { only: 'spell', reduce: 10, strike: '3d8' }),
    'toll for the living': { trigger: 'spell_cast', who: 'self', reachFt: 30, strike: '4d8' },
    'backdraft':           self('damaged', { reachFt: 15, strike: '4d8' }),
    'measured judgment':   { trigger: 'attack_made', who: 'self', reachFt: 30, ac: 2 },
    'unmake effect':       self('targeted', { only: 'spell', ac: 2, reduce: 20 }),
    'royal decree':        self('targeted', { ac: 2, strike: '3d8' }),
    'bark of ages':        self('damaged', { reachFt: 20, reduce: 20, strike: '4d8' }),
    'cut and run':         self('damaged'),
};

export const ruleOf = (name: string): ReactionRule | null => REACTIONS[name.trim().toLowerCase()] ?? null;

// One reaction a creature has ready: a reaction spell it can still cast, or a reaction feature
export type ReactionOption = { key: string; name: string; source: 'spell' | 'feature'; level: number; rule: ReactionRule };

export function reactionOptions(c: Creature): ReactionOption[] {
    const out: ReactionOption[] = [];
    for (const s of c.spells) {
        const rule = s.tile === 'reaction' ? ruleOf(s.name) : null;
        if (!rule) continue;
        if ('error' in spendSlot(c.spellcasting.slots, c.spellcasting.usedSlots, s.base_level)) continue;     // no slot left
        out.push({ key: s.key, name: s.name, source: 'spell', level: s.base_level, rule });
    }
    for (const f of c.features) {
        const rule = f.action_type === 'reaction' ? ruleOf(f.name) : null;
        if (rule) out.push({ key: f.key, name: f.name, source: 'feature', level: 0, rule });
    }
    return out;
}

// ---- which reactions an act sets off ----

// Everyone on the board who might react: their place, their side, whether their reaction is still unspent, and
// what reactions they have ready (reactionOptions)
export type Reactor = { tokenId: number; hex: Hex; name: string; side: 'party' | 'foe'; free: boolean; options: ReactionOption[] };
export type Happening = { actorTokenId: number; actorHex: Hex; kind: 'weapon' | 'spell'; outcomes: Outcome[] };
// One question for one reactor: the reactions the act set off for it, each with whom it is for (forTokenId)
export type Offer = { tokenId: number; options: (ReactionOption & { forTokenId: number })[] };

const feet = (a: Hex, b: Hex) => distance(a, b) * 5;

function setsOff(rule: ReactionRule, me: Reactor, h: Happening, everyone: Reactor[]): number | null {
    if (rule.only && rule.only !== h.kind) return null;
    const actor = everyone.find((r) => r.tokenId === h.actorTokenId);
    if (rule.trigger === 'spell_cast' || rule.trigger === 'attack_made') {
        if (rule.trigger === 'spell_cast' && h.kind !== 'spell') return null;
        if (rule.trigger === 'attack_made' && !h.outcomes.some((o) => o.toHit)) return null;
        if (actor && actor.side === me.side) return null;                 // not against its own side
        return feet(me.hex, h.actorHex) <= rule.reachFt ? h.actorTokenId : null;
    }
    if (rule.reachFt > 0 && rule.who === 'self' && feet(me.hex, h.actorHex) > rule.reachFt) return null;
    for (const o of h.outcomes) {
        if (o.result === 'heal') continue;                                  // being healed sets nothing off
        const met = rule.trigger === 'targeted' || (rule.trigger === 'hit' && o.result === 'hit') || (rule.trigger === 'damaged' && o.damage > 0);
        if (!met) continue;
        if (o.tokenId === me.tokenId) return o.tokenId;
        if (rule.who !== 'ally') continue;
        const subject = everyone.find((r) => r.tokenId === o.tokenId);
        if (subject && subject.side === me.side && feet(me.hex, subject.hex) <= rule.reachFt) return o.tokenId;
    }
    return null;
}

export function reactionOffers(h: Happening, everyone: Reactor[]): Offer[] {
    const offers: Offer[] = [];
    for (const me of everyone) {
        if (me.tokenId === h.actorTokenId || !me.free) continue;
        const options = me.options.flatMap((opt) => {
            const forTokenId = setsOff(opt.rule, me, h, everyone);
            return forTokenId == null ? [] : [{ ...opt, forTokenId }];
        });
        if (options.length) offers.push({ tokenId: me.tokenId, options });
    }
    return offers;
}

// ---- what a "yes" does ----

export type Chosen = { reactorName: string; option: ReactionOption & { forTokenId: number } };

// The act's result after the reactions used (counter first, then armour, then cut damage), and a line for the feed for
// each. Strikes and retorts hit the actor, so the server rolls them as acts of their own (strikeDamage, retort).
// armorOf: a token's armour class.
export function applyReactions(result: ActResolved, chosen: Chosen[], armorOf: (tokenId: number) => number): { result: ActResolved; lines: string[] } {
    let out: ActResolved = { ...result, outcomes: result.outcomes.map((o) => ({ ...o })) };
    const lines: string[] = [];
    for (const { reactorName, option } of chosen) {
        const r = option.rule;
        const said = `${reactorName} reacts: ${option.name}`;
        if (r.counter && out.kind === 'spell') {
            out = { ...out, outcomes: [], area: null };
            lines.push(`${said}, and ${out.actionName} fizzles`);
            continue;
        }
        const turned: string[] = [];
        if (r.ac) {
            const whom = r.trigger === 'attack_made' ? out.outcomes : out.outcomes.filter((o) => o.tokenId === option.forTokenId);
            for (const o of whom) {
                if (o.result !== 'hit' || !o.toHit || o.crit) continue;
                if (o.toHit.total < armorOf(o.tokenId) + r.ac) { o.result = 'miss'; o.damage = 0; turned.push(o.name); }
            }
        }
        if (r.reduce) {
            const o = out.outcomes.find((x) => x.tokenId === option.forTokenId);
            if (o && o.damage > 0) o.damage = Math.max(0, o.damage - r.reduce);
        }
        const bits = [r.ac ? `+${r.ac} AC` : '', r.reduce ? `${r.reduce} less damage` : '', turned.length ? `the hit on ${turned.join(', ')} becomes a miss` : ''].filter(Boolean);
        lines.push(bits.length ? `${said} (${bits.join('; ')})` : said);
    }
    return { result: out, lines };
}

// A strike back: how much damage the actor takes
export const strikeDamage = (dice: string, rng: Rng): number => rollDice(dice, rng).total;
