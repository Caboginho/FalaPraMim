from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class DashboardStats(BaseModel):
    revenue_cents: int
    orders: int
    customers: int
    avg_order_cents: int
    revenue_change: int
    orders_change: int
    customers_change: int
    avg_order_change: int


class DashboardSeries(BaseModel):
    labels: list[str]
    values: list[int]


class DashboardTopProduct(BaseModel):
    product_id: str
    name: str
    quantity: int
    revenue_cents: int


class DashboardOrderItem(BaseModel):
    id: str
    customer: str
    date: datetime
    amount_cents: int
    status: str
    items: int
    payment_label: str


class DashboardProductItem(BaseModel):
    id: str
    name: str
    category: str | None
    price_cents: int
    stock_qty: int
    is_active: bool
    featured: bool
    kind: str


class DashboardRegionItem(BaseModel):
    region: str
    count: int


class DashboardRawMaterialItem(BaseModel):
    id: str
    name: str
    unit: str
    stock_qty: int
    min_stock_qty: int


class DashboardPurchaseItem(BaseModel):
    id: str
    supplier_name: str
    status: str
    total_cents: int
    created_at: datetime


class DashboardOut(BaseModel):
    stats: DashboardStats
    sales: DashboardSeries
    top_products: list[DashboardTopProduct]
    recent_orders: list[DashboardOrderItem]
    products: list[DashboardProductItem]
    customers_by_region: list[DashboardRegionItem]
    raw_materials: list[DashboardRawMaterialItem]
    purchases: list[DashboardPurchaseItem]
