#!/usr/bin/env bash
# Testa RLS e validação do payload contra o banco em DATABASE_URL (já migrado).
#   Supabase local: supabase start && supabase db reset
#   DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:54322/postgres supabase/tests/run.sh
set -euo pipefail
: "${DATABASE_URL:?defina DATABASE_URL}"
root="$(cd "$(dirname "$0")/../.." && pwd)"
fixtures="$root/contracts/fixtures"

check_fixtures() { # <pasta> <resultado esperado: t|f>
  local file got
  for file in "$fixtures/$1"/*.json; do
    got="$(psql "$DATABASE_URL" -X -v ON_ERROR_STOP=1 -qtA -v payload="$(cat "$file")" \
      <<<"select public.is_valid_assessment_payload(:'payload'::jsonb);")"
    if [[ "$got" != "$2" ]]; then
      echo "FALHA: $1/$(basename "$file") retornou '$got', esperado '$2'" >&2
      exit 1
    fi
    echo "ok: $1/$(basename "$file")"
  done
}

check_fixtures valid t
check_fixtures invalid f
psql "$DATABASE_URL" -X -v ON_ERROR_STOP=1 -q \
  -v payload="$(cat "$fixtures/valid/fixture-frontal-valid.json")" \
  -f "$root/supabase/tests/rls_smoke_test.sql" >/dev/null
echo "ok: rls_smoke_test.sql"
