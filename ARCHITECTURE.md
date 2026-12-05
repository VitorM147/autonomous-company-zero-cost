# Arquitetura

Consultas feitas em 5 de dezembro de 2026. O que não foi executado está dito como não verificado.

## O que tem de existir

Agentes com papel de empresa, fila, aprovação do presidente, registro e caminho até receita. O trabalho de modelo usa o que o presidente já paga: Codex CLI no ChatGPT Plus, Claude Code no Claude Pro, e o bot do Grok por arquivo. Nada disso é uma API inclusa. Chave de API é outro produto e cobra à parte.

## Três desenhos

### A — só a máquina local

Windows, WSL2, Docker Engine, Postgres e o motor neste repositório.

- Custo adicional: R$ 0, se não houver assinatura nova.
- CPU e RAM: as da máquina. Não medi o PC do presidente.
- Persistência: volume Docker.
- Segurança: fica em casa, se a porta não sair de `127.0.0.1`.
- Escala: um computador, concorrência 1 ou 2.
- Manutenção: backup local.
- Depende do PC: sim. Desligado, parado.
- Recuperação: `pg_dump` e os scripts desta pasta.
- Os CLIs de assinatura cabem aqui, porque o login fica nesta máquina.

### B — só nuvem gratuita, 24 horas

Oracle Always Free, e2-micro do Google, Worker da Cloudflare, Space do Hugging Face ou Postgres do Supabase.

- Não é hospedagem de página. Agente é processo contínuo.
- Oracle pede cartão para a maioria das contas e não cobra o Always Free se a conta não for convertida em paga. A documentação oficial descreve recuperação de instância ociosa: em 7 dias, se o percentil 95 de CPU for menor que 20%, a rede for menor que 20% e, no shape A1, a memória for menor que 20%. Um motor quieto, que não chama modelo sem tarefa, parece ocioso. Também há erro de falta de capacidade na região de origem. O crédito de US$ 300 por 30 dias é promoção, e esta base não depende dele.
- O e2-micro gratuito do Google fica em três regiões dos Estados Unidos, exige conta de faturamento e o que passar do teto é cobrado na conta paga.
- Worker gratuito tem 10 ms de CPU por invocação. Não roda agente.
- Space com Docker ou Gradio em compute pede plano pago, com a exceção oficial de até dois Spaces Gradio em ZeroGPU para conta gratuita em boa situação. O hardware CPU Basic não tem preço por hora, e o Space dorme sem uso.
- Supabase gratuito pausa o projeto depois de uma semana sem uso e limita o banco a 500 MB.
- Codex e Claude Code com assinatura autenticam na máquina em que o login foi feito. Levar `auth.json` para uma VM é tratar token como senha. A própria documentação do Codex manda tratar esse arquivo assim. Não é o desenho daqui.
- Conclusão: nuvem gratuita não dá 24 horas de agente dentro das restrições. Dá, no melhor caso, um banco frágil e um risco de cobrança se a conta for convertida.

### C — híbrido

O PC executa. O Git guarda código, conhecimento e o procedimento. O Postgres local guarda a operação. GitHub Actions roda o teste determinístico, sem modelo. Quando o PC desliga, a fila para. Não há um segundo cérebro na nuvem.

| Critério | A | B | C |
| --- | --- | --- | --- |
| Custo adicional | R$ 0 | R$ 0 só se ninguém converter a conta | R$ 0 |
| Disponibilidade | PC ligado | Depende de capacidade, ociosidade e pausa | PC ligado para agente; git sobrevive ao desligamento |
| CPU e RAM | As do PC | Frações pequenas e, no Worker, milissegundos | As do PC |
| Persistência | Disco local | Pode ser apagada ou pausada | Disco local mais git |
| Segurança | Boa, se local | Token de assinatura fora de casa | Token fica no PC |
| Escala | Baixa | Baixa | Baixa, de propósito |
| Manutenção | Uma máquina | Conta, região, cartão, ociosidade | Uma máquina e o git |
| Depende do PC | Total | Não, e por isso não cabe o CLI | Para executar modelo, sim |
| Recuperação | Backup local | Regras do provedor | Backup local e repositório |

## Escolha

O desenho C. O plano A sozinho perde o teste automático e o histórico fora do disco. O plano B não executa Codex nem Claude Code com a assinatura sem exportar segredo, e os tetos gratuitos não sustentam um processo contínuo sem risco de cobrança ou de apagamento.

