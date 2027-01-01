-- Substituto mínimo do Supabase para testar as migrações em Postgres comum (CI).
-- NÃO use em um projeto Supabase: `auth`, `anon` e `authenticated` já existem lá.
create role anon nologin;
create role authenticated nologin;
create schema auth;
create table auth.users (id uuid primary key, email text);
create function auth.uid() returns uuid language sql stable as $$
  select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid
$$;
grant usage on schema auth, public to anon, authenticated;
