from typing import NoReturn

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.db.session import get_db
from app.models.price_alert import PriceAlert
from app.models.user import User
from app.schemas.price_alert import PriceAlertReadUpdate, PriceAlertResponse
from app.services.price_alert_service import (
    dismiss_price_alert,
    list_user_price_alerts,
    mark_all_price_alerts_read,
    update_price_alert_read_status,
)

router = APIRouter(prefix="/alerts", tags=["Price Alerts"])


def raise_alert_not_found() -> NoReturn:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Price alert not found",
    )


@router.get("", response_model=list[PriceAlertResponse])
def read_price_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PriceAlert]:
    return list_user_price_alerts(db, current_user.id)


@router.patch("/read-all", response_model=list[PriceAlertResponse])
def read_all_price_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PriceAlert]:
    return mark_all_price_alerts_read(db, current_user.id)


@router.patch("/{alert_id}", response_model=PriceAlertResponse)
def update_alert_read_status(
    alert_id: int,
    read_update: PriceAlertReadUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PriceAlert:
    alert = update_price_alert_read_status(
        db,
        alert_id,
        current_user.id,
        read_update.is_read,
    )
    if alert is None:
        raise_alert_not_found()
    return alert


@router.delete("/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_price_alert(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    if not dismiss_price_alert(db, alert_id, current_user.id):
        raise_alert_not_found()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
