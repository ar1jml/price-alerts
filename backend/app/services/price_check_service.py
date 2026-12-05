from sqlalchemy.orm import Session

from app.models.price_observation import PriceObservation
from app.repositories import price_observation_repository, product_watch_repository
from app.services.ebay_price_provider import fetch_ebay_price


class ProductWatchNotFoundError(Exception):
    pass


class PriceCurrencyMismatchError(Exception):
    pass


class ProductWatchInactiveError(Exception):
    pass


def check_product_price(
    db: Session,
    watch_id: int,
    user_id: int,
    require_active: bool = False,
) -> PriceObservation:
    watch = product_watch_repository.get_product_watch_for_user(
        db,
        watch_id,
        user_id,
    )
    if watch is None:
        raise ProductWatchNotFoundError
    if require_active and not watch.is_active:
        raise ProductWatchInactiveError

    price = fetch_ebay_price(watch.product_url)
    if price.currency != watch.currency:
        raise PriceCurrencyMismatchError(
            f"The eBay listing is priced in {price.currency}, but this watch targets "
            f"{watch.currency}."
        )

    observation = PriceObservation(
        watch_id=watch.id,
        product_url=watch.product_url,
        price=price.amount,
        currency=price.currency,
        source="ebay_us",
    )
    price_observation_repository.add_price_observation(db, observation)
    db.commit()
    db.refresh(observation)
    return observation


def list_price_history(
    db: Session,
    watch_id: int,
    user_id: int,
) -> list[PriceObservation] | None:
    watch = product_watch_repository.get_product_watch_for_user(
        db,
        watch_id,
        user_id,
    )
    if watch is None:
        return None

    return price_observation_repository.list_price_observations_for_watch(db, watch)
