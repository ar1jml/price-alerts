from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.price_alert import PriceAlert
from app.repositories.price_alert_repository import (
    get_price_alert_for_user,
    list_price_alerts_for_user,
)


def list_user_price_alerts(db: Session, user_id: int) -> list[PriceAlert]:
    return list_price_alerts_for_user(db, user_id)


def update_price_alert_read_status(
    db: Session,
    alert_id: int,
    user_id: int,
    is_read: bool,
) -> PriceAlert | None:
    alert = get_price_alert_for_user(db, alert_id, user_id)
    if alert is None:
        return None

    alert.read_at = datetime.now(timezone.utc) if is_read else None
    db.commit()
    db.refresh(alert)
    return alert


def mark_all_price_alerts_read(db: Session, user_id: int) -> list[PriceAlert]:
    unread_alerts = db.scalars(
        select(PriceAlert).where(
            PriceAlert.user_id == user_id,
            PriceAlert.read_at.is_(None),
        )
    )
    read_at = datetime.now(timezone.utc)
    for alert in unread_alerts:
        alert.read_at = read_at

    db.commit()
    return list_price_alerts_for_user(db, user_id)


def dismiss_price_alert(db: Session, alert_id: int, user_id: int) -> bool:
    alert = get_price_alert_for_user(db, alert_id, user_id)
    if alert is None:
        return False

    db.delete(alert)
    db.commit()
    return True
