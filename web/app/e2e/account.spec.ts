import { readFileSync } from 'node:fs';
import { expect } from '@playwright/test';
import { DEMO_FILES } from './fixtures';
import { emailLink, PASSWORD, signIn, signUp, test } from './helpers';

test('importa, compara, vê o histórico, exporta e exclui a conta', async ({ page, browser }) => {
  const email = await signUp(page);

  // Cria com duas capturas e recusa um arquivo inválido.
  await page.getByRole('link', { name: 'Criar avaliação' }).click();
  await page.getByLabel(/Nome da avaliação/).fill('P01, sessão 1');
  await page.locator('input[type=file]').setInputFiles([
    DEMO_FILES.first,
    DEMO_FILES.side,
    { name: 'foto.json', mimeType: 'application/json', buffer: Buffer.from('{"image_base64":"x"}') },
  ]);
  await expect(page.locator('.file-error')).toContainText('foto.json');
  await page.getByRole('button', { name: 'Criar com 2 capturas' }).click();
  await expect(page.getByRole('heading', { name: 'P01, sessão 1' })).toBeVisible();
  const detailUrl = page.url();
  await expect(page.getByRole('img', { name: /vista frontal/ })).toBeVisible();

  // Reenviar o mesmo arquivo não duplica.
  await page.locator('input[type=file]').setInputFiles(DEMO_FILES.first);
  await expect(page.getByText('1 captura já estava aqui.')).toBeVisible();

  // Segunda avaliação, criada vazia.
  await page.getByRole('link', { name: 'Nova', exact: true }).click();
  await page.getByLabel(/Nome da avaliação/).fill('P01, sessão 2');
  await page.getByRole('button', { name: 'Criar avaliação' }).click();
  await expect(page.getByRole('heading', { name: 'Importe a primeira captura' })).toBeVisible();
  await page.locator('input[type=file]').setInputFiles(DEMO_FILES.second);
  await expect(page.getByText('1 captura adicionada.')).toBeVisible();

  // Comparação a partir da captura aberta.
  await page.getByRole('main').getByRole('link', { name: 'Comparar' }).click();
  await page.getByLabel('Captura A').selectOption({ index: 1 });
  await expect(page.getByRole('row', { name: /Inclinação da linha dos ombros/ })).toBeVisible();

  // Histórico com teclado.
  await page.getByRole('link', { name: 'Histórico' }).click();
  await page.getByRole('application').focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.locator('.chart-tip')).toContainText('P01, sessão 1');

  // Exportação de tudo.
  await page.getByRole('link', { name: 'Ajustes' }).click();
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Tudo em JSON' }).click();
  const data = JSON.parse(readFileSync(await (await download).path(), 'utf8'));
  expect(data.assessments).toHaveLength(2);
  expect(data.captures).toHaveLength(3);

  // Outra conta não vê nada, nem com o endereço direto.
  const other = await (await browser.newContext({ baseURL: 'http://localhost:4173' })).newPage();
  await signUp(other);
  await other.goto(detailUrl);
  await expect(other.getByRole('heading', { name: 'Não encontramos isso' })).toBeVisible();
  await other.context().close();

  // Excluir exige a senha certa e impede novo login.
  await page.getByRole('button', { name: 'Excluir minha conta' }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByLabel('Senha').fill('senha-errada-1');
  await dialog.getByRole('button', { name: 'Excluir para sempre' }).click();
  await expect(dialog.getByText('E-mail ou senha incorretos.')).toBeVisible();
  await dialog.getByLabel('Senha').fill(PASSWORD);
  await dialog.getByRole('button', { name: 'Excluir para sempre' }).click();
  await expect(page).toHaveURL(/\/login$/);
  await signIn(page, email);
  await expect(page.getByText('E-mail ou senha incorretos.')).toBeVisible();
});

test('renomeia e exclui captura e avaliação', async ({ page }) => {
  await signUp(page);
  await page.getByRole('link', { name: 'Criar avaliação' }).click();
  await page.getByLabel(/Nome da avaliação/).fill('Rascunho');
  await page.locator('input[type=file]').setInputFiles(DEMO_FILES.first);
  await page.getByRole('button', { name: 'Criar com 1 captura' }).click();

  await page.getByRole('button', { name: 'Renomear' }).click();
  await page.getByRole('dialog').getByLabel('Nome').fill('P02');
  await page.getByRole('button', { name: 'Salvar' }).click();
  await expect(page.getByRole('heading', { name: 'P02' })).toBeVisible();

  await page.getByRole('button', { name: 'Excluir captura' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Excluir captura' }).click();
  await expect(page.getByRole('heading', { name: 'Importe a primeira captura' })).toBeVisible();

  await page.getByRole('button', { name: 'Excluir', exact: true }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Excluir avaliação' }).click();
  await expect(page.getByRole('heading', { name: 'Comece pela primeira avaliação' })).toBeVisible();
});

test('recupera a senha e trata link usado', async ({ page }) => {
  const email = await signUp(page);
  await page.getByRole('button', { name: 'Sair' }).click();
  await page.getByRole('button', { name: 'Esqueci a senha' }).click();
  await page.getByLabel('E-mail').fill(email);
  await page.getByRole('button', { name: 'Enviar link' }).click();
  const link = await emailLink(page, email, /reset|password|senha/i);
  await page.goto(link);
  await page.getByLabel('Nova senha').fill('outra-senha-2');
  await page.getByRole('button', { name: 'Salvar senha' }).click();
  await expect(page).toHaveURL(/\/app$/);

  await page.getByRole('button', { name: 'Sair' }).click();
  await signIn(page, email, 'outra-senha-2');
  await expect(page).toHaveURL(/\/app$/);

  await page.getByRole('button', { name: 'Sair' }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.goto(link);
  await expect(page.getByText('Esse link expirou ou já foi usado.')).toBeVisible();
});

test('área da conta exige login e volta para a página pedida', async ({ page }) => {
  const email = await signUp(page);
  await page.getByRole('button', { name: 'Sair' }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.goto('/app/history');
  await page.getByLabel('E-mail').fill(email);
  await page.getByLabel('Senha').fill(PASSWORD);
  await page.getByRole('button', { name: 'Entrar', exact: true }).click();
  await expect(page).toHaveURL(/\/app\/history$/);
});

test('relatório legível e menu no rodapé do celular', async ({ page }) => {
  await signUp(page);
  await page.getByRole('link', { name: 'Criar avaliação' }).click();
  await page.getByLabel(/Nome da avaliação/).fill('P03');
  await page.locator('input[type=file]').setInputFiles(DEMO_FILES.first);
  await page.getByRole('button', { name: 'Criar com 1 captura' }).click();
  await page.getByRole('link', { name: 'Relatório PDF' }).click();

  // O nome da medida usa a tinta do papel, não a cor clara do tema escuro.
  const ink = await page.locator('.sheet').evaluate((el) => getComputedStyle(el).color);
  await expect(page.locator('.sheet tbody th').first()).toHaveCSS('color', ink);

  await page.setViewportSize({ width: 360, height: 740 });
  await page.getByRole('link', { name: 'Voltar' }).click();
  await expect(page.getByRole('heading', { name: 'P03' })).toBeVisible();
  const nav = (await page.locator('.topbar nav').boundingBox())!;
  expect(Math.round(nav.y + nav.height)).toBe(740);
  await page.getByRole('button', { name: 'Sair' }).click();
  await expect(page).toHaveURL(/\/login$/);
});
