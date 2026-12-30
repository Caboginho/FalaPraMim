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
- acesso de vendedor autorizado para pedidos, produtos, compras, fornecedores
  e matérias-primas;
- sessão com token bearer armazenado localmente.

Essas telas aproveitam a API existente do projeto. Agendamento completo,
despacho com GPS, pagamento Pix confirmado por PSP, equipes multiempresa e
razão financeira do FalaPraMim! estão especificados em
`../../docs/FalaPraMim/` e ainda precisam de implementação. O cliente não deve
indicar pagamento confirmado até receber o estado confiável da API.

## Organização do código

- `lib/src/features/`: telas e fluxos de usuário;
- `lib/src/repositories/`: comunicação HTTP e conversão de dados;
- `lib/src/core/`: sessão, armazenamento local, cliente HTTP e componentes;
- `lib/src/models/`: modelos usados pelas telas e repositórios;
- `android/`, `ios/`, `web/`, `windows/`, `macos/`, `linux/`: alvos Flutter.

Os diagramas do FalaPraMim! ficam em `../../docs/FalaPraMim/uml/`; os diagramas
do projeto legado ficam em `../../docs/uml/`.
