# Ferramentas

Consulta em 5 de dezembro de 2026. Onde a frase não diz que o comando rodou aqui, ele não rodou. Contagem de estrelas, quando aparece, é o campo `stargazers_count` da API do GitHub nessa data e não entra na escolha.

## Paperclip

- Repositório: https://github.com/paperclipai/paperclip
- Documentação: https://github.com/paperclipai/paperclip/blob/master/docs/adapters/overview.md e https://github.com/paperclipai/paperclip/blob/master/doc/DOCKER.md
- Licença: MIT (arquivo `LICENSE` no commit abaixo; copyright 2025 Paperclip AI no texto cru)
- Commit da branch `master` consultado: `83f10b968dba1cb0300f216cabce3a5924f5d3c8`, 2026-12-05T00:45:34Z, mensagem `build(deps): bump actions/dependency-review-action from 5.0.0 to 5.0.1 (#22594)`
- Release mais recente na API: `v2026.1202.0`, publicada 2026-12-03
- Idioma: TypeScript. Campo `size` da API: 1.027.775 KB. Isso é tamanho do git, não RAM
- Instalação declarada no README obtido pela busca: Node.js 24.11 ou mais novo, pnpm 9.15 ou mais novo, `npx paperclipai onboard --yes`. Docker: `docker compose -f docker/docker-compose.quickstart.yml`. Não construí a imagem
- RAM e CPU: não há número oficial no trecho lido
- Custo: sem conta Paperclip. O quickstart Docker passa `OPENAI_API_KEY` e `ANTHROPIC_API_KEY`. Chave é cobrança de API, não a assinatura
- Adaptadores listados na documentação: `claude_local`, `codex_local`, e outros (Gemini, OpenCode, processo, HTTP). Cabe em organograma, meta, tarefa, orçamento, aprovação e batimento
- 24 horas: só se o processo ficar de pé. Não é hospedagem mágica
- Contra neste estúdio: não tem a régua verde/amarela/vermelha, as três colunas de dinheiro, a troca por arquivo com o Grok nem a trava de skill. Exige Node recente. Sem o login do presidente o batimento não trabalha
- Decisão: não é o processo dos testes. Pode, depois, receber batimento por HTTP no mesmo PC, sem chave no ambiente

## Habblaud

- O nome existe. Não era só erro de grafia
- Repositório: https://github.com/marmottajr/habblaud
- Site: https://habblaud.com/
- Licença: MIT. Commit `5ea66edf8ae1eb6f65ba3f555723188e62981a37`, 2026-12-04T13:35:53Z
- TypeScript, com `docker-compose.yml` e `Dockerfile` na raiz. Não subi
- O README descreve escritório em pixel para sessões locais de Claude Code e Codex, lendo arquivos que o CLI já grava, sem enviar credencial para fora. Também descreve vida social (futebol, videogame, pingue-pongue) que não é evidência de trabalho
- RAM: não copiei um requisito oficial
- Decisão: não é a fonte da verdade. O escritório deste repositório lê o Postgres e não anima. Habblaud pode ser um visor opcional no PC, com essa ressalva

## Codex CLI

- Produto da OpenAI, incluso nos planos ChatGPT, com limite que a ajuda diz variar por plano. Não há, na página lida, um número fixo de mensagens do Plus
- Ajuda: https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan (a busca mostrou “Updated: 18 hours ago” em relação a 5 de dezembro de 2026)
- Preço do produto: https://chatgpt.com/codex/pricing/
- Login: https://learn.chatgpt.com/docs/auth — navegador, ou `codex login --device-auth` em máquina sem browser. O arquivo `~/.codex/auth.json` é tratado como senha
- Sem interação: https://learn.chatgpt.com/docs/non-interactive-mode — `codex exec`. O padrão é sandbox só de leitura. Escrita pede `--sandbox workspace-write`. Não usamos `danger-full-access`
- Chave `OPENAI_API_KEY` ou `CODEX_API_KEY` cobra a API, não a franquia do chat. O adaptador recusa se elas existirem
- Token de acesso de Codex, na página lida, é para Business e Enterprise, não para Plus
- 24 horas: o CLI roda enquanto a máquina e a franquia existirem. Não é um daemon na nuvem do plano Plus
- Não verificado aqui: o binário não está nesta VM e não houve login

