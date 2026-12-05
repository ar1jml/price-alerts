from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.price_alert import PriceAlert


def add_price_alert(db: Session, alert: PriceAlert) -> PriceAlert:
    db.add(alert)
    return alert


def list_price_alerts_for_user(db: Session, user_id: int) -> list[PriceAlert]:
    alerts = db.scalars(
        select(PriceAlert)
        .where(PriceAlert.user_id == user_id)
        .order_by(PriceAlert.created_at.desc(), PriceAlert.id.desc())
    )
    return list(alerts)


def get_price_alert_for_user(
    db: Session,
    alert_id: int,
    user_id: int,
) -> PriceAlert | None:
    return db.scalar(
        select(PriceAlert).where(
            PriceAlert.id == alert_id,
            PriceAlert.user_id == user_id,
        )
    )
