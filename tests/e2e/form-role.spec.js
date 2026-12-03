// R4.5: level 3 shows a calling, level 2 hides it, and the server refuses a calling or a skill that is not allowed.
import { test, expect } from '@playwright/test';
import { login } from './helpers.js';

test('role tab clears a calling below level 3 and refuses a bad skill', async ({ page }) => {
    await login(page);
    const created = await page.request.post('/api/characters', {
        data: { name: `Role ${Date.now()}`, level: 3, portrait_url: null },
    });
    expect(created.ok()).toBeTruthy();
    const { id } = await created.json();

    const form = await (await page.request.get(`/api/characters/${id}/form`)).json();
    const warrior = form.options.roles.find((role) => role.key === 'warrior');
    const options = await (await page.request.get(`/api/character-options?level=3&role_id=${warrior.id}`)).json();
    const calling = options.callings[0];
    const skills = options.skills.from.slice(0, options.skills.choose);

    await page.goto(`/characters/${id}/edit?tab=role`);
    await page.getByRole('button', { name: /^Warrior\b/ }).click();
    await expect(page.getByText('Hit die d12')).toBeVisible();
    await expect(page.getByRole('button', { name: 'Show the full rune' }).locator('img')).toHaveAttribute('src', /\/glyphs\/classes\/thumbs\/warrior\.webp$/);

    // callings and skills are buttons (aria-pressed shows which are picked)
    const panel = page.getByRole('tabpanel');
    await panel.getByRole('button', { name: calling.name, exact: true }).click();
    for (const skill of skills) await panel.getByRole('button', { name: skill, exact: true }).click();

    const saved = page.waitForResponse((res) => res.url().includes('/form/role') && res.request().method() === 'PUT');
    await page.getByRole('tabpanel').getByRole('button', { name: 'Save' }).click();
    expect((await saved).ok()).toBeTruthy();

    await page.reload();
    await expect(page.getByRole('button', { name: /^Warrior\b/ })).toHaveAttribute('aria-pressed', 'true');
    await expect(panel.getByRole('button', { name: calling.name, exact: true })).toHaveAttribute('aria-pressed', 'true');
    for (const skill of skills) await expect(panel.getByRole('button', { name: skill, exact: true })).toHaveAttribute('aria-pressed', 'true');

    // changing the level saves the header straight away
    const headerSaved = page.waitForResponse((res) => res.url().includes('/form/header') && res.request().method() === 'PUT');
    await page.getByLabel('Level').selectOption('2');
    expect((await headerSaved).ok()).toBeTruthy();
    // below level 3 the callings stay listed, but locked and none picked
    await expect(panel.getByText(/Callings unlock at level 3/)).toBeVisible();
    await expect(panel.getByRole('button', { name: calling.name, exact: true })).toHaveAttribute('aria-pressed', 'false');

    const after = await (await page.request.get(`/api/characters/${id}/form`)).json();
    expect(after.role.calling_id).toBeNull();

    const refusedCalling = await page.request.put(`/api/characters/${id}/form/role`, {
        data: { role_id: warrior.id, calling_id: calling.id, skills, feature_choices: {} },
    });
    expect(refusedCalling.status()).toBe(400);
    expect((await refusedCalling.json()).error).toMatch(/calling/i);

    const refusedSkill = await page.request.put(`/api/characters/${id}/form/role`, {
        data: { role_id: warrior.id, calling_id: null, skills: ['Not a skill', ...skills.slice(1)], feature_choices: {} },
    });
    expect(refusedSkill.status()).toBe(400);
    expect((await refusedSkill.json()).error).toMatch(/skill/i);

    const removed = await page.request.delete(`/api/characters/${id}`);
    expect(removed.ok()).toBeTruthy();
});
