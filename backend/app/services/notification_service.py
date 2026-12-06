import json
import logging
import os
import smtplib
import ssl
from email.message import EmailMessage

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.price_alert import PriceAlert
from app.models.push_subscription import PushSubscription
from app.models.user import User

logger = logging.getLogger(__name__)


def send_target_price_notifications(
    db: Session,
    user: User,
    alert: PriceAlert,
) -> None:
    if user.email_notifications_enabled:
        send_email_notification(user, alert)
    if user.browser_notifications_enabled:
        send_browser_push_notifications(db, user, alert)


def send_email_notification(user: User, alert: PriceAlert) -> None:
    smtp_host = os.getenv("SMTP_HOST")
    if not smtp_host:
        return

    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_username = os.getenv("SMTP_USERNAME")
    smtp_password = os.getenv("SMTP_PASSWORD")
    smtp_from = os.getenv("SMTP_FROM", smtp_username or "price-alerts@localhost")

    message = EmailMessage()
    message["Subject"] = f"Price target reached: {alert.product_name}"
    message["From"] = smtp_from
    message["To"] = user.email
    message.set_content(
        "A tracked product reached your target price.\n\n"
        f"{alert.product_name}\n"
        f"Observed price: {alert.currency} {alert.price:.2f}\n"
        f"Target price: {alert.currency} {alert.target_price:.2f}\n\n"
        f"View listing: {alert.product_url}\n"
    )

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as smtp:
            smtp.ehlo()
            if os.getenv("SMTP_USE_TLS", "true").lower() == "true":
                smtp.starttls(context=context)
            if smtp_username:
                smtp.login(smtp_username, smtp_password or "")
            smtp.send_message(message)
    except (smtplib.SMTPException, OSError) as error:
        logger.exception("Could not send price alert email to user %s: %s", user.id, error)


def send_browser_push_notifications(
    db: Session,
    user: User,
    alert: PriceAlert,
) -> None:
    vapid_private_key = os.getenv("VAPID_PRIVATE_KEY")
    vapid_subject = os.getenv("VAPID_SUBJECT", "mailto:admin@localhost")
    if not vapid_private_key or not os.getenv("VAPID_PUBLIC_KEY"):
        return

    try:
        from pywebpush import WebPushException, webpush
    except ImportError:
        logger.warning("pywebpush is not installed; browser push notifications are unavailable")
        return

    subscriptions = db.scalars(
        select(PushSubscription).where(PushSubscription.user_id == user.id)
    ).all()
    payload = json.dumps({
        "title": "Price target reached",
        "body": (
            f"{alert.product_name} is {alert.currency} {alert.price:.2f}, "
            "at or below your target."
        ),
        "url": alert.product_url,
    })

    for subscription in subscriptions:
        try:
            webpush(
                subscription_info={
                    "endpoint": subscription.endpoint,
                    "keys": {
                        "p256dh": subscription.p256dh,
                        "auth": subscription.auth,
                    },
                },
                data=payload,
                vapid_private_key=vapid_private_key,
                vapid_claims={"sub": vapid_subject},
            )
        except WebPushException as error:
            logger.exception(
                "Could not send browser push to subscription %s: %s",
                subscription.id,
                error,
            )
