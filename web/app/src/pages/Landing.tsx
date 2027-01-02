import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { Icon } from '../components/Icon';
import { SkeletonViewer } from '../components/SkeletonViewer';
import { DEMO_CAPTURES } from '../demo/data';
import { formatValue } from '../lib/format';
import { METRICS, metricName } from '../lib/labels';
import { useTitle } from '../lib/hooks';
import type { MetricId, ViewType } from '../types/assessment';

const SAMPLE_LATERAL = DEMO_CAPTURES.find((c) => c.session === 3 && c.payload.view_type === 'lateral_right')!.payload;
const SAMPLE_FRONTAL = DEMO_CAPTURES.find((c) => c.session === 3 && c.payload.view_type === 'frontal')!.payload;

const STEPS: Array<[string, string, string, string]> = [
  ['01', 'PC Local', 'Captura', 'A webcam ou uma foto passa pelo analisador local. A imagem fica só na memória e some no fim.'],
  ['02', 'JSON', 'Só os números', 'O resultado traz pontos do corpo e medidas. É só ele que chega à sua conta.'],
  ['03', 'Web', 'Leitura', 'O esqueleto é redesenhado, cada medida mostra sua qualidade e capturas compatíveis são comparadas.'],
];

const METRIC_META: Record<MetricId, { unit: string; view: 'frontal' | 'lateral' }> = {
  shoulder_tilt: { unit: '°', view: 'frontal' },
  shoulder_height_difference: { unit: 'cm', view: 'frontal' },
  hip_line_tilt: { unit: '°', view: 'frontal' },
  hip_height_difference: { unit: 'cm', view: 'frontal' },
  trunk_lateral_tilt: { unit: '°', view: 'frontal' },
  shoulder_ankle_offset: { unit: 'cm', view: 'frontal' },
  knee_projected_angle: { unit: '°', view: 'frontal' },
  head_shoulder_angle: { unit: '°', view: 'lateral' },
  head_shoulder_offset: { unit: 'cm', view: 'lateral' },
  trunk_sagittal_tilt: { unit: '°', view: 'lateral' },
};

const NOT_DOING = [
  'Não diagnostica escoliose, desvios ou risco de lesão.',
  'Não diz se uma postura é normal ou errada.',
  'Não recomenda exercício nem tratamento.',
  'Não substitui avaliação presencial nem exame de imagem.',
];

/** Mostrador radial sutil no fundo do hero, ecoando a coroa da logomarca oficial. */
function GoniometerDial() {
  const ticks = Array.from({ length: 72 }, (_, i) => i * 5);
  return (
    <svg className="hero-dial-bg" viewBox="-500 -500 1000 1000" aria-hidden="true">
      <circle r="430" fill="none" stroke="#2E343E" strokeWidth="1" />
      <circle r="350" fill="none" stroke="#1E2228" strokeWidth="1" strokeDasharray="4 8" />
      <circle r="240" fill="none" stroke="#1E2228" strokeWidth="1" />
      <line x1="-460" y1="0" x2="460" y2="0" stroke="#1E2228" strokeWidth="1" />
      <line x1="0" y1="-460" x2="0" y2="460" stroke="#1E2228" strokeWidth="1" />
      {ticks.map((deg) => {
        const major = deg % 30 === 0;
        const r1 = major ? 396 : 412;
        const r2 = 430;
        return (
          <line
            key={deg}
            x1="0"
            y1={-r1}
            x2="0"
            y2={-r2}
            stroke={major ? '#5D6573' : '#2E343E'}
            strokeWidth={major ? 1.5 : 1}
            transform={`rotate(${deg})`}
          />
        );
      })}
      <path d="M -290 290 A 410 410 0 0 1 290 290" fill="none" stroke="#2E343E" strokeWidth="1" opacity="0.6" />
      <text x="0" y="-448" textAnchor="middle" fill="#5D6573" fontSize="13" fontFamily="JetBrains Mono, monospace">0°</text>
      <text x="454" y="5" textAnchor="start" fill="#5D6573" fontSize="13" fontFamily="JetBrains Mono, monospace">90°</text>
      <text x="0" y="462" textAnchor="middle" fill="#5D6573" fontSize="13" fontFamily="JetBrains Mono, monospace">180°</text>
      <text x="-454" y="5" textAnchor="end" fill="#5D6573" fontSize="13" fontFamily="JetBrains Mono, monospace">270°</text>
    </svg>
  );
}

