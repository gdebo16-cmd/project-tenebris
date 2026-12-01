// Actions track (spec: docs/specs/actions.md), A3 and A2b-1: Dodge, Help and the conditions' movement, through the real routes.
// On the hero's turn it is Grounded: its first move costs half its speed more, and gets it up; Grabbed, it can't move.
// The second smoke account makes a throwaway tale and is its DM; the first joins with its character. Two bandits stand
// in a row beside the hero. On the hero's turn it Helps against the first bandit (a bandit two hexes away is refused);
// the DM's second bandit then attacks the first with advantage, which uses the Help up. On the first bandit's own turn
// the DM has it Dodge, and the second bandit's next attack on it has disadvantage. The tale is deleted at the end.
import { test, expect } from '@playwright/test';
import { login } from './helpers.js';

test('actions: Help gives the next attack advantage, Dodge gives disadvantage', async ({ browser }) => {
  test.setTimeout(90_000);
  const dm = await (await browser.newContext()).newPage();
  const player = await (await browser.newContext()).newPage();
  await login(player, 'smoketest');
  const theirs = (await (await player.request.get('/api/home')).json()).characters ?? [];
  test.skip(!theirs.length, 'The test account has no finished character');
  const pc = theirs[0];
  await login(dm, 'smoketest2');

  const created = await dm.request.post('/api/campaigns', { data: { name: `Smoke Actions ${Date.now()}`, description: 'Created by the smoke tests (actions).' } });
  expect(created.ok()).toBeTruthy();
  const campaignId = (await created.json()).id;
  const sheetUrl = `/api/sheets/character/${pc.id}`;
  const conditions = (c) => player.request.post(`${sheetUrl}/conditions`, { data: { conditions: c } });
  const { conditions: startConditions, hp: startHp } = (await (await player.request.get(sheetUrl)).json()).creature;
  try {
    const code = (await (await dm.request.get(`/api/campaigns/${campaignId}`)).json()).campaign.invite_code;
    expect((await player.request.post('/api/campaigns/join', { data: { code } })).ok()).toBeTruthy();
    expect((await player.request.put(`/api/campaigns/${campaignId}/character`, { data: { characterId: pc.id } })).ok()).toBeTruthy();
    const catalog = await (await dm.request.get('/api/monsters')).json();
    const pick = catalog.find((m) => m.name === 'Bandit') ?? catalog[0];
    const addMonster = async () => (await (await dm.request.post(`/api/campaigns/${campaignId}/monsters`, { data: { monster_id: pick.id } })).json()).id;
    const aId = await addMonster();
    const bId = await addMonster();

    const sceneId = (await (await dm.request.get(`/api/campaigns/${campaignId}/scene`)).json()).scene.id;
    const place = (body) => dm.request.post(`/api/scenes/${sceneId}/tokens`, { data: body });
    expect((await place({ kind: 'character', characterId: pc.id, q: 0, r: 0 })).ok()).toBeTruthy();
    expect((await place({ kind: 'monster', campaignMonsterId: aId, q: 1, r: 0 })).ok()).toBeTruthy();
    expect((await place({ kind: 'monster', campaignMonsterId: bId, q: 2, r: 0 })).ok()).toBeTruthy();
    const tokens = (await (await dm.request.get(`/api/campaigns/${campaignId}/scene`)).json()).tokens;
    const hero = tokens.find((t) => t.characterId === pc.id);
    const a = tokens.find((t) => t.monsterId === aId);
    const b = tokens.find((t) => t.monsterId === bId);

    const initiative = (op) => dm.request.post(`/api/campaigns/${campaignId}/initiative`, { data: { op } });
    const turnsNow = async () => (await (await dm.request.get(`/api/campaigns/${campaignId}/scene`)).json()).turns;
    const whose = (t) => `${t.order[t.turn].kind}:${t.order[t.turn].id}`;
    const turnOf = async (key) => { for (let i = 0; i < 4 && whose(await turnsNow()) !== key; i++) expect((await initiative('next')).ok()).toBeTruthy(); };

    // Dodge and Help need a fight
    expect((await player.request.post(`/api/tokens/${hero.id}/dodge`)).status()).toBe(400);
    expect((await initiative('roll')).ok()).toBeTruthy();

    // ---- the hero, Grounded: getting up costs half its speed (A2b-1); Grabbed, it can't move ----
    await turnOf(`character:${pc.id}`);
    expect((await conditions({ ground: true, grabbed: false })).ok()).toBeTruthy();
    const speedFt = (await (await player.request.get(`/api/tokens/${hero.id}/actions`)).json()).speedFt;
    const standFt = Math.ceil(speedFt / 2 / 5) * 5;
    test.skip(speedFt - standFt < 5, 'The hero is too hurt to get up and walk');
    const getUp = await player.request.post(`/api/tokens/${hero.id}/move`, { data: { q: 0, r: 1 } });     // still next to bandit A
    expect(getUp.ok(), await getUp.text()).toBeTruthy();
    expect((await turnsNow()).uses[`character:${pc.id}`].movedFt).toBe(standFt + 5);
    expect((await (await player.request.get(sheetUrl)).json()).creature.conditions.ground).toBe(false);
    expect((await conditions({ grabbed: true })).ok()).toBeTruthy();
    const stuck = await player.request.post(`/api/tokens/${hero.id}/move`, { data: { q: 0, r: 0 } });
    expect(stuck.status()).toBe(400);
    expect(await stuck.text()).toMatch(/can't move \(Grabbed\)/);
    expect((await conditions({ grabbed: false })).ok()).toBeTruthy();

    // ---- the hero Helps against bandit A ----
    const tooFar = await player.request.post(`/api/tokens/${hero.id}/act`, { data: { actionKey: 'help', target: b.id } });
    expect(tooFar.status()).toBe(400);
    expect(await tooFar.text()).toMatch(/next to/);
    const helped = await player.request.post(`/api/tokens/${hero.id}/act`, { data: { actionKey: 'help', target: a.id } });
    expect(helped.ok(), await helped.text()).toBeTruthy();
    expect((await helped.json()).title).toMatch(/helps against/);
    expect((await turnsNow()).uses[`character:${pc.id}`]).toMatchObject({ action: true, helping: a.id });

    // bandit B (the DM, off its turn) attacks A: advantage, and the Help is used up
    const bSwing = (await (await dm.request.get(`/api/tokens/${b.id}/actions`)).json()).choices.find((c) => c.kind === 'weapon' && c.rangeFt <= 10);
    test.skip(!bSwing, 'The bandit has no melee attack');
    const first = await dm.request.post(`/api/tokens/${b.id}/act`, { data: { actionKey: bSwing.key, target: a.id } });
    expect(first.ok(), await first.text()).toBeTruthy();
    expect((await first.json()).lines.join(' ')).toMatch(/with advantage \(rolled \d+ and \d+; helped by /);
    expect((await turnsNow()).uses[`character:${pc.id}`].helping).toBeUndefined();

    // ---- bandit A takes the Dodge on its own turn; B's next attack on it has disadvantage ----
    await turnOf(`monster:${aId}`);
    const dodged = await dm.request.post(`/api/tokens/${a.id}/dodge`);
    expect(dodged.ok(), await dodged.text()).toBeTruthy();
    expect((await dodged.json()).entry.title).toMatch(/takes the Dodge/);
    expect((await dm.request.post(`/api/tokens/${a.id}/dodge`)).status()).toBe(400);      // the action is used
    const second = await dm.request.post(`/api/tokens/${b.id}/act`, { data: { actionKey: bSwing.key, target: a.id } });
    expect(second.ok(), await second.text()).toBeTruthy();
    expect((await second.json()).lines.join(' ')).toMatch(/with disadvantage \(rolled \d+ and \d+; .*Dodging\)/);

    // ---- A2b-2: the DM adds afflictions with who caused them; the hero's Break free button ----
    expect((await player.request.post(`/api/tokens/${a.id}/affliction`, { data: { condition: 'grabbed', by: null } })).status()).toBe(403);
    const grabbed = await dm.request.post(`/api/tokens/${hero.id}/affliction`, { data: { condition: 'grabbed', by: a.id } });
    expect(grabbed.ok(), await grabbed.text()).toBeTruthy();
    expect((await grabbed.json()).lines.join(' ')).toMatch(/Caused by .+ \(DC \d+\)/);
    expect((await dm.request.post(`/api/tokens/${b.id}/affliction`, { data: { condition: 'disease', by: null } })).ok()).toBeTruthy();
    await turnOf(`character:${pc.id}`);                    // turns move on: the start of each runs (the poison may spread)
    const rolls = (await (await player.request.get(`/api/tokens/${hero.id}/actions`)).json()).conditionRolls;
    expect(rolls.map((r) => r.key)).toEqual(['breakFree']);
    const tried = await player.request.post(`/api/tokens/${hero.id}/condition-roll`, { data: { roll: 'breakFree' } });
    expect(tried.ok(), await tried.text()).toBeTruthy();
    expect((await tried.json()).lines[0]).toMatch(/tries to break free: Might -?\d+ against DC \d+, (free|still Grabbed)/);
    expect((await turnsNow()).uses[`character:${pc.id}`].action).toBe(true);
    expect((await player.request.post(`/api/tokens/${hero.id}/condition-roll`, { data: { roll: 'pickUp' } })).status()).toBe(400);

    // ---- A2b-3: at 0 HP the hero makes a death roll, once a turn; healed, the marks are gone ----
    const hpNow = (await (await player.request.get(sheetUrl)).json()).creature.hp;
    expect((await player.request.post(`${sheetUrl}/hp`, { data: { action: 'damage', amount: hpNow.current + hpNow.temp } })).ok()).toBeTruthy();
    const downRolls = (await (await player.request.get(`/api/tokens/${hero.id}/actions`)).json()).conditionRolls;
    expect(downRolls.map((r) => r.key)).toContain('death');
    const rolled = await player.request.post(`/api/tokens/${hero.id}/condition-roll`, { data: { roll: 'death' } });
    expect(rolled.ok(), await rolled.text()).toBeTruthy();
    expect((await rolled.json()).lines[0]).toMatch(/death roll: \d+/);
    expect((await player.request.post(`/api/tokens/${hero.id}/condition-roll`, { data: { roll: 'death' } })).status()).toBe(400);
    expect((await player.request.post(`${sheetUrl}/hp`, { data: { action: 'heal', amount: 1 } })).ok()).toBeTruthy();
    const healed = (await (await player.request.get(sheetUrl)).json()).creature;
    expect(healed.hp.current).toBeGreaterThan(0);
    expect(healed.conditions.dying).toBeUndefined();
    expect(healed.conditions.dead).toBeUndefined();
  } finally {
    // the test character's HP and conditions go back to how they were, then the tale goes
    const now = (await (await player.request.get(sheetUrl)).json()).creature.hp;
    const diff = startHp.current - now.current;
    if (diff !== 0) await player.request.post(`${sheetUrl}/hp`, { data: { action: diff > 0 ? 'heal' : 'damage', amount: Math.abs(diff) } });
    if (now.temp !== startHp.temp) await player.request.post(`${sheetUrl}/temp-hp`, { data: { clear: true } });
    await conditions({ ground: !!startConditions.ground, grabbed: !!startConditions.grabbed, disease: !!startConditions.disease });
    expect((await dm.request.delete(`/api/campaigns/${campaignId}`)).ok()).toBeTruthy();
  }
});
