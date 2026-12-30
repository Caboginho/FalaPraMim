# Dados de demonstração — FalaPraMim!

Última conferência: 30/12/2026. Os registros foram criados na API local de teste para que seja possível explorar navegação de cliente e gestão, catálogo, estoque, pedidos, equipe e agenda.

## Conteúdo carregado

- 12 negócios fictícios, todos marcados com DEMO: padaria, feira/hortifruti, empório, ateliê, salão, pet shop, oficina de bicicletas, serviços residenciais, mecânica automotiva, elétrica residencial, pedreiro/alvenaria e mobilidade/entregas.
- 64 itens no catálogo reproduzível: 37 mercadorias e 27 serviços, com preço positivo, categoria, imagens ilustrativas e estoque. Há itens abaixo do estoque mínimo para exercitar os avisos.
- 39 contas no conjunto reproduzível: 12 proprietários, 15 integrantes de equipe e 12 clientes. Motoristas e entregadores aparecem como prestadores e como integrantes com papel de courier.
- 24 pedidos na carga original, três em cada um dos oito negócios originais. Cada cliente tem um pedido de mercadoria e um de serviço; os estados cobrem pago, em execução, enviado, concluído e cancelado. Os quatro novos negócios não recebem pedidos históricos artificiais.
- 12 agendamentos de serviço em datas futuras, com horários locais no fuso America/Bahia.
- 4 entregas antigas ativas aparecem como `REQUESTED`; o pedido histórico cancelado tem entrega `CANCELED`. Nenhuma coordenada foi inventada no backfill.

As novas ofertas incluem diagnóstico automotivo, revisão de freios, instalação de tomada, revisão elétrica residencial, reparo de alvenaria, assentamento de revestimento, corrida urbana e entrega de pacote. As tarifas de transporte são valores-base fictícios para testar catálogo e pedido; não há cálculo por distância, despacho automático ou atribuição de corrida. Para pedidos de mercadoria com envio, a gestão pode atribuir manualmente um courier ativo e o entregador pode compartilhar um ponto GPS pelo app, com consentimento explícito. O ponto pode ser consultado no pedido e abre um mapa externo; não é uma rota ao vivo. A busca do catálogo procura por nome da oferta, categoria e nome do negócio, ignorando acentos e caixa (por exemplo, “MECANICO” encontra “mecânico”).

Nomes, e-mails, estoques, endereços e transações são sintéticos. Os endereços usam “Rua Simulada” e “Bairro Modelo”. Os registros não devem ser tratados como empresas, pessoas, ofertas ou vendas reais. As imagens de catálogo são ilustrações externas e dependem de conexão com a internet.

## Acesso e execução

Todas as contas abaixo terminam no domínio reservado .test e usam a mesma senha de demonstração informada na conversa. Essa senha não fica neste repositório. O seed cria usuários com a API normal e grava senhas com o mecanismo de autenticação da aplicação.

O conjunto está na API local da porta 18766, separada da API de desenvolvimento na porta 18765. O aplicativo de teste no telefone usa essa instância quando o encaminhamento ADB da porta está ativo. A API deve estar rodando para navegar nos dados; consulte /health e /docs em http://127.0.0.1:18766.

Para carregar em uma base local exclusiva de teste, inicie a API de demonstração na porta 18766 e, no diretório services/api, defina a variável FALAPRAMIM_DEMO_PASSWORD com uma senha de teste e execute:

    $env:FALAPRAMIM_DEMO_PASSWORD = 'senha-de-teste-com-12-caracteres-ou-mais'
    .\.venv\Scripts\python.exe scripts\seed_demo.py --confirm-demo-database

O script só aceita localhost na porta 18766 e exige --confirm-demo-database. Ele usa as rotas da API, não apaga dados e, se já encontrar a carga-base FALA-DEMO-v1, acrescenta ou confere apenas os quatro negócios dos novos nichos. Mantenha essa porta fora da internet e nunca use contas de demonstração em produção.

## Referências usadas

Os exemplos de categoria foram elaborados para cobrir pequenos negócios variados. Os preços são ilustrativos, arredondados e não são cópias de uma oferta comercial. A referência do Sebrae recomenda considerar custos, margem, público e concorrência ao formar preço; portanto os valores precisam ser recalculados para cada negócio real.

