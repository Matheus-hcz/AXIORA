import type { AssessmentViewV1, Metric, MetricId, Side, Unit } from '../types/assessment';

/** Porta de `analyzer-local/src/posturalab/metrics/comparator.py` (catálogo §6). */
export interface MetricComparison {
  id: MetricId;
  side: Side;
  unit: Unit;
  status: 'compared' | 'blocked' | 'unavailable';
  a: number | null;
  b: number | null;
  /** B − A, na unidade original. */
  delta: number | null;
  reasons: string[];
  warnings: string[];
}

export interface Comparison {
  blockReasons: string[];
  warnings: string[];
  metrics: MetricComparison[];
}

const key = (m: Metric) => `${m.id}|${m.side}`;
export const majorVersion = (version: string) => version.split('.', 1)[0];

export function compareCaptures(a: AssessmentViewV1, b: AssessmentViewV1): Comparison {
  const blockReasons: string[] = [];
  const warnings: string[] = [];
  if (a.view_type !== b.view_type) blockReasons.push('VIEW_TYPE_MISMATCH');
  if (a.protocol_version !== b.protocol_version) blockReasons.push('PROTOCOL_VERSION_MISMATCH');

  const calibrated = a.calibration.method !== 'none' && b.calibration.method !== 'none';
  if (calibrated && a.calibration.method !== b.calibration.method) {
    warnings.push('CALIBRATION_METHOD_DIFFERS');
  }
  if (a.detector.name !== b.detector.name) warnings.push('DETECTOR_DIFFERS');
  if (blockReasons.length > 0) return { blockReasons, warnings, metrics: [] };

  const mapA = new Map(a.metrics.map((m) => [key(m), m]));
  const mapB = new Map(b.metrics.map((m) => [key(m), m]));
  const metrics = [...new Set([...mapA.keys(), ...mapB.keys()])].map((k): MetricComparison => {
    const ma = mapA.get(k);
    const mb = mapB.get(k);
    const any = (ma ?? mb) as Metric;
    const base = {
      id: any.id,
      side: any.side,
      unit: any.unit,
      a: ma?.value ?? null,
      b: mb?.value ?? null,
      delta: null,
      warnings: [] as string[],
    };
    if (!ma || !mb) {
      return { ...base, status: 'blocked', reasons: ['METRIC_MISSING_IN_ONE_CAPTURE'] };
    }
    const reasons: string[] = [];
    if (ma.unit !== mb.unit) reasons.push('UNIT_MISMATCH');
    if (majorVersion(ma.method_version) !== majorVersion(mb.method_version)) {
      reasons.push('METHOD_VERSION_MISMATCH');
    }
    if (ma.unit === 'cm' && !calibrated) reasons.push('CALIBRATION_REQUIRED_FOR_CM');
    if (reasons.length > 0) return { ...base, status: 'blocked', reasons };
    if (ma.value === null || mb.value === null) {
      return { ...base, status: 'unavailable', reasons: ['METRIC_UNAVAILABLE'] };
    }
    const lowQuality = ma.status === 'low_quality' || mb.status === 'low_quality';
    return {
      ...base,
      status: 'compared',
      delta: Number((mb.value - ma.value).toFixed(4)),
      reasons: [],
      warnings: lowQuality ? ['LOW_QUALITY_INPUT'] : [],
    };
  });
  return { blockReasons, warnings, metrics };
}
