import type { AssessmentViewV1 } from '../types/assessment';
import type { Point } from './figure';

export interface Silhouette {
  /** Contorno fechado, com a cabeça. */
  body: string;
  /** Braços: caminho e espessura. Ficam atrás do tronco de frente e à frente dele de perfil. */
  arms: Array<[string, number]>;
}

const lerp = (a: Point, b: Point, t: number): Point => ({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t });
const f = (n: number) => n.toFixed(1);

/** Curva fechada e suave que passa por todos os pontos (Catmull-Rom). */
function smooth(points: Point[]): string {
  const n = points.length;
  const at = (i: number) => points[(i + n) % n];
  let d = `M${f(points[0].x)},${f(points[0].y)}`;
  for (let i = 0; i < n; i += 1) {
    const [p0, p1, p2, p3] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
    d += `C${f(p1.x + (p2.x - p0.x) / 6)},${f(p1.y + (p2.y - p0.y) / 6)} ${f(p2.x - (p3.x - p1.x) / 6)},${f(p2.y - (p3.y - p1.y) / 6)} ${f(p2.x)},${f(p2.y)}`;
  }
  return `${d}Z`;
}

/**
 * Figura genérica apoiada nos pontos medidos. É só ilustração: as larguras são
 * fixas, em proporção ao tronco, e não descrevem o corpo da pessoa.
 */
export function silhouette(capture: AssessmentViewV1): Silhouette | null {
  const { image, landmarks, view_type: view } = capture;
  const at = (name: string): Point | null => {
    const p = landmarks[name];
    return p && p.x >= 0 && p.x <= 1 && p.y >= 0 && p.y <= 1 ? { x: p.x * image.width_px, y: p.y * image.height_px } : null;
  };
  const chain = (s: string) => ['ear', 'shoulder', 'hip', 'knee', 'ankle'].map((part) => at(`${s}_${part}`));
  const complete = (c: Array<Point | null>): c is Point[] => c.every((p) => p !== null);

  if (view !== 'frontal') {
    const points = chain(view === 'lateral_left' ? 'left' : 'right');
    if (!complete(points)) return null;
    const [e, s, h, k, a] = points;
    const t = Math.hypot(s.x - h.x, s.y - h.y);
    const dir = (view === 'lateral_left' ? -1 : 1) * (image.mirrored ? -1 : 1);
    const o = (p: Point, dx: number, dy = 0): Point => ({ x: p.x + dir * dx * t, y: p.y + dy * t });
    return {
      body: smooth([
        o(e, 0.02, -0.25), o(e, -0.13, -0.19), o(e, -0.185, -0.05), o(e, -0.13, 0.1),
        o(s, -0.06, -0.19), o(s, -0.135, -0.05), o(s, -0.18, 0.14), o(lerp(s, h, 0.4), -0.17),
        o(lerp(s, h, 0.72), -0.12), o(h, -0.165, 0), o(h, -0.185, 0.13), o(lerp(h, k, 0.35), -0.15),
        o(lerp(h, k, 0.75), -0.1), o(k, -0.085, 0.02), o(lerp(k, a, 0.28), -0.125), o(lerp(k, a, 0.65), -0.075),
        o(a, -0.05, -0.05), o(a, -0.085, 0.07), o(a, -0.06, 0.125), o(a, 0.12, 0.125), o(a, 0.29, 0.125),
        o(a, 0.3, 0.085), o(a, 0.15, 0.02), o(a, 0.055, -0.07), o(lerp(k, a, 0.5), 0.05),
        o(k, 0.075, 0.08), o(k, 0.09, -0.03), o(lerp(h, k, 0.5), 0.145), o(h, 0.16, 0.1),
        o(lerp(s, h, 0.75), 0.15), o(lerp(s, h, 0.5), 0.155), o(lerp(s, h, 0.24), 0.2), o(s, 0.13, 0.03),
        o(s, 0.085, -0.13), o(e, 0.045, 0.19), o(e, 0.13, 0.215), o(e, 0.185, 0.195), o(e, 0.19, 0.13),
        o(e, 0.205, 0.085), o(e, 0.2, 0.05), o(e, 0.245, 0.025), o(e, 0.2, -0.045), o(e, 0.19, -0.13), o(e, 0.13, -0.215),
      ]),
      arms: [[`M${[s, o(s, -0.05, 0.56), o(s, 0.08, 1.04)].map((p) => `${f(p.x)},${f(p.y)}`).join('L')}`, 0.13 * t]],
    };
  }

  const [l, r] = [chain('left'), chain('right')];
  if (!complete(l) || !complete(r)) return null;
  const middle = (i: number) => lerp(l[i], r[i], 0.5);
  const [head, neck, pelvis] = [middle(0), middle(1), middle(2)];
  const t = Math.hypot(neck.x - pelvis.x, neck.y - pelvis.y);
  const half = ([, s, h, k, a]: Point[]): Point[] => {
    const out = Math.sign(s.x - neck.x);
    const o = (p: Point, dx: number, dy = 0): Point => ({ x: p.x + out * dx * t, y: p.y + dy * t });
    return [
      o(head, 0.1, -0.215), o(head, 0.155, -0.09), o(head, 0.15, 0.05), o(head, 0.1, 0.17), o(head, 0.085, 0.24),
      o(lerp(neck, s, 0.38), 0, -0.1), o(s, -0.02, -0.07), o(s, 0.07, 0.01), o(s, 0.05, 0.2),
      o(lerp(s, h, 0.68), 0.035), o(h, 0.115, 0), o(h, 0.135, 0.16), o(lerp(h, k, 0.6), 0.095), o(k, 0.07, 0),
      o(lerp(k, a, 0.3), 0.085), o(lerp(k, a, 0.75), 0.05), o(a, 0.045, -0.03), o(a, 0.085, 0.09), o(a, 0.05, 0.13),
      o(a, -0.045, 0.125), o(a, -0.04, -0.03), o(lerp(k, a, 0.3), -0.07), o(k, -0.06, 0), o(lerp(h, k, 0.5), -0.095),
    ];
  };
  const arm = ([, s]: Point[]): [string, number] => {
    const out = Math.sign(s.x - neck.x) * t;
    const points = [
      { x: s.x + 0.01 * out, y: s.y + 0.04 * t },
      { x: s.x + 0.1 * out, y: s.y + 0.56 * t },
      { x: s.x + 0.15 * out, y: s.y + 1.06 * t },
    ];
    return [`M${points.map((p) => `${f(p.x)},${f(p.y)}`).join('L')}`, 0.125 * t];
  };
  return {
    body: smooth([
      { x: head.x, y: head.y - 0.25 * t },
      ...half(l),
      { x: pelvis.x, y: pelvis.y + 0.2 * t },
      ...half(r).reverse(),
    ]),
    arms: [arm(l), arm(r)],
  };
}
