import type { Metric, MetricId, Side, ViewType } from '../types/assessment';

export const VIEW_LABELS: Record<ViewType, string> = {
  frontal: 'Frontal',
  lateral_right: 'Lateral direita',
  lateral_left: 'Lateral esquerda',
};

export const CAPTURE_STATUS_LABELS = {
  accepted: 'Aceita',
  retry: 'Refazer',
  rejected: 'Rejeitada',
} as const;

export const METRIC_STATUS_LABELS = {
  valid: 'Válida',
  low_quality: 'Baixa qualidade',
  unavailable: 'Indisponível',
} as const;

export const CALIBRATION_LABELS = {
  none: 'Sem calibração',
  reference_object: 'Objeto de referência',
  reported_height: 'Estatura declarada',
} as const;

export const SOURCE_LABELS = {
  webcam: 'Webcam',
  image_file: 'Imagem',
  synthetic_fixture: 'Dados sintéticos',
} as const;

/** Motivos, avisos e bloqueios, do contrato e do comparador. */
export const REASON_LABELS: Record<string, string> = {
  UNCALIBRATED: 'Sem calibração: medidas em cm ficam indisponíveis',
  CALIBRATION_FAILED: 'A calibração falhou',
  LOW_VISIBILITY: 'Ponto do corpo pouco visível',
  OUT_OF_FRAME: 'Ponto do corpo fora do quadro',
  DEGENERATE_VECTOR: 'Pontos próximos demais para medir',
  HIGH_TEMPORAL_DISPERSION: 'Oscilação alta durante a captura',
  INSUFFICIENT_FRAMES: 'Poucos quadros válidos',
  VIEW_ORIENTATION_MISMATCH: 'A posição não combina com a vista escolhida',
  INVALID_GEOMETRY: 'Possível rotação do corpo ou troca de lados',
  EXTREME_VALUE: 'Valor fora da faixa esperada: confira a captura',
  VIEW_TYPE_MISMATCH: 'As capturas são de vistas diferentes',
  PROTOCOL_VERSION_MISMATCH: 'As capturas usam protocolos diferentes',
  METRIC_MISSING_IN_ONE_CAPTURE: 'Medida presente em só uma captura',
  UNIT_MISMATCH: 'Unidades diferentes',
  METHOD_VERSION_MISMATCH: 'Versões diferentes do método',
  CALIBRATION_REQUIRED_FOR_CM: 'As duas capturas precisam de calibração',
  METRIC_UNAVAILABLE: 'Indisponível em uma das capturas',
  CALIBRATION_METHOD_DIFFERS: 'Os métodos de calibração são diferentes',
  DETECTOR_DIFFERS: 'Os detectores de pose são diferentes',
  LOW_QUALITY_INPUT: 'Uma das medidas tem baixa qualidade',
};

export const reasonLabel = (code: string) => REASON_LABELS[code] ?? code;

interface MetricInfo {
  label: string;
  /** Leitura do sinal, conforme `docs/metric-catalog.md` §4. */
  positive?: string;
  negative?: string;
  zero?: string;
  note: string;
  points: string[];
}

const SHOULDERS = ['left_shoulder', 'right_shoulder'];
const HIPS = ['left_hip', 'right_hip'];

