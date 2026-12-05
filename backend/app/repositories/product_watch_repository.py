from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product_watch import ProductWatch


def add_product_watch(db: Session, watch: ProductWatch) -> ProductWatch:
    db.add(watch)
    return watch


def get_product_watch_for_user(
    db: Session,
    watch_id: int,
    user_id: int,
) -> ProductWatch | None:
    return db.scalar(
        select(ProductWatch).where(
            ProductWatch.id == watch_id,
            ProductWatch.user_id == user_id,
        )
    )


def list_product_watches_for_user(db: Session, user_id: int) -> list[ProductWatch]:
    return list(
        db.scalars(
            select(ProductWatch)
            .where(ProductWatch.user_id == user_id)
            .order_by(ProductWatch.created_at.desc(), ProductWatch.id.desc())
        )
    )


def list_active_product_watches(db: Session) -> list[tuple[int, int]]:
    rows = db.execute(
        select(ProductWatch.id, ProductWatch.user_id).where(
            ProductWatch.is_active.is_(True)
        )
    )
    return [(watch_id, user_id) for watch_id, user_id in rows]


def delete_product_watch(db: Session, watch: ProductWatch) -> None:
    db.delete(watch)
