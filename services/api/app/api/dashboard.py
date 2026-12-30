from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, require_seller
from app.db.session import get_db
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.models.purchase import Purchase
from app.models.raw_material import RawMaterial
from app.models.user import User
from app.schemas.dashboard import (
    DashboardOrderItem,
    DashboardOut,
    DashboardProductItem,
    DashboardPurchaseItem,
    DashboardRawMaterialItem,
    DashboardRegionItem,
    DashboardSeries,
    DashboardStats,
    DashboardTopProduct,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/dashboard", response_model=DashboardOut)
def get_dashboard(
    period: str = Query(default="month"),
    accumulated: bool = Query(default=False),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    region: str | None = Query(default=None),
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_seller),
) -> DashboardOut:
    now = datetime.now(UTC)
    start, end, labels, bucket_fn = _build_period(period, start_date, end_date, now)

    stmt = (
        select(Order, OrderItem, Product, User)
        .join(OrderItem, OrderItem.order_id == Order.id)
        .join(Product, Product.id == OrderItem.product_id)
        .join(User, User.id == Order.user_id)
        .where(Product.owner_email == user.email)
        .where(Order.created_at >= start, Order.created_at <= end)
    )
    if region and region != "all":
        stmt = stmt.where(User.region == region)
    rows = db.execute(stmt).all()

    order_totals: dict[str, dict[str, object]] = {}
    product_totals: dict[str, dict[str, object]] = {}
    sales_buckets = [0 for _ in labels]
    customer_ids = set()

    for order, item, product, customer in rows:
        customer_ids.add(customer.id)
        order_key = order.id
        if order_key not in order_totals:
            order_totals[order_key] = {
                "order": order,
                "customer": customer,
                "amount_cents": 0,
                "items": 0,
            }
        order_totals[order_key]["amount_cents"] += item.quantity * item.unit_price_cents
        order_totals[order_key]["items"] += item.quantity

        product_key = product.id
        if product_key not in product_totals:
            product_totals[product_key] = {
                "product": product,
                "quantity": 0,
                "revenue_cents": 0,
            }
        product_totals[product_key]["quantity"] += item.quantity
        product_totals[product_key]["revenue_cents"] += (
            item.quantity * item.unit_price_cents
        )

        bucket_index = bucket_fn(order.created_at)
        if 0 <= bucket_index < len(sales_buckets):
            sales_buckets[bucket_index] += item.quantity * item.unit_price_cents

    if accumulated:
        running = 0
        for index, value in enumerate(sales_buckets):
            running += value
            sales_buckets[index] = running

    total_revenue = sum(bucket["amount_cents"] for bucket in order_totals.values())
    orders_count = len(order_totals)
    avg_order = int(total_revenue / orders_count) if orders_count else 0

    prev_stats = _compute_previous_stats(db, user.email, start, end)

    stats = DashboardStats(
        revenue_cents=total_revenue,
        orders=orders_count,
        customers=len(customer_ids),
        avg_order_cents=avg_order,
        revenue_change=_pct_change(total_revenue, prev_stats["revenue_cents"]),
        orders_change=_pct_change(orders_count, prev_stats["orders"]),
        customers_change=_pct_change(len(customer_ids), prev_stats["customers"]),
        avg_order_change=_pct_change(avg_order, prev_stats["avg_order_cents"]),
    )

    top_products = sorted(
        product_totals.values(),
        key=lambda item: item["revenue_cents"],
        reverse=True,
    )[:5]
    top_products_out = [
        DashboardTopProduct(
            product_id=item["product"].id,
            name=item["product"].name,
            quantity=item["quantity"],
            revenue_cents=item["revenue_cents"],
        )
        for item in top_products
    ]

    recent_orders = sorted(
        order_totals.values(),
        key=lambda item: item["order"].created_at,
        reverse=True,
    )[:10]
    recent_orders_out = [
        DashboardOrderItem(
            id=item["order"].id,
            customer=item["customer"].email,
            date=item["order"].created_at,
            amount_cents=item["amount_cents"],
            status=_map_order_status(item["order"].status.value),
            items=item["items"],
            payment_label=_payment_label(item["order"].status.value),
        )
        for item in recent_orders
    ]

    products = (
        db.execute(select(Product).where(Product.owner_email == user.email))
        .scalars()
        .all()
    )
    products_out = [
        DashboardProductItem(
            id=product.id,
            name=product.name,
            category=product.category,
            price_cents=product.price_cents,
            stock_qty=product.stock_qty,
            is_active=product.is_active,
            featured=product.featured,
            kind=product.kind.value,
        )
        for product in products
    ]

    regions: dict[str, int] = {}
    for order_data in order_totals.values():
        region = order_data["customer"].region or "unknown"
        regions[region] = regions.get(region, 0) + 1
    regions_out = [
        DashboardRegionItem(region=key, count=value) for key, value in regions.items()
    ]

    materials = (
        db.execute(select(RawMaterial).where(RawMaterial.owner_email == user.email))
        .scalars()
        .all()
    )
    materials_out = [
        DashboardRawMaterialItem(
            id=material.id,
            name=material.name,
            unit=material.unit,
            stock_qty=material.stock_qty,
            min_stock_qty=material.min_stock_qty,
        )
        for material in materials
    ]

    purchases = (
        db.execute(select(Purchase).where(Purchase.owner_email == user.email))
        .scalars()
        .all()
    )
    purchases_sorted = sorted(
        purchases, key=lambda item: item.created_at, reverse=True
    )[:10]
    purchases_out = [
        DashboardPurchaseItem(
            id=purchase.id,
            supplier_name=purchase.supplier_name,
            status=purchase.status.value,
            total_cents=purchase.total_cents,
            created_at=purchase.created_at,
        )
        for purchase in purchases_sorted
    ]

    return DashboardOut(
        stats=stats,
        sales=DashboardSeries(labels=labels, values=sales_buckets),
        top_products=top_products_out,
        recent_orders=recent_orders_out,
        products=products_out,
        customers_by_region=regions_out,
        raw_materials=materials_out,
        purchases=purchases_out,
    )


