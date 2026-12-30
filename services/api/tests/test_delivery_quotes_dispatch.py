from __future__ import annotations

import math

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app


def test_delivery_quote_dispatch_and_accept_flow(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("ROUTING_BASE_URL", "")
    get_settings.cache_clear()
    engine = create_engine(
        f"sqlite:///{tmp_path / 'delivery-quote.db'}",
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
            owner = _register(client, "owner@quote.test", "Dona da loja")
            courier = _register(client, "courier@quote.test", "Entregador")
            other_courier = _register(
                client, "other-courier@quote.test", "Outro entregador"
            )
            customer = _register(client, "customer@quote.test", "Cliente")
            owner_headers = owner["headers"]
            courier_headers = courier["headers"]
            other_headers = other_courier["headers"]
            customer_headers = customer["headers"]

            business_response = client.post(
                "/businesses",
                headers=owner_headers,
                json={"public_name": "Depósito Central"},
            )
            assert business_response.status_code == 201
            business_id = business_response.json()["id"]
            logistics = client.put(
                f"/businesses/{business_id}/logistics",
                headers=owner_headers,
                json={
                    "latitude": -23.5505,
                    "longitude": -46.6333,
                    "delivery_base_cents": 500,
                    "delivery_per_km_cents": 200,
                    "delivery_road_factor": 1.3,
                    "delivery_average_speed_kmh": 25,
                },
            )
            assert logistics.status_code == 200

            invite_ids = []
            for account in (courier, other_courier):
                invite = client.post(
                    f"/businesses/{business_id}/members",
                    headers=owner_headers,
                    json={"email": account["email"], "role": "courier"},
                )
                assert invite.status_code == 201
                invite_ids.append(invite.json()["id"])
                accepted = client.post(
                    f"/businesses/{business_id}/members/{invite.json()['id']}/accept",
                    headers=account["headers"],
                )
                assert accepted.status_code == 200

            destination = {"latitude": -23.5612, "longitude": -46.6559}
            quote = client.post(
                f"/businesses/{business_id}/delivery-quote",
                headers=customer_headers,
                json=destination,
            )
            assert quote.status_code == 200
            quoted = quote.json()
            assert quoted["distance_km"] > 0
            assert quoted["fee_cents"] == 500 + math.ceil(quoted["distance_km"] * 200)
            assert quoted["eta_minutes"] >= 6
            assert quoted["routing_source"] == "estimativa_geografica"
            assert len(quoted["route_geometry"]) == 2

            product = client.post(
                "/products",
                headers={**owner_headers, "X-Business-Id": business_id},
                json={
                    "kind": "product",
                    "name": "Tinta",
                    "category": "Construção",
                    "price_cents": 2300,
                    "stock_qty": 5,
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
                    "shipping_address": "Rua do Depósito, 20, São Paulo - SP",
                    "shipping_latitude": destination["latitude"],
                    "shipping_longitude": destination["longitude"],
                },
            )
            assert order_response.status_code == 201
            order = order_response.json()
            delivery = order["delivery"]
            assert order["total_cents"] == 4600 + quoted["fee_cents"]
            assert delivery["fee_cents"] == quoted["fee_cents"]
            assert delivery["distance_km"] == quoted["distance_km"]
            assert delivery["eta_minutes"] == quoted["eta_minutes"]
            delivery_id = delivery["id"]

            available_before_dispatch = client.get(
                "/deliveries/available",
                headers=courier_headers,
                params={"business_id": business_id},
            )
            assert available_before_dispatch.status_code == 200
            assert available_before_dispatch.json() == []

            dispatch = client.post(
                f"/orders/{order['id']}/delivery/dispatch",
                headers=owner_headers,
            )
            assert dispatch.status_code == 200
            assert dispatch.json()["dispatched_at"] is not None
            available = client.get(
                "/deliveries/available",
                headers=courier_headers,
                params={"business_id": business_id},
            )
            assert available.status_code == 200
            assert [item["id"] for item in available.json()] == [delivery_id]

            accepted = client.post(
                f"/deliveries/{delivery_id}/accept", headers=courier_headers
            )
            assert accepted.status_code == 200
            assert accepted.json()["status"] == "ACCEPTED"
            assert accepted.json()["courier_user_id"] == courier["user_id"]

            duplicate_accept = client.post(
                f"/deliveries/{delivery_id}/accept", headers=other_headers
            )
            assert duplicate_accept.status_code == 409
            no_longer_available = client.get(
                "/deliveries/available",
                headers=other_headers,
                params={"business_id": business_id},
            )
            assert no_longer_available.status_code == 200
            assert no_longer_available.json() == []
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
        get_settings.cache_clear()


def _register(client: TestClient, email: str, name: str) -> dict[str, object]:
    response = client.post(
        "/auth/register",
        json={"email": email, "name": name, "password": "senha-segura-123"},
    )
    assert response.status_code == 201
    data = response.json()
    return {
        "email": email,
        "user_id": data["user"]["id"],
        "headers": {"Authorization": f"Bearer {data['access_token']}"},
    }
