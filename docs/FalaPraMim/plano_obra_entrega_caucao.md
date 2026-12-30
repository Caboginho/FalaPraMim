# Plano de obra, materiais, entrega e quitação

## Modelo do fluxo

O MVP usa o pedido como contrato operacional inicial entre contratante e negócio. O pedido reúne serviço, materiais vendidos pelo mesmo negócio, endereço da obra, agenda e etapas. A evolução separa estados de execução, entrega e dinheiro: entrega concluída não significa serviço aceito nem pagamento liquidado.

1. **Proposta e acordo:** contratante e prestador confirmam escopo, preço, agenda, quem compra cada material e se existe caução. Alterações de escopo geram nova versão e novo aceite.
2. **Materiais:** cada linha registra descrição, quantidade, preço, responsável pela compra (contratante, negócio ou prestador), fornecedor, comprovante e previsão. Compra do negócio permanece no estoque e pode ser vinculada ao pedido; compra do cliente fica visível sem entrar como receita do prestador.
3. **Entrega:** cada remessa tem endereço de destino, responsável, estados próprios e posição GPS atual. A pessoa contratante acompanha coleta, trajeto, entrega e comprovante pelo pedido. Mais de uma remessa pode pertencer à mesma obra.
4. **Caução opcional:** contratante e prestador aceitam valor fixo ou percentual, finalidade, vencimento e regras de devolução. Caução é saldo reservado identificado separadamente do preço do serviço e da tarifa da plataforma.
5. **Execução:** marcos encadeados registram início, pausa, materiais usados, evidências e mudança de escopo. Prestador e contratante veem a mesma linha do tempo.
6. **Conclusão e quitação:** prestador solicita aceite; contratante aceita ou abre divergência; só depois a cobrança final, aplicação/devolução da caução e repasse aparecem como liquidados. O ledger preserva lançamentos e estornos.

## Incrementos

### Incremento 1 — rastreio de entrega (implementado)

Pedido com envio cria uma entrega. A gestão atribui uma pessoa com papel courier; essa pessoa aceita, coleta, inicia o trajeto e marca a entrega. Durante `PICKED_UP` ou `IN_TRANSIT`, o celular envia uma posição atual somente depois de uma confirmação dentro do app e da permissão do sistema. O cliente e o negócio veem status, hora e mapa externo. O servidor substitui a posição anterior em vez de guardar uma trilha GPS completa; encerra a posição ao concluir, cancelar ou registrar falha. A entrega tem estado separado do pedido.

### Incremento 1.1 — cotação, despacho e atualização em primeiro plano (implementado)

A gestão configura a origem e a política de preço da entrega. O cliente pode autorizar o uso da posição atual para receber distância, frete e ETA antes do checkout; o valor cotado entra no total do pedido. Sem `ROUTING_BASE_URL`, a API usa distância geográfica, fator de trajeto e velocidade média; com um endpoint OSRM compatível, consulta rota e duração rodoviárias. Coordenadas só são enviadas ao provedor externo quando ele é configurado.

A gestão pode publicar uma corrida para os entregadores ativos do negócio ou atribuir uma pessoa diretamente. O aceite da fila usa atualização condicional para evitar aceite duplicado. Durante o trajeto, a tela do entregador atualiza o ponto GPS a cada 15 segundos depois de consentimento e permissão; o envio para quando o app/tela sai do primeiro plano. Só a última posição é mantida e ela é apagada ao encerrar a entrega.

Limites deste incremento: destino ainda é escolhido pela posição atual do aparelho e o endereço continua como texto; não há seleção de pino/geocodificação, ETA recalculado a cada posição, GPS em segundo plano, remessas múltiplas por pedido, mapa embutido ou comprovante fotográfico.

### Incremento 2 — obra e responsabilidade de materiais

Criar orçamento/proposta com marcos da obra; marcar por material quem compra; vincular compra do prestador/empresa a fornecedor, estoque, nota e entrega; permitir que o contratante acompanhe materiais que comprou por conta própria. Incluir remessas múltiplas e comprovantes de recebimento.

### Incremento 3 — caução e acordo bilateral

Adicionar caução opcional com valor, finalidade e termos aceitos pelas duas partes. Mostrar caução, preço do serviço, materiais e tarifa em linhas separadas. Registrar aceite e alterações com versão e horário. Até integrar um PSP, o app poderá testar estados em sandbox, sem representar cobrança real.

### Incremento 4 — execução, aceite e pagamento

Registrar marcos, evidências e mudanças aprovadas; permitir solicitação de conclusão, aceite ou contestação pelo contratante; separar pagamento autorizado, liquidado, devolvido e em disputa. Integrar PSP Pix e ledger antes de movimentar dinheiro real ou calcular a taxa de 1%.

## Segurança e privacidade

- Não solicitar localização no cadastro nem antes de existir entrega atribuída.
- Na primeira localização, explicar quem verá o ponto e por que; pedir permissão do sistema somente depois da confirmação no app.
- Compartilhar a posição enquanto o app está aberto e a entrega está ativa; sem permissão de localização em segundo plano neste incremento.
- Guardar somente o ponto mais recente durante a entrega e removê-lo ao encerrar; preservar os eventos de estado sem coordenadas.
- Não usar posição como prova de jornada, vínculo de emprego ou avaliação de produtividade.
- Caução não é taxa da plataforma. Repasse, retenção e devolução dependem de PSP e acordo registrado.

## Estados independentes

- Pedido/obra: `CREATED`, `PAID`, `IN_PROGRESS`, `READY`, `DISPATCHED`, `COMPLETED`, `CANCELED` (atuais; a negociação e o aceite bilateral ainda serão separados).
- Entrega: `REQUESTED`, `ASSIGNED`, `ACCEPTED`, `PICKED_UP`, `IN_TRANSIT`, `DELIVERED`, `FAILED`, `CANCELED`.
- Caução/pagamento futuro: `NOT_REQUIRED`, `AGREED`, `PENDING`, `AUTHORIZED`, `SETTLED`, `REFUNDED`, `DISPUTED`.
- Aceite de obra futuro: `NOT_REQUESTED`, `AWAITING_CUSTOMER`, `ACCEPTED`, `CONTESTED`.

`DELIVERED` não altera o estado do pedido para `COMPLETED`. Conclusão do serviço e liquidação financeira aguardam os incrementos posteriores.