## Claude Code

- Entra nos planos pagos. Pro, na página https://claude.com/pricing consultada nesta data: US$ 20 por mês ou US$ 17 no anual. O Claude Code divide a franquia com o chat. Não há contagem fixa de mensagens
- Login: https://code.claude.com/docs/en/authentication — Pro usa a conta claude.ai. Se `ANTHROPIC_API_KEY` estiver definida, a central de ajuda diz que o CLI usa a chave e cobra API: https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-max-or-ultra-plan
- Modo sem interface: https://code.claude.com/docs/en/headless — `claude -p`, `--allowedTools`, `--output-format`. `--bare` não usa o login da assinatura e pede chave. O adaptador não passa `--bare`
- Crédito de uso além do plano cobra à parte e pode ter recarga: https://support.claude.com/en/articles/12429409-manage-usage-credits-for-paid-claude-plans
- 24 horas: mesma restrição da máquina e da franquia de cinco horas e da semanal descritas na ajuda. Não há garantia de serviço ininterrupto nessa página
- Não verificado aqui: binário ausente, sem login

## Grok, bot e API

- Bot e chat em https://grok.com/pricing e limites em https://grok.com/help/models-and-usage/usage-limits . Plano pago de consumidor não foi tratado como API
- API: https://docs.grok.com/developers/pricing e https://docs.x.ai/developers/quickstart . O quickstart manda criar conta e carregar crédito. Preço de exemplo lido para `grok-4.7`: US$ 2 por milhão de tokens de entrada e US$ 6 de saída, abaixo de 200 mil tokens de prompt. Página de preço com “Last updated: November 25, 2026”
- Faturamento: https://docs.x.ai/console/billing (atualizada em 10 de outubro de 2026 no rodapé lido). Crédito pré-pago. Fatura mensal desligada por padrão. Com limite faturado em US$ 0, a requisição é recusada quando o crédito acaba. Auto top-up existe e compra mais crédito. Não ligar
- Não há faixa gratuita de API no texto lido. Não chamar `api.x.ai`
- O desenho deste repositório é arquivo em `exchange/grok/`. Nenhum teste abriu rede para a xAI

## OpenClaw

- https://github.com/openclaw/openclaw — MIT. `pushed_at` da API: 2026-12-05T01:04:59Z. Release vista na busca: v2026.12.2 em 3 de dezembro de 2026
- Assistente local com gateway e canais. O guia diz que pode reusar login de Claude Code ou Codex, e que o instalador pode ser `curl | bash`. Não executei
- A página descreve checagem de atualização ligada por padrão
- Não é o control plane da empresa. Papel possível, depois, como um funcionário. Não é dependência

## OpenCode

- https://github.com/anomalyco/opencode — MIT. Branch padrão `dev`. `pushed_at` 2026-12-05T00:49:15Z
- https://opencode.ai/product diz que o aplicativo é gratuito e que vem com modelos gratuitos. Não verifiquei a lista nem a cota desses modelos
- Modelo de terceiro pode custar. Não é necessário para usar a assinatura que já existe

## CrewAI

- https://github.com/crewAIInc/crewAI — MIT. `pushed_at` 2026-12-04T22:03:58Z. Python
- Biblioteca de agentes que chama um provedor de modelo. Não usa, sozinha, o login do Codex ou do Claude Code. Empurraria o estúdio para chave de API. Não entra

## LangGraph

- https://github.com/langchain-ai/langgraph — MIT. `pushed_at` 2026-12-04T22:46:06Z
- Biblioteca de grafo. O mesmo limite: o modelo é outro produto. A fila deste estúdio é código. Não entra como dependência

## AutoGen

- https://github.com/microsoft/autogen — licença CC-BY-4.0. A API marcou `archived: true`. Último `pushed_at`: 2026-11-12T10:19:36Z
- Framework arquivado não é base de um estúdio novo

## Ollama

- https://github.com/ollama/ollama — MIT. `pushed_at` 2026-12-05T00:21:37Z
- Modelo local, sem conta. O README obtido não trouxe um único número de RAM: depende do modelo. Não é o caminho principal, porque o presidente já tem Codex e Claude. Serve como contingência manual para tarefa verde quando a franquia acabar e a máquina aguentar. Não instalei

