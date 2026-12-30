from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import TaskStatus


class TaskOut(BaseModel):
    id: str
    schedule_id: str
    title: str
    description: str | None
    status: TaskStatus
    due_at: datetime | None
    position: int
    depends_on_task_id: str | None

    model_config = ConfigDict(from_attributes=True)


class TaskStatusUpdate(BaseModel):
    status: TaskStatus
