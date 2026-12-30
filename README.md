# FalaPraMim! — API e cliente compartilhado

Esta é a base do ecossistema comercial FalaPraMim!, com cliente Flutter e API FastAPI. O MVP compartilhado permite criar negócios, convidar membros, publicar produtos ou serviços, consultar catálogo e gerar pedidos. Os pedidos pertencem a um único negócio; o estoque físico é reservado atomicamente e os clientes podem cancelar pedidos ainda não iniciados.

Esta base foi renomeada de CocadaBoa para FalaPraMim! e foi generalizada para negócios de diferentes segmentos. Web, Android e Windows usam as mesmas telas e regras Flutter e a mesma API. Doceteria continua sendo um protótipo web independente com banco próprio, sem sincronização com esta API.

## MVP implementado

- Negócios multiempresa, associação de membros e funções isoladas por negócio. Convites são criados para contas já cadastradas; o aceite ocorre no app.
- Catálogo de produtos e serviços, com nome do negócio e moeda exibidos ao cliente. Um carrinho aceita itens de um único negócio.
- Checkout autenticado com chave de idempotência. Reserva de estoque físico por 30 minutos; cancelamento libera reserva; conclusão pela gestão consome a quantidade reservada.
- Movimentos de estoque auditáveis e migrações Alembic com backfill de perfis e pedidos existentes.
- Ações de gestão verificam a associação e o papel da pessoa autenticada.
- Cadastro de produto/serviço exige preço maior que zero na moeda do negócio; o app mostra o preço por unidade ou por atendimento tanto no formulário quanto na lista da loja.
- A busca do mercado aceita nome da oferta, categoria ou negócio e ignora acentos e diferenças entre maiúsculas e minúsculas.
- A mesma conta mantém o papel de cliente e pode criar um negócio como proprietária para oferecer produtos ou serviços; a autorização de venda pertence ao negócio, não ao administrador global.
- Login por senha/e-mail continua disponível. Login Google para Android/Web e vínculo explícito a uma conta local estão implementados, condicionados à configuração dos Client IDs OAuth; o backend verifica o ID token.
- Entrega: a gestão configura origem e taxa base/quilômetro; cliente pode solicitar cotação por GPS; o pedido inclui o frete e a estimativa de distância/prazo. A gestão despacha a corrida ou atribui uma pessoa; entregadores ativos podem aceitar corridas disponíveis.
- Rastreamento: após aceite explícito, o app móvel pode enviar a posição a cada 15 segundos enquanto a tela da corrida está aberta. O envio para ao sair da tela ou colocar o app em segundo plano; o servidor mantém apenas a posição atual e remove-a ao encerrar.

O MVP também inclui agenda inicial por negócio, com expediente semanal, vagas em intervalos de 15 minutos, prevenção de conflitos e pedido vinculado ao agendamento. A confirmação de pagamento ainda é manual: não há PSP, cobrança ou liquidação Pix, nem cálculo/cobrança da tarifa de 1%. A estimativa de entrega sem serviço de rotas usa distância geográfica, fator configurado e velocidade média; um provedor de rotas só recebe coordenadas se `ROUTING_BASE_URL` for configurado. Ainda faltam agenda por prestador, apuração de horas, funções próprias de equipe/financeiro, depósitos e lotes de estoque e carrinho multiempresa. Consulte docs/FalaPraMim/ para separar funções atuais das etapas futuras.

## Dados de demonstração

O conjunto sintético para exploração do catálogo, estoque, pedidos, equipe e agenda está documentado em docs/FalaPraMim/dados_de_demonstracao.md. O script de carga só aceita a API local na porta 18766 e exige confirmação explícita; use uma base exclusiva de teste. Os cadastros, endereços, pedidos e estoques não representam pessoas nem transações reais.
## Requisitos

- Python 3.11 ou superior;
- Flutter 3.50 ou superior, com Dart 3.11 ou superior (use o SDK instalado em
  `apps/mobile_flutter/pubspec.yaml`);
- Android SDK para gerar/instalar a versão Android;
- Docker Compose é opcional.

