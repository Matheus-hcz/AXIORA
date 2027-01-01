import { useState } from 'react';
import { formatDateTime, formatValue, plural } from '../lib/format';
import {
  CALIBRATION_LABELS,
  CAPTURE_STATUS_LABELS,
  METRICS,
  METRIC_STATUS_LABELS,
  SOURCE_LABELS,
  VIEW_LABELS,
  metricLandmarks,
  metricName,
  reasonLabel,
  signReading,
} from '../lib/labels';
import type { AssessmentViewV1, Metric } from '../types/assessment';
import { SkeletonViewer } from './SkeletonViewer';

const metricKey = (m: Metric) => `${m.id}-${m.side}`;

/** A fonte dos números só tem maiúsculas, então "cm" vai na fonte do texto. */
function ValueText({ metric }: { metric: Metric }) {
  const text = formatValue(metric.value, metric.unit, METRICS[metric.id].positive !== undefined);
  const number = text.replace(/\s?cm$/, '');
  return (
    <span>
      {number}
      {number !== text && <span className="unit"> cm</span>}
    </span>
  );
}

export function CaptureView({ capture }: { capture: AssessmentViewV1 }) {
  const [activeKey, setActiveKey] = useState<string | null>(null);
  const active = capture.metrics.find((m) => metricKey(m) === activeKey);
  const { quality, calibration, image, detector } = capture;

  return (
    <div className="capture">
      <div className="capture-figure">
        <SkeletonViewer capture={capture} highlight={active ? metricLandmarks(active) : undefined} />
      </div>
      <div className="capture-data">
        <div className="capture-head">
          <div>
            <h2>{VIEW_LABELS[capture.view_type]}</h2>
            <p className="muted">{formatDateTime(capture.captured_at)}</p>
          </div>
          <span className={`chip chip-${quality.status}`}>Captura: {CAPTURE_STATUS_LABELS[quality.status]}</span>
        </div>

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
              <li key={key} className={`metric metric-${m.status}`}>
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
                    <ValueText metric={m} />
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

        <dl className="facts">
          <div>
            <dt>Calibração</dt>
            <dd>{CALIBRATION_LABELS[calibration.method]}</dd>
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
      </div>
    </div>
  );
}
