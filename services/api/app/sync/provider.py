from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol


@dataclass(frozen=True)
class SyncStatus:
    provider: str
    status: str
    last_sync_at: datetime | None = None


class SyncProvider(Protocol):
    def push(self) -> SyncStatus: ...

    def pull(self) -> SyncStatus: ...

    def status(self) -> SyncStatus: ...


class LocalOnlySyncProvider:
    def __init__(self) -> None:
        self._last_sync_at: datetime | None = None

    def push(self) -> SyncStatus:
        self._last_sync_at = datetime.now(UTC)
        return SyncStatus(
            provider="local_only", status="ok", last_sync_at=self._last_sync_at
        )

    def pull(self) -> SyncStatus:
        self._last_sync_at = datetime.now(UTC)
        return SyncStatus(
            provider="local_only", status="ok", last_sync_at=self._last_sync_at
        )

    def status(self) -> SyncStatus:
        return SyncStatus(
            provider="local_only", status="ok", last_sync_at=self._last_sync_at
        )