Contingência: se o PC não puder ficar ligado, o estúdio pausa. Não se abre VPS paga e não se move token para a Oracle. A Oracle Always Free fica documentada como possibilidade futura só para o Postgres, aceitando cartão, capacidade e a regra de ociosidade. Não é o padrão e não foi criada nesta sessão.

## Onde o modelo roda

A documentação do Codex, consultada em 5 de dezembro de 2026, diz que `codex exec` reaproveita o login salvo e que, sem navegador, existe `codex login --device-auth`. A documentação do Claude Code diz que `claude -p` roda sem interface e usa o login da assinatura, desde que não se passe `--bare` e desde que `ANTHROPIC_API_KEY` não esteja definida. Com a chave, o CLI deixa a assinatura e cobra API. O adaptador deste repositório recusa as duas chaves.

Por isso o Dockerfile e o compose definem `COMPANY_OS_PROVIDER_MODE=mock`. O container não contém login de assinatura. A saída desse modo é simulada e não é entrega comercial. O modo `subscription` é o processo no WSL, no host, com `claude` e `codex` no `PATH` e o Postgres ainda no Docker. Os dois CLIs são `subprocess` com lista de argumentos, `shell=False`, tempo máximo e ambiente sem chave de API, sem token do presidente e sem `DATABASE_URL`. Binário ausente vira erro. Texto de cota ou limite pausa o provedor. A saída passa pelo redator antes de ir para o banco.

## Autenticação

`GET /health` é público. O escritório e `GET /api/office` exigem o token do presidente. O navegador guarda esse token num cookie HttpOnly com SameSite=Strict, definido em `/login`. POST do navegador também envia `csrf_token`. Script, inclusive o tick externo, envia `Authorization: Bearer` ou o campo `token`. A comparação é em tempo constante sobre o hash do token.

## Paperclip

O Paperclip cabe no papel de painel: empresa, organograma, meta, tarefa, orçamento, aprovação, batimento e adaptadores `claude_local` e `codex_local`. Repositório `paperclipai/paperclip`, licença MIT, commit `83f10b968dba1cb0300f216cabce3a5924f5d3c8` em 5 de dezembro de 2026. A release mais recente vista na API foi `v2026.1202.0`, em 3 de dezembro de 2026. O README pede Node.js 24.11+ e pnpm 9.15+. O quickstart Docker publica variáveis de chave de API para os adaptadores.

Não é o processo sob teste. Não implementa a régua verde, amarela e vermelha deste estúdio, nem as três colunas de dinheiro, nem a troca por arquivo com o Grok, nem a proposta de skill que o agente não pode aplicar em si. A imagem não foi construída aqui. Sem o login do presidente, um batimento não faz trabalho real. Duplicar o painel inteiro tornaria o teste dependente de um build de terceiros não verificado.

Se no futuro o Paperclip for usado, o caminho é o adaptador HTTP dele apontando para este motor, no mesmo PC, sem chave de API no ambiente. Até lá, este repositório é o control plane.

## Habblaud

Existe: `marmottajr/habblaud`, MIT, commit `5ea66edf8ae1eb6f65ba3f555723188e62981a37` em 4 de dezembro de 2026. É um escritório em pixel para sessões locais de Claude Code e Codex. O README descreve vida social — futebol, jogo, pingue-pongue — que não é evidência de trabalho. Não é a fonte da verdade. O escritório deste repositório lê o Postgres e não anima.

## Peças

```text
presidente
    CEO
        COO, CTO, CFO, CSO, Auditoria
            engenharia, DevOps, pesquisa, vendas, marketing, análise, QA
Postgres  <-  motor (fila, aprovação, cota, caixa)
               |- mock (teste e padrão do container)
               |- codex exec / claude -p (host, assinatura)
               \- arquivo em exchange/grok
```

Eventos que acordam trabalho: tarefa nova, projeto, incidente, falha de pipeline, oportunidade, prazo, pedido humano, tarefa pronta, dependência resolvida. Com `COMPANY_OS_WORKER=1` um thread no mesmo processo chama `tick` a cada `COMPANY_OS_POLL_SECONDS`. Sem tarefa, o tick não chama modelo. Só um processo segura o lock de sessão `8741001`. A reserva da tarefa continua `FOR UPDATE SKIP LOCKED`, então um `POST /tick` manual não pega a mesma linha. Relatório de contagem é código, não modelo.

Concorrência máxima desta versão: 2. O padrão é 1. Profundidade de delegação: 4. Tentativas: 3. Tempo máximo: 900 segundos.
