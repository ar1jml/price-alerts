from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.db.session import get_db
from app.models.product_watch import ProductWatch
from app.models.user import User
from app.schemas.product_watch import (
    ProductWatchCreate,
    ProductWatchResponse,
    ProductWatchStatusUpdate,
    ProductWatchUpdate,
)

router = APIRouter(prefix="/watches", tags=["Product Watches"])


def get_owned_watch(db: Session, watch_id: int, user_id: int) -> ProductWatch:
    watch = db.scalar(
        select(ProductWatch).where(
            ProductWatch.id == watch_id,
            ProductWatch.user_id == user_id,
        )
    )
    if watch is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product watch not found",
        )
    return watch


@router.post(
    "",
    response_model=ProductWatchResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_watch(
    watch_data: ProductWatchCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProductWatch:
    watch = ProductWatch(
        user_id=current_user.id,
        name=watch_data.name,
        product_url=str(watch_data.product_url),
        target_price=watch_data.target_price,
        currency=watch_data.currency,
    )
    db.add(watch)
    db.commit()
    db.refresh(watch)
    return watch


@router.get("", response_model=list[ProductWatchResponse])
def list_watches(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProductWatch]:
    return list(
        db.scalars(
            select(ProductWatch)
            .where(ProductWatch.user_id == current_user.id)
            .order_by(ProductWatch.created_at.desc(), ProductWatch.id.desc())
        )
    )


@router.get("/{watch_id}", response_model=ProductWatchResponse)
def read_watch(
    watch_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProductWatch:
    return get_owned_watch(db, watch_id, current_user.id)


@router.patch("/{watch_id}", response_model=ProductWatchResponse)
def update_watch(
    watch_id: int,
    watch_data: ProductWatchUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProductWatch:
    watch = get_owned_watch(db, watch_id, current_user.id)
    changes = watch_data.model_dump(exclude_unset=True)
    if "product_url" in changes:
        changes["product_url"] = str(changes["product_url"])
    for field, value in changes.items():
        setattr(watch, field, value)
    db.commit()
    db.refresh(watch)
    return watch


@router.patch("/{watch_id}/status", response_model=ProductWatchResponse)
def update_watch_status(
    watch_id: int,
    status_data: ProductWatchStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProductWatch:
    watch = get_owned_watch(db, watch_id, current_user.id)
    watch.is_active = status_data.is_active
    db.commit()
    db.refresh(watch)
    return watch


@router.delete("/{watch_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_watch(
    watch_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    watch = get_owned_watch(db, watch_id, current_user.id)
    db.delete(watch)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