export const METRICS: Record<MetricId, MetricInfo> = {
  shoulder_tilt: {
    label: 'Inclinação da linha dos ombros',
    positive: 'ombro esquerdo mais alto',
    negative: 'ombro direito mais alto',
    zero: 'linha horizontal',
    note: 'O ponto do ombro é estimado pela imagem e não equivale ao acrômio palpado.',
    points: SHOULDERS,
  },
  shoulder_height_difference: {
    label: 'Diferença de altura dos ombros',
    positive: 'ombro esquerdo mais alto',
    negative: 'ombro direito mais alto',
    zero: 'mesma altura',
    note: 'Depende de a referência de calibração estar no mesmo plano dos ombros.',
    points: SHOULDERS,
  },
  hip_line_tilt: {
    label: 'Inclinação da linha dos quadris',
    positive: 'quadril esquerdo mais alto',
    negative: 'quadril direito mais alto',
    zero: 'linha horizontal',
    note: 'O ponto do quadril não é a espinha ilíaca; o erro conhecido é de 30 a 50 mm.',
    points: HIPS,
  },
  hip_height_difference: {
    label: 'Diferença de altura dos quadris',
    positive: 'quadril esquerdo mais alto',
    negative: 'quadril direito mais alto',
    zero: 'mesma altura',
    note: 'Não serve para avaliar diferença de comprimento das pernas.',
    points: HIPS,
  },
  trunk_lateral_tilt: {
    label: 'Inclinação lateral do tronco',
    positive: 'para a esquerda da pessoa',
    negative: 'para a direita da pessoa',
    zero: 'vertical',
    note: 'Não representa ângulo de Cobb nem curvatura da coluna.',
    points: [...SHOULDERS, ...HIPS],
  },
  shoulder_ankle_offset: {
    label: 'Desvio horizontal ombros–tornozelos',
    positive: 'ombros para a esquerda da pessoa',
    negative: 'ombros para a direita da pessoa',
    zero: 'centros alinhados',
    note: 'Não é centro de massa nem linha de gravidade.',
    points: [...SHOULDERS, 'left_ankle', 'right_ankle'],
  },
  knee_projected_angle: {
    label: 'Ângulo projetado do joelho',
    note: '180° indica quadril, joelho e tornozelo alinhados na imagem. Não é o ângulo Q.',
    points: ['hip', 'knee', 'ankle'],
  },
  head_shoulder_angle: {
    label: 'Ângulo orelha–ombro',
    note: '90° indica orelha acima do ombro; abaixo disso, à frente. Não é o ângulo craniovertebral.',
    points: ['ear', 'shoulder'],
  },
  head_shoulder_offset: {
    label: 'Distância horizontal orelha–ombro',
    positive: 'orelha à frente do ombro',
    negative: 'orelha atrás do ombro',
    zero: 'orelha acima do ombro',
    note: 'Não substitui medida radiográfica nem estima carga na cervical.',
    points: ['ear', 'shoulder'],
  },
  trunk_sagittal_tilt: {
    label: 'Inclinação do tronco de perfil',
    positive: 'para a frente',
    negative: 'para trás',
    zero: 'vertical',
    note: 'Mede só o lado voltado para a câmera.',
    points: ['shoulder', 'hip'],
  },
};

const SIDE_LABELS: Record<Side, string> = { none: '', left: 'esquerdo', right: 'direito' };

export function metricName(id: MetricId, side: Side): string {
  // Nas vistas laterais o lado já está na vista; só o joelho frontal precisa dele.
  return id === 'knee_projected_angle' && side !== 'none'
    ? `${METRICS[id].label} (${SIDE_LABELS[side]})`
    : METRICS[id].label;
}

export function metricLandmarks(metric: Pick<Metric, 'id' | 'side'>): string[] {
  return METRICS[metric.id].points.map((point) =>
    point.includes('_') ? point : `${metric.side}_${point}`,
  );
}

export function signReading(id: MetricId, value: number): string | null {
  const info = METRICS[id];
  if (!info.positive) return null;
  const rounded = Number(value.toFixed(1));
  return (rounded > 0 ? info.positive : rounded < 0 ? info.negative : info.zero) ?? null;
}

const LANDMARK_LABELS: Record<string, string> = {
  nose: 'Nariz',
  ear: 'Orelha',
  shoulder: 'Ombro',
  hip: 'Quadril',
  knee: 'Joelho',
  ankle: 'Tornozelo',
};

/** `left_knee` vira “Joelho E”. Um ponto desconhecido mantém o nome do arquivo. */
export function landmarkName(name: string): string {
  const [, side, part] = /^(?:(left|right)_)?(.+)$/.exec(name) ?? [];
  const label = LANDMARK_LABELS[part];
  if (!label) return name;
  return side ? `${label} ${side === 'left' ? 'E' : 'D'}` : label;
}

const PART_ORDER = Object.keys(LANDMARK_LABELS);

/** Da cabeça aos pés, com esquerda antes de direita. */
export function sortLandmarks<T>(landmarks: Record<string, T>): Array<[string, T]> {
  const rank = (name: string) => PART_ORDER.indexOf(name.replace(/^(left|right)_/, ''));
  return Object.entries(landmarks).sort(([a], [b]) => rank(a) - rank(b) || a.localeCompare(b));
}
