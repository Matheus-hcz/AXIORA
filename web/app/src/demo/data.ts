import type { AssessmentViewV1 } from '../types/assessment';
import captures from './captures.json';

export interface DemoCapture {
  session: number;
  payload: AssessmentViewV1;
}

/** Gerado por `scripts/generate_demo_data.py`; validado contra o contrato nos testes. */
export const DEMO_CAPTURES = captures as unknown as DemoCapture[];
