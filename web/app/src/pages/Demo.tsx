import { useState } from 'react';
import { Link } from 'react-router';
import { CaptureView } from '../components/CaptureView';
import { ComparisonView } from '../components/ComparisonView';
import { Icon } from '../components/Icon';
import { PageHeader } from '../components/ui';
import { DEMO_CAPTURES } from '../demo/data';
import { downloadCsv } from '../lib/export';
import { formatDate } from '../lib/format';
import { VIEW_LABELS } from '../lib/labels';
import { useTitle } from '../lib/hooks';
import type { ViewType } from '../types/assessment';

const SESSIONS = [1, 2, 3];
const VIEWS: ViewType[] = ['frontal', 'lateral_right'];
const pick = (session: number, view: ViewType) =>
  DEMO_CAPTURES.find((c) => c.session === session && c.payload.view_type === view)!.payload;

export default function Demo() {
  useTitle('Demonstração');
  const [view, setView] = useState<ViewType>('frontal');
  const [session, setSession] = useState<number | 'compare'>(3);

  return (
    <div className="container">
      <PageHeader
        title="Demonstração"
        lead="Pessoa fictícia, com pontos inventados e medidas calculadas pelo motor real. Nada aqui é salvo."
        actions={
          <button
            type="button"
            className="btn"
            onClick={() =>
              downloadCsv(
                'axiora-demonstracao',
                DEMO_CAPTURES.map((c) => ({ assessmentLabel: `Sessão ${c.session}`, payload: c.payload })),
              )
            }
          >
            <Icon name="download" size={18} /> Baixar CSV
          </button>
        }
      />
      <div className="toolbar">
        <div className="segmented" role="group" aria-label="Vista">
          {VIEWS.map((v) => (
            <button key={v} type="button" aria-pressed={v === view} onClick={() => setView(v)}>
              {VIEW_LABELS[v]}
            </button>
          ))}
        </div>
        <div className="segmented" role="group" aria-label="Sessão">
          {SESSIONS.map((s) => (
            <button key={s} type="button" aria-pressed={s === session} onClick={() => setSession(s)}>
              Sessão {s}
            </button>
          ))}
          <button type="button" aria-pressed={session === 'compare'} onClick={() => setSession('compare')}>
            Comparar 2 e 3
          </button>
        </div>
      </div>
      {session === 'compare' ? (
        <ComparisonView
          key={view}
          a={{ label: 'Sessão 2', payload: pick(2, view) }}
          b={{ label: 'Sessão 3', payload: pick(3, view) }}
        />
      ) : (
        <CaptureView key={`${view}-${session}`} capture={pick(session, view)} />
      )}
      {session !== 'compare' && (
        <p className="fine">
          Sessão {session}, {formatDate(pick(session, view).captured_at)}. Toque em uma medida para
          ver os pontos usados e o que ela não significa.
        </p>
      )}
      <div className="demo-cta">
        <h2>Quer guardar suas próprias capturas?</h2>
        <Link to="/login?modo=cadastro" className="btn btn-primary">
          Criar conta
        </Link>
      </div>
    </div>
  );
}
