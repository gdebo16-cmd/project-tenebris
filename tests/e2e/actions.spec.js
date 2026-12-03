// Actions track (spec: docs/specs/actions.md), A3 and A2b-1: Dodge, Help and the conditions' movement, through the real routes.
// On the hero's turn it is Grounded: its first move costs half its speed more, and gets it up; Grabbed, it can't move.
// The second smoke account makes a throwaway tale and is its DM; the first joins with its character. Two bandits stand
// in a row beside the hero. On the hero's turn it Helps against the first bandit (a bandit two hexes away is refused);
// the DM's second bandit then attacks the first with advantage, which uses the Help up. On the first bandit's own turn
// the DM has it Dodge, and the second bandit's next attack on it has disadvantage. A4, opportunity attacks: the hero
// walks out of the first bandit's reach (the DM's pop-up says yes, the bandit strikes, the walk goes on); later that
// bandit walks out of the hero's reach (the player's pop-up says yes). The tale is deleted at the end.
import { test, expect } from '@playwright/test';
import { login, closePagesAfterEach } from './helpers.js';

closePagesAfterEach(test);

test('actions: Help gives the next attack advantage, Dodge gives disadvantage', async ({ browser }) => {
  test.setTimeout(120_000);           // the player's 3D table page (A4) is slow to load in a test browser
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

    // out of combat Dodge only says so in the feed: nothing is counted (BA4)
    const freeDodge = await player.request.post(`/api/tokens/${hero.id}/dodge`);
    expect(freeDodge.ok(), await freeDodge.text()).toBeTruthy();
    expect((await freeDodge.json()).entry.lines).toEqual(['Out of combat: nothing is counted']);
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

    // ---- A4: the hero walks out of bandit A's reach; the move waits while the DM is asked, A strikes, the walk goes on ----
    // the feed lines the DM page's connection receives (the DM sheet has no feed of its own to read them from)
    const dmFeed = [];
    dm.on('websocket', (ws) => ws.on('framereceived', (f) => {
      const m = String(f.payload).match(/^42(\["table-feed",.*\])$/);
      if (m) dmFeed.push(...JSON.parse(m[1])[1].lines);
    }));
    await dm.goto(`/campaign/${campaignId}/dm`);                          // the DM sheet: the DM's reaction pop-ups come here
    await expect(dm.getByRole('heading', { name: 'Encounter' })).toBeVisible();
    test.skip(speedFt - (await turnsNow()).uses[`character:${pc.id}`].movedFt < 5, 'The hero has no movement left to walk away');
    // the test hero has few HP: a temporary 30 keeps the bandit's strike from dropping it (the end puts temp HP back)
    expect((await player.request.post(`${sheetUrl}/temp-hp`, { data: { amount: 30 } })).ok()).toBeTruthy();
    const walking = player.request.post(`/api/tokens/${hero.id}/move`, { data: { q: -1, r: 1 } });     // (0, 1) is next to A, (-1, 1) isn't
    const dmAsk = dm.getByRole('alertdialog');
    await expect(dmAsk).toContainText('moves out of your reach', { timeout: 8_000 });
    await dmAsk.getByRole('button', { name: /Opportunity attack/ }).first().click();
    const walked = await walking;
    expect(walked.ok(), await walked.text()).toBeTruthy();
    expect((await turnsNow()).uses[`monster:${aId}`].reaction).toBe(true);
    await expect.poll(() => dmFeed.some((l) => /Opportunity attack: .+ moves out of reach/.test(l))).toBe(true);
    const afterWalk = await walked.json();
    test.skip(!!afterWalk.stopped, `The opportunity attack stopped the hero: ${afterWalk.stopped}`);
    // a move answers where the token ended (the rest of the board comes with the table's news)
    expect(afterWalk.moved).toMatchObject({ tokenId: hero.id, q: -1, r: 1 });

    // ---- bandit A takes the Dodge on its own turn; B's next attack on it has disadvantage ----
    await turnOf(`monster:${aId}`);
    const dodged = await dm.request.post(`/api/tokens/${a.id}/dodge`);
    expect(dodged.ok(), await dodged.text()).toBeTruthy();
    expect((await dodged.json()).entry.title).toMatch(/takes the Dodge/);
    expect((await dm.request.post(`/api/tokens/${a.id}/dodge`)).status()).toBe(400);      // the action is used
    const second = await dm.request.post(`/api/tokens/${b.id}/act`, { data: { actionKey: bSwing.key, target: a.id } });
    expect(second.ok(), await second.text()).toBeTruthy();
    expect((await second.json()).lines.join(' ')).toMatch(/with disadvantage \(rolled \d+ and \d+; .*Dodging\)/);

    // ---- A4: bandit A steps next to the hero, then away: now the player is asked, on their own screen ----
    // The player's table page is open, so the question goes to their screens. A test browser draws the 3D table without
    // a graphics card and the page answers only every 3-4 seconds, too slow to click the pop-up inside its 10 seconds:
    // the question is caught as it arrives on the page's connection and answered through the pop-up's own route
    // (POST /api/reactions/:id). The pop-up itself is clicked in the DM window above.
    const asked = new Promise((resolve) => player.on('websocket', (ws) => ws.on('framereceived', (f) => {
      const m = String(f.payload).match(/^42(\["reaction-ask",.*\])$/);
      if (m) resolve(JSON.parse(m[1])[1]);
    })));
    // a monster walks slower as it gets hurt, and B has hit A twice: A is healed to full first
    expect((await dm.request.post(`/api/sheets/monster/${aId}/hp`, { data: { action: 'heal', amount: 99 } })).ok()).toBeTruthy();
    await player.goto(`/campaign/${campaignId}/table`);
    await expect(player.getByRole('button', { name: 'Camera', exact: true })).toBeVisible({ timeout: 30_000 });
    const near = await dm.request.post(`/api/tokens/${a.id}/move`, { data: { q: 0, r: 1 } });          // next to the hero: nobody asked
    expect(near.ok(), await near.text()).toBeTruthy();
    const away = dm.request.post(`/api/tokens/${a.id}/move`, { data: { q: 1, r: 0 } });
    const question = await asked;
    expect(question.title).toMatch(/moves out of your reach/);
    const strike = question.options.find((o) => /^Opportunity attack: /.test(o.name));
    expect((await player.request.post(`/api/reactions/${question.id}`, { data: { key: strike.key } })).ok()).toBeTruthy();
    const awayDone = await away;
    expect(awayDone.ok(), await awayDone.text()).toBeTruthy();
    expect((await turnsNow()).uses[`character:${pc.id}`].reaction).toBe(true);

    // ---- A5: on the hero's next turn it steps next to bandit A, Disengages and walks away: nobody is asked ----
    await turnOf(`character:${pc.id}`);
    const step =await player.request.post(`/api/tokens/${hero.id}/move`, { data: { q: 0, r: 1 } });          // next to A
    expect(step.ok(), await step.text()).toBeTruthy();
    const disengaged = await player.request.post(`/api/tokens/${hero.id}/disengage`);
    expect(disengaged.ok(), await disengaged.text()).toBeTruthy();
    expect((await disengaged.json()).entry.title).toMatch(/disengages/);
    expect((await turnsNow()).uses[`character:${pc.id}`]).toMatchObject({ action: true, disengaged: true });
    expect((await player.request.post(`/api/tokens/${hero.id}/disengage`)).status()).toBe(400);         // the action is used
    const started = Date.now();
    const free = await player.request.post(`/api/tokens/${hero.id}/move`, { data: { q: -1, r: 1 } });
    expect(free.ok(), await free.text()).toBeTruthy();
    expect(Date.now() - started).toBeLessThan(5_000);                   // nobody was asked (a question waits up to 10 s)
    expect(!!(await turnsNow()).uses[`monster:${aId}`]?.reaction).toBe(false);
    expect((await initiative('next')).ok()).toBeTruthy();               // its turn ends: the afflictions below come on its next one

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

// A6, Hide and Search. A short wall stands between the hero and two bandits. The hero can't hide in the open; behind
// the wall it rolls Stealth (tried again on later turns if a bandit notices it). Hidden, it shows to the party marked
// hidden; bandit A hides too and is then left out of what the player and the TV get. The hero's Search finds nothing
// through the wall. It walks round the wall (still hidden) and attacks bandit B with advantage, which gives it away.
// Ending the fight ends all hiding.
test('actions: Hide and Search (A6), Use an Object (A7), End turn (BA1)', async ({ browser }) => {
  test.setTimeout(90_000);
  const dm = await (await browser.newContext()).newPage();
  const player = await (await browser.newContext()).newPage();
  await login(player, 'smoketest');
  const theirs = (await (await player.request.get('/api/home')).json()).characters ?? [];
  test.skip(!theirs.length, 'The test account has no finished character');
  const pc = theirs[0];
  await login(dm, 'smoketest2');

  const created = await dm.request.post('/api/campaigns', { data: { name: `Smoke Hide ${Date.now()}`, description: 'Created by the smoke tests (hide).' } });
  expect(created.ok()).toBeTruthy();
  const campaignId = (await created.json()).id;
  try {
    const code = (await (await dm.request.get(`/api/campaigns/${campaignId}`)).json()).campaign.invite_code;
    expect((await player.request.post('/api/campaigns/join', { data: { code } })).ok()).toBeTruthy();
    expect((await player.request.put(`/api/campaigns/${campaignId}/character`, { data: { characterId: pc.id } })).ok()).toBeTruthy();
    const catalog = await (await dm.request.get('/api/monsters')).json();
    const pick = catalog.find((m) => m.name === 'Bandit') ?? catalog[0];
    const addMonster = async () => (await (await dm.request.post(`/api/campaigns/${campaignId}/monsters`, { data: { monster_id: pick.id } })).json()).id;
    const aId = await addMonster();
    const bId = await addMonster();

    const sceneUrl = `/api/campaigns/${campaignId}/scene`;
    const sceneId = (await (await dm.request.get(sceneUrl)).json()).scene.id;
    const place = (body) => dm.request.post(`/api/scenes/${sceneId}/tokens`, { data: body });
    expect((await place({ kind: 'character', characterId: pc.id, q: 0, r: 0 })).ok()).toBeTruthy();
    expect((await place({ kind: 'monster', campaignMonsterId: aId, q: 2, r: -1 })).ok()).toBeTruthy();
    expect((await place({ kind: 'monster', campaignMonsterId: bId, q: 2, r: 1 })).ok()).toBeTruthy();
    const tokensFor = async (page, view = '') => (await (await page.request.get(sceneUrl + view)).json()).tokens;
    const tokens = await tokensFor(dm);
    const hero = tokens.find((t) => t.characterId === pc.id);
    const a = tokens.find((t) => t.monsterId === aId);
    const b = tokens.find((t) => t.monsterId === bId);
    const heroOf = async (page) => (await tokensFor(page)).find((t) => t.id === hero.id);

    const initiative = (op) => dm.request.post(`/api/campaigns/${campaignId}/initiative`, { data: { op } });
    const turnsNow = async () => (await (await dm.request.get(sceneUrl)).json()).turns;
    const whose = (t) => `${t.order[t.turn].kind}:${t.order[t.turn].id}`;
    const turnOf = async (key) => { for (let i = 0; i < 4 && whose(await turnsNow()) !== key; i++) expect((await initiative('next')).ok()).toBeTruthy(); };
    const nextTurnOf = async (key) => { expect((await initiative('next')).ok()).toBeTruthy(); await turnOf(key); };
    const heroKey = `character:${pc.id}`;

    // out of combat the DM decides whether a Hide works (BA4): with no DM screen open to ask, it doesn't
    const askedNobody = await player.request.post(`/api/tokens/${hero.id}/hide`);
    expect(askedNobody.ok(), await askedNobody.text()).toBeTruthy();
    expect((await askedNobody.json()).entry.title).toMatch(/tries to hide$/);
    // in a fight: only out of every foe's sight
    expect((await initiative('roll')).ok()).toBeTruthy();
    await turnOf(heroKey);
    const inSight = await player.request.post(`/api/tokens/${hero.id}/hide`);
    expect(inSight.status()).toBe(400);
    expect(await inSight.text()).toMatch(/can't hide here: .+ can see it/);
    expect(!!(await turnsNow()).uses[heroKey]?.action).toBe(false);         // refused before anything was spent

    // a short wall between the hero and both bandits; the hero hides behind it (a bandit may notice it: try again)
    const wall = [{ q: 1, r: -1 }, { q: 1, r: 0 }, { q: 1, r: 1 }];
    expect((await dm.request.post(`/api/scenes/${sceneId}/paint`, { data: { hexes: wall, terrain: 'block' } })).ok()).toBeTruthy();
    let hidden = false;
    for (let tries = 0; tries < 4 && !hidden; tries++) {
      if (tries > 0) await nextTurnOf(heroKey);
      const hid = await player.request.post(`/api/tokens/${hero.id}/hide`);
      expect(hid.ok(), await hid.text()).toBeTruthy();
      const entry = (await hid.json()).entry;
      expect(entry.lines[0]).toMatch(/^Stealth \d+ \(rolled \d+\): /);
      hidden = /hides$/.test(entry.title);
      expect((await turnsNow()).uses[heroKey].action).toBe(true);
    }
    test.skip(!hidden, 'The bandits noticed the hero four times');
    expect((await heroOf(player)).hidden).toBe(true);                     // the party sees it, marked hidden
    expect((await heroOf(dm)).hidden).toBe(true);
    expect((await player.request.post(`/api/tokens/${hero.id}/hide`)).status()).toBe(400);   // the action is used

    // ---- bandit A hides behind the wall; players and the TV no longer get it ----
    await turnOf(`monster:${aId}`);
    const aHid = await dm.request.post(`/api/tokens/${a.id}/hide`);
    expect(aHid.ok(), await aHid.text()).toBeTruthy();
    const aHidden = /hides$/.test((await aHid.json()).entry.title);
    if (aHidden) {
      expect((await tokensFor(player)).some((t) => t.id === a.id)).toBe(false);
      expect((await tokensFor(dm, '?view=players')).some((t) => t.id === a.id)).toBe(false);
      expect((await tokensFor(dm)).find((t) => t.id === a.id).hidden).toBe(true);
    }

    // ---- the hero's Search finds nothing through the wall; then it walks round the wall, still hidden ----
    await turnOf(heroKey);
    const searched = await player.request.post(`/api/tokens/${hero.id}/search`);
    expect(searched.ok(), await searched.text()).toBeTruthy();
    expect((await searched.json()).entry.lines[0]).toMatch(/^Awareness \d+ \(rolled \d+\): finds nothing$/);
    if (aHidden) expect((await tokensFor(dm)).find((t) => t.id === a.id).hidden).toBe(true);
    const round = await player.request.post(`/api/tokens/${hero.id}/move`, { data: { q: 1, r: 2 } });     // round the wall (3 hexes), next to bandit B, in the open
    expect(round.ok(), await round.text()).toBeTruthy();
    expect((await heroOf(player)).hidden).toBe(true);

    // ---- its next turn: an attack on B from hiding has advantage, and gives it away ----
    await nextTurnOf(heroKey);
    const swing = (await (await player.request.get(`/api/tokens/${hero.id}/actions`)).json()).choices.find((c) => c.kind === 'weapon' && c.rangeFt <= 5);
    test.skip(!swing, 'The hero has no melee attack');
    const struck = await player.request.post(`/api/tokens/${hero.id}/act`, { data: { actionKey: swing.key, target: b.id } });
    expect(struck.ok(), await struck.text()).toBeTruthy();
    const lines = (await struck.json()).lines.join(' ');
    expect(lines).toMatch(/comes out of hiding/);
    expect(lines).toMatch(/with advantage .*: hidden/);
    expect((await heroOf(player)).hidden).toBeUndefined();

    // ---- A7: on its next turn it uses an object; the words go in the feed, and the action is used ----
    await nextTurnOf(heroKey);
    const drank = await player.request.post(`/api/tokens/${hero.id}/use-object`, { data: { what: ' drinks  a potion ' } });
    expect(drank.ok(), await drank.text()).toBeTruthy();
    const drankEntry = (await drank.json()).entry;
    expect(drankEntry.title).toMatch(/uses an object$/);
    expect(drankEntry.lines).toEqual(['drinks a potion']);
    expect((await turnsNow()).uses[heroKey].action).toBe(true);
    expect((await player.request.post(`/api/tokens/${hero.id}/use-object`)).status()).toBe(400);     // the action is used

    // ---- BA1: the player ends the hero's turn; a second click can't end the next one; a monster's turn isn't theirs ----
    const endTurn = (page, key) => page.request.post(`/api/campaigns/${campaignId}/end-turn`, { data: { key } });
    const ended = await endTurn(player, heroKey);
    expect(ended.ok(), await ended.text()).toBeTruthy();
    expect(whose(await turnsNow())).not.toBe(heroKey);
    expect((await endTurn(player, heroKey)).status()).toBe(409);
    const monsterKey = whose(await turnsNow());
    expect((await endTurn(player, monsterKey)).status()).toBe(403);
    expect((await endTurn(dm, monsterKey)).ok()).toBeTruthy();          // the DM ends anyone's

    // ---- the fight ends: nobody is hidden any more ----
    expect((await initiative('clear')).ok()).toBeTruthy();
    expect((await tokensFor(player)).some((t) => t.id === a.id)).toBe(true);
    expect((await tokensFor(dm)).every((t) => !t.hidden)).toBe(true);
  } finally {
    expect((await dm.request.delete(`/api/campaigns/${campaignId}`)).ok()).toBeTruthy();
  }
});

// BA2, attacks through the sheet. The hero stands next to a bandit. On the hero's turn the player declares an attack on
// it (what the board's Attack and a click on the bandit send); every board can list it; the player's character sheet
// shows a card with the weapons that reach, and a click there rolls it, which clears the declaration. Off its turn the
// player can't declare; the DM can cancel one.
test('board actions: an attack declared on the board is rolled on the sheet (BA2)', async ({ browser }) => {
  test.setTimeout(90_000);
  const dm = await (await browser.newContext()).newPage();
  const player = await (await browser.newContext()).newPage();
  await login(player, 'smoketest');
  const theirs = (await (await player.request.get('/api/home')).json()).characters ?? [];
  test.skip(!theirs.length, 'The test account has no finished character');
  const pc = theirs[0];
  await login(dm, 'smoketest2');
  const created = await dm.request.post('/api/campaigns', { data: { name: `Smoke Declare ${Date.now()}`, description: 'Created by the smoke tests (declare).' } });
  expect(created.ok()).toBeTruthy();
  const campaignId = (await created.json()).id;
  try {
    const code = (await (await dm.request.get(`/api/campaigns/${campaignId}`)).json()).campaign.invite_code;
    expect((await player.request.post('/api/campaigns/join', { data: { code } })).ok()).toBeTruthy();
    expect((await player.request.put(`/api/campaigns/${campaignId}/character`, { data: { characterId: pc.id } })).ok()).toBeTruthy();
    const catalog = await (await dm.request.get('/api/monsters')).json();
    const pick = catalog.find((m) => m.name === 'Bandit') ?? catalog[0];
    const mId = (await (await dm.request.post(`/api/campaigns/${campaignId}/monsters`, { data: { monster_id: pick.id } })).json()).id;
    const sceneUrl = `/api/campaigns/${campaignId}/scene`;
    const sceneId = (await (await dm.request.get(sceneUrl)).json()).scene.id;
    expect((await dm.request.post(`/api/scenes/${sceneId}/tokens`, { data: { kind: 'character', characterId: pc.id, q: 0, r: 0 } })).ok()).toBeTruthy();
    expect((await dm.request.post(`/api/scenes/${sceneId}/tokens`, { data: { kind: 'monster', campaignMonsterId: mId, q: 1, r: 0 } })).ok()).toBeTruthy();
    const tokens = (await (await dm.request.get(sceneUrl)).json()).tokens;
    const hero = tokens.find((t) => t.characterId === pc.id);
    const bandit = tokens.find((t) => t.monsterId === mId);
    const initiative = (op) => dm.request.post(`/api/campaigns/${campaignId}/initiative`, { data: { op } });
    const turnsNow = async () => (await (await dm.request.get(sceneUrl)).json()).turns;
    const whose = (t) => `${t.order[t.turn].kind}:${t.order[t.turn].id}`;
    const turnOf = async (key) => { for (let i = 0; i < 4 && whose(await turnsNow()) !== key; i++) expect((await initiative('next')).ok()).toBeTruthy(); };
    const declare = (page) => page.request.post(`/api/tokens/${hero.id}/declare`, { data: { target: bandit.id } });
    const tableAttacks = async () => (await (await player.request.get(`/api/campaigns/${campaignId}/attacks`)).json());

    expect((await initiative('roll')).ok()).toBeTruthy();
    await turnOf(`monster:${mId}`);
    expect((await declare(player)).status()).toBe(403);                         // not the hero's turn
    await turnOf(`character:${pc.id}`);

    // declared, then cancelled by the DM
    expect((await declare(player)).ok()).toBeTruthy();
    const listed = await tableAttacks();
    expect(listed).toHaveLength(1);
    expect(listed[0]).toMatchObject({ attackerTokenId: hero.id, targetTokenId: bandit.id, target: 'Bandit' });
    expect((await dm.request.delete(`/api/attacks/${listed[0].id}`)).ok()).toBeTruthy();
    expect(await tableAttacks()).toHaveLength(0);

    // declared again: the player's character sheet shows it, with what reaches 5 ft; a click rolls it
    expect((await declare(player)).ok()).toBeTruthy();
    const pending = await (await player.request.get('/api/attacks/pending')).json();
    expect(pending[0]).toMatchObject({ characterId: pc.id, feet: 5 });
    test.skip(!pending[0].choices.length, 'The hero has nothing that reaches 5 ft');
    await player.goto(`/characters/${pc.id}`);
    const card = player.getByRole('complementary', { name: 'Attacks to roll' });
    await expect(card).toContainText(/attacks Bandit/, { timeout: 15_000 });
    await card.getByRole('button', { name: new RegExp(pending[0].choices[0].name) }).click();
    await expect(card).toContainText(/uses /, { timeout: 15_000 });           // the feed entry: "Pip uses Longsword"
    expect(await tableAttacks()).toHaveLength(0);                                 // rolled: no longer declared
    expect((await turnsNow()).uses[`character:${pc.id}`].action || (await turnsNow()).uses[`character:${pc.id}`].bonus).toBe(true);
  } finally {
    expect((await dm.request.delete(`/api/campaigns/${campaignId}`)).ok()).toBeTruthy();
  }
});

// BA3, Initiate combat. The DM opens the lineup: the bandit is rolled at once, the hero waits; the player rolls
// initiative on their character sheet (the Initiative tile's request) and their place fills in; the DM's x takes the
// bandit out and back in; Start orders them and begins round 1. A player can't open a lineup.
test('board actions: Initiate combat, the lineup and Start (BA3)', async ({ browser }) => {
  test.setTimeout(60_000);
  const dm = await (await browser.newContext()).newPage();
  const player = await (await browser.newContext()).newPage();
  await login(player, 'smoketest');
  const theirs = (await (await player.request.get('/api/home')).json()).characters ?? [];
  test.skip(!theirs.length, 'The test account has no finished character');
  const pc = theirs[0];
  await login(dm, 'smoketest2');
  const created = await dm.request.post('/api/campaigns', { data: { name: `Smoke Lineup ${Date.now()}`, description: 'Created by the smoke tests (lineup).' } });
  expect(created.ok()).toBeTruthy();
  const campaignId = (await created.json()).id;
  try {
    const code = (await (await dm.request.get(`/api/campaigns/${campaignId}`)).json()).campaign.invite_code;
    expect((await player.request.post('/api/campaigns/join', { data: { code } })).ok()).toBeTruthy();
    expect((await player.request.put(`/api/campaigns/${campaignId}/character`, { data: { characterId: pc.id } })).ok()).toBeTruthy();
    const catalog = await (await dm.request.get('/api/monsters')).json();
    const pick = catalog.find((m) => m.name === 'Bandit') ?? catalog[0];
    const mId = (await (await dm.request.post(`/api/campaigns/${campaignId}/monsters`, { data: { monster_id: pick.id } })).json()).id;
    const awayId = (await (await dm.request.post(`/api/campaigns/${campaignId}/monsters`, { data: { monster_id: pick.id } })).json()).id;   // in the encounter, not on the board
    const sceneUrl = `/api/campaigns/${campaignId}/scene`;
    const sceneId = (await (await dm.request.get(sceneUrl)).json()).scene.id;
    expect((await dm.request.post(`/api/scenes/${sceneId}/tokens`, { data: { kind: 'character', characterId: pc.id, q: 0, r: 0 } })).ok()).toBeTruthy();
    expect((await dm.request.post(`/api/scenes/${sceneId}/tokens`, { data: { kind: 'monster', campaignMonsterId: mId, q: 2, r: 0 } })).ok()).toBeTruthy();
    const step = (page, body) => page.request.post(`/api/campaigns/${campaignId}/initiative`, { data: body });
    const turnsFor = async (page) => (await (await page.request.get(sceneUrl)).json()).turns;
    const entry = (turns, key) => turns.lineup.find((e) => `${e.kind}:${e.id}` === key);
    const heroKey = `character:${pc.id}`;
    const banditKey = `monster:${mId}`;

    expect((await step(player, { op: 'lineup' })).ok()).toBe(false);           // the DM's button
    expect((await step(dm, { op: 'lineup' })).ok()).toBeTruthy();
    let turns = await turnsFor(player);
    expect(turns.order).toEqual([]);                                            // no fight yet
    expect(entry(turns, banditKey)).toMatchObject({ rolled: true, roll: null, out: false });   // a monster's number stays the DM's
    expect(entry(turns, heroKey)).toMatchObject({ rolled: false, roll: null });
    expect(entry(turns, `monster:${awayId}`)).toBeUndefined();                  // only who is on the board

    // the player rolls on their sheet: the place fills in; a second roll doesn't change it
    const rolled = await player.request.post(`/api/sheets/character/${pc.id}/act`, { data: { actionKey: 'initiative', kind: 'check' } });
    expect(rolled.ok(), await rolled.text()).toBeTruthy();
    const total = Number((await rolled.json()).text.match(/Initiative: (-?\d+)/)[1]);
    expect(entry(await turnsFor(player), heroKey)).toMatchObject({ rolled: true, roll: total });
    await player.request.post(`/api/sheets/character/${pc.id}/act`, { data: { actionKey: 'initiative', kind: 'check' } });
    expect(entry(await turnsFor(player), heroKey).roll).toBe(total);

    // the x: out, and back in
    expect((await step(dm, { op: 'out', key: banditKey })).ok()).toBeTruthy();
    expect(entry(await turnsFor(dm), banditKey).out).toBe(true);
    expect((await step(dm, { op: 'out', key: banditKey })).ok()).toBeTruthy();
    expect(entry(await turnsFor(dm), banditKey).out).toBe(false);

    // Start: both in order, round 1, the lineup gone
    expect((await step(dm, { op: 'start' })).ok()).toBeTruthy();
    turns = await turnsFor(player);
    expect(turns.round).toBe(1);
    expect(turns.order.map((e) => `${e.kind}:${e.id}`).sort()).toEqual([heroKey, banditKey].sort());
    expect(turns.lineup).toBeUndefined();
    expect((await step(dm, { op: 'start' })).status()).toBe(400);              // nothing to start now
  } finally {
    expect((await dm.request.delete(`/api/campaigns/${campaignId}`)).ok()).toBeTruthy();
  }
});

// BA4, free roam. No fight: the hero walks further than its speed in one move; Dash makes its piece run (and pressed
// again, walk); it hides, and the DM, asked on the DM page, says it works; the bandit's Search rolls; then the hero
// attacks the bandit through its sheet, which opens the Initiate-combat lineup by itself.
test('board actions: free roam out of combat (BA4)', async ({ browser }) => {
  test.setTimeout(90_000);
  const dm = await (await browser.newContext()).newPage();
  const player = await (await browser.newContext()).newPage();
  await login(player, 'smoketest');
  const theirs = (await (await player.request.get('/api/home')).json()).characters ?? [];
  test.skip(!theirs.length, 'The test account has no finished character');
  const pc = theirs[0];
  await login(dm, 'smoketest2');
  const created = await dm.request.post('/api/campaigns', { data: { name: `Smoke Roam ${Date.now()}`, description: 'Created by the smoke tests (free roam).' } });
  expect(created.ok()).toBeTruthy();
  const campaignId = (await created.json()).id;
  try {
    const code = (await (await dm.request.get(`/api/campaigns/${campaignId}`)).json()).campaign.invite_code;
    expect((await player.request.post('/api/campaigns/join', { data: { code } })).ok()).toBeTruthy();
    expect((await player.request.put(`/api/campaigns/${campaignId}/character`, { data: { characterId: pc.id } })).ok()).toBeTruthy();
    const catalog = await (await dm.request.get('/api/monsters')).json();
    const pick = catalog.find((m) => m.name === 'Bandit') ?? catalog[0];
    const mId = (await (await dm.request.post(`/api/campaigns/${campaignId}/monsters`, { data: { monster_id: pick.id } })).json()).id;
    const sceneUrl = `/api/campaigns/${campaignId}/scene`;
    const sceneId = (await (await dm.request.get(sceneUrl)).json()).scene.id;
    expect((await dm.request.post(`/api/scenes/${sceneId}/tokens`, { data: { kind: 'character', characterId: pc.id, q: -6, r: 0 } })).ok()).toBeTruthy();
    expect((await dm.request.post(`/api/scenes/${sceneId}/tokens`, { data: { kind: 'monster', campaignMonsterId: mId, q: 6, r: 0 } })).ok()).toBeTruthy();
    const tokensFor = async (page) => (await (await page.request.get(sceneUrl)).json()).tokens;
    const tokens = await tokensFor(dm);
    const hero = tokens.find((t) => t.characterId === pc.id);
    const bandit = tokens.find((t) => t.monsterId === mId);
    const heroOf = async (page) => (await tokensFor(page)).find((t) => t.id === hero.id);

    // a long walk: 11 hexes (55 ft), more than the hero's speed, in one move
    const walked = await player.request.post(`/api/tokens/${hero.id}/move`, { data: { q: 5, r: 0 } });
    expect(walked.ok(), await walked.text()).toBeTruthy();
    expect(await heroOf(player)).toMatchObject({ q: 5, r: 0 });

    // Dash: the piece runs, and walks again
    expect((await (await player.request.post(`/api/tokens/${hero.id}/dash`)).json()).running).toBe(true);
    expect((await heroOf(player)).running).toBe(true);
    expect((await (await player.request.post(`/api/tokens/${hero.id}/dash`)).json()).running).toBe(false);
    expect((await heroOf(player)).running).toBeUndefined();

    // Hide: the DM is asked on the DM page and says it works
    await dm.goto(`/campaign/${campaignId}/dm`);
    await expect(dm.getByRole('heading', { name: 'Encounter' })).toBeVisible();
    const hiding = player.request.post(`/api/tokens/${hero.id}/hide`);
    const ask = dm.getByRole('alertdialog');
    await expect(ask).toContainText(/Does .+'s Hide work\?/, { timeout: 10_000 });
    await expect(ask).toContainText(/Stealth \d+/);
    await ask.getByRole('button', { name: /It works/ }).click();
    const hid = await hiding;
    expect(hid.ok(), await hid.text()).toBeTruthy();
    expect((await hid.json()).entry.title).toMatch(/hides$/);
    expect((await heroOf(player)).hidden).toBe(true);

    // the bandit searches (out of combat it rolls too)
    const searched = await dm.request.post(`/api/tokens/${bandit.id}/search`);
    expect(searched.ok(), await searched.text()).toBeTruthy();
    expect((await searched.json()).entry.lines[0]).toMatch(/^Awareness \d+ \(rolled \d+\): finds /);

    // an attack out of combat: declared, rolled on the sheet, and the lineup opens by itself
    expect((await player.request.post(`/api/tokens/${hero.id}/declare`, { data: { target: bandit.id } })).ok()).toBeTruthy();
    const pending = (await (await player.request.get('/api/attacks/pending')).json())[0];
    test.skip(!pending.choices.length, 'The hero has nothing that reaches the bandit');
    const struck = await player.request.post(`/api/tokens/${hero.id}/act`, { data: { actionKey: pending.choices[0].key, target: bandit.id } });
    expect(struck.ok(), await struck.text()).toBeTruthy();
    const turns = (await (await player.request.get(sceneUrl)).json()).turns;
    expect(turns.order).toEqual([]);
    expect(turns.lineup.map((e) => `${e.kind}:${e.id}`).sort()).toEqual([`character:${pc.id}`, `monster:${mId}`].sort());
  } finally {
    expect((await dm.request.delete(`/api/campaigns/${campaignId}`)).ok()).toBeTruthy();
  }
});

// BA6, death rolls in the health block. The hero drops to 0 HP: its sheet's health block shows the 3 + 3 boxes and
// the Death roll button. Out of a fight a roll is made any time; in a fight only on its own turn, once. The end heals
// it back (which clears dying, or dead).
test('board actions: death rolls from the sheet\'s health block (BA6)', async ({ browser }) => {
  test.setTimeout(90_000);
  const dm = await (await browser.newContext()).newPage();
  const player = await (await browser.newContext()).newPage();
  await login(player, 'smoketest');
  const theirs = (await (await player.request.get('/api/home')).json()).characters ?? [];
  test.skip(!theirs.length, 'The test account has no finished character');
  const pc = theirs[0];
  await login(dm, 'smoketest2');
  const sheetUrl = `/api/sheets/character/${pc.id}`;
  const { hp: startHp } = (await (await player.request.get(sheetUrl)).json()).creature;
  const created = await dm.request.post('/api/campaigns', { data: { name: `Smoke Death ${Date.now()}`, description: 'Created by the smoke tests (death rolls).' } });
  expect(created.ok()).toBeTruthy();
  const campaignId = (await created.json()).id;
  try {
    const code = (await (await dm.request.get(`/api/campaigns/${campaignId}`)).json()).campaign.invite_code;
    expect((await player.request.post('/api/campaigns/join', { data: { code } })).ok()).toBeTruthy();
    expect((await player.request.put(`/api/campaigns/${campaignId}/character`, { data: { characterId: pc.id } })).ok()).toBeTruthy();
    const catalog = await (await dm.request.get('/api/monsters')).json();
    const pick = catalog.find((m) => m.name === 'Bandit') ?? catalog[0];
    const mId = (await (await dm.request.post(`/api/campaigns/${campaignId}/monsters`, { data: { monster_id: pick.id } })).json()).id;
    const sceneUrl = `/api/campaigns/${campaignId}/scene`;
    const sceneId = (await (await dm.request.get(sceneUrl)).json()).scene.id;
    expect((await dm.request.post(`/api/scenes/${sceneId}/tokens`, { data: { kind: 'character', characterId: pc.id, q: 0, r: 0 } })).ok()).toBeTruthy();
    expect((await dm.request.post(`/api/scenes/${sceneId}/tokens`, { data: { kind: 'monster', campaignMonsterId: mId, q: 3, r: 0 } })).ok()).toBeTruthy();
    const deathRoll = () => player.request.post(`${sheetUrl}/death-roll`, { data: {} });
    const marks = async () => { const c = (await (await player.request.get(sheetUrl)).json()).creature; return (c.causes.dying?.successes ?? 0) + (c.causes.dying?.failures ?? 0); };

    expect((await deathRoll()).status()).toBe(400);                                 // not at 0 HP: nothing to roll
    expect((await player.request.post(`${sheetUrl}/temp-hp`, { data: { clear: true } })).ok()).toBeTruthy();
    expect((await player.request.post(`${sheetUrl}/hp`, { data: { action: 'damage', amount: 999 } })).ok()).toBeTruthy();

    // the health block shows the boxes and the button
    await player.goto(`/characters/${pc.id}`);
    const health = player.getByRole('region', { name: 'Health' });
    await expect(health.getByLabel('Death rolls')).toBeVisible({ timeout: 15_000 });
    await expect(health.getByLabel('0 of 3 successes')).toBeVisible();
    await expect(health.getByLabel('0 of 3 failures')).toBeVisible();
    await health.getByRole('button', { name: 'Death roll' }).click();                // out of a fight: any time
    await expect.poll(marks).toBeGreaterThan(0);

    // in a fight: not off its turn; on it, once
    const initiative = (op) => dm.request.post(`/api/campaigns/${campaignId}/initiative`, { data: { op } });
    const turnsNow = async () => (await (await dm.request.get(sceneUrl)).json()).turns;
    const whose = (t) => `${t.order[t.turn].kind}:${t.order[t.turn].id}`;
    const turnOf = async (key) => { for (let i = 0; i < 4 && whose(await turnsNow()) !== key; i++) expect((await initiative('next')).ok()).toBeTruthy(); };
    expect((await initiative('roll')).ok()).toBeTruthy();
    await turnOf(`monster:${mId}`);
    const offTurn = await deathRoll();
    test.skip(offTurn.status() === 400 && /has nothing to roll/.test(await offTurn.text()), 'The first roll already settled it (up or dead)');
    expect(offTurn.status()).toBe(400);
    expect(await offTurn.text()).toMatch(/on its own turn/);
    await turnOf(`character:${pc.id}`);
    const onTurn = await deathRoll();
    expect(onTurn.ok(), await onTurn.text()).toBeTruthy();
    expect((await onTurn.json()).text).toMatch(/death roll: \d+/);
    expect((await turnsNow()).uses[`character:${pc.id}`].deathRolled).toBe(true);
    expect((await deathRoll()).status()).toBe(400);                                 // once a turn
  } finally {
    // back as it was: healed (which clears dying, or dead), and the tale goes
    const now = (await (await player.request.get(sheetUrl)).json()).creature.hp;
    if (now.current !== startHp.current) await player.request.post(`${sheetUrl}/hp`, { data: { action: 'heal', amount: Math.max(1, startHp.current - now.current) } });
    if (startHp.temp) await player.request.post(`${sheetUrl}/temp-hp`, { data: { amount: startHp.temp } });
    expect((await dm.request.delete(`/api/campaigns/${campaignId}`)).ok()).toBeTruthy();
  }
});
