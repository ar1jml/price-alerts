from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    StringConstraints,
    UrlConstraints,
    field_validator,
    model_validator,
)

ProductName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
]
ProductURL = Annotated[HttpUrl, UrlConstraints(max_length=2048)]
TargetPrice = Annotated[
    Decimal,
    Field(gt=0, max_digits=12, decimal_places=2),
]
CurrencyCode = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_upper=True,
        pattern=r"^[A-Z]{3}$",
    ),
]


class ProductWatchCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: ProductName
    product_url: ProductURL
    target_price: TargetPrice
    currency: CurrencyCode

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value):
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("product_url")
    @classmethod
    def reject_url_credentials(cls, value: HttpUrl) -> HttpUrl:
        if value.username is not None or value.password is not None:
            raise ValueError("Product URLs must not contain username or password.")
        return value


class ProductWatchUpdate(ProductWatchCreate):
    name: ProductName | None = None
    product_url: ProductURL | None = None
    target_price: TargetPrice | None = None
    currency: CurrencyCode | None = None

    @model_validator(mode="after")
    def require_update_fields(self):
        if not self.model_fields_set:
            raise ValueError("At least one product watch field must be provided.")
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("Product watch fields cannot be null.")
        return self


class ProductWatchStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: bool


class ProductWatchResponse(BaseModel):
    id: int
    name: str
    product_url: str
    target_price: Decimal
    currency: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
