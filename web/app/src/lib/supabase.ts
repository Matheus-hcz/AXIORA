import { createClient, type SupabaseClient } from '@supabase/supabase-js';

const url = import.meta.env.VITE_SUPABASE_URL as string | undefined;
const key = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY as string | undefined;

/** `null` quando o ambiente não tem Supabase: landing e demo continuam funcionando. */
export const supabase: SupabaseClient | null = url && key ? createClient(url, key) : null;

export function client(): SupabaseClient {
  if (!supabase) throw new Error('SUPABASE_NOT_CONFIGURED');
  return supabase;
}