def _build_period(
    period: str, start_date: date | None, end_date: date | None, now: datetime
) -> tuple[datetime, datetime, list[str], callable]:
    if start_date and end_date:
        start = datetime.combine(start_date, datetime.min.time())
        end = datetime.combine(end_date, datetime.max.time())
        labels = []
        current = start_date
        while current <= end_date:
            labels.append(current.strftime("%d/%m"))
            current += timedelta(days=1)

        def bucket(dt: datetime) -> int:
            return (dt.date() - start_date).days

        return start, end, labels, bucket

    if period == "today":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1) - timedelta(seconds=1)
        labels = [f"{hour}h" for hour in range(24)]

        def bucket(dt: datetime) -> int:
            return dt.hour

        return start, end, labels, bucket

    if period == "week":
        start = now - timedelta(days=6)
        start = start.replace(hour=0, minute=0, second=0, microsecond=0)
        end = now
        labels = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sab", "Dom"]

        def bucket(dt: datetime) -> int:
            return dt.weekday()

        return start, end, labels, bucket

    if period == "year":
        start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        end = now
        labels = [
            "Jan",
            "Fev",
            "Mar",
            "Abr",
            "Mai",
            "Jun",
            "Jul",
            "Ago",
            "Set",
            "Out",
            "Nov",
            "Dez",
        ]

        def bucket(dt: datetime) -> int:
            return dt.month - 1

        return start, end, labels, bucket

    start = now - timedelta(days=29)
    start = start.replace(hour=0, minute=0, second=0, microsecond=0)
    end = now
    labels = [str(day + 1) for day in range(30)]

    def bucket(dt: datetime) -> int:
        return min((dt.date() - start.date()).days, 29)

    return start, end, labels, bucket


def _compute_previous_stats(
    db: Session, owner_email: str, start: datetime, end: datetime
) -> dict[str, int]:
    delta = end - start
    prev_end = start - timedelta(seconds=1)
    prev_start = prev_end - delta
    rows = db.execute(
        select(Order, OrderItem, Product)
        .join(OrderItem, OrderItem.order_id == Order.id)
        .join(Product, Product.id == OrderItem.product_id)
        .where(Product.owner_email == owner_email)
        .where(Order.created_at >= prev_start, Order.created_at <= prev_end)
    ).all()

    order_totals: dict[str, int] = {}
    customer_ids = set()
    for order, item, _ in rows:
        customer_ids.add(order.user_id)
        order_totals.setdefault(order.id, 0)
        order_totals[order.id] += item.quantity * item.unit_price_cents

    total_revenue = sum(order_totals.values())
    orders_count = len(order_totals)
    avg_order = int(total_revenue / orders_count) if orders_count else 0
    return {
        "revenue_cents": total_revenue,
        "orders": orders_count,
        "customers": len(customer_ids),
        "avg_order_cents": avg_order,
    }


def _pct_change(current: int, previous: int) -> int:
    if previous == 0:
        return 100 if current > 0 else 0
    return int(round(((current - previous) / previous) * 100))


def _map_order_status(status: str) -> str:
    mapping = {
        "CREATED": "pending",
        "PAID": "processing",
        "IN_PROGRESS": "processing",
        "READY": "processing",
        "DISPATCHED": "processing",
        "COMPLETED": "completed",
        "CANCELED": "canceled",
    }
    return mapping.get(status, "pending")


def _payment_label(status: str) -> str:
    if status in {"PAID", "READY", "DISPATCHED", "COMPLETED"}:
        return "100% pago"
    if status == "CREATED":
        return "0% pago"
    return "em aberto"
