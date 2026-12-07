from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel


class DashboardTrendPoint(BaseModel):
    day: date
    currency: str
    average_price: Decimal


class DashboardProduct(BaseModel):
    id: int
    name: str
    product_url: str
    store_domain: str
    observation_count: int
    latest_price: Decimal | None
    currency: str


class DashboardAlert(BaseModel):
    id: int
    product_name: str
    price: Decimal
    target_price: Decimal
    currency: str
    created_at: datetime


class DashboardSummary(BaseModel):
    total_products: int
    monitored_stores: int
    active_alerts: int
    price_changes_24h: int
    trend: list[DashboardTrendPoint]
    popular_products: list[DashboardProduct]
    recent_alerts: list[DashboardAlert]


class StoreSummary(BaseModel):
    domain: str
    product_count: int
    active_product_count: int
    last_checked_at: datetime | None
    automatic_checks_supported: bool
