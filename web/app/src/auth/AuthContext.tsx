import type { Session } from '@supabase/supabase-js';
import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router';
import { Loading } from '../components/ui';
import { supabase } from '../lib/supabase';

interface AuthState {
  session: Session | null;
  loading: boolean;
}

/**
 * Links de e-mail vencidos voltam com o erro no endereço. É lido aqui, na carga do site,
 * porque o redirecionamento para o login apaga esse trecho.
 */
export const linkError = {
  code: new URLSearchParams(window.location.hash.slice(1)).get('error_code'),
};

const AuthContext = createContext<AuthState>({ session: null, loading: false });

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({ session: null, loading: supabase !== null });

  useEffect(() => {
    if (!supabase) return;
    // O primeiro evento (INITIAL_SESSION) já traz a sessão guardada ou `null`.
    const { data } = supabase.auth.onAuthStateChange((_event, session) =>
      setState({ session, loading: false }),
    );
    return () => data.subscription.unsubscribe();
  }, []);

  const userId = state.session?.user.id;
  const token = state.session?.access_token;
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const value = useMemo(() => state, [state.loading, userId, token]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);

/** Só chame abaixo de `RequireAuth`. */
export function useUser() {
  const { session } = useAuth();
  if (!session) throw new Error('useUser fora de uma área autenticada');
  return session.user;
}

export function RequireAuth({ children }: { children: ReactNode }) {
  const { session, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Loading label="Abrindo sua conta" page />;
  if (!session) {
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  }
  // A chave descarta os dados da tela quando outra conta entra.
  return <div key={session.user.id}>{children}</div>;
}
