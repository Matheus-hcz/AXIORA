import { expect, test as base, type Page } from '@playwright/test';

const MAIL = process.env.MAILPIT_URL ?? 'http://127.0.0.1:54324';
export const PASSWORD = 'senha-teste-1';

/** Falha se a página registrar erro, inclusive bloqueio da política de segurança (CSP). */
export const test = base.extend<{ cleanConsole: void }>({
  cleanConsole: [
    async ({ page }, use) => {
      const errors: string[] = [];
      page.on('pageerror', (error) => errors.push(String(error)));
      page.on('console', (message) => {
        // Respostas 4xx esperadas (senha errada, item de outra conta) são conferidas na tela.
        if (message.type() === 'error' && !message.text().startsWith('Failed to load resource')) {
          errors.push(message.text());
        }
      });
      await use();
      expect(errors).toEqual([]);
    },
    { auto: true },
  ],
});

export const newEmail = () => `teste-${Date.now()}-${Math.floor(Math.random() * 1e6)}@example.com`;

export async function emailLink(page: Page, to: string, subject: RegExp): Promise<string> {
  let link = '';
  await expect(async () => {
    const list = await (await page.request.get(`${MAIL}/api/v1/search?query=${encodeURIComponent(`to:${to}`)}`)).json();
    const found = list.messages.find((m: { Subject: string }) => subject.test(m.Subject));
    expect(found).toBeTruthy();
    const mail = await (await page.request.get(`${MAIL}/api/v1/message/${found.ID}`)).json();
    link = /href="([^"]+)"/.exec(mail.HTML)![1].replaceAll('&amp;', '&');
  }).toPass({ timeout: 15_000 });
  return link;
}

export async function signUp(page: Page): Promise<string> {
  const email = newEmail();
  await page.goto('/login?modo=cadastro');
  await page.getByLabel('E-mail').fill(email);
  await page.getByLabel('Senha').fill(PASSWORD);
  await page.getByRole('checkbox').check();
  await page.getByRole('button', { name: 'Criar conta' }).click();
  await expect(page.getByText('Enviamos um link')).toBeVisible();
  await page.goto(await emailLink(page, email, /confirm/i));
  await expect(page.getByRole('heading', { name: 'Comece pela primeira avaliação' })).toBeVisible();
  return email;
}

export async function signIn(page: Page, email: string, password = PASSWORD) {
  await page.goto('/login');
  await page.getByLabel('E-mail').fill(email);
  await page.getByLabel('Senha').fill(password);
  await page.getByRole('button', { name: 'Entrar', exact: true }).click();
}
