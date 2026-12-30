from __future__ import annotations

import hashlib
import json
import logging
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.business_access import MANAGEMENT_ROLES, resolve_business_membership
from app.api.deps import CurrentUser, get_current_user
from app.api.service_scheduling import (
    reserve_service_appointment,
    set_appointment_status,
)
from app.db.session import get_db
from app.models.business import Business
from app.models.delivery import Delivery, DeliveryEvent
from app.models.enums import (
    DeliveryStatus,
    OrderStatus,
    ServiceAppointmentStatus,
    TaskStatus,
)
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.models.schedule import Schedule
from app.models.task import Task
from app.schemas.order import OrderCreate, OrderOut, OrderStatusUpdate, OrderSummary
from app.schemas.service_scheduling import ServiceCartItem
from app.services.inventory import (
    RESERVATION_MINUTES,
    expire_stale_reservations,
    finalize_order_inventory,
    reserve_product_stock,
)
from app.services.routing import calculate_delivery_quote

router = APIRouter(prefix="/orders", tags=["orders"])
logger = logging.getLogger(__name__)
# Default to embalagem stage when not provided in template.
DEFAULT_STAGE = 20


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def create_order(
    payload: OrderCreate,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Order:
    if not payload.items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="No items provided"
        )

    request_fingerprint = _checkout_fingerprint(payload)
    if idempotency_key is not None:
        idempotency_key = idempotency_key.strip()
        if not idempotency_key or len(idempotency_key) > 120:
            raise HTTPException(
                status_code=422,
                detail="Idempotency-Key precisa ter entre 1 e 120 caracteres",
            )
        existing = _find_idempotent_order(
            db, user.id, idempotency_key, request_fingerprint
        )
        if existing is not None:
            return existing

    product_ids = [item.product_id for item in payload.items]
    products = (
        db.execute(select(Product).where(Product.id.in_(product_ids))).scalars().all()
    )
    product_map = {product.id: product for product in products}
    if len(product_map) != len(set(product_ids)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid product id"
        )

    business_ids = {
        product_map[product_id].business_id for product_id in set(product_ids)
    }
    if len(business_ids) > 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cada pedido deve pertencer a um único negócio",
        )
    business_id = next(iter(business_ids), None)
    business = db.get(Business, business_id) if business_id else None
    if business is not None and business.status != "active":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Este negócio não está aceitando pedidos",
        )
    currency = business.default_currency if business else "BRL"
    if any(not product_map[item.product_id].is_active for item in payload.items):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="O catálogo mudou; um ou mais itens não estão disponíveis",
        )
    if any(product_map[item.product_id].currency != currency for item in payload.items):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Todos os itens precisam usar a moeda do negócio",
        )
    expire_stale_reservations(db, business_id=business_id)

    service_items = [
        ServiceCartItem(product_id=item.product_id, quantity=item.quantity)
        for item in payload.items
        if product_map[item.product_id].kind.value == "service"
    ]
    if service_items and payload.appointment_start_at is None:
        raise HTTPException(
            status_code=422,
            detail="Escolha um horário para concluir o pedido de serviço",
        )
    if payload.appointment_start_at is not None and not service_items:
        raise HTTPException(
            status_code=422,
            detail="O agendamento só pode acompanhar um pedido com serviço",
        )
    if service_items and business is None:
        raise HTTPException(
            status_code=409,
            detail="Agendamentos exigem um serviço vinculado a um negócio",
        )

    delivery_method = payload.delivery_method.lower()
    payment_plan = payload.payment_plan.lower()
    if delivery_method not in {"pickup", "shipping"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid delivery method"
        )
    if delivery_method == "pickup":
        if payment_plan not in {"pix_full", "pix_split"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid payment plan",
            )
    else:
        if payment_plan != "pix_full":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Shipping requires pix_full",
            )
        if business is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Entrega com GPS exige um pedido ligado a um negócio",
            )
        if not payload.shipping_address:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Shipping address required",
            )

    delivery_quote = None
    if payload.shipping_latitude is not None and delivery_method != "shipping":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A localização de entrega só pode acompanhar envio por entrega",
        )
    if delivery_method == "shipping" and payload.shipping_latitude is not None:
        try:
            delivery_quote = calculate_delivery_quote(
                business,
                payload.shipping_latitude,
                payload.shipping_longitude,
            )
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    now = datetime.now(UTC)
    has_physical_items = any(
        product_map[item.product_id].kind.value == "product" for item in payload.items
    )
    order = Order(
        user_id=user.id,
        business_id=business_id,
        status=OrderStatus.CREATED,
        total_cents=0,
        currency=currency,
        idempotency_key=idempotency_key,
        request_fingerprint=request_fingerprint if idempotency_key else None,
        reservation_expires_at=(
            now + timedelta(minutes=RESERVATION_MINUTES)
            if has_physical_items or service_items
            else None
        ),
        delivery_method=delivery_method,
        payment_plan=payment_plan,
        shipping_address=payload.shipping_address,
        shipping_latitude=payload.shipping_latitude,
        shipping_longitude=payload.shipping_longitude,
        created_at=now,
        updated_at=now,
    )
    db.add(order)
    db.flush()

    if delivery_method == "shipping":
        delivery = Delivery(
            order_id=order.id,
            business_id=business_id,
            status=DeliveryStatus.REQUESTED,
            distance_km=delivery_quote.distance_km if delivery_quote else None,
            fee_cents=delivery_quote.fee_cents if delivery_quote else 0,
            eta_minutes=delivery_quote.eta_minutes if delivery_quote else None,
            route_geometry=(
                json.dumps(delivery_quote.route_geometry, separators=(",", ":"))
                if delivery_quote
                else None
            ),
            routing_source=delivery_quote.routing_source
            if delivery_quote
            else "pending",
        )
        db.add(delivery)
        db.flush()
        db.add(
            DeliveryEvent(
                delivery_id=delivery.id,
                actor_user_id=user.id,
                status=DeliveryStatus.REQUESTED,
                note="Entrega solicitada pelo cliente",
                created_at=now,
            )
        )

    total_cents = 0
    for item in payload.items:
        product = product_map[item.product_id]
        unit_price = product.price_cents
        total_cents += unit_price * item.quantity
        order_item = OrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=item.quantity,
            unit_price_cents=unit_price,
            name_snapshot=product.name,
            currency=product.currency,
        )
        db.add(order_item)
        db.flush()
        reserve_product_stock(
            db,
            product=product,
            order_item=order_item,
            actor_user_id=user.id,
        )

    order.total_cents = total_cents + (
        delivery_quote.fee_cents if delivery_quote else 0
    )

    schedule = Schedule(
        order_id=order.id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    db.add(schedule)
    db.flush()

    task_specs: list[dict[str, object]] = []
    original_index = 0
    for item in payload.items:
        product = product_map[item.product_id]
        for template in product.default_workflow_template:
            title = template.get("title")
            if not title:
                logger.warning(
                    "Skipping template without title for product %s", product.id
                )
                continue
            stage = template.get("stage")
            if stage is None:
                stage = DEFAULT_STAGE
            try:
                stage_value = int(stage)
            except (TypeError, ValueError):
                stage_value = DEFAULT_STAGE
            due_offset = template.get("due_days_offset")
            try:
                due_days = int(due_offset) if due_offset is not None else None
            except (TypeError, ValueError):
                due_days = None
            task_specs.append(
                {
                    "title": str(title),
                    "description": template.get("description"),
                    "stage": stage_value,
                    "due_days_offset": due_days,
                    "due_offset_value": template.get("due_offset_value"),
                    "due_offset_unit": template.get("due_offset_unit"),
                    "original_index": original_index,
                }
            )
            original_index += 1

    task_specs.sort(key=lambda item: (item["stage"], item["original_index"]))

    now = datetime.now(UTC)
    position = 1
    previous_task_id: str | None = None
    for spec in task_specs:
        due_at = _compute_due_at(now, spec)
        task = Task(
            schedule_id=schedule.id,
            title=spec["title"],
            description=spec["description"],
            status=TaskStatus.PENDING,
            due_at=due_at,
            position=position,
            depends_on_task_id=previous_task_id,
            created_at=now,
            updated_at=now,
        )
        db.add(task)
        db.flush()
        previous_task_id = task.id
        position += 1

    if (
        service_items
        and business is not None
        and payload.appointment_start_at is not None
    ):
        reserve_service_appointment(
            db,
            business=business,
            order=order,
            items=service_items,
            start_at=payload.appointment_start_at,
        )

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if idempotency_key is not None:
            existing = _find_idempotent_order(
                db, user.id, idempotency_key, request_fingerprint
            )
            if existing is not None:
                return existing
        if "service_appointment_slots.business_id" in str(exc.orig):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Este horário acabou de ser reservado; escolha outro",
            ) from exc
        raise exc
    db.refresh(order)
    return order


