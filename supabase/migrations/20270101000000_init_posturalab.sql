-- PosturaLab v2.0 — Migração inicial (PL-09 / PL-10)
-- Banco: Supabase Postgres
-- Requisitos:
--   1. Minimização de dados (LGPD): sem e-mail duplicado, peso, dor ou rotina.
--   2. Zero acesso para `anon`; RLS habilitada em todas as tabelas públicas.
--   3. `assessment_views` imutável (UPDATE negado por padrão) e idempotente por
--      (assessment_id, client_capture_id).
--   4. Validação básica de contrato, tamanho (<= 64 KiB) e consistência no servidor.

begin;

create extension if not exists pgcrypto;

-- ---------------------------------------------------------------------------
-- 1. Tabelas
-- ---------------------------------------------------------------------------

create table public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text check (display_name is null or char_length(display_name) between 1 and 80),
  created_at timestamptz not null default now()
);

create table public.assessments (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  label text not null check (char_length(label) between 1 and 120),
  height_cm numeric(5,2) check (height_cm is null or height_cm between 50 and 260),
  created_at timestamptz not null default now()
);

create index assessments_user_created_idx
  on public.assessments (user_id, created_at desc);

-- Impede transferência de propriedade em UPDATE
create or replace function public.prevent_assessment_owner_change()
returns trigger
language plpgsql
as $$
begin
  if new.user_id <> old.user_id then
    raise exception 'Não é permitido transferir a propriedade de uma avaliação.';
  end if;
  return new;
end;
$$;

create trigger trg_prevent_assessment_owner_change
  before update on public.assessments
  for each row
  execute function public.prevent_assessment_owner_change();

create table public.assessment_views (
  id uuid primary key default gen_random_uuid(),
  assessment_id uuid not null references public.assessments(id) on delete cascade,
  client_capture_id uuid not null,
  view_type text not null check (view_type in ('frontal', 'lateral_left', 'lateral_right')),
  captured_at timestamptz not null,
  schema_version text not null check (schema_version ~ '^1\.\d+\.\d+$'),
  protocol_version text not null check (protocol_version in ('static-1.0')),
  payload jsonb not null,
  created_at timestamptz not null default now(),

  constraint assessment_views_unique_capture
    unique (assessment_id, client_capture_id),

  -- Limite de tamanho (64 KiB)
  constraint assessment_views_payload_size_chk
    check (octet_length(payload::text) <= 65536),

  -- Deve ser objeto JSON sem campos proibidos de mídia ou identidade forjada
  constraint assessment_views_payload_object_chk
    check (
      jsonb_typeof(payload) = 'object'
      and not (payload ? 'user_id')
      and not (payload ? 'image_base64')
      and not (payload ? 'video_base64')
      and not (payload ? 'frame_data')
      and not (payload ? 'photo_url')
    ),

  -- Consistência entre colunas indexadas e campos do payload
  constraint assessment_views_payload_match_chk
    check (
      (payload->>'assessment_id')::uuid = assessment_id
      and (payload->>'client_capture_id')::uuid = client_capture_id
      and payload->>'view_type' = view_type
      and payload->>'schema_version' = schema_version
      and payload->>'protocol_version' = protocol_version
      and payload->>'coordinate_space' = 'image_normalized_xy'
    ),

  -- Regra cruzada de frames: frames_total >= 1 e 0 <= frames_valid <= frames_total
  constraint assessment_views_frames_chk
    check (
      jsonb_typeof(payload->'quality') = 'object'
      and (payload->'quality'->>'frames_total')::int >= 1
      and (payload->'quality'->>'frames_valid')::int >= 0
      and (payload->'quality'->>'frames_valid')::int <= (payload->'quality'->>'frames_total')::int
    )
);

create index assessment_views_assessment_captured_idx
  on public.assessment_views (assessment_id, captured_at desc);

-- ---------------------------------------------------------------------------
-- 2. Grants explícitos (zero privilégios para `anon`)
-- ---------------------------------------------------------------------------

revoke all on table public.profiles from public, anon, authenticated;
revoke all on table public.assessments from public, anon, authenticated;
revoke all on table public.assessment_views from public, anon, authenticated;

grant select, insert, update, delete on table public.profiles to authenticated;
grant select, insert, update, delete on table public.assessments to authenticated;
grant select, insert, delete on table public.assessment_views to authenticated;
-- UPDATE em `assessment_views` permanece explicitamente revogado (imutável)

-- ---------------------------------------------------------------------------
-- 3. Row Level Security (RLS)
-- ---------------------------------------------------------------------------

alter table public.profiles enable row level security;
alter table public.assessments enable row level security;
alter table public.assessment_views enable row level security;

-- profiles
create policy profiles_select_own
  on public.profiles
  for select to authenticated
  using (id = (select auth.uid()));

create policy profiles_insert_own
  on public.profiles
  for insert to authenticated
  with check (id = (select auth.uid()));

create policy profiles_update_own
  on public.profiles
  for update to authenticated
  using (id = (select auth.uid()))
  with check (id = (select auth.uid()));

create policy profiles_delete_own
  on public.profiles
  for delete to authenticated
  using (id = (select auth.uid()));

-- assessments
create policy assessments_select_own
  on public.assessments
  for select to authenticated
  using (user_id = (select auth.uid()));

create policy assessments_insert_own
  on public.assessments
  for insert to authenticated
  with check (user_id = (select auth.uid()));

create policy assessments_update_own
  on public.assessments
  for update to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy assessments_delete_own
  on public.assessments
  for delete to authenticated
  using (user_id = (select auth.uid()));

-- assessment_views (sem política de UPDATE)
create policy views_select_owned
  on public.assessment_views
  for select to authenticated
  using (
    exists (
      select 1
      from public.assessments a
      where a.id = assessment_views.assessment_id
        and a.user_id = (select auth.uid())
    )
  );

create policy views_insert_owned
  on public.assessment_views
  for insert to authenticated
  with check (
    exists (
      select 1
      from public.assessments a
      where a.id = assessment_views.assessment_id
        and a.user_id = (select auth.uid())
    )
  );

create policy views_delete_owned
  on public.assessment_views
  for delete to authenticated
  using (
    exists (
      select 1
      from public.assessments a
      where a.id = assessment_views.assessment_id
        and a.user_id = (select auth.uid())
    )
  );

commit;