- [Sebrae Bahia — Como formar preços para MEI](https://sebrae.com.br/Sebrae/Portal%20Sebrae/UFs/BA/Anexos/Infogr%C3%A1fico%20-%20como%20formar%20pre%C3%A7os%20para%20MEI.pdf): metodologia de custo e margem e fatores de mercado.
- [Pesquisa de preços de salão em 2026](https://mulheresdopoder.com.br/tabela-de-precos-salao-de-beleza/): medianas publicadas para manicure, pedicure, unhas em gel, escova e corte; servem apenas como referência de faixa.
- [Pet Shop Liberdade — banho e tosa em Salvador](https://petshopliberdade.com.br/): preços publicados variam conforme porte e tipo de pelo; os serviços de demonstração usam valores-base para permitir testar o agendamento.
- [Sebrae — controle de estoque de mercadorias](https://meuatendimento.sebrae.com.br/sites/PortalSebrae/artigos/como-elaborar-o-controle-de-estoque-de-mercadorias%2C8e80438af1c92410VgnVCM100000b272010aRCRD): referência para entradas, saídas e saldo disponível.

## Limitações observadas no aplicativo

1. **Equipe:** owner e manager têm acesso às telas de gestão. Worker, courier e finance podem autenticar e têm associação ao negócio, mas ainda não possuem painéis e ações próprias no cliente; a gestão de pedidos na API também é restrita a owner/manager.
2. **Pagamento:** “Pix” é uma opção registrada no pedido. Não há integração com PSP, QR de cobrança, webhook, liquidação, estorno nem cálculo efetivo da taxa de 1%. Os estados usados na demonstração foram alterados manualmente pela gestão.
3. **Entrega:** o pedido aceita retirada ou endereço de envio. A entrega pode ser atribuída a um courier ativo do negócio e guardar um ponto GPS atual, enviado pelo entregador após confirmação no app. Não há cobertura geográfica, cotação por distância, rastreamento contínuo/segundo plano, ETA, rota calculada nem comprovante fotográfico.
4. **Agenda e trabalho:** a agenda bloqueia uma vaga por negócio e já impede conflitos. Ainda faltam disponibilidade por funcionário, turnos, feriados, visitas com check-in, registro/aprovação de horas e regras horistas.
5. **Estoque:** o catálogo permite saldo, reserva, mínimo e movimentações básicas. Compras e fornecedores ainda precisam ser integrados ao tenant do negócio; faltam múltiplos depósitos, validade/lote e reconciliação de inventário.
6. **Checkout:** cada pedido pertence a um negócio; não é possível juntar vendedores diferentes no mesmo carrinho.
7. **Dados do negócio:** faltam endereço estruturado e coordenadas do negócio, necessários para busca por proximidade, zonas de entrega e despacho.

## Melhorias priorizadas

1. Criar painéis separados por papel para equipe, entregador e financeiro, com permissões mínimas e trilha de auditoria.
2. Evoluir o despacho manual para oferta/aceite de corrida, eventos de coleta/entrega, atualização controlada dos pontos e ETA sem trilha histórica desnecessária.
3. Integrar sandbox de PSP Pix, webhook assinado, idempotência e razão de liquidação; só então calcular a tarifa de 1% em lançamentos auditáveis.
4. Modelar agenda por prestador, disponibilidade, pausas e visitas; adicionar registro de horas com confirmação e contestação.
5. Integrar compras e fornecedores ao mesmo business_id e ampliar estoque com locais, lotes/validade e conferência.
6. Definir contratos de endereço, cobertura e geolocalização com minimização de dados e retenção explícita.

## Verificação da carga

Na conferência da carga inicial, a API respondeu em /health; 34 de 34 contas autenticaram com a senha informada; cada um dos 12 clientes recebeu exatamente dois pedidos. O complemento de nichos mantém os pedidos existentes e acrescenta 5 contas, 4 negócios e 11 ofertas com preço; a API local confirmou o login dessas 5 contas e a busca de mecânico, eletricista, pedreiro, motorista e entrega. Esses dados validam a carga e a autenticação, mas não substituem o teste manual de cada tela em Android, Web e Windows.
