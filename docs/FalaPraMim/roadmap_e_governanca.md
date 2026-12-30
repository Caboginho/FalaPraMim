# Roadmap, proteção ao trabalho e decisões comerciais

## MVP imediato

- Compartilhar API, tenant e banco entre web, mobile e desktop.
- Um pedido pertence a um negócio; carrinho com vários negócios fica para fase seguinte.
- Produtos e serviços, estoque, janela de agenda, pedido, reserva, tarefa, cotação/ETA estimado, despacho/aceite de corridas e GPS em primeiro plano após consentimento.
- Pix via PSP em ambiente sandbox; tarifa de 1% registrada somente após confirmação de liquidação.
- Sem custódia de dinheiro pela plataforma, saque de saldo interno ou token próprio.
- Admin por negócio com papéis; cliente vê seus pedidos; entregador/prestador vê apenas suas tarefas.

## Expansão operacional

- Depósitos, inventário por lote/validade, fornecedores, compras e reposição.
- Agenda por capacidade, recorrência, deslocamento, prestação horista e apontamento aprovado.
- Despacho por área/capacidade, mapa e GPS temporário; regras de segurança e retenção.
- App desktop para administração densa, importação/exportação e conciliação.
- Localização internacional da interface, moeda, fuso, impostos e PSP por país.

## Rede trabalhista e social (futuro)

- Espaços comunitários moderados, organizações com estatuto público, filiação voluntária, representação e grupos locais.
- Sindicatos e associações têm administração independente; a empresa contratante não modera sua representação.
- Denúncia segura, recurso contra moderação e trilha de auditoria; não vender perfil sindical ou dados sensíveis.
- Secretarias e órgãos públicos entram somente após análise de mandato, identidade institucional, acesso, retenção e transparência.

## Condições dignas de trabalho

FalaPraMim! pode apoiar transparência, não certificar conformidade constitucional. O sistema deverá registrar contrato/política aplicável, valor acordado, tempo, pausas, custos, instruções de segurança, acidente, contestação e resposta do negócio. Regras de jornada e descanso precisam ser versionadas por jurisdição e revistas por profissional habilitado. Um alerta é indício para revisão, não prova de infração ou de vínculo.

Princípios de produto:
- mostrar ao prestador taxa, valor bruto, descontos, tarifa, líquido esperado, prazo e responsável pelo pagamento antes do aceite;
- não penalizar automaticamente ausência de GPS, recusa de tarefa ou contestação;
- permitir correção e recurso com protocolo e resposta auditável;
- coletar localização somente para operação ativa, nunca vigiar turno inteiro sem finalidade;
- separar métricas de segurança/qualidade de ranking punitivo;
- limitar acesso a identidade, contato, saúde, localização e dados sindicais;
- exportar registro individual e corrigir dado incorreto.

## Tarifa e dinheiro

A taxa inicial de 1% deve ser documentada em contrato comercial, calculada em pontos-base, com regra de arredondamento e base de incidência clara. Não é lucro líquido: tarifas do PSP, impostos, estornos, disputas e custos são separados. Uma taxa pode depender de país, ramo, meio de pagamento e contrato. Nenhum valor fica disponível como carteira FalaPraMim! no MVP.

Pix é uma forma de transferência/pagamento em reais operada por instituições participantes. A infraestrutura do Pix não deve ser descrita como moeda global. Para outros países será preciso escolher meios de pagamento locais e tratar câmbio, impostos, privacidade e liquidação no local.

## Moeda virtual futura

Fase futura só após parecer jurídico/regulatório e parceiro apropriado. Exige análise sobre emissão, custódia, resgate, prevenção a fraude/lavagem, reservas, insolvência, tributação e direitos do usuário. Usar ledger de partidas dobradas e reservas auditáveis; nunca representar pontos promocionais como reais nem misturar carteira de cliente com razão operacional.

## Riscos e dependências

- PSP: conta de recebedor, split, webhook, chargeback/estorno, idempotência, credenciais e conciliação.
- Privacidade: bases legais, transparência, direitos do titular, minimização, retenção e resposta a incidente.
- Trabalho: natureza da relação, pisos/regras coletivas, jornada e segurança variam conforme atividade/local.
- GPS: cobertura ruim, bateria, segurança física e retenção.
- Escala: concorrência de estoque, disponibilidade e webhooks; Postgres, filas, observabilidade e recuperação.
- Internacional: fuso, moeda, tributação, documentos e suporte local.
