import { test } from 'node:test';
import assert from 'node:assert/strict';
import { characterToCreature, type SheetData, type Creature } from '../src/creature.ts';
import { monsterToCreature, type PackMonster, type CampaignMonsterRow } from '../src/monster.ts';
import { meleeReachFt, opportunityAttacksOf, longestReachFt, firstLeaving, MONSTER_MELEE_MAX_FT, type Watcher } from '../src/opportunity.ts';
import { hexKey, type Hex } from '../src/board/hex.ts';

// A character with a sword, a bow, a thrown dagger and a glaive (reach)
const sheet = (extra: Partial<SheetData['character']> = {}): SheetData => ({
    character: { id: 1, name: 'Pip', level: 5, max_hp: 30, current_hp: 30, str: 16, dex: 14, con: 14, int: 10, wis: 10, cha: 10, spd: 10, luc: 10,
        spell_stat: 'str', casting_stat: 'int', class_name: 'Reaver', race_base_speed: 30, ...extra },
    ownedWeapons: [
        { id: 10, name: 'Sword', is_equipped: true, category: 'melee', damage_dice: '1d8' },
        { id: 11, name: 'Bow', is_equipped: true, category: 'ranged', damage_dice: '1d6', range_normal: 80, range_long: 320 },
        { id: 12, name: 'Dagger', is_equipped: true, category: 'melee', damage_dice: '1d4', range_normal: 20, range_long: 60, properties: ['thrown'] },
        { id: 13, name: 'Glaive', is_equipped: true, category: 'melee', damage_dice: '1d10', properties: ['reach', 'two-handed'] },
    ],
    learnedSpells: [],
});
const pip = (extra: Partial<SheetData['character']> = {}) => characterToCreature(sheet(extra));

// A monster with a bite (5 ft), a tail (20 ft) and a spit (60 ft)
const beast: PackMonster = {
    id: 2, name: 'Drake', type: 'beast', threat_level: 2, str: 14, dex: 12, con: 13, int: 3, wis: 10, cha: 6, spd: 10, luc: 10,
    max_hp: 22, armor: 13, speed: { walk: 30, climb: 0, fly: 0, swim: 0 },
    attacks: [
        { name: 'Bite', stat: 'str', damage_dice: '1d8', reach: 5, action_type: 'action' },
        { name: 'Tail', stat: 'str', damage_dice: '1d6', reach: 20, action_type: 'action' },
        { name: 'Spit', stat: 'dex', damage_dice: '2d6', reach: 60, action_type: 'action' },
    ],
};
const row = (over: Partial<CampaignMonsterRow> = {}): CampaignMonsterRow =>
    ({ id: 7, campaign_id: 3, monster_id: 2, nickname: null, current_hp: 22, temp_hp: 0, conditions: {}, exhaustion: 0, notes: '', ...over });
const drake = (over: Partial<CampaignMonsterRow> = {}): Creature => monsterToCreature(beast, row(over));

const names = (c: Creature, mover: Creature | null = null) => opportunityAttacksOf(c, mover).map((a) => `${a.name} ${a.reachFt}`);

test('a character: melee weapons and Fists strike at 5 ft, a reach weapon at 10 ft, a bow never', () => {
    const c = pip();
    assert.deepEqual(names(c).sort(), ['Dagger 5', 'Fists 5', 'Glaive 10', 'Sword 5']);
    assert.equal(meleeReachFt(c, c.actions.find((a) => a.name === 'Bow')!), null);
    assert.equal(longestReachFt(opportunityAttacksOf(c, null)), 10);
});

test(`a monster: its attacks up to ${MONSTER_MELEE_MAX_FT} ft are melee, further ones are not`, () => {
    assert.deepEqual(names(drake()), ['Bite 5', 'Tail 20']);
});

