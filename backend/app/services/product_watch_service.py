from sqlalchemy.orm import Session

from app.models.product_watch import ProductWatch
from app.repositories import product_watch_repository
from app.schemas.product_watch import ProductWatchCreate, ProductWatchUpdate


def create_product_watch(
    db: Session,
    user_id: int,
    watch_data: ProductWatchCreate,
) -> ProductWatch:
    watch = ProductWatch(
        user_id=user_id,
        name=watch_data.name,
        product_url=str(watch_data.product_url),
        target_price=watch_data.target_price,
        currency=watch_data.currency,
    )
    product_watch_repository.add_product_watch(db, watch)
    db.commit()
    db.refresh(watch)
    return watch


def list_product_watches(db: Session, user_id: int) -> list[ProductWatch]:
    return product_watch_repository.list_product_watches_for_user(db, user_id)


def get_product_watch(
    db: Session,
    watch_id: int,
    user_id: int,
) -> ProductWatch | None:
    return product_watch_repository.get_product_watch_for_user(
        db,
        watch_id,
        user_id,
    )


def update_product_watch(
    db: Session,
    watch_id: int,
    user_id: int,
    watch_data: ProductWatchUpdate,
) -> ProductWatch | None:
    watch = get_product_watch(db, watch_id, user_id)
    if watch is None:
        return None

    changes = watch_data.model_dump(exclude_unset=True)
    if "product_url" in changes:
        changes["product_url"] = str(changes["product_url"])
    if {"product_url", "target_price", "currency"} & changes.keys():
        watch.target_reached = False
    for field, value in changes.items():
        setattr(watch, field, value)
    db.commit()
    db.refresh(watch)
    return watch


def set_product_watch_active(
    db: Session,
    watch_id: int,
    user_id: int,
    is_active: bool,
) -> ProductWatch | None:
    watch = get_product_watch(db, watch_id, user_id)
    if watch is None:
        return None

    watch.is_active = is_active
    db.commit()
    db.refresh(watch)
    return watch


def delete_product_watch(db: Session, watch_id: int, user_id: int) -> bool:
    watch = get_product_watch(db, watch_id, user_id)
    if watch is None:
        return False

    product_watch_repository.delete_product_watch(db, watch)
    db.commit()
    return True
