// Reactions on a trigger (turn economy E2b)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { characterToCreature, type SheetData } from '../src/creature.ts';
import { resolveTableAct, type Placed } from '../src/combat.ts';
import { reactionOptions, reactionOffers, applyReactions, strikeDamage, ruleOf, type Reactor, type Happening } from '../src/reactions.ts';
import { fixedDice, maxDice } from './helpers.ts';

const sheet = (id: number, name: string, spells: SheetData['learnedSpells'] = []): SheetData => ({
    character: { id, name, level: 5, max_hp: 30, current_hp: 30, str: 16, dex: 14, con: 14, int: 16, wis: 10, cha: 10, spd: 10, luc: 10,
        spell_stat: 'str', casting_stat: 'int', class_name: 'Reaver', race_base_speed: 30, spell_slots: [4, 2, 2], class_saving_throws: ['DEX'] },
    ownedWeapons: [{ id: 10, name: 'Sword', is_equipped: true, category: 'melee', damage_dice: '1d8' }],
    learnedSpells: spells,
});
const aegis = { id: 375, name: 'Force Aegis', base_level: 1, is_action: true, is_prepared: true, action_type: 'reaction', range: 0 };
const blaze = { id: 20, name: 'Blaze', base_level: 1, is_action: true, is_prepared: true, opponent_save_roll: 'DEX', base_damage_dice: '2d6', range: 60 };
const spellbreak = { id: 180, name: 'Spellbreak', base_level: 3, is_action: true, is_prepared: true, action_type: 'reaction', range: 60 };

const bram = characterToCreature(sheet(1, 'Bram', [aegis, spellbreak]));
const hound = characterToCreature(sheet(2, 'Hound', [blaze]));
const reactor = (tokenId: number, c: typeof bram, hex: { q: number; r: number }, side: 'party' | 'foe', free = true): Reactor =>
    ({ tokenId, hex, name: c.name, side, free, options: reactionOptions(c) });

test('reactionOptions: only listed reaction spells with a slot left', () => {
    assert.deepEqual(reactionOptions(bram).map((o) => o.name).sort(), ['Force Aegis', 'Spellbreak']);
    const noSlots = { ...bram, spellcasting: { ...bram.spellcasting, usedSlots: { 1: 4, 3: 0 } } };
    assert.deepEqual(reactionOptions(noSlots).map((o) => o.name), ['Spellbreak']);        // level 1 slots all used
    assert.equal(ruleOf('Force Aegis')?.ac, 5);
    assert.equal(ruleOf('Downy Descent'), null);                                          // falling isn't on the board
});

test('a hit sets off Force Aegis for the one hit, and +5 AC can turn it into a miss', () => {
    const me: Placed & { creature: typeof hound } = { tokenId: 2, hex: { q: 1, r: 0 }, name: 'Hound', creature: hound };
    const target: Placed = { tokenId: 1, hex: { q: 0, r: 0 }, name: 'Bram', creature: bram };
    const sword = hound.actions[0];
    // roll 12 + to-hit: a hit against Bram's AC, but not against AC + 5
    const ac = bram.armorClass.value;
    const natural = ac - sword.hit + 1;
    const result = resolveTableAct(me, { actionKey: sword.key, target: 1, keepTurns: 0 }, [me, target], new Set(), fixedDice(natural, 4));
    assert.ok(!('error' in result));
    assert.equal(result.outcomes[0].result, 'hit');
    const h: Happening = { actorTokenId: 2, actorHex: me.hex, kind: 'weapon', outcomes: result.outcomes };
    const offers = reactionOffers(h, [reactor(1, bram, target.hex, 'party'), reactor(2, hound, me.hex, 'foe')]);
    assert.equal(offers.length, 1);
    const aegisOffer = offers[0].options.find((o) => o.name === 'Force Aegis')!;
    assert.equal(aegisOffer.forTokenId, 1);
    assert.ok(!offers[0].options.some((o) => o.name === 'Spellbreak'));                  // no spell was cast
    const after = applyReactions(result, [{ reactorName: 'Bram', option: aegisOffer }], () => ac);
    assert.equal(after.result.outcomes[0].result, 'miss');
    assert.equal(after.result.outcomes[0].damage, 0);
    assert.match(after.lines[0], /becomes a miss/);
    assert.equal(result.outcomes[0].result, 'hit');                                       // the original is untouched
});

test('a spent reaction is never offered, and a spell cast nearby sets off Spellbreak, which cancels it', () => {
    const h: Happening = { actorTokenId: 2, actorHex: { q: 3, r: 0 }, kind: 'spell', outcomes: [] };
    assert.equal(reactionOffers(h, [reactor(1, bram, { q: 0, r: 0 }, 'party', false)]).length, 0);
    const offers = reactionOffers(h, [reactor(1, bram, { q: 0, r: 0 }, 'party'), reactor(2, hound, { q: 3, r: 0 }, 'foe')]);
    const sb = offers[0].options.find((o) => o.name === 'Spellbreak')!;
    assert.ok(sb);
    const cast = { actionName: 'Blaze', kind: 'spell' as const, castLevel: 1, usedSlots: null, area: null,
        outcomes: [{ tokenId: 1, name: 'Bram', result: 'failed' as const, toHit: null, save: null, crit: false, damage: 9, heal: 0, beams: null }] };
    const after = applyReactions(cast, [{ reactorName: 'Bram', option: sb }], () => 10);
    assert.equal(after.result.outcomes.length, 0);
    assert.match(after.lines[0], /fizzles/);
    // too far: 60 ft reach, 13 hexes = 65 ft
    assert.equal(reactionOffers({ ...h, actorHex: { q: 13, r: 0 } }, [reactor(1, bram, { q: 0, r: 0 }, 'party')]).length, 0);
});

test('an ally reaction: Pebble Shield guards a friend within 5 ft, not one further off', () => {
    const shield = { ...reactionOptions(bram)[0], name: 'Pebble Shield', rule: ruleOf('Pebble Shield')! };
    const guard: Reactor = { tokenId: 5, hex: { q: 0, r: 1 }, name: 'Guard', side: 'party', free: true, options: [shield] };
    const friend: Reactor = { tokenId: 1, hex: { q: 0, r: 0 }, name: 'Bram', side: 'party', free: true, options: [] };
    const hit = { tokenId: 1, name: 'Bram', result: 'hit' as const, toHit: { natural: 12, total: 15 }, save: null, crit: false, damage: 5, heal: 0, beams: null };
    const h: Happening = { actorTokenId: 9, actorHex: { q: 2, r: 0 }, kind: 'weapon', outcomes: [hit] };
    assert.equal(reactionOffers(h, [guard, friend])[0].options[0].forTokenId, 1);
    assert.equal(reactionOffers(h, [{ ...guard, hex: { q: 0, r: 3 } }, friend]).length, 0);
});

test('strikeDamage rolls the dice', () => {
    assert.equal(strikeDamage('3d8', maxDice), 24);
});
