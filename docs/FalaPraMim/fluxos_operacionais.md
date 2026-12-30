# Fluxos operacionais — FalaPraMim!

## Estado do agendamento MVP — 29/12/2026

O fluxo inicial está implementado no cliente Flutter e na API: owner/manager configura um período por dia no fuso do negócio; o serviço define duração de 15 a 480 minutos; o cliente escolhe uma data, consulta vagas e envia a selecionada junto do pedido. A API valida expediente, fuso, antecedência e conflitos, e reserva intervalos únicos de 15 minutos na mesma transação do pedido. Cancelamento libera as vagas; marcar o pedido como `PAID` pela gestão confirma a reserva.

Limites atuais: capacidade é uma reserva por negócio; não há calendário individual por funcionário, intervalo de almoço, deslocamento, check-in de visita nem apuração horista. O estado `PAID` é manual, pois PSP/Pix e webhook não foram integrados. Pedidos `CREATED` liberam a vaga após 30 minutos se não avançarem.

## A. Compra de mercadoria com entrega

1. Visitante busca negócio, produto, preço e disponibilidade em qualquer cliente.
2. Cliente entra, informa endereço, escolhe entrega ou retirada e envia chave única do checkout.
3. API revalida preço, moeda, quantidade e área atendida; não confia no carrinho local.
4. Em uma transação, API cria pedido, snapshot das linhas, reserva estoque e cria intenção de pagamento pendente no PSP.
5. Web ou app mostra QR/copia-e-cola somente se vier do provedor; cliente paga no banco. A tela do FalaPraMim! nunca confirma pagamento por conta própria.
6. Webhook do PSP chega, assinatura e valor/moeda são verificados e a referência do evento é deduplicada.
7. Razão recebe partidas balanceadas: valor bruto de liquidação, líquido do negócio e 1% da plataforma; evento permite conciliação.
8. Negócio aceita e prepara; despacho atribui entregador; eventos de retirada, em rota e entrega ficam na linha do tempo.
9. Localização só é transmitida durante a entrega aceita, com permissão do dispositivo, objetivo visível e retenção limitada. O cliente vê uma posição aproximada e os eventos necessários.
10. Comprovante confirma entrega; disputa ou falha entra em fluxo de suporte. Cancelamento/estorno não apaga o histórico.

## B. Serviço agendado, visita ou cobrança horista

1. Catálogo declara serviço e duração base; horários semanais são configurados por negócio.
2. Cliente escolhe uma vaga disponível; API valida conflito de agenda e horário local com fuso IANA.
3. API cria pedido, reserva temporária e tarefas encadeadas; a confirmação do pagamento ainda é manual.
4. Prestador aceita ou recusa com motivo; cliente e negócio recebem evento.
5. Na chegada, prestador faz check-in; localização pontual é capturada com consentimento e ligada à visita ativa.
6. Prestador registra início, pausas, materiais e conclusão; cliente confirma ou abre contestação.
7. Cobrança calcula minutos conforme regra mostrada antes do serviço; arredondamento, mínimo e teto estão no contrato do pedido.
8. Ajuste de preço passa por aceite; PSP cobra diferença ou devolve excedente; razão vincula os lançamentos.
9. Negócio revisa horas e remuneração pactuada; alertas de jornada são preventivos, não parecer jurídico.

## C. Cadeia de funcionários e tarefas

Exemplo configurável: pedido confirmado → separação/preparo → conferência → embalagem → atribuição de corrida → retirada → entrega → conciliação.

- Cada tarefa tem responsável, dependências, prazo, estado, evidência opcional e histórico.
- Uma tarefa bloqueada não permite concluir tarefas que dependem dela.
- Reatribuição registra motivo e ator; trabalhador pode contestar, pedir suporte ou reportar risco.
- Fila de trabalho não expõe dados pessoais do cliente além do necessário à tarefa.
- Planejamento de turno não transforma automaticamente disponibilidade em jornada contratada.

## D. Venda sem entrega

Pedido confirmado → reserva/baixa de estoque → preparo → aviso de retirada → prova de retirada → conclusão → conciliação.

## E. Falhas e idempotência

- Retry de checkout com mesma chave retorna o pedido original.
- Webhook repetido retorna resultado anterior sem nova baixa ou tarifa.
- PSP indisponível deixa pedido aguardando pagamento; expiração libera reserva.
- Estoque insuficiente responde conflito sem criar cobrança.
- Estorno é evento separado e inverso; nunca se edita uma partida liquidada.
- Falha de GPS mantém os eventos manuais; nenhum cliente perde acesso ao fluxo por não compartilhar localização.

## Estados separados

- Pedido: draft, awaiting_payment, confirmed, in_progress, ready, completed, canceled, disputed.
- Pagamento: pending, authorized, settled, failed, expired, partially_refunded, refunded, disputed.
- Entrega: requested, assigned, accepted, picked_up, in_transit, delivered, failed, canceled.
- Reserva de serviço: held, confirmed, checked_in, in_progress, completed, canceled, no_show, disputed.

Transições permitidas ficam em serviço de domínio e são testadas. Não mapear pagamento settled para pedido delivered.
