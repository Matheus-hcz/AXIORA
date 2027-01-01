import { Validator, type Schema } from '@cfworker/json-schema';
import schema from '../../../../contracts/assessment-view.v1.schema.json';
import type { AssessmentViewV1 } from '../types/assessment';

// Interpreta o schema canônico sem `eval`, que a CSP do site bloqueia.
const validator = new Validator(schema as unknown as Schema, '2020-12', false);

/** Abaixo dos 64 KiB do banco, que mede o texto do jsonb com espaços. */
export const MAX_CAPTURE_BYTES = 56 * 1024;
export const MAX_FILE_BYTES = 10 * 1024 * 1024;

export class ContractError extends Error {}

export function parseCapture(data: unknown): AssessmentViewV1 {
  const result = validator.validate(data);
  if (!result.valid) {
    const detail = result.errors.at(-1);
    const field = detail?.instanceLocation.replace(/^#\/?/, '').replaceAll('/', ' › ');
    throw new ContractError(
      `Não segue o contrato AssessmentView v1${field ? ` (campo ${field})` : ''}.`,
    );
  }
  const capture = data as AssessmentViewV1;
  if (Number.isNaN(Date.parse(capture.captured_at))) {
    throw new ContractError('A data da captura é inválida.');
  }
  if (capture.quality.frames_valid > capture.quality.frames_total) {
    throw new ContractError('Há mais quadros válidos do que quadros capturados.');
  }
  if (new TextEncoder().encode(JSON.stringify(capture)).length > MAX_CAPTURE_BYTES) {
    throw new ContractError('A captura é maior que o limite aceito.');
  }
  return capture;
}

/** Aceita uma captura exportada pelo analisador ou o JSON exportado por este site. */
export function parseCaptureFile(text: string): AssessmentViewV1[] {
  let data: unknown;
  try {
    data = JSON.parse(text);
  } catch {
    throw new ContractError('O arquivo não é um JSON válido.');
  }
  const captures = (data as { captures?: unknown } | null)?.captures;
  if (!Array.isArray(captures)) return [parseCapture(data)];
  if (captures.length === 0) throw new ContractError('O arquivo não tem capturas.');
  return captures.map(parseCapture);
}
