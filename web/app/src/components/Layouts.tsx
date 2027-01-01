import { useEffect, useRef, useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router';
import { useAuth } from '../auth/AuthContext';
import { supabase } from '../lib/supabase';
import { Icon, type IconName } from './Icon';
import { Logo } from './ui';

const SkipLink = () => (
  <a className="skip-link" href="#conteudo">
    Ir para o conteúdo
  </a>
);

/** Ao trocar de página, volta ao topo e leva o foco ao conteúdo. */
function useRouteFocus() {
  const ref = useRef<HTMLElement>(null);
  const { pathname } = useLocation();
  const first = useRef(true);
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    window.scrollTo(0, 0);
    ref.current?.focus({ preventScroll: true });
  }, [pathname]);
  return ref;
}

export function PublicLayout() {
  const { session } = useAuth();
  const main = useRouteFocus();
  return (
    <>
      <SkipLink />
      <header className="site-header">
        <Logo />
        <nav aria-label="Principal">
          <NavLink to="/demo">Demonstração</NavLink>
          <NavLink to="/privacidade">Privacidade</NavLink>
          <Link to={session ? '/app' : '/login'} className="btn btn-primary">
            {session ? 'Abrir painel' : 'Entrar'}
          </Link>
        </nav>
      </header>
      <main id="conteudo" ref={main} tabIndex={-1}>
        <Outlet />
      </main>
      <footer className="site-footer">
        <Logo />
        <p>Protótipo de pesquisa. Não é dispositivo médico e não faz diagnóstico.</p>
        <nav aria-label="Rodapé">
          <Link to="/demo">Demonstração</Link>
          <Link to="/privacidade">Privacidade</Link>
          <a href="https://github.com/Matheus-hcz/AXIORA">Código no GitHub</a>
        </nav>
      </footer>
    </>
  );
}

const APP_NAV: Array<{ to: string; label: string; icon: IconName; end?: boolean }> = [
  { to: '/app', label: 'Painel', icon: 'grid', end: true },
  { to: '/app/assessments/new', label: 'Nova', icon: 'plus' },
  { to: '/app/compare', label: 'Comparar', icon: 'compare' },
  { to: '/app/history', label: 'Histórico', icon: 'trend' },
  { to: '/app/settings', label: 'Ajustes', icon: 'settings' },
];

export function AppLayout() {
  const { session } = useAuth();
  const main = useRouteFocus();
  const [leaving, setLeaving] = useState(false);
  return (
    <div className="app">
      <SkipLink />
      <header className="topbar">
        <Logo to="/app" />
        <nav aria-label="Painel">
          {APP_NAV.map(({ to, label, icon, end }) => (
            <NavLink key={to} to={to} end={end}>
              <Icon name={icon} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="topbar-user">
          <p title={session?.user.email}>{session?.user.email}</p>
          <button
            type="button"
            className="btn btn-quiet"
            disabled={leaving}
            onClick={async () => {
              setLeaving(true);
              // `local` encerra a sessão deste aparelho mesmo sem internet.
              await supabase?.auth.signOut({ scope: 'local' });
            }}
          >
            <Icon name="logout" size={18} />
            <span>Sair</span>
          </button>
        </div>
      </header>
      <main id="conteudo" ref={main} tabIndex={-1} className="app-main">
        <Outlet />
      </main>
    </div>
  );
}
