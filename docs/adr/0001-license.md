# ADR 0001 — Escolha de licença open-source do PosturaLab

- **Status:** Proposto (aguardando decisão de Dev A e Dev B no repositório GitHub)
- **Data:** 2027-01-01

## Contexto
O PosturaLab é um protótipo open-source de pesquisa para medição postural 2D sem marcadores, com código próprio (Python + React/TypeScript + SQL) e uso opcional de dependências externas (MediaPipe Tasks, OpenCV, Supabase).

## Opções
1. **MIT** — Máxima simplicidade, amplamente adotada em pesquisa acadêmica e projetos open-source; exige apenas preservação do aviso de copyright e isenção de responsabilidade.
2. **Apache-2.0** — Permissiva como MIT, mas inclui concessão expressa de licença de patente e exige registro de alterações em arquivos modificados.

## Recomendação
- Se o foco for simplicidade e rápida adoção em laboratórios/comunidade: **`MIT`**.
- Se houver previsão de contribuições corporativas ou preocupação com patentes: **`Apache-2.0`**.

## Ação para fechar este ADR
1. Escolher uma das duas opções.
2. Adicionar o arquivo `LICENSE` na raiz do repositório.
3. Atualizar `Status` acima para `Aceito`.
