from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.price_observation import PriceObservation
from app.models.product_watch import ProductWatch


def add_price_observation(
    db: Session,
    observation: PriceObservation,
) -> PriceObservation:
    db.add(observation)
    return observation


def list_price_observations_for_watch(
    db: Session,
    watch: ProductWatch,
) -> list[PriceObservation]:
    observations = db.scalars(
        select(PriceObservation)
        .where(
            PriceObservation.watch_id == watch.id,
            PriceObservation.product_url == watch.product_url,
        )
        .order_by(PriceObservation.observed_at.desc(), PriceObservation.id.desc())
    )
    return list(observations)
