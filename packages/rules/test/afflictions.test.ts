import { test } from 'node:test';
import assert from 'node:assert/strict';
import { characterToCreature, type SheetData, type Creature } from '../src/creature.ts';
import { attackEdge, saveEdge, whyCantAct, whyCantMove, standUpCostFt, closeCritOf, edgeText, cleanConditions, cleanExhaustion, MAX_EXHAUSTION,
    causesOf, storeConditions, causeFrom, charmedBy, SPELL_CAUSES, conditionRollsOf, rollCondition, turnStartOf, poisonSpreads, lifeOf, hitWhileDying, exhaustionReached } from '../src/afflictions.ts';
import { applyConditions } from '../src/sheetState.ts';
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

// ---- movement (A2b-1) ----

test('speed: Blinded or Exhaustion 3 halves it, once', () => {
    const base = make('Pip').speedFt;
    assert.ok(base > 0);
    assert.equal(make('Pip', ['blind']).speedFt, Math.floor(base / 2));
    assert.equal(make('Pip', [], 3).speedFt, Math.floor(base / 2));
    assert.equal(make('Pip', ['blind'], 3).speedFt, Math.floor(base / 2));   // not a quarter
});

test('who can move, and what getting up costs', () => {
    for (const c of ['lock', 'grabbed', 'out']) assert.match(whyCantMove(make('Pip', [c]))!, /can't move/, c);
    assert.match(whyCantMove(make('Pip', [], 5))!, /Exhaustion 5/);
    assert.equal(whyCantMove(make('Pip', ['ground', 'blind'])), null);
    const down = make('Pip', ['ground']);
    assert.equal(standUpCostFt(down), Math.ceil(down.speedFt / 2 / 5) * 5);
    assert.equal(standUpCostFt(make('Pip')), 0);
});

test('an attack that hits an Unconscious creature from 5 ft is a crit; a miss stays a miss', () => {
    const pip = make('Pip');
    const sword = pip.actions.find((a) => a.name === 'Sword')!;
    const me = at(1, 0, pip);
    const out = at(2, 1, make('Hound', ['out']));
    assert.equal(closeCritOf(out.creature, 5), 'Hound: Unconscious, 5 ft away');
    assert.equal(closeCritOf(out.creature, 10), null);
    // advantage (Unconscious): two d20s, 19 kept; damage 1d8 doubled = 3 + 4
    const hit = resolveTableAct(me, { actionKey: sword.key, target: 2, keepTurns: 0 }, [me, out], new Set(), fixedDice(2, 19, 3, 4));
    assert.ok(!('error' in hit));
    assert.equal(hit.outcomes[0].crit, true);
    assert.equal(hit.outcomes[0].damage, 7 + sword.dmgMod);
    const miss = resolveTableAct(me, { actionKey: sword.key, target: 2, keepTurns: 0 }, [me, out], new Set(), fixedDice(1, 1));
    assert.ok(!('error' in miss));
    assert.equal(miss.outcomes[0].result, 'miss');
    assert.equal(miss.outcomes[0].crit, false);
});

// ---- who caused it (A2b-4) ----

test('a stored condition can carry its cause; the game still sees on / off', () => {
    const charm = { by: 'character:9', name: 'Vex', dc: 14 };
    const stored = { charm, blind: true, deaf: false, sleep: true };
    assert.deepEqual(cleanConditions(stored), { charm: true, blind: true, deaf: false, grabbed: true });
    assert.deepEqual(causesOf(stored), { charm });
    assert.deepEqual(storeConditions(cleanConditions(stored), causesOf(stored)), { charm, blind: true, deaf: false, grabbed: true });
    const c = make('Pip', []);
    assert.deepEqual(c.causes, {});
    const charmed = characterToCreature(sheet(1, 'Pip', { conditions: stored }));
    assert.equal(charmed.conditions.charm, true);
    assert.equal(charmed.causes.charm.name, 'Vex');
});

test('switching conditions by hand keeps the causes of the others', () => {
    const charm = { by: 'character:9', name: 'Vex', dc: 14 };
    const next = applyConditions({ conditions: { charm: true, blind: false }, causes: { charm }, exhaustion: 0 }, { conditions: { blind: true } });
    assert.deepEqual(next.conditions, { charm, blind: true });
    const off = applyConditions({ conditions: { charm: true }, causes: { charm }, exhaustion: 0 }, { conditions: { charm: false } });
    assert.deepEqual(off.conditions, { charm: false });
});

test('Charmed: it can\'t attack whoever charmed it, but can attack others', () => {
    const vex = characterToCreature(sheet(9, 'Vex'));
    const pip = characterToCreature(sheet(1, 'Pip', { conditions: { charm: causeFrom(vex) } }));
    assert.equal(charmedBy(pip, vex), 'Vex');
    assert.equal(charmedBy(pip, make('Hound')), null);
    const sword = pip.actions.find((a) => a.name === 'Sword')!;
    const me = at(1, 0, pip);
    const r = resolveTableAct(me, { actionKey: sword.key, target: 2, keepTurns: 0 }, [me, at(2, 1, vex)], new Set(), fixedDice());
    assert.ok('error' in r && /Charmed by Vex/.test(r.error));
});

test('a spell in SPELL_CAUSES leaves its condition on whoever failed the save', () => {
    SPELL_CAUSES.Blaze = ['panic'];
    try {
        const pip = make('Pip');
        const blaze = pip.spells.find((s) => s.name === 'Blaze')!;
        const me = at(1, 0, pip);
        const a = at(2, 3, make('A'));
        const b = at(3, 4, make('B'));
        // damage 3 + 4; A rolls 2 (fails), B rolls 19 (saves)
        const r = resolveTableAct(me, { actionKey: blaze.key, area: { kind: 'circle', at: { q: 3, r: 0 }, sizeFt: 10 }, keepTurns: 0 }, [me, a, b], new Set(), fixedDice(3, 4, 2, 19));
        assert.ok(!('error' in r));
        assert.deepEqual(r.outcomes.map((o) => o.caused ?? []), [['panic'], []]);
        assert.match(outcomeLine(r.outcomes[0], false), /; now Panicked$/);
    } finally {
        delete SPELL_CAUSES.Blaze;
    }
});

// ---- turn buttons and the start of a turn (A2b-2) ----

test('the buttons a creature\'s afflictions give it', () => {
    assert.deepEqual(conditionRollsOf(make('Pip')), []);
    assert.deepEqual(conditionRollsOf(make('Pip', ['grabbed', 'weak'])).map((r) => r.key), ['breakFree', 'pickUp']);
    const bleeding = (turns: number) => characterToCreature(sheet(1, 'Pip', { conditions: { bleed: { turns } } }));
    assert.deepEqual(conditionRollsOf(bleeding(3)), []);
    assert.deepEqual(conditionRollsOf(bleeding(4)).map((r) => r.key), ['bleed']);
    const vex = characterToCreature(sheet(9, 'Vex'));
    const held = characterToCreature(sheet(1, 'Pip', { conditions: { grabbed: causeFrom(vex) } }));
    assert.match(conditionRollsOf(held)[0].detail, new RegExp(`DC ${vex.spellcasting.saveDc}`));   // the causer's DC
});

test('Break free: a Might check against the DC; success ends Grabbed', () => {
    const pip = make('Pip', ['grabbed']);
    const might = pip.stats.find((s) => s.key === 'str')!.mod;
    const win = rollCondition(pip, 'breakFree', fixedDice(10));
    assert.ok(!('error' in win));
    assert.equal(win.success, 10 + might >= 10);
    assert.equal(win.conditions!.grabbed, false);
    const lose = rollCondition(pip, 'breakFree', fixedDice(1));
    assert.ok(!('error' in lose) && !lose.success && lose.conditions === null && /still Grabbed/.test(lose.line));
    assert.ok('error' in rollCondition(make('Pip'), 'breakFree', fixedDice()));
});

test('Pick up weapon: success keeps Weakened but the weapon is back', () => {
    const pip = make('Pip', ['weak']);
    const r = rollCondition(pip, 'pickUp', fixedDice(20));
    assert.ok(!('error' in r) && r.success);
    const after = characterToCreature(sheet(1, 'Pip', { conditions: r.conditions! }));
    assert.equal(after.conditions.weak, true);
    assert.equal(whyCantAct(after, after.actions.find((a) => a.name === 'Sword')!), null);
    assert.deepEqual(conditionRollsOf(after), []);
});

test('the bleeding save: Endurance against the DC; a fail costs 1d4', () => {
    const pip = characterToCreature(sheet(1, 'Pip', { conditions: { bleed: { turns: 4 } } }));
    const fail = rollCondition(pip, 'bleed', fixedDice(1, 3));
    assert.ok(!('error' in fail) && !fail.success);
    assert.equal(fail.damage, 3);
    const ok = rollCondition(pip, 'bleed', fixedDice(19));
    assert.ok(!('error' in ok) && ok.success && ok.damage === 0);
});

test('the start of a turn: Bleeding counts, and stops when Unconscious', () => {
    const one = turnStartOf(make('Pip', ['bleed']));
    assert.deepEqual(one.conditions!.bleed, { turns: 1 });
    assert.deepEqual(one.lines, []);
    const fourth = turnStartOf(characterToCreature(sheet(1, 'Pip', { conditions: { bleed: { turns: 3 } } })));
    assert.match(fourth.lines[0], /save is due/);
    assert.equal(turnStartOf(make('Pip', ['bleed', 'out'])).conditions!.bleed, false);
    assert.equal(turnStartOf(make('Pip')).conditions, null);
});

test('poison spreads to each nearby creature on 1-25 of a d100', () => {
    assert.deepEqual(poisonSpreads(['a', 'b', 'c'], fixedDice(25, 26, 1)), ['a', 'c']);
});

// ---- death rolls (A2b-3) ----

const down = (marks?: { successes?: number; failures?: number }, extra: Partial<SheetData['character']> = {}) =>
    characterToCreature(sheet(1, 'Pip', { current_hp: 0, conditions: marks ? { dying: marks } : {}, ...extra }));

test('a character at 0 HP is dying: like Unconscious; a monster makes no death rolls', () => {
    assert.equal(lifeOf(down()), 'dying');
    assert.match(whyCantAct(down(), null)!, /Unconscious at 0 HP/);
    assert.match(whyCantMove(down())!, /0 HP/);
    assert.equal(attackEdge(make('Hound'), down(), 5, null).edge, 'advantage');
    assert.deepEqual(conditionRollsOf(down()).map((r) => r.key), ['death']);
    assert.equal(lifeOf({ ...down(), kind: 'monster' }), 'alive');
    assert.equal(lifeOf(make('Pip', ['dead'])), 'dead');
    assert.match(whyCantAct(make('Pip', ['dead']), null)!, /Dead/);
});

test('death rolls: 10 or more succeeds, 20 counts two successes, 1 two failures', () => {
    const one = rollCondition(down(), 'death', fixedDice(12));
    assert.ok(!('error' in one) && one.success);
    assert.deepEqual(one.conditions!.dying, { successes: 1, failures: 0 });
    const nat1 = rollCondition(down({ successes: 1, failures: 0 }), 'death', fixedDice(1));
    assert.ok(!('error' in nat1));
    assert.deepEqual(nat1.conditions!.dying, { successes: 1, failures: 2 });
    assert.match(nat1.line, /a natural 1: two failures/);
});

test('three successes: back up at 1 HP; three failures: dead', () => {
    const up = rollCondition(down({ successes: 1, failures: 2 }), 'death', fixedDice(20));
    assert.ok(!('error' in up));
    assert.equal(up.setHp, 1);
    assert.equal(up.conditions!.dying, undefined);
    const gone = rollCondition(down({ successes: 2, failures: 2 }), 'death', fixedDice(9));
    assert.ok(!('error' in gone));
    assert.equal(gone.conditions!.dead, true);
    assert.match(gone.line, /Pip dies/);
});

test('Exhaustion 7: death rolls with disadvantage', () => {
    const r = rollCondition(down(undefined, { exhaustion: 7 }), 'death', fixedDice(15, 4));
    assert.ok(!('error' in r) && !r.success);
    assert.match(r.line, /with disadvantage/);
});

test('hit while dying: a failure, a crit two; not dying, nothing', () => {
    assert.deepEqual(hitWhileDying(down(), false)!.conditions.dying, { successes: 0, failures: 1 });
    assert.equal(hitWhileDying(down({ successes: 0, failures: 1 }), true)!.conditions.dead, true);
    assert.equal(hitWhileDying(make('Pip'), false), null);
});

test('exhaustion 6 drops HP to 0, 8 is dead (when the level is reached)', () => {
    assert.deepEqual(exhaustionReached(5, 6), { toZero: true, dies: false });
    assert.deepEqual(exhaustionReached(6, 8), { toZero: false, dies: true });
    assert.deepEqual(exhaustionReached(7, 6), { toZero: false, dies: false });
});
