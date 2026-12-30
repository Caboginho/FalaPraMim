from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ProductKind


class WorkflowTemplateItem(BaseModel):
    title: str
    description: str | None = None
    stage: int | None = None
    due_days_offset: int | None = None
    due_offset_value: int | None = None
    due_offset_unit: str | None = None


class ProductIngredientIn(BaseModel):
    raw_material_id: str
    quantity: int
    unit: str


class ProductIngredientOut(ProductIngredientIn):
    id: str

    model_config = ConfigDict(from_attributes=True)


class ProductBase(BaseModel):
    kind: ProductKind
    name: str
    category: str | None = None
    description: str | None = None
    price_cents: int
    is_active: bool = True
    featured: bool = False
    image_urls: list[str] = Field(default_factory=list)
    video_urls: list[str] = Field(default_factory=list)
    default_workflow_template: list[WorkflowTemplateItem]
    stock_qty: int = 0
    min_stock_qty: int = 0
    ingredients: list[ProductIngredientIn] = Field(default_factory=list)


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    kind: ProductKind | None = None
    name: str | None = None
    category: str | None = None
    description: str | None = None
    price_cents: int | None = None
    is_active: bool | None = None
    featured: bool | None = None
    default_workflow_template: list[WorkflowTemplateItem] | None = None
    image_urls: list[str] | None = None
    video_urls: list[str] | None = None
    stock_qty: int | None = None
    min_stock_qty: int | None = None
    ingredients: list[ProductIngredientIn] | None = None


class ProductOut(ProductBase):
    id: str
    business_id: str | None = None
    business_name: str | None = None
    currency: str = "BRL"
    available_stock_qty: int = 0
    reserved_stock_qty: int = 0
    ingredients: list[ProductIngredientOut] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
