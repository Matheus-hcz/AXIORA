import { readFileSync } from 'node:fs';
import { expect } from '@playwright/test';
import { test } from './helpers';

test('a página inicial leva à demonstração, que não fala com o servidor', async ({ page }) => {
  const external: string[] = [];
  page.on('request', (r) => {
    if (!r.url().startsWith('http://localhost:4173') && !r.url().startsWith('data:')) external.push(r.url());
  });
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Sua postura em números');
  await page.getByRole('link', { name: 'Ver demonstração' }).click();
  await expect(page.getByRole('img', { name: /vista frontal/ })).toBeVisible();
  await page.getByRole('button', { name: 'Lateral direita' }).click();
  await expect(page.getByRole('img', { name: /vista lateral direita/ })).toBeVisible();
  await page.getByRole('button', { name: 'Comparar 2 e 3' }).click();
  await expect(page.getByRole('columnheader', { name: /Diferença/ })).toBeVisible();

  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Baixar CSV' }).click();
  expect(readFileSync(await (await download).path(), 'utf8')).toContain('shoulder_tilt');
  expect(external).toEqual([]);
});

test('nenhuma página pública transborda na horizontal', async ({ page }) => {
  for (const path of ['/', '/demo', '/login?modo=cadastro', '/privacidade', '/nao-existe']) {
    await page.goto(path);
    await expect(page.getByRole('heading', { level: path === '/nao-existe' ? 2 : 1 }).first()).toBeVisible();
    const extra = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(extra, path).toBeLessThanOrEqual(0);
  }
});
