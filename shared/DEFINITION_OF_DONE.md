# Critérios de conclusão — FalaPraMim!

## Aplicação

- Conta de cliente criada por e-mail e senha; API entrega token bearer assinado.
- Sessão revogada no logout e e-mail sem autenticação rejeitado como identidade.
- Catálogo, carrinho, criação de pedidos e cronograma do pedido funcionam com a API.
- Cliente consulta apenas os próprios pedidos.
- Usuário comum não se promove a administrador. A conta administrativa é provisionada com `ADMIN_SECRET`.
- Administrador autorizado cadastra e mantém perfil vendedor, produtos, estoque, pedidos, tarefas, compras, fornecedores e matérias-primas.
- Dados persistidos em SQLite ou PostgreSQL por migrações Alembic.
- README descreve requisitos, inicialização, testes, conta administrativa e limites da demonstração.
- Diagramas UML representam a API e os fluxos implementados.

## Verificações locais

```powershell
cd services/api
pytest -q
alembic upgrade head
cd ..\..\apps\mobile_flutter
flutter analyze
flutter test
```

## Limites fora da versão atual

- OAuth Google e integração com Drive/Sheets não estão configurados.
- Pagamento, notificações push e logística externa não estão conectados.
- A configuração local não deve ser exposta à internet sem TLS e revisão de implantação.
