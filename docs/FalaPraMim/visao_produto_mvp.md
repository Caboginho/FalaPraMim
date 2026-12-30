# FalaPraMim! — visão do produto e MVPs

## Estado de implementação — 30/12/2026

O cliente Flutter funciona em Android, Web e Windows contra a mesma API. Uma conta pode comprar como cliente e criar negócio para oferecer produtos/serviços sem ganhar privilégio global de administrador. A API implementa negócio/membros, catálogo, pedido de um negócio, idempotência, estoque e reserva básica de serviço. Para serviço, há duração, expediente semanal por negócio, consulta de vagas, bloqueio de sobreposição e liberação no cancelamento/expiração. Ainda não há disponibilidade por prestador ou equipe; no MVP cada negócio comporta um atendimento por vez.

Senha/e-mail permanece como alternativa de login. O cliente Android e Web inclui login Google e vínculo explícito com uma conta local; IDs OAuth ainda precisam ser configurados no Google Cloud. O backend verifica assinatura, emissor, audiência e e-mail verificado. Cadastro administrativo global permanece exclusivo da operação da plataforma e não é necessário para uma pessoa vender.

Pix liquidado, tarifa de 1%, GPS/despacho, visita com check-in, trabalho horista e rede trabalhista continuam documentados como fases futuras. As migrations desta melhoria foram testadas em banco temporário; a base configurada localmente não foi migrada nesta etapa. Verifique autenticação e limites em [autenticacao_e_perfis.md](autenticacao_e_perfis.md).

### Cadastro de ofertas e preço

Produto e serviço exigem preço maior que zero, na moeda padrão do negócio. O cadastro destaca o preço no início do formulário e aceita centavos com vírgula ou ponto; a lista da loja também exibe o valor. Produto físico é cobrado por unidade. Serviço é cobrado por atendimento completo, com duração definida em minutos; preço por hora e deslocamento ainda não estão implementados. Estoque aparece só para produto físico; fotos, insumos e etapas ficam em detalhes opcionais.

### Nichos do mercado

O catálogo é multiempresa e não limita o cadastro a uma lista fechada de profissões: cada negócio pode publicar mercadorias e serviços em sua categoria. A demonstração cobre alimentação e feira, empório, ateliê, beleza, pet, oficina de bicicletas e manutenção residencial, além de mecânica automotiva, eletricista, pedreiro/alvenaria, motorista particular e entregas. A busca consulta nome da oferta, categoria e negócio sem exigir acentos. As tarifas de corrida e entrega nos dados fictícios são valores-base; preço por rota, despacho, atribuição de entregador e GPS continuam como evolução futura.

## Problema

Pequenos negócios vendem mercadorias, prestam serviços e organizam entregas em ferramentas separadas. O cliente repete dados; quem administra não enxerga estoque, agenda, equipe e cobrança no mesmo contexto. FalaPraMim! propõe um fluxo comum para qualquer ramo, mantendo diferenças de cada negócio como configuração de domínio.

## Atores

- **Visitante:** consulta negócios e ofertas públicas.
- **Cliente:** mantém endereços, compra, agenda, paga e acompanha.
- **Proprietário/gestor:** configura negócio, catálogo, estoque, horários, equipe, preços e políticas.
- **Prestador:** recebe serviço, confirma visita, registra início/fim, horas, materiais e resultado.
- **Entregador/motorista:** aceita entrega, segue instruções e publica eventos de retirada/entrega; GPS só durante corrida autorizada.
- **Financeiro do negócio:** consulta valores, tarifas, estornos e conciliação sem poder alterar eventos brutos do PSP.
- **Operação da plataforma:** modera risco e suporte com acesso mínimo e trilha de auditoria.
- **Representação trabalhista:** sindicatos, associações, secretarias e grupos independentes ficam fora do MVP e precisam de governança própria.

## Interfaces

| Interface | Trabalho principal | Navegação |
|---|---|---|
| Web (Flutter Web) | descobrir e comprar rapidamente; consulta e administração simples | responsiva, acessível, teclado e toque |
| Mobile (Flutter Android/iOS) | cliente, prestador e entregador em campo | mesmas regras e conta; recursos do dispositivo apenas com finalidade autorizada |
| Desktop (Flutter Windows) | gestão detalhada da empresa e operação diária | mesmas regras e conta; navegação lateral em janelas largas |

Os três formatos vêm do cliente Flutter e usam a mesma API. Doceteria ainda é um protótipo separado com banco próprio; não é considerada uma quarta fonte de dados nem satisfaz a integração comum até sua migração. Regras de preço, estoque, permissão, tarifa e transição de estado ficam no servidor.

