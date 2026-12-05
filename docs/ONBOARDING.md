# Entrada de um negócio que já existe

Isto não liga YouTube, TikTok, Instagram, Stripe ou a loja. Não há token neste repositório. O procedimento cria um projeto isolado e diz qual ação é verde, amarela ou vermelha.

1. Crie um `project_key` curto, em inglês (`youtube-canal`, `loja-sp`, `saas-notas`).
2. Escreva em `knowledge/opportunities/` o que o negócio já é, com fonte. Se a fonte for uma tela ou uma página, marque a tarefa como não confiável.
3. Abra um experimento só se ainda houver vaga entre os cinco concorrentes.
4. Associe o experimento a um squad. Produto mexe em código. Comercial mexe em oferta. Os dois não ganham permissão um do outro.
5. Publique, responda cliente, faça deploy ou altere repositório remoto só com canal autorizado (amarelo).
6. Preço, contrato, reembolso, anúncio pago, dado de cliente e qualquer coisa difícil de desfazer ficam vermelhos.

| Origem | O que dá para fazer sem aprovação | O que espera canal | O que espera o presidente |
| --- | --- | --- | --- |
| YouTube | Inventário dos vídeos públicos, pauta, roteiro | Publicar | Gasto, parceria paga, dado de membro |
| TikTok | O mesmo, em rascunho | Publicar | O mesmo |
| Instagram | O mesmo, em rascunho | Publicar ou responder direct | O mesmo |
| SaaS | Código, teste, documentação | Deploy e mudança no repositório | Cobrança, termo, dado de usuário |
| Loja | Ficha de produto em rascunho, conta do que já entrou | Mensagem a cliente | Preço publicado, estoque prometido, reembolso |
| Repositório | Leitura, branch local, teste | Push e merge | Tornar o remoto público se isso vazar dado, ou apagar história |

O canal amarelo é o par canal + tipo de ação. Autorizar `blog` para `publishing` não autoriza mensagem comercial nesse blog.

Negócio novo entra pelo pipeline: descoberta, investigação, validação, construção, comercialização, operação, expansão, suspensão, encerramento. O placeholder `comercial-01` não é um negócio. Ele só ocupa a estrutura até você substituir o título e as notas.
