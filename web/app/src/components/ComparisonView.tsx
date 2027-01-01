import { useState } from 'react';
import { compareCaptures } from '../lib/compare';
import { formatDateTime, formatValue } from '../lib/format';
import { METRICS, VIEW_LABELS, metricName, reasonLabel } from '../lib/labels';
import type { AssessmentViewV1 } from '../types/assessment';
import { Panel } from './Panel';
import { SkeletonViewer } from './SkeletonViewer';
import { Notice } from './ui';

export interface ComparedCapture {
  label: string;
  payload: AssessmentViewV1;
}

export function ComparisonView({ a, b }: { a: ComparedCapture; b: ComparedCapture }) {
  const result = compareCaptures(a.payload, b.payload);
  const blocked = result.blockReasons.length > 0;
  const [picked, setPicked] = useState<string | null>(null);
  const comparable = result.metrics.filter((m) => m.delta !== null);
  const current = blocked ? undefined : (comparable.find((m) => `${m.id}-${m.side}` === picked) ?? comparable[0]);
  const shown = (payload: AssessmentViewV1) =>
    current && payload.metrics.find((m) => m.id === current.id && m.side === current.side);

  return (
    <div className="comparison">
      <div className="comparison-figures">
        {([['A', a], ['B', b]] as const).map(([letter, item]) => (
          <Panel
            key={letter}
            title={item.label}
            sub={`${VIEW_LABELS[item.payload.view_type]} · ${formatDateTime(item.payload.captured_at)}`}
            aside={<span className="letter" aria-label={`Captura ${letter}`}>{letter}</span>}
          >
            <SkeletonViewer capture={item.payload} metric={shown(item.payload)} />
          </Panel>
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
          <Panel title="Diferenças observadas" sub="Toque no nome de uma medida para desenhá-la nas duas capturas">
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
                      <tr key={`${m.id}-${m.side}`} className={m === current ? 'is-shown' : undefined}>
                        <th scope="row">
                          {m.delta === null ? (
                            metricName(m.id, m.side)
                          ) : (
                            <button type="button" aria-pressed={m === current} onClick={() => setPicked(`${m.id}-${m.side}`)}>
                              {metricName(m.id, m.side)}
                            </button>
                          )}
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
          </Panel>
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
