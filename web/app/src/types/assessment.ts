/** Espelha `contracts/assessment-view.v1.schema.json`. */
export type ViewType = 'frontal' | 'lateral_left' | 'lateral_right';
export type Side = 'none' | 'left' | 'right';
export type Unit = 'deg' | 'cm';
export type MetricStatus = 'valid' | 'low_quality' | 'unavailable';
export type CaptureStatus = 'accepted' | 'retry' | 'rejected';
export type CalibrationMethod = 'none' | 'reference_object' | 'reported_height';

export type MetricId =
  | 'shoulder_tilt'
  | 'shoulder_height_difference'
  | 'hip_line_tilt'
  | 'hip_height_difference'
  | 'trunk_lateral_tilt'
  | 'shoulder_ankle_offset'
  | 'knee_projected_angle'
  | 'head_shoulder_angle'
  | 'head_shoulder_offset'
  | 'trunk_sagittal_tilt';

export type ReasonCode =
  | 'UNCALIBRATED'
  | 'CALIBRATION_FAILED'
  | 'LOW_VISIBILITY'
  | 'OUT_OF_FRAME'
  | 'DEGENERATE_VECTOR'
  | 'HIGH_TEMPORAL_DISPERSION'
  | 'INSUFFICIENT_FRAMES'
  | 'VIEW_ORIENTATION_MISMATCH'
  | 'INVALID_GEOMETRY'
  | 'EXTREME_VALUE';

export interface LandmarkPoint {
  x: number;
  y: number;
  visibility: number | null;
}

export interface Metric {
  id: MetricId;
  side: Side;
  value: number | null;
  unit: Unit;
  status: MetricStatus;
  temporal_sd: number | null;
  estimated_error: number | null;
  reason: ReasonCode | null;
  method_version: string;
}

export interface Calibration {
  method: CalibrationMethod;
  scale_cm_per_px: number | null;
  reference_length_cm: number | null;
  reference_length_px: number | null;
}

export interface AssessmentViewV1 {
  schema_version: string;
  assessment_id: string | null;
  client_capture_id: string;
  captured_at: string;
  view_type: ViewType;
  protocol_version: 'static-1.0';
  source: 'webcam' | 'image_file' | 'synthetic_fixture';
  image: { width_px: number; height_px: number; mirrored: boolean };
  coordinate_space: 'image_normalized_xy';
  detector: { name: string; model_variant: string; model_version: string; engine_version: string };
  calibration: Calibration;
  quality: {
    status: CaptureStatus;
    frames_total: number;
    frames_valid: number;
    warnings: ReasonCode[];
  };
  landmarks: Record<string, LandmarkPoint>;
  metrics: Metric[];
}
