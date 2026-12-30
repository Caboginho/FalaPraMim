from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class SyncStateDTO:
    key: str
    payload: str
    updated_at: datetime


class SyncAdapter(Protocol):
    def pull(self) -> list[SyncStateDTO]: ...

    def push(self, items: list[SyncStateDTO]) -> None: ...


class LocalSyncStore(Protocol):
    def get_state(self, key: str) -> SyncStateDTO | None: ...

    def save_state(self, state: SyncStateDTO) -> None: ...
