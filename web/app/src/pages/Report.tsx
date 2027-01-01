import { Link, useParams } from 'react-router';
import { Icon } from '../components/Icon';
import { SkeletonViewer } from '../components/SkeletonViewer';
import { LoadError, Loading } from '../components/ui';
import { getAssessment } from '../lib/api';
import { formatDateTime, formatValue, plural } from '../lib/format';
import {
  CALIBRATION_LABELS,
  CAPTURE_STATUS_LABELS,
  METRICS,
  METRIC_STATUS_LABELS,
  VIEW_LABELS,
  metricName,
  reasonLabel,
  signReading,
} from '../lib/labels';
import { useAsync, useTitle } from '../lib/hooks';
import NotFound from './NotFound';

/** Página clara, feita para impressão: o navegador gera o PDF, sem enviar nada a terceiros. */
export default function Report() {
  const { id = '' } = useParams();
  const { data, error, reload } = useAsync(() => getAssessment(id), [id]);
  useTitle(data ? `Relatório ${data.label}` : 'Relatório');

  if (error !== null) return <LoadError error={error} retry={reload} />;
  if (data === undefined) return <Loading page />;
  if (data === null) return <NotFound app />;

  return (
    <div className="report">
      <div className="report-bar">
        <Link to={`/app/assessments/${data.id}`} className="btn">
          Voltar
        </Link>
        <p>Na janela que abrir, escolha “Salvar como PDF”.</p>
        <button type="button" className="btn btn-primary" onClick={() => window.print()}>
          <Icon name="print" size={18} /> Salvar PDF
        </button>
      </div>
      {data.captures.map(({ id: captureId, payload: p }) => (
        <article key={captureId} className="sheet">
          <header>
            <div>
              <h1>{data.label}</h1>
              <p>
                Vista {VIEW_LABELS[p.view_type].toLowerCase()} · {formatDateTime(p.captured_at)}
              </p>
            </div>
            <strong>AXIORA</strong>
          </header>
          <div className="sheet-body">
            <SkeletonViewer capture={p} />
            <table>
              <thead>
                <tr>
                  <th scope="col">Medida</th>
                  <th scope="col" className="num">Valor</th>
                  <th scope="col">Estado</th>
                </tr>
              </thead>
              <tbody>
                {p.metrics.map((m) => (
                  <tr key={`${m.id}-${m.side}`}>
                    <th scope="row">
                      {metricName(m.id, m.side)}
                      <small>{m.value === null ? '' : signReading(m.id, m.value)}</small>
                    </th>
                    <td className="num">{formatValue(m.value, m.unit, METRICS[m.id].positive !== undefined)}</td>
                    <td>
                      {METRIC_STATUS_LABELS[m.status]}
                      {m.reason && <small>{reasonLabel(m.reason)}</small>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p>
            Captura: {CAPTURE_STATUS_LABELS[p.quality.status].toLowerCase()}, {p.quality.frames_valid} de{' '}
            {plural(p.quality.frames_total, 'quadro válido', 'quadros válidos')}. Calibração: {CALIBRATION_LABELS[p.calibration.method].toLowerCase()}.
            Detector: {p.detector.name} {p.detector.model_version}. Protocolo {p.protocol_version}, contrato {p.schema_version}.
            {p.quality.warnings.length > 0 && ` Avisos: ${p.quality.warnings.map(reasonLabel).join('; ')}.`}
          </p>
          <footer>
            Protótipo de pesquisa. Medidas geométricas em uma imagem 2D, com erro ainda em validação.
            Não é diagnóstico e não indica se a postura é normal.
          </footer>
        </article>
      ))}
    </div>
  );
}
