# Estúdio autônomo, custo adicional zero

Control plane para uma empresa digital operada por agentes, no computador do presidente Vitor Moreira Dos Santos. O presidente decide por último. O custo que este repositório acrescenta é R$ 0, se ninguém ligar chave de API, crédito ou servidor pago.

O container define `COMPANY_OS_PROVIDER_MODE=mock` de propósito. Nesse modo a fila, a aprovação e o escritório funcionam, e cada saída de provedor leva a marca `[SIMULADO]`. Isso não é trabalho de um modelo nem entrega comercial. Não há modo implícito: se a variável faltar ou for outra palavra, o processo não sobe. Trabalho de modelo só acontece no host, com `subscription`, o login que já existe, e nunca com chave de API. Com `COMPANY_OS_WORKER=1` (o padrão do container) o mesmo processo percorre a fila a cada `COMPANY_OS_POLL_SECONDS`. Sem essa variável em `1`, a fila só anda com `POST /tick`.

## O que está no ar

[Escritório local](http://127.0.0.1:8741) quando `./scripts/start.sh` terminou. Não há token nem senha padrão. `python3 scripts/generate_env.py` escreve um `.env` com valores aleatórios. O processo recusa placeholder e senha conhecida, salvo `COMPANY_OS_DEV_MODE=1` na suíte de testes.

O navegador entra em `/login`. O token fica num cookie HttpOnly com SameSite=Strict. `GET /health` é público. As outras páginas, sem sessão, redirecionam para o login. `GET /api/office` responde 401. Um script chama `POST /tick` com `Authorization: Bearer` ou com o campo de formulário `token`.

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
python3 -m pip install --require-hashes -r requirements.txt
# Postgres de teste em 127.0.0.1:54329, banco companyos_test, senha company.
# COMPANY_OS_DEV_MODE=1 aceita esse banco e o token de teste. Não use isso no compose.
export COMPANY_OS_DEV_MODE=1
export COMPANY_OS_OWNER_TOKEN=test-owner-token
export COMPANY_OS_PROVIDER_MODE=mock
export DATABASE_URL=postgresql+psycopg://company:company@127.0.0.1:54329/companyos_test
python3 -m pytest -q
```

O workflow está em `.github/workflows/test.yml`. Ele não chama modelo. CI e o Dockerfile instalam `requirements.txt` com `--require-hashes`. Os mínimos diretos estão em `requirements.in`. Para atualizar o lock:

```bash
python3 -m pip install pip-tools
pip-compile --generate-hashes --output-file=requirements.txt requirements.in
```

O Dependabot (`.github/dependabot.yml`) abre atualização semanal de pip, Actions e da imagem Docker. Isso não adiciona custo: é o atualizador gratuito do GitHub, e o pytest que o PR dispara é o mesmo workflow.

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
| `CHANGELOG.md` | O que mudou, e a nota sobre o commit `bb6a6b8` |
| `CONTRIBUTING.md` | Commits, lock de dependências, testes |

## O que não fazer

Não definir `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `CODEX_API_KEY` nem `XAI_API_KEY`. Não copiar `auth.json` para o git. Não tratar o experimento `comercial-01` como mercado: ele não tem pesquisa.
