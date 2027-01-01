import { readFileSync } from 'node:fs';
import react from '@vitejs/plugin-react';
import { loadEnv } from 'vite';
import { defineConfig } from 'vitest/config';

const root = new URL('../../', import.meta.url);

/** `vite preview` responde com os mesmos cabeçalhos da produção, e libera só o Supabase local. */
function previewHeaders(supabaseUrl = ''): Record<string, string> {
  const vercel = JSON.parse(readFileSync(new URL('vercel.json', root), 'utf8')) as {
    headers: Array<{ headers: Array<{ key: string; value: string }> }>;
  };
  const local = supabaseUrl.startsWith('http://') ? ` ${new URL(supabaseUrl).origin}` : '';
  return Object.fromEntries(
    vercel.headers[0].headers.map(({ key, value }) => [
      key,
      value.replace('https://*.supabase.co', `https://*.supabase.co${local}`),
    ]),
  );
}

export default defineConfig(({ mode }) => ({
  plugins: [react()],
  // O contrato canônico fica na raiz do repositório.
  server: { fs: { allow: ['../..'] } },
  preview: { headers: previewHeaders(loadEnv(mode, process.cwd(), 'VITE_').VITE_SUPABASE_URL) },
  test: {
    environment: 'jsdom',
    include: ['src/**/*.test.{ts,tsx}'],
    setupFiles: ['src/test-setup.ts'],
  },
}));
