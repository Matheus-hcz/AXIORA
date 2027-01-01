# Como colocar o site no ar

O site é estático (Vercel) e fala direto com o Supabase, que cuida do login e do banco. Não existe
servidor próprio nem chave secreta: o navegador usa só a chave pública, e o banco aplica as regras de acesso.

## 1. Supabase

1. Crie um projeto em <https://supabase.com/dashboard>, na região **South America (São Paulo)**.
2. Aplique as migrações a partir da raiz do repositório:

   ```bash
   npx supabase@3.8.0 login
   npx supabase@3.8.0 link --project-ref <ref-do-projeto>
   npx supabase@3.8.0 db push
   ```

   Não cole SQL à mão no painel e não use `supabase config push`: `supabase/config.jsonc` é só do ambiente local.
3. Em **Authentication**, configure:
   - confirmação de e-mail ligada;
   - senha com no mínimo 8 caracteres, com letras e números;
   - login anônimo desligado.
4. Copie, nas configurações de API, a **Project URL** e a chave **publishable** (`sb_publishable_...`).

## 2. Vercel

1. Importe o repositório do GitHub e mantenha a **raiz do repositório** como Root Directory. O `vercel.json` já
   define instalação, compilação, rotas e cabeçalhos de segurança.
2. Cadastre as variáveis de ambiente antes do primeiro deploy:

   | Nome | Valor |
   |---|---|
   | `VITE_SUPABASE_URL` | Project URL |
   | `VITE_SUPABASE_PUBLISHABLE_KEY` | chave publishable |
   | `VITE_CONTACT_EMAIL` | opcional: contato mostrado na página de privacidade |

   Toda variável `VITE_` fica visível no navegador. **Nunca** cadastre aqui a chave `secret` ou `service_role`.
   Mudou uma variável, faça um novo deploy.

Sem as duas primeiras, a página inicial e a demonstração funcionam, e o login avisa que não está ligado.

## 3. Ligar os dois

No Supabase, em **Authentication → URL Configuration**:

- **Site URL**: o endereço final, por exemplo `https://axiora.vercel.app`;
- **Redirect URLs**: `https://axiora.vercel.app/**`.

Sem isso, os links de confirmação e de troca de senha abrem no lugar errado.

## 4. E-mail para cadastro aberto

O envio de e-mail embutido do Supabase serve só para testes: poucas mensagens por hora e só para membros do time do
projeto. Antes de abrir o cadastro, configure um SMTP próprio em **Authentication → Emails**.

## 5. Conferir depois do deploy

- [ ] Criar conta, confirmar pelo e-mail e entrar.
- [ ] Importar um JSON, comparar e exportar.
- [ ] Trocar a senha pelo link do e-mail.
- [ ] Entrar com uma segunda conta e abrir o endereço de uma avaliação da primeira: deve aparecer "Não encontramos isso".
- [ ] Excluir a conta de teste.
- [ ] Revisar `docs/security-and-lgpd-checklist.md`.

## Desenvolvimento local

Precisa de Node 22 e Docker.

```bash
npx supabase@3.8.0 start          # mostra a URL e a chave publishable locais
cd web/app
cp .env.example .env.local        # preencha com esses dois valores
npm ci
npm run dev                       # http://localhost:5173
```

Os e-mails locais chegam em <http://127.0.0.1:54324>.

Testes: `npm test` (unidade) e `npm run build && npm run e2e` (navegador contra o Supabase local).
