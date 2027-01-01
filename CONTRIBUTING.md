# Como contribuir

## Regras

1. **Sem dados reais no Git:** nada de fotos, vídeos, medidas ou pontos de pessoas, nem pesos de modelos
   (`.task`, `.tflite`). Use só dados sintéticos.
2. **Sem segredos:** nunca envie arquivos `.env`, senhas ou chaves `secret` e `service_role`.
3. **Sem diagnóstico:** textos neutros, em pt-BR, sem "normal", "alterado" ou verde e vermelho.
4. **Contrato primeiro:** uma mudança de campo começa em `contracts/assessment-view.v1.schema.json`, com fixtures, e
   exige uma nova migração em `supabase/migrations/`. Não edite migrações já aplicadas.
5. **Sem número inventado:** ICC, MDC₉₅ e metas só aparecem como resultado depois da coleta real.

## Pull request

1. Crie uma branch curta a partir da `main` (`feat/...`, `fix/...`, `docs/...`).
2. Teste toda mudança de comportamento e rode os testes da parte alterada:

   ```bash
   cd analyzer-local && ruff check src tests && python -m unittest discover -s tests
   PYTHONPATH=benchmarks/scripts python -m unittest discover -s benchmarks/tests   # na raiz
   cd web/app && npm test && npm run build
   ```

3. Use mensagens como `feat: ...`, `fix: ...` ou `docs: ...`.
4. Espere a CI ficar verde. Entrar na `main` publica o site.
