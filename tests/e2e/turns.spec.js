// Turn economy E8 (spec: docs/specs/turn-economy.md): a fight on the live board, through the real routes.
// The second smoke account makes a throwaway tale and is its DM; the first joins with its character. One monster, the
// turn order rolled, then: an attack uses the action (a second is refused, and so is Dash), a move past the movement
// left is refused and a short one is counted, a player can't move off their turn, the DM's monster attacks on its turn
// and uses its action, the next round gives everything back, Dash adds a speed. The players' view (the TV) gets no
// monster HP; the DM window opens with its minimap. The character's HP is put back, and the tale deleted, at the end.
import { test, expect } from '@playwright/test';
import { login, closePagesAfterEach } from './helpers.js';

// Both tests fight with the same test character: one at a time, or one's hits change the other's HP
test.describe.configure({ mode: 'serial' });

closePagesAfterEach(test);

test('turn economy: movement, actions, Dash and the reset, as the server keeps them', async ({ browser }) => {
  test.setTimeout(150_000);          // the player's 3D table and the TV view are slow pages in a test browser
  const dm = await (await browser.newContext()).newPage();
  const player = await (await browser.newContext()).newPage();
  await login(player, 'smoketest');
  const theirs = (await (await player.request.get('/api/home')).json()).characters ?? [];
  test.skip(!theirs.length, 'The test account has no finished character');
  const pc = theirs[0];
  const sheetUrl = `/api/sheets/character/${pc.id}`;
  await login(dm, 'smoketest2');

  const created = await dm.request.post('/api/campaigns', { data: { name: `Smoke Turns ${Date.now()}`, description: 'Created by the smoke tests (turn economy).' } });
  expect(created.ok()).toBeTruthy();
  const campaignId = (await created.json()).id;
  const startHp = (await (await player.request.get(sheetUrl)).json()).creature.hp;
  try {
    // ---- the tale, the board, two tokens side by side, the turn order ----
    const code = (await (await dm.request.get(`/api/campaigns/${campaignId}`)).json()).campaign.invite_code;
    expect((await player.request.post('/api/campaigns/join', { data: { code } })).ok()).toBeTruthy();
    expect((await player.request.put(`/api/campaigns/${campaignId}/character`, { data: { characterId: pc.id } })).ok()).toBeTruthy();
    test.skip(startHp.current < 1, 'The player character is down');

    const catalog = await (await dm.request.get('/api/monsters')).json();
    const pick = catalog.find((m) => m.name === 'Bandit') ?? catalog[0];
    const added = await dm.request.post(`/api/campaigns/${campaignId}/monsters`, { data: { monster_id: pick.id } });
    expect(added.ok()).toBeTruthy();
    const monsterId = (await added.json()).id;

    const scene = await (await dm.request.get(`/api/campaigns/${campaignId}/scene`)).json();
    const sceneId = scene.scene.id;
    const place = (body) => dm.request.post(`/api/scenes/${sceneId}/tokens`, { data: body });
    expect((await place({ kind: 'character', characterId: pc.id, q: 0, r: 0 })).ok()).toBeTruthy();
    expect((await place({ kind: 'monster', campaignMonsterId: monsterId, q: 1, r: 0 })).ok()).toBeTruthy();
    const tokens = (await (await dm.request.get(`/api/campaigns/${campaignId}/scene`)).json()).tokens;
    const hero = tokens.find((t) => t.characterId === pc.id);
    const foe = tokens.find((t) => t.monsterId === monsterId);

    const heroKey = `character:${pc.id}`, foeKey = `monster:${monsterId}`;
    const initiative = (op) => dm.request.post(`/api/campaigns/${campaignId}/initiative`, { data: { op } });
    const turnsNow = async () => (await (await dm.request.get(`/api/campaigns/${campaignId}/scene`)).json()).turns;
    const whose = (t) => `${t.order[t.turn].kind}:${t.order[t.turn].id}`;
    expect((await initiative('roll')).ok()).toBeTruthy();
    for (let i = 0; i < 3 && whose(await turnsNow()) !== heroKey; i++) expect((await initiative('next')).ok()).toBeTruthy();
    expect(whose(await turnsNow())).toBe(heroKey);

    const heroActions = await (await player.request.get(`/api/tokens/${hero.id}/actions`)).json();
    const speedHexes = Math.floor(heroActions.speedFt / 5);
    const swing = heroActions.choices.find((c) => c.kind === 'weapon' && c.cost === 'action');
    test.skip(!swing || speedHexes < 1 || speedHexes > 10, 'The character has no weapon, or an unusual speed');

    // ---- the player's turn ----
    const act = (page, tokenId, actionKey, target) => page.request.post(`/api/tokens/${tokenId}/act`, { data: { actionKey, target } });
    const moveTo = (page, tokenId, q, r) => page.request.post(`/api/tokens/${tokenId}/move`, { data: { q, r } });
    expect((await act(player, hero.id, swing.key, foe.id)).ok()).toBeTruthy();                      // the attack lands (hit or miss)
    expect((await turnsNow()).uses[heroKey].action).toBe(true);
    const again = await act(player, hero.id, swing.key, foe.id);
    expect(again.status()).toBe(400);
    expect((await again.json()).error).toMatch(/already used/);
    expect((await player.request.post(`/api/tokens/${hero.id}/dash`)).status()).toBe(400);         // Dash needs the action
    const tooFar = await moveTo(player, hero.id, 0, -(speedHexes + 1));
    expect(tooFar.status()).toBe(400);
    expect((await tooFar.json()).error).toMatch(/movement left/);
    expect((await moveTo(player, hero.id, 0, -1)).ok()).toBeTruthy();
    expect((await turnsNow()).uses[heroKey].movedFt).toBe(5);
    expect((await moveTo(player, foe.id, 2, 0)).status()).toBe(403);                                 // not theirs

    // ---- the monster's turn: the player waits, the DM attacks ----
    expect((await initiative('next')).ok()).toBeTruthy();
    expect(whose(await turnsNow())).toBe(foeKey);
    const waiting = await moveTo(player, hero.id, 0, -2);
    expect(waiting.status()).toBe(403);
    expect((await waiting.json()).error).toMatch(/isn't your turn/);
    // a monster walks slower as it gets hurt, and the hero may have hit it: healed to full first
    expect((await dm.request.post(`/api/sheets/monster/${monsterId}/hp`, { data: { action: 'heal', amount: 99 } })).ok()).toBeTruthy();
    expect((await moveTo(dm, foe.id, 1, -1)).ok()).toBeTruthy();                                    // next to the hero again
    const foeActions = await (await dm.request.get(`/api/tokens/${foe.id}/actions`)).json();
    const claw = foeActions.choices.find((c) => c.kind === 'weapon' && c.cost === 'action');
    if (claw) {
      // the test hero has few HP and a hero at 0 can't walk: a temporary 30 keeps the strike from dropping it (the end clears it)
      expect((await player.request.post(`${sheetUrl}/temp-hp`, { data: { amount: 30 } })).ok()).toBeTruthy();
      expect((await act(dm, foe.id, claw.key, hero.id)).ok()).toBeTruthy();
      expect((await turnsNow()).uses[foeKey].action).toBe(true);
    }

    // ---- round 2: everything comes back; Dash adds a speed ----
    expect((await initiative('next')).ok()).toBeTruthy();
    const round2 = await turnsNow();
    expect(whose(round2)).toBe(heroKey);
    expect(round2.uses[heroKey]).toEqual({ movedFt: 0, dashes: 0, action: false, bonus: false, reaction: false });
    expect((await player.request.post(`/api/tokens/${hero.id}/dash`)).ok()).toBeTruthy();
    expect((await turnsNow()).uses[heroKey]).toMatchObject({ dashes: 1, action: true });
    // further than one speed. Speed is read again: a hero hurt by the monster's attack is slower (speed follows HP)
    const speedNow = Math.floor((await (await player.request.get(`/api/tokens/${hero.id}/actions`)).json()).speedFt / 5);
    test.skip(speedNow < 1, 'The hero is too hurt to walk');
    const longMove = await moveTo(player, hero.id, -(speedNow + 1), -1);
    expect(longMove.ok(), await longMove.text()).toBeTruthy();

    // ---- the TV gets the players' view; the DM sheet (the DM page) opens ----
    const tv = await (await dm.request.get(`/api/campaigns/${campaignId}/scene?view=players`)).json();
    expect(tv.isDm).toBe(false);
    expect(tv.placeable?.monsters ?? []).toEqual([]);              // the TV may place the party, never sees the monster list
    expect(tv.tokens.find((t) => t.id === foe.id)?.hp ?? null).toBeNull();
    await dm.goto(`/campaign/${campaignId}/dm`);
    await expect(dm.getByRole('heading', { name: 'Initiative' })).toBeVisible();

    // the table page itself draws, for the player and for the DM in both views, without a page error
    const errors = [];
    for (const page of [player, dm]) page.on('pageerror', (e) => errors.push(e.message));
    await player.goto(`/campaign/${campaignId}/table`);
    await expect(player.getByRole('button', { name: 'Camera', exact: true })).toBeVisible({ timeout: 30_000 });     // the 3D table is the heaviest page
    await dm.goto(`/campaign/${campaignId}/table`);
    // the DM's other screens are in the board pill's More menu (the HUD rework)
    const more = dm.getByRole('button', { name: 'Menu', exact: true });
    await expect(more).toBeVisible({ timeout: 30_000 });
    await more.click();
    await expect(dm.getByRole('menuitem', { name: /^DM sheet/ })).toBeVisible();
    await dm.getByRole('menuitem', { name: /^Players' view/ }).click();
    await expect(dm).toHaveURL(/tv=1/);
    await dm.getByRole('button', { name: 'Menu', exact: true }).click();
    await expect(dm.getByRole('menuitem', { name: /^Players' view/ })).toHaveAttribute('aria-pressed', 'true');
    expect(errors).toEqual([]);
  } finally {
    // put the character's HP back, then the tale goes (its board, tokens and monster with it)
    const now = (await (await player.request.get(sheetUrl)).json()).creature.hp;
    const diff = startHp.current - now.current;
    if (diff !== 0) await player.request.post(`${sheetUrl}/hp`, { data: { action: diff > 0 ? 'heal' : 'damage', amount: Math.abs(diff) } });
    if (now.temp !== startHp.temp) await player.request.post(`${sheetUrl}/temp-hp`, { data: { clear: true } });
    expect((await dm.request.delete(`/api/campaigns/${campaignId}`)).ok()).toBeTruthy();
  }
});

// E2b and E2c: a summon is a creature with its own turn, which its owner plays; a monster's reaction asks the DM (the
// pop-up in the DM window), and a yes changes the act and shows in the feed.
test('turn economy: a summon takes its own turn; a monster reaction asks the DM', async ({ browser }) => {
  test.setTimeout(90_000);
  const dm = await (await browser.newContext()).newPage();
  const player = await (await browser.newContext()).newPage();
  await login(player, 'smoketest');
  const theirs = (await (await player.request.get('/api/home')).json()).characters ?? [];
  test.skip(!theirs.length, 'The test account has no finished character');
  const pc = theirs[0];
  await login(dm, 'smoketest2');

  const created = await dm.request.post('/api/campaigns', { data: { name: `Smoke Reactions ${Date.now()}`, description: 'Created by the smoke tests (turn economy).' } });
  const campaignId = (await created.json()).id;
  const sheetUrl = `/api/sheets/character/${pc.id}`;
  const startHp = (await (await player.request.get(sheetUrl)).json()).creature.hp;
  try {
    const code = (await (await dm.request.get(`/api/campaigns/${campaignId}`)).json()).campaign.invite_code;
    expect((await player.request.post('/api/campaigns/join', { data: { code } })).ok()).toBeTruthy();
    expect((await player.request.put(`/api/campaigns/${campaignId}/character`, { data: { characterId: pc.id } })).ok()).toBeTruthy();
    const catalog = await (await dm.request.get('/api/monsters')).json();
    const stalker = catalog.find((m) => m.name === 'Gloam Stalker');
    const wolf = catalog.find((m) => m.name === 'Bandit') ?? catalog[0];
    test.skip(!stalker, 'No Gloam Stalker in the monster pack');
    const stalkerId = (await (await dm.request.post(`/api/campaigns/${campaignId}/monsters`, { data: { monster_id: stalker.id } })).json()).id;

    const scene = await (await dm.request.get(`/api/campaigns/${campaignId}/scene`)).json();
    const sceneId = scene.scene.id;
    const playerId = (await (await player.request.get(`/api/campaigns/${campaignId}/scene`)).json()).userId;
    const place = (body) => dm.request.post(`/api/scenes/${sceneId}/tokens`, { data: body });
    expect((await place({ kind: 'character', characterId: pc.id, q: 0, r: 0 })).ok()).toBeTruthy();
    expect((await place({ kind: 'monster', campaignMonsterId: stalkerId, q: 1, r: 0 })).ok()).toBeTruthy();
    // E2c: a summon needs a stat block; with one, it is a creature of the player's
    expect((await place({ kind: 'summon', name: 'Nameless', ownerId: playerId, q: -1, r: 0 })).status()).toBe(400);
    expect((await place({ kind: 'summon', monsterId: wolf.id, name: 'Pip', ownerId: playerId, q: -1, r: 0 })).ok()).toBeTruthy();
    const tokens = (await (await player.request.get(`/api/campaigns/${campaignId}/scene`)).json()).tokens;
    const hero = tokens.find((t) => t.characterId === pc.id);
    const pip = tokens.find((t) => t.name === 'Pip');
    const foe = tokens.find((t) => t.monsterId === stalkerId);
    expect(pip.kind).toBe('summon');
    expect(pip.hp).not.toBeNull();                                         // the party sees its summon's HP
    expect((await (await player.request.get(`/api/tokens/${pip.id}/actions`)).json()).speedFt).toBeGreaterThan(0);

    const initiative = (op) => dm.request.post(`/api/campaigns/${campaignId}/initiative`, { data: { op } });
    const turnsNow = async () => (await (await dm.request.get(`/api/campaigns/${campaignId}/scene`)).json()).turns;
    const whose = (t) => `${t.order[t.turn].kind}:${t.order[t.turn].id}`;
    expect((await initiative('roll')).ok()).toBeTruthy();
    const order = (await turnsNow()).order.map((e) => `${e.kind}:${e.id}`);
    expect(order).toContain(`monster:${pip.monsterId}`);                   // the summon rolled its own initiative

    // the summon's turn: its owner moves it; the hero can't move then
    for (let i = 0; i < 4 && whose(await turnsNow()) !== `monster:${pip.monsterId}`; i++) await initiative('next');
    expect((await player.request.post(`/api/tokens/${pip.id}/move`, { data: { q: -1, r: 1 } })).ok()).toBeTruthy();
    expect((await player.request.post(`/api/tokens/${hero.id}/move`, { data: { q: 0, r: 1 } })).status()).toBe(403);

    // the hero's turn: the DM sheet is open, the hero attacks the stalker, the DM is asked, says yes
    await dm.goto(`/campaign/${campaignId}/dm`);
    await expect(dm.getByRole('heading', { name: 'Encounter' })).toBeVisible();
    for (let i = 0; i < 4 && whose(await turnsNow()) !== `character:${pc.id}`; i++) await initiative('next');
    const swing = (await (await player.request.get(`/api/tokens/${hero.id}/actions`)).json()).choices.find((c) => c.kind === 'weapon' && c.cost === 'action');
    test.skip(!swing, 'The character has no weapon');
    const acting = player.request.post(`/api/tokens/${hero.id}/act`, { data: { actionKey: swing.key, target: foe.id } });
    const ask = dm.getByRole('alertdialog');
    await expect(ask).toContainText('Sudden Stillness', { timeout: 8_000 });
    await ask.getByRole('button', { name: /Sudden Stillness/ }).click();
    const answer = await acting;
    expect(answer.ok()).toBeTruthy();
    expect((await answer.json()).lines.join(' ')).toMatch(/reacts: Sudden Stillness/);
    expect((await turnsNow()).uses[`monster:${stalkerId}`].reaction).toBe(true);
  } finally {
    const now = (await (await player.request.get(sheetUrl)).json()).creature.hp;
    const diff = startHp.current - now.current;
    if (diff !== 0) await player.request.post(`${sheetUrl}/hp`, { data: { action: diff > 0 ? 'heal' : 'damage', amount: Math.abs(diff) } });
    expect((await dm.request.delete(`/api/campaigns/${campaignId}`)).ok()).toBeTruthy();
  }
});
