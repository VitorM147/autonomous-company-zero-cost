# Custo

Custo adicional mensal deste estúdio: **R$ 0**.

Modo `mock` não chama API e não produz entrega comercial. O texto é simulado. Modo `subscription` usa a assinatura que o presidente já tem, no host, e o adaptador recusa chave de API.

O laço `COMPANY_OS_WORKER` roda dentro do processo que já está no ar. Não abre fila paga, worker de nuvem nem segundo banco.

Isso não é o preço das assinaturas que o presidente já tem. É o que este repositório acrescenta se ninguém ligar chave, crédito ou conta paga.

| Item | Acrescenta | Por quê |
| --- | --- | --- |
| Este motor e o Postgres em Docker | R$ 0 | Código no PC. Imagem oficial `postgres:16`. Licença PostgreSQL. |
| Codex CLI com login do ChatGPT | R$ 0 além do plano já pago | A ajuda da OpenAI diz que o Codex entra no plano. Não medi a franquia numérica do Plus: a página diz que o limite varia. |
| Claude Code com login Pro | R$ 0 além do plano já pago | A página de preços da Anthropic diz que o Claude Code entra nos planos pagos e divide a franquia. O Pro público estava a US$ 20 por mês, ou US$ 17 no anual, em 5 de dezembro de 2026. Isso descreve o plano, não uma compra nova. |
| Bot do Grok por arquivo | R$ 0 | Não há chamada. A API da xAI cobra token e pede crédito pré-pago. Não existe faixa gratuita de API na documentação consultada. |
| GitHub Actions no teste | R$ 0 no público | Runner padrão em repositório público não gasta a franquia. No privado, a conta Free inclui US$ 12 de compute por mês. Linux de 2 núcleos estava a US$ 0,006 por minuto. Sem cartão, o uso para ao acabar a franquia. Com cartão, passa a cobrar, salvo orçamento com parada. |
| Dependabot (pip, Actions, imagem) | R$ 0 | Atualização de versão no GitHub. Não chama modelo. O pytest do PR é o mesmo workflow acima. |
| gitleaks no CI | R$ 0 | Binário MIT baixado do release público. Não há licença paga. Roda no mesmo runner do teste. |
| Docker Engine no WSL | R$ 0 | O Engine de código aberto não é o Docker Desktop. O Desktop é gratuito para uso pessoal e para empresa com menos de 250 funcionários e menos de US$ 10 milhões de receita. Hub anônimo: a FAQ da Docker cita 10 pulls por hora por IP. |

## O que faria este número deixar de ser zero

- `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` ou `CODEX_API_KEY` no ambiente. O adaptador recusa a chamada, a menos que `COMPANY_OS_ALLOW_API_BILLING=1`, que não deve ser ligado.
- Crédito de uso do Claude, ou auto-reload no Console. A central de ajuda diz que isso cobra à parte da assinatura. Para ficar no plano: não aceitar crédito de API e não definir a chave.
- API da xAI, auto top-up ou limite de fatura acima de zero. O padrão documentado é rejeitar quando o crédito acaba, se o limite faturado estiver em US$ 0. Não crie a chave.
- Converter Oracle, Google ou Supabase para pago, ou estourar o teto com conta de faturamento ativa.
- Tailscale com domínio próprio cai em trial Enterprise de 14 dias. O plano Personal é gratuito e a página diz que é para uso não comercial. Um estúdio que busca receita não deve depender dele. O padrão daqui é `127.0.0.1`.
- Comprar anúncio, domínio, VPS ou modelo além da assinatura. Tudo isso é ação vermelha e não está automatizado.

Não há cobrança automática de reinvestimento. A proposta só pode ser aberta com lucro recebido de pelo menos R$ 2.000 no mês, e ainda assim espera o presidente.
