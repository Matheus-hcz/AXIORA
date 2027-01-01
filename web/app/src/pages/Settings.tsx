import { useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router';
import { useUser } from '../auth/AuthContext';
import { Icon } from '../components/Icon';
import { Dialog, LoadError, Notice, PageHeader } from '../components/ui';
import { deleteAccount, exportAccount, getDisplayName, saveDisplayName } from '../lib/api';
import { errorMessage } from '../lib/errors';
import { downloadCsv, downloadJson } from '../lib/export';
import { useAsync, useTitle } from '../lib/hooks';
import { client } from '../lib/supabase';
import { MIN_PASSWORD } from './Login';

type Result = { tone: 'ok' | 'error'; text: string } | null;

function useAction() {
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Result>(null);
  const run = async (action: () => Promise<string>) => {
    setBusy(true);
    setResult(null);
    try {
      setResult({ tone: 'ok', text: await action() });
    } catch (error) {
      setResult({ tone: 'error', text: errorMessage(error) });
    } finally {
      setBusy(false);
    }
  };
  return { busy, run, notice: result && <Notice tone={result.tone}>{result.text}</Notice> };
}

async function confirmPassword(email: string, password: string) {
  const { error } = await client().auth.signInWithPassword({ email, password });
  if (error) throw error;
}

function ProfileForm({ userId }: { userId: string }) {
  const stored = useAsync(() => getDisplayName(userId), [userId]);
  const [name, setName] = useState('');
  const { busy, run, notice } = useAction();
  useEffect(() => setName(stored.data ?? ''), [stored.data]);

  if (stored.error !== null) return <LoadError error={stored.error} retry={stored.reload} />;
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        void run(async () => {
          await saveDisplayName(userId, name.trim());
          return 'Nome salvo.';
        });
      }}
    >
      <label>
        Nome de exibição
        <input type="text" maxLength={80} autoComplete="nickname" value={name} disabled={stored.loading} onChange={(e) => setName(e.target.value)} />
        <small>Opcional. Um apelido basta.</small>
      </label>
      {notice}
      <button type="submit" className="btn" disabled={busy || stored.loading}>
        Salvar nome
      </button>
    </form>
  );
}

function PasswordForm({ email }: { email: string }) {
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const { busy, run, notice } = useAction();
  const submit = (event: FormEvent) => {
    event.preventDefault();
    void run(async () => {
      await confirmPassword(email, current);
      const { error } = await client().auth.updateUser({ password: next });
      if (error) throw error;
      await client().auth.signOut({ scope: 'others' });
      setCurrent('');
      setNext('');
      return 'Senha trocada. Os outros aparelhos saíram da conta.';
    });
  };
  return (
    <form onSubmit={submit}>
      <input type="email" autoComplete="username" value={email} readOnly hidden />
      <label>
        Senha atual
        <input type="password" autoComplete="current-password" required value={current} onChange={(e) => setCurrent(e.target.value)} />
      </label>
      <label>
        Nova senha
        <input type="password" autoComplete="new-password" required minLength={MIN_PASSWORD} value={next} onChange={(e) => setNext(e.target.value)} />
        <small>Pelo menos {MIN_PASSWORD} caracteres, com letras e números.</small>
      </label>
      {notice}
      <button type="submit" className="btn" disabled={busy}>
        Trocar senha
      </button>
    </form>
  );
}

export default function Settings() {
  useTitle('Ajustes');
  const user = useUser();
  const email = user.email ?? '';
  const data = useAction();
  const [deleting, setDeleting] = useState(false);
  const [password, setPassword] = useState('');

  const exportAs = (format: 'json' | 'csv') =>
    data.run(async () => {
      const account = await exportAccount(user.id);
      if (format === 'json') {
        downloadJson('axiora-meus-dados', JSON.stringify({ email, ...account }, null, 2));
      } else {
        const labels = new Map(account.assessments.map((a) => [a.id, a.label]));
        downloadCsv(
          'axiora-minhas-medidas',
          account.captures.map((payload) => ({ assessmentLabel: labels.get(payload.assessment_id ?? '') ?? '', payload })),
        );
      }
      return 'Arquivo gerado.';
    });

  return (
    <>
      <PageHeader title="Ajustes" lead={email} />
      <div className="settings">
        <section>
          <h2>Perfil</h2>
          <ProfileForm userId={user.id} />
        </section>
        <section>
          <h2>Senha</h2>
          <PasswordForm email={email} />
        </section>
        <section>
          <h2>Seus dados</h2>
          <p>
            Baixe uma cópia de tudo o que a conta guarda. Veja na <Link to="/privacidade">página de privacidade</Link> o
            que é coletado e por quê.
          </p>
          {data.notice}
          <div className="actions">
            <button type="button" className="btn" disabled={data.busy} onClick={() => exportAs('json')}>
              <Icon name="download" size={18} /> Tudo em JSON
            </button>
            <button type="button" className="btn" disabled={data.busy} onClick={() => exportAs('csv')}>
              <Icon name="download" size={18} /> Medidas em CSV
            </button>
          </div>
        </section>
        <section>
          <h2>Excluir conta</h2>
          <p>Apaga o login, o perfil, todas as avaliações e todas as capturas. Não dá para desfazer.</p>
          <button type="button" className="btn btn-danger" onClick={() => setDeleting(true)}>
            Excluir minha conta
          </button>
        </section>
      </div>
      {deleting && (
        <Dialog
          title="Excluir sua conta?"
          confirmLabel="Excluir para sempre"
          danger
          onClose={() => {
            setDeleting(false);
            setPassword('');
          }}
          onConfirm={async () => {
            await confirmPassword(email, password);
            await deleteAccount();
            await client().auth.signOut({ scope: 'local' });
          }}
        >
          <p>Baixe seus dados antes, se quiser guardá-los. Digite sua senha para confirmar.</p>
          <label>
            Senha
            <input type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
          </label>
        </Dialog>
      )}
    </>
  );
}
