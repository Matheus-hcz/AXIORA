import { useId } from 'react';
import { annotate, arcTicks, sectorPath } from '../lib/figure';
import { formatValue } from '../lib/format';
import { METRICS, VIEW_LABELS, metricLandmarks } from '../lib/labels';
import { silhouette } from '../lib/silhouette';
import type { AssessmentViewV1, LandmarkPoint, Metric, ViewType } from '../types/assessment';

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
const ASPECT = 0.86;
const isLow = (p: LandmarkPoint) => p.visibility !== null && p.visibility < LOW_VISIBILITY;
const inFrame = (p?: LandmarkPoint): p is LandmarkPoint =>
  p !== undefined && p.x >= 0 && p.x <= 1 && p.y >= 0 && p.y <= 1;

interface Props {
  capture: AssessmentViewV1;
  /** Medida desenhada sobre o esqueleto. */
  metric?: Metric;
}

export function SkeletonViewer({ capture, metric }: Props) {
  const grid = useId();
  const { image, landmarks, view_type: view, calibration } = capture;
  const w = image.width_px;
  const h = image.height_px;
  const unit = Math.max(w, h) / 640;
  const active = new Set(metric ? metricLandmarks(metric) : []);
  const points = Object.entries(landmarks).filter(([, p]) => inFrame(p));
  const note = metric && metricLandmarks(metric).every((n) => inFrame(landmarks[n])) ? annotate(capture, metric) : null;
  const body = silhouette(capture);

  // Área lateral extra para a grade e os rótulos; a imagem original fica ao centro.
  const vw = Math.max(w, h * ASPECT);
  const left = (w - vw) / 2;
  const cell = 32 * unit;
  const rows = Array.from({ length: Math.ceil(h / (cell * 4)) - 1 }, (_, i) => (i + 1) * cell * 4);

  // Prumo de referência no centro dos tornozelos visíveis.
  const ankles = points.filter(([name]) => name.endsWith('_ankle'));
  const plumb = ankles.length
    ? (ankles.reduce((sum, [, p]) => sum + p.x, 0) / ankles.length) * w
    : w / 2;
  const ruler = calibration.scale_cm_per_px ? 20 / calibration.scale_cm_per_px : null;
  const right = left + vw - 14 * unit;
  const toLeft = note !== null && note.label.x < note.pivot.x;

  return (
    <figure className="skeleton">
      <svg
        viewBox={`${left} 0 ${vw} ${h}`}
        role="img"
        aria-label={`Esqueleto 2D estimado, vista ${VIEW_LABELS[view].toLowerCase()}, com ${points.length} pontos`}
      >
        <defs>
          <pattern id={grid} width={cell} height={cell} patternUnits="userSpaceOnUse">
            <path d={`M${cell},0H0V${cell}`} className="sk-grid" strokeWidth={unit} />
          </pattern>
        </defs>
        <rect x={left - 2 * vw} width={5 * vw} height={h} fill={`url(#${grid})`} className="sk-bg" />
        {rows.map((y) => (
          <g key={y} className="sk-scale">
            <path d={`M${left},${y}h${10 * unit}`} className="sk-tick" strokeWidth={1.5 * unit} />
            <text x={left + 15 * unit} y={y + 4 * unit} fontSize={11 * unit} className="sk-text">
              {Math.round(y)}
            </text>
          </g>
        ))}
        {body && (
          <g className="sk-body" strokeWidth={1.5 * unit}>
            {view !== 'frontal' && <path d={body.body} className="sk-shape" />}
            {body.arms.map(([d, width]) => (
              <g key={d}>
                <path d={d} strokeWidth={width} className="sk-arm-edge" />
                <path d={d} strokeWidth={width - 3 * unit} className="sk-arm" />
              </g>
            ))}
            {view === 'frontal' && <path d={body.body} className="sk-shape" />}
          </g>
        )}
        <line x1={plumb} y1={h * 0.03} x2={plumb} y2={h * 0.98} className="sk-plumb" strokeWidth={1.2 * unit} strokeDasharray={`${6 * unit} ${6 * unit}`} />
        {note?.arc && <path d={sectorPath(note.pivot, note.arc)} className="sk-sector" strokeWidth={1.4 * unit} />}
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
              strokeWidth={(on ? 3.4 : 2.4) * unit}
              strokeDasharray={low ? `${5 * unit} ${6 * unit}` : undefined}
            />
          );
        })}
        {note && (
          <g className="sk-note" strokeWidth={1.6 * unit}>
            {note.guides.map(([a, b], i) => (
              <line key={`g${i}`} x1={a.x} y1={a.y} x2={b.x} y2={b.y} className="sk-guide" strokeDasharray={`${4 * unit} ${4 * unit}`} />
            ))}
            {note.rays.map(([a, b], i) => (
              <line key={`r${i}`} x1={a.x} y1={a.y} x2={b.x} y2={b.y} />
            ))}
            {note.arc &&
              arcTicks(note.pivot, note.arc, 5 * unit).map(([a, b], i) => (
                <line key={`t${i}`} x1={a.x} y1={a.y} x2={b.x} y2={b.y} />
              ))}
          </g>
        )}
        {points.map(([name, p]) => (
          <circle
            key={name}
            cx={p.x * w}
            cy={p.y * h}
            r={(active.has(name) ? 6.5 : 5) * unit}
            strokeWidth={2 * unit}
            className={`sk-point${isLow(p) ? ' sk-low' : ''}${active.has(name) ? ' sk-active' : ''}`}
          />
        ))}
        {view === 'frontal' &&
          (['left', 'right'] as const).map((s) => {
            const p = landmarks[`${s}_hip`];
            const other = landmarks[`${s === 'left' ? 'right' : 'left'}_hip`];
            if (!inFrame(p) || !inFrame(other)) return null;
            return (
              <text
                key={s}
                x={p.x * w + (p.x > other.x ? 74 : -74) * unit}
                y={p.y * h + 5 * unit}
                fontSize={15 * unit}
                textAnchor="middle"
                className="sk-text"
              >
                {s === 'left' ? 'E' : 'D'}
              </text>
            );
          })}
        {ruler && ruler < vw / 2 && (
          <g className="sk-scale">
            <path d={`M${right - ruler},${h - 20 * unit}v${6 * unit}h${ruler}v${-6 * unit}`} className="sk-tick" strokeWidth={1.5 * unit} fill="none" />
            <text x={right} y={h - 26 * unit} fontSize={11 * unit} textAnchor="end" className="sk-text">
              20 cm
            </text>
          </g>
        )}
        {note && metric && (
          <text
            x={Math.min(Math.max(note.label.x, left + 20 * unit), right)}
            y={note.label.y}
            fontSize={25 * unit}
            strokeWidth={6 * unit}
            textAnchor={toLeft ? 'end' : note.label.x > right - 90 * unit ? 'end' : 'start'}
            className="sk-value"
          >
            {formatValue(metric.value, metric.unit, METRICS[metric.id].positive !== undefined)}
          </text>
        )}
      </svg>
      <figcaption>
        {view === 'frontal' && 'E e D: esquerda e direita da pessoa. '}Contorno do corpo ilustrativo.
      </figcaption>
    </figure>
  );
}
