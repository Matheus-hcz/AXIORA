import { spawn } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { expect } from '@playwright/test';
import { PASSWORD, signUp, test } from './helpers';

const env = Object.fromEntries(
  readFileSync(new URL('../.env.local', import.meta.url), 'utf8')
    .split('\n')
    .filter((line) => line.startsWith('VITE_'))
    .map((line) => [line.slice(0, line.indexOf('=')), line.slice(line.indexOf('=') + 1).trim()]),
);

/** Precisa do analisador instalado (`pip install -e analyzer-local`). */
function posturalab(args: string[], stdin = ''): Promise<{ code: number | null; output: string }> {
  const named = args.includes('--url');
  return new Promise((resolve, reject) => {
    // `detached` tira o terminal do processo, então a senha vem da entrada padrão.
    const child = spawn(process.env.PYTHON ?? 'python3', ['-m', 'posturalab.cli', ...args], {
      detached: true,
      env: named
        ? process.env
        : { ...process.env, AXIORA_URL: env.VITE_SUPABASE_URL, AXIORA_KEY: env.VITE_SUPABASE_PUBLISHABLE_KEY },
    });
    let output = '';
    child.stdout.on('data', (chunk) => (output += chunk));
    child.stderr.on('data', (chunk) => (output += chunk));
    child.on('error', reject);
    child.on('close', (code) => resolve({ code, output }));
    child.stdin.end(stdin);
  });
}

test('envia capturas pela linha de comando', async ({ page, browser }, info) => {
  const email = await signUp(page);
  const files = [info.outputPath('frontal.json'), info.outputPath('lateral.json')];
  expect((await posturalab(['capture', '--synthetic', '--view', 'frontal', '--out', files[0]])).code).toBe(0);
  expect((await posturalab(['capture', '--synthetic', '--view', 'lateral_right', '--out', files[1]])).code).toBe(0);
  const upload = (args: string[], account = email, password = PASSWORD) =>
    posturalab(['upload', ...args, '--email', account], `${password}\n`);

  const created = await upload([files[0], '--new', 'P01, pela CLI']);
  expect(created.output).toContain('frontal.json: enviada');
  expect(created.code).toBe(0);
  const id = /Avaliação: (\S+)/.exec(created.output)![1];

  // O comando que o site mostra funciona como está, e a captura repetida não duplica.
  await page.goto(`/app/assessments/${id}`);
  await page.getByText('Enviar direto do terminal').click();
  const shown = await page.locator('.import code').innerText();
  const again = await upload([...files, ...shown.split(' ').slice(3)]);
  expect(again.output).toContain('frontal.json: já estava lá');
  expect(again.output).toContain('lateral.json: enviada');
  expect(again.code).toBe(0);

  await page.reload();
  await expect(page.getByRole('heading', { name: 'P01, pela CLI' })).toBeVisible();
  await expect(page.getByRole('img', { name: /vista frontal/ })).toBeVisible();

  const wrong = await upload([files[0], '--new', 'x'], email, 'senha-errada-1');
  expect(wrong.output).toContain('E-mail ou senha incorretos.');
  expect(wrong.code).toBe(2);

  // Outra conta não consegue enviar para esta avaliação.
  const other = await (await browser.newContext({ baseURL: 'http://localhost:4173' })).newPage();
  const otherEmail = await signUp(other);
  await other.context().close();
  const denied = await upload([files[0], '--assessment', id], otherEmail);
  expect(denied.output).toContain('não é da sua conta');
  expect(denied.code).toBe(1);
});
