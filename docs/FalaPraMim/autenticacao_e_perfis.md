# Autenticação e perfis de pessoa e negócio

## Um perfil, vários usos

A conta representa uma pessoa e mantém uma identidade única no FalaPraMim!. A pessoa pode comprar ou contratar como cliente e, na mesma conta, criar um ou mais negócios para anunciar mercadorias ou serviços. Criar um negócio não transforma a conta em administradora da plataforma nem remove os pedidos como cliente.

```mermaid
flowchart LR
  U[Conta da pessoa] --> C[Cliente: consulta, compra e agenda]
  U -->|cria negócio| B[Negócio]
  U -->|associação owner| M[Gestão do negócio]
  M --> P[Publica produtos e serviços]
  P --> K[Catálogo público]
  K -->|outro usuário solicita| O[Pedido ou agendamento]
  O --> B
```

A API já implementa essa separação: criar um negócio autenticado cria uma associação owner; publicar itens exige associação owner/manager ativa; catálogo e checkout são públicos para outros usuários autenticados. A pessoa proprietária também pode fazer pedidos em negócios alheios com a mesma conta.

## Administrador da plataforma e dono de negócio

- UserRole.ADMIN é uma permissão global da plataforma, concedida apenas por bootstrap com segredo de servidor. Ela não é um modo de vendedor.
- O dono de negócio continua UserRole.USER; sua permissão de oferta vem de business_members.role=owner.
- Manager é uma função de equipe em business_members e pode gerir o negócio autorizado.
- Worker, courier e finance não recebem direitos de proprietário. As telas e permissões operacionais específicas para esses papéis seguem como próxima etapa.
- AdminProfile é um cadastro legado com dados fiscais e bancários. Ele não é requisito para criar um negócio, listar itens ou solicitar ofertas.
- As rotas antigas de cadastro administrativo e de AdminProfile agora exigem papel de administrador da plataforma. Ativar negócio comercial não altera esse papel.

## Alternativas de login

Senha/e-mail permanece. No Android e na Web, o cliente Flutter oferece também “Continuar com Google” quando configurados os IDs OAuth. A autenticação manda um ID token ao backend, que confere assinatura/chaves do Google, emissor, validade, audiência autorizada e e-mail verificado antes de criar a sessão do FalaPraMim!.

```mermaid
sequenceDiagram
  actor Pessoa
  participant Cliente as App Flutter
  participant Google
  participant API as API FalaPraMim
  participant DB as Banco
  Pessoa->>Cliente: Toca Continuar com Google
  Cliente->>Google: Autentica
  Google-->>Cliente: ID token
  Cliente->>API: POST /auth/google com ID token
  API->>Google: Confere assinatura e validade
  API->>API: Confere iss, aud e email_verified
  API->>DB: Localiza pelo sub Google
  API-->>Cliente: JWT próprio da aplicação
```

O identificador estável Google sub associa a conta. O backend nunca aceita nome, e-mail ou ID de Google enviados sem token verificável. Se o e-mail Google já existir em uma conta local, o login não funde contas automaticamente. Entre primeiro com a senha existente e use “Vincular Google a esta conta” em Configurações. A conta mantém senha, pedidos, associações de negócio e histórico. O vínculo comprova ambos os acessos e é idempotente; outro usuário não pode reutilizar o mesmo Google sub.

## Configuração OAuth necessária

Os IDs de cliente são públicos, mas precisam ser criados no Google Cloud para este app. O segredo de cliente não é usado pelo Flutter nem enviado ao aplicativo. Nenhum Client ID está configurado na cópia atual, então a interface mostra o botão desativado até a configuração e a API responde 503 ao endpoint Google.

1. Crie um cliente OAuth do tipo Web para o backend, app Web e Web Identity Services. Cadastre as origens autorizadas de desenvolvimento (ex.: http://localhost:7357) e os domínios HTTPS de produção.
2. Crie um cliente OAuth Android para o pacote com.caboginho.falapramim e a impressão SHA-1 da assinatura usada no build. O client ID Web é usado como server client ID para receber o ID token destinado ao backend.
   Para o build de depuração desta máquina, a impressão local é `E5:CE:7A:15:E0:4A:D5:91:4C:E4:CB:B5:B8:37:31:49:48:07:23:F8`. Em produção, cadastre também a impressão do certificado de assinatura de release.
3. Defina GOOGLE_OAUTH_CLIENT_IDS no ambiente da API como a lista separada por vírgula das audiências Web aceitas. Não publique segredos no repositório.
4. Ao preparar a Web, substitua em apps/mobile_flutter/web/index.html o texto SUBSTITUA_PELO_GOOGLE_WEB_CLIENT_ID pelo client ID Web e compile com GOOGLE_WEB_CLIENT_ID e GOOGLE_SERVER_CLIENT_ID.
5. Ao preparar Android, compile com GOOGLE_SERVER_CLIENT_ID apontando para o client ID Web. A API precisa usar HTTPS em produção; tokens não devem ser registrados em logs.
6. Reinicie a API e inicie o app com os mesmos IDs. O client ID Web e os domínios autorizados devem corresponder. O endpoint /auth/google/status informa se a identidade ativa está vinculada.

O plugin oficial google_sign_in declara suporte a Android, iOS, macOS e Web; o app mantém e-mail/senha no Windows até ser implementado o fluxo OAuth via navegador para desktop. A implementação nativa Android e Web foi validada por testes com tokens simulados; a validação real de uma conta Google depende da configuração OAuth acima.

## Rotas

- POST /auth/register e POST /auth/login: conta local com senha.
- POST /auth/google: valida token e cria/recupera sessão local.
- POST /auth/google/link: vincula conta Google autenticada à sessão atual.
- GET /auth/google/status: consulta vínculo.
- POST /businesses: cria negócio e associação owner para a pessoa atual.
- GET/POST /products: consulta catálogo e publica mercadorias/serviços com associação válida.
- POST /orders: pessoa autenticada solicita uma oferta de outro negócio.

## Referências

- [Google: validar token de ID no backend](https://developers.google.com/identity/sign-in/web/backend-auth)
- [Google: boas práticas para Sign in with Google](https://developers.google.com/identity/siwg/best-practices)
- [google_sign_in — suporte e instalação Flutter](https://pub.dev/packages/google_sign_in)
- [google_sign_in_web — botão oficial GIS](https://pub.dev/packages/google_sign_in_web)
