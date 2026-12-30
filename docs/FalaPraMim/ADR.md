# Decisões de arquitetura — FalaPraMim!

## ADR-001 — Uma API canônica

**Decisão:** web, mobile e desktop chamam a mesma API versionada.  
**Motivo:** evita divergência em preço, estoque, autorização e estado.  
**Condição atual:** Web, Android e Windows usam a base Flutter e API FalaPraMim!. Doceteria segue como protótipo histórico com SQLite próprio e não faz parte da operação canônica até migração explícita.

## ADR-002 — Conta não é negócio

**Decisão:** pessoa e negócio são entidades distintas; permissões pertencem a business_members.  
**Motivo:** uma pessoa pode trabalhar em mais de um negócio e um negócio pode ter várias funções sem criar contas duplicadas.

## ADR-003 — Dinheiro em minor units e moeda

**Decisão:** inteiro em centavos/unidade mínima e código ISO em todas as linhas.  
**Motivo:** evitar erro de float e mistura de moedas.

## ADR-004 — Pix por provedor; sem saldo próprio no MVP

**Decisão:** o PSP cria cobrança e confirma liquidação; aplicação valida webhook e reconcilia.  
**Motivo:** Pix é infraestrutura de pagamento com participantes institucionais. A plataforma não deve simular liquidação ou chamar moeda virtual de Pix.

## ADR-005 — Tarifa após liquidação

**Decisão:** 100 bps são lançados uma única vez após evento confirmado do PSP.  
**Motivo:** evita cobrar tarifa em tentativa falha ou repetida. Estorno é reversão vinculada, não edição.

## ADR-006 — Banco local versus produção

**Decisão:** SQLite para teste local simples; PostgreSQL para concorrência e operação multi-negócio.  
**Motivo:** o app atual já usa SQLite por padrão e Alembic; estoque/agenda concorrentes exigem controle transacional de produção.

## ADR-007 — GPS com finalidade limitada

**Decisão:** posição em tarefa ativa, com consentimento, precisão/retention minimizadas e fluxo manual alternativo.  
**Motivo:** entregar rastreio operacional sem rastreamento permanente da pessoa.

## ADR-008 — Aplicação desktop reutiliza a base Flutter

**Decisão:** empacotar a mesma aplicação Flutter para mobile, web e desktop; layout adapta navegação por largura.  
**Motivo:** uma regra de negócio e testes comuns; cada plataforma não mantém uma cópia divergente. Doceteria permanece como protótipo web independente até uma migração planejada.
