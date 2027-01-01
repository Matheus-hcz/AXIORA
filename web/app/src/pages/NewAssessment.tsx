import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router';
import { useUser } from '../auth/AuthContext';
import { CaptureDropzone, describeCaptures, type ReadResult } from '../components/ImportCaptures';
import { Notice, PageHeader } from '../components/ui';
import { addCapture, createAssessment } from '../lib/api';
import { errorMessage } from '../lib/errors';
import { plural } from '../lib/format';
import { VIEW_LABELS } from '../lib/labels';
import { useTitle } from '../lib/hooks';
import type { ViewType } from '../types/assessment';

const VIEWS = Object.keys(VIEW_LABELS) as ViewType[];

const command = (view: ViewType) =>
  `posturalab capture --webcam --view ${view} --delay 10 --model models/pose.task --person-model models/person.tflite --out local-output/${view.replace('_', '-')}-1.json`;

export default function NewAssessment() {
  useTitle('Nova avaliação');
  const user = useUser();
  const navigate = useNavigate();
  const [label, setLabel] = useState('');
  const [view, setView] = useState<ViewType>('frontal');
  const [files, setFiles] = useState<ReadResult[]>([]);
  const [copied, setCopied] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  const captures = files.flatMap((f) => f.captures);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const id = await createAssessment(user.id, label.trim());
      let failed = 0;
      for (const capture of captures) {
        try {
          await addCapture(id, capture);
        } catch {
          failed += 1;
        }
      }
      navigate(`/app/assessments/${id}`, { state: failed ? { failed } : null });
    } catch (err) {
      setError(err);
      setBusy(false);
    }
  };

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(command(view));
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Sem permissão da área de transferência, o texto continua selecionável.
    }
  };

  return (
    <>
      <PageHeader title="Nova avaliação" lead="Uma avaliação reúne as capturas de um mesmo momento." />
      <form className="flow" onSubmit={submit}>
        <section>
          <h2>1. Identifique</h2>
          <label>
            Nome da avaliação
            <input
              type="text"
              required
              maxLength={120}
              pattern=".*\S.*"
              title="Escreva um nome"
              placeholder="Ex.: P01, sessão 1"
              value={label}
              onChange={(e) => setLabel(e.target.value)}
            />
            <small>Prefira um código ou apelido ao nome completo.</small>
          </label>
        </section>

        <section>
          <h2>2. Capture no computador</h2>
          <ul className="ticks">
            <li>Câmera parada, na altura do quadril, com o corpo inteiro no quadro.</li>
            <li>Uma pessoa só, com boa luz e roupa justa.</li>
            <li>Fique parado até o fim; a contagem dá tempo de se posicionar.</li>
          </ul>
          <div className="segmented" role="group" aria-label="Vista da captura">
            {VIEWS.map((v) => (
              <button key={v} type="button" aria-pressed={v === view} onClick={() => setView(v)}>
                {VIEW_LABELS[v]}
              </button>
            ))}
          </div>
          <div className="command">
            <code>{command(view)}</code>
            <button type="button" className="btn" onClick={copy}>
              {copied ? 'Copiado' : 'Copiar'}
            </button>
          </div>
          <p className="fine">
            Rode na pasta <code>analyzer-local</code>. A instalação e os modelos estão no{' '}
            <a href="https://github.com/Matheus-hcz/AXIORA#real-capture-webcam-or-image" target="_blank" rel="noreferrer">
              README do projeto
            </a>
            .
          </p>
        </section>

        <section>
          <h2>3. Importe os arquivos</h2>
          <CaptureDropzone disabled={busy} onRead={(results) => setFiles((old) => [...old, ...results])} />
          {files.length > 0 && (
            <ul className="files" aria-live="polite">
              {files.map((f, i) => (
                <li key={`${f.file}-${i}`} className={f.error ? 'file-error' : undefined}>
                  <span>
                    <strong>{f.file}</strong>
                    <small>{f.error ?? describeCaptures(f.captures)}</small>
                  </span>
                  <button
                    type="button"
                    className="link"
                    aria-label={`Remover ${f.file}`}
                    onClick={() => setFiles((old) => old.filter((_, j) => j !== i))}
                  >
                    Remover
                  </button>
                </li>
              ))}
            </ul>
          )}
          <p className="fine">Você também pode criar agora e importar depois.</p>
        </section>

        {error !== null && <Notice tone="error">{errorMessage(error)}</Notice>}
        <button type="submit" className="btn btn-primary btn-big" disabled={busy}>
          {busy
            ? 'Salvando…'
            : captures.length > 0
              ? `Criar com ${plural(captures.length, 'captura', 'capturas')}`
              : 'Criar avaliação'}
        </button>
      </form>
    </>
  );
}
