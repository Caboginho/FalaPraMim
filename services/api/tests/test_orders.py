from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.session import get_db
from app.main import app


def _create_client(tmp_path) -> TestClient:
    db_path = tmp_path / "test.db"
    engine = create_engine(
        f"sqlite:///{db_path}", connect_args={"check_same_thread": False}
    )
    TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    Base.metadata.create_all(engine)
    app.state.session_factory = TestingSessionLocal
    app.state.admin_secret = "test-secret"
    app.state.auth_secret = "test-auth-secret-long-enough-for-tests"
    app.state.allow_self_admin_upgrade = True
    app.dependency_overrides[get_db] = _override_get_db(TestingSessionLocal)
    return TestClient(app)


def _override_get_db(session_factory):
    def _override():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    return _override


def _register(client: TestClient, email: str) -> dict[str, str]:
    response = client.post(
        "/auth/register",
        json={
            "email": email,
            "name": "Pessoa de teste",
            "password": "senha-segura-123",
        },
    )
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _bootstrap_seller(client: TestClient, email: str) -> dict[str, str]:
    headers = _register(client, email)
    bootstrap = client.post(
        "/auth/bootstrap-admin",
        headers={"X-Admin-Secret": "test-secret"},
        json={"email": email},
    )
    assert bootstrap.status_code == 200

    profile = client.post(
        "/auth/upgrade-admin",
        headers=headers,
        json={
            "business_name": "Loja de teste",
            "contact_name": "Pessoa de teste",
            "phone": "0000000000",
            "address_line": "Rua de teste",
            "city": "Ilhéus",
            "state": "BA",
            "postal_code": "00000-000",
            "cpf_cnpj": "00000000000",
            "pix_key": "teste@example.invalid",
            "bank_name": "Banco de teste",
            "bank_agency": "0001",
            "bank_account": "00000",
        },
    )
    assert profile.status_code == 200
    return headers


def test_create_order_generates_tasks(tmp_path):
    client = _create_client(tmp_path)

    start = datetime.now(UTC)
    admin_headers = _bootstrap_seller(client, "admin@local.test")

    product = client.post(
        "/products",
        headers=admin_headers,
        json={
            "kind": "product",
            "name": "Kit CocadaBoa - 4 unidades",
            "description": None,
            "price_cents": 2000,
            "is_active": True,
            "stock_qty": 10,
            "default_workflow_template": [
                {"title": "Producao", "due_days_offset": 1},
                {"title": "Embalagem"},
                {"title": "Entrega/Retirada"},
            ],
        },
    )
    assert product.status_code == 201
    product_id = product.json()["id"]

    customer_headers = _register(client, "user@local.test")
    order = client.post(
        "/orders",
        headers=customer_headers,
        json={"items": [{"product_id": product_id, "quantity": 2}]},
    )
    assert order.status_code == 201
    payload = order.json()
    assert payload["status"] == "CREATED"
    assert payload["total_cents"] == 4000
    tasks = payload["schedule"]["tasks"]
    assert len(tasks) == 3
    assert [task["position"] for task in tasks] == [1, 2, 3]
    assert tasks[0]["depends_on_task_id"] is None
    assert tasks[1]["depends_on_task_id"] == tasks[0]["id"]
    assert tasks[2]["depends_on_task_id"] == tasks[1]["id"]
    assert tasks[0]["due_at"] is not None
    due_at = datetime.fromisoformat(tasks[0]["due_at"])
    assert due_at.utcoffset() == timedelta(0)
    assert due_at >= start
    assert due_at <= start + timedelta(days=2)

    client.close()


def test_order_access_permissions(tmp_path):
    client = _create_client(tmp_path)
    admin_headers = _bootstrap_seller(client, "admin@local.test")

    product = client.post(
        "/products",
        headers=admin_headers,
        json={
            "kind": "product",
            "name": "Kit CocadaBoa - 8 unidades",
            "description": None,
            "price_cents": 4000,
            "is_active": True,
            "stock_qty": 10,
            "default_workflow_template": [{"title": "Producao"}],
        },
    )
    product_id = product.json()["id"]

    owner_headers = _register(client, "owner@local.test")
    order = client.post(
        "/orders",
        headers=owner_headers,
        json={"items": [{"product_id": product_id, "quantity": 1}]},
    )
    order_id = order.json()["id"]

    other_headers = _register(client, "other@local.test")
    forbidden = client.get(f"/orders/{order_id}", headers=other_headers)
    assert forbidden.status_code == 403

    allowed = client.get(f"/orders/{order_id}", headers=admin_headers)
    assert allowed.status_code == 200

    client.close()


