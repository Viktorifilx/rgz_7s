from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool

Text = Annotated[str, Field(min_length=1, max_length=100)]


class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    customer: Text
    restaurant: Text
    dish: Text
    quantity: int = Field(ge=1, le=20, strict=True)
    street: Text
    house: Text | None = None


class OrderOut(OrderCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    number: str
    status: str
    food_ok: bool | None
    zone_ok: bool | None
    created_at: datetime
    updated_at: datetime


class OrderList(BaseModel):
    items: list[OrderOut]
    total: int


class ActionData(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    comment: str | None = None
    house: Text | None = None
    food_ok: StrictBool | None = None
    zone_ok: StrictBool | None = None


class HistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: UUID
    action: str
    from_status: str | None
    to_status: str
    actor_role: str
    actor: str
    comment: str | None
    occurred_at: datetime


class Health(BaseModel):
    status: str
    db: str
