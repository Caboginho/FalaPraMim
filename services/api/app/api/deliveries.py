from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.business_access import MANAGEMENT_ROLES, resolve_business_membership
from app.api.deps import CurrentUser, get_current_user, get_db
from app.models.business import BusinessMember, BusinessRole, MembershipStatus
from app.models.delivery import Delivery, DeliveryEvent
from app.models.enums import DeliveryStatus, OrderStatus
from app.models.order import Order
from app.schemas.delivery import (
    CourierDeliveryOut,
    DeliveryAssignIn,
    DeliveryLocationUpdateIn,
    DeliveryOut,
    DeliveryStatusUpdateIn,
)

router = APIRouter(tags=["deliveries"])

_TERMINAL_STATUSES = {
    DeliveryStatus.DELIVERED,
    DeliveryStatus.FAILED,
    DeliveryStatus.CANCELED,
}
_COURIER_TRANSITIONS = {
    DeliveryStatus.ASSIGNED: {DeliveryStatus.ACCEPTED, DeliveryStatus.FAILED},
    DeliveryStatus.ACCEPTED: {DeliveryStatus.PICKED_UP, DeliveryStatus.FAILED},
    DeliveryStatus.PICKED_UP: {DeliveryStatus.IN_TRANSIT, DeliveryStatus.FAILED},
    DeliveryStatus.IN_TRANSIT: {DeliveryStatus.DELIVERED, DeliveryStatus.FAILED},
}


@router.post("/orders/{order_id}/delivery/assign", response_model=DeliveryOut)
def assign_delivery(
    order_id: str,
    payload: DeliveryAssignIn,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> Delivery:
    order = _get_order(db, order_id)
    _require_manager(db, user, order.business_id)
    if order.status in {OrderStatus.CANCELED, OrderStatus.COMPLETED}:
        raise HTTPException(
            status_code=409,
            detail="Não é possível atribuir uma entrega a um pedido encerrado",
        )
    if order.delivery_method != "shipping" or order.business_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Este pedido não tem uma entrega rastreável",
        )
    delivery = order.delivery
    if delivery is None:
        delivery = Delivery(
            order_id=order.id,
            business_id=order.business_id,
            status=DeliveryStatus.REQUESTED,
        )
        db.add(delivery)
        db.flush()
        _record_event(db, delivery, user.id, DeliveryStatus.REQUESTED)
    if delivery.status in _TERMINAL_STATUSES:
        raise HTTPException(status_code=409, detail="A entrega já foi encerrada")
    if delivery.status not in {DeliveryStatus.REQUESTED, DeliveryStatus.ASSIGNED}:
        raise HTTPException(
            status_code=409,
            detail="O entregador não pode ser trocado depois que aceitar a entrega",
        )

    member = db.execute(
        select(BusinessMember).where(
            BusinessMember.business_id == order.business_id,
            BusinessMember.user_id == payload.courier_user_id,
            BusinessMember.role == BusinessRole.COURIER,
            BusinessMember.status == MembershipStatus.ACTIVE,
        )
    ).scalar_one_or_none()
    if member is None:
        raise HTTPException(
            status_code=422,
            detail="Selecione um entregador ativo desta empresa",
        )

    if (
        delivery.status == DeliveryStatus.ASSIGNED
        and delivery.courier_user_id == payload.courier_user_id
    ):
        return delivery

    delivery.courier_user_id = payload.courier_user_id
    delivery.status = DeliveryStatus.ASSIGNED
    delivery.updated_at = datetime.now(UTC)
    _record_event(db, delivery, user.id, DeliveryStatus.ASSIGNED)
    db.commit()
    db.refresh(delivery)
    return delivery


