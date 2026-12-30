# Modelo de dados canônico — FalaPraMim!

Este documento separa **estado implementado** de **modelo-alvo**. Em 30/12/2026, a API tem isolamento multiempresa, catálogo, pedidos, estoque, agenda inicial de serviços e cotação/despacho de entrega com GPS em primeiro plano. O cadastro exige preço positivo em centavos; produtos cobram por unidade e serviços pelo atendimento com duração informada. Ainda faltam atribuição de prestador a serviços, capacidade por funcionário, visitas com check-in, cobrança liquidada por PSP e razão financeira. O modelo amplo abaixo continua sendo alvo de migrations futuras; as tabelas descritas como MVP atual já têm migration própria.

## Estado atual e desvios de normalização

`users` representa a pessoa. Uma pessoa pode ser cliente e proprietária/gestora ao mesmo tempo; `business_members` guarda as associações comerciais sem alterar `users.role`. `UserRole.ADMIN` fica reservado à administração global da plataforma e não é necessário para publicar um catálogo. Autenticação por senha pode coexistir com Google após vínculo explícito pelo `google_sub` verificado. O cadastro `AdminProfile` legado, com dados fiscais e bancários, não é requisito de oferta comercial.

O banco atual serve à base FalaPraMim!/FalaPraMim! e mantém partes do modelo histórico. As migrations `20261228_01_business_tenants`, `20261228_02_inventory_reservations`, `20261229_01_service_booking` e `20261230_03_delivery_quotes_dispatch` criam negócios/membros, associam produtos e pedidos existentes, adicionam moeda e snapshots de linhas de pedido, registram reservas/movimentos de estoque, introduzem agenda semanal/reservas de serviço e armazenam origem, preço, rota estimada e despacho de entrega. Ainda faltam estas normalizações:

- `products.image_urls`, `video_urls` e `default_workflow_template` são listas/objetos JSON; mover para `catalog_item_media`, `workflow_templates` e `workflow_steps`, uma ocorrência por linha;
- `products.category` é texto repetido; criar `categories` com chave estrangeira;
- `orders.shipping_address` é texto livre; criar endereço estruturado e uma cópia imutável dos campos aceitos no checkout;
- Produtos e pedidos já usam `business_id` e o acesso da gestão exige associação ativa em `business_members`; fornecedores, compras e algumas rotas históricas ainda mantêm associação por `owner_email` e precisam de migração equivalente;
- `AdminProfile` mistura dados do negócio, endereço, Pix e conta bancária. Separar `businesses`, `addresses` e referências de conta do provedor em armazenamento restrito; nunca guardar senha, token de PSP ou segredo de webhook em coluna legível;
- Produtos, negócios, pedidos e linhas de pedido já guardam `currency` ISO; os registros antigos foram preenchidos como BRL. Outras entidades financeiras ainda precisam carregar moeda de forma consistente;
- `product_stocks` agora separa quantidade física e reservada, com tabela `inventory_movements` e updates condicionais para reserva e baixa. O saldo ainda é materializado e pode ser ajustado pela gestão; precisa de reconciliação periódica e proteção append-only no banco;
- `order_items` preserva preço, moeda e snapshot do nome. SKU, descrição, impostos, tarifas e endereço estruturado contratados continuam pendentes;
- timestamps atuais passaram a usar UTC explícito na API; o adaptador `UTCDateTime` reanexa o fuso ao ler valores SQLite, cujo armazenamento não preserva `tzinfo`;
- tabelas de relacionamento, como ingredientes, linhas de compra, mídias, competências, dependências e membros, devem representar listas como linhas com chaves próprias.

O alvo segue 1FN (um valor atômico por célula), 2FN (atributos dependem da chave inteira) e 3FN (atributos descritivos não dependem de outro atributo não-chave). Não armazenar listas de IDs, endereço concatenado, totais derivados editáveis ou dinheiro em `float`. JSON fica restrito a metadados técnicos não consultáveis e versionados; não substitui tabelas de domínio.

### Agenda de serviços implementada no MVP

- `service_hours` guarda um período de abertura por dia da semana, em minutos locais no fuso IANA do negócio; dias sem linha ficam fechados.
- `products.duration_minutes` define duração de serviço em múltiplos de 15 minutos, de 15 a 480; serviço antigo recebe 60 minutos na migration.
- `service_appointments` vincula serviço e pedido, conserva início/fim em UTC e registra o fuso usado para exibir a hora local.
- `service_appointment_slots` cria reivindicações por intervalo de 15 minutos com unicidade por negócio. No MVP, a capacidade é uma reserva por negócio, sem paralelismo por prestador.
- Reservas ficam `pending_payment` enquanto o pedido está `CREATED`; expiram em 30 minutos, e cancelar o pedido libera os intervalos. A marcação manual do pedido como `PAID` confirma a reserva; integração real com PSP ainda não existe.

