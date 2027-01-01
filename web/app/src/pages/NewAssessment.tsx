import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router';
import { useUser } from '../auth/AuthContext';
import { Command } from '../components/Command';
import { CaptureDropzone, describeCaptures, type ReadResult } from '../components/ImportCaptures';
import { Notice, PageHeader } from '../components/ui';
import { addCapture, createAssessment } from '../lib/api';
import { captureCommand } from '../lib/commands';
import { errorMessage } from '../lib/errors';
import { plural } from '../lib/format';
import { VIEW_LABELS } from '../lib/labels';
import { useTitle } from '../lib/hooks';
import type { ViewType } from '../types/assessment';

const VIEWS = Object.keys(VIEW_LABELS) as ViewType[];

/** Mesmos limites do analisador. */
const MIN_REFERENCE_CM = 5;
const MAX_REFERENCE_CM = 300;

export default function NewAssessment() {
  useTitle('Nova avaliação');
  const user = useUser();
  const navigate = useNavigate();
  const [label, setLabel] = useState('');
  const [view, setView] = useState<ViewType>('frontal');
  const [files, setFiles] = useState<ReadResult[]>([]);
  const [calibrate, setCalibrate] = useState(false);
  const [reference, setReference] = useState('100');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  const size = Number(reference);
  const referenceOk = size >= MIN_REFERENCE_CM && size <= MAX_REFERENCE_CM;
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
            <li>A janela mostra a câmera e avisa o que falta no quadro. Depois da contagem, fique parado até o fim.</li>
          </ul>
          <div className="segmented" role="group" aria-label="Vista da captura">
            {VIEWS.map((v) => (
              <button key={v} type="button" aria-pressed={v === view} onClick={() => setView(v)}>
                {VIEW_LABELS[v]}
              </button>
            ))}
          </div>
          <label className="check">
            <input type="checkbox" checked={calibrate} onChange={(e) => setCalibrate(e.target.checked)} />
            <span>Medir também em centímetros</span>
          </label>
          {calibrate && (
            <div className="reference">
              <label>
                Tamanho da referência, em cm
                <input
                  type="number"
                  inputMode="decimal"
                  min={MIN_REFERENCE_CM}
                  max={MAX_REFERENCE_CM}
                  step="0.1"
                  required
                  value={reference}
                  onChange={(e) => setReference(e.target.value)}
                />
              </label>
              <p className="fine">
                Use uma régua ou bastão de pelo menos 40 cm, ao lado da pessoa e à mesma distância da câmera.
                Encostado na parede de trás, o resultado sai errado. No fim da captura, clique nas duas pontas.
              </p>
            </div>
          )}
          <Command text={captureCommand(view, calibrate && referenceOk ? size : null)} />
          <p className="fine">
            Rode na pasta <code>analyzer-local</code>. Na primeira vez, rode antes <code>posturalab models</code> para
            baixar os modelos. A instalação está no{' '}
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
