# Checklist de Segurança, Privacidade (LGPD) e Acessibilidade (`PL-19`)

Revisão obrigatória antes de publicar qualquer ambiente conectado ao Supabase/Vercel.

## 1. Privacidade e minimização de dados (LGPD)
- [ ] Nenhuma imagem, vídeo ou frame bruto é salvo em disco por padrão ou enviado ao servidor.
- [ ] O payload `AssessmentView v1` não contém `image_base64`, `video_url`, `storage_path`, nome completo ou CPF.
- [ ] `user_id` nunca é aceito no payload do cliente; sempre deriva de `auth.uid()` na sessão autenticada.
- [x] Exportações locais (JSON/CSV) e exclusão de conta/avaliações em cascata estão documentadas e testadas.
- [x] Política explícita de protótipo de pesquisa não diagnóstico exibida na interface.

## 2. Banco de dados, Auth e RLS (Supabase)
- [x] `supabase/migrations/20270101000000_init_posturalab.sql` aplicada em instância limpa (`supabase db reset`).
- [x] `supabase/tests/rls_smoke_test.sql` executado sem erros (`anon` bloqueado, A isolado de B).
- [ ] `service_role` key nunca aparece no código de `web/` ou no repositório Git.
- [x] Limite de payload (`<= 65536` bytes) e imutabilidade de `assessment_views` verificados.
- [ ] Autenticação com e-mail verificado e sem senhas passadas por argumento de CLI.

## 3. Segurança do repositório e CI
- [ ] 2FA ativo nas contas GitHub dos mantenedores.
- [ ] Branch `main` protegida exigindo CI verde (`python-ci.yml` e `web-ci.yml`).
- [ ] Nenhum peso de modelo (`.task`, `.pt`, `.onnx`) ou arquivo `.env` versionado no Git.
- [ ] Licença escolhida e registrada em `docs/adr/0001-license.md`.

## 4. Acessibilidade (a11y)
- [ ] Todos os botões e seletor de arquivo navegáveis apenas por teclado (`Tab` / `Enter` / `Espaço`).
- [ ] Contraste >= 4.5:1 entre texto e fundo (`#F2EFE9` / `#9AA0A6` sobre `#0E1012` / `#16191D`).
- [x] `SkeletonViewer` possui `role="img"` e `aria-label` descritivo em português.
- [ ] Nenhuma informação depende exclusivamente de cor (estados sempre têm texto explícito).
