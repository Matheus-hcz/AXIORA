import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react';
import { formatShortDate, formatDateTime, formatValue } from '../lib/format';
import { METRIC_STATUS_LABELS } from '../lib/labels';
import type { MetricStatus, Unit } from '../types/assessment';

export interface TrendPoint {
  id: string;
  label: string;
  capturedAt: string;
  value: number | null;
  status: MetricStatus;
  /** Só pontos vizinhos com o mesmo grupo são ligados por linha. */
  group: string;
}

interface Props {
  title: string;
  unit: Unit;
  signed: boolean;
  points: TrendPoint[];
}

const HEIGHT = 300;
const PAD = { top: 24, right: 28, bottom: 52, left: 64 };

function niceTicks(min: number, max: number): number[] {
  const span = Math.max(max - min, 2);
  const raw = span / 4;
  const power = 10 ** Math.floor(Math.log10(raw));
  const step = ([1, 2, 5, 10].find((m) => m * power >= raw) ?? 10) * power;
  const ticks: number[] = [];
  for (let t = Math.floor(min / step) * step; ; t += step) {
    ticks.push(Number(t.toFixed(6)));
    if (t >= max && ticks.length > 1) return ticks;
  }
}

/** Espera pontos em ordem de data. Valores indisponíveis viram lacuna, nunca zero. */
export function TrendChart({ title, unit, signed, points }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(720);
  const [active, setActive] = useState<number | null>(null);

  useEffect(() => {
    if (!box.current) return;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(280, entry.contentRect.width)));
    observer.observe(box.current);
    return () => observer.disconnect();
  }, []);

  const values = points.flatMap((p) => (p.value === null ? [] : [p.value]));
  const ticks = niceTicks(Math.min(...values), Math.max(...values));
  const times = points.map((p) => Date.parse(p.capturedAt));
  const [t0, t1] = [times[0], times[times.length - 1]];
  const plotW = width - PAD.left - PAD.right;
  const plotH = HEIGHT - PAD.top - PAD.bottom;
  const low = ticks[0];
  const high = ticks[ticks.length - 1];
  const x = (i: number) => PAD.left + (t1 === t0 ? plotW / 2 : ((times[i] - t0) / (t1 - t0)) * plotW);
  const y = (value: number) => PAD.top + (1 - (value - low) / (high - low)) * plotH;
  const base = PAD.top + plotH;

  let path = '';
  points.forEach((p, i) => {
    if (p.value === null) return;
    const previous = points[i - 1];
    const joined = previous && previous.value !== null && previous.group === p.group;
    path += `${joined ? 'L' : 'M'}${x(i)},${y(p.value)}`;
  });

  const pick = (event: PointerEvent<SVGSVGElement>) => {
    const at = event.clientX - event.currentTarget.getBoundingClientRect().left;
    let best = 0;
    points.forEach((_, i) => {
      if (Math.abs(x(i) - at) < Math.abs(x(best) - at)) best = i;
    });
    setActive(best);
  };
  const onKey = (event: KeyboardEvent) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!step) return;
    event.preventDefault();
    setActive((i) => Math.min(points.length - 1, Math.max(0, (i ?? (step > 0 ? -1 : points.length)) + step)));
  };

  const current = active === null ? undefined : points[active];
  const last = points.findLastIndex((p) => p.value !== null);

  return (
    <div className="chart" ref={box}>
      <svg
        width={width}
        height={HEIGHT}
        role="application"
        aria-label={`Gráfico: ${title}. Use as setas para percorrer ${points.length} capturas. A tabela abaixo traz os mesmos valores.`}
        tabIndex={0}
        onPointerMove={pick}
        onPointerDown={pick}
        onPointerLeave={() => setActive(null)}
        onBlur={() => setActive(null)}
        onKeyDown={onKey}
      >
        {ticks.map((tick) => (
          <g key={tick}>
            <line x1={PAD.left} x2={width - PAD.right} y1={y(tick)} y2={y(tick)} className={tick === 0 ? 'ch-zero' : 'ch-grid'} />
            <text x={PAD.left - 10} y={y(tick) + 4} textAnchor="end">
              {formatValue(tick, unit)}
            </text>
          </g>
        ))}
        {[0, 1, 2, 3, 4, 5, 6].map((i) => {
          const at = PAD.left + (plotW * i) / 6;
          return <line key={i} x1={at} x2={at} y1={PAD.top} y2={base} className="ch-grid" />;
        })}
        <text x={t1 === t0 ? width / 2 : PAD.left} y={HEIGHT - 12} textAnchor={t1 === t0 ? 'middle' : 'start'}>
          {formatShortDate(points[0].capturedAt)}
        </text>
        {t1 !== t0 && (
          <text x={width - PAD.right} y={HEIGHT - 12} textAnchor="end">
            {formatShortDate(points[points.length - 1].capturedAt)}
          </text>
        )}
        {active !== null && <line x1={x(active)} x2={x(active)} y1={PAD.top} y2={base} className="ch-cross" />}
        <path d={path} className="ch-line" />
        {points.map((p, i) =>
          p.value === null ? (
            <path key={p.id} d={`M${x(i) - 4},${base + 8}l8,8m0,-8l-8,8`} className="ch-gap" />
          ) : (
            <circle key={p.id} cx={x(i)} cy={y(p.value)} r={i === active ? 7 : 5} className={`ch-dot${p.status === 'low_quality' ? ' ch-low' : ''}${i === active ? ' ch-active' : ''}`} />
          ),
        )}
        {last >= 0 && active === null && (
          <text x={x(last)} y={y(points[last].value as number) - 12} textAnchor={t1 === t0 ? 'middle' : 'end'} className="ch-end">
            {formatValue(points[last].value, unit, signed)}
          </text>
        )}
      </svg>
      {current && active !== null && (
        <div
          className="chart-tip"
          role="status"
          style={{
            left: Math.min(Math.max(x(active), 110), width - 110),
            top: current.value === null ? PAD.top + 20 : y(current.value),
          }}
        >
          <strong>{current.value === null ? 'Indisponível' : formatValue(current.value, unit, signed)}</strong>
          <span>{current.label}</span>
          <span>{formatDateTime(current.capturedAt)}</span>
          {current.status === 'low_quality' && <span>{METRIC_STATUS_LABELS.low_quality}</span>}
        </div>
      )}
    </div>
  );
}
