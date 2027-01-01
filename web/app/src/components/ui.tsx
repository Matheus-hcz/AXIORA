import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react';
import { Link } from 'react-router';
import { errorMessage } from '../lib/errors';
import { Icon } from './Icon';

/** Símbolo do kit (brand/logo/axiora-mark-dark.svg), sem o fundo e com a cor do texto. */
function Mark() {
  return (
    <svg viewBox="60 32 136 180" width="29" height="38" aria-hidden="true">
      <g stroke="currentColor" strokeWidth="5" strokeLinecap="square">
        <path d="M128 40v14M100 46l7 12M156 46l-7 12M78 64l12 9M178 64l-12 9" />
      </g>
      <path d="M80 198L128 84l48 114" fill="none" stroke="currentColor" strokeWidth="18" strokeLinecap="square" />
      <path d="M99 156h58" stroke="currentColor" strokeWidth="12" />
      <circle cx="128" cy="84" r="20" fill="currentColor" />
      <circle cx="128" cy="84" r="9" fill="var(--axiora-signal)" />
    </svg>
  );
}

export function Brand() {
  return (
    <span className="logo">
      <Mark />
      AXIORA
    </span>
  );
}

export function Logo({ to = '/' }: { to?: string }) {
  return (
    <Link to={to} className="logo" aria-label="AXIORA, início">
      <Mark />
      AXIORA
    </Link>
  );
}

export function Loading({ label = 'Carregando', page = false }: { label?: string; page?: boolean }) {
  return (
    <div className={page ? 'loading loading-page' : 'loading'} role="status">
      <span className="spinner" aria-hidden="true" />
      {label}…
    </div>
  );
}

export function Notice({ tone = 'info', children }: { tone?: 'info' | 'error' | 'ok'; children: ReactNode }) {
  return (
    <div className={`notice notice-${tone}`} role={tone === 'error' ? 'alert' : 'status'}>
      <Icon name={tone === 'ok' ? 'check' : 'alert'} size={18} />
      <div>{children}</div>
    </div>
  );
}

export function LoadError({ error, retry }: { error: unknown; retry: () => void }) {
  return (
    <Notice tone="error">
      {errorMessage(error)}{' '}
      <button type="button" className="link" onClick={retry}>
        Tentar de novo
      </button>
    </Notice>
  );
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="empty">
      <h2>{title}</h2>
      {children}
    </div>
  );
}

export function PageHeader({ title, lead, actions }: { title: string; lead?: ReactNode; actions?: ReactNode }) {
  return (
    <header className="page-header">
      <div>
        <h1>{title}</h1>
        {lead && <p className="lead">{lead}</p>}
      </div>
      {actions && <div className="actions">{actions}</div>}
    </header>
  );
}

interface DialogProps {
  title: string;
  confirmLabel: string;
  danger?: boolean;
  onConfirm: () => Promise<void>;
  onClose: () => void;
  children: ReactNode;
}

/** Diálogo nativo: prende o foco, fecha com Esc e devolve o foco a quem o abriu. */
export function Dialog({ title, confirmLabel, danger, onConfirm, onClose, children }: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await onConfirm();
    } catch (err) {
      setError(err);
      setBusy(false);
    }
  };

  return (
    <dialog
      ref={ref}
      className="dialog"
      aria-labelledby="dialog-title"
      onCancel={(event) => {
        event.preventDefault();
        if (!busy) onClose();
      }}
    >
      <form onSubmit={submit}>
        <h2 id="dialog-title">{title}</h2>
        {children}
        {error !== null && <Notice tone="error">{errorMessage(error)}</Notice>}
        <div className="actions">
          <button type="button" className="btn" onClick={onClose} disabled={busy}>
            Cancelar
          </button>
          <button type="submit" className={danger ? 'btn btn-danger' : 'btn btn-primary'} disabled={busy}>
            {busy ? 'Aguarde…' : confirmLabel}
          </button>
        </div>
      </form>
    </dialog>
  );
}
