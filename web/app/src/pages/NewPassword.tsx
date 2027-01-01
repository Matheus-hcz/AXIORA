import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { useAuth } from '../auth/AuthContext';
import { Loading, Notice } from '../components/ui';
import { errorMessage } from '../lib/errors';
import { useTitle } from '../lib/hooks';
import { client } from '../lib/supabase';
import { MIN_PASSWORD } from './Login';

/** Destino do link de recuperação, que já abre uma sessão temporária. */
export default function NewPassword() {
  useTitle('Nova senha');
  const { session, loading } = useAuth();
  const navigate = useNavigate();
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  if (loading) return <Loading page />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    const result = await client().auth.updateUser({ password });
    if (result.error) {
      setError(result.error);
      setBusy(false);
    } else {
      navigate('/app', { replace: true });
    }
  };

  return (
    <div className="auth">
      <div className="auth-card">
        <h1>Nova senha</h1>
        {!session ? (
          <>
            <Notice tone="error">Esse link expirou ou já foi usado.</Notice>
            <Link to="/login?modo=recuperar" className="btn">
              Pedir um novo link
            </Link>
          </>
        ) : (
          <form onSubmit={submit}>
            {error !== null && <Notice tone="error">{errorMessage(error)}</Notice>}
            <label>
              Nova senha
              <input
                type="password"
                autoComplete="new-password"
                required
                minLength={MIN_PASSWORD}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
              <small>Pelo menos {MIN_PASSWORD} caracteres, com letras e números.</small>
            </label>
            <button type="submit" className="btn btn-primary btn-big" disabled={busy}>
              {busy ? 'Aguarde…' : 'Salvar senha'}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
