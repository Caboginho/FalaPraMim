from sqlalchemy.orm import Session

from app.models.sync_state import SyncState
from app.sync.interfaces import LocalSyncStore, SyncStateDTO


class SqlAlchemySyncStore(LocalSyncStore):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_state(self, key: str) -> SyncStateDTO | None:
        row = self._session.query(SyncState).filter(SyncState.key == key).first()
        if row is None:
            return None
        return SyncStateDTO(key=row.key, payload=row.payload, updated_at=row.updated_at)

    def save_state(self, state: SyncStateDTO) -> None:
        row = self._session.query(SyncState).filter(SyncState.key == state.key).first()
        if row is None:
            row = SyncState(
                key=state.key, payload=state.payload, updated_at=state.updated_at
            )
            self._session.add(row)
        else:
            row.payload = state.payload
            row.updated_at = state.updated_at
        self._session.commit()