@router.get("/my", response_model=list[OrderSummary])
def list_my_orders(
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Order]:
    expire_stale_reservations(db)
    db.commit()
    stmt = select(Order).where(Order.user_id == user.id)
    return list(db.execute(stmt).scalars().all())


@router.get("", response_model=list[OrderSummary])
def list_all_orders(
    status_filter: OrderStatus | None = Query(default=None, alias="status"),
    business_id: str | None = Header(default=None, alias="X-Business-Id"),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> list[Order]:
    business, _ = resolve_business_membership(
        db, user, business_id, allowed_roles=MANAGEMENT_ROLES
    )
    expire_stale_reservations(db, business_id=business.id)
    db.commit()
    stmt = select(Order).where(Order.business_id == business.id)
    if status_filter is not None:
        stmt = stmt.where(Order.status == status_filter)
    return list(db.execute(stmt).scalars().all())


@router.get("/{order_id}", response_model=OrderOut)
def get_order(
    order_id: str,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Order:
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found"
        )
    if order.user_id != user.id and not _can_manage_order(db, user, order):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    _ = order.items
    return order


@router.patch("/{order_id}/status", response_model=OrderOut)
def update_order_status(
    order_id: str,
    payload: OrderStatusUpdate,
    business_id: str | None = Header(default=None, alias="X-Business-Id"),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> Order:
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found"
        )
    if not _can_manage_order(db, user, order, business_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    if order.status in {OrderStatus.CANCELED, OrderStatus.COMPLETED} and (
        payload.status != order.status
    ):
        raise HTTPException(status_code=409, detail="Este pedido já foi finalizado")
    if (
        payload.status == OrderStatus.COMPLETED
        and order.appointment is not None
        and order.appointment.ends_at > datetime.now(UTC)
    ):
        raise HTTPException(
            status_code=409,
            detail="O serviço só pode ser concluído depois do horário agendado",
        )
    if (
        payload.status == OrderStatus.COMPLETED
        and order.delivery_method == "shipping"
        and (
            order.delivery is None or order.delivery.status != DeliveryStatus.DELIVERED
        )
    ):
        raise HTTPException(
            status_code=409,
            detail="Conclua a entrega antes de finalizar o pedido",
        )
    order.status = payload.status
    order.updated_at = datetime.now(UTC)
    if payload.status == OrderStatus.PAID:
        order.reservation_expires_at = None
        set_appointment_status(db, order, ServiceAppointmentStatus.CONFIRMED)
    if payload.status == OrderStatus.CANCELED:
        finalize_order_inventory(
            db,
            order=order,
            actor_user_id=user.id,
            consume=False,
            reason="Pedido cancelado pela gestão",
        )
        set_appointment_status(db, order, ServiceAppointmentStatus.CANCELED)
        _cancel_related_delivery(db, order, user.id, "Pedido cancelado pela gestão")
    elif payload.status == OrderStatus.COMPLETED:
        finalize_order_inventory(
            db,
            order=order,
            actor_user_id=user.id,
            consume=True,
            reason="Pedido concluído pela gestão",
        )
        set_appointment_status(db, order, ServiceAppointmentStatus.COMPLETED)
    db.commit()
    db.refresh(order)
    return order


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_my_order(
    order_id: str,
    business_id: str | None = Header(default=None, alias="X-Business-Id"),
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Order:
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    is_customer = order.user_id == user.id
    if not is_customer and not _can_manage_order(db, user, order, business_id):
        raise HTTPException(status_code=403, detail="Sem acesso a este pedido")
    if order.status != OrderStatus.CREATED:
        raise HTTPException(
            status_code=409,
            detail="O pedido já avançou e precisa ser cancelado pela gestão",
        )
    order.status = OrderStatus.CANCELED
    order.updated_at = datetime.now(UTC)
    finalize_order_inventory(
        db,
        order=order,
        actor_user_id=user.id,
        consume=False,
        reason="Pedido cancelado antes do início da execução",
    )
    set_appointment_status(db, order, ServiceAppointmentStatus.CANCELED)
    _cancel_related_delivery(db, order, user.id, "Pedido cancelado antes da execução")
    db.commit()
    db.refresh(order)
    return order


def _cancel_related_delivery(
    db: Session, order: Order, actor_user_id: str, note: str
) -> None:
    delivery = order.delivery
    if delivery is None or delivery.status in {
        DeliveryStatus.DELIVERED,
        DeliveryStatus.FAILED,
        DeliveryStatus.CANCELED,
    }:
        return
    delivery.status = DeliveryStatus.CANCELED
    delivery.updated_at = datetime.now(UTC)
    delivery.current_latitude = None
    delivery.current_longitude = None
    delivery.location_accuracy_meters = None
    delivery.location_updated_at = None
    delivery.location_consent_at = None
    db.add(
        DeliveryEvent(
            delivery_id=delivery.id,
            actor_user_id=actor_user_id,
            status=DeliveryStatus.CANCELED,
            note=note,
            created_at=datetime.now(UTC),
        )
    )


def _admin_has_order_access(db: Session, order_id: str, email: str) -> bool:
    stmt = (
        select(OrderItem.id)
        .join(Product)
        .where(OrderItem.order_id == order_id, Product.owner_email == email)
        .limit(1)
    )
    return db.execute(stmt).first() is not None


def _can_manage_order(
    db: Session,
    user: CurrentUser,
    order: Order,
    business_id: str | None = None,
) -> bool:
    if order.business_id is not None:
        try:
            business, _ = resolve_business_membership(
                db,
                user,
                business_id or order.business_id,
                allowed_roles=MANAGEMENT_ROLES,
            )
        except HTTPException:
            return False
        return business.id == order.business_id
    return _admin_has_order_access(db, order.id, user.email)


def _checkout_fingerprint(payload: OrderCreate) -> str:
    canonical = {
        "items": sorted((item.product_id, item.quantity) for item in payload.items),
        "delivery_method": payload.delivery_method.lower(),
        "payment_plan": payload.payment_plan.lower(),
        "shipping_address": payload.shipping_address,
        "shipping_latitude": payload.shipping_latitude,
        "shipping_longitude": payload.shipping_longitude,
        "appointment_start_at": (
            payload.appointment_start_at.astimezone(UTC).isoformat()
            if payload.appointment_start_at is not None
            else None
        ),
    }
    encoded = json.dumps(canonical, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _find_idempotent_order(
    db: Session, user_id: str, key: str, fingerprint: str
) -> Order | None:
    existing = db.execute(
        select(Order).where(
            Order.user_id == user_id,
            Order.idempotency_key == key,
        )
    ).scalar_one_or_none()
    if existing is None:
        return None
    if existing.request_fingerprint != fingerprint:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Idempotency-Key já foi usada com outro conteúdo",
        )
    return existing


def _compute_due_at(now: datetime, spec: dict[str, object]) -> datetime | None:
    offset_value = spec.get("due_offset_value")
    offset_unit = spec.get("due_offset_unit")
    if offset_value is None:
        offset_value = spec.get("due_days_offset")
        offset_unit = "days" if offset_value is not None else None
    try:
        value = int(offset_value) if offset_value is not None else None
    except (TypeError, ValueError):
        value = None
    if value is None or offset_unit is None:
        return None
    unit = str(offset_unit).lower()
    if unit == "minutes":
        return now + timedelta(minutes=value)
    if unit == "hours":
        return now + timedelta(hours=value)
    if unit == "days":
        return now + timedelta(days=value)
    if unit == "months":
        return now + timedelta(days=value * 30)
    return None
