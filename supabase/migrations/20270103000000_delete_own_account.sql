-- Exclusão da própria conta pelo site (PL-16), sem chave privilegiada no cliente.
-- A exclusão em auth.users apaga perfil, avaliações e capturas em cascata.

begin;

create or replace function public.delete_own_account()
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  claims jsonb := nullif(current_setting('request.jwt.claims', true), '')::jsonb;
  requester uuid := auth.uid();
  last_login numeric;
begin
  if requester is null then
    raise exception 'Autenticação obrigatória.' using errcode = '42501';
  end if;

  -- `amr` guarda quando a pessoa se autenticou; renovar o token não muda esse horário.
  select max((entry->>'timestamp')::numeric) into last_login
  from jsonb_array_elements(coalesce(claims->'amr', '[]'::jsonb)) as entry;

  if last_login is null or last_login < extract(epoch from now()) - 600 then
    raise exception 'Confirme sua senha novamente para excluir a conta.'
      using errcode = '42501', hint = 'REAUTHENTICATION_REQUIRED';
  end if;

  delete from auth.users where id = requester;
end;
$$;

revoke all on function public.delete_own_account() from public, anon;
grant execute on function public.delete_own_account() to authenticated;

commit;
