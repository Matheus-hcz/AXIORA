import type { AssessmentViewV1, CaptureStatus, Metric, ViewType } from '../types/assessment';
import type { Calibration } from '../types/assessment';
import { client } from './supabase';

export interface CaptureSummary {
  id: string;
  view_type: ViewType;
  captured_at: string;
  status: CaptureStatus;
}

export interface AssessmentSummary {
  id: string;
  label: string;
  created_at: string;
  captures: CaptureSummary[];
}

export interface StoredCapture {
  id: string;
  payload: AssessmentViewV1;
}

export interface AssessmentDetail {
  id: string;
  label: string;
  created_at: string;
  captures: StoredCapture[];
}

export interface CaptureOption extends CaptureSummary {
  assessment: { id: string; label: string };
}

export interface MetricHistoryRow {
  id: string;
  view_type: ViewType;
  captured_at: string;
  metrics: Metric[];
  calibration: Calibration;
  assessment: { id: string; label: string };
}

/** Limite das listas que carregam capturas de toda a conta. */
export const CAPTURE_LIMIT = 500;

const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;
const SUMMARY = 'id, view_type, captured_at, status:payload->quality->>status';

function unwrap<T>({ data, error }: { data: unknown; error: unknown }): T {
  if (error) throw error;
  return data as T;
}

export async function listAssessments(search: string, limit: number) {
  let query = client()
    .from('assessments')
    .select(`id, label, created_at, captures:assessment_views(${SUMMARY})`, { count: 'exact' })
    .order('created_at', { ascending: false })
    .order('id')
    .order('captured_at', { referencedTable: 'captures' })
    .range(0, limit - 1);
  const term = search.trim();
  if (term) query = query.ilike('label', `%${term.replace(/[\\%_]/g, '\\$&')}%`);
  const result = await query;
  return { items: unwrap<AssessmentSummary[]>(result), total: result.count ?? 0 };
}

export async function getTotals() {
  const count = async (table: string) => {
    const result = await client().from(table).select('id', { count: 'exact', head: true });
    if (result.error) throw result.error;
    return result.count ?? 0;
  };
  const [assessments, captures] = await Promise.all([count('assessments'), count('assessment_views')]);
  return { assessments, captures };
}

export async function getAssessment(id: string): Promise<AssessmentDetail | null> {
  if (!UUID.test(id)) return null;
  return unwrap(
    await client()
      .from('assessments')
      .select('id, label, created_at, captures:assessment_views(id, payload)')
      .eq('id', id)
      .order('captured_at', { referencedTable: 'captures' })
      .maybeSingle(),
  );
}

export async function createAssessment(userId: string, label: string): Promise<string> {
  const row = unwrap<{ id: string }>(
    await client().from('assessments').insert({ user_id: userId, label }).select('id').single(),
  );
  return row.id;
}

export async function renameAssessment(id: string, label: string) {
  unwrap(await client().from('assessments').update({ label }).eq('id', id));
}

export async function deleteAssessment(id: string) {
  unwrap(await client().from('assessments').delete().eq('id', id));
}

/** Idempotente por captura: devolve `false` se ela já estava nesta avaliação. */
export async function addCapture(assessmentId: string, capture: AssessmentViewV1): Promise<boolean> {
  const payload = { ...capture, assessment_id: assessmentId };
  const rows = unwrap<unknown[]>(
    await client()
      .from('assessment_views')
      .upsert(
        {
          assessment_id: assessmentId,
          client_capture_id: payload.client_capture_id,
          view_type: payload.view_type,
          captured_at: payload.captured_at,
          schema_version: payload.schema_version,
          protocol_version: payload.protocol_version,
          payload,
        },
        { onConflict: 'assessment_id,client_capture_id', ignoreDuplicates: true },
      )
      .select('id'),
  );
  return rows.length > 0;
}

export async function deleteCapture(id: string) {
  unwrap(await client().from('assessment_views').delete().eq('id', id));
}

export async function listCaptureOptions(): Promise<CaptureOption[]> {
  return unwrap(
    await client()
      .from('assessment_views')
      .select(`${SUMMARY}, assessment:assessments(id, label)`)
      .order('captured_at', { ascending: false })
      .limit(CAPTURE_LIMIT),
  );
}

export async function getCapture(id: string): Promise<(StoredCapture & { label: string }) | null> {
  if (!UUID.test(id)) return null;
  const row = unwrap<(StoredCapture & { assessment: { label: string } }) | null>(
    await client()
      .from('assessment_views')
      .select('id, payload, assessment:assessments(label)')
      .eq('id', id)
      .maybeSingle(),
  );
  return row && { id: row.id, payload: row.payload, label: row.assessment.label };
}

export async function listMetricHistory(): Promise<MetricHistoryRow[]> {
  const rows = unwrap<MetricHistoryRow[]>(
    await client()
      .from('assessment_views')
      .select(
        'id, view_type, captured_at, metrics:payload->metrics, calibration:payload->calibration, assessment:assessments(id, label)',
      )
      .order('captured_at', { ascending: false })
      .limit(CAPTURE_LIMIT),
  );
  return rows.reverse();
}

export async function getDisplayName(userId: string): Promise<string> {
  const row = unwrap<{ display_name: string | null } | null>(
    await client().from('profiles').select('display_name').eq('id', userId).maybeSingle(),
  );
  return row?.display_name ?? '';
}

export async function saveDisplayName(userId: string, name: string) {
  unwrap(await client().from('profiles').upsert({ id: userId, display_name: name || null }));
}

/** Todos os dados da conta, lidos em páginas. */
export async function exportAccount(userId: string) {
  const pages = async <T>(table: string, columns: string) => {
    const size = 200;
    const all: T[] = [];
    for (let from = 0; ; from += size) {
      const page = unwrap<T[]>(
        await client().from(table).select(columns).order('id').range(from, from + size - 1),
      );
      all.push(...page);
      if (page.length < size) return all;
    }
  };
  const [displayName, assessments, views] = await Promise.all([
    getDisplayName(userId),
    pages<{ id: string; label: string; created_at: string }>('assessments', 'id, label, height_cm, created_at'),
    pages<StoredCapture>('assessment_views', 'id, payload'),
  ]);
  return {
    exported_at: new Date().toISOString(),
    profile: { display_name: displayName || null },
    assessments,
    captures: views.map((view) => view.payload),
  };
}

export async function deleteAccount() {
  unwrap(await client().rpc('delete_own_account'));
}
