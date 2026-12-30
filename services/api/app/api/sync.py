from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import require_seller
from app.sync.provider import LocalOnlySyncProvider

router = APIRouter(prefix="/sync", tags=["sync"])

_provider = LocalOnlySyncProvider()


@router.get("/status")
def sync_status(_: object = Depends(require_seller)) -> dict[str, object | None]:
    status = _provider.status()
    return {
        "provider": status.provider,
        "status": status.status,
        "last_sync_at": (
            status.last_sync_at.isoformat() if status.last_sync_at else None
        ),
    }
