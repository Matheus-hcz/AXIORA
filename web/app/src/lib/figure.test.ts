import { describe, expect, it } from 'vitest';
import { DEMO_CAPTURES } from '../demo/data';
import { annotate } from './figure';
import { silhouette } from './silhouette';

const payloads = DEMO_CAPTURES.map((c) => c.payload);

describe('desenho da medida', () => {
  it('abre o mesmo ângulo que o analisador mediu', () => {
    let checked = 0;
    for (const capture of payloads) {
      for (const metric of capture.metrics) {
        if (metric.unit !== 'deg' || metric.value === null) continue;
        const arc = annotate(capture, metric)?.arc;
        const drawn = (Math.abs(arc!.to - arc!.from) * 180) / Math.PI;
        expect(drawn, `${capture.view_type} ${metric.id}`).toBeCloseTo(Math.abs(metric.value), 1);
        checked += 1;
      }
    }
    expect(checked).toBeGreaterThan(15);
  });

  it('desenha a distância em cm com o mesmo comprimento medido', () => {
    for (const capture of payloads) {
      const scale = capture.calibration.scale_cm_per_px;
      for (const metric of capture.metrics) {
        if (metric.unit !== 'cm' || metric.value === null || !scale) continue;
        const [[a, b]] = annotate(capture, metric)!.rays;
        expect(Math.hypot(b.x - a.x, b.y - a.y) * scale, metric.id).toBeCloseTo(Math.abs(metric.value), 1);
      }
    }
  });

  it('acompanha o lado para onde a pessoa olha quando a imagem é espelhada', () => {
    const right = payloads.find((p) => p.view_type === 'lateral_right')!;
    const flipped = structuredClone(right);
    flipped.image.mirrored = true;
    for (const p of Object.values(flipped.landmarks)) p.x = 1 - p.x;
    const metric = right.metrics.find((m) => m.id === 'head_shoulder_angle')!;
    const open = (c: typeof right) => {
      const { arc } = annotate(c, metric)!;
      return Math.abs(arc!.to - arc!.from);
    };
    expect(open(flipped)).toBeCloseTo(open(right), 6);
  });

  it('não desenha medida indisponível nem contorno com pontos faltando', () => {
    const capture = structuredClone(payloads[0]);
    expect(annotate(capture, capture.metrics.find((m) => m.value === null)!)).toBeNull();
    delete capture.landmarks.left_knee;
    expect(silhouette(capture)).toBeNull();
  });
});