### Cotação, despacho e rastreamento de entrega implementados

- `deliveries` tem uma linha por pedido com envio e mantém o estado da entrega separado do estado do pedido. As migrations `20261230_01_delivery_tracking` e `20261230_02_delivery_backfill_states` criam pedidos de entrega para envios antigos ainda ativos e marcam corretamente os pedidos já cancelados, sem inventar uma entrega concluída.
- `businesses` armazena origem e parâmetros de cobrança (taxa base e por quilômetro) e estimativa de velocidade/fator de trajeto; `orders` conserva coordenadas de destino quando o cliente solicita uma cotação GPS.
- `deliveries` guarda distância, valor, ETA, origem do cálculo, geometria JSON de rota e horário de despacho. `fee_cents` é somado ao total do pedido somente quando foi cotado.
- A gestão pode atribuir uma pessoa com associação ativa `courier` no mesmo negócio ou despachar a corrida para a fila. Um entregador reivindica a corrida com atualização condicional; depois do aceite, não se troca o entregador pela tela atual.
- O entregador avança `ASSIGNED → ACCEPTED → PICKED_UP → IN_TRANSIT → DELIVERED`; gestor pode cancelar ou registrar falha. `delivery_events` guarda apenas estado, ator, nota e horário.
- `current_latitude`, `current_longitude`, precisão, horário e consentimento guardam somente o ponto GPS mais recente; não existe tabela de trilha. O cliente e a gestão leem o ponto pelo pedido e podem abrir um mapa externo.
- O app solicita confirmação própria e permissão do sistema antes de enviar o ponto. Durante `IN_TRANSIT`, pode enviar a cada 15 segundos enquanto a tela da corrida permanece aberta e o app em primeiro plano; sair do app/tela para o timer. Ao encerrar, o servidor apaga coordenadas e dados de consentimento, mantendo a sequência de estados.
- Sem `ROUTING_BASE_URL`, distância usa haversine multiplicado pelo fator configurado e o ETA usa a velocidade média; com URL compatível com OSRM, a API calcula distância e duração rodoviárias. O destino ainda é selecionado pela posição atual do celular, não por pino/geocodificação; ETA não é recalculado continuamente. Não há GPS em segundo plano, múltiplas remessas, notificação push ou prova fotográfica.

### O que a API já aplica

- `businesses` e `business_members` têm unicidade por slug e por par negócio/usuário; papéis disponíveis: owner, manager, worker, courier e finance.
- Produtos e pedidos carregam `business_id`; gestão usa `X-Business-Id` quando a conta participa de mais de um negócio. A resposta pública de produto não expõe o e-mail do proprietário.
- `order_items` guarda nome e moeda contratados. Uma compra contém apenas itens de um negócio e o cliente cancela enquanto o pedido está `CREATED`.
- Estoque físico é reservado em transação com chave de idempotência e vence em 30 minutos. Cancelamento libera reserva; conclusão consome saldo. Ajustes geram movimentos identificados por motivo/ator.
- A agenda de serviços usa o horário local do negócio, lista vagas futuras e bloqueia intervalos sobrepostos; alterar expediente exige papel owner ou manager.
- Cotação calcula o preço a partir de coordenadas e da política do negócio; somente um endpoint de rotas explicitamente configurado recebe coordenadas externas.
- Migrations de entrega e cotação são exercitadas em banco SQLite temporário; nenhum banco de produção é usado pela suíte.

## Regras de integridade

- Chaves primárias UUID; timestamps UTC em colunas com timezone; datas locais sempre acompanhadas de fuso IANA do negócio.
- Valores monetários são inteiros em unidade mínima e incluem código ISO 4217 (por exemplo, amount_minor=1299, currency=BRL). Nunca usar float para dinheiro nem somar moedas distintas.
- Chaves estrangeiras, índices por negócio/status/data, unicidade de slug, e-mail, referência do PSP e chave de idempotência.
- Uma linha de pedido guarda snapshot de nome, categoria, unidade, quantidade, preço, impostos/tarifas e moeda; mudança posterior no catálogo não altera contrato passado.
- APIs usam autorização por associação ativa a business_id; conhecer o UUID não concede acesso.
- Slots públicos exibem apenas vagas de serviços ativos do negócio; cada vaga usa blocos únicos de 15 minutos.
- Estoque, pedido, reserva e pagamento atualizam em transação. SQLite é útil para teste local; concorrência de produção requer PostgreSQL e bloqueio/controle otimista.
- Eventos financeiros são append-only. Correção é lançamento reverso; não se apaga liquidação ou auditoria.
- Toda operação externa tem idempotency_key, provider_reference e payload mínimo de auditoria, sem guardar segredo ou dado de cartão.
- Mensagens/webhooks entram em inbox idempotente; notificações e tarefas assíncronas saem por outbox transacional.