## Preparar e iniciar a API

No PowerShell, na raiz do repositório:

```powershell
cd services/api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
```

Edite `services/api/.env`: gere um valor aleatório para `AUTH_SECRET`, troque
`ADMIN_SECRET` e confira `DATABASE_URL`. Use segredos exclusivos e não publique
o arquivo `.env`.

```powershell
python -m pip install -e ".[dev]"
alembic upgrade head
seed-db
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

A API fica em <http://127.0.0.1:8000>; documentação e testes interativos em
`/docs`; estado de saúde em `/health`. A migração local de senha adiciona os
campos necessários às contas existentes. O comando `seed-db` inclui dados de
demonstração para produtos, pedidos, fornecedores e compras.

Para testar a API isolada:

```powershell
pytest -q
```

### Criar conta administrativa

Cadastre uma conta pela tela Flutter. Depois, com `ADMIN_SECRET` configurado,
promova o e-mail cadastrado usando a API local:

```powershell
$headers = @{ "X-Admin-Secret" = "o-valor-configurado-em-ADMIN_SECRET" }
$body = @{ email = "seu-email@example.com" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/auth/bootstrap-admin -Headers $headers -ContentType "application/json" -Body $body
```

Entre novamente para renovar a sessão. O administrador pode completar o perfil
de vendedor em **Configurações**. A elevação automática de contas comuns fica
desativada por padrão.

## Executar o cliente Flutter

Em outro PowerShell:

```powershell
cd apps/mobile_flutter
flutter pub get
flutter analyze
flutter test
flutter run -d chrome --dart-define=API_BASE_URL=http://localhost:8000
```

Para emulador Android, use `http://10.0.2.2:8000`. Para aparelho físico,
inicie a API escutando na rede local (`--host 0.0.0.0`), permita a porta 8000
no firewall privado e passe o endereço IPv4 do computador:

```powershell
flutter run -d android --dart-define=API_BASE_URL=http://192.168.0.10:8000
```

Substitua o exemplo pelo IPv4 exibido por `ipconfig`. O telefone e o
computador precisam estar na mesma rede. A sessão do app guarda um token bearer
revogável; APIs protegidas nunca aceitam e-mail enviado como identidade.

## Docker opcional

Configure `services/api/.env` e execute:

```powershell
cd infra/docker
docker compose up --build
```

Consulte o `docker-compose.yml` para os serviços e portas definidos no ambiente
local.

## Estrutura e UML

- `apps/mobile_flutter/`: interface Flutter e cliente HTTP;
- `services/api/app/`: rotas, regras, modelos e autenticação;
- `services/api/alembic/`: migrações do banco;
- `services/api/seed/`: catálogo e dados de demonstração;
- `infra/docker/`: execução local em contêineres;
- `docs/uml/`: componentes, domínio e casos de uso.

## Especificação FalaPraMim!

Consulte `docs/FalaPraMim/` para os MVPs, modelo de dados, fluxos de compra,
entrega, serviço e equipe, decisões de arquitetura, referências e diagramas
PlantUML. O README do cliente Flutter descreve como executar os alvos web,
Android e Windows.

## Operações externas

O projeto está configurado para desenvolvimento e avaliação local. Antes de
expor o serviço publicamente, configure TLS, restrinja CORS, proteja uploads,
guarde segredos em um cofre, aplique controles de abuso e faça uma revisão de
segurança da implantação. O cliente aceita cadastro e senha e oferece login
Google no Android e na Web quando os clientes OAuth estão configurados. O
backend valida o ID token e permite vincular Google a uma conta existente sem
trocar a identidade da pessoa. No Windows, o login continua por e-mail e senha
até existir um fluxo OAuth desktop. Os dados de demonstração do seed não são
contas de produção.

Em `APP_ENV=local`, a API permite o servidor Flutter em `localhost` ou
`127.0.0.1`, inclusive em porta aleatória. Para outra origem, use
`APP_ENV=production` e informe as origens HTTPS separadas por vírgula em
`CORS_ALLOWED_ORIGINS`; uma origem fora da lista será recusada pelo navegador.