## n8n

- https://github.com/n8n-io/n8n — licença Sustainable Use no `LICENSE.md` do commit `b014f5f007fc96f40112e7f5ce67bef2083afcd2` (2026-12-04). Uso interno pessoal é permitido. Não é licença para revender o n8n. Arquivos `.ee` pedem licença enterprise
- Automação visual pesada. Não é o motor. Não copiei requisito oficial de RAM. Não subi

## GitHub Actions

- https://docs.github.com/en/billing/concepts/product-billing/github-actions
- Runner padrão em repositório público: grátis e ilimitado, na página de runners
- Conta Free, repositório privado: US$ 12 de compute por mês. Linux 2 núcleos: US$ 0,006 por minuto, em https://docs.github.com/en/billing/reference/actions-runner-pricing
- Sem cartão, o uso para ao acabar a franquia. Com cartão, cobra o excedente, salvo orçamento com parada
- O workflow deste repositório só roda pytest com Postgres de serviço. Não chama modelo. Não executei o workflow no GitHub

## Oracle Cloud Always Free

- https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm
- https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier.htm
- Ampere A1: 1.500 horas de OCPU e 9.000 GB-hora por mês, descrito como equivalente a 2 OCPUs e 12 GB na tenancy Always Free, na região de origem. Há erro de falta de capacidade
- Ociosidade: instância pode ser reclamada se, em 7 dias, o percentil 95 de CPU for menor que 20%, a rede menor que 20% e, no A1, a memória menor que 20%
- Cartão e telefone para a maioria dos cadastros. A página diz que o cartão não é cobrado se a conta não for convertida em paga. Há menção a autorização de cartão na página de upgrade. Não copiei um valor de hold de uma página oficial
- Os US$ 300 por até 30 dias são trial. Não são o plano
- Não criei conta. Não é o lugar do Codex nem do Claude Code

## Google Cloud Free Tier

- https://docs.cloud.google.com/free/docs/free-cloud-features
- Exige conta de faturamento. Um `e2-micro` não preemptível por mês, nas regiões `us-west1`, `us-central1` ou `us-east1`, mais 30 GB-mês de disco e 1 GB de saída da América do Norte. O que passar é cobrado na conta paga. O trial de US$ 300 é promoção
- Não cabe o estúdio. Não criei conta

## Cloudflare Workers

- https://developers.cloudflare.com/workers/platform/pricing/ e https://developers.cloudflare.com/workers/platform/limits/
- Plano gratuito: 100.000 requisições por dia e 10 ms de CPU por invocação. Memória listada: 128 MB. Não roda agente. O plano pago tem mínimo de US$ 5. Não usar

## Hugging Face Spaces

- https://huggingface.co/docs/hub/spaces-overview
- Space estático é gratuito. A página diz que Space Gradio ou Docker em compute exige plano pago, com a exceção de até dois Spaces Gradio em ZeroGPU para conta pessoal gratuita em boa situação. CPU Basic aparece com preço horário gratuito e o Space dorme sem uso. Não é processo contínuo

## Supabase

- https://supabase.com/pricing
- Grátis: 500 MB de banco, 5 GB de egress, 1 GB de armazenamento, até dois projetos ativos, pausa depois de uma semana sem uso. Não é o Postgres deste estúdio

## PostgreSQL

- https://www.postgresql.org/about/licence/ — licença PostgreSQL, uso sem taxa
- Imagem usada: `postgres:16`, puxada nesta VM. Digest visto no pull: `sha256:ce81150802644ddfac1db4da9e63be6f2a3818aa6ee98a7a28838aeea65dc37a`
- RAM: a imagem não declara um mínimo único. O processo local ficou de pé nesta VM junto com o app

## Docker

- Engine: pacote `docker.io` 29.1.3 nesta VM, instalado para os testes. Licença dos componentes abertos não mudou, segundo https://docs.docker.com/subscription-billing/desktop-license
- Docker Desktop é gratuito para uso pessoal, educação, open source não comercial e empresa com menos de 250 funcionários e menos de US$ 10 milhões de receita. O caminho recomendado é o Engine dentro do WSL, não uma compra
- FAQ de planos: https://www.docker.com/pricing/faq/ — pull anônimo citado como 10 por hora por IP

