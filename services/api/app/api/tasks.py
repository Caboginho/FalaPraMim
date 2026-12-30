from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.business_access import MANAGEMENT_ROLES, resolve_business_membership
from app.api.deps import CurrentUser, get_current_user
from app.db.session import get_db
from app.models.enums import OrderStatus, TaskStatus
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.models.schedule import Schedule
from app.models.task import Task
from app.schemas.task import TaskOut, TaskStatusUpdate
from app.services.inventory import finalize_order_inventory

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.patch("/{task_id}/status", response_model=TaskOut)
def update_task_status(
    task_id: str,
    payload: TaskStatusUpdate,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Task not found"
        )
    if not _member_has_task_access(db, task_id, user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    if task.status in {TaskStatus.DONE, TaskStatus.CANCELED} and (
        payload.status != task.status
    ):
        raise HTTPException(status_code=409, detail="Esta etapa já foi finalizada")
    if payload.status in {TaskStatus.DOING, TaskStatus.DONE} and task.depends_on:
        if task.depends_on.status != TaskStatus.DONE:
            raise HTTPException(
                status_code=409,
                detail="Conclua a etapa anterior antes de iniciar esta etapa",
            )
    task.status = payload.status
    task.updated_at = datetime.now(UTC)
    _sync_order_status(db, task.schedule_id, user.id)
    db.commit()
    db.refresh(task)
    return task


def _member_has_task_access(db: Session, task_id: str, user: CurrentUser) -> bool:
    order_stmt = select(Schedule.order_id).join(Task).where(Task.id == task_id).limit(1)
    order_id = db.execute(order_stmt).scalar_one_or_none()
    if order_id is None:
        return False
    order = db.get(Order, order_id)
    if order is None:
        return False
    if order.business_id is not None:
        try:
            resolve_business_membership(
                db,
                user,
                order.business_id,
                allowed_roles=MANAGEMENT_ROLES,
            )
            return True
        except HTTPException:
            return False
    stmt = (
        select(OrderItem.id)
        .join(Product)
        .where(OrderItem.order_id == order_id, Product.owner_email == user.email)
        .limit(1)
    )
    return db.execute(stmt).first() is not None


def _sync_order_status(
    db: Session, schedule_id: str, actor_user_id: str
) -> None:
    schedule = db.get(Schedule, schedule_id)
    if schedule is None:
        return
    order = db.get(Order, schedule.order_id)
    if order is None:
        return
    tasks = list(schedule.tasks)
    if not tasks:
        return
    statuses = [task.status for task in tasks]
    if all(status == TaskStatus.CANCELED for status in statuses):
        order.status = OrderStatus.CANCELED
        finalize_order_inventory(
            db,
            order=order,
            actor_user_id=actor_user_id,
            consume=False,
            reason="Etapas do pedido canceladas pela gestão",
        )
    elif all(status == TaskStatus.DONE for status in statuses):
        order.status = OrderStatus.COMPLETED
        finalize_order_inventory(
            db,
            order=order,
            actor_user_id=actor_user_id,
            consume=True,
            reason="Etapas do pedido concluídas pela gestão",
        )
    elif any(status in {TaskStatus.DOING, TaskStatus.BLOCKED} for status in statuses):
        order.status = OrderStatus.IN_PROGRESS
    elif any(status == TaskStatus.DONE for status in statuses):
        order.status = OrderStatus.IN_PROGRESS
    else:
        order.status = OrderStatus.CREATED
    order.updated_at = datetime.now(UTC)
