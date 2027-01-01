import { useCallback, useEffect, useRef, useState, type DependencyList } from 'react';

export interface AsyncState<T> {
  data: T | undefined;
  error: unknown;
  loading: boolean;
  reload: () => void;
}

/** Carrega dados e ignora respostas que chegam depois de uma mudança de `deps`. */
export function useAsync<T>(load: () => Promise<T>, deps: DependencyList): AsyncState<T> {
  const [state, setState] = useState<Omit<AsyncState<T>, 'reload'>>({
    data: undefined,
    error: null,
    loading: true,
  });
  const [version, setVersion] = useState(0);
  const loader = useRef(load);
  loader.current = load;

  useEffect(() => {
    let active = true;
    setState((s) => ({ ...s, error: null, loading: true }));
    loader.current().then(
      (data) => active && setState({ data, error: null, loading: false }),
      (error: unknown) => active && setState((s) => ({ ...s, error, loading: false })),
    );
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, version]);

  return { ...state, reload: useCallback(() => setVersion((v) => v + 1), []) };
}

export function useTitle(title?: string) {
  useEffect(() => {
    document.title = title ? `${title} · AXIORA` : 'AXIORA PosturaLab · medidas posturais 2D';
  }, [title]);
}