## Entidades e atributos principais

### Identidade e tenant

- users(id, email, display_name, phone_e164, locale, status, created_at)
- businesses(id, slug, legal_name, public_name, tax_country, timezone, default_currency, status, created_by_user_id)
- business_members(id, business_id, user_id, role, status, invited_at, accepted_at); unique(business_id,user_id)
- addresses(id, owner_user_id nullable, business_id nullable, label, line1, line2 nullable, district, locality, region, postal_code, country_code, latitude nullable, longitude nullable)
- worker_profiles(id, business_member_id, emergency_contact_ref, location_consent_policy)
- worker_skills(worker_profile_id, skill_code, level, valid_until nullable); primary key(worker_profile_id, skill_code)

### Catálogo, estoque e compras

- catalog_items(id, business_id, kind product|service, sku, name, description, category_id, active, currency, unit_price_minor, tax_code, duration_minutes nullable, requires_appointment, created_at)
- categories(id, business_id, parent_category_id nullable, name, slug, active); unique(business_id, slug)
- catalog_item_media(id, catalog_item_id, media_type image|video, storage_ref, alt_text, position); unique(catalog_item_id, position)
- workflow_templates(id, business_id, catalog_item_id, name, active, version)
- workflow_steps(id, workflow_template_id, step_code, title, description, position, due_offset_minutes nullable); unique(workflow_template_id, position)
- inventory_balances(id, business_id, catalog_item_id, location_id, on_hand, reserved, reorder_point); unique(business_id,catalog_item_id,location_id); check(on_hand >= 0, reserved >= 0, reserved <= on_hand)
- inventory_movements(id, business_id, catalog_item_id, location_id, movement_type, quantity_delta, reference_type, reference_id, actor_member_id, idempotency_key, created_at)
- inventory_locations(id, business_id, code, name, address_id nullable, active); unique(business_id, code)
- suppliers(id, business_id, name, tax_country, tax_id nullable, active); supplier_contacts(id, supplier_id, contact_type, value, is_primary)
- purchase_orders(id, business_id, supplier_id, status, currency, ordered_at, received_at nullable); purchase_order_lines(id, purchase_order_id, catalog_item_id, quantity, unit_cost_minor, currency)
- workflow_step_assignments(workflow_step_id, business_member_id, required); this join table allows several authorized workers per step without storing member ID lists.
- service_availability(id, business_id, member_id nullable, weekday, local_start, local_end, timezone, capacity)
- service_bookings(id, order_line_id, assigned_member_id, starts_at_utc, ends_at_utc, timezone, service_address_id, status, hourly_rate_minor, currency, min_billable_minutes, max_billable_minutes)

### Venda, execução e entrega

- orders(id, business_id, customer_user_id, status, currency, subtotal_minor, tax_minor, delivery_minor, discount_minor, total_minor, idempotency_key, created_at)
- order_lines(id, order_id, catalog_item_id, kind, name_snapshot, sku_snapshot, quantity, unit_price_minor, tax_minor, currency, line_total_minor)
- stock_reservations(id, order_line_id, inventory_balance_id, quantity, expires_at, status); unique(order_line_id)
- deliveries(id, order_id, assigned_member_id, status, pickup_address_id, dropoff_address_id, fee_minor, currency, accepted_at, collected_at, delivered_at)
- delivery_events(id, delivery_id, event_type, actor_member_id, occurred_at_utc, latitude nullable, longitude nullable, accuracy_m nullable, proof_ref nullable)
- work_tasks(id, business_id, order_id, order_line_id nullable, title, status, due_at, assigned_member_id, created_by_member_id)
- task_dependencies(task_id, depends_on_task_id); unique(task_id,depends_on_task_id), no self-reference, cycle validation in service.
- work_logs(id, task_id, member_id, started_at_utc, ended_at_utc, break_minutes, approved_by_member_id, hourly_rate_minor, currency, dispute_status)

### Pagamento e razão

