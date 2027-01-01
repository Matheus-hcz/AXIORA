export const VIEW_LABELS: Record<string, string> = {
  frontal: 'Vista Frontal',
  lateral_right: 'Lateral Direita',
  lateral_left: 'Lateral Esquerda',
};

export const STATUS_LABELS: Record<string, string> = {
  valid: 'Válida',
  low_quality: 'Baixa qualidade',
  unavailable: 'Indisponível',
  accepted: 'Aceita',
  retry: 'Refazer',
  rejected: 'Rejeitada',
};

export const METRIC_LABELS: Record<string, string> = {
  head_tilt_angle: 'Inclinação da cabeça',
  shoulder_level_angle: 'Alinhamento dos ombros',
  shoulder_level_diff_cm: 'Desnível dos ombros',
  hip_level_angle: 'Alinhamento pélvico',
  hip_level_diff_cm: 'Desnível pélvico',
  knee_frontal_angle: 'Ângulo frontal do joelho',
  head_shoulder_angle: 'Ângulo cabeça–ombro',
  trunk_vertical_angle: 'Inclinação do tronco',
  knee_sagittal_angle: 'Ângulo sagital do joelho',
  head_anteriorization_cm: 'Anteriorização da cabeça',
};

export const CALIBRATION_LABELS: Record<string, string> = {
  none: 'Não calibrada (apenas ângulos)',
  reference_object: 'Objeto de referência',
  reported_height: 'Estatura declarada',
};
