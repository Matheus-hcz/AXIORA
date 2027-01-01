import type { AssessmentViewV1, Metric } from '../types/assessment';

export interface Point {
  x: number;
  y: number;
}

/** Desenho da medida sobre o esqueleto, em pixels da imagem. */
export interface Annotation {
  /** Vértice do ângulo ou ponto de referência da distância. */
  pivot: Point;
  /** Braços medidos. */
  rays: Array<[Point, Point]>;
  /** Eixos de referência: horizontal ou vertical. */
  guides: Array<[Point, Point]>;
  /** Abertura entre o eixo de referência e o braço, para medidas em graus. */
  arc?: { radius: number; from: number; to: number };
  label: Point;
}

const mid = (a: Point, b: Point): Point => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 });
const angle = (from: Point, to: Point) => Math.atan2(to.y - from.y, to.x - from.x);
const distance = (a: Point, b: Point) => Math.hypot(b.x - a.x, b.y - a.y);
const polar = (c: Point, r: number, a: number): Point => ({ x: c.x + r * Math.cos(a), y: c.y + r * Math.sin(a) });

/** Diferença entre dois ângulos pelo caminho mais curto, em (−π, π]. */
export const sweep = (from: number, to: number) => {
  const turn = 2 * Math.PI;
  const d = (((to - from) % turn) + turn) % turn;
  return d > Math.PI ? d - turn : d;
};

/** Sentido da imagem para onde a pessoa de perfil olha: 1 é direita. */
const facing = (c: AssessmentViewV1) => (c.view_type === 'lateral_right' ? 1 : -1) * (c.image.mirrored ? -1 : 1);

/**
 * Traduz uma medida em linhas e arco. Só ilustra: o número exibido vem sempre
 * do arquivo do analisador e nunca é recalculado aqui.
 */
export function annotate(capture: AssessmentViewV1, metric: Metric): Annotation | null {
  if (metric.value === null) return null;
  const { width_px: w, height_px: h } = capture.image;
  const at = (name: string): Point | null => {
    const p = capture.landmarks[name];
    return p ? { x: p.x * w, y: p.y * h } : null;
  };
  const pair = (part: string): [Point, Point] | null => {
    const a = at(`left_${part}`);
    const b = at(`right_${part}`);
    return a && b ? (a.x < b.x ? [a, b] : [b, a]) : null;
  };
  const near = (part: string) => at(`${metric.side}_${part}`);
  const u = Math.max(w, h) / 640;
  const opening = (pivot: Point, reference: number, arm: Point, radius: number): Annotation['arc'] => {
    const from = reference;
    return { radius, from, to: from + sweep(from, angle(pivot, arm)) };
  };
  const vertical = (pivot: Point, arm: Point): Annotation => {
    const r = distance(pivot, arm);
    const tip = polar(pivot, r * 1.22, angle(pivot, arm));
    return {
      pivot,
      rays: [[pivot, tip]],
      guides: [[pivot, { x: pivot.x, y: pivot.y - r * 1.22 }]],
      arc: opening(pivot, -Math.PI / 2, arm, r * 0.92),
      label: { x: pivot.x + 30 * u, y: pivot.y - r * 0.5 },
    };
  };
  const tilt = (part: string): Annotation | null => {
    const ends = pair(part);
    if (!ends) return null;
    const [pivot, arm] = ends;
    const r = distance(pivot, arm);
    return {
      pivot,
      rays: [[pivot, polar(pivot, r * 1.2, angle(pivot, arm))]],
      guides: [[pivot, { x: pivot.x + r * 1.2, y: pivot.y }]],
      arc: opening(pivot, 0, arm, r * 1.12),
      label: { x: arm.x + 52 * u, y: arm.y - 14 * u },
    };
  };
  const heights = (part: string): Annotation | null => {
    const ends = pair(part);
    if (!ends) return null;
    const [a, b] = ends;
    const end = b.x + 40 * u;
    return {
      pivot: a,
      rays: [[{ x: end, y: a.y }, { x: end, y: b.y }]],
      guides: [[a, { x: end + 8 * u, y: a.y }], [b, { x: end + 8 * u, y: b.y }]],
      label: { x: end + 14 * u, y: mid(a, b).y - 12 * u },
    };
  };
  /** Distância horizontal de `point` até a vertical que passa em `base`. */
  const across = (base: Point, point: Point): Annotation => ({
    pivot: base,
    rays: [[{ x: base.x, y: point.y }, point]],
    guides: [[base, { x: base.x, y: point.y - 24 * u }]],
    label: { x: Math.max(base.x, point.x) + 30 * u, y: point.y },
  });

  switch (metric.id) {
    case 'shoulder_tilt':
      return tilt('shoulder');
    case 'hip_line_tilt':
      return tilt('hip');
    case 'shoulder_height_difference':
      return heights('shoulder');
    case 'hip_height_difference':
      return heights('hip');
    case 'trunk_lateral_tilt': {
      const [s, q] = [pair('shoulder'), pair('hip')];
      return s && q ? vertical(mid(...q), mid(...s)) : null;
    }
    case 'shoulder_ankle_offset': {
      const [s, a] = [pair('shoulder'), pair('ankle')];
      return s && a ? across(mid(...a), mid(...s)) : null;
    }
    case 'knee_projected_angle': {
      const [q, k, a] = [near('hip'), near('knee'), near('ankle')];
      if (!q || !k || !a) return null;
      return {
        pivot: k,
        rays: [[k, q], [k, a]],
        guides: [],
        arc: opening(k, angle(k, q), a, 44 * u),
        label: { x: k.x + 56 * u, y: k.y },
      };
    }
    case 'head_shoulder_angle': {
      const [s, e] = [near('shoulder'), near('ear')];
      if (!s || !e) return null;
      const dir = facing(capture);
      const r = distance(s, e) * 1.5;
      return {
        pivot: s,
        rays: [[s, polar(s, r, angle(s, e))]],
        guides: [[s, { x: s.x + dir * r, y: s.y }]],
        arc: opening(s, dir > 0 ? 0 : Math.PI, e, r * 0.8),
        label: { x: s.x + dir * r * 0.86, y: s.y - r * 0.52 },
      };
    }
    case 'head_shoulder_offset': {
      const [s, e] = [near('shoulder'), near('ear')];
      return s && e ? across(s, e) : null;
    }
    case 'trunk_sagittal_tilt': {
      const [s, q] = [near('shoulder'), near('hip')];
      return s && q ? vertical(q, s) : null;
    }
  }
}

/** Setor preenchido do arco. */
export function sectorPath(pivot: Point, arc: NonNullable<Annotation['arc']>): string {
  const a = polar(pivot, arc.radius, arc.from);
  const b = polar(pivot, arc.radius, arc.to);
  const f = (n: number) => n.toFixed(1);
  return `M${f(pivot.x)},${f(pivot.y)}L${f(a.x)},${f(a.y)}A${f(arc.radius)},${f(arc.radius)} 0 0 ${arc.to > arc.from ? 1 : 0} ${f(b.x)},${f(b.y)}Z`;
}

/** Marcas do goniômetro a cada 10°, na borda externa do arco. */
export function arcTicks(pivot: Point, arc: NonNullable<Annotation['arc']>, length: number): Array<[Point, Point]> {
  const step = Math.PI / 18;
  const count = Math.floor(Math.abs(arc.to - arc.from) / step);
  const dir = Math.sign(arc.to - arc.from);
  return Array.from({ length: count + 1 }, (_, i) => {
    const a = arc.from + dir * i * step;
    return [polar(pivot, arc.radius, a), polar(pivot, arc.radius + length, a)];
  });
}
