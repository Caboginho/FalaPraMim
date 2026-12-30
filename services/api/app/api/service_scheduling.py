from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.api.business_access import MANAGEMENT_ROLES, resolve_business_membership
from app.api.deps import CurrentUser, get_current_user
from app.db.session import get_db
from app.models.business import Business
from app.models.enums import ProductKind, ServiceAppointmentStatus
from app.models.order import Order
from app.models.product import Product
from app.models.service_appointment import (
    ServiceAppointment,
    ServiceAppointmentSlot,
)
from app.models.service_hours import ServiceHours
from app.schemas.service_scheduling import (
    AvailableSlotOut,
    AvailableSlotsRequest,
    ServiceCartItem,
    ServiceHoursOut,
    ServiceHoursReplace,
)

router = APIRouter(prefix="/businesses", tags=["service-scheduling"])
SLOT_MINUTES = 15
MINIMUM_LEAD = timedelta(minutes=15)
BOOKING_HORIZON_DAYS = 90


@router.get("/{business_id}/service-hours", response_model=list[ServiceHoursOut])
def get_service_hours(
    business_id: str,
    db: Session = Depends(get_db),
) -> list[ServiceHours]:
    _get_active_business(db, business_id)
    return list(
        db.execute(
            select(ServiceHours)
            .where(ServiceHours.business_id == business_id)
            .order_by(ServiceHours.weekday)
        ).scalars()
    )


@router.put("/{business_id}/service-hours", response_model=list[ServiceHoursOut])
def replace_service_hours(
    business_id: str,
    payload: ServiceHoursReplace,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ServiceHours]:
    business, _ = resolve_business_membership(
        db, user, business_id, allowed_roles=MANAGEMENT_ROLES
    )
    db.execute(delete(ServiceHours).where(ServiceHours.business_id == business.id))
    rows = [
        ServiceHours(
            business_id=business.id,
            weekday=day.weekday,
            opens_minute=day.opens_minute,
            closes_minute=day.closes_minute,
        )
        for day in payload.days
    ]
    db.add_all(rows)
    db.commit()
    return rows


