-- Teste de fumaça de RLS e constraints do PosturaLab v2.0 (PL-10)
-- Execute por `supabase/tests/run.sh`, que fornece a variável psql `payload`
-- (uma fixture válida). Tudo roda em uma transação desfeita no final.
--
-- Verifica:
-- 1. `anon` não lê nem escreve em nenhuma tabela.
-- 2. Usuário B não lê, altera, exclui nem insere dados do Usuário A.
-- 3. `assessment_views` é imutável, idempotente e excluída em cascata.
-- 4. Payload vazio, com mídia, incoerente ou divergente das colunas é recusado.

begin;

insert into auth.users (id, email)
values
  ('11111111-1111-1111-1111-111111111111', 'tester_a@posturalab.local'),
  ('22222222-2222-2222-2222-222222222222', 'tester_b@posturalab.local');

select set_config('test.payload', :'payload', true);

-- Executa `cmd` e exige que falhe com o SQLSTATE informado.
create function pg_temp.expect_error(label text, state text, cmd text) returns void
language plpgsql as $$
begin
  begin
    execute cmd;
  exception when others then
    if sqlstate = state then return; end if;
    raise exception 'FALHA [%]: esperado %, obtido % (%)', label, state, sqlstate, sqlerrm;
  end;
  raise exception 'FALHA [%]: comando deveria ter sido recusado', label;
end $$;

create function pg_temp.expect_rows(label text, expected bigint, cmd text) returns void
language plpgsql as $$
declare n bigint;
begin
  execute cmd;
  get diagnostics n = row_count;
  if n <> expected then
    raise exception 'FALHA [%]: % linha(s), esperado %', label, n, expected;
  end if;
end $$;

-- Insere uma captura na avaliação de A com as colunas derivadas do payload base.
create function pg_temp.insert_view(p jsonb) returns void
language sql as $$
  insert into public.assessment_views (
    assessment_id, client_capture_id, view_type, captured_at,
    schema_version, protocol_version, payload)
  select 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', (b->>'client_capture_id')::uuid,
    b->>'view_type', (b->>'captured_at')::timestamptz,
    b->>'schema_version', b->>'protocol_version', p
  from (select current_setting('test.payload')::jsonb as b) base
$$;

create function pg_temp.base() returns jsonb language sql as $$
  select jsonb_set(current_setting('test.payload')::jsonb, '{assessment_id}',
    '"aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"')
$$;

-- 1. anon ---------------------------------------------------------------------
set local role anon;
select pg_temp.expect_error('anon lê ' || t, '42501', format('select * from public.%I', t))
from unnest(array['profiles', 'assessments', 'assessment_views']) t;
select pg_temp.expect_error('anon insere', '42501',
  $$insert into public.assessments (user_id, label) values ('11111111-1111-1111-1111-111111111111', 'x')$$);

-- 2. Usuário A cria avaliação e captura ----------------------------------------
reset role;
set local role authenticated;
select set_config('request.jwt.claim.sub', '11111111-1111-1111-1111-111111111111', true);
select set_config('request.jwt.claims', '{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated"}', true);

insert into public.assessments (id, user_id, label)
values ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', '11111111-1111-1111-1111-111111111111', 'Teste isolado A');

-- Payloads recusados (23514 = check_violation)
select pg_temp.expect_error(label, '23514', format('select pg_temp.insert_view(%L)', p))
from (values
  ('payload vazio', '{}'::jsonb),
  ('payload null JSON', 'null'::jsonb),
  ('sem metrics', pg_temp.base() - 'metrics'),
  ('sem quality', pg_temp.base() - 'quality'),
  ('user_id forjado', pg_temp.base() || '{"user_id":"x"}'),
  ('mídia na raiz', pg_temp.base() || '{"image_base64":"x"}'),
  ('mídia em image', jsonb_set(pg_temp.base(), '{image,image_base64}', '"x"')),
  ('mídia em metrics', jsonb_set(pg_temp.base(), '{metrics,0,frame_data}', '"x"')),
  ('mídia em landmarks', jsonb_set(pg_temp.base(), '{landmarks,photo_url}', '"x"')),
  ('assessment_id null', jsonb_set(pg_temp.base(), '{assessment_id}', 'null')),
  ('assessment_id divergente', jsonb_set(pg_temp.base(), '{assessment_id}', '"bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"')),
  ('view_type divergente', jsonb_set(pg_temp.base(), '{view_type}', '"lateral_left"')),
  ('captured_at divergente', jsonb_set(pg_temp.base(), '{captured_at}', '"2020-01-01T00:00:00Z"')),
  ('frames_valid > frames_total', jsonb_set(pg_temp.base(), '{quality,frames_valid}', '9999')),
  ('visibilidade > 1', jsonb_set(pg_temp.base(), '{landmarks,left_shoulder,visibility}', '1.5')),
  ('valor como texto', jsonb_set(pg_temp.base(), '{metrics,0,value}', '"12"')),
  ('métrica duplicada', jsonb_set(pg_temp.base(), '{metrics}',
    (pg_temp.base()->'metrics') || (pg_temp.base()->'metrics'->0))),
  ('acima de 64 KiB', jsonb_set(pg_temp.base(), '{detector,model_version}', to_jsonb(repeat('x', 70000))))
) cases(label, p);

