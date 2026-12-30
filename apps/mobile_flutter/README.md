# FalaPraMim! — cliente Flutter

Este cliente é a base compartilhada para celular, navegador e desktop. As telas
chamam a API FastAPI em `../../services/api`; regras de preço, estoque,
permissão e estado do pedido devem permanecer no servidor. O diretório histórico
continua chamado `FalaPraMim!` no portfólio.

## Requisitos

- Flutter 3.50 ou superior e Dart 3.11 ou superior;
- Android SDK para Android;
- API iniciada em `http://localhost:8000`.

Na pasta `apps/mobile_flutter`, instale as dependências uma vez:

```powershell
flutter pub get
```

## Executar por plataforma

Com a API em execução em outro terminal:

```powershell
# Web (Chrome)
flutter run -d chrome --dart-define=API_BASE_URL=http://localhost:8000

# Desktop Windows
flutter run -d windows --dart-define=API_BASE_URL=http://localhost:8000

# Android Emulator
flutter run -d android --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

No telefone físico, use o IPv4 do computador e permita a porta da API na rede
local. Exemplo: `--dart-define=API_BASE_URL=http://192.168.0.10:8000`. O telefone
e o computador precisam estar na mesma rede. No Windows, a navegação lateral é
usada em janelas largas; em telas estreitas, a navegação fica na barra inferior.

Para gerar artefatos:

```powershell
flutter build web --dart-define=API_BASE_URL=https://api.exemplo.invalid
flutter build windows --dart-define=API_BASE_URL=https://api.exemplo.invalid
flutter build apk --dart-define=API_BASE_URL=https://api.exemplo.invalid
```

Substitua o endereço de exemplo pela URL HTTPS real da implantação. Não use
segredos no `--dart-define`: valores compilados no cliente são públicos.

## Funcionalidades presentes

- consulta de catálogo, carrinho e criação de pedido;
- cadastro, login, logout e consulta dos próprios pedidos;
- login por senha ou Google no Android/Web; vínculo explícito do Google a uma conta existente;
- compra de um único negócio por pedido, reserva de estoque e acompanhamento de estados;
- solicitação de serviços com expediente semanal, consulta de vagas e agendamento;
- acesso de vendedor autorizado para pedidos, produtos, compras, fornecedores
  e matérias-primas;
- sessão com token bearer armazenado localmente.

Essas telas aproveitam a API existente do projeto. O agendamento atual reserva
uma vaga por negócio; ainda faltam agenda individual por prestador, turnos e
apuração horista. A equipe já possui associação e funções no servidor, mas as
contas de trabalhador, entregador e financeiro ainda não têm painéis próprios
no cliente. Despacho com GPS, pagamento Pix confirmado por PSP e razão financeira
estão especificados em `../../docs/FalaPraMim/` e precisam de implementação.
O cliente não deve indicar pagamento confirmado até receber o estado confiável
da API.

Uma pessoa pode manter a mesma conta de cliente e criar um negócio para publicar
produtos ou serviços; essa ação não concede papel de administrador global. O
login Google exige os IDs OAuth da aplicação. O Windows continua com login por
senha até a implementação de um fluxo OAuth de navegador. Veja
`../../docs/FalaPraMim/autenticacao_e_perfis.md` para configuração e vínculo.

## Organização do código

- `lib/src/features/`: telas e fluxos de usuário;
- `lib/src/repositories/`: comunicação HTTP e conversão de dados;
- `lib/src/core/`: sessão, armazenamento local, cliente HTTP e componentes;
- `lib/src/models/`: modelos usados pelas telas e repositórios;
- `android/`, `ios/`, `web/`, `windows/`, `macos/`, `linux/`: alvos Flutter.

Os diagramas do FalaPraMim! ficam em `../../docs/FalaPraMim/uml/`; os diagramas
do projeto legado ficam em `../../docs/uml/`.
