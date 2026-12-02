import { test } from 'node:test';
import assert from 'node:assert/strict';
import { characterToCreature, type SheetData, type Creature } from '../src/creature.ts';
import { madCritOf } from '../src/afflictions.ts';
import { resolveTableAct, type Placed } from '../src/combat.ts';
import { madAttacksOf, madnessWheel, spinWheel, madPlan, madRefusal, type WheelPiece } from '../src/madness.ts';
import { reachableHexes, hexKey } from '../src/board.ts';
import { fixedDice } from './helpers.ts';

const sheet = (id: number, name: string, extra: Partial<SheetData['character']> = {}): SheetData => ({
    character: { id, name, level: 5, max_hp: 30, current_hp: 30, str: 16, dex: 14, con: 14, int: 16, wis: 10, cha: 10, spd: 10, luc: 10,
        spell_stat: 'str', casting_stat: 'int', class_name: 'Reaver', race_base_speed: 30, spell_slots: [4, 2], ...extra },
    ownedWeapons: [
        { id: 10, name: 'Sword', is_equipped: true, category: 'melee', damage_dice: '1d8' },
        { id: 11, name: 'Bow', is_equipped: true, category: 'ranged', damage_dice: '1d6', range_normal: 80, range_long: 320 },
    ],
    learnedSpells: [
        { id: 20, name: 'Blaze', base_level: 1, is_action: true, is_prepared: true, opponent_save_roll: 'DEX', base_damage_dice: '2d6', range: 60 },
        { id: 21, name: 'Spark', base_level: 0, is_action: true, is_prepared: true, attack_type: 'ranged', base_damage_dice: '1d10', range: 120 },
        { id: 22, name: 'Mend', base_level: 0, is_action: true, is_prepared: true, heal_dice: '1d8', range: 5 },
    ],
});
const make = (name: string, on: string[] = [], extra: Partial<SheetData['character']> = {}): Creature =>
    characterToCreature(sheet(1, name, { conditions: Object.fromEntries(on.map((c) => [c, true])), ...extra }));
const piece = (tokenId: number, q: number, creature: Creature | null, party: boolean): WheelPiece => ({ tokenId, hex: { q, r: 0 }, name: creature?.name ?? 'Old summon', creature, party });

test('a Mad attacker: every hit is a crit, a miss is still a miss', () => {
    const at = (tokenId: number, q: number, c: Creature): Placed & { creature: Creature } => ({ tokenId, hex: { q, r: 0 }, name: c.name, creature: c });
    const target = at(2, 1, make('Hound'));
    const hit = (me: Creature) => resolveTableAct(at(1, 0, me), { actionKey: 'w10', target: 2, keepTurns: 0 }, [at(1, 0, me), target], new Set(), fixedDice(17, 5, 4));
    const mad = hit(make('Pip', ['mad']));
    const calm = hit(make('Pip'));
    assert.ok(!('error' in mad) && !('error' in calm));
    if ('error' in mad || 'error' in calm) return;
    assert.equal(mad.outcomes[0].result, 'hit');
    assert.equal(mad.outcomes[0].crit, true);
    assert.equal(calm.outcomes[0].crit, false);
    assert.ok(mad.outcomes[0].damage > calm.outcomes[0].damage);                // two d8 (5 + 4) against one (5)
    const miss = resolveTableAct(at(1, 0, make('Pip', ['mad'])), { actionKey: 'w10', target: 2, keepTurns: 0 }, [at(1, 0, make('Pip', ['mad'])), target], new Set(), fixedDice(1));   // 1 + to-hit 10 (band 4, Might 3, proficiency 3) misses AC 12
    assert.ok(!('error' in miss) && miss.outcomes[0].result === 'miss' && !miss.outcomes[0].crit);
    assert.equal(madCritOf(make('Pip')), null);
    assert.equal(madCritOf(make('Pip', ['mad'])), 'Pip: Mad');
});

test('madness picks from weapons and attack cantrips, never a spell slot or a heal', () => {
    const keys = madAttacksOf(make('Pip', ['mad'])).map((a) => a.name);
    assert.ok(keys.includes('Sword') && keys.includes('Bow') && keys.includes('Spark'));
    assert.ok(!keys.includes('Blaze'));     // a level 1 spell
    assert.ok(!keys.includes('Mend'));      // heals
    // Weakened: only Fists of the weapons
    const weak = madAttacksOf(make('Pip', ['mad', 'weak'])).map((a) => a.key);
    assert.ok(!weak.includes('w10') && weak.includes('fists'));
});

