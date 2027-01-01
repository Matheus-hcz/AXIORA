import type { AssessmentViewV1, LandmarkPoint, ViewType } from '../types/assessment';
import { VIEW_LABELS } from '../lib/labels';

const side = (s: 'left' | 'right'): Array<[string, string]> => [
  [`${s}_ear`, `${s}_shoulder`],
  [`${s}_shoulder`, `${s}_hip`],
  [`${s}_hip`, `${s}_knee`],
  [`${s}_knee`, `${s}_ankle`],
];

const EDGES: Record<ViewType, Array<[string, string]>> = {
  frontal: [
    ['left_ear', 'right_ear'],
    ['left_shoulder', 'right_shoulder'],
    ['left_hip', 'right_hip'],
    ...side('left').slice(1),
    ...side('right').slice(1),
  ],
  lateral_right: side('right'),
  lateral_left: side('left'),
};

const LOW_VISIBILITY = 0.7;
const isLow = (p: LandmarkPoint) => p.visibility !== null && p.visibility < LOW_VISIBILITY;
const inFrame = (p?: LandmarkPoint): p is LandmarkPoint =>
  p !== undefined && p.x >= 0 && p.x <= 1 && p.y >= 0 && p.y <= 1;

interface Props {
  capture: AssessmentViewV1;
  /** Pontos da medida em foco. */
  highlight?: string[];
}

export function SkeletonViewer({ capture, highlight = [] }: Props) {
  const { image, landmarks, view_type: view } = capture;
  const w = image.width_px;
  const h = image.height_px;
  const unit = Math.max(w, h) / 640;
  const active = new Set(highlight);
  const points = Object.entries(landmarks).filter(([, p]) => inFrame(p));

  // Prumo de referência no centro dos tornozelos visíveis.
  const ankles = points.filter(([name]) => name.endsWith('_ankle'));
  const plumb = ankles.length
    ? (ankles.reduce((sum, [, p]) => sum + p.x, 0) / ankles.length) * w
    : w / 2;

  return (
    <figure className="skeleton">
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-label={`Esqueleto 2D estimado, vista ${VIEW_LABELS[view].toLowerCase()}, com ${points.length} pontos`}
      >
        <rect width={w} height={h} className="sk-bg" />
        <line x1={plumb} y1={h * 0.04} x2={plumb} y2={h * 0.97} className="sk-plumb" strokeWidth={1.2 * unit} strokeDasharray={`${6 * unit} ${6 * unit}`} />
        {EDGES[view].map(([from, to]) => {
          const a = landmarks[from];
          const b = landmarks[to];
          if (!inFrame(a) || !inFrame(b)) return null;
          const low = isLow(a) || isLow(b);
          const on = active.has(from) && active.has(to);
          return (
            <line
              key={`${from}-${to}`}
              x1={a.x * w}
              y1={a.y * h}
              x2={b.x * w}
              y2={b.y * h}
              className={`sk-bone${low ? ' sk-bone-low' : ''}${on ? ' sk-on' : ''}`}
              strokeWidth={(on ? 5 : 3) * unit}
              strokeDasharray={low ? `${5 * unit} ${6 * unit}` : undefined}
            />
          );
        })}
        {points.map(([name, p]) => (
          <circle
            key={name}
            cx={p.x * w}
            cy={p.y * h}
            r={(active.has(name) ? 8.5 : 6) * unit}
            strokeWidth={2 * unit}
            className={`sk-point${isLow(p) ? ' sk-low' : ''}${active.has(name) ? ' sk-active' : ''}`}
          />
        ))}
        {view === 'frontal' &&
          (['left', 'right'] as const).map((s) => {
            const p = landmarks[`${s}_shoulder`];
            const other = landmarks[`${s === 'left' ? 'right' : 'left'}_shoulder`];
            if (!inFrame(p) || !inFrame(other)) return null;
            return (
              <text
                key={s}
                x={p.x * w + (p.x > other.x ? 22 : -22) * unit}
                y={p.y * h + 5 * unit}
                fontSize={15 * unit}
                textAnchor="middle"
                className="sk-text"
              >
                {s === 'left' ? 'E' : 'D'}
              </text>
            );
          })}
      </svg>
      {view === 'frontal' && <figcaption>E e D: esquerda e direita da pessoa.</figcaption>}
    </figure>
  );
}
