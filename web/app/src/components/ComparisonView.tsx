import { compareCaptures } from '../lib/compare';
import { formatDateTime, formatValue } from '../lib/format';
import { METRICS, VIEW_LABELS, metricName, reasonLabel } from '../lib/labels';
import type { AssessmentViewV1 } from '../types/assessment';
import { SkeletonViewer } from './SkeletonViewer';
import { Notice } from './ui';

export interface ComparedCapture {
  label: string;
  payload: AssessmentViewV1;
}

export function ComparisonView({ a, b }: { a: ComparedCapture; b: ComparedCapture }) {
  const result = compareCaptures(a.payload, b.payload);
  const blocked = result.blockReasons.length > 0;

  return (
    <div className="comparison">
      <div className="comparison-figures">
        {([['A', a], ['B', b]] as const).map(([letter, item]) => (
          <section key={letter} aria-label={`Captura ${letter}`}>
            <header>
              <span className="letter">{letter}</span>
              <div>
                <strong>{item.label}</strong>
                <p className="muted">
                  {VIEW_LABELS[item.payload.view_type]} · {formatDateTime(item.payload.captured_at)}
                </p>
              </div>
            </header>
            <SkeletonViewer capture={item.payload} />
          </section>
        ))}
      </div>

      {blocked ? (
        <Notice tone="error">
          <strong>Estas capturas não podem ser comparadas.</strong>
          {result.blockReasons.map((code) => (
            <p key={code}>{reasonLabel(code)}.</p>
          ))}
        </Notice>
      ) : (
        <>
          {result.warnings.map((code) => (
            <Notice key={code}>{reasonLabel(code)}.</Notice>
          ))}
          <div className="table-wrap" tabIndex={0} role="region" aria-label="Diferenças observadas">
            <table>
              <thead>
                <tr>
                  <th scope="col">Medida</th>
                  <th scope="col" className="num">A</th>
                  <th scope="col" className="num">B</th>
                  <th scope="col" className="num">Diferença (B − A)</th>
                </tr>
              </thead>
              <tbody>
                {result.metrics.map((m) => {
                  const signed = METRICS[m.id].positive !== undefined;
                  return (
                    <tr key={`${m.id}-${m.side}`}>
                      <th scope="row">
                        {metricName(m.id, m.side)}
                        {[...m.reasons, ...m.warnings].map((code) => (
                          <small key={code}>{reasonLabel(code)}</small>
                        ))}
                      </th>
                      <td className="num">{formatValue(m.a, m.unit, signed)}</td>
                      <td className="num">{formatValue(m.b, m.unit, signed)}</td>
                      <td className="num delta">{formatValue(m.delta, m.unit, true)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <p className="fine">
            É uma diferença observada entre duas imagens, não uma conclusão sobre saúde. O erro da
            medida ainda está em validação: diferenças de 1° ou 2° podem ser só posicionamento. A conta usa os
            valores completos, antes de arredondar para a tela.
          </p>
        </>
      )}
    </div>
  );
}
