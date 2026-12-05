# Troca com o Grok

O bot do Grok não é uma API gratuita. Este estúdio não chama `api.x.ai`. A tarefa é um arquivo.

## Inbox

`exchange/grok/inbox/<task_id>.md`

```markdown
---
task_id: uuid
agent_id: market_researcher
action_type: research
project_key: default
status: pending
---

# Tarefa para o Grok

Texto da tarefa. Conteúdo de web continua marcado como não confiável.
```

## Outbox

O presidente, ou o bot se ele tiver acesso a esta pasta, responde em `exchange/grok/outbox/<task_id>.md` com `status: done` e o mesmo `task_id`. O próximo tick lê o arquivo, completa a tarefa e move o arquivo para `processed/`.

Não coloque chave, cookie ou `auth.json` nesses arquivos. A pasta de trabalho não deve ir para um remoto público se o conteúdo for comercial sensível: o gitignore já deixa os markdown de inbox, outbox e processed de fora.
