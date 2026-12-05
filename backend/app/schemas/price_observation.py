from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class PriceObservationResponse(BaseModel):
    id: int
    watch_id: int
    product_url: str
    price: Decimal
    currency: str
    source: str
    observed_at: datetime

    model_config = ConfigDict(from_attributes=True)