def test_development_cors_allows_localhost_and_rejects_other_origins(tmp_path):
    client = _create_client(tmp_path)

    allowed_origin = "http://localhost:52345"
    allowed = client.options(
        "/health",
        headers={
            "Origin": allowed_origin,
            "Access-Control-Request-Method": "GET",
        },
    )
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == allowed_origin

    blocked = client.options(
        "/health",
        headers={
            "Origin": "https://attacker.invalid",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert blocked.status_code == 400
    assert "access-control-allow-origin" not in blocked.headers

    client.close()


def test_order_stage_sorting_with_service(tmp_path):
    client = _create_client(tmp_path)
    admin_headers = _bootstrap_seller(client, "admin@local.test")

    kit = client.post(
        "/products",
        headers=admin_headers,
        json={
            "kind": "product",
            "name": "Kit CocadaBoa - 12 unidades",
            "description": None,
            "price_cents": 6000,
            "is_active": True,
            "stock_qty": 10,
            "default_workflow_template": [
                {"title": "Producao", "stage": 10},
                {"title": "Embalagem", "stage": 20},
                {"title": "Entrega/Retirada", "stage": 30},
            ],
        },
    )
    service = client.post(
        "/products",
        headers=admin_headers,
        json={
            "kind": "service",
            "name": "Embalagem premium",
            "description": None,
            "price_cents": 1200,
            "is_active": True,
            "default_workflow_template": [{"title": "Embalagem premium", "stage": 20}],
        },
    )
    kit_id = kit.json()["id"]
    service_id = service.json()["id"]
    business_id = service.json()["business_id"]
    local_timezone = ZoneInfo("America/Bahia")
    service_day = datetime.now(local_timezone).date() + timedelta(days=1)
    hours = client.put(
        f"/businesses/{business_id}/service-hours",
        headers=admin_headers,
        json={
            "days": [
                {
                    "weekday": service_day.weekday(),
                    "opens_minute": 540,
                    "closes_minute": 1020,
                }
            ]
        },
    )
    assert hours.status_code == 200, hours.text
    appointment_start = datetime.combine(
        service_day, time(10, 0), tzinfo=local_timezone
    )

    customer_headers = _register(client, "customer@local.test")
    order = client.post(
        "/orders",
        headers=customer_headers,
        json={
            "items": [
                {"product_id": kit_id, "quantity": 1},
                {"product_id": service_id, "quantity": 1},
            ],
            "appointment_start_at": appointment_start.isoformat(),
        },
    )
    assert order.status_code == 201, order.text
    tasks = order.json()["schedule"]["tasks"]
    titles = [task["title"] for task in tasks]
    assert titles.index("Embalagem premium") < titles.index("Entrega/Retirada")

    client.close()


def test_service_booking_offers_slots_prevents_overlap_and_releases_on_cancel(
    tmp_path,
):
    client = _create_client(tmp_path)
    owner = _register(client, "agenda-owner@local.test")
    business = _create_business(client, owner, "Agenda Exemplo")
    service_response = client.post(
        "/products",
        headers={**owner, "X-Business-Id": business["id"]},
        json={
            "kind": "service",
            "name": "Visita técnica",
            "price_cents": 5000,
            "duration_minutes": 60,
            "default_workflow_template": [{"title": "Realizar visita"}],
        },
    )
    assert service_response.status_code == 201, service_response.text
    service = service_response.json()
    assert service["duration_minutes"] == 60

    timezone = ZoneInfo("America/Bahia")
    service_day = datetime.now(timezone).date() + timedelta(days=1)
    hours = client.put(
        f"/businesses/{business['id']}/service-hours",
        headers=owner,
        json={
            "days": [
                {
                    "weekday": service_day.weekday(),
                    "opens_minute": 540,
                    "closes_minute": 1020,
                }
            ]
        },
    )
    assert hours.status_code == 200, hours.text
    slot_request = {
        "date": service_day.isoformat(),
        "items": [{"product_id": service["id"], "quantity": 1}],
    }
    slots = client.post(
        f"/businesses/{business['id']}/available-service-slots", json=slot_request
    )
    assert slots.status_code == 200, slots.text
    assert slots.json()
    first_slot = slots.json()[0]

    customer = _register(client, "agenda-customer@local.test")
    order_payload = {
        "items": [{"product_id": service["id"], "quantity": 1}],
        "appointment_start_at": first_slot["starts_at"],
    }
    order = client.post("/orders", headers=customer, json=order_payload)
    assert order.status_code == 201, order.text
    booking = order.json()["appointment"]
    assert booking["status"] == "pending_payment"
    assert booking["ends_at"] > booking["starts_at"]

    occupied_slots = client.post(
        f"/businesses/{business['id']}/available-service-slots", json=slot_request
    )
    assert occupied_slots.status_code == 200
    assert first_slot["starts_at"] not in {
        slot["starts_at"] for slot in occupied_slots.json()
    }
    conflict = client.post("/orders", headers=customer, json=order_payload)
    assert conflict.status_code == 409

    canceled = client.post(f"/orders/{order.json()['id']}/cancel", headers=customer)
    assert canceled.status_code == 200, canceled.text
    assert canceled.json()["appointment"]["status"] == "canceled"
    reopened_slots = client.post(
        f"/businesses/{business['id']}/available-service-slots", json=slot_request
    )
    assert first_slot["starts_at"] in {
        slot["starts_at"] for slot in reopened_slots.json()
    }
    client.close()


def test_self_admin_upgrade_is_disabled_by_default(tmp_path):
    client = _create_client(tmp_path)
    app.state.allow_self_admin_upgrade = False

    response = client.post(
        "/auth/upgrade-admin",
        headers=_register(client, "member@local.test"),
        json={
            "business_name": "Loja de teste",
            "contact_name": "Pessoa de teste",
            "phone": "0000000000",
            "address_line": "Rua de teste",
            "city": "Ilhéus",
            "state": "BA",
            "postal_code": "00000-000",
            "cpf_cnpj": "00000000000",
            "pix_key": "teste@example.invalid",
            "bank_name": "Banco de teste",
            "bank_agency": "0001",
            "bank_account": "00000",
        },
    )

    assert response.status_code == 403
    client.close()


def test_bootstrapped_admin_can_complete_seller_profile_when_self_upgrade_is_disabled(
    tmp_path,
):
    client = _create_client(tmp_path)
    app.state.allow_self_admin_upgrade = False
    headers = _register(client, "seller@local.test")
    bootstrap = client.post(
        "/auth/bootstrap-admin",
        headers={"X-Admin-Secret": "test-secret"},
        json={"email": "seller@local.test"},
    )
    assert bootstrap.status_code == 200

    response = client.post(
        "/auth/upgrade-admin",
        headers=headers,
        json={
            "business_name": "Loja aprovada",
            "contact_name": "Pessoa responsável",
            "phone": "0000000000",
            "address_line": "Rua de teste",
            "city": "Ilhéus",
            "state": "BA",
            "postal_code": "00000-000",
            "cpf_cnpj": "00000000000",
            "pix_key": "teste@example.invalid",
            "bank_name": "Banco de teste",
            "bank_agency": "0001",
            "bank_account": "00000",
        },
    )

    assert response.status_code == 200
    client.close()


def test_password_login_is_normalized_and_raw_email_header_is_rejected(tmp_path):
    client = _create_client(tmp_path)
    headers = _register(client, "person@example.test")

    login = client.post(
        "/auth/login",
        json={"email": " PERSON@EXAMPLE.TEST ", "password": "senha-segura-123"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["email"] == "person@example.test"
    assert client.get("/me", headers=headers).status_code == 200
    assert (
        client.get("/me", headers={"X-User-Email": "person@example.test"}).status_code
        == 401
    )

    client.close()


def test_logout_revokes_existing_access_token(tmp_path):
    client = _create_client(tmp_path)
    headers = _register(client, "person@example.test")

    assert client.post("/auth/logout", headers=headers).status_code == 200
    assert client.get("/me", headers=headers).status_code == 401
    client.close()


def _create_business(client: TestClient, headers: dict[str, str], name: str) -> dict:
    response = client.post(
        "/businesses",
        headers=headers,
        json={
            "public_name": name,
            "tax_country": "br",
            "timezone": "America/Bahia",
            "default_currency": "brl",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _create_product(
    client: TestClient, headers: dict[str, str], business_id: str, name: str
) -> dict:
    response = client.post(
        "/products",
        headers={**headers, "X-Business-Id": business_id},
        json={
            "kind": "product",
            "name": name,
            "price_cents": 1250,
            "default_workflow_template": [{"title": "Separar pedido"}],
            "stock_qty": 10,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_business_membership_and_catalog_are_tenant_scoped(tmp_path):
    client = _create_client(tmp_path)
    owner_a = _register(client, "owner-a@local.test")
    owner_b = _register(client, "owner-b@local.test")
    business_a = _create_business(client, owner_a, "Mercado da Praia")
    business_b = _create_business(client, owner_b, "Armazém do Centro")
    product = _create_product(client, owner_a, business_a["id"], "Cesta da Praia")

    assert product["business_id"] == business_a["id"]
    assert product["business_name"] == "Mercado da Praia"
    assert product["currency"] == "BRL"
    assert "owner_email" not in product
    assert (
        client.get(f"/products?business_id={business_a['id']}").json()[0]["id"]
        == product["id"]
    )

    cross_tenant_update = client.put(
        f"/products/{product['id']}",
        headers={**owner_b, "X-Business-Id": business_b["id"]},
        json={"name": "Produto tomado"},
    )
    assert cross_tenant_update.status_code == 404
    client.close()


def test_business_invitation_requires_the_invited_account_to_accept(tmp_path):
    client = _create_client(tmp_path)
    owner = _register(client, "owner@local.test")
    courier = _register(client, "courier@local.test")
    business = _create_business(client, owner, "Entregas Bahia")

    invitation = client.post(
        f"/businesses/{business['id']}/members",
        headers=owner,
        json={"email": "courier@local.test", "role": "courier"},
    )
    assert invitation.status_code == 201
    assert invitation.json()["status"] == "invited"
    assert (
        client.get(f"/businesses/{business['id']}", headers=courier).status_code == 403
    )

    accepted = client.post(
        f"/businesses/{business['id']}/members/{invitation.json()['id']}/accept",
        headers=courier,
    )
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "active"
    assert (
        client.get(f"/businesses/{business['id']}", headers=courier).status_code == 200
    )
    client.close()


def test_business_team_role_and_status_changes_preserve_owner_access(tmp_path):
    client = _create_client(tmp_path)
    owner = _register(client, "team-owner@local.test")
    manager = _register(client, "team-manager@local.test")
    worker = _register(client, "team-worker@local.test")
    outsider = _register(client, "team-outsider@local.test")
    business = _create_business(client, owner, "Equipe de teste")

    def invite_and_accept(headers, email, role):
        response = client.post(
            f"/businesses/{business['id']}/members",
            headers=headers,
            json={"email": email, "role": role},
        )
        assert response.status_code == 201, response.text
        member = response.json()
        account = {
            "team-manager@local.test": manager,
            "team-worker@local.test": worker,
        }[email]
        accepted = client.post(
            f"/businesses/{business['id']}/members/{member['id']}/accept",
            headers=account,
        )
        assert accepted.status_code == 200, accepted.text
        return member

    manager_member = invite_and_accept(owner, "team-manager@local.test", "manager")
    worker_member = invite_and_accept(manager, "team-worker@local.test", "worker")

    update = client.patch(
        f"/businesses/{business['id']}/members/{worker_member['id']}",
        headers=manager,
        json={"role": "courier", "status": "suspended"},
    )
    assert update.status_code == 200, update.text
    assert update.json()["role"] == "courier"
    assert update.json()["status"] == "suspended"

    owner_update = client.patch(
        f"/businesses/{business['id']}/members/{manager_member['id']}",
        headers=manager,
        json={"role": "owner"},
    )
    assert owner_update.status_code == 403

    owner_member = next(
        member
        for member in client.get(
            f"/businesses/{business['id']}/members", headers=owner
        ).json()
        if member["role"] == "owner"
    )
    last_owner_suspend = client.patch(
        f"/businesses/{business['id']}/members/{owner_member['id']}",
        headers=owner,
        json={"status": "suspended"},
    )
    assert last_owner_suspend.status_code == 409
    assert (
        client.get(
            f"/businesses/{business['id']}/members", headers=outsider
        ).status_code
        == 403
    )
    client.close()


def test_checkout_keeps_a_product_snapshot_and_cannot_mix_businesses(tmp_path):
    client = _create_client(tmp_path)
    owner_a = _register(client, "owner-a@local.test")
    owner_b = _register(client, "owner-b@local.test")
    business_a = _create_business(client, owner_a, "Comércio A")
    business_b = _create_business(client, owner_b, "Comércio B")
    product_a = _create_product(client, owner_a, business_a["id"], "Nome original")
    product_b = _create_product(client, owner_b, business_b["id"], "Outro item")
    customer = _register(client, "customer@local.test")

    mixed_order = client.post(
        "/orders",
        headers=customer,
        json={
            "items": [
                {"product_id": product_a["id"], "quantity": 1},
                {"product_id": product_b["id"], "quantity": 1},
            ]
        },
    )
    assert mixed_order.status_code == 409

    order = client.post(
        "/orders",
        headers=customer,
        json={"items": [{"product_id": product_a["id"], "quantity": 1}]},
    )
    assert order.status_code == 201, order.text
    order_body = order.json()
    assert order_body["business_id"] == business_a["id"]
    assert order_body["currency"] == "BRL"
    assert order_body["items"][0]["name_snapshot"] == "Nome original"

    client.put(
        f"/products/{product_a['id']}",
        headers={**owner_a, "X-Business-Id": business_a["id"]},
        json={"name": "Nome atualizado"},
    )
    historical_order = client.get(
        f"/orders/{order_body['id']}", headers=customer
    ).json()
    assert historical_order["items"][0]["name_snapshot"] == "Nome original"
    client.close()


def test_checkout_reserves_inventory_idempotently_and_finalizes_stock(tmp_path):
    client = _create_client(tmp_path)
    owner = _register(client, "inventory-owner@local.test")
    business = _create_business(client, owner, "Estoque Exemplo")
    product = _create_product(client, owner, business["id"], "Produto com saldo")
    customer = _register(client, "inventory-customer@local.test")
    checkout = {
        "items": [{"product_id": product["id"], "quantity": 2}],
    }

    first = client.post(
        "/orders",
        headers={**customer, "Idempotency-Key": "checkout-estoque-001"},
        json=checkout,
    )
    assert first.status_code == 201, first.text
    repeated = client.post(
        "/orders",
        headers={**customer, "Idempotency-Key": "checkout-estoque-001"},
        json=checkout,
    )
    assert repeated.status_code == 201
    assert repeated.json()["id"] == first.json()["id"]

    listing = client.get(f"/products?business_id={business['id']}").json()
    assert listing[0]["stock_qty"] == 10
    assert listing[0]["reserved_stock_qty"] == 2
    assert listing[0]["available_stock_qty"] == 8

    different_request = client.post(
        "/orders",
        headers={**customer, "Idempotency-Key": "checkout-estoque-001"},
        json={"items": [{"product_id": product["id"], "quantity": 1}]},
    )
    assert different_request.status_code == 409

    completed = client.patch(
        f"/orders/{first.json()['id']}/status",
        headers={**owner, "X-Business-Id": business["id"]},
        json={"status": "COMPLETED"},
    )
    assert completed.status_code == 200, completed.text
    listing = client.get(f"/products?business_id={business['id']}").json()
    assert listing[0]["stock_qty"] == 8
    assert listing[0]["reserved_stock_qty"] == 0
    assert listing[0]["available_stock_qty"] == 8

    client.close()


def test_customer_cancel_releases_stock_reservation(tmp_path):
    client = _create_client(tmp_path)
    owner = _register(client, "cancel-owner@local.test")
    business = _create_business(client, owner, "Cancelamento")
    product = _create_product(client, owner, business["id"], "Item cancelável")
    customer = _register(client, "cancel-customer@local.test")
    order = client.post(
        "/orders",
        headers=customer,
        json={"items": [{"product_id": product["id"], "quantity": 3}]},
    )
    assert order.status_code == 201

    canceled = client.post(f"/orders/{order.json()['id']}/cancel", headers=customer)
    assert canceled.status_code == 200, canceled.text
    assert canceled.json()["status"] == "CANCELED"
    listing = client.get(f"/products?business_id={business['id']}").json()
    assert listing[0]["reserved_stock_qty"] == 0
    assert listing[0]["available_stock_qty"] == 10
    client.close()


def test_checkout_stock_failure_rolls_back_all_reservations(tmp_path):
    client = _create_client(tmp_path)
    owner = _register(client, "atomic-owner@local.test")
    business = _create_business(client, owner, "Pedido Atômico")
    available = _create_product(client, owner, business["id"], "Item disponível")
    out_of_stock_response = client.post(
        "/products",
        headers={**owner, "X-Business-Id": business["id"]},
        json={
            "kind": "product",
            "name": "Item esgotado",
            "price_cents": 2500,
            "default_workflow_template": [],
            "stock_qty": 0,
        },
    )
    assert out_of_stock_response.status_code == 201
    out_of_stock = out_of_stock_response.json()
    customer = _register(client, "atomic-customer@local.test")

    failed = client.post(
        "/orders",
        headers=customer,
        json={
            "items": [
                {"product_id": available["id"], "quantity": 2},
                {"product_id": out_of_stock["id"], "quantity": 1},
            ]
        },
    )
    assert failed.status_code == 409
    listing = client.get(f"/products?business_id={business['id']}").json()
    item = next(item for item in listing if item["id"] == available["id"])
    assert item["available_stock_qty"] == 10
    assert item["reserved_stock_qty"] == 0
    client.close()
