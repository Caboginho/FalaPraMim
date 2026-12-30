from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


from app.models import (  # noqa: F401, E402
    admin_profile,
    business,
    delivery,
    inventory_movement,
    order,
    order_item,
    product,
    product_ingredient,
    product_stock,
    purchase,
    purchase_attachment,
    purchase_item,
    raw_material,
    schedule,
    service_appointment,
    service_hours,
    supplier,
    sync_state,
    task,
    user,
)
