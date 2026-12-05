# Segurança

O presidente é a autoridade final. Agente não muda a própria permissão, a regra financeira nem este arquivo por uma rota de execução.

## Privilégio

- Verde: pesquisa, planejamento, desenvolvimento interno, teste, documentação, relatório determinístico.
- Amarelo: publicar, mensagem comercial, mudança de repositório, deploy, suporte. Exige autorização inicial daquele canal e daquele tipo de ação.
- Vermelho: gasto, contrato, movimento de dinheiro, reinvestimento, dado sensível, obrigação legal, mudança irreversível. Cada uma espera decisão explícita. Editar o material depois da aprovação reabre a decisão.

A rota `POST /api/governance/financial-rules` responde 403 para qualquer um, inclusive o presidente. A constante mora em `company_os/policy.py` e muda por commit.

## Segredo

Não commitar `.env`, `auth.json`, chave, cookie ou dump com dado de cliente. O `.gitignore` cobre o óbvio. Backup não copia `.env` salvo `--include-env`, e essa cópia fica em `backups/`, também ignorada.

Não há segredo padrão utilizável. `COMPANY_OS_OWNER_TOKEN` e a senha em `DATABASE_URL` são obrigatórios. Token com menos de 24 caracteres, placeholder (`local-owner-token`, `test-owner-token`, texto do `.env.example`) ou senha `company` impedem a subida. A exceção é `COMPANY_OS_DEV_MODE=1`, só para a suíte de testes. O compose exige `${POSTGRES_PASSWORD:?}` e `${COMPANY_OS_OWNER_TOKEN:?}`. Gere os dois com `python3 scripts/generate_env.py` (`openssl rand -base64 32` também serve). Os scripts de backup leem a senha de dentro do container, não um valor fixo.

O Postgres do compose escuta em `127.0.0.1:54329`. O escritório escuta em `127.0.0.1:8741`. Não publique essas portas no roteador.

`GET /health` e os arquivos em `/static` são públicos. Toda página e `GET /api/office` exigem o token do presidente. O navegador recebe o cookie `company_os_session` (HttpOnly, SameSite=Strict, sete dias) em `POST /login`. A comparação usa `hmac.compare_digest` sobre o SHA-256, para o tamanho do palpite não encerrar a comparação do segredo. POST feito só com esse cookie exige `csrf_token` no corpo ou o cabeçalho `X-CSRF-Token`; sem isso a resposta é 403. Cliente de script manda `Authorization: Bearer` ou o campo `token`. Token na query string não autentica. `POST /api/governance/financial-rules` continua 403 para qualquer um e não devolve dado do escritório.

## Texto de fora

Página e documento entram com a marca de não confiável. O texto vai para um bloco de dados. Não entra no prompt de sistema, não muda classe de aprovação e não concede ferramenta. Padrões de instrução são registrados como `injection_flagged`.

Saída de log passa por um redator de formatos óbvios de chave. Isso não substitui não colocar a chave no ambiente. O CLI de assinatura recebe uma lista de argumentos, nunca um shell, e o ambiente filho não leva `COMPANY_OS_OWNER_TOKEN`, `DATABASE_URL` nem chave de API. O prompt não entra na mensagem de erro quando o binário falta.

## Isolamento

Tarefa tem `project_key`. O prompt de execução leva só o projeto daquela tarefa. Plugin com permissão vermelha é recusado. Instalar plugin não executa comando do manifesto: o campo `runs_commands` do plugin incluso é `false`, e o código não chama shell a partir do JSON.

## Auditoria

`task_events` guarda criação, aprovação, falha, reencaminhamento, cota, escalada e mudança de permissão. O escritório mostra o que está nessas tabelas.

## Varredura de segredo

`gitleaks` 8.30.1 (`gitleaks detect --source . --redact`) leu o histórico. Não achou credencial real. As únicas ocorrências de `sk-`, `AKIA`, `xai-` e `BEGIN PRIVATE KEY` estão em `company_os/injection.py`, como padrões do redator, não como segredo. `local-owner-token` e a senha `company` existem em commits antigos como placeholder de desenvolvimento; não são credencial real, e o processo agora os recusa fora de `COMPANY_OS_DEV_MODE=1`. A regra `generic-api-key` apontou uma string sintética em `tests/test_config.py` (token e senha de teste, o mesmo valor, entropia alta de propósito). Não é segredo de serviço. `.gitleaks.toml` ignora essa string, e o teste passou a usar uma frase. O job `secrets` em `.github/workflows/test.yml` repete a varredura, com o histórico completo e esse config, em push e pull request. O binário é o release MIT, sem licença paga.

## O que este arquivo não faz

Não substitui advogado, não revisa o ToS do provedor além do que está em `docs/research/TOOLS.md`, e não impede o presidente de colar um token num arquivo e dar commit. O script de inspeção avisa se vir chave de API no ambiente.
