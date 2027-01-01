import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { Icon } from '../components/Icon';
import { SkeletonViewer } from '../components/SkeletonViewer';
import { DEMO_CAPTURES } from '../demo/data';
import { formatValue } from '../lib/format';
import { METRICS, metricLandmarks, metricName } from '../lib/labels';
import { useTitle } from '../lib/hooks';

const SAMPLE = DEMO_CAPTURES[2].payload;
const SHOWN = SAMPLE.metrics.filter((m) =>
  ['shoulder_tilt', 'trunk_lateral_tilt', 'knee_projected_angle'].includes(m.id),
);

const STEPS = [
  ['Capture no seu computador', 'A webcam ou uma foto passa pelo analisador local. A imagem fica só na memória e some no fim.'],
  ['Envie só os números', 'O resultado é um arquivo JSON com pontos do corpo e medidas. É só ele que chega à sua conta.'],
  ['Veja, compare e exporte', 'O site redesenha o esqueleto, mostra a qualidade de cada medida e compara capturas compatíveis.'],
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
    const timer = setInterval(() => setIndex((i) => (i + 1) % SHOWN.length), 3200);
    return () => clearInterval(timer);
  }, []);
  const metric = SHOWN[index];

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
            O PosturaLab mede ângulos e distâncias do corpo a partir da webcam. A análise roda no seu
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
        <div className="hero-figure">
          <SkeletonViewer capture={SAMPLE} highlight={metricLandmarks(metric)} />
          <div className="hero-readout" aria-hidden="true">
            <strong>{formatValue(metric.value, metric.unit, METRICS[metric.id].positive !== undefined)}</strong>
            <span>{metricName(metric.id, metric.side)}</span>
          </div>
        </div>
      </section>

      <section className="band">
        <h2>Como funciona</h2>
        <ol className="steps">
          {STEPS.map(([title, text]) => (
            <li key={title}>
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="split">
        <div>
          <h2>Dez medidas, todas explicadas</h2>
          <p>
            Cada valor vem com o estado da medida, o motivo quando ela falha e o que ela não
            significa. Se não deu para medir, o site diz isso em vez de inventar um número.
          </p>
        </div>
        <ul className="ticks">
          {Object.entries(METRICS).map(([id, info]) => (
            <li key={id}>{info.label}</li>
          ))}
        </ul>
      </section>

      <section className="split split-alt">
        <div>
          <h2>O que ele não faz</h2>
          <p>
            É um protótipo de pesquisa, com erro de medida ainda em validação. Use para estudar e
            acompanhar medidas, não para tomar decisões de saúde.
          </p>
        </div>
        <ul className="crosses">
          {NOT_DOING.map((text) => (
            <li key={text}>{text}</li>
          ))}
        </ul>
      </section>

      <section className="closing">
        <Icon name="lock" size={34} />
        <h2>Nenhuma foto sai do seu computador</h2>
        <p>
          O servidor nem aceita imagem ou vídeo. Seus dados são visíveis só para a sua conta, e você
          pode exportar ou apagar tudo quando quiser.
        </p>
        <Link to="/privacidade" className="btn">
          Ler a página de privacidade
        </Link>
      </section>
    </>
  );
}
