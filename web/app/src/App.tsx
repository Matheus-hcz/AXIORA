import { ChangeEvent, useState } from 'react';
import frontalFixture from './fixtures/fixture-frontal-valid.json';
import lateralFixture from './fixtures/fixture-lateral-right-valid.json';
import { SkeletonViewer } from './components/SkeletonViewer';
import {
  CALIBRATION_LABELS,
  METRIC_LABELS,
  STATUS_LABELS,
  VIEW_LABELS,
} from './lib/labels';
import type { AssessmentViewV1 } from './types/assessment';

const FIXTURES: Record<string, AssessmentViewV1> = {
  frontal: frontalFixture as AssessmentViewV1,
  lateral_right: lateralFixture as AssessmentViewV1,
};

export function App() {
  const [selected, setSelected] = useState<'frontal' | 'lateral_right' | 'custom'>('frontal');
  const [customData, setCustomData] = useState<AssessmentViewV1 | null>(null);
  const [error, setError] = useState<string | null>(null);

  const current: AssessmentViewV1 =
    selected === 'custom' && customData ? customData : FIXTURES[selected === 'lateral_right' ? 'lateral_right' : 'frontal'];

  const handleImportJson = async (event: ChangeEvent<HTMLInputElement>) => {
    setError(null);
    const file = event.target.files?.[0];
    if (!file) return;
    try {
      const text = await file.text();
      const parsed = JSON.parse(text) as AssessmentViewV1;
      if (!parsed.schema_version?.startsWith('1.') || !parsed.landmarks || !Array.isArray(parsed.metrics)) {
        throw new Error('JSON incompatível com o contrato AssessmentView v1.');
      }
      setCustomData(parsed);
      setSelected('custom');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Falha ao ler arquivo JSON.');
    }
  };

  return (
    <main className="app-shell">
      <header className="top-bar">
        <div>
          <h1>PosturaLab</h1>
          <p className="subtitle">
            Protótipo de pesquisa local-first · medições geométricas descritivas (não diagnóstico)
          </p>
        </div>
        <div className="controls">
          <button
            type="button"
            className={selected === 'frontal' ? 'btn active' : 'btn'}
            onClick={() => setSelected('frontal')}
          >
            Frontal
          </button>
          <button
            type="button"
            className={selected === 'lateral_right' ? 'btn active' : 'btn'}
            onClick={() => setSelected('lateral_right')}
          >
            Lateral direita
          </button>
          <label className="btn file-btn">
            Abrir JSON v1
            <input type="file" accept="application/json" onChange={handleImportJson} hidden />
          </label>
        </div>
      </header>

      {error && <p className="error-banner">{error}</p>}

      <section className="grid">
        <div className="panel">
          <div className="panel-header">
            <h2>{VIEW_LABELS[current.view_type] ?? current.view_type}</h2>
            <span className="badge">{STATUS_LABELS[current.quality.status] ?? current.quality.status}</span>
          </div>
          <SkeletonViewer assessment={current} />
          <dl className="meta-row">
            <div>
              <dt>Resolução</dt>
              <dd>{current.image.width_px} × {current.image.height_px} px</dd>
            </div>
            <div>
              <dt>Calibração</dt>
              <dd>{CALIBRATION_LABELS[current.calibration.method] ?? current.calibration.method}</dd>
            </div>
            <div>
              <dt>Frames válidos</dt>
              <dd>{current.quality.frames_valid} / {current.quality.frames_total}</dd>
            </div>
            <div>
              <dt>Detector</dt>
              <dd>{current.detector.name} ({current.detector.model_variant})</dd>
            </div>
          </dl>
        </div>

        <div className="panel">
          <div className="panel-header">
            <h2>Métricas geométricas</h2>
            <span className="muted">v{current.schema_version}</span>
          </div>
          <table className="metrics-table">
            <thead>
              <tr>
                <th>Métrica</th>
                <th>Lado</th>
                <th>Valor</th>
                <th>Estado</th>
              </tr>
            </thead>
            <tbody>
              {current.metrics.map((m) => (
                <tr key={`${m.id}-${m.side}`}>
                  <td>{METRIC_LABELS[m.id] ?? m.label ?? m.id}</td>
                  <td className="muted">{m.side}</td>
                  <td className="mono">
                    {m.value === null ? '—' : `${m.value.toFixed(2)} ${m.unit}`}
                  </td>
                  <td>
                    <span className="status-chip">{STATUS_LABELS[m.status] ?? m.status}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {current.quality.warnings.length > 0 && (
            <p className="warnings">
              Avisos: {current.quality.warnings.join(', ')}
            </p>
          )}
        </div>
      </section>
    </main>
  );
}
