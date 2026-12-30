# Documentação FalaPraMim!

Esta pasta define o modelo-alvo e os fluxos do ecossistema. Ela não declara
implementadas funcionalidades que ainda não existem no cliente ou na API.

## Leitura sugerida

1. [`visao_produto_mvp.md`](visao_produto_mvp.md) — atores, interfaces, escopo,
   critérios de aceite e itens posteriores;
2. [`fluxos_operacionais.md`](fluxos_operacionais.md) — compra/entrega,
   agendamento/serviço, tarefas e falhas;
3. [`modelo_dados.md`](modelo_dados.md) — banco existente, agenda e rastreio GPS
   implementados,
   desvios de normalização e esquema relacional-alvo;
4. [`ADR.md`](ADR.md) — decisões e motivos;
5. [`roadmap_e_governanca.md`](roadmap_e_governanca.md) — fases, trabalho,
   tarifa, moeda futura e governança comunitária;
6. [`referencias_tecnicas_e_legais.md`](referencias_tecnicas_e_legais.md) —
   fontes oficiais para revisão antes de implantação pública.

## Diagramas PlantUML

Os dados de teste, as contas de demonstração e as limitações atuais estão descritos em dados_de_demonstracao.md.
O fluxo de login alternativo, vínculo de conta e identidade comercial está em autenticacao_e_perfis.md.

- `uml/componentes.puml`: aplicações, API e serviços;
- `uml/casos_de_uso.puml`: atores e funções;
- `uml/modelo_dominio.puml`: contexto de domínio resumido;
- `uml/esquema_relacional_mvp.puml`: tabelas normalizadas do modelo-alvo;
- `uml/sequencia_compra_entrega.puml`: transação comercial e entrega;
- `uml/sequencia_rastreio_entrega_incremento1.puml`: fluxo de GPS pontual já
  implementado e seus limites;
- `uml/sequencia_cotacao_despacho_incremento1_1.puml`: cotação, despacho,
  aceite de corrida e GPS em primeiro plano;
- `uml/sequencia_servico_horista.puml`: visita e apuração de horas;
- `uml/sequencia_agendamento_mvp.puml`: expediente, vagas, conflito e cancelamento já implementados;
- `uml/futuro_representacao_trabalhista.puml`: sindicato, associação e espaço
  comunitário futuro.

O resumo executivo está em `Documentos/Portfolio/FalaPraMim/README.md`. O
protótipo web Doceteria e seu estado de integração estão descritos em
`Portfolio/Doceteria/docs/FalaPraMim/integracao_web.md`.
