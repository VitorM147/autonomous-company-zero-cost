# Contribuir

## Commits

Um assunto por commit. A mensagem diz o que mudou, em português, sem narrar uma falha transitória de push, de CI ou de rede.

O commit `bb6a6b8` descreveu uma falha de push que deixou de ser verdade. Não reescreva `main` para trocar essa mensagem. Não use force-push em `main`.

Não commite `.env`, token, `auth.json`, dump ou chave. O CI roda o gitleaks no histórico inteiro.

## Dependências

Edite `requirements.in`. Depois:

```bash
python3 -m pip install pip-tools
pip-compile --generate-hashes --output-file=requirements.txt requirements.in
```

Não edite `requirements.txt` à mão. CI e Dockerfile instalam com `pip install --require-hashes -r requirements.txt`.

## Testes

`COMPANY_OS_DEV_MODE=1` existe só para a suíte. Sem essa variável o token de teste e a senha `company` não sobem o processo.

```bash
export COMPANY_OS_DEV_MODE=1
export COMPANY_OS_OWNER_TOKEN=test-owner-token
export COMPANY_OS_PROVIDER_MODE=mock
export DATABASE_URL=postgresql+psycopg://company:company@127.0.0.1:54329/companyos_test
python3 -m pip install --require-hashes -r requirements.txt
python3 -m pytest -q
```

`COMPANY_OS_PROVIDER_MODE` tem de ser `mock` ou `subscription`. Não há modo implícito.

## Fora de um pull request casual

`company_os/policy.py` muda por commit revisado, não por rota. Agente não altera a própria permissão. Não acrescentar chave de API, VPS ou dependência paga.
