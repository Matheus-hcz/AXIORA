import type { ReactNode } from 'react';

interface Props {
  title: ReactNode;
  /** Informação curta à direita do título. */
  aside?: ReactNode;
  sub?: ReactNode;
  className?: string;
  children: ReactNode;
}

/** Painel do cockpit: faixa de título e conteúdo. */
export function Panel({ title, aside, sub, className = '', children }: Props) {
  return (
    <section className={`panel ${className}`}>
      <header className="panel-head">
        <div>
          <h2>{title}</h2>
          {sub && <p>{sub}</p>}
        </div>
        {aside}
      </header>
      {children}
    </section>
  );
}

export function Kpis({ items }: { items: Array<{ label: string; value: ReactNode; note?: ReactNode }> }) {
  return (
    <dl className="kpis">
      {items.map(({ label, value, note }) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>{value}</dd>
          {note && <dd className="kpi-note">{note}</dd>}
        </div>
      ))}
    </dl>
  );
}
