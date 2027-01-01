import type { Unit } from '../types/assessment';

const dateFormat = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: 'short', year: 'numeric' });
const dateTimeFormat = new Intl.DateTimeFormat('pt-BR', {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
});

const shortDateFormat = new Intl.DateTimeFormat('pt-BR');

/** 04/11/2026, para espaços curtos como o eixo do gráfico. */
export const formatShortDate = (iso: string) => shortDateFormat.format(new Date(iso));
export const formatDate = (iso: string) => dateFormat.format(new Date(iso));
export const formatDateTime = (iso: string) => dateTimeFormat.format(new Date(iso));

const UNITS: Record<Unit, string> = { deg: '°', cm: ' cm' };

export function formatValue(value: number | null, unit: Unit, signed = false): string {
  if (value === null) return '—';
  const number = new Intl.NumberFormat('pt-BR', {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
    signDisplay: signed ? 'exceptZero' : 'negative',
  }).format(value);
  return `${number.replace('-', '−')}${UNITS[unit]}`;
}

export const plural = (count: number, one: string, many: string) =>
  `${count.toLocaleString('pt-BR')} ${count === 1 ? one : many}`;
