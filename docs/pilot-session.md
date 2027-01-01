# Ficha da coleta piloto

Passo a passo de uma sessão. As regras e os critérios estão em [`validation-protocol.md`](validation-protocol.md); em
caso de dúvida, vale o protocolo. Voluntários de fora precisam assinar o termo de consentimento antes de começar.

## 1. Montar

- [ ] Câmera em tripé, nivelada, na altura do quadril (1,10 a 1,30 m), a 2,5–3,0 m da pessoa.
- [ ] Posição dos pés marcada no chão com fita.
- [ ] Corpo inteiro no quadro, com folga em volta, e só uma pessoa na cena.
- [ ] Luz de frente, sem contraluz. Roupa justa.
- [ ] Para medir em cm: régua ou bastão de pelo menos 40 cm ao lado da pessoa, à mesma distância da câmera.

## 2. Capturar

Na pasta `analyzer-local`, com uma subpasta por pessoa e um código no lugar do nome:

```bash
posturalab capture --webcam --view frontal --delay 10 --reference-cm 100 --out local-output/pilot/P01/frontal-1.json
```

- [ ] 3 capturas de cada vista: `frontal`, `lateral_right` e `lateral_left`.
- [ ] Entre uma e outra, a pessoa **sai da marca e volta**. Capturas seguidas sem sair não medem o reposicionamento.
- [ ] Tentativas rejeitadas anotadas na tabela: elas não deixam arquivo.

| Pessoa | Vista | Nº | Arquivo | Distância (m) | Altura da câmera (m) | Resultado (aceita, refazer, rejeitada) | Observações |
|---|---|---:|---|---:|---:|---|---|
| P01 | frontal | 1 | | | | | |
| P01 | frontal | 2 | | | | | |
| P01 | frontal | 3 | | | | | |

## 3. Processar

```bash
python ../benchmarks/scripts/repeatability_report.py local-output/pilot
posturalab export local-output/pilot --out local-output/pilot.csv
```

## 4. Encerrar

- [ ] Ficha e capturas guardadas só no computador. `local-output/` fica fora do Git.
- [ ] Nenhuma foto ou vídeo da sessão no Git ou em pasta compartilhada.
- [ ] Resultados agregados em `benchmarks/results/`, a partir do [`TEMPLATE.md`](../benchmarks/results/TEMPLATE.md).