@router.get("/deliveries/mine", response_model=list[CourierDeliveryOut])
def list_my_deliveries(
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> list[dict[str, object]]:
    rows = db.execute(
        select(Delivery)
        .options(
            selectinload(Delivery.order),
            selectinload(Delivery.business),
            selectinload(Delivery.events),
        )
        .where(
            Delivery.courier_user_id == user.id,
            Delivery.status.not_in(_TERMINAL_STATUSES),
        )
        .order_by(Delivery.updated_at.desc())
    ).scalars()
    return [
        {
            "id": row.id,
            "order_id": row.order_id,
            "business_id": row.business_id,
            "courier_user_id": row.courier_user_id,
            "status": row.status,
            "current_latitude": row.current_latitude,
            "current_longitude": row.current_longitude,
            "location_accuracy_meters": row.location_accuracy_meters,
            "location_updated_at": row.location_updated_at,
            "events": row.events,
            "shipping_address": row.order.shipping_address,
            "business_name": row.business.public_name,
        }
        for row in rows
    ]


@router.patch("/deliveries/{delivery_id}/status", response_model=DeliveryOut)
def update_delivery_status(
    delivery_id: str,
    payload: DeliveryStatusUpdateIn,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> Delivery:
    delivery = _get_delivery(db, delivery_id)
    is_manager = _has_manager_access(db, user, delivery.business_id)
    is_assigned_courier = delivery.courier_user_id == user.id
    if not is_manager and not is_assigned_courier:
        raise HTTPException(status_code=403, detail="Sem acesso a esta entrega")
    if delivery.status in _TERMINAL_STATUSES:
        raise HTTPException(status_code=409, detail="A entrega já foi encerrada")

    if is_assigned_courier:
        allowed = _COURIER_TRANSITIONS.get(delivery.status, set())
        if payload.status not in allowed:
            raise HTTPException(
                status_code=409,
                detail="Esta etapa não pode ser avançada a partir do estado atual",
            )
    elif payload.status not in {DeliveryStatus.CANCELED, DeliveryStatus.FAILED}:
        raise HTTPException(
            status_code=422,
            detail="A gestão só pode cancelar ou registrar falha da entrega",
        )

    delivery.status = payload.status
    delivery.updated_at = datetime.now(UTC)
    if payload.status in _TERMINAL_STATUSES:
        _clear_current_location(delivery)
    _record_event(db, delivery, user.id, payload.status, payload.note)
    db.commit()
    db.refresh(delivery)
    return delivery


@router.put("/deliveries/{delivery_id}/location", response_model=DeliveryOut)
def update_delivery_location(
    delivery_id: str,
    payload: DeliveryLocationUpdateIn,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> Delivery:
    delivery = _get_delivery(db, delivery_id)
    if delivery.courier_user_id != user.id:
        raise HTTPException(
            status_code=403,
            detail="Apenas o entregador atribuído pode enviar localização",
        )
    if delivery.status not in {DeliveryStatus.PICKED_UP, DeliveryStatus.IN_TRANSIT}:
        raise HTTPException(
            status_code=409,
            detail=(
                "A localização só pode ser compartilhada durante uma entrega "
                "em andamento"
            ),
        )
    if not payload.consent_confirmed:
        raise HTTPException(
            status_code=400,
            detail=(
                "Confirme no aplicativo que deseja compartilhar este ponto de "
                "localização"
            ),
        )

    now = datetime.now(UTC)
    delivery.current_latitude = payload.latitude
    delivery.current_longitude = payload.longitude
    delivery.location_accuracy_meters = payload.accuracy_meters
    delivery.location_updated_at = now
    delivery.location_consent_at = now
    delivery.updated_at = now
    db.commit()
    db.refresh(delivery)
    return delivery


def _get_order(db: Session, order_id: str) -> Order:
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    return order


def _get_delivery(db: Session, delivery_id: str) -> Delivery:
    delivery = db.execute(
        select(Delivery)
        .options(selectinload(Delivery.events))
        .where(Delivery.id == delivery_id)
    ).scalar_one_or_none()
    if delivery is None:
        raise HTTPException(status_code=404, detail="Entrega não encontrada")
    return delivery


def _has_manager_access(db: Session, user: CurrentUser, business_id: str) -> bool:
    try:
        resolve_business_membership(
            db,
            user,
            business_id,
            allowed_roles=MANAGEMENT_ROLES,
        )
        return True
    except HTTPException:
        return False


def _require_manager(db: Session, user: CurrentUser, business_id: str | None) -> None:
    if business_id is None or not _has_manager_access(db, user, business_id):
        raise HTTPException(status_code=403, detail="Sem acesso à gestão deste negócio")


def _record_event(
    db: Session,
    delivery: Delivery,
    actor_user_id: str,
    event_status: DeliveryStatus,
    note: str | None = None,
) -> None:
    db.add(
        DeliveryEvent(
            delivery_id=delivery.id,
            actor_user_id=actor_user_id,
            status=event_status,
            note=note.strip() if note and note.strip() else None,
            created_at=datetime.now(UTC),
        )
    )


def _clear_current_location(delivery: Delivery) -> None:
    delivery.current_latitude = None
    delivery.current_longitude = None
    delivery.location_accuracy_meters = None
    delivery.location_updated_at = None
    delivery.location_consent_at = None
