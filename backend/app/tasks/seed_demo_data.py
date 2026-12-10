from datetime import datetime, time, timedelta, timezone
from decimal import Decimal
from getpass import getpass
from urllib.parse import urlsplit

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.db.session import DATABASE_URL, SessionLocal
from app.models.price_alert import PriceAlert
from app.models.price_observation import PriceObservation
from app.models.product_watch import ProductWatch
from app.models.user import User
from app.schemas.auth import UserCreate

DEFAULT_DEMO_NAME = "Test User"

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
)
RETIRED_DEMO_FITNESS_WATCH_URL = "https://example.com/demo/fitness-watch"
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


def remove_retired_demo_fitness_watch(db: Session, user_id: int) -> int:
    watches = list(db.scalars(
        select(ProductWatch).where(
            ProductWatch.user_id == user_id,
            ProductWatch.product_url == RETIRED_DEMO_FITNESS_WATCH_URL,
        )
    ))
    watch_ids = [watch.id for watch in watches]
    if watch_ids:
        db.execute(
            delete(PriceObservation).where(PriceObservation.watch_id.in_(watch_ids))
        )
    db.execute(
        delete(PriceAlert).where(
            or_(
                PriceAlert.watch_id.in_(watch_ids),
                PriceAlert.product_url == RETIRED_DEMO_FITNESS_WATCH_URL,
            )
        )
    )
    if watch_ids:
        db.execute(delete(ProductWatch).where(ProductWatch.id.in_(watch_ids)))
    return len(watch_ids)


def prompt_for_account() -> tuple[str, str, str]:
    first_name = input(f"Display name [{DEFAULT_DEMO_NAME}]: ").strip()
    email = input("Login email: ").strip()
    password = getpass("Password (input hidden): ")
    password_confirmation = getpass("Confirm password: ")

    if password != password_confirmation:
        raise ValueError("Passwords do not match.")

    account = UserCreate(
        first_name=first_name or DEFAULT_DEMO_NAME,
        email=email,
        password=password,
    )
    return account.first_name, str(account.email), account.password


def seed_demo_data(
    db: Session,
    first_name: str,
    email: str,
    password: str,
) -> bool:
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            first_name=first_name,
            email=email,
            hashed_password=hash_password(password),
            role="user",
            is_active=True,
        )
        db.add(user)
        db.flush()
    else:
        if not verify_password(password, user.hashed_password):
            raise ValueError(
                "That email belongs to a local account. Enter its password "
                "or choose a different email."
            )
        user.first_name = first_name

    remove_retired_demo_fitness_watch(db, user.id)
    existing_watches = db.scalar(
        select(func.count(ProductWatch.id)).where(
            ProductWatch.user_id == user.id,
            ProductWatch.product_url.like("https://example.com/demo/%"),
        )
    )
    if existing_watches:
        db.commit()
        print(
            f"Demo data already exists for {email}; "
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
    print("Created 2 demo watches, 60 price observations, and 1 unread alert.")
    return True


def main() -> int:
    require_local_database(DATABASE_URL)
    first_name, email, password = prompt_for_account()
    with SessionLocal() as db:
        seed_demo_data(db, first_name, email, password)
    print(f"Demo account ready for {email}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
