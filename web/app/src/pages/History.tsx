import { useMemo, useState } from 'react';
import { Link } from 'react-router';
import { TrendChart, type TrendPoint } from '../components/TrendChart';
import { Panel } from '../components/Panel';
import { Empty, LoadError, Loading, PageHeader } from '../components/ui';
import { CAPTURE_LIMIT, listMetricHistory, type MetricHistoryRow } from '../lib/api';
import { majorVersion } from '../lib/compare';
import { formatDateTime, formatValue, plural } from '../lib/format';
import { METRICS, METRIC_STATUS_LABELS, VIEW_LABELS, metricName } from '../lib/labels';
import { useAsync, useTitle } from '../lib/hooks';
import type { Metric, MetricId, Side, ViewType } from '../types/assessment';

interface Series {
  key: string;
  view: ViewType;
  id: MetricId;
  side: Side;
  unit: Metric['unit'];
  points: Array<TrendPoint & { assessmentId: string }>;
}

export function buildSeries(rows: MetricHistoryRow[]): Series[] {
  const series = new Map<string, Series>();
  for (const row of rows) {
    for (const m of row.metrics) {
      const key = `${row.view_type}|${m.id}|${m.side}|${m.unit}`;
      let item = series.get(key);
      if (!item) {
        item = { key, view: row.view_type, id: m.id, side: m.side, unit: m.unit, points: [] };
        series.set(key, item);
      }
      item.points.push({
        id: row.id,
        label: row.assessment.label,
        assessmentId: row.assessment.id,
        capturedAt: row.captured_at,
        value: m.value,
        status: m.status,
        // Linha só entre medidas comparáveis: mesmo método e, em cm, mesma calibração.
        group: `${majorVersion(m.method_version)}${m.unit === 'cm' ? row.calibration.method : ''}`,
      });
    }
  }
  return [...series.values()];
}

export default function History() {
  useTitle('Histórico');
  const { data, error, loading, reload } = useAsync(listMetricHistory, []);
  const [filter, setFilter] = useState('');
  const [view, setView] = useState<ViewType | null>(null);
  const [metric, setMetric] = useState('');

  const rows = useMemo(() => {
    const term = filter.trim().toLocaleLowerCase('pt-BR');
    return (data ?? []).filter((r) => r.assessment.label.toLocaleLowerCase('pt-BR').includes(term));
  }, [data, filter]);
  const series = useMemo(() => buildSeries(rows), [rows]);

  if (error !== null) return <LoadError error={error} retry={reload} />;
  if (!data && loading) return <Loading />;
  if (!data?.length) {
    return (
      <>
        <PageHeader title="Histórico" />
        <Empty title="Ainda não há capturas">
          <p>Importe capturas em uma avaliação para acompanhar cada medida ao longo do tempo.</p>
          <Link to="/app/assessments/new" className="btn btn-primary">
            Nova avaliação
          </Link>
        </Empty>
      </>
    );
  }

  const views = (Object.keys(VIEW_LABELS) as ViewType[]).filter((v) => data.some((r) => r.view_type === v));
  const shownView = view ?? views[0];
  const inView = series.filter((s) => s.view === shownView);
  const current = inView.find((s) => s.key === metric) ?? inView[0];
  const measured = current?.points.some((p) => p.value !== null);
  const signed = current ? METRICS[current.id].positive !== undefined : false;
  const title = current ? metricName(current.id, current.side) : '';

  return (
    <>
      <PageHeader title="Histórico" lead="Uma medida ao longo das suas capturas." />
      <div className="filters">
        <label>
          Avaliações com
          <input type="search" placeholder="Ex.: P01" value={filter} onChange={(e) => setFilter(e.target.value)} />
        </label>
        <label>
          Vista
          <select value={shownView} onChange={(e) => setView(e.target.value as ViewType)}>
            {views.map((v) => (
              <option key={v} value={v}>
                {VIEW_LABELS[v]}
              </option>
            ))}
          </select>
        </label>
        <label>
          Medida
          <select value={current?.key ?? ''} onChange={(e) => setMetric(e.target.value)} disabled={!current}>
            {inView.map((s) => (
              <option key={s.key} value={s.key}>
                {metricName(s.id, s.side)} ({s.unit === 'deg' ? 'graus' : 'cm'})
              </option>
            ))}
          </select>
        </label>
      </div>

      {!current ? (
        <p className="muted">Nenhuma captura desta vista com esse filtro.</p>
      ) : (
        <>
          <Panel title={title} sub={`${VIEW_LABELS[shownView]} · ${plural(current.points.length, 'captura', 'capturas')}`} className="panel-chart">
            {measured ? (
              <TrendChart key={current.key} title={title} unit={current.unit} signed={signed} points={current.points} />
            ) : (
              <p className="muted">Nenhum valor disponível. Medidas em cm precisam de captura calibrada.</p>
            )}
            <p className="fine">
              Ponto vazado: baixa qualidade. ×: indisponível. A linha para quando o método muda. Se sua
              conta tem mais de uma pessoa, filtre pelo código dela.
              {data.length === CAPTURE_LIMIT && ` Mostrando as ${CAPTURE_LIMIT} capturas mais recentes.`}
            </p>
          </Panel>
          <Panel title="Valores">
            <div className="table-wrap" tabIndex={0} role="region" aria-label="Valores do gráfico">
              <table>
                <thead>
                  <tr>
                    <th scope="col">Avaliação</th>
                    <th scope="col">Data</th>
                    <th scope="col" className="num">Valor</th>
                    <th scope="col">Estado</th>
                  </tr>
                </thead>
                <tbody>
                  {current.points.toReversed().map((p) => (
                    <tr key={p.id}>
                      <th scope="row">
                        <Link to={`/app/assessments/${p.assessmentId}`}>{p.label}</Link>
                      </th>
                      <td>{formatDateTime(p.capturedAt)}</td>
                      <td className="num">{formatValue(p.value, current.unit, signed)}</td>
                      <td>{METRIC_STATUS_LABELS[p.status]}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </>
      )}
    </>
  );
}
