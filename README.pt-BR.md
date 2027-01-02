![AXIORA](brand/logo/axiora-wordmark-dark.jpg)

# AXIORA

**Intelligence in every movement.** · [English](README.md) · [Site](https://axiora-lac.vercel.app)

Medição postural 2D sem marcadores, com processamento local, para pesquisa em biomecânica.

> Protótipo de pesquisa. **Não** é um dispositivo médico e não faz diagnóstico. Ainda não há resultado de validação.

## O que tem aqui

- **`analyzer-local/`**: analisador em Python (webcam ou imagem). Gera um JSON com pontos e medidas; a imagem não sai do computador.
- **`web/app/`**: site (React e Supabase) com esqueleto, comparação, histórico e exportação em JSON, CSV e PDF.
- **`contracts/`**: o formato do JSON, usado pelo analisador, pelo site e pelo banco.
- **`supabase/`**: banco com acesso isolado por conta e testes.
- **`benchmarks/`**: scripts de repetibilidade, estatística e tempo de processamento.
- **`brand/`**: identidade visual.
- **`docs/`**: catálogo de medidas, limitações, protocolo e [como publicar](docs/deploy.md).

## Começar

Precisa de Python 3.11 ou mais novo.

```bash
cd analyzer-local
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
posturalab capture --synthetic --view frontal --out local-output/exemplo.json
```

No Windows (PowerShell), troque a segunda e a terceira linha por `py -m venv .venv` e `.venv\Scripts\Activate.ps1`.

Para usar a webcam:

```bash
python -m pip install -e ".[mediapipe]"
posturalab models                                             # baixa os modelos, só na primeira vez
posturalab capture --webcam --view frontal --delay 10
```

Uma janela mostra a câmera e o esqueleto, e avisa o que falta no quadro. Esc cancela.

Para medir também em centímetros, deixe uma régua ou bastão de pelo menos 40 cm ao lado da pessoa, **à mesma distância
da câmera**, e acrescente o tamanho: `--reference-cm 100`. No fim, clique nas duas pontas do objeto. A precisão dessa
escala ainda não foi validada.

## Enviar para a sua conta

O arquivo pode ser importado no site ou enviado pelo terminal. A senha é pedida na hora e não fica salva.

```bash
posturalab upload local-output/frontal-1.json --new "P01, sessão 1" \
  --url https://<projeto>.supabase.co --key sb_publishable_...
```

Use a chave pública, nunca a secreta. A página de cada avaliação mostra esse comando já preenchido.

Para somar capturas a uma avaliação que já existe, troque `--new` por `--assessment <endereço dela no site>`.

[Como contribuir](CONTRIBUTING.md) · [Segurança](SECURITY.md)

## Autor

Criado por [**Matheus Henrique Cruz**](https://github.com/Matheus-hcz).

Copyright © 2027 Matheus Henrique Cruz. Distribuído sob a licença Apache-2.0.
