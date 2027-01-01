import type { ViewType } from '../types/assessment';
import { SUPABASE_KEY, SUPABASE_URL } from './supabase';

/** Comandos do analisador (`analyzer-local/src/posturalab/cli.py`). */
export const captureCommand = (view: ViewType, referenceCm: number | null) =>
  `posturalab capture --webcam --view ${view} --delay 10${referenceCm === null ? '' : ` --reference-cm ${referenceCm}`}`;

/** A chave é a pública, que o navegador já recebe; a senha é pedida no terminal. */
export const uploadCommand = (assessmentId: string) =>
  `posturalab upload local-output/ARQUIVO.json --assessment ${assessmentId} --url ${SUPABASE_URL} --key ${SUPABASE_KEY}`;
