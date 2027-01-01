import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { Icon } from '../components/Icon';
import { SkeletonViewer } from '../components/SkeletonViewer';
import { DEMO_CAPTURES } from '../demo/data';
import { formatValue } from '../lib/format';
import { METRICS, metricName } from '../lib/labels';
import { useTitle } from '../lib/hooks';

const SAMPLE = DEMO_CAPTURES.find((c) => c.session === 3 && c.payload.view_type === 'lateral_right')!.payload;

const STEPS: Array<[string, string, string]> = [
  ['No seu computador', 'Captura', 'A webcam ou uma foto passa pelo analisador local. A imagem fica só na memória e some no fim.'],
  ['Arquivo JSON', 'Só os números', 'O resultado traz pontos do corpo e medidas. É só ele que chega à sua conta.'],
  ['No site', 'Leitura', 'O esqueleto é redesenhado, cada medida mostra sua qualidade e capturas compatíveis são comparadas.'],
];

const NOT_DOING = [
  'Não diagnostica escoliose, desvios ou risco de lesão.',
  'Não diz se uma postura é normal ou errada.',
  'Não recomenda exercício nem tratamento.',
  'Não substitui avaliação presencial nem exame de imagem.',
];

export default function Landing() {
  useTitle();
  const [index, setIndex] = useState(0);
  useEffect(() => {
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return;
    const timer = setInterval(() => setIndex((i) => (i + 1) % SAMPLE.metrics.length), 3200);
    return () => clearInterval(timer);
  }, []);
  const metric = SAMPLE.metrics[index];

  return (
    <>
      <section className="hero">
        <div className="hero-copy">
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
        </div>
        <div className="panel hero-figure">
          <div className="panel-head">
            <div>
              <p className="panel-title">Lateral direita</p>
              <p>Exemplo com pessoa fictícia</p>
            </div>
            <span className="chip">Demonstração</span>
          </div>
          <SkeletonViewer capture={SAMPLE} metric={metric} />
          <ul className="hero-metrics" aria-label="Medidas do exemplo">
            {SAMPLE.metrics.map((m, i) => (
              <li key={m.id} className={i === index ? 'is-shown' : undefined}>
                <span>{metricName(m.id, m.side)}</span>
                <strong>{formatValue(m.value, m.unit, METRICS[m.id].positive !== undefined)}</strong>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="block">
        <header className="block-head">
          <h2>A imagem fica com você</h2>
          <p>A câmera só existe no seu computador. O site recebe pontos e medidas, nunca a foto.</p>
        </header>
        <ol className="flow-steps">
          {STEPS.map(([where, title, text]) => (
            <li key={title}>
              <p className="tag">{where}</p>
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="block">
        <header className="block-head">
          <h2>Dez medidas, todas explicadas</h2>
          <p>
            Cada valor vem com o estado da medida, o motivo quando ela falha e o que ela não
            significa. Se não deu para medir, o site diz isso em vez de inventar um número.
          </p>
        </header>
        <ul className="spec">
          {Object.entries(METRICS).map(([id, info]) => (
            <li key={id}>
              <strong>{info.label}</strong>
              <p>{info.note}</p>
            </li>
          ))}
        </ul>
      </section>

      <section className="block">
        <header className="block-head">
          <h2>O que ela não faz</h2>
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
        <Link to="/privacidade" className="btn">
          <Icon name="lock" size={18} /> Ler a página de privacidade
        </Link>
      </section>
    </>
  );
}