## WSL2

- https://learn.microsoft.com/en-us/windows/wsl/install
- Windows 10 versão 2004 build 19041 ou superior, ou Windows 11. `wsl --install` em PowerShell de administrador. Novas instalações vão para WSL 2. Sem custo de licença além do Windows
- Não executei no PC do presidente

## Tailscale

- https://tailscale.com/pricing
- Plano Personal: US$ 0, descrito como uso não comercial, com até 6 usuários. Domínio próprio entra em trial Enterprise de 14 dias
- Um estúdio que busca receita não deve assentar o acesso em plano pessoal. O padrão é loopback, sem Tailscale

## O que não entrou e por quê

| Ferramenta | Motivo |
| --- | --- |
| Paperclip como processo obrigatório | Cabe no painel, não nas regras testadas, e não rodou sem o login |
| Habblaud como prova de trabalho | A animação social não é evidência |
| CrewAI, LangGraph, AutoGen | Biblioteca ou arquivo morto; o modelo seria outra conta |
| n8n | Licença e peso; a fila já é código |
| Oracle, GCP, Worker, Space, Supabase | Não sustentam o agente 24 horas sem risco de pausa, ociosidade ou cobrança |
| API da xAI, da OpenAI e da Anthropic | Cobrança. As assinaturas não são essas APIs |

## Auditoria dos repositórios de skill

Nenhum foi clonado para executar, nenhum `install.sh` rodou, nenhum hook foi instalado no Claude ou no Codex. A leitura foi a API do GitHub e o conteúdo de arquivos pontuais.

### carolinacherry/claude-first-customer-finder-skill

- https://github.com/carolinacherry/claude-first-customer-finder-skill
- MIT. Commit `2304f8730bb97adb96822e1a2fa9015ddab3a886`, 2026-11-18T19:21:45Z
- `package.json` sem `scripts` e sem dependências. `scripts/install.js` copia a skill para `~/.claude/skills`
- Risco: a skill mexe em prospecção. Enviar mensagem é amarelo ou vermelho. Não instalar às cegas
- Pin: esse commit, se um dia for lida. Não é dependência

### affaan-m/ECC

- https://github.com/affaan-m/ECC
- MIT. Commit da branch `main` lido: `4adeee6732a12d1540f49a4d50a38ce8c97f9a53`, 2026-11-20T01:13:45Z. O `pushed_at` do repositório estava em 2026-12-01, o que pode incluir outro branch. O pin é o SHA, não a data de push
- Há `hooks/hooks.json`, `hooks/codex-hooks.json` e `install.sh`. O começo do `install.sh` delega a um instalador Node e usa `npm install --ignore-scripts`. Isso reduz um vetor e não torna o conjunto auditado
- O `package.json` cita um patrocinador de compute (Itô) e um caminho opcional que submete RFQ. Não ligar
- Risco: hooks passam a rodar dentro do Claude e do Codex. Não instalar nesta fase

### Leonxlnx/taste-skill

- https://github.com/Leonxlnx/taste-skill
- MIT. Commit `952435f63acece7d2fcb4b4d3c1786c1c43603e0`, 2026-11-26T23:58:09Z
- `install.sh` cria link da pasta `skills` em `~/.claude/skills` e, com flag, em `~/.codex/skills`. O trecho lido não baixa rede. O efeito é mudar o gosto do agente. Revisar o texto antes de qualquer link

### rebelytics/one-skill-to-rule-them-all

- https://github.com/rebelytics/one-skill-to-rule-them-all
- CC-BY-4.0. Commit `407f62489d7553c67e7579c4f16ecd20f05371c2`, 2026-12-04T17:03:49Z
- Há `skills/task-observer` e `plugins/task-observer-flush`. A ideia — transformar correção em skill — é a deste estúdio. O código daqui é próprio. Não copiei o texto da skill. A diferença obrigatória: skill aprovada pelo presidente, sem poder de mudar permissão, segurança ou regra financeira, com arquivo que dá para apagar

Nenhuma dessas quatro skills está no caminho de execução do motor.