test('reachableHexes: what a walk can reach, walls in the way', () => {
    const open = reachableHexes({ q: 0, r: 0 }, {}, 2);
    assert.equal(open.get('0,0'), 0);
    assert.equal(open.get('2,0'), 2);
    assert.equal(open.has('3,0'), false);
    const walled = reachableHexes({ q: 0, r: 0 }, { terrain: { '1,0': 'block' } }, 2);
    assert.equal(walled.has('1,0'), false);
    assert.equal(walled.has('2,0'), false);       // the long way round costs 3
    assert.equal(reachableHexes({ q: 0, r: 0 }, { terrain: { '1,0': 'block' } }, 3).get('2,0'), 3);
});

test('the wheel: everyone it can reach this turn, friend or foe; not itself, not the downed, not the far away', () => {
    const me = piece(1, 0, make('Pip', ['mad']), true) as WheelPiece & { creature: Creature };
    const friend = piece(2, 3, make('Brann'), true);
    const foe = piece(3, -6, make('Hound'), false);
    const down = piece(4, 1, make('Ivo', [], { current_hp: 0 }), true);
    const far = piece(5, 80, make('Far'), false);
    const summon = piece(6, -2, null, true);          // an old summon: no sheet, never on the wheel
    const everyone = [me, friend, foe, down, far, summon];
    const taken = new Set(everyone.filter((p) => p !== me).map((p) => hexKey(p.hex)));
    const wheel = madnessWheel(me, everyone, reachableHexes(me.hex, {}, 6), taken, new Set());
    assert.deepEqual(wheel.map((s) => [s.name, s.friend]), [['Brann', true], ['Hound', false]]);
    // the sword: walk next to Brann first (2 hexes, 10 ft); the bow and Spark reach from where Pip stands
    const brann = wheel[0];
    assert.equal(brann.attacks.find((a) => a.key === 'w10')?.costFt, 10);
    assert.equal(brann.attacks.find((a) => a.key === 'w11')?.costFt, 0);
    // a wall between them and nowhere to see round it: the Hound is out of sight
    const behind = madnessWheel(me, everyone, new Map([['0,0', 0]]), taken, new Set(['-1,0']));
    assert.deepEqual(behind.map((s) => s.name), ['Brann']);
    // Paralyzed: no wheel at all
    assert.deepEqual(madnessWheel({ ...me, creature: make('Pip', ['mad', 'lock']) }, everyone, reachableHexes(me.hex, {}, 6), taken, new Set()), []);
});

test('the spin and the plan are at random, one slice and one attack each', () => {
    const slices = [
        { tokenId: 2, name: 'Brann', friend: true, attacks: [{ key: 'w10', name: 'Sword', standAt: { q: 2, r: 0 }, costFt: 10 }, { key: 'w11', name: 'Bow', standAt: { q: 0, r: 0 }, costFt: 0 }] },
        { tokenId: 3, name: 'Hound', friend: false, attacks: [{ key: 'w11', name: 'Bow', standAt: { q: 0, r: 0 }, costFt: 0 }] },
    ];
    assert.equal(spinWheel(slices, fixedDice(2))?.name, 'Hound');
    assert.equal(spinWheel(slices, fixedDice(1))?.name, 'Brann');
    assert.equal(spinWheel([], fixedDice(1)), null);
    assert.equal(madPlan(slices[0], fixedDice(1)).key, 'w10');
    assert.equal(madPlan(slices[0], fixedDice(2)).key, 'w11');
});

test('held to the wheel: the attack must be on the one it landed on', () => {
    assert.equal(madRefusal('Pip', undefined, '', { target: 9 }), null);
    assert.equal(madRefusal('Pip', 3, 'Hound', { target: 3 }), null);
    assert.equal(madRefusal('Pip', 3, 'Hound', { inArea: [2, 3] }), null);
    assert.equal(madRefusal('Pip', 3, 'Hound', { target: 2 }), 'Pip is Mad: its attack this turn is on Hound');
    assert.ok(madRefusal('Pip', 3, 'Hound', { inArea: [2] }));
});
