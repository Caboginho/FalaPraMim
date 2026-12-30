from __future__ import annotations

from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.models.enums import OrderStatus, ProductKind, ServiceAppointmentStatus
from app.models.inventory_movement import InventoryMovement
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.models.product_stock import ProductStock
from app.models.service_appointment import ServiceAppointmentSlot

RESERVATION_MINUTES = 30


def reserve_product_stock(
    db: Session,
    *,
    product: Product,
    order_item: OrderItem,
    actor_user_id: str,
) -> bool:
    if product.kind != ProductKind.PRODUCT:
        return False

    result = db.execute(
        update(ProductStock)
        .where(
            ProductStock.product_id == product.id,
            ProductStock.quantity - ProductStock.reserved_quantity
            >= order_item.quantity,
        )
        .values(reserved_quantity=ProductStock.reserved_quantity + order_item.quantity)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Estoque disponível insuficiente para {product.name}",
        )

    order_item.stock_reserved = True
    db.add(
        InventoryMovement(
            business_id=product.business_id,
            product_id=product.id,
            order_item_id=order_item.id,
            movement_type="reservation_created",
            reserved_delta=order_item.quantity,
            actor_user_id=actor_user_id,
            idempotency_key=f"reserve:{order_item.id}",
            reason="Reserva temporária criada no checkout",
        )
    )
    return True


def finalize_order_inventory(
    db: Session,
    *,
    order: Order,
    actor_user_id: str | None,
    consume: bool,
    reason: str,
) -> None:
    items = db.execute(
        select(OrderItem, Product)
        .join(Product, Product.id == OrderItem.product_id)
        .where(OrderItem.order_id == order.id)
        .order_by(OrderItem.id)
    ).all()
    for item, product in items:
        if not item.stock_reserved:
            continue
        quantity = item.quantity
        stock_update = update(ProductStock).where(
            ProductStock.product_id == product.id,
            ProductStock.reserved_quantity >= quantity,
        )
        if consume:
            stock_update = stock_update.where(ProductStock.quantity >= quantity).values(
                quantity=ProductStock.quantity - quantity,
                reserved_quantity=ProductStock.reserved_quantity - quantity,
            )
        else:
            stock_update = stock_update.values(
                reserved_quantity=ProductStock.reserved_quantity - quantity
            )
        result = db.execute(stock_update.execution_options(synchronize_session=False))
        if result.rowcount != 1:
            raise RuntimeError(
                "Estoque inconsistente ao finalizar o item "
                f"{item.id}; transação cancelada"
            )
        event = "stock_sold" if consume else "reservation_released"
        db.add(
            InventoryMovement(
                business_id=order.business_id,
                product_id=product.id,
                order_item_id=item.id,
                movement_type=event,
                quantity_delta=-quantity if consume else 0,
                reserved_delta=-quantity,
                actor_user_id=actor_user_id,
                idempotency_key=f"{event}:{item.id}",
                reason=reason,
            )
        )
        item.stock_reserved = False
        item.stock_consumed = consume


def expire_stale_reservations(db: Session, *, business_id: str | None = None) -> int:
    now = datetime.now(UTC)
    stmt = select(Order).where(
        Order.status == OrderStatus.CREATED,
        Order.reservation_expires_at <= now,
    )
    if business_id is not None:
        stmt = stmt.where(Order.business_id == business_id)
    expired = list(db.execute(stmt).scalars().all())
    for order in expired:
        finalize_order_inventory(
            db,
            order=order,
            actor_user_id=None,
            consume=False,
            reason="Reserva liberada após 30 minutos sem avanço do pedido",
        )
        if order.appointment is not None:
            order.appointment.status = ServiceAppointmentStatus.CANCELED
            db.execute(
                delete(ServiceAppointmentSlot).where(
                    ServiceAppointmentSlot.appointment_id == order.appointment.id
                )
            )
        order.status = OrderStatus.CANCELED
        order.updated_at = now
    return len(expired)


def set_product_stock(
    db: Session,
    *,
    product: Product,
    stock: ProductStock,
    new_quantity: int,
    actor_user_id: str,
) -> None:
    if new_quantity < 0:
        raise HTTPException(status_code=422, detail="Estoque não pode ser negativo")
    if new_quantity < stock.reserved_quantity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="O novo saldo não pode ficar abaixo do estoque reservado",
        )
    delta = new_quantity - stock.quantity
    if delta == 0:
        return
    stock.quantity = new_quantity
    db.add(
        InventoryMovement(
            business_id=product.business_id,
            product_id=product.id,
            movement_type="stock_adjustment",
            quantity_delta=delta,
            actor_user_id=actor_user_id,
            idempotency_key=None,
            reason="Ajuste manual informado pela gestão",
        )
    )


def record_opening_stock(
    db: Session,
    *,
    product: Product,
    quantity: int,
    actor_user_id: str,
) -> None:
    if quantity <= 0:
        return
    db.add(
        InventoryMovement(
            business_id=product.business_id,
            product_id=product.id,
            movement_type="opening_balance",
            quantity_delta=quantity,
            actor_user_id=actor_user_id,
            idempotency_key=f"opening:{product.id}",
            reason="Saldo inicial cadastrado para o produto",
        )
    )
