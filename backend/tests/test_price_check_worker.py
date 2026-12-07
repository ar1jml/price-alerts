from decimal import Decimal

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.models.price_observation import PriceObservation
from app.models.product_watch import ProductWatch
from app.models.user import User
from app.services.ebay_price_provider import (
    EbayPrice,
    EbayUnavailableError,
    UnsupportedStoreError,
)
from app.tasks.run_price_checks import run_price_checks_once


@pytest.fixture
def worker_session_factory():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    with test_session() as db:
        user = User(email="worker@example.com", hashed_password="not-used")
        db.add(user)
        db.flush()
        db.add_all(
            [
                ProductWatch(
                    user_id=user.id,
                    name="Active headphones",
                    product_url="https://www.ebay.com/itm/headphones/123456789012",
                    target_price=Decimal("70.00"),
                    currency="USD",
                    is_active=True,
                ),
                ProductWatch(
                    user_id=user.id,
                    name="Paused lamp",
                    product_url="https://www.ebay.com/itm/lamp/234567890123",
                    target_price=Decimal("25.00"),
                    currency="USD",
                    is_active=False,
                ),
                ProductWatch(
                    user_id=user.id,
                    name="Unsupported store product",
                    product_url="https://shop.example/item/345678901234",
                    target_price=Decimal("10.00"),
                    currency="USD",
                    is_active=True,
                ),
            ]
        )
        db.commit()

    yield test_session

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_worker_checks_active_watches_and_skips_paused(
    worker_session_factory,
    monkeypatch,
):
    def fake_fetch_price(url):
        if "shop.example" in url:
            raise UnsupportedStoreError("Unsupported store")
        assert url.endswith("/headphones/123456789012")
        return EbayPrice(amount=Decimal("65.50"), currency="USD")

    monkeypatch.setattr(
        "app.services.price_check_service.fetch_ebay_price",
        fake_fetch_price,
    )

    summary = run_price_checks_once(worker_session_factory)

    assert summary.checked == 1
    assert summary.failed == 0
    assert summary.skipped == 1
    with worker_session_factory() as db:
        observations = db.scalars(select(PriceObservation)).all()
    assert len(observations) == 1
    assert observations[0].price == Decimal("65.50")


def test_worker_records_and_reports_provider_failures(
    worker_session_factory,
    monkeypatch,
    caplog,
):
    def fail_fetch_price(url):
        if "shop.example" in url:
            raise UnsupportedStoreError("Unsupported store")
        assert url.endswith("/headphones/123456789012")
        raise EbayUnavailableError("eBay API is unavailable")

    monkeypatch.setattr(
        "app.services.price_check_service.fetch_ebay_price",
        fail_fetch_price,
    )

    summary = run_price_checks_once(worker_session_factory)

    assert summary.checked == 0
    assert summary.failed == 1
    assert summary.skipped == 1
    assert "Price check failed for watch" in caplog.text
