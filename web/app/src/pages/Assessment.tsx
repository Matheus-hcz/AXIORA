import { useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router';
import { CaptureView } from '../components/CaptureView';
import { Command } from '../components/Command';
import { Icon } from '../components/Icon';
import { CaptureDropzone, type ReadResult } from '../components/ImportCaptures';
import { Dialog, LoadError, Loading, Notice, PageHeader } from '../components/ui';
import { addCapture, deleteAssessment, deleteCapture, getAssessment, renameAssessment } from '../lib/api';
import { uploadCommand } from '../lib/commands';
import { errorMessage } from '../lib/errors';
import { capturesToJson, downloadCsv, downloadJson, fileSlug } from '../lib/export';
import { formatDate, plural } from '../lib/format';
import { VIEW_LABELS } from '../lib/labels';
import { useAsync, useTitle } from '../lib/hooks';
import NotFound from './NotFound';

interface Message {
  tone: 'ok' | 'error';
  text: string;
}

export default function Assessment() {
  const { id = '' } = useParams();
  const navigate = useNavigate();
  const failed = (useLocation().state as { failed?: number } | null)?.failed;
  const { data, error, loading, reload } = useAsync(() => getAssessment(id), [id]);
  const [selected, setSelected] = useState<string | null>(null);
  const [dialog, setDialog] = useState<'rename' | 'delete' | 'delete-capture' | null>(null);
  const [name, setName] = useState('');
  const [importing, setImporting] = useState(false);
  const [messages, setMessages] = useState<Message[]>(
    failed
      ? [{ tone: 'error', text: `${plural(failed, 'captura não foi salva', 'capturas não foram salvas')}. Importe de novo abaixo.` }]
      : [],
  );
  useTitle(data?.label ?? 'Avaliação');

  if (error !== null) return <LoadError error={error} retry={reload} />;
  if (data === undefined) return <Loading label="Abrindo avaliação" />;
  if (data === null) return <NotFound app />;

  const current = data.captures.find((c) => c.id === selected) ?? data.captures[0];
  const slug = fileSlug(data.label);

  const importResults = async (results: ReadResult[]) => {
    setImporting(true);
    const next: Message[] = results.flatMap((r) => (r.error ? [{ tone: 'error' as const, text: `${r.file}: ${r.error}` }] : []));
    let added = 0;
    let repeated = 0;
    for (const { file, captures } of results) {
      for (const capture of captures) {
        try {
          if (await addCapture(data.id, capture)) added += 1;
          else repeated += 1;
        } catch (err) {
          next.push({ tone: 'error', text: `${file}: ${errorMessage(err)}` });
        }
      }
    }
    if (repeated > 0) {
      next.unshift({ tone: 'ok', text: `${plural(repeated, 'captura já estava aqui', 'capturas já estavam aqui')}.` });
    }
    if (added > 0) next.unshift({ tone: 'ok', text: `${plural(added, 'captura adicionada', 'capturas adicionadas')}.` });
    setMessages(next);
    setImporting(false);
    if (added > 0) reload();
  };

  return (
    <>
      <PageHeader
        title={data.label}
        lead={`Criada em ${formatDate(data.created_at)} · ${plural(data.captures.length, 'captura', 'capturas')}`}
        actions={
          <>
            {data.captures.length > 0 && (
              <>
                <button
                  type="button"
                  className="btn"
                  onClick={() =>
                    downloadCsv(slug, data.captures.map((c) => ({ assessmentLabel: data.label, payload: c.payload })))
                  }
                >
                  <Icon name="download" size={18} /> CSV
                </button>
                <button
                  type="button"
                  className="btn"
                  onClick={() => downloadJson(slug, capturesToJson(data.label, data.captures.map((c) => c.payload)))}
                >
                  <Icon name="download" size={18} /> JSON
                </button>
                <Link to={`/app/assessments/${data.id}/report`} className="btn">
                  <Icon name="print" size={18} /> Relatório PDF
                </Link>
              </>
            )}
            <button
              type="button"
              className="btn"
              onClick={() => {
                setName(data.label);
                setDialog('rename');
              }}
            >
              <Icon name="edit" size={18} /> Renomear
            </button>
            <button type="button" className="btn" onClick={() => setDialog('delete')}>
              <Icon name="trash" size={18} /> Excluir
            </button>
          </>
        }
      />

      <div aria-live="polite">
        {messages.map((m) => (
          <Notice key={m.text} tone={m.tone}>
            {m.text}
          </Notice>
        ))}
      </div>

      {current && (
        <>
          <div className="toolbar">
            <div className="segmented" role="group" aria-label="Capturas">
              {data.captures.map((c) => {
                const same = data.captures.filter((o) => o.payload.view_type === c.payload.view_type);
                return (
                  <button key={c.id} type="button" aria-pressed={c === current} onClick={() => setSelected(c.id)}>
                    {VIEW_LABELS[c.payload.view_type]}
                    {same.length > 1 && ` ${same.indexOf(c) + 1}`}
                  </button>
                );
              })}
            </div>
            <div className="actions">
              <Link to={`/app/compare?b=${current.id}`} className="btn btn-quiet">
                <Icon name="compare" size={18} /> Comparar
              </Link>
              <button type="button" className="btn btn-quiet" onClick={() => setDialog('delete-capture')}>
                <Icon name="trash" size={18} /> Excluir captura
              </button>
            </div>
          </div>
          <CaptureView key={current.id} capture={current.payload} />
        </>
      )}

      <section className="import">
        <h2>{current ? 'Adicionar capturas' : 'Importe a primeira captura'}</h2>
        <CaptureDropzone disabled={importing || loading} onRead={importResults} />
        {importing && <Loading label="Salvando" />}
        <details>
          <summary>Enviar direto do terminal</summary>
          <p className="fine">
            Troque ARQUIVO pelo nome que a captura mostrou ao terminar. O terminal pede o e-mail e a senha da sua conta.
          </p>
          <Command text={uploadCommand(data.id)} />
        </details>
      </section>

      {dialog === 'rename' && (
        <Dialog
          title="Renomear avaliação"
          confirmLabel="Salvar"
          onClose={() => setDialog(null)}
          onConfirm={async () => {
            await renameAssessment(data.id, name.trim());
            setDialog(null);
            reload();
          }}
        >
          <label>
            Nome
            <input type="text" required maxLength={120} pattern=".*\S.*" value={name} onChange={(e) => setName(e.target.value)} />
          </label>
        </Dialog>
      )}
      {dialog === 'delete' && (
        <Dialog
          title="Excluir avaliação?"
          confirmLabel="Excluir avaliação"
          danger
          onClose={() => setDialog(null)}
          onConfirm={async () => {
            await deleteAssessment(data.id);
            navigate('/app', { replace: true });
          }}
        >
          <p>
            “{data.label}” e {plural(data.captures.length, 'captura', 'capturas')} serão apagadas. Não dá para desfazer.
          </p>
        </Dialog>
      )}
      {dialog === 'delete-capture' && current && (
        <Dialog
          title="Excluir captura?"
          confirmLabel="Excluir captura"
          danger
          onClose={() => setDialog(null)}
          onConfirm={async () => {
            await deleteCapture(current.id);
            setDialog(null);
            setSelected(null);
            reload();
          }}
        >
          <p>A captura {VIEW_LABELS[current.payload.view_type].toLowerCase()} será apagada. Não dá para desfazer.</p>
        </Dialog>
      )}
    </>
  );
}
