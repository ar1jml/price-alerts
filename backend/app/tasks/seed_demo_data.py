from datetime import datetime, time, timedelta, timezone
from decimal import Decimal
from urllib.parse import urlsplit

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import DATABASE_URL, SessionLocal
from app.models.price_alert import PriceAlert
from app.models.price_observation import PriceObservation
from app.models.product_watch import ProductWatch
from app.models.user import User

DEMO_EMAIL = "chart-demo@example.com"
DEMO_PASSWORD = "DemoCharts-2026!"
DEMO_NAME = "Arafat"

PRODUCTS = (
    {
        "name": "Demo Noise-Canceling Headphones",
        "slug": "headphones",
        "base_price": Decimal("249.99"),
        "daily_drop": Decimal("1.90"),
        "target_price": Decimal("199.99"),
    },
    {
        "name": "Demo Espresso Machine",
        "slug": "espresso-machine",
        "base_price": Decimal("699.99"),
        "daily_drop": Decimal("4.20"),
        "target_price": Decimal("549.99"),
    },
    {
        "name": "Demo Fitness Watch",
        "slug": "fitness-watch",
        "base_price": Decimal("329.99"),
        "daily_drop": Decimal("3.40"),
        "target_price": Decimal("219.99"),
    },
)
PRICE_VARIATION = (
    Decimal("0.00"),
    Decimal("2.40"),
    Decimal("-1.10"),
    Decimal("1.70"),
    Decimal("-2.00"),
    Decimal("0.50"),
    Decimal("-1.40"),
)
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def require_local_database(database_url: str) -> None:
    if urlsplit(database_url).hostname not in LOCAL_HOSTS:
        raise RuntimeError(
            "Demo data can only be seeded into a local database "
            "(localhost, 127.0.0.1, or ::1)."
        )


def seed_demo_data(db: Session) -> bool:
    user = db.scalar(select(User).where(User.email == DEMO_EMAIL))
    if user is None:
        user = User(
            first_name=DEMO_NAME,
            email=DEMO_EMAIL,
            hashed_password=hash_password(DEMO_PASSWORD),
            role="user",
            is_active=True,
        )
        db.add(user)
        db.flush()
    else:
        user.first_name = DEMO_NAME

    existing_watches = db.scalar(
        select(func.count(ProductWatch.id)).where(ProductWatch.user_id == user.id)
    )
    if existing_watches:
        db.commit()
        print(
            f"Demo account already has {existing_watches} watches; "
            "no duplicate sample data was added."
        )
        return False

    now = datetime.now(timezone.utc)
    seeded_watches = []
    for product in PRODUCTS:
        latest_price = (
            product["base_price"]
            - product["daily_drop"] * 29
            + PRICE_VARIATION[29 % len(PRICE_VARIATION)]
        ).quantize(Decimal("0.01"))
        watch = ProductWatch(
            user_id=user.id,
            name=product["name"],
            product_url=f"https://example.com/demo/{product['slug']}",
            target_price=product["target_price"],
            currency="USD",
            is_active=True,
            target_reached=latest_price <= product["target_price"],
            created_at=now - timedelta(days=30),
            updated_at=now,
        )
        db.add(watch)
        db.flush()
        seeded_watches.append((watch, product, latest_price))

        first_day = now.date() - timedelta(days=29)
        for day_index in range(30):
            price = (
                product["base_price"]
                - product["daily_drop"] * day_index
                + PRICE_VARIATION[day_index % len(PRICE_VARIATION)]
            ).quantize(Decimal("0.01"))
            observed_at = datetime.combine(
                first_day + timedelta(days=day_index),
                time.min,
                tzinfo=timezone.utc,
            )
            db.add(PriceObservation(
                watch_id=watch.id,
                product_url=watch.product_url,
                price=price,
                currency="USD",
                source="demo",
                observed_at=observed_at,
            ))

    crossed_watch, crossed_product, latest_price = seeded_watches[0]
    db.add(PriceAlert(
        user_id=user.id,
        watch_id=crossed_watch.id,
        product_name=crossed_watch.name,
        product_url=crossed_watch.product_url,
        price=latest_price,
        target_price=crossed_product["target_price"],
        currency="USD",
        created_at=now,
        read_at=None,
    ))
    db.commit()
    print("Created 3 demo watches, 90 price observations, and 1 unread alert.")
    return True


def main() -> int:
    require_local_database(DATABASE_URL)
    with SessionLocal() as db:
        seed_demo_data(db)
    print(f"Demo login: {DEMO_EMAIL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
