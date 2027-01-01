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

Para usar a webcam, baixe os modelos como em [Real capture](README.md#real-capture-webcam-or-image).

## Enviar para a sua conta

O arquivo pode ser importado no site ou enviado pelo terminal. A senha é pedida na hora e não fica salva.

```bash
export AXIORA_URL=https://<projeto>.supabase.co   # mesmo valor de VITE_SUPABASE_URL
export AXIORA_KEY=sb_publishable_...              # chave pública, nunca a secret
posturalab upload local-output/frontal-1.json --new "P01, sessão 1"
```

Para somar capturas a uma avaliação que já existe, troque `--new` por `--assessment <endereço dela no site>`.

[Como contribuir](CONTRIBUTING.md) · [Segurança](SECURITY.md)
