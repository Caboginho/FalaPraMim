# Checklist de execução e validação — FalaPraMim!

## Preparar API local

1. Em `services/api`, copie `.env.example` para `.env` e configure `AUTH_SECRET`, `ADMIN_SECRET` e o banco.
2. Instale as dependências Python com `python -m pip install -e ".[dev]"`.
3. Rode `alembic upgrade head` e `seed-db`.
4. Inicie `uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`.
5. Confirme `GET /health` e abra `/docs`.

## Cliente

1. Em `apps/mobile_flutter`, rode `flutter pub get`, `flutter test` e `flutter analyze`.
2. Para emulador, execute com `--dart-define=API_BASE_URL=http://10.0.2.2:8000`.
3. Para telefone, use o IPv4 do computador ou encaminhe a porta USB com `adb reverse tcp:8000 tcp:8000` e defina `http://127.0.0.1:8000`.
4. Crie uma conta na aba **Config**, entre com senha, navegue pelo catálogo e teste carrinho e consulta de pedidos.
5. Confira que uma sessão expirada ou revogada pede novo login.

## Acesso de vendedor

1. Cadastre uma conta de uso local.
2. O operador promove o endereço com `/auth/bootstrap-admin` e o segredo configurado em `ADMIN_SECRET`.
3. Entre novamente para atualizar a sessão.
4. Complete o perfil de vendedor e teste gestão de produto, pedido, tarefa, compra, fornecedor e matéria-prima.
5. Confirme que uma conta comum recebe 403 ao tentar abrir rotas administrativas.

## Validação

- API: `pytest -q` em `services/api`.
- Migrações: `alembic upgrade head` em uma base de teste.
- Flutter: `flutter analyze` e `flutter test` em `apps/mobile_flutter`.
- Para teste em telefone, confirme que ele mostra produtos da API e que pedidos aparecem somente para a conta que os criou.
