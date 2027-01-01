import { Component, Suspense, lazy, type ReactNode } from 'react';
import { BrowserRouter, Outlet, Route, Routes } from 'react-router';
import { AuthProvider, RequireAuth } from './auth/AuthContext';
import { AppLayout, PublicLayout } from './components/Layouts';
import { Empty, Loading } from './components/ui';
import Landing from './pages/Landing';
import NotFound from './pages/NotFound';

const Demo = lazy(() => import('./pages/Demo'));
const Login = lazy(() => import('./pages/Login'));
const NewPassword = lazy(() => import('./pages/NewPassword'));
const Privacy = lazy(() => import('./pages/Privacy'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const NewAssessment = lazy(() => import('./pages/NewAssessment'));
const Assessment = lazy(() => import('./pages/Assessment'));
const Report = lazy(() => import('./pages/Report'));
const Compare = lazy(() => import('./pages/Compare'));
const History = lazy(() => import('./pages/History'));
const Settings = lazy(() => import('./pages/Settings'));

class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <main className="container">
        <Empty title="Esta página falhou">
          <p>Recarregue para tentar de novo. Seus dados salvos não foram afetados.</p>
          <button type="button" className="btn btn-primary" onClick={() => window.location.reload()}>
            Recarregar
          </button>
        </Empty>
      </main>
    );
  }
}

const Lazy = () => (
  <Suspense fallback={<Loading page />}>
    <Outlet />
  </Suspense>
);

export function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter>
        <AuthProvider>
          <Routes>
            <Route element={<PublicLayout />}>
              <Route element={<Lazy />}>
                <Route index element={<Landing />} />
                <Route path="demo" element={<Demo />} />
                <Route path="login" element={<Login />} />
                <Route path="login/nova-senha" element={<NewPassword />} />
                <Route path="privacidade" element={<Privacy />} />
                <Route path="*" element={<NotFound />} />
              </Route>
            </Route>
            <Route
              path="app"
              element={
                <RequireAuth>
                  <Outlet />
                </RequireAuth>
              }
            >
              <Route element={<Lazy />}>
                <Route path="assessments/:id/report" element={<Report />} />
              </Route>
              <Route element={<AppLayout />}>
                <Route element={<Lazy />}>
                  <Route index element={<Dashboard />} />
                  <Route path="assessments/new" element={<NewAssessment />} />
                  <Route path="assessments/:id" element={<Assessment />} />
                  <Route path="compare" element={<Compare />} />
                  <Route path="history" element={<History />} />
                  <Route path="settings" element={<Settings />} />
                  <Route path="*" element={<NotFound app />} />
                </Route>
              </Route>
            </Route>
          </Routes>
        </AuthProvider>
      </BrowserRouter>
    </ErrorBoundary>
  );
}
