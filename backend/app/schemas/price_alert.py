from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class PriceAlertReadUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_read: bool


class PriceAlertResponse(BaseModel):
    id: int
    watch_id: int | None
    product_name: str
    product_url: str
    price: Decimal
    target_price: Decimal
    currency: str
    created_at: datetime
    read_at: datetime | None
    is_read: bool

    model_config = ConfigDict(from_attributes=True)
