import { test } from 'node:test';
import assert from 'node:assert/strict';
import { characterToCreature, type SheetData, type Creature } from '../src/creature.ts';
import { attackEdge, saveEdge, whyCantAct, edgeText, cleanConditions, cleanExhaustion, MAX_EXHAUSTION } from '../src/afflictions.ts';
import { resolveTableAct, outcomeLine, normalRangeFt, type Placed } from '../src/combat.ts';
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
    ],
});
// a creature with these conditions on (and this much exhaustion)
const make = (name: string, on: string[] = [], exhaustion = 0): Creature =>
    characterToCreature(sheet(1, name, { conditions: Object.fromEntries(on.map((c) => [c, true])), exhaustion }));
const at = (tokenId: number, q: number, creature: Creature): Placed & { creature: Creature } => ({ tokenId, hex: { q, r: 0 }, name: creature.name, creature });

// ---- reading what is stored ----

test('an old "sleep" is read as "grabbed", and exhaustion stays 0 to 8', () => {
    assert.deepEqual(cleanConditions({ sleep: true, blind: false }), { grabbed: true, blind: false });
    assert.deepEqual(cleanConditions({ sleep: true, grabbed: false }), { grabbed: false });   // the new name wins
    assert.deepEqual(cleanConditions(null), {});
    assert.equal(MAX_EXHAUSTION, 8);
    assert.equal(cleanExhaustion(10), 8);
    assert.equal(cleanExhaustion(-2), 0);
    assert.equal(make('Old', ['sleep']).conditions.grabbed, true);
});

// ---- attacks ----

test('the attacker: Blinded, Poisoned, Panicked, Grounded and Exhaustion 2 give disadvantage', () => {
    const foe = make('Hound');
    for (const c of ['blind', 'disease', 'panic', 'ground']) assert.equal(attackEdge(make('Pip', [c]), foe, 5, null).edge, 'disadvantage', c);
    assert.equal(attackEdge(make('Pip', [], 2), foe, 5, null).edge, 'disadvantage');
    assert.equal(attackEdge(make('Pip', [], 1), foe, 5, null).edge, null);
    assert.equal(attackEdge(make('Pip', ['charm', 'mad', 'bleed']), foe, 5, null).edge, null);   // no roll change
});

test('the target: Deafened, Paralyzed, Unconscious, Grabbed and Exhaustion 3 give advantage', () => {
    const me = make('Pip');
    for (const c of ['deaf', 'lock', 'out', 'grabbed']) assert.equal(attackEdge(me, make('Hound', [c]), 30, null).edge, 'advantage', c);
    assert.equal(attackEdge(me, make('Hound', [], 3), 30, null).edge, 'advantage');
});

test('a Grounded target: advantage from 5 ft, disadvantage from further', () => {
    const me = make('Pip');
    const down = make('Hound', ['ground']);
    assert.equal(attackEdge(me, down, 5, null).edge, 'advantage');
    assert.equal(attackEdge(me, down, 10, null).edge, 'disadvantage');
});

test('long range: past a weapon\'s first number is disadvantage; one-number weapons have none', () => {
    assert.equal(normalRangeFt('80/320 ft'), 80);
    assert.equal(normalRangeFt('5 ft'), null);
    assert.equal(normalRangeFt('10 ft (reach)'), null);
    const me = make('Pip');
    const foe = make('Hound');
    assert.equal(attackEdge(me, foe, 80, 80).edge, null);
    assert.deepEqual(attackEdge(me, foe, 85, 80).disadvantage, ['long range (past 80 ft)']);
});

test('advantage and disadvantage cancel, and the feed still says why', () => {
    const w = attackEdge(make('Pip', ['blind']), make('Hound', ['lock']), 5, null);
    assert.equal(w.edge, null);
    assert.equal(edgeText(w, null), ' (advantage and disadvantage cancel: Hound: Paralyzed; Pip: Blinded)');
    assert.equal(edgeText(attackEdge(make('Pip'), make('Hound'), 5, null), null), '');
});

// ---- saves ----

test('saves: advantage, disadvantage and failing on its own', () => {
    assert.equal(saveEdge(make('A', ['deaf']), 'cha').edge, 'disadvantage');
    assert.equal(saveEdge(make('A', ['deaf']), 'dex').edge, null);
    assert.equal(saveEdge(make('A', ['mad']), 'str').edge, 'advantage');
    assert.equal(saveEdge(make('A', ['bleed']), 'dex').edge, 'disadvantage');
    assert.equal(saveEdge(make('A', ['weak']), 'str').fail, 'A: Weakened');
    assert.equal(saveEdge(make('A', ['weak']), 'wis').edge, 'disadvantage');
    assert.equal(saveEdge(make('A', ['lock']), 'dex').fail, 'A: Paralyzed');
    assert.equal(saveEdge(make('A', ['lock']), 'wis').fail, null);
    assert.equal(saveEdge(make('A', [], 1), 'luc').edge, 'disadvantage');      // exhaustion 1: every save, Luck too
    assert.equal(saveEdge(make('A', [], 4), 'wis').fail, 'A: Exhaustion 4');
    assert.equal(saveEdge(make('A', ['mad', 'disease']), 'str').edge, null);   // advantage + disadvantage cancel
});

// ---- who can act ----

