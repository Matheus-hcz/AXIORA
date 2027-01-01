import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import frontal from '../../../../contracts/fixtures/valid/fixture-frontal-valid.json';
import lateral from '../../../../contracts/fixtures/valid/fixture-lateral-right-valid.json';
import schema from '../../../../contracts/assessment-view.v1.schema.json';
import { DEMO_CAPTURES } from '../demo/data';
import type { AssessmentViewV1 } from '../types/assessment';
import { compareCaptures } from './compare';
import { ContractError, parseCaptureFile } from './contract';
import { capturesToCsv, capturesToJson, csvCell, fileSlug } from './export';
import { formatValue } from './format';
import { METRICS, REASON_LABELS, metricLandmarks, signReading } from './labels';

const A = frontal as unknown as AssessmentViewV1;
const L = lateral as unknown as AssessmentViewV1;
const change = (edit: (copy: AssessmentViewV1) => void, base = A) => {
  const copy = structuredClone(base);
  edit(copy);
  return copy;
};
const invalid = import.meta.glob('../../../../contracts/fixtures/invalid/*.json', {
  eager: true,
  import: 'default',
});

describe('contrato', () => {
  it('aceita as fixtures válidas, a demo e o JSON exportado pelo site', () => {
    for (const item of [A, L, ...DEMO_CAPTURES.map((c) => c.payload)]) {
      expect(parseCaptureFile(JSON.stringify(item))).toEqual([item]);
    }
    expect(parseCaptureFile(capturesToJson('x', [A, L]))).toEqual([A, L]);
  });

  it('recusa todas as fixtures inválidas', () => {
    expect(Object.keys(invalid)).toHaveLength(4);
    for (const item of Object.values(invalid)) {
      expect(() => parseCaptureFile(JSON.stringify(item))).toThrow(ContractError);
    }
  });

  it('recusa texto quebrado, lista vazia, quadros incoerentes e data impossível', () => {
    const bad = [
      '{',
      'null',
      '{"captures":[]}',
      JSON.stringify(change((c) => (c.quality.frames_valid = c.quality.frames_total + 1))),
      JSON.stringify(change((c) => (c.captured_at = '2026-13-45T10:00:00Z'))),
    ];
    for (const text of bad) expect(() => parseCaptureFile(text)).toThrow(ContractError);
  });

  it('tem rótulo e pontos para cada medida, motivo e aviso do contrato', () => {
    expect(Object.keys(METRICS).sort()).toEqual([...schema.$defs.metric.properties.id.enum].sort());
    for (const code of schema.$defs.reason_code.enum) expect(REASON_LABELS[code]).toBeTruthy();
    for (const capture of [A, ...DEMO_CAPTURES.map((c) => c.payload)]) {
      for (const metric of capture.metrics) {
        for (const point of metricLandmarks(metric)) expect(capture.landmarks).toHaveProperty(point);
      }
    }
  });
});

describe('comparação', () => {
  it('calcula B − A na unidade original', () => {
    const b = change((c) => (c.metrics[0].value = 1.18));
    const [first] = compareCaptures(A, b).metrics;
    expect(first).toMatchObject({ id: 'shoulder_tilt', status: 'compared', delta: -1.5 });
  });

  it('bloqueia vistas e protocolos diferentes', () => {
    expect(compareCaptures(A, L)).toMatchObject({ blockReasons: ['VIEW_TYPE_MISMATCH'], metrics: [] });
    const other = change((c) => ((c as { protocol_version: string }).protocol_version = 'static-2.0'));
    expect(compareCaptures(A, other).blockReasons).toEqual(['PROTOCOL_VERSION_MISMATCH']);
  });

  it('não compara cm sem calibração, método de outra versão principal nem medida ausente', () => {
    const b = change((c) => {
      c.calibration = { method: 'none', scale_cm_per_px: null, reference_length_cm: null, reference_length_px: null };
      c.metrics[0].method_version = '2.0.0';
      c.metrics = c.metrics.filter((m) => m.id !== 'hip_line_tilt');
    });
    const byId = new Map(compareCaptures(A, b).metrics.map((m) => [m.id, m]));
    expect(byId.get('shoulder_tilt')).toMatchObject({ delta: null, reasons: ['METHOD_VERSION_MISMATCH'] });
    expect(byId.get('shoulder_height_difference')?.reasons).toEqual(['CALIBRATION_REQUIRED_FOR_CM']);
    expect(byId.get('hip_line_tilt')).toMatchObject({ b: null, reasons: ['METRIC_MISSING_IN_ONE_CAPTURE'] });
  });

  it('mantém indisponível sem diferença, e avisa sobre baixa qualidade', () => {
    const b = change((c) => {
      Object.assign(c.metrics[0], { value: null, status: 'unavailable', reason: 'OUT_OF_FRAME' });
      c.metrics[2].status = 'low_quality';
    });
    const { metrics } = compareCaptures(A, b);
    expect(metrics[0]).toMatchObject({ status: 'unavailable', b: null, delta: null });
    expect(metrics[2].warnings).toEqual(['LOW_QUALITY_INPUT']);
  });
});

describe('exportação', () => {
  it('neutraliza fórmulas sem estragar números negativos', () => {
    expect(csvCell('=HYPERLINK("x")')).toBe(`"'=HYPERLINK(""x"")"`);
    for (const text of ['+1', '-1', '@a', '\t=1', ' =1']) expect(csvCell(text)).toContain(`'${text}`);
    expect(csvCell(-2.5)).toBe('-2.5');
    expect(csvCell(null)).toBe('');
    expect(csvCell('a,b')).toBe('"a,b"');
  });

  it('gera uma linha por medida e deixa vazio o que não foi medido', () => {
    const csv = capturesToCsv([{ assessmentLabel: '=P01', payload: L }]);
    const [header, ...rows] = csv.replace('\uFEFF', '').trim().split('\r\n').map((r) => r.split(','));
    expect(rows).toHaveLength(L.metrics.length);
    const offset = rows.find((r) => r.includes('head_shoulder_offset'))!;
    expect(offset[header.indexOf('value')]).toBe('');
    expect(offset[header.indexOf('reason')]).toBe('UNCALIBRATED');
    expect(offset[0]).toBe("'=P01");
  });

  it('cria nomes de arquivo seguros', () => {
    expect(fileSlug('Sessão 1 / João')).toBe('sessao-1-joao');
    expect(fileSlug('///')).toBe('avaliacao');
  });
});

describe('leitura dos valores', () => {
  it('formata em português e nunca troca vazio por zero', () => {
    expect(formatValue(-2.68, 'deg', true)).toBe('−2,7°');
    expect(formatValue(1.8, 'cm', true)).toBe('+1,8 cm');
    expect(formatValue(-0.01, 'deg', true)).toBe('0,0°');
    expect(formatValue(null, 'cm')).toBe('—');
  });

  it('segue a convenção de sinais do catálogo', () => {
    expect(signReading('shoulder_tilt', 2)).toBe('ombro esquerdo mais alto');
    expect(signReading('trunk_sagittal_tilt', -2)).toBe('para trás');
    expect(signReading('hip_line_tilt', 0.01)).toBe('linha horizontal');
    expect(signReading('knee_projected_angle', 178)).toBeNull();
  });
});

it('o site usa os mesmos tokens do manual da marca', () => {
  const site = readFileSync('src/tokens.css', 'utf8');
  expect(site).toBe(readFileSync('../../brand/tokens/tokens.css', 'utf8'));
});
