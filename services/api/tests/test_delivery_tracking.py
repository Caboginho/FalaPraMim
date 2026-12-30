from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.session import get_db
from app.main import app


def test_shipping_order_has_separate_delivery_gps_lifecycle(tmp_path) -> None:
    engine = create_engine(
        f"sqlite:///{tmp_path / 'delivery.db'}",
        connect_args={"check_same_thread": False},
    )
    session_factory = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    Base.metadata.create_all(engine)

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    old_overrides = app.dependency_overrides.copy()
    old_session_factory = getattr(app.state, "session_factory", None)
    old_auth_secret = getattr(app.state, "auth_secret", None)
    app.state.session_factory = session_factory
    app.state.auth_secret = "test-auth-secret-long-enough-for-tests"
    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            owner = _register(client, "owner@delivery.test", "Dona da loja")
            courier = _register(client, "courier@delivery.test", "Entregador")
            customer = _register(client, "customer@delivery.test", "Contratante")
            owner_headers = owner["headers"]
            courier_headers = courier["headers"]
            customer_headers = customer["headers"]

            business = client.post(
                "/businesses",
                headers=owner_headers,
                json={"public_name": "Materiais da Obra"},
            )
            assert business.status_code == 201
            business_id = business.json()["id"]
            member = client.post(
                f"/businesses/{business_id}/members",
                headers=owner_headers,
                json={"email": "courier@delivery.test", "role": "courier"},
            )
            assert member.status_code == 201
            accepted = client.post(
                f"/businesses/{business_id}/members/{member.json()['id']}/accept",
                headers=courier_headers,
            )
            assert accepted.status_code == 200

            product = client.post(
                "/products",
                headers={**owner_headers, "X-Business-Id": business_id},
                json={
                    "kind": "product",
                    "name": "Saco de cimento",
                    "category": "Material de construção",
                    "price_cents": 4200,
                    "stock_qty": 8,
                    "min_stock_qty": 1,
                    "default_workflow_template": [],
                },
            )
            assert product.status_code == 201
            order_response = client.post(
                "/orders",
                headers=customer_headers,
                json={
                    "items": [{"product_id": product.json()["id"], "quantity": 2}],
                    "delivery_method": "shipping",
                    "payment_plan": "pix_full",
                    "shipping_address": "Rua da Obra, 25, Ilhéus - BA",
                },
            )
            assert order_response.status_code == 201
            order = order_response.json()
            delivery = order["delivery"]
            assert delivery["status"] == "REQUESTED"
            assert delivery["current_latitude"] is None
            assert order["status"] == "CREATED"

            assignment = client.post(
                f"/orders/{order['id']}/delivery/assign",
                headers=owner_headers,
                json={"courier_user_id": courier["user_id"]},
            )
            assert assignment.status_code == 200
            delivery_id = assignment.json()["id"]

            before_pickup = client.put(
                f"/deliveries/{delivery_id}/location",
                headers=courier_headers,
                json={
                    "latitude": -14.79,
                    "longitude": -39.04,
                    "accuracy_meters": 18,
                    "consent_confirmed": True,
                },
            )
            assert before_pickup.status_code == 409

            for next_status in ("ACCEPTED", "PICKED_UP"):
                response = client.patch(
                    f"/deliveries/{delivery_id}/status",
                    headers=courier_headers,
                    json={"status": next_status},
                )
                assert response.status_code == 200

            reassignment = client.post(
                f"/orders/{order['id']}/delivery/assign",
                headers=owner_headers,
                json={"courier_user_id": courier["user_id"]},
            )
            assert reassignment.status_code == 409

            no_consent = client.put(
                f"/deliveries/{delivery_id}/location",
                headers=courier_headers,
                json={
                    "latitude": -14.79,
                    "longitude": -39.04,
                    "accuracy_meters": 18,
                    "consent_confirmed": False,
                },
            )
            assert no_consent.status_code == 400

            location = client.put(
                f"/deliveries/{delivery_id}/location",
                headers=courier_headers,
                json={
                    "latitude": -14.79,
                    "longitude": -39.04,
                    "accuracy_meters": 18,
                    "consent_confirmed": True,
                },
            )
            assert location.status_code == 200
            assert location.json()["current_latitude"] == -14.79

            customer_view = client.get(
                f"/orders/{order['id']}", headers=customer_headers
            )
            assert customer_view.status_code == 200
            assert customer_view.json()["delivery"]["current_longitude"] == -39.04

            premature_completion = client.patch(
                f"/orders/{order['id']}/status",
                headers={**owner_headers, "X-Business-Id": business_id},
                json={"status": "COMPLETED"},
            )
            assert premature_completion.status_code == 409

            in_transit = client.patch(
                f"/deliveries/{delivery_id}/status",
                headers=courier_headers,
                json={"status": "IN_TRANSIT"},
            )
            assert in_transit.status_code == 200
            delivered = client.patch(
                f"/deliveries/{delivery_id}/status",
                headers=courier_headers,
                json={"status": "DELIVERED"},
            )
            assert delivered.status_code == 200
            assert delivered.json()["current_latitude"] is None
            assert delivered.json()["status"] == "DELIVERED"

            final_order = client.get(f"/orders/{order['id']}", headers=customer_headers)
            assert final_order.status_code == 200
            assert final_order.json()["status"] == "CREATED"
            assert final_order.json()["delivery"]["status"] == "DELIVERED"

            cancelable_order = client.post(
                "/orders",
                headers=customer_headers,
                json={
                    "items": [{"product_id": product.json()["id"], "quantity": 1}],
                    "delivery_method": "shipping",
                    "payment_plan": "pix_full",
                    "shipping_address": "Rua da Obra, 25, Ilhéus - BA",
                },
            )
            assert cancelable_order.status_code == 201
            canceled = client.post(
                f"/orders/{cancelable_order.json()['id']}/cancel",
                headers=customer_headers,
            )
            assert canceled.status_code == 200
            assert canceled.json()["delivery"]["status"] == "CANCELED"
            canceled_assignment = client.post(
                f"/orders/{cancelable_order.json()['id']}/delivery/assign",
                headers=owner_headers,
                json={"courier_user_id": courier["user_id"]},
            )
            assert canceled_assignment.status_code == 409
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(old_overrides)
        if old_session_factory is None:
            if hasattr(app.state, "session_factory"):
                del app.state.session_factory
        else:
            app.state.session_factory = old_session_factory
        if old_auth_secret is None:
            if hasattr(app.state, "auth_secret"):
                del app.state.auth_secret
        else:
            app.state.auth_secret = old_auth_secret
        engine.dispose()


def _register(client: TestClient, email: str, name: str) -> dict[str, object]:
    response = client.post(
        "/auth/register",
        json={"email": email, "name": name, "password": "senha-segura-123"},
    )
    assert response.status_code == 201
    data = response.json()
    return {
        "user_id": data["user"]["id"],
        "headers": {"Authorization": f"Bearer {data['access_token']}"},
    }
