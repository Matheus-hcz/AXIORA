import { useState } from 'react';
import { formatDateTime, formatValue, plural } from '../lib/format';
import {
  CALIBRATION_LABELS,
  CAPTURE_STATUS_LABELS,
  METRICS,
  METRIC_STATUS_LABELS,
  SOURCE_LABELS,
  VIEW_LABELS,
  landmarkName,
  metricName,
  reasonLabel,
  signReading,
  sortLandmarks,
} from '../lib/labels';
import type { AssessmentViewV1, Metric } from '../types/assessment';
import { Panel } from './Panel';
import { SkeletonViewer } from './SkeletonViewer';

const metricKey = (m: Metric) => `${m.id}-${m.side}`;
const visibility = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export function CaptureView({ capture }: { capture: AssessmentViewV1 }) {
  const [activeKey, setActiveKey] = useState<string | null>(null);
  // Sem escolha, o desenho mostra a primeira medida com valor.
  const shown =
    capture.metrics.find((m) => metricKey(m) === activeKey) ?? capture.metrics.find((m) => m.value !== null);
  const { quality, calibration, image, detector } = capture;
  const measured = capture.metrics.filter((m) => m.value !== null).length;

  return (
    <div className="capture">
      <Panel
        className="capture-figure"
        title={VIEW_LABELS[capture.view_type]}
        sub={formatDateTime(capture.captured_at)}
        aside={<span className={`chip chip-${quality.status}`}>{CAPTURE_STATUS_LABELS[quality.status]}</span>}
      >
        <SkeletonViewer capture={capture} metric={shown} />
        {shown && (
          <p className="readout">
            <span>{metricName(shown.id, shown.side)}</span>
            <strong>{formatValue(shown.value, shown.unit, METRICS[shown.id].positive !== undefined)}</strong>
          </p>
        )}
      </Panel>

      <Panel
        className="capture-metrics"
        title="Medidas"
        sub="Toque em uma medida para desenhá-la no corpo"
        aside={<span className="count">{measured}/{capture.metrics.length}</span>}
      >
        {quality.warnings.length > 0 && (
          <ul className="warnings">
            {quality.warnings.map((code) => (
              <li key={code}>{reasonLabel(code)}</li>
            ))}
          </ul>
        )}
        <ul className="metrics">
          {capture.metrics.map((m) => {
            const key = metricKey(m);
            const open = key === activeKey;
            const reading = m.value === null ? null : signReading(m.id, m.value);
            return (
              <li key={key} className={`metric metric-${m.status}${m === shown ? ' is-shown' : ''}`}>
                <button
                  type="button"
                  aria-expanded={open}
                  onClick={() => setActiveKey(open ? null : key)}
                >
                  <span className="metric-name">
                    {metricName(m.id, m.side)}
                    <small>{m.value === null ? reasonLabel(m.reason ?? '') : reading}</small>
                  </span>
                  <span className="metric-value">
                    {formatValue(m.value, m.unit, METRICS[m.id].positive !== undefined)}
                    <small>{METRIC_STATUS_LABELS[m.status]}</small>
                  </span>
                </button>
                <div className="metric-note" hidden={!open}>
                  <p>{METRICS[m.id].note}</p>
                  {m.value !== null && m.reason && <p>{reasonLabel(m.reason)}.</p>}
                  {m.temporal_sd !== null && (
                    <p>
                      Oscilação durante a captura: {formatValue(m.temporal_sd, m.unit)}. Não é o erro da medida.
                    </p>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      </Panel>

      <div className="capture-side">
        <Panel title="Visibilidade dos pontos" sub="Confiança do detector, de 0 a 1 (corte em 0,70)">
          <ul className="bars">
            {sortLandmarks(capture.landmarks).map(([name, p]) => (
              <li key={name} className={p.visibility !== null && p.visibility < 0.7 ? 'bar-low' : undefined}>
                <span>{landmarkName(name)}</span>
                <svg viewBox="0 0 100 6" preserveAspectRatio="none" aria-hidden="true">
                  <rect width="100" height="6" />
                  <rect width={(p.visibility ?? 0) * 100} height="6" className="bar-on" />
                  <line x1="70" y1="0" x2="70" y2="6" className="bar-threshold" />
                </svg>
                <strong>{p.visibility === null ? '—' : visibility.format(p.visibility)}</strong>
              </li>
            ))}
          </ul>
        </Panel>
        <Panel title="Dados da captura">
          <dl className="facts">
            <div>
              <dt>Calibração</dt>
              <dd>
                {CALIBRATION_LABELS[calibration.method]}
                {calibration.reference_length_cm !== null && `, ${formatValue(calibration.reference_length_cm, 'cm')}`}
              </dd>
            </div>
            <div>
              <dt>Quadros válidos</dt>
              <dd>
                {quality.frames_valid} de {plural(quality.frames_total, 'quadro', 'quadros')}
              </dd>
            </div>
            <div>
              <dt>Imagem</dt>
              <dd>
                {image.width_px} × {image.height_px} px
              </dd>
            </div>
            <div>
              <dt>Origem</dt>
              <dd>{SOURCE_LABELS[capture.source]}</dd>
            </div>
            <div>
              <dt>Detector</dt>
              <dd>
                {detector.name} {detector.model_version}
              </dd>
            </div>
            <div>
              <dt>Protocolo</dt>
              <dd>{capture.protocol_version}</dd>
            </div>
          </dl>
        </Panel>
      </div>
    </div>
  );
}