test('no opportunity attack when down, unable to act, or Charmed by the mover', () => {
    assert.deepEqual(names(drake({ current_hp: 0 })), []);
    assert.deepEqual(names(drake({ conditions: { lock: true } })), []);                  // Paralyzed
    const charmed = drake({ conditions: { charm: { by: 'character:1', name: 'Pip', dc: 13 } } });
    assert.deepEqual(names(charmed, pip()), []);                                         // Pip charmed it
    assert.equal(names(charmed, drake()).length, 2);                                     // anyone else: as usual
    assert.deepEqual(names(pip({ current_hp: 0 })), []);                                 // a dying character
});

// ---- the walk ----

const line = (...qs: number[]): Hex[] => qs.map((q) => ({ q, r: 0 }));
const watcher = (tokenId: number, q: number, reachFt = 5, r = 0): Watcher => ({ tokenId, name: `W${tokenId}`, hex: { q, r }, reachFt });
const none = new Set<string>();

test('the walk pauses on the last hex inside the reach', () => {
    const w = watcher(1, 0);                                     // stands at 0, reaches 5 ft (the hexes next to it)
    const out = firstLeaving(line(1, 2, 3), [w], none, none);
    assert.deepEqual(out, { step: 0, pauseAt: { q: 1, r: 0 }, watchers: [w] });
});

test('walking past a foe: in its reach for two hexes, then out', () => {
    const w = watcher(1, 0, 5, 1);                               // just off the line: next to hexes 0 and 1
    const out = firstLeaving(line(-2, -1, 0, 1, 2), [w], none, none);
    assert.equal(out?.step, 3);
    assert.deepEqual(out?.pauseAt, { q: 1, r: 0 });
});

test('moving inside the reach, or towards the foe, provokes nothing', () => {
    assert.equal(firstLeaving(line(3, 2, 1), [watcher(1, 0)], none, none), null);
    assert.equal(firstLeaving(line(1, 1), [watcher(1, 0)], none, none), null);
    assert.equal(firstLeaving(line(4, 3, 2), [watcher(1, 0, 10)], none, none), null);
});

test('a 10 ft reach: the walk leaves it one hex further out', () => {
    const out = firstLeaving(line(1, 2, 3, 4), [watcher(1, 0, 10)], none, none);
    assert.equal(out?.step, 1);
    assert.deepEqual(out?.pauseAt, { q: 2, r: 0 });
});

test('two foes left at the same step are both asked; the earlier one comes first', () => {
    const a = watcher(1, 0), b = watcher(2, 1, 5, -1);          // b: next to hex 1 too, and not next to 2
    const both = firstLeaving(line(1, 2, 3), [a, b], none, none);
    assert.deepEqual(both?.watchers.map((w) => w.tokenId), [1, 2]);
    const later = watcher(3, 3);                                 // reached at 2-4, left at 4 -> 5
    assert.equal(firstLeaving(line(1, 2, 3, 4, 5), [later, a], none, none)?.watchers[0].tokenId, 1);
});

test('another token on the hex it leaves from: it pauses on the free hex before', () => {
    const w = watcher(1, 0, 10);
    const out = firstLeaving(line(1, 2, 3), [w], new Set([hexKey({ q: 2, r: 0 })]), none);
    assert.deepEqual(out?.pauseAt, { q: 1, r: 0 });              // 2 is taken; 1 is still in the 10 ft reach
    const short = firstLeaving(line(0, 1, 2), [watcher(1, -1, 5)], new Set([hexKey({ q: 0, r: 0 })]), none);
    assert.deepEqual(short?.pauseAt, { q: 0, r: 0 });            // path[0] is the mover's own hex: always free for it
});

test("a foe that can't see the mover leave gets nothing", () => {
    const w = watcher(1, 0, 10);
    const wall = new Set([hexKey({ q: 1, r: 0 })]);
    assert.equal(firstLeaving(line(2, 3), [w], none, wall), null);
});

test('Disengage (A5): the walk provokes nothing', () => {
    assert.equal(firstLeaving(line(1, 2), [watcher(1, 0)], none, none, { disengaged: true }), null);
});