@router.post(
    "/{business_id}/available-service-slots",
    response_model=list[AvailableSlotOut],
)
def list_available_service_slots(
    business_id: str,
    payload: AvailableSlotsRequest,
    db: Session = Depends(get_db),
) -> list[AvailableSlotOut]:
    business = _get_active_business(db, business_id)
    if payload.date < datetime.now(ZoneInfo(business.timezone)).date():
        raise HTTPException(status_code=422, detail="A data precisa ser hoje ou futura")
    if payload.date > datetime.now(ZoneInfo(business.timezone)).date() + timedelta(
        days=BOOKING_HORIZON_DAYS
    ):
        raise HTTPException(
            status_code=422,
            detail=f"A agenda permite reservas para até {BOOKING_HORIZON_DAYS} dias",
        )

    first_service, duration_minutes = _resolve_service_items(
        db, business, payload.items
    )
    _expire_reservations(db, business.id)
    windows = list(
        db.execute(
            select(ServiceHours).where(
                ServiceHours.business_id == business.id,
                ServiceHours.weekday == payload.date.weekday(),
            )
        ).scalars()
    )
    if not windows:
        return []

    timezone = ZoneInfo(business.timezone)
    day_start = datetime.combine(payload.date, time.min, tzinfo=timezone)
    day_end = datetime.combine(
        payload.date + timedelta(days=1), time.min, tzinfo=timezone
    )
    occupied = _occupied_slots(
        db, business.id, day_start.astimezone(UTC), day_end.astimezone(UTC)
    )
    now = datetime.now(UTC)
    available: list[AvailableSlotOut] = []
    for window in windows:
        minute = window.opens_minute
        while minute + duration_minutes <= window.closes_minute:
            local_start_naive = datetime.combine(
                payload.date, time(minute // 60, minute % 60)
            )
            local_start = local_start_naive.replace(tzinfo=timezone, fold=0)
            start_at = local_start.astimezone(UTC)
            end_at = start_at + timedelta(minutes=duration_minutes)
            local_end = end_at.astimezone(timezone)
            end_minute = local_end.hour * 60 + local_end.minute
            if (
                start_at.astimezone(timezone).replace(tzinfo=None) == local_start_naive
                and start_at >= now + MINIMUM_LEAD
                and local_end.date() == payload.date
                and end_minute <= window.closes_minute
            ):
                cells = _slot_cells(start_at, duration_minutes)
                if not cells.intersection(occupied):
                    available.append(
                        AvailableSlotOut(
                            starts_at=start_at,
                            ends_at=end_at,
                            timezone=business.timezone,
                            local_start_at=local_start.isoformat(timespec="minutes"),
                        )
                    )
            minute += SLOT_MINUTES

    return available


def validate_appointment_start(
    db: Session,
    *,
    business: Business,
    items: list[ServiceCartItem],
    start_at: datetime,
) -> tuple[Product, int, datetime, datetime]:
    product, duration_minutes = _resolve_service_items(db, business, items)
    start_at = start_at.astimezone(UTC)
    if start_at < datetime.now(UTC) + MINIMUM_LEAD:
        raise HTTPException(
            status_code=409, detail="Escolha um horário futuro disponível"
        )

    timezone = ZoneInfo(business.timezone)
    local_start = start_at.astimezone(timezone)
    if (
        local_start.second
        or local_start.microsecond
        or local_start.minute % SLOT_MINUTES
    ):
        raise HTTPException(
            status_code=422,
            detail="O horário precisa iniciar em um intervalo de 15 minutos",
        )
    ends_at = start_at + timedelta(minutes=duration_minutes)
    local_end = ends_at.astimezone(timezone)
    if local_end.date() != local_start.date():
        raise HTTPException(
            status_code=409, detail="O serviço precisa terminar no mesmo dia"
        )

    window = db.execute(
        select(ServiceHours).where(
            ServiceHours.business_id == business.id,
            ServiceHours.weekday == local_start.weekday(),
        )
    ).scalar_one_or_none()
    if window is None:
        raise HTTPException(
            status_code=409, detail="O negócio não abriu a agenda para este dia"
        )
    start_minute = local_start.hour * 60 + local_start.minute
    end_minute = local_end.hour * 60 + local_end.minute
    if start_minute < window.opens_minute or end_minute > window.closes_minute:
        raise HTTPException(
            status_code=409, detail="O horário está fora do expediente do serviço"
        )

    cells = _slot_cells(start_at, duration_minutes)
    occupied = set(
        db.execute(
            select(ServiceAppointmentSlot.starts_at).where(
                ServiceAppointmentSlot.business_id == business.id,
                ServiceAppointmentSlot.starts_at.in_(cells),
            )
        ).scalars()
    )
    if cells.intersection(occupied):
        raise HTTPException(
            status_code=409, detail="Este horário acabou de ser reservado"
        )
    return product, duration_minutes, start_at, ends_at


def reserve_service_appointment(
    db: Session,
    *,
    business: Business,
    order: Order,
    items: list[ServiceCartItem],
    start_at: datetime,
) -> ServiceAppointment:
    product, duration_minutes, start_at, ends_at = validate_appointment_start(
        db, business=business, items=items, start_at=start_at
    )
    appointment = ServiceAppointment(
        business_id=business.id,
        order_id=order.id,
        product_id=product.id,
        starts_at=start_at,
        ends_at=ends_at,
        timezone=business.timezone,
        status=ServiceAppointmentStatus.PENDING_PAYMENT,
    )
    db.add(appointment)
    db.flush()
    db.add_all(
        ServiceAppointmentSlot(
            business_id=business.id,
            appointment_id=appointment.id,
            starts_at=slot_start,
        )
        for slot_start in _slot_cells(start_at, duration_minutes)
    )
    return appointment


def set_appointment_status(
    db: Session,
    order: Order,
    new_status: ServiceAppointmentStatus,
) -> None:
    appointment = order.appointment
    if appointment is None:
        return
    appointment.status = new_status
    if new_status in {
        ServiceAppointmentStatus.CANCELED,
        ServiceAppointmentStatus.COMPLETED,
    }:
        db.execute(
            delete(ServiceAppointmentSlot).where(
                ServiceAppointmentSlot.appointment_id == appointment.id
            )
        )


def _resolve_service_items(
    db: Session,
    business: Business,
    items: list[ServiceCartItem],
) -> tuple[Product, int]:
    quantities: dict[str, int] = {}
    for item in items:
        quantities[item.product_id] = quantities.get(item.product_id, 0) + item.quantity
    products = list(
        db.execute(
            select(Product).where(
                Product.id.in_(quantities),
                Product.business_id == business.id,
                Product.kind == ProductKind.SERVICE,
                Product.is_active.is_(True),
            )
        ).scalars()
    )
    product_map = {product.id: product for product in products}
    if len(product_map) != len(quantities):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Um serviço não pertence a este negócio ou não está ativo",
        )
    duration = sum(
        (product_map[product_id].duration_minutes or 60) * quantity
        for product_id, quantity in quantities.items()
    )
    if duration > 480:
        raise HTTPException(
            status_code=422,
            detail="Um agendamento não pode ultrapassar oito horas",
        )
    return product_map[next(iter(quantities))], duration


def _occupied_slots(
    db: Session, business_id: str, starts_at: datetime, ends_at: datetime
) -> set[datetime]:
    now = datetime.now(UTC)
    stmt = (
        select(ServiceAppointmentSlot.starts_at)
        .join(
            ServiceAppointment,
            ServiceAppointment.id == ServiceAppointmentSlot.appointment_id,
        )
        .join(Order, Order.id == ServiceAppointment.order_id)
        .where(
            ServiceAppointmentSlot.business_id == business_id,
            ServiceAppointmentSlot.starts_at >= starts_at,
            ServiceAppointmentSlot.starts_at < ends_at,
            or_(
                ServiceAppointment.status == ServiceAppointmentStatus.CONFIRMED,
                (
                    (
                        ServiceAppointment.status
                        == ServiceAppointmentStatus.PENDING_PAYMENT
                    )
                    & (Order.reservation_expires_at > now)
                ),
            ),
        )
    )
    return set(db.execute(stmt).scalars())


def _slot_cells(start_at: datetime, duration_minutes: int) -> set[datetime]:
    return {
        start_at + timedelta(minutes=offset)
        for offset in range(0, duration_minutes, SLOT_MINUTES)
    }


def _expire_reservations(db: Session, business_id: str) -> None:
    from app.services.inventory import expire_stale_reservations

    expire_stale_reservations(db, business_id=business_id)
    db.commit()


def _get_active_business(db: Session, business_id: str) -> Business:
    business = db.get(Business, business_id)
    if business is None or business.status != "active":
        raise HTTPException(status_code=404, detail="Negócio não encontrado")
    return business
