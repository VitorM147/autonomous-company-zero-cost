# Operação

## Subir e parar

```bash
./scripts/start.sh    # Postgres e app em modo mock
./scripts/stop.sh     # para os containers e guarda o volume
```

Escritório: http://127.0.0.1:8741 . Banco: `127.0.0.1:54329`, usuário `company`, banco `companyos`. A senha é `POSTGRES_PASSWORD` no `.env`, gerada por `python3 scripts/generate_env.py`. O compose não sobe se essa variável ou `COMPANY_OS_OWNER_TOKEN` faltarem.

O compose usa a rede do host Linux e escuta só em `127.0.0.1`. No Windows, use Docker Engine dentro do WSL. Se a porta 54329 ou 8741 estiver ocupada, pare o outro processo antes.

O app do container está em modo `mock` explícito. A página e o `GET /health` dizem `simulado`. Texto de provedor nesse modo começa com `[SIMULADO]` e não é entrega comercial. Sem `COMPANY_OS_PROVIDER_MODE=mock` ou `subscription`, o processo recusa subir. Sem tarefa, não chama modelo.

`COMPANY_OS_WORKER=1` sobe um laço no mesmo processo. O intervalo é `COMPANY_OS_POLL_SECONDS` (padrão 5). O compose e o Dockerfile ligam esse laço. `0` deixa a fila parada até um `POST /tick`. Na parada do processo o laço termina e solta o lock. Um segundo processo não processa a fila enquanto o primeiro segura o lock do Postgres (`pg_try_advisory_lock`). `POST /tick` ainda pode correr ao lado: a tarefa é reservada com `FOR UPDATE SKIP LOCKED`, então os dois não pegam a mesma linha.

## Codex e Claude no host

Pare o app do container para não haver dois motores no mesmo banco:

```bash
docker compose stop app
```

No WSL, com o Postgres ainda no ar:

```bash
set -a
# shellcheck disable=SC1091
source .env
set +a
export DATABASE_URL="postgresql+psycopg://company:${POSTGRES_PASSWORD}@127.0.0.1:54329/companyos"
export COMPANY_OS_PROVIDER_MODE=subscription
export COMPANY_OS_WORKER=1
export COMPANY_OS_HOST=127.0.0.1
unset COMPANY_OS_DEV_MODE
unset ANTHROPIC_API_KEY OPENAI_API_KEY CODEX_API_KEY XAI_API_KEY
python3 -m company_os
```

O token é o do `.env`. Não reuse `local-owner-token`: o processo recusa esse texto.

Antes disso, uma vez, no mesmo usuário do WSL:

```bash
codex login --device-auth
claude login
```

Se o Claude oferecer crédito de API, recuse. Confira com `claude` que não há chave no ambiente. Esta VM não fez esses logins.

Troca com o Grok: o motor escreve `exchange/grok/inbox/<id>.md`. A resposta volta em `outbox/<id>.md`. Formato em `exchange/grok/TASK_FORMAT.md`. Não há chamada HTTP.

## Cota

Se o CLI devolver texto de limite, o provedor fica pausado e a tarefa volta para a fila sem consumir a tentativa de falha. Quando a franquia voltar, o presidente retoma pelo banco (`resume_provider`) ou espera `paused_until`. O padrão de pausa é uma hora. Isso não consulta o relógio real da OpenAI ou da Anthropic: esta VM não tem essa sessão.

O teto local é 6 execuções de provedor por hora e concorrência 1. Passou disso, a tarefa espera. Não é a franquia do plano. É o freio do estúdio.

## Reinício e backup

```bash
./scripts/backup.sh
CONFIRM=yes ./scripts/restore.sh backups/companyos-STAMP.sql
./scripts/verify_persistence.sh
```

`backup.sh` gera `pg_dump` e um manifesto dos arquivos versionados. Não copia `.env`, salvo `--include-env`. A pasta `backups/` não entra no git.

Depois de reiniciar o Postgres, o app em modo host reconecta. Foi o que o script de persistência fez nesta sessão: a linha de prova voltou e o health respondeu de novo.

## PC desligado

Não há 24 horas sem pagar VPS e sem violar as restrições. Com o PC desligado, o agente para. O git continua com o código e com o que tiver sido commitado de propósito. GitHub Actions pode rodar o pytest. Ele não acorda o Windows e não chama modelo.

Estratégia honesta: deixar o PC ligado quando houver fila, na tomada, com o WSL acordado. Se isso não for possível, a operação fica suspensa. Oracle Always Free não é o padrão: pede cartão, pode não ter capacidade e pode recolher instância ociosa. Não coloque `auth.json` lá.

## Autenticação

Abra http://127.0.0.1:8741/login e cole o `COMPANY_OS_OWNER_TOKEN` do `.env`. O cookie é HttpOnly e SameSite=Strict. No loopback HTTP ele não leva a marca Secure; ligue `COMPANY_OS_COOKIE_SECURE=1` só se houver HTTPS. Formulários do escritório mandam `csrf_token`. Sem esse campo, um POST que só tem o cookie responde 403.

`GET /health` continua sem autenticação. As outras páginas redirecionam para `/login`. `GET /api/office` responde 401.

O tick externo não precisa de cookie:

```bash
curl -sS -D- -o /dev/null -X POST http://127.0.0.1:8741/tick \
  -H "Authorization: Bearer ${COMPANY_OS_OWNER_TOKEN}"
```

O campo antigo também vale:

```bash
curl -sS -D- -o /dev/null -X POST http://127.0.0.1:8741/tick \
  -d "token=${COMPANY_OS_OWNER_TOKEN}"
```

Token certo: 303. Token errado ou ausente: 401.

## Suspensão

No escritório, “Suspender operação” usa a sessão já aberta e impede novo tick de pegar tarefa. Não apaga o banco.

## Quando algo falhar

1. `./scripts/inspect.sh` e o log `docker compose logs app`.
2. Se o health não responder, `docker compose ps` e `curl -sv http://127.0.0.1:8741/health`.
3. Tarefa `blocked` está na auditoria, com o motivo. Corrija e crie outra. Não aumente tentativa no escuro.
4. Chave de API no ambiente faz o adaptador bloquear a chamada de propósito.