- payment_intents(id, order_id, provider, method, amount_minor, currency, fee_basis_points, fee_minor, seller_net_minor, status, expires_at, idempotency_key)
- payment_events(id, payment_intent_id, provider_event_id, event_type, signature_valid, received_at, processed_at); unique(provider,provider_event_id)
- ledger_transactions(id, order_id, payment_intent_id, event_type, currency, idempotency_key, occurred_at); unique(idempotency_key)
- ledger_entries(id, ledger_transaction_id, account_code, side debit|credit, amount_minor); check(amount_minor > 0)
- financial_accounts(id, business_id nullable, provider, provider_account_ref, currency, purpose, status); unique(provider, provider_account_ref, currency)
- payout_batches(id, business_id, provider, status, currency, requested_at, settled_at); payout_lines(id, payout_batch_id, ledger_transaction_id, amount_minor)

No settlement, lançamento bruto: débito em conta de liquidação do PSP pelo total confirmado; créditos para o negócio pelo líquido e para receita da plataforma pela tarifa. Débitos e créditos fecham por transação e moeda. A tarifa de 1% usa 100 pontos-base, arredondamento documentado, base contratual explícita e um único lançamento por liquidação. Retentativa não cria nova tarifa; reembolso cria a reversão proporcional vinculada ao lançamento original.

### Direitos, segurança e governança

- work_agreements(id, business_member_id, jurisdiction, agreement_type, currency, rate_minor, valid_from, valid_to, ruleset_version)
- work_shifts(id, member_id, scheduled_start, scheduled_end, actual_start, actual_end, break_minutes, status)
- safety_reports(id, business_id, member_id, task_id nullable, severity, description, reported_at, resolution_status)
- audit_events(id, business_id, actor_user_id, action, entity_type, entity_id, occurred_at, correlation_id, redacted_diff)
- webhook_inbox(id, provider, provider_event_id, received_at, signature_valid, processed_at, result_code)
- outbox_events(id, aggregate_type, aggregate_id, event_type, payload_version, created_at, published_at)

Redes sociais e entidades de representação ficam em outro bounded context futuro: organization_charters, labor_organizations, chapters, memberships, posts, moderation_appeals e election_events. Eles não podem herdar automaticamente permissões de empregadores.

### Regras de chaves e validações

- `businesses.slug`, `users.email_normalized`, `categories(business_id, slug)`, `catalog_items(business_id, sku)` quando SKU não for nulo, e referências únicas do PSP recebem `UNIQUE`;
- `quantity > 0`; saldos, durações e valores não negativos; `starts_at_utc < ends_at_utc`; moeda de cada lançamento deve ser igual à da transação contábil;
- `order_lines` preserva a moeda e os valores contratados; o total do pedido é validado pelo serviço na transação e pode ser recalculado a partir das linhas e encargos;
- acesso a uma tabela de tenant começa pela autorização do `business_member` ativo. Endpoints não filtram apenas pelo e-mail do usuário;
- índices compostos começam pelo tenant: `(business_id, status, created_at)`, `(business_id, catalog_item_id, location_id)` e `(business_id, starts_at_utc)`;
- endereço de entrega do pedido é snapshot de campos atômicos para preservar o destino contratado mesmo que o cliente edite seu endereço depois.

## Transação da venda

1. Validar usuário, negócio ativo, moeda, preço atual e chave de idempotência.
2. Iniciar transação; reservar estoque com update condicional (on_hand - reserved >= quantidade) e reservar agenda se houver serviço.
3. Criar pedido e snapshots; criar pagamento pendente pelo provedor; gravar tarefa/outbox; confirmar transação.
4. Receber webhook assinado e único; validar valor/moeda/referência; em transação marcar liquidação, consumir reserva, criar lançamentos balanceados e liberar pedido para execução.
5. Em falha/expiração, liberar reserva; criar evento de auditoria. Em cancelamento após liquidação, iniciar estorno e reversão de razão.

## Migração do esquema atual

1. Criar businesses e business_members; gerar negócio por admin_profile existente e associação owner.
2. Associar products atuais ao negócio do owner_email quando houver; manter associação pendente em relatório quando não houver mapeamento seguro.
3. Criar categories, catalog_item_media e workflow_steps; expandir cada lista JSON com ordem estável e comparar contagem/checksum antes de remover as colunas legadas.
4. Adicionar business_id, currency e campos de snapshot de modo nullable, backfill, validar, depois aplicar NOT NULL em novas linhas.
5. Migrar endereços para colunas atômicas; pedidos antigos sem destino estruturado mantêm o texto original em campo de legado apenas para leitura, com acesso limitado.
6. Criar entregas, bookings, intent de pagamento e ledger em migration nova; não alterar migrations antigas.
7. Ler o banco real em modo somente leitura e gerar contagem/checksum antes de backfill. Fazer backup validado antes de produção.
