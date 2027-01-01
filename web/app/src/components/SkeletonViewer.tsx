import type { AssessmentViewV1 } from '../types/assessment';

const EDGES: Record<AssessmentViewV1['view_type'], Array<[string, string]>> = {
  frontal: [
    ['left_ear', 'right_ear'],
    ['left_shoulder', 'right_shoulder'],
    ['left_shoulder', 'left_hip'],
    ['right_shoulder', 'right_hip'],
    ['left_hip', 'right_hip'],
    ['left_hip', 'left_knee'],
    ['left_knee', 'left_ankle'],
    ['right_hip', 'right_knee'],
    ['right_knee', 'right_ankle'],
  ],
  lateral_right: [
    ['right_ear', 'right_shoulder'],
    ['right_shoulder', 'right_hip'],
    ['right_hip', 'right_knee'],
    ['right_knee', 'right_ankle'],
  ],
  lateral_left: [
    ['left_ear', 'left_shoulder'],
    ['left_shoulder', 'left_hip'],
    ['left_hip', 'left_knee'],
    ['left_knee', 'left_ankle'],
  ],
};

interface Props {
  assessment: AssessmentViewV1;
}

export function SkeletonViewer({ assessment }: Props) {
  const { image, landmarks, view_type } = assessment;
  const w = image.width_px;
  const h = image.height_px;
  const edges = EDGES[view_type] ?? [];

  return (
    <div className="canvas-frame">
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-label={`Esqueleto 2D da captura (${view_type})`}
        className="skeleton-svg"
      >
        <rect x="0" y="0" width={w} height={h} fill="#0A0A0A" />
        {/* Linha de referência vertical central */}
        <line
          x1={w / 2}
          y1={24}
          x2={w / 2}
          y2={h - 24}
          stroke="#262626"
          strokeWidth={1.5}
          strokeDasharray="6 6"
        />
        {edges.map(([a, b]) => {
          const pa = landmarks[a];
          const pb = landmarks[b];
          if (!pa || !pb) return null;
          return (
            <line
              key={`${a}-${b}`}
              x1={pa.x * w}
              y1={pa.y * h}
              x2={pb.x * w}
              y2={pb.y * h}
              stroke="#E5E5E5"
              strokeWidth={3}
              strokeLinecap="round"
            />
          );
        })}
        {Object.entries(landmarks).map(([name, pt]) => {
          const cx = pt.x * w;
          const cy = pt.y * h;
          const lowVis = pt.visibility !== null && pt.visibility < 0.7;
          return (
            <g key={name}>
              <circle
                cx={cx}
                cy={cy}
                r={lowVis ? 6 : 7}
                fill={lowVis ? '#737373' : '#F5C400'}
                stroke="#0D0D0D"
                strokeWidth={2}
              />
            </g>
          );
        })}
      </svg>
    </div>
  );
}
