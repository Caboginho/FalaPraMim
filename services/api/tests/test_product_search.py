from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.session import get_db
from app.main import app


def test_product_search_ignores_portuguese_accents(tmp_path) -> None:
    engine = create_engine(
        f"sqlite:///{tmp_path / 'catalog-search.db'}",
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
            registration = client.post(
                "/auth/register",
                json={
                    "email": "prestador@local.test",
                    "name": "Prestador de teste",
                    "password": "senha-segura-123",
                },
            )
            assert registration.status_code == 201
            headers = {
                "Authorization": f"Bearer {registration.json()['access_token']}"
            }
            business = client.post(
                "/businesses",
                headers=headers,
                json={"public_name": "Negócio de Teste"},
            )
            assert business.status_code == 201
            headers["X-Business-Id"] = business.json()["id"]

            offers = [
                ("Diagnóstico mecânico automotivo", "Mecânica automotiva"),
                ("Instalação elétrica residencial", "Serviços de eletricista"),
            ]
            for name, category in offers:
                response = client.post(
                    "/products",
                    headers=headers,
                    json={
                        "kind": "service",
                        "name": name,
                        "category": category,
                        "price_cents": 9500,
                        "duration_minutes": 60,
                        "default_workflow_template": [],
                    },
                )
                assert response.status_code == 201

            mechanic_results = client.get("/products", params={"q": "MECANICO"})
            electrician_results = client.get("/products", params={"q": "ELETRICA"})
            business_results = client.get("/products", params={"q": "NEGOCIO"})

            assert mechanic_results.status_code == 200
            assert [row["name"] for row in mechanic_results.json()] == [
                "Diagnóstico mecânico automotivo"
            ]
            assert electrician_results.status_code == 200
            assert [row["name"] for row in electrician_results.json()] == [
                "Instalação elétrica residencial"
            ]
            assert {row["name"] for row in business_results.json()} == {
                "Diagnóstico mecânico automotivo",
                "Instalação elétrica residencial",
            }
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
