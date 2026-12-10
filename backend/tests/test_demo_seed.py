import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.price_alert import PriceAlert
from app.models.price_observation import PriceObservation
from app.models.product_watch import ProductWatch
from app.models.user import User
from app.core.security import hash_password
from app.tasks.seed_demo_data import (
    prompt_for_account,
    require_local_database,
    seed_demo_data,
)


@pytest.mark.parametrize(
    "database_url",
    [
        "postgresql+psycopg://user:password@localhost:5432/price_alerts",
        "postgresql+psycopg://user:password@127.0.0.1:5432/price_alerts",
        "postgresql+psycopg://user:password@[::1]:5432/price_alerts",
    ],
)
def test_demo_seed_allows_loopback_database_hosts(database_url):
    require_local_database(database_url)


def test_demo_seed_rejects_remote_database_hosts():
    with pytest.raises(RuntimeError, match="only be seeded into a local database"):
        require_local_database(
            "postgresql+psycopg://user:password@db.example.com:5432/price_alerts"
        )


def test_prompt_for_account_accepts_tester_credentials(monkeypatch):
    answers = iter(["Taylor", "taylor@example.com"])
    passwords = iter(["Tester-Password-123!", "Tester-Password-123!"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))
    monkeypatch.setattr(
        "app.tasks.seed_demo_data.getpass",
        lambda _prompt: next(passwords),
    )

    assert prompt_for_account() == (
        "Taylor",
        "taylor@example.com",
        "Tester-Password-123!",
    )


def test_prompt_for_account_rejects_mismatched_passwords(monkeypatch):
    answers = iter(["Taylor", "taylor@example.com"])
    passwords = iter(["Tester-Password-123!", "Different-Password-123!"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))
    monkeypatch.setattr(
        "app.tasks.seed_demo_data.getpass",
        lambda _prompt: next(passwords),
    )

    with pytest.raises(ValueError, match="Passwords do not match"):
        prompt_for_account()


def test_seed_removes_retired_fitness_watch_and_its_alerts():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    password = "Tester-Password-123!"

    with Session(engine) as db:
        user = User(
            first_name="Taylor",
            email="taylor@example.com",
            hashed_password=hash_password(password),
            role="user",
            is_active=True,
        )
        db.add(user)
        db.flush()

        old_watch = ProductWatch(
            user_id=user.id,
            name="Demo Fitness Watch",
            product_url="https://example.com/demo/fitness-watch",
            target_price=219.99,
            currency="USD",
            is_active=True,
        )
        db.add(old_watch)
        db.flush()
        db.add(PriceObservation(
            watch_id=old_watch.id,
            product_url=old_watch.product_url,
            price=329.99,
            currency="USD",
            source="demo",
        ))
        db.add(PriceAlert(
            user_id=user.id,
            watch_id=old_watch.id,
            product_name=old_watch.name,
            product_url=old_watch.product_url,
            price=199.99,
            target_price=219.99,
            currency="USD",
        ))
        db.commit()

        seed_demo_data(db, "Taylor", user.email, password)

        watches = list(db.scalars(
            select(ProductWatch).where(ProductWatch.user_id == user.id)
        ))
        assert len(watches) == 2
        assert all(watch.product_url != old_watch.product_url for watch in watches)
        assert db.scalar(select(PriceObservation).where(
            PriceObservation.product_url == old_watch.product_url
        )) is None
        assert db.scalar(select(PriceAlert).where(
            PriceAlert.product_url == old_watch.product_url
        )) is None
