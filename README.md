# Estúdio autônomo, custo adicional zero

Control plane para uma empresa digital operada por agentes, no computador do presidente Vitor Moreira Dos Santos. O presidente decide por último. O custo que este repositório acrescenta é R$ 0, se ninguém ligar chave de API, crédito ou servidor pago.

O container sobe em modo `mock`: a fila, a aprovação e o escritório funcionam sem Codex, Claude ou Grok. Trabalho de modelo só acontece no host, com o login que já existe, e nunca com chave de API.

## O que está no ar

[Escritório local](http://127.0.0.1:8741) quando `./scripts/start.sh` terminou. Token inicial do exemplo: `local-owner-token`. Troque no `.env` antes de qualquer acesso que não seja o seu loopback.

## Subir

No WSL, com Docker Engine:

```bash
./scripts/inspect.sh
./scripts/install.sh
./scripts/start.sh
```

No Windows, o diagnóstico é `scripts/inspect.ps1`. Ele não instala nada.

Postgres em `127.0.0.1:54329`. Escritório em `127.0.0.1:8741`. Os dois escutam só o loopback.

## Teste

```bash
python3 -m pip install -r requirements.txt
# Postgres de teste em 127.0.0.1:54329, banco companyos_test
python3 -m pytest -q
```

O workflow está em `.github/workflows/test.yml`. Ele não chama modelo.

## Mapa

| Arquivo | Assunto |
| --- | --- |
| `ARCHITECTURE.md` | Por que o híbrido, e não a nuvem gratuita |
| `COSTS.md` | R$ 0 e o que faria isso deixar de ser verdade |
| `SECURITY.md` | Verde, amarelo, vermelho, segredo |
| `AGENTS.md` | Papéis e o que ninguém pode mudar |
| `RUNBOOK.md` | Operar, parar, restaurar, cota, PC desligado |
| `docs/research/TOOLS.md` | O que foi lido em 5 de dezembro de 2026 |
| `docs/FINAL_REPORT.md` | O que passou, o que não foi verificado, o próximo passo |
| `docs/ONBOARDING.md` | Entrar um canal ou um negócio já existente |

## O que não fazer

Não definir `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `CODEX_API_KEY` nem `XAI_API_KEY`. Não copiar `auth.json` para o git. Não tratar o experimento `comercial-01` como mercado: ele não tem pesquisa.
