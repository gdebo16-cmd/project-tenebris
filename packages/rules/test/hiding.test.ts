import { test } from 'node:test';
import assert from 'node:assert/strict';
import { characterToCreature, type SheetData, type Creature } from '../src/creature.ts';
import { monsterToCreature, type PackMonster, type CampaignMonsterRow } from '../src/monster.ts';
import { hideBarOf, awarenessOf, stealthOf, isWatching, whoSees, rollHide, rollSearch, hiddenOf, reveal, isHidden, type Seen } from '../src/hiding.ts';
import { attackEdge } from '../src/afflictions.ts';
import { hexKey, type Hex } from '../src/board/hex.ts';
import { fixedDice } from './helpers.ts';

// Pip: Stealth = Speed (+0) + Endurance (+2) = +2; Awareness = Judgment (+0) + Speed (+0) = +0; level 5, so proficiency +3
const sheet = (extra: Partial<SheetData['character']> = {}): SheetData => ({
    character: { id: 1, name: 'Pip', level: 5, max_hp: 30, current_hp: 30, str: 10, dex: 10, con: 14, int: 10, wis: 10, cha: 10, spd: 10, luc: 10,
        spell_stat: 'str', casting_stat: 'int', class_name: 'Reaver', race_base_speed: 30, ...extra },
    ownedWeapons: [], learnedSpells: [],
});
const pip = (extra: Partial<SheetData['character']> = {}) => characterToCreature(sheet(extra));

const beast: PackMonster = {
    id: 2, name: 'Drake', type: 'beast', threat_level: 2, str: 14, dex: 12, con: 13, int: 3, wis: 14, cha: 6, spd: 12, luc: 10,
    max_hp: 22, armor: 13, speed: { walk: 30, climb: 0, fly: 0, swim: 0 }, attacks: [],
};
const row = (over: Partial<CampaignMonsterRow> = {}): CampaignMonsterRow =>
    ({ id: 7, campaign_id: 3, monster_id: 2, nickname: null, current_hp: 22, temp_hp: 0, conditions: {}, exhaustion: 0, notes: '', ...over });
const drake = (over: Partial<CampaignMonsterRow> = {}): Creature => monsterToCreature(beast, row(over));

const at = (q: number, r: number): Hex => ({ q, r });
const seen = (tokenId: number, creature: Creature, hex: Hex): Seen => ({ tokenId, name: creature.name, hex, creature });

test('the bar is Awareness + proficiency, and the proficiency counts even when trained', () => {
    const d = drake();
    assert.equal(hideBarOf(d), awarenessOf(d) + d.proficiency);
    assert.equal(hideBarOf(pip()), 0 + 3);
    // trained in Awareness: +3 in the skill, and +3 again for the bar
    const trained = pip({ skill_proficiencies: ['Awareness'] } as Partial<SheetData['character']>);
    assert.equal(awarenessOf(trained), 3);
    assert.equal(hideBarOf(trained), 6);
});

test('a foe that is down, unconscious or blinded watches nothing', () => {
    assert.equal(isWatching(drake()), true);
    assert.equal(isWatching(drake({ current_hp: 0 })), false);
    assert.equal(isWatching(drake({ conditions: { out: true } })), false);
    assert.equal(isWatching(drake({ conditions: { blind: true } })), false);
});

test('whoSees: a wall between hides the hex; an open line does not', () => {
    const foes = [seen(2, drake(), at(0, 0))];
    assert.deepEqual(whoSees(at(3, 0), foes, new Set()).map((f) => f.name), ['Drake']);
    // a solid line of wall across the middle
    const wall = new Set([at(1, -1), at(1, 0), at(2, -1), at(1, 1), at(2, 0)].map(hexKey));
    assert.deepEqual(whoSees(at(3, 0), foes, wall), []);
    // a blinded foe sees nothing even in the open
    assert.deepEqual(whoSees(at(3, 0), [seen(2, drake({ conditions: { blind: true } }), at(0, 0))], new Set()), []);
});

test('rollHide: the Stealth roll must reach every watching foe\'s bar (a tie hides)', () => {
    const p = pip();
    const d = drake();
    const bar = hideBarOf(d);
    const foes = [seen(2, d, at(0, 0))];
    const tie = rollHide(p, foes, fixedDice(bar - stealthOf(p)));
    assert.equal(tie.hidden, true);
    assert.equal(tie.total, bar);
    const short = rollHide(p, foes, fixedDice(bar - stealthOf(p) - 1));
    assert.equal(short.hidden, false);
    assert.deepEqual(short.spottedBy, ['Drake']);
    assert.match(short.line, /not hidden, noticed by Drake/);
    // a foe that is down sets no bar
    assert.equal(rollHide(p, [seen(2, drake({ current_hp: 0 }), at(0, 0))], fixedDice(1)).hidden, true);
});

test('rollSearch: finds each hidden foe it could see whose Stealth it reaches', () => {
    const searcher = seen(1, pip(), at(0, 0));        // Awareness +0
    const near = { ...seen(2, drake(), at(2, 0)), stealth: 12 };
    const sneaky = { ...seen(3, drake(), at(-2, 0)), stealth: 15 };
    const walledOff = { ...seen(4, drake(), at(0, 3)), stealth: 5 };
    const wall = new Set([at(0, 2), at(-1, 2), at(1, 1)].map(hexKey));
    const r = rollSearch(searcher, [near, sneaky, walledOff], wall, fixedDice(12));
    assert.deepEqual(r.found, [2]);
    assert.match(r.line, /Awareness 12 \(rolled 12\): finds Drake/);
    assert.match(rollSearch(searcher, [sneaky], wall, fixedDice(3)).line, /finds nothing/);
});

test('the hidden record: cleaned on the way in, and revealed by token id', () => {
    assert.deepEqual(hiddenOf(null), {});
    assert.deepEqual(hiddenOf({ 5: 14, x: 3, 6: 'a' }), { 5: 14 });
    const h = { 5: 14, 6: 9 };
    assert.deepEqual(reveal(h, [5]), { 6: 9 });
    assert.equal(isHidden(h, 6), true);
    assert.equal(isHidden(h, 7), false);
});

test('attackEdge: attacking from hiding has advantage; attacking a hidden creature disadvantage', () => {
    const p = pip();
    const d = drake();
    const from = attackEdge(p, d, 5, null, { attackerHidden: true });
    assert.equal(from.edge, 'advantage');
    assert.deepEqual(from.advantage, ['Pip: hidden']);
    const on = attackEdge(d, p, 5, null, { targetHidden: true });
    assert.equal(on.edge, 'disadvantage');
    assert.deepEqual(on.disadvantage, ['Pip is hidden']);
    assert.equal(attackEdge(p, d, 5, null, { attackerHidden: true, targetHidden: true }).edge, null);
});
