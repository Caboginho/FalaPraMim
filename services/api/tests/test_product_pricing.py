from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas.product import ProductCreate, ProductUpdate


def test_new_product_requires_a_positive_price() -> None:
    base = {
        "kind": "product",
        "name": "Produto de teste",
        "default_workflow_template": [],
    }

    with pytest.raises(ValidationError):
        ProductCreate(**base, price_cents=0)
    with pytest.raises(ValidationError):
        ProductCreate(**base, price_cents=-1)


def test_service_accepts_a_price_of_one_cent_and_defaults_duration() -> None:
    product = ProductCreate(
        kind="service",
        name="Serviço de teste",
        price_cents=1,
        default_workflow_template=[],
    )

    assert product.price_cents == 1
    assert product.duration_minutes == 60


def test_product_update_rejects_zero_but_allows_price_to_be_omitted() -> None:
    with pytest.raises(ValidationError):
        ProductUpdate(price_cents=0)

    assert ProductUpdate().price_cents is None
