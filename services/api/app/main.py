from __future__ import annotations

import secrets
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.admin_profile import router as admin_profile_router
from app.api.auth import router as auth_router
from app.api.businesses import router as businesses_router
from app.api.dashboard import router as dashboard_router
from app.api.deliveries import router as deliveries_router
from app.api.health import router as health_router
from app.api.orders import router as orders_router
from app.api.products import router as products_router
from app.api.purchases import router as purchases_router
from app.api.raw_materials import router as raw_materials_router
from app.api.service_scheduling import router as service_scheduling_router
from app.api.suppliers import router as suppliers_router
from app.api.sync import router as sync_router
from app.api.tasks import router as tasks_router
from app.api.users import router as users_router
from app.core.config import get_settings
from app.db.session import SessionLocal

settings = get_settings()
app = FastAPI(title=settings.project_name)
app.state.admin_secret = settings.admin_secret
app.state.auth_secret = settings.auth_secret or secrets.token_urlsafe(48)
app.state.google_oauth_client_ids = {
    item.strip() for item in settings.google_oauth_client_ids.split(",") if item.strip()
}
app.state.session_factory = SessionLocal

cors_origins = [
    origin.strip()
    for origin in settings.cors_allowed_origins.split(",")
    if origin.strip()
]
allow_localhost = settings.app_env.lower() in {"local", "development", "dev"}

upload_dir = Path("data/uploads")
upload_dir.mkdir(parents=True, exist_ok=True)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_origin_regex=(
        r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$" if allow_localhost else None
    ),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "X-Admin-Secret",
        "Idempotency-Key",
        "X-Business-Id",
    ],
)

app.mount("/uploads", StaticFiles(directory=str(upload_dir)), name="uploads")


app.include_router(health_router)
app.include_router(auth_router)
app.include_router(businesses_router)
app.include_router(deliveries_router)
app.include_router(admin_profile_router)
app.include_router(dashboard_router)
app.include_router(users_router)
app.include_router(products_router)
app.include_router(orders_router)
app.include_router(raw_materials_router)
app.include_router(purchases_router)
app.include_router(suppliers_router)
app.include_router(sync_router)
app.include_router(tasks_router)
app.include_router(service_scheduling_router)


@app.get("/")
def root() -> dict[str, str]:
    return {"status": "ok"}