## MVP 0 — Fundação

- Cadastro/login; perfis de pessoa e negócio separados.
- Um usuário pode participar de vários negócios; papel e permissões pertencem à associação usuário-negócio.
- A mesma pessoa pode comprar e contratar como cliente e também criar negócios para oferecer produtos ou serviços; a conta não ganha privilégio de plataforma ao fazer isso.
- Senha/e-mail e Google são alternativas para a mesma identidade; a vinculação com Google exige token verificado e prova dos dois acessos.
- Catálogo de produtos e serviços com preço em unidade monetária explícita.
- API REST versionada, migrations reproduzíveis, dados de demonstração sem dados pessoais reais.
- Banco local SQLite para desenvolvimento/testes; PostgreSQL para integração e produção.
- Auditoria de alteração de preço/estoque/status; proteção por negócio em toda rota administrativa.

**Aceite:** dois negócios diferentes não leem nem alteram os dados um do outro; as três interfaces consultam o mesmo catálogo; backup/restauração e migration testados.

## MVP 1 — Pedido ponta a ponta

- Busca por negócio e catálogo; carrinho do MVP restrito a um negócio por pedido, para não misturar responsáveis por entrega, estoque ou pagamento.
- Linha do pedido preserva nome, quantidade, preço e moeda contratados.
- Mercadoria: reserva de estoque em transação; baixa na confirmação comercial; estorno gera movimento compensatório, nunca edição do histórico.
- Serviço: duração estimada e janela semanal por negócio; cliente consulta vagas e cria uma reserva temporária ligada ao pedido. Preço por hora, deslocamento e limites de cobrança ainda não estão implementados.
- Entrega: origem e tarifa por negócio; cotação por distância e ETA estimado; despacho manual para a fila; aceite do entregador com proteção contra corrida duplicada; atribuição direta; eventos solicitado, aceito, coletado, em rota, entregue ou falhou.
- GPS: atualização a cada 15 segundos enquanto o entregador mantém a tela da corrida aberta, após consentimento e permissão do dispositivo. O app não rastreia em segundo plano; o servidor mantém somente o ponto mais recente e o remove ao encerrar.
- Pagamento: criar intenção Pix por PSP homologado ou sandbox; apresentar payload/QR apenas recebido do PSP; aguardar webhook validado. Tela do cliente nunca muda pagamento para pago.
- Tarifa: 100 pontos-base (1%) uma única vez por liquidação confirmada, sem acumular em retry; registrar gross, fee, seller_net, PSP fee e moeda.
- Razão de partidas dobradas e identificador do provedor; estorno cria lançamentos reversos ligados ao original.
- Cliente acompanha pedido/agenda; negócio atualiza etapas; suporte registra disputa e evidência.

**Aceite:** repetir a mesma requisição com a mesma chave de idempotência não cria dois pedidos, reservas, cobranças ou taxas; estoque não fica negativo; razão fecha em cada moeda; webhook não assinado é rejeitado; alteração de status fora da sequência é rejeitada.

## MVP 2 — Gestão comercial e de trabalho

- Fornecedores, compras, estoque por depósito/local, lotes e validade quando o ramo exigir.
- Disponibilidade de prestador, agenda compartilhada, visitas, deslocamento e apontamento de horas.
- Tarefas encadeadas por dependências; responsável e equipe registrados; impedimentos, aceite e conclusão.
- Turnos, pausas e compensação pactuada; alertas preventivos baseados em regra local versionada; registro de contestação, acidente e suporte.
- Entregas com atribuição por capacidade, comprovante, localização pontual e janela de retenção.
- Relatórios de vendas, margem, estoque, horas e pagamentos por período; exportação para contabilidade.

**Aceite:** alterações de jornada e pagamentos deixam trilha; relatório pode ser reconciliado com PSP e razão; pessoa pode baixar seus dados e pedir correção.

## Fora do MVP

- Custódia de saldo, carteira, crédito ou emissão de moeda virtual.
- Liquidação internacional com Pix. O Banco Central descreve o Pix como infraestrutura doméstica; internacionalização exigirá PSP e meios locais por jurisdição.
- Roteirização de Uber, cálculo de preço dinâmico, navegação turn-by-turn e despacho algorítmico em larga escala.
- Rede social pública, publicidade comportamental, eleição/filiação sindical ou administração de órgão público.
- Decisão automática sobre vínculo de emprego, produtividade punitiva ou elegibilidade trabalhista.

Cada item fora do MVP deve ficar como módulo futuro com dono, requisito de segurança, dependência legal e critério de aceite.
