import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { CONDITIONS } from '../src/afflictions.ts';
import { TALENT_POOLS, TALENT_WHEN, ROLE_TIERS, CALLING_TIERS, ROLE_CAPSTONE_LEVEL, CALLING_CAPSTONE_LEVEL, type Talent } from '../src/talents.ts';

const read = (file: string) => JSON.parse(fs.readFileSync(new URL(`../../content/source/${file}`, import.meta.url), 'utf8'));
const TALENTS = read('talents.json') as Talent[];
const ROLES = read('roles.json') as { key: string; callings: { key: string }[] }[];

const roleKeys = new Set(ROLES.map((r) => r.key));
const callingKeys = new Set(ROLES.flatMap((r) => r.callings.map((c) => c.key)));
const EFFECT_KEYS = ['armor', 'saves', 'speed', 'hit', 'damage', 'hp_per_level', 'crit', 'resist', 'immune'];

test('every talent has a unique key and belongs to a real role or calling', () => {
    const keys = TALENTS.map((t) => t.key);
    assert.equal(new Set(keys).size, keys.length);
    for (const t of TALENTS) {
        assert.ok(roleKeys.has(t.owner) || callingKeys.has(t.owner), `${t.name}: unknown owner ${t.owner}`);
        assert.ok(TALENT_POOLS.includes(t.pool), `${t.name}: unknown pool ${t.pool}`);
        assert.ok(t.text.length > 0, `${t.name}: no text`);
    }
});

test('talent levels sit on a tier start (role 2/6/10/14, calling 3/7/11/15) and capstones at 20 / 19', () => {
    for (const t of TALENTS) {
        const isRole = roleKeys.has(t.owner);
        if (t.pool === 'style') assert.equal(t.level, 1, t.name);
        if (t.pool === 'talent') assert.ok((isRole ? ROLE_TIERS : CALLING_TIERS).includes(t.level), `${t.name}: level ${t.level}`);
        if (t.pool === 'capstone') assert.equal(t.level, isRole ? ROLE_CAPSTONE_LEVEL : CALLING_CAPSTONE_LEVEL, t.name);
    }
});

test('effects, conditions and use counters use words the game knows', () => {
    const names = new Set(TALENTS.map((t) => t.name));
    for (const t of TALENTS) {
        for (const k of Object.keys(t.effect ?? {})) assert.ok(EFFECT_KEYS.includes(k), `${t.name}: effect ${k}`);
        for (const c of t.effect?.immune ?? []) assert.ok((CONDITIONS as readonly string[]).includes(c), `${t.name}: condition ${c}`);
        if (t.when) assert.ok(TALENT_WHEN.includes(t.when), `${t.name}: when ${t.when}`);
        if (t.uses) {
            assert.ok(t.uses.count === 'proficiency' || t.uses.count > 0, t.name);
            assert.ok(['short', 'long'].includes(t.uses.rest), t.name);
        }
        // "more uses" must point at a core feature or another talent
        if (t.more_uses) assert.ok(['Action Surge', 'Draw Breath'].includes(t.more_uses.feature) || names.has(t.more_uses.feature), `${t.name}: ${t.more_uses.feature}`);
    }
});

test('the Warrior pilot: enough choice at every level', () => {
    const of = (owner: string, pool: string) => TALENTS.filter((t) => t.owner === owner && t.pool === pool);
    assert.equal(of('warrior', 'style').length, 9);
    assert.ok(of('warrior', 'talent').length >= 9 * 3, 'role pool should be about 3x its 9 picks');
    assert.equal(of('warrior', 'capstone').length, 3);
    for (const calling of ['path_of_the_reaper', 'path_of_revenge', 'path_of_the_hero']) {
        assert.equal(of(calling, 'talent').length, 12, calling);
        assert.equal(of(calling, 'capstone').length, 2, calling);
        // the first calling pick (level 3) always has 3 to choose from
        assert.equal(of(calling, 'talent').filter((t) => t.level === 3).length, 3, calling);
    }
});
