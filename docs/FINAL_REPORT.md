# Relatório final

Data da verificação nesta sessão: 5 de dezembro de 2026.

## Decisão

Arquitetura híbrida. O computador do presidente executa. O Postgres e o motor ficam no Docker do WSL, em loopback. O Git guarda código e conhecimento. GitHub Actions roda o teste, sem modelo. Quando o PC desliga, o agente para. Não há 24 horas de graça sem VPS pago, e a nuvem gratuita não recebe o login do Codex nem do Claude Code.

O Paperclip cabe como painel (organograma, batimento, adaptadores `claude_local` e `codex_local`), no commit `83f10b968dba1cb0300f216cabce3a5924f5d3c8`. Não é o processo testado: não cobre a régua de aprovação, o caixa em três colunas nem a troca por arquivo com o Grok, e a imagem não foi construída aqui.

Contingência: pausar, em vez de abrir servidor pago ou copiar `auth.json` para uma VM. Oracle Always Free fica só documentada.

## Ferramentas que ficam

- Este motor, em Python, com Postgres 16.
- Modo `mock` no container e nos testes.
- Codex CLI e Claude Code no host, quando o presidente fizer login. O adaptador recusa chave de API.
- Arquivo em `exchange/grok/` para o bot. Sem API da xAI.
- GitHub para o código e para o workflow de teste.

## Ferramentas que não entram como base

Paperclip como processo obrigatório, Habblaud como prova de trabalho, CrewAI, LangGraph, AutoGen (repositório arquivado), n8n, Ollama como caminho principal, Oracle, Google Cloud, Workers, Spaces, Supabase e qualquer API paga. O detalhe e a fonte estão em `docs/research/TOOLS.md`.

## Custo

R$ 0 adicionais por mês, nas condições de `COSTS.md`. As assinaturas que já existem não foram medidas de novo e não são compra nova.

## O que os testes fizeram

`python3 -m pytest -q` contra o Postgres em `127.0.0.1:54329`, banco `companyos_test`, provedor mock. Resultado: **27 passed**, 2 warnings (depreciação do OpenTelemetry dentro do FastAPI e aviso do Starlette sobre `httpx`). Nenhum teste falhou.

Passaram:

- repasse de tarefa do CEO para o CTO, com duas linhas em `runs`
- falha registrada, reencaminhamento e bloqueio após o máximo de tentativas
- execução interrompida recuperada pelo limite de tempo
- cota pausa o provedor; a tarefa seguinte não chama o mock até a retomada
- provedor reserva quando o primário está pausado
- limite de 6 por hora, aqui forçado a 1, não chama o mock de novo
- gasto vermelho não cria `runs` até o presidente aprovar
- mudar o texto depois da aprovação reabre a decisão
- publicação amarela espera o canal; a segunda no mesmo canal segue
- tick com fila vazia não chama provedor
- delegação além da profundidade bloqueia
- relatório determinístico não chama provedor
- texto não confiável não entra no prompt de sistema
- agente não muda permissão; skill aprovada não altera `policy.py`
- troca Grok é arquivo, sem HTTP
- argv do Claude não leva `--bare`; argv do Codex não leva acesso total
- `ANTHROPIC_API_KEY` bloqueia a chamada
- a linha continua visível numa sessão nova
- `/health` e o escritório com 13 agentes sem execução prévia no teste
- plugin com permissão `spending` é recusado; plugin seguro instala para o presidente e não para o agente
- recebido, pendente e projeção não se somam
- doze critérios, nota fora de 0–10 recusada
- reinvestimento abaixo de R$ 2.000 recebidos no mês não abre proposta; acima disso abre aprovação e não executa
- sexto experimento concorrente recusado; template não conta
- sinal de morte recomenda, não fecha e não gasta
- comitê cria seis tarefas e o CEO só consolida depois dos cinco pareceres

Compose, nesta VM:

- `docker compose up -d --wait` ficou com Postgres e app `healthy`
- `GET /health` devolveu `{"ok":true,"provider_mode":"mock","database":"up"}`
- uma tarefa verde `Nota interna` completou pelo mock; uma tarefa vermelha `Nao pagar` ficou em `waiting_approval` e o tick não a executou
- `./scripts/verify_persistence.sh` imprimiu `OK persistência: sobreviveu ao restart`
- depois do restart do Postgres, `/health` respondeu de novo e `Nota interna` continuava na lista