select pg_temp.insert_view(pg_temp.base());
select pg_temp.expect_error('reenvio duplicado', '23505',
  $$select pg_temp.insert_view(pg_temp.base())$$);
select pg_temp.expect_error('UPDATE em captura', '42501',
  $$update public.assessment_views set view_type = 'frontal'$$);
select pg_temp.expect_error('transferir propriedade', 'P0001',
  $$update public.assessments set user_id = '22222222-2222-2222-2222-222222222222'$$);

-- 3. Usuário B -----------------------------------------------------------------
select set_config('request.jwt.claim.sub', '22222222-2222-2222-2222-222222222222', true);
select set_config('request.jwt.claims', '{"sub":"22222222-2222-2222-2222-222222222222","role":"authenticated"}', true);

select pg_temp.expect_rows('B lê avaliações de A', 0, 'select * from public.assessments');
select pg_temp.expect_rows('B lê capturas de A', 0, 'select * from public.assessment_views');
select pg_temp.expect_rows('B altera avaliação de A', 0, $$update public.assessments set label = 'x'$$);
select pg_temp.expect_rows('B exclui avaliação de A', 0, 'delete from public.assessments');
select pg_temp.expect_rows('B exclui captura de A', 0, 'delete from public.assessment_views');
select pg_temp.expect_error('B insere captura em A', '42501',
  $$select pg_temp.insert_view(pg_temp.base())$$);
select pg_temp.expect_error('B cria avaliação em nome de A', '42501',
  $$insert into public.assessments (user_id, label) values ('11111111-1111-1111-1111-111111111111', 'x')$$);

-- 4. A exclui a avaliação; a captura sai em cascata -----------------------------
select set_config('request.jwt.claim.sub', '11111111-1111-1111-1111-111111111111', true);
select set_config('request.jwt.claims', '{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated"}', true);
select pg_temp.expect_rows('A vê a própria captura', 1, 'select * from public.assessment_views');
select pg_temp.expect_rows('A exclui a avaliação', 1, 'delete from public.assessments');
reset role;
select pg_temp.expect_rows('cascata', 0,
  $$select * from public.assessment_views where assessment_id = 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'$$);

-- 5. Exclusão da própria conta ---------------------------------------------------
create function pg_temp.login(uid text, age_seconds int) returns void language plpgsql as $$
begin
  perform set_config('request.jwt.claim.sub', uid, true);
  perform set_config('request.jwt.claims', jsonb_build_object(
    'sub', uid, 'role', 'authenticated',
    'amr', jsonb_build_array(jsonb_build_object(
      'method', 'password', 'timestamp', floor(extract(epoch from now())) - age_seconds))
  )::text, true);
end $$;

insert into public.assessments (user_id, label) values
  ('11111111-1111-1111-1111-111111111111', 'De A'),
  ('22222222-2222-2222-2222-222222222222', 'De B');

set local role anon;
select pg_temp.expect_error('anônimo exclui conta', '42501', 'select public.delete_own_account()');
reset role;

set local role authenticated;
select pg_temp.expect_error('sem horário de login', '42501', 'select public.delete_own_account()');
select pg_temp.login('11111111-1111-1111-1111-111111111111', 3600);
select pg_temp.expect_error('login antigo', '42501', 'select public.delete_own_account()');
select pg_temp.login('11111111-1111-1111-1111-111111111111', 5);
select public.delete_own_account();
reset role;

select pg_temp.expect_rows('A some do login', 0,
  $$select * from auth.users where id = '11111111-1111-1111-1111-111111111111'$$);
select pg_temp.expect_rows('dados de A somem', 0,
  $$select * from public.assessments where user_id = '11111111-1111-1111-1111-111111111111'$$);
select pg_temp.expect_rows('B continua', 1,
  $$select * from public.assessments where user_id = '22222222-2222-2222-2222-222222222222'$$);

rollback;
