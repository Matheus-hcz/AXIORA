# Resultado: <título> (modelo)

Copie este arquivo para `benchmarks/results/<data>-<assunto>.md`. Publique só agregados de dados reais: nada de fotos,
coordenadas, arquivos por pessoa ou nomes. Apague as seções que não foram medidas; não preencha com estimativas.

## Condições

- **Data e protocolo:** `AAAA-MM-DD`, `static-1.0`
- **Computador e sistema:**
- **Câmera, resolução, distância e altura:**
- **Detector, modelo e versão do motor:**
- **Amostra:** `n` pessoas × `k` capturas por vista; excluídas e motivo

## Repetibilidade

Saída de `repeatability_report.py`, sem editar os números. ICC só com amostra suficiente e com IC 95%.

## Erro da calibração (V2)

| Condição | Tamanho real (cm) | Medido (cm) | Erro relativo |
|---|---:|---:|---:|

## Concordância com a referência (V3)

| Métrica | Vista | Viés (IC 95%) | MAE | RMSE | Limites de concordância (IC 95%) |
|---|---|---:|---:|---:|---:|

## Tempo de processamento

Saída de `run_benchmark.py`.

## Falhas e limites

- Capturas rejeitadas ou refeitas, por motivo:
- Desvios do protocolo:

Confira o checklist GRRAS em `docs/validation-protocol.md`, §5.
