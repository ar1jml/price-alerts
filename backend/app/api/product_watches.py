from typing import NoReturn

from fastapi import APIRouter, Depends, HTTPException, Response, status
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
from app.services.product_watch_service import (
    create_product_watch,
    delete_product_watch,
    get_product_watch,
    list_product_watches,
    set_product_watch_active,
    update_product_watch,
)

router = APIRouter(prefix="/watches", tags=["Product Watches"])


def raise_watch_not_found() -> NoReturn:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Product watch not found",
    )


def require_watch(watch: ProductWatch | None) -> ProductWatch:
    if watch is None:
        raise_watch_not_found()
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
    return create_product_watch(db, current_user.id, watch_data)


@router.get("", response_model=list[ProductWatchResponse])
def list_watches(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProductWatch]:
    return list_product_watches(db, current_user.id)


@router.get("/{watch_id}", response_model=ProductWatchResponse)
def read_watch(
    watch_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProductWatch:
    return require_watch(get_product_watch(db, watch_id, current_user.id))


@router.patch("/{watch_id}", response_model=ProductWatchResponse)
def update_watch(
    watch_id: int,
    watch_data: ProductWatchUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProductWatch:
    return require_watch(
        update_product_watch(db, watch_id, current_user.id, watch_data)
    )


@router.patch("/{watch_id}/status", response_model=ProductWatchResponse)
def update_watch_status(
    watch_id: int,
    status_data: ProductWatchStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProductWatch:
    return require_watch(
        set_product_watch_active(
            db,
            watch_id,
            current_user.id,
            status_data.is_active,
        )
    )


@router.delete("/{watch_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_watch(
    watch_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    deleted = delete_product_watch(db, watch_id, current_user.id)
    if not deleted:
        raise_watch_not_found()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