test('Paralyzed, Unconscious and Exhaustion 5 can\'t act; Weakened keeps Fists and spells', () => {
    const sword = (c: Creature) => c.actions.find((a) => a.name === 'Sword')!;
    const fists = (c: Creature) => c.actions.find((a) => a.key === 'fists')!;
    assert.match(whyCantAct(make('Pip', ['lock']), null)!, /can't act \(Paralyzed\)/);
    assert.match(whyCantAct(make('Pip', ['out']), null)!, /Unconscious/);
    assert.match(whyCantAct(make('Pip', [], 5), null)!, /Exhaustion 5/);
    assert.equal(whyCantAct(make('Pip', [], 4), null), null);
    const weak = make('Pip', ['weak']);
    assert.match(whyCantAct(weak, sword(weak))!, /dropped their weapon/);
    assert.equal(whyCantAct(weak, fists(weak)), null);
    assert.equal(whyCantAct(weak, null), null);                                // a spell
    const weakMonster: Creature = { ...weak, kind: 'monster' };                // monster attacks aren't marked as weapons yet
    assert.equal(whyCantAct(weakMonster, sword(weak)), null);
});

// ---- on the table ----

test('on the table: a Blinded attacker rolls two d20s and keeps the lower', () => {
    const pip = make('Pip', ['blind']);
    const me = at(1, 0, pip);
    const foe = at(2, 1, make('Hound'));
    const sword = pip.actions.find((a) => a.name === 'Sword')!;
    const r = resolveTableAct(me, { actionKey: sword.key, target: 2, keepTurns: 0 }, [me, foe], new Set(), fixedDice(18, 1));
    assert.ok(!('error' in r));
    const o = r.outcomes[0];
    assert.equal(o.toHit!.natural, 1);
    assert.equal(o.result, 'miss');
    assert.equal(outcomeLine(o, true), `Hound: miss (${1 + sword.hit}) with disadvantage (rolled 18 and 1; Pip: Blinded)`);
    assert.equal(outcomeLine(o, false), 'Hound: miss with disadvantage (Pip: Blinded)');   // no dice for players who don't see numbers
});

test('on the table: the bow past 80 ft has disadvantage', () => {
    const pip = make('Pip');
    const me = at(1, 0, pip);
    const foe = at(2, 20, make('Hound'));                // 20 hexes = 100 ft
    const bow = pip.actions.find((a) => a.name === 'Bow')!;
    const r = resolveTableAct(me, { actionKey: bow.key, target: 2, keepTurns: 0 }, [me, foe], new Set(), fixedDice(20, 2));
    assert.ok(!('error' in r));
    assert.equal(r.outcomes[0].toHit!.natural, 2);
    assert.match(outcomeLine(r.outcomes[0], false), /with disadvantage \(long range \(past 80 ft\)\)/);
});

test('on the table: a Paralyzed target fails a DEX save on its own; a Paralyzed caster is refused', () => {
    const pip = make('Pip');
    const blaze = pip.spells.find((s) => s.name === 'Blaze')!;
    const me = at(1, 0, pip);
    const stuck = at(2, 3, make('Hound', ['lock']));
    // only the damage dice are rolled (3 + 4): the Paralyzed save rolls nothing
    const r = resolveTableAct(me, { actionKey: blaze.key, area: { kind: 'circle', at: { q: 3, r: 0 }, sizeFt: 5 }, keepTurns: 0 }, [me, stuck], new Set(), fixedDice(3, 4));
    assert.ok(!('error' in r));
    assert.equal(r.outcomes[0].result, 'failed');
    assert.equal(r.outcomes[0].damage, 7);
    assert.match(outcomeLine(r.outcomes[0], true), /failed the .+ save on its own \(Hound: Paralyzed\), 7 damage/);

    const frozen = make('Pip', ['lock']);
    const r2 = resolveTableAct(at(1, 0, frozen), { actionKey: blaze.key, target: 2, keepTurns: 0 }, [at(1, 0, frozen), stuck], new Set(), fixedDice());
    assert.ok('error' in r2 && /can't act/.test(r2.error));
});

// ---- Dodge and Help (actions A3) ----

test('Dodge: attacks against it have disadvantage and its Precision saves advantage, while it can act', () => {
    const me = make('Pip');
    assert.deepEqual(attackEdge(me, make('Hound'), 5, null, { dodging: true }).disadvantage, ['Hound: Dodging']);
    assert.equal(attackEdge(me, make('Hound', ['out']), 5, null, { dodging: true }).edge, 'advantage');   // an Unconscious dodger isn't dodging
    assert.equal(saveEdge(make('A'), 'dex', true).edge, 'advantage');
    assert.equal(saveEdge(make('A'), 'con', true).edge, null);
});

test('Help: the next attack by someone else has advantage, and is used up', () => {
    const pip = make('Pip');
    const me = at(1, 0, pip);
    const foe = at(2, 1, make('Hound'));
    const sword = pip.actions.find((a) => a.name === 'Sword')!;
    const helped = new Map([[2, { helperTokenId: 3, name: 'Bram' }]]);
    const r = resolveTableAct(me, { actionKey: sword.key, target: 2, keepTurns: 0 }, [me, foe], new Set(), fixedDice(4, 15, 3), { helped });
    assert.ok(!('error' in r));
    assert.equal(r.outcomes[0].toHit!.natural, 15);
    assert.deepEqual(r.usedHelp, [2]);
    assert.match(outcomeLine(r.outcomes[0], false), /with advantage \(helped by Bram\)/);
    // the helper's own attack gets no advantage from its own Help, and doesn't use it up
    const own = new Map([[2, { helperTokenId: 1, name: 'Pip' }]]);
    const r2 = resolveTableAct(me, { actionKey: sword.key, target: 2, keepTurns: 0 }, [me, foe], new Set(), fixedDice(4, 3), { helped: own });
    assert.ok(!('error' in r2));
    assert.deepEqual(r2.usedHelp, []);
    assert.equal(r2.outcomes[0].edge, null);
});