Navegador, em janela de desktop, nas cinco rotas: HTTP 200, em português, com os 13 cartões, a nota de que não há animação, o placeholder sem pontuação e as três colunas de caixa em R$ 0,00. Viewport estreito não foi exercitado. O CSS tem uma quebra em 720 px; isso não foi visto no navegador.

## O que não foi verificado

- Login do Codex e do Claude Code, e qualquer execução real desses CLIs. Não estão nesta VM.
- O bot do Grok lendo a pasta. O teste só escreveu e leu arquivo local.
- Build ou batimento do Paperclip. Habblaud não foi iniciado.
- O PC Windows do presidente, inclusive WSL2 e Docker lá.
- O workflow no GitHub. O arquivo existe; a corrida no GitHub depende do push e da conta.
- Conta na Oracle, no Google, na Cloudflare, no Hugging Face ou no Supabase.
- Instalação ou execução dos quatro repositórios de skill. Foram lidos pela API e por arquivos pontuais, e não rodaram.
- Franquia numérica real do ChatGPT Plus e do Claude Pro nesta conta. As páginas não dão um número fixo de mensagens.

## Limitações

O modo assinatura precisa do binário e do login no mesmo usuário que roda o motor. O container de propósito não carrega isso. Concorrência máxima do código é 2; o padrão é 1. Não existe 24 horas com o PC desligado dentro das regras. O experimento inicial não é mercado.

## Como operar

`RUNBOOK.md`. Resumo da época: `./scripts/start.sh` e abrir http://127.0.0.1:8741 . O token de exemplo `local-owner-token` foi removido; o processo agora recusa placeholder. Gere `.env` com `python3 scripts/generate_env.py`.

## Push para o GitHub

Nota posterior: o commit `bb6a6b8` registrou a falha abaixo, e essa mensagem não descreve mais o repositório. O `main` não foi reescrito. Veja `CHANGELOG.md`. O parágrafo seguinte é o registro da sessão, não a instrução atual.

O histórico foi enviado ao remoto de trabalho desta sessão. O push para `https://github.com/VitorM147/autonomous-company-zero-cost` (`main`) não entrou. O Git parou com:

```
fatal: could not read Username for 'https://github.com': No such device or address
```

Não houve segunda tentativa com outro token ou outro protocolo. O remoto `github` ficou configurado com essa URL. Quem tiver a conta pode enviar com `git push github HEAD:main`.

## Próximos passos do presidente

1. No PowerShell de administrador: `wsl --install`, reiniciar, e conferir com `wsl -l -v` se a distro está em WSL 2.
2. Publicar este histórico em `https://github.com/VitorM147/autonomous-company-zero-cost` (`git push github HEAD:main` a partir de um login seu). O push feito daqui falhou com o erro acima. Dentro do Ubuntu, instalar o Docker Engine e clonar esse repositório depois que o `main` existir lá.
3. Rodar `./scripts/inspect.sh` e `scripts/inspect.ps1` no Windows. Os dois só relatam o que existe.
4. `./scripts/install.sh` e `./scripts/start.sh`. Abrir http://127.0.0.1:8741 e trocar `COMPANY_OS_OWNER_TOKEN` no `.env`.
5. `codex login --device-auth` e `claude login`, sem definir chave de API e sem aceitar crédito de uso.
6. Parar o app do container (`docker compose stop app`) e subir o motor no host com `COMPANY_OS_PROVIDER_MODE=subscription`, como no `RUNBOOK.md`.
7. Se o repositório for privado, colocar orçamento do Actions com parada em zero se houver cartão na conta.
8. Substituir o placeholder `comercial-01` por uma oportunidade com fonte antes de qualquer comitê. Não tratar lead como receita.

## Expansão até dez agentes trabalhando

Os treze papéis já estão cadastrados. “Dez trabalhando” significa até dez com fila, não dez modelos ao mesmo tempo. A concorrência continua 1 ou 2. O resto espera. Só se aumenta depois de uma semana com a franquia real observada, e ainda sem chave de API.

## 24 horas

PC ligado, na tomada, WSL acordado, Postgres no Docker, motor no host em modo assinatura quando houver login. Sem fila, o processo não chama modelo. PC desligado: parado, com o git de histórico. Actions não substitui o PC.