export default function Landing() {
  useTitle();
  const [heroView, setHeroView] = useState<'lateral_right' | 'frontal'>('lateral_right');
  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(false);
  const [filter, setFilter] = useState<'all' | 'frontal' | 'lateral'>('all');

  const sample = heroView === 'frontal' ? SAMPLE_FRONTAL : SAMPLE_LATERAL;
  const shownMetrics = heroView === 'frontal' ? sample.metrics.slice(0, 4) : sample.metrics;

  useEffect(() => {
    if (paused || window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return;
    const timer = setInterval(() => setIndex((i) => (i + 1) % shownMetrics.length), 3200);
    return () => clearInterval(timer);
  }, [paused, shownMetrics.length]);

  const metric = shownMetrics[index % shownMetrics.length];
  const catalogEntries = Object.entries(METRICS).filter(([id]) => {
    if (filter === 'all') return true;
    return METRIC_META[id as MetricId].view === filter;
  });

  const switchView = (next: ViewType) => {
    setHeroView(next === 'frontal' ? 'frontal' : 'lateral_right');
    setIndex(0);
    setPaused(true);
  };

  return (
    <>
      <section className="hero">
        <GoniometerDial />
        <div className="hero-copy">
          <p className="eyebrow">
            <span className="pivot-dot" aria-hidden="true" />
            static-1.0 · local-first · sem diagnóstico
          </p>
          <h1>
            Sua postura em números.
            <br />
            <em>Sua imagem só com você.</em>
          </h1>
          <p>
            A AXIORA mede ângulos e distâncias do corpo a partir da webcam. A análise roda no seu
            computador, e só as medidas vão para a sua conta.
          </p>
          <div className="actions">
            <Link to="/login?modo=cadastro" className="btn btn-primary btn-big">
              Criar conta
            </Link>
            <Link to="/demo" className="btn btn-big">
              Ver demonstração
            </Link>
          </div>
          <ul className="hero-specs" aria-label="Especificações principais">
            <li>
              <strong>0</strong>
              <span>imagens no servidor</span>
            </li>
            <li>
              <strong>10</strong>
              <span>medidas geométricas</span>
            </li>
            <li>
              <strong>RLS</strong>
              <span>isolamento por conta</span>
            </li>
          </ul>
        </div>

        <div className="instrument-stage">
          <div className="stage-top">
            <span className="stage-title">
              <span className="pivot-dot" aria-hidden="true" />
              Exemplo fictício
            </span>
            <div className="segmented" role="group" aria-label="Vista do exemplo">
              <button type="button" aria-pressed={heroView === 'lateral_right'} onClick={() => switchView('lateral_right')}>
                Lateral
              </button>
              <button type="button" aria-pressed={heroView === 'frontal'} onClick={() => switchView('frontal')}>
                Frontal
              </button>
            </div>
          </div>
          <div className="stage-canvas">
            <SkeletonViewer capture={sample} metric={metric} />
          </div>
          <div className="stage-readout">
            <div className="stage-readout-label">
              <small>Medida em destaque</small>
              <strong>{metricName(metric.id, metric.side)}</strong>
            </div>
            <span className="stage-readout-val">
              {formatValue(metric.value, metric.unit, METRICS[metric.id].positive !== undefined)}
            </span>
          </div>
          <ul className="hero-metrics" aria-label="Medidas do exemplo">
            {shownMetrics.map((m, i) => (
              <li key={`${heroView}-${m.id}-${m.side}`} className={i === index % shownMetrics.length ? 'is-shown' : undefined}>
                <button
                  type="button"
                  aria-pressed={i === index % shownMetrics.length}
                  onClick={() => {
                    setIndex(i);
                    setPaused(true);
                  }}
                >
                  <span>{metricName(m.id, m.side)}</span>
                  <strong>{formatValue(m.value, m.unit, METRICS[m.id].positive !== undefined)}</strong>
                </button>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="block band-paper">
        <header className="block-head">
          <div>
            <span className="section-index">01 · Arquitetura</span>
            <h2>A imagem fica com você</h2>
          </div>
          <p>A câmera só existe no seu computador. O site recebe pontos e medidas, nunca a foto.</p>
        </header>
        <div className="flow-rail" aria-hidden="true">
          <span className="flow-rail-node">Memória RAM</span>
          <span className="flow-rail-node">Payload JSON</span>
          <span className="flow-rail-node">SVG vetorial</span>
        </div>
        <ol className="flow-steps">
          {STEPS.map(([num, where, title, text]) => (
            <li key={title}>
              <div className="flow-top">
                <span className="step-num">{num}</span>
                <p className="tag">{where}</p>
              </div>
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="block">
        <header className="block-head">
          <div>
            <span className="section-index">02 · Catálogo</span>
            <h2>Dez medidas, todas explicadas</h2>
          </div>
          <p>
            Cada valor vem com o estado da medida, o motivo quando ela falha e o que ela não
            significa. Se não deu para medir, o site diz isso em vez de inventar um número.
          </p>
        </header>
        <div className="catalog-filters">
          <div className="segmented" role="group" aria-label="Filtrar medidas por vista">
            <button type="button" aria-pressed={filter === 'all'} onClick={() => setFilter('all')}>
              Todas · 10
            </button>
            <button type="button" aria-pressed={filter === 'frontal'} onClick={() => setFilter('frontal')}>
              Frontal · 7
            </button>
            <button type="button" aria-pressed={filter === 'lateral'} onClick={() => setFilter('lateral')}>
              Lateral · 3
            </button>
          </div>
        </div>
        <ul className="spec">
          {catalogEntries.map(([id, info], i) => {
            const meta = METRIC_META[id as MetricId];
            return (
              <li key={id}>
                <span className="spec-idx">{String(i + 1).padStart(2, '0')}</span>
                <div className="spec-body">
                  <strong>{info.label}</strong>
                  <p>{info.note}</p>
                </div>
                <div className="spec-meta">
                  <span className="spec-unit">{meta.unit}</span>
                  <span className="spec-view">{meta.view === 'frontal' ? 'Frontal' : 'Lateral'}</span>
                </div>
              </li>
            );
          })}
        </ul>
      </section>

      <section className="block band-paper">
        <header className="block-head">
          <div>
            <span className="section-index">03 · Escopo</span>
            <h2>O que ela não faz</h2>
          </div>
          <p>
            É um protótipo de pesquisa, com erro de medida ainda em validação. Use para estudar e
            acompanhar medidas, não para tomar decisões de saúde.
          </p>
        </header>
        <ul className="crosses">
          {NOT_DOING.map((text) => (
            <li key={text}>{text}</li>
          ))}
        </ul>
      </section>

      <section className="closing">
        <div>
          <h2>Nenhuma foto sai do seu computador</h2>
          <p>
            O servidor nem aceita imagem ou vídeo. Seus dados são visíveis só para a sua conta, e você
            pode exportar ou apagar tudo quando quiser.
          </p>
        </div>
        <Link to="/privacidade" className="btn btn-primary btn-big">
          <Icon name="lock" size={18} /> Ler a página de privacidade
        </Link>
      </section>
    </>
  );
}
