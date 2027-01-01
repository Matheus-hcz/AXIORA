import { useState, type FormEvent } from 'react';
import { Link, Navigate, useLocation, useSearchParams } from 'react-router';
import { linkError, useAuth } from '../auth/AuthContext';
import { Loading, Notice } from '../components/ui';
import { errorMessage } from '../lib/errors';
import { useTitle } from '../lib/hooks';
import { client, supabase } from '../lib/supabase';

type Mode = 'entrar' | 'cadastro' | 'recuperar';

const COPY: Record<Mode, { title: string; submit: string }> = {
  entrar: { title: 'Entrar', submit: 'Entrar' },
  cadastro: { title: 'Criar conta', submit: 'Criar conta' },
  recuperar: { title: 'Recuperar senha', submit: 'Enviar link' },
};

export const MIN_PASSWORD = 8;

export default function Login() {
  const { session, loading } = useAuth();
  const location = useLocation();
  const [params, setParams] = useSearchParams();
  const raw = params.get('modo');
  const mode: Mode = raw === 'cadastro' || raw === 'recuperar' ? raw : 'entrar';
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [accepted, setAccepted] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(linkError.code ? { ...linkError } : null);
  const [done, setDone] = useState<string | null>(null);
  useTitle(COPY[mode].title);

  if (loading) return <Loading page />;
  if (session) {
    const from = (location.state as { from?: string } | null)?.from;
    return <Navigate to={from ?? '/app'} replace />;
  }

  const change = (next: Mode) => {
    setParams(next === 'entrar' ? {} : { modo: next }, { replace: true, state: location.state });
    linkError.code = null;
    setError(null);
    setDone(null);
    setPassword('');
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const { auth } = client();
      const origin = window.location.origin;
      if (mode === 'entrar') {
        const result = await auth.signInWithPassword({ email, password });
        if (result.error) throw result.error;
      } else if (mode === 'cadastro') {
        const result = await auth.signUp({ email, password, options: { emailRedirectTo: `${origin}/app` } });
        // A mesma resposta para e-mail já cadastrado evita revelar quem tem conta.
        if (result.error && result.error.code !== 'user_already_exists') throw result.error;
        if (!result.data.session) {
          setDone(`Enviamos um link para ${email}. Abra o e-mail e confirme para entrar.`);
        }
      } else {
        const result = await auth.resetPasswordForEmail(email, { redirectTo: `${origin}/login/nova-senha` });
        if (result.error) throw result.error;
        setDone(`Se houver uma conta com ${email}, o link para trocar a senha chega em instantes.`);
      }
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth">
      <div className="auth-card panel">
        <h1>{COPY[mode].title}</h1>
        {!supabase && <Notice>O login ainda não foi ligado neste endereço. A demonstração funciona sem conta.</Notice>}
        {error !== null && <Notice tone="error">{errorMessage(error)}</Notice>}
        {done ? (
          <>
            <Notice tone="ok">{done}</Notice>
            <button type="button" className="btn" onClick={() => change('entrar')}>
              Voltar para entrar
            </button>
          </>
        ) : (
          <form onSubmit={submit}>
            <label>
              E-mail
              <input type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value.trim())} />
            </label>
            {mode !== 'recuperar' && (
              <label>
                Senha
                <input
                  type="password"
                  autoComplete={mode === 'cadastro' ? 'new-password' : 'current-password'}
                  required
                  minLength={mode === 'cadastro' ? MIN_PASSWORD : undefined}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                {mode === 'cadastro' && <small>Pelo menos {MIN_PASSWORD} caracteres, com letras e números.</small>}
              </label>
            )}
            {mode === 'cadastro' && (
              <label className="check">
                <input type="checkbox" required checked={accepted} onChange={(e) => setAccepted(e.target.checked)} />
                <span>
                  Tenho 18 anos ou mais, li a <Link to="/privacidade">página de privacidade</Link> e entendo que
                  isto é um protótipo de pesquisa, sem diagnóstico.
                </span>
              </label>
            )}
            <button type="submit" className="btn btn-primary btn-big" disabled={busy || !supabase}>
              {busy ? 'Aguarde…' : COPY[mode].submit}
            </button>
          </form>
        )}
        {!done && (
          <div className="auth-links">
            {mode === 'entrar' ? (
              <>
                <button type="button" className="link" onClick={() => change('cadastro')}>
                  Criar conta
                </button>
                <button type="button" className="link" onClick={() => change('recuperar')}>
                  Esqueci a senha
                </button>
              </>
            ) : (
              <button type="button" className="link" onClick={() => change('entrar')}>
                Já tenho conta
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
