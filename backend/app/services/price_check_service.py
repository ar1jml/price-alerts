from sqlalchemy.orm import Session

from app.models.price_alert import PriceAlert
from app.models.price_observation import PriceObservation
from app.repositories import price_observation_repository, product_watch_repository
from app.repositories.price_alert_repository import add_price_alert
from app.services.ebay_price_provider import fetch_ebay_price
from app.models.user import User
from app.services.notification_service import send_target_price_notifications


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
    target_reached = price.amount <= watch.target_price
    alert = None
    if target_reached and not watch.target_reached:
        alert = PriceAlert(
            user_id=watch.user_id,
            watch_id=watch.id,
            product_name=watch.name,
            product_url=watch.product_url,
            price=price.amount,
            target_price=watch.target_price,
            currency=price.currency,
        )
        add_price_alert(db, alert)
    watch.target_reached = target_reached
    db.commit()
    db.refresh(observation)
    if alert is not None:
        db.refresh(alert)
        user = db.get(User, watch.user_id)
        if user is not None:
            send_target_price_notifications(db, user, alert)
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
