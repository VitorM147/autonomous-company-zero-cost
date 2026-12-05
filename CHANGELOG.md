# Changelog

## Não publicado

### Segurança e operação

- O processo recusa token e senha padrão. O compose exige `.env`. `scripts/generate_env.py` grava valores aleatórios.
- Páginas internas e `GET /api/office` exigem o token do presidente. `GET /health` continua público. `POST /tick` aceita `Authorization: Bearer` ou o campo `token`.
- Dependências pinadas com hash. CI e Dockerfile instalam com `--require-hashes`.
- `COMPANY_OS_PROVIDER_MODE` é obrigatório. Em `mock`, a saída leva `[SIMULADO]` e não é entrega comercial.
- `COMPANY_OS_WORKER=1` percorre a fila no mesmo processo, com parada e um lock de sessão no Postgres.
- O CI roda gitleaks 8.30.1 no histórico. A única marcação foi uma string sintética de teste, não uma credencial.

### Histórico

O commit `bb6a6b8` (`Registra a falha de acesso ao enviar o histórico para o GitHub.`) descreve uma falha de push que não corresponde mais ao repositório. Essa mensagem ficou obsoleta. O `main` não foi reescrito e ninguém fez force-push para corrigi-la.

## 0.1.0

Control plane inicial, em `319539d`.
