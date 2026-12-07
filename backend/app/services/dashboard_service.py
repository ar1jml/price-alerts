from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from urllib.parse import urlsplit

from sqlalchemy.orm import Session

from app.repositories import dashboard_repository
from app.schemas.dashboard import (
    DashboardAlert,
    DashboardProduct,
    DashboardSummary,
    DashboardTrendPoint,
    StoreSummary,
)
from app.services.store_support import supports_automatic_price_checks


@dataclass
class StoreMetrics:
    product_count: int = 0
    active_product_count: int = 0
    last_checked_at: datetime | None = None
    automatic_checks_supported: bool = False


def normalize_store_domain(product_url: str) -> str:
    hostname = (urlsplit(product_url).hostname or "").lower()
    return hostname.removeprefix("www.")


def get_dashboard_summary(
    db: Session,
    user_id: int,
    period_days: int,
) -> DashboardSummary:
    now = datetime.now(timezone.utc)
    period_start = now - timedelta(days=period_days)
    price_change_start = now - timedelta(hours=24)
    observations = dashboard_repository.list_observations_since(
        db,
        user_id,
        period_start,
    )

    grouped_prices: dict[tuple[date, str], list[Decimal]] = defaultdict(list)
    for observation in observations:
        day = observation.observed_at.date()
        grouped_prices[(day, observation.currency)].append(observation.price)

    trend = [
        DashboardTrendPoint(
            day=day,
            currency=currency,
            average_price=sum(prices, Decimal("0")) / len(prices),
        )
        for (day, currency), prices in sorted(grouped_prices.items())
    ]

    popular_products = []
    for watch, count, latest_price, latest_currency in (
        dashboard_repository.list_popular_products(db, user_id)
    ):
        popular_products.append(
            DashboardProduct(
                id=watch.id,
                name=watch.name,
                product_url=watch.product_url,
                store_domain=normalize_store_domain(watch.product_url),
                observation_count=count,
                latest_price=latest_price,
                currency=latest_currency or watch.currency,
            )
        )

    recent_alerts = [
        DashboardAlert(
            id=alert.id,
            product_name=alert.product_name,
            price=alert.price,
            target_price=alert.target_price,
            currency=alert.currency,
            created_at=alert.created_at,
        )
        for alert in dashboard_repository.list_recent_alerts(db, user_id)
    ]

    watches = dashboard_repository.list_store_watch_summaries(db, user_id)
    stores = {normalize_store_domain(product_url) for product_url, _, _ in watches}

    return DashboardSummary(
        total_products=dashboard_repository.count_product_watches(db, user_id),
        monitored_stores=len(stores),
        active_alerts=dashboard_repository.count_unread_alerts(db, user_id),
        price_changes_24h=dashboard_repository.count_price_changes_since(
            db,
            user_id,
            price_change_start,
        ),
        trend=trend,
        popular_products=popular_products,
        recent_alerts=recent_alerts,
    )


def list_store_summaries(db: Session, user_id: int) -> list[StoreSummary]:
    grouped: dict[str, StoreMetrics] = {}
    for product_url, is_active, last_checked_at in (
        dashboard_repository.list_store_watch_summaries(db, user_id)
    ):
        domain = normalize_store_domain(product_url)
        store = grouped.setdefault(domain, StoreMetrics())
        store.product_count += 1
        if is_active:
            store.active_product_count += 1
        current_last_checked = store.last_checked_at
        if (
            last_checked_at is not None
            and (
                current_last_checked is None
                or last_checked_at > current_last_checked
            )
        ):
            store.last_checked_at = last_checked_at
        store.automatic_checks_supported |= supports_automatic_price_checks(product_url)

    return [
        StoreSummary(
            domain=domain,
            product_count=metrics.product_count,
            active_product_count=metrics.active_product_count,
            last_checked_at=metrics.last_checked_at,
            automatic_checks_supported=metrics.automatic_checks_supported,
        )
        for domain, metrics in sorted(grouped.items())
    ]
