import { Link, useSearchParams } from 'react-router';
import { ComparisonView } from '../components/ComparisonView';
import { Empty, LoadError, Loading, Notice, PageHeader } from '../components/ui';
import { CAPTURE_LIMIT, getCapture, listCaptureOptions, type CaptureOption } from '../lib/api';
import { formatDateTime } from '../lib/format';
import { VIEW_LABELS } from '../lib/labels';
import { useAsync, useTitle } from '../lib/hooks';

function Picker({ letter, value, options, onChange }: {
  letter: string;
  value: string;
  options: CaptureOption[];
  onChange: (id: string) => void;
}) {
  return (
    <label>
      Captura {letter}
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">Escolha uma captura</option>
        {options.map((o) => (
          <option key={o.id} value={o.id}>
            {o.assessment.label} · {VIEW_LABELS[o.view_type]} · {formatDateTime(o.captured_at)}
          </option>
        ))}
      </select>
    </label>
  );
}

export default function Compare() {
  useTitle('Comparar');
  const [params, setParams] = useSearchParams();
  const a = params.get('a') ?? '';
  const b = params.get('b') ?? '';
  const options = useAsync(listCaptureOptions, []);
  const pair = useAsync(
    () => (a && b && a !== b ? Promise.all([getCapture(a), getCapture(b)]) : Promise.resolve(null)),
    [a, b],
  );

  const select = (key: 'a' | 'b', id: string) =>
    setParams(
      (old) => {
        const next = new URLSearchParams(old);
        if (id) next.set(key, id);
        else next.delete(key);
        return next;
      },
      { replace: true },
    );

  if (options.error !== null) return <LoadError error={options.error} retry={options.reload} />;
  if (!options.data) return <Loading />;

  // Depois da primeira escolha, a lista mostra só a mesma vista.
  const viewOf = (id: string) => options.data?.find((o) => o.id === id)?.view_type;
  const compatible = (other: string, own: string) => {
    const view = viewOf(other);
    return options.data!.filter((o) => o.id === own || (o.id !== other && (!view || o.view_type === view)));
  };
  const [first, second] = pair.data ?? [];

  return (
    <>
      <PageHeader title="Comparar" lead="Duas capturas da mesma vista, lado a lado. Escolha a mais antiga como A." />
      {options.data.length < 2 ? (
        <Empty title="Faltam capturas">
          <p>São necessárias pelo menos duas capturas para comparar.</p>
          <Link to="/app/assessments/new" className="btn btn-primary">
            Nova avaliação
          </Link>
        </Empty>
      ) : (
        <>
          <div className="pickers">
            <Picker letter="A" value={viewOf(a) ? a : ''} options={compatible(b, a)} onChange={(id) => select('a', id)} />
            <Picker letter="B" value={viewOf(b) ? b : ''} options={compatible(a, b)} onChange={(id) => select('b', id)} />
          </div>
          {options.data.length === CAPTURE_LIMIT && (
            <p className="fine">A lista mostra as {CAPTURE_LIMIT} capturas mais recentes.</p>
          )}
          {pair.error !== null && <LoadError error={pair.error} retry={pair.reload} />}
          {pair.loading && <Loading />}
          {pair.data && !pair.loading && (!first || !second) && (
            <Notice tone="error">Uma das capturas não existe mais. Escolha outra.</Notice>
          )}
          {first && second && !pair.loading && <ComparisonView a={first} b={second} />}
        </>
      )}
    </>
  );
}
