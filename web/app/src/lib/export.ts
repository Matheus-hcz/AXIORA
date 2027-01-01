import type { AssessmentViewV1 } from '../types/assessment';

export interface ExportedCapture {
  assessmentLabel: string;
  payload: AssessmentViewV1;
}

type Cell = string | number | null;

/** Texto que planilhas leriam como fórmula recebe um apóstrofo; números passam intactos. */
export function csvCell(value: Cell): string {
  if (value === null) return '';
  if (typeof value === 'number') return String(value);
  const safe = /^[\s]*[=+\-@\t\r\n]/.test(value) ? `'${value}` : value;
  return /[",\r\n]/.test(safe) ? `"${safe.replaceAll('"', '""')}"` : safe;
}

const COLUMNS = [
  'assessment_label', 'assessment_id', 'client_capture_id', 'captured_at', 'view_type',
  'protocol_version', 'schema_version', 'source', 'detector', 'model_version', 'engine_version',
  'calibration_method', 'capture_status', 'frames_valid', 'frames_total', 'capture_warnings',
  'metric_id', 'side', 'value', 'unit', 'metric_status', 'reason', 'temporal_sd',
  'estimated_error', 'method_version',
];

/** Uma linha por captura, métrica e lado. Valor indisponível fica vazio, nunca zero. */
export function capturesToCsv(captures: ExportedCapture[]): string {
  const rows = captures.flatMap(({ assessmentLabel, payload: p }) =>
    p.metrics.map((m): Cell[] => [
      assessmentLabel, p.assessment_id, p.client_capture_id, p.captured_at, p.view_type,
      p.protocol_version, p.schema_version, p.source, p.detector.name, p.detector.model_version,
      p.detector.engine_version, p.calibration.method, p.quality.status, p.quality.frames_valid,
      p.quality.frames_total, p.quality.warnings.join(' '), m.id, m.side, m.value, m.unit,
      m.status, m.reason, m.temporal_sd, m.estimated_error, m.method_version,
    ]),
  );
  return `\uFEFF${[COLUMNS, ...rows].map((row) => row.map(csvCell).join(',')).join('\r\n')}\r\n`;
}

export function capturesToJson(label: string, captures: AssessmentViewV1[]): string {
  return JSON.stringify({ label, captures }, null, 2);
}

export function fileSlug(text: string): string {
  const slug = text
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 50);
  return slug || 'avaliacao';
}

export function download(filename: string, content: string, type: string): void {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export const downloadCsv = (name: string, captures: ExportedCapture[]) =>
  download(`${name}.csv`, capturesToCsv(captures), 'text/csv;charset=utf-8');
export const downloadJson = (name: string, content: string) =>
  download(`${name}.json`, content, 'application/json');
