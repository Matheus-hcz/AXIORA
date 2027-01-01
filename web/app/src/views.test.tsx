import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { CaptureView } from './components/CaptureView';
import { ComparisonView } from './components/ComparisonView';
import { DEMO_CAPTURES } from './demo/data';
import { buildSeries } from './pages/History';

const [front1, side1, front2, , front3] = DEMO_CAPTURES.map((c) => c.payload);

describe('captura', () => {
  it('mostra motivo no lugar do valor indisponível', () => {
    render(<CaptureView capture={front1} />);
    const item = screen.getByRole('button', { name: /Diferença de altura dos ombros/ });
    expect(item).toHaveTextContent('—');
    expect(item).toHaveTextContent('Sem calibração');
  });

  it('explica a medida e destaca os pontos usados pelo teclado', async () => {
    const { container } = render(<CaptureView capture={front1} />);
    await userEvent.tab();
    await userEvent.keyboard('{Enter}');
    expect(screen.getByText(/não equivale ao acrômio/)).toBeVisible();
    expect(container.querySelectorAll('.sk-on')).toHaveLength(1);
  });

  it('marca pontos pouco visíveis', () => {
    const { container } = render(<CaptureView capture={front3} />);
    expect(container.querySelectorAll('.sk-low')).toHaveLength(1);
  });
});

describe('comparação na tela', () => {
  it('mostra a diferença em capturas compatíveis', () => {
    render(<ComparisonView a={{ label: 'A', payload: front2 }} b={{ label: 'B', payload: front3 }} />);
    const row = screen.getByRole('row', { name: /Inclinação da linha dos ombros/ });
    expect(within(row).getAllByRole('cell').map((c) => c.textContent)).toEqual(['+0,9°', '+0,8°', '−0,1°']);
  });

  it('não mostra tabela quando as vistas são diferentes', () => {
    render(<ComparisonView a={{ label: 'A', payload: front1 }} b={{ label: 'B', payload: side1 }} />);
    expect(screen.getByRole('alert')).toHaveTextContent('vistas diferentes');
    expect(screen.queryByRole('table')).toBeNull();
  });
});

it('o histórico separa séries e mantém a lacuna do valor indisponível', () => {
  const rows = [front1, front2].map((p, i) => ({
    id: String(i),
    view_type: p.view_type,
    captured_at: p.captured_at,
    metrics: p.metrics,
    calibration: p.calibration,
    assessment: { id: String(i), label: `P0${i}` },
  }));
  const series = buildSeries(rows);
  expect(series.filter((s) => s.id === 'knee_projected_angle')).toHaveLength(2);
  const cm = series.find((s) => s.id === 'shoulder_height_difference')!;
  expect(cm.points[0].value).toBeNull();
  expect(cm.points[0].group).not.toBe(cm.points[1].group);
});
