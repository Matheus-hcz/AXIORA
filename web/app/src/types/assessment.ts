export type ViewType = 'frontal' | 'lateral_left' | 'lateral_right';
export type MetricStatus = 'valid' | 'low_quality' | 'unavailable';
export type CalibrationMethod = 'none' | 'reference_object' | 'reported_height';

export interface LandmarkPoint {
  x: number;
  y: number;
  visibility: number | null;
}

export interface MetricItem {
  id: string;
  label?: string;
  side: 'left' | 'right' | 'bilateral' | 'none';
  unit: 'deg' | 'cm';
  method_version: string;
  status: MetricStatus;
  value: number | null;
  reason?: string | null;
  temporal_sd?: number | null;
}

export interface AssessmentViewV1 {
  schema_version: string;
  assessment_id: string | null;
  client_capture_id: string;
  captured_at: string;
  view_type: ViewType;
  protocol_version: 'static-1.0';
  source: 'webcam' | 'image_file' | 'synthetic_fixture';
  image: {
    width_px: number;
    height_px: number;
    mirrored: boolean;
  };
  coordinate_space: 'image_normalized_xy';
  detector: {
    name: string;
    model_variant: string;
    model_version: string;
    engine_version: string;
  };
  calibration: {
    method: CalibrationMethod;
    scale_cm_per_px: number | null;
    reference_length_cm: number | null;
    reference_length_px: number | null;
  };
  quality: {
    status: 'accepted' | 'retry' | 'rejected';
    frames_total: number;
    frames_valid: number;
    warnings: string[];
  };
  landmarks: Record<string, LandmarkPoint>;
  metrics: MetricItem[];
}
