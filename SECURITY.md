# Segurança

## Relatar uma falha

Não publique os detalhes em uma issue. Use **Security → Report a vulnerability** neste repositório. Se a opção não
aparecer, abra uma issue pedindo um contato privado, sem descrever a falha.

Não envie dados de outras pessoas, senhas nem chaves no relato.

## Como o projeto protege os dados

- A imagem é processada no computador de quem mede. Fotos e vídeos não são gravados nem enviados.
- O site e o comando `posturalab upload` enviam só o JSON do contrato, que recusa qualquer campo desconhecido. O banco
  confere de novo, com limite de 64 KiB por captura.
- Cada conta acessa só as próprias avaliações, por regras do banco (Row Level Security).
- Só a chave pública do Supabase fica no cliente. Chaves `secret` e `service_role` nunca entram aqui.
- Os arquivos CSV exportados não executam fórmulas ao abrir em planilhas.

Pontos ainda abertos: [`docs/security-and-lgpd-checklist.md`](docs/security-and-lgpd-checklist.md).
