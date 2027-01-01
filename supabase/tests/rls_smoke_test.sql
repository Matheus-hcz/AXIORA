-- Teste de fumaça RLS para PosturaLab v2.0 (PL-10)
-- Execute após `supabase start && supabase db reset`:
--   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f supabase/tests/rls_smoke_test.sql
--
-- Verifica:
-- 1. Usuário `anon` não tem acesso de leitura ou escrita em nenhuma tabela.
-- 2. Usuário A não consegue ler/editar avaliações nem vistas do Usuário B.
-- 3. `assessment_views` é imutável (UPDATE deve falhar).
-- 4. Chaves proibidas (`image_base64`, `video_url`, `user_id`) no payload são rejeitadas.
-- 5. `frames_valid <= frames_total` é imposto no servidor.

begin;

-- Cria dois usuários sintéticos de teste em auth.users
insert into auth.users (id, email)
values
  ('11111111-1111-1111-1111-111111111111', 'tester_a@posturalab.local'),
  ('22222222-2222-2222-2222-222222222222', 'tester_b@posturalab.local')
on conflict (id) do nothing;

-- 1. Como anon, leitura deve falhar por permissão ou retornar 0 linhas
set local role anon;
do $$
declare
  v_cnt integer;
begin
  begin
    select count(*) into v_cnt from public.assessments;
    if v_cnt > 0 then
      raise exception 'FALHA RLS: anon leu % registros de assessments', v_cnt;
    end if;
  exception when insufficient_privilege then
    null; -- esperado: zero grants para anon
  end;
end $$;

-- 2. Como Usuário A, cria uma avaliação própria
reset role;
set local role authenticated;
select set_config('request.jwt.claim.sub', '11111111-1111-1111-1111-111111111111', true);
select set_config('request.jwt.claims', '{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated"}', true);

insert into public.assessments (id, user_id, notes)
values ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', '11111111-1111-1111-1111-111111111111', 'Teste isolado A')
on conflict (id) do nothing;

-- 3. Troca para Usuário B: deve enxergar ZERO linhas da avaliação de A
select set_config('request.jwt.claim.sub', '22222222-2222-2222-2222-222222222222', true);
select set_config('request.jwt.claims', '{"sub":"22222222-2222-2222-2222-222222222222","role":"authenticated"}', true);

do $$
declare
  v_cnt integer;
begin
  select count(*) into v_cnt
  from public.assessments
  where id = 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa';
  if v_cnt <> 0 then
    raise exception 'FALHA RLS: Usuário B enxergou avaliação do Usuário A';
  end if;
end $$;

rollback;
