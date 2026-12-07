from datetime import datetime

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models.price_alert import PriceAlert
from app.models.price_observation import PriceObservation
from app.models.product_watch import ProductWatch


def count_product_watches(db: Session, user_id: int) -> int:
    return db.scalar(
        select(func.count(ProductWatch.id)).where(ProductWatch.user_id == user_id)
    ) or 0


def count_unread_alerts(db: Session, user_id: int) -> int:
    return db.scalar(
        select(func.count(PriceAlert.id)).where(
            PriceAlert.user_id == user_id,
            PriceAlert.read_at.is_(None),
        )
    ) or 0


def count_price_changes_since(
    db: Session,
    user_id: int,
    since: datetime,
) -> int:
    previous_price = func.lag(PriceObservation.price).over(
        partition_by=PriceObservation.watch_id,
        order_by=(PriceObservation.observed_at, PriceObservation.id),
    )
    observations = (
        select(
            PriceObservation.observed_at.label("observed_at"),
            PriceObservation.price.label("price"),
            previous_price.label("previous_price"),
        )
        .join(ProductWatch, ProductWatch.id == PriceObservation.watch_id)
        .where(ProductWatch.user_id == user_id)
        .subquery()
    )
    return db.scalar(
        select(func.count())
        .select_from(observations)
        .where(
            observations.c.observed_at >= since,
            observations.c.previous_price.is_not(None),
            observations.c.price != observations.c.previous_price,
        )
    ) or 0


def list_observations_since(
    db: Session,
    user_id: int,
    since: datetime,
) -> list[PriceObservation]:
    return list(
        db.scalars(
            select(PriceObservation)
            .join(ProductWatch, ProductWatch.id == PriceObservation.watch_id)
            .where(
                ProductWatch.user_id == user_id,
                PriceObservation.observed_at >= since,
            )
            .order_by(PriceObservation.observed_at, PriceObservation.id)
        )
    )


def list_popular_products(db: Session, user_id: int, limit: int = 4):
    observation_counts = (
        select(
            PriceObservation.watch_id.label("watch_id"),
            func.count(PriceObservation.id).label("observation_count"),
        )
        .group_by(PriceObservation.watch_id)
        .subquery()
    )
    ranked_observations = (
        select(
            PriceObservation.watch_id.label("watch_id"),
            PriceObservation.price.label("price"),
            PriceObservation.currency.label("currency"),
            func.row_number()
            .over(
                partition_by=PriceObservation.watch_id,
                order_by=(
                    PriceObservation.observed_at.desc(),
                    PriceObservation.id.desc(),
                ),
            )
            .label("row_number"),
        )
        .subquery()
    )
    latest_observations = (
        select(
            ranked_observations.c.watch_id,
            ranked_observations.c.price,
            ranked_observations.c.currency,
        )
        .where(ranked_observations.c.row_number == 1)
        .subquery()
    )
    return list(
        db.execute(
            select(
                ProductWatch,
                func.coalesce(observation_counts.c.observation_count, 0),
                latest_observations.c.price,
                latest_observations.c.currency,
            )
            .outerjoin(
                observation_counts,
                observation_counts.c.watch_id == ProductWatch.id,
            )
            .outerjoin(
                latest_observations,
                latest_observations.c.watch_id == ProductWatch.id,
            )
            .where(ProductWatch.user_id == user_id)
            .order_by(
                func.coalesce(observation_counts.c.observation_count, 0).desc(),
                ProductWatch.updated_at.desc(),
                ProductWatch.id.desc(),
            )
            .limit(limit)
        )
    )


def list_recent_alerts(db: Session, user_id: int, limit: int = 5) -> list[PriceAlert]:
    return list(
        db.scalars(
            select(PriceAlert)
            .where(PriceAlert.user_id == user_id)
            .order_by(PriceAlert.created_at.desc(), PriceAlert.id.desc())
            .limit(limit)
        )
    )


def list_store_watch_summaries(db: Session, user_id: int):
    latest_observed_at = func.max(PriceObservation.observed_at)
    return list(
        db.execute(
            select(
                ProductWatch.product_url,
                ProductWatch.is_active,
                latest_observed_at,
            )
            .outerjoin(
                PriceObservation,
                PriceObservation.watch_id == ProductWatch.id,
            )
            .where(ProductWatch.user_id == user_id)
            .group_by(
                ProductWatch.id,
                ProductWatch.product_url,
                ProductWatch.is_active,
            )
        )
    )
