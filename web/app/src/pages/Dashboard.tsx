import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { Icon } from '../components/Icon';
import { Empty, LoadError, Loading, PageHeader } from '../components/ui';
import { getTotals, listAssessments, type AssessmentSummary } from '../lib/api';
import { formatDate, plural } from '../lib/format';
import { CAPTURE_STATUS_LABELS, VIEW_LABELS } from '../lib/labels';
import { useAsync, useTitle } from '../lib/hooks';

const PAGE = 20;

function Row({ item }: { item: AssessmentSummary }) {
  return (
    <li>
      <Link to={`/app/assessments/${item.id}`} className="row">
        <span className="row-main">
          <strong>{item.label}</strong>
          <small>{formatDate(item.captures.at(-1)?.captured_at ?? item.created_at)}</small>
        </span>
        <span className="row-chips">
          {item.captures.length === 0 && <span className="chip">Sem capturas</span>}
          {item.captures.slice(0, 4).map((c) => (
            <span key={c.id} className={`chip chip-${c.status}`}>
              {VIEW_LABELS[c.view_type]}
              {c.status !== 'accepted' && `: ${CAPTURE_STATUS_LABELS[c.status].toLowerCase()}`}
            </span>
          ))}
          {item.captures.length > 4 && <span className="chip">+{item.captures.length - 4}</span>}
        </span>
        <Icon name="arrow" size={18} />
      </Link>
    </li>
  );
}

export default function Dashboard() {
  useTitle('Painel');
  const [typed, setTyped] = useState('');
  const [search, setSearch] = useState('');
  const [limit, setLimit] = useState(PAGE);
  const list = useAsync(() => listAssessments(search, limit), [search, limit]);
  const totals = useAsync(getTotals, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      setSearch(typed);
      setLimit(PAGE);
    }, 300);
    return () => clearTimeout(timer);
  }, [typed]);

  const isNew = totals.data?.assessments === 0;

  return (
    <>
      <PageHeader
        title="Painel"
        lead={
          totals.data && !isNew
            ? `${plural(totals.data.assessments, 'avaliação', 'avaliações')} e ${plural(totals.data.captures, 'captura', 'capturas')} na sua conta.`
            : undefined
        }
        actions={
          !isNew && (
            <Link to="/app/assessments/new" className="btn btn-primary">
              <Icon name="plus" size={18} /> Nova avaliação
            </Link>
          )
        }
      />

      {isNew ? (
        <Empty title="Comece pela primeira avaliação">
          <p>
            Capture no seu computador, importe o arquivo JSON e veja o esqueleto e as medidas aqui.
          </p>
          <div className="actions">
            <Link to="/app/assessments/new" className="btn btn-primary">
              Criar avaliação
            </Link>
            <Link to="/demo" className="btn">
              Ver exemplo pronto
            </Link>
          </div>
        </Empty>
      ) : (
        <>
          <label className="search">
            <span className="visually-hidden">Buscar avaliação pelo nome</span>
            <input type="search" placeholder="Buscar pelo nome" value={typed} onChange={(e) => setTyped(e.target.value)} />
          </label>
          {list.error !== null && <LoadError error={list.error} retry={list.reload} />}
          {!list.data && list.loading && <Loading />}
          {list.data && (
            <>
              {list.data.items.length === 0 && search && <p className="muted">Nenhuma avaliação com esse nome.</p>}
              <ul className="rows" aria-busy={list.loading}>
                {list.data.items.map((item) => (
                  <Row key={item.id} item={item} />
                ))}
              </ul>
              {list.data.total > list.data.items.length && (
                <button type="button" className="btn" disabled={list.loading} onClick={() => setLimit((n) => n + PAGE)}>
                  {list.loading ? 'Carregando…' : 'Mostrar mais'}
                </button>
              )}
            </>
          )}
        </>
      )}
    </>
  );
}
