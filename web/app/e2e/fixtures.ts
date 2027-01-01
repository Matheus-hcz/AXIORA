import { readFileSync } from 'node:fs';

const captures = JSON.parse(
  readFileSync(new URL('../src/demo/captures.json', import.meta.url), 'utf8'),
) as Array<{ payload: { view_type: string } }>;

const file = (name: string, index: number) => ({
  name,
  mimeType: 'application/json',
  buffer: Buffer.from(JSON.stringify(captures[index].payload)),
});

/** Arquivos sintéticos, iguais aos que o analisador gera. */
export const DEMO_FILES = {
  first: file('frontal-1.json', 0),
  side: file('lateral-right-1.json', 1),
  second: file('frontal-2.json', 2),
};
