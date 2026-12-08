from decimal import Decimal
from unittest.mock import Mock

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
from app.tasks.run_price_checks import (
    CheckRunSummary,
    run_price_checks_once,
    run_price_checks_with_advisory_lock,
)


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


class FakeAdvisoryLockConnection:
    def __init__(self, results: list[bool]) -> None:
        self.results = iter(results)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def scalar(self, statement, parameters) -> bool:
        return next(self.results)


def test_worker_skips_run_when_another_process_holds_lock(
    worker_session_factory,
    monkeypatch,
    caplog,
):
    engine = worker_session_factory.kw["bind"]
    lock_connection = FakeAdvisoryLockConnection([False])
    monkeypatch.setattr(engine.dialect, "name", "postgresql")
    monkeypatch.setattr(engine, "connect", lambda: lock_connection)
    run_once = Mock()
    monkeypatch.setattr("app.tasks.run_price_checks.run_price_checks_once", run_once)

    with caplog.at_level("INFO", logger="app.tasks.run_price_checks"):
        summary = run_price_checks_with_advisory_lock(
            engine,
            worker_session_factory,
        )

    assert summary.already_running
    assert not run_once.called
    assert "another run is active" in caplog.text


def test_worker_releases_lock_after_run(
    worker_session_factory,
    monkeypatch,
):
    engine = worker_session_factory.kw["bind"]
    lock_connection = FakeAdvisoryLockConnection([True, True])
    monkeypatch.setattr(engine.dialect, "name", "postgresql")
    monkeypatch.setattr(engine, "connect", lambda: lock_connection)
    expected_summary = CheckRunSummary(checked=1)
    run_once = Mock(return_value=expected_summary)
    monkeypatch.setattr("app.tasks.run_price_checks.run_price_checks_once", run_once)

    summary = run_price_checks_with_advisory_lock(
        engine,
        worker_session_factory,
    )

    assert summary is expected_summary
    run_once.assert_called_once_with(worker_session_factory)


def test_worker_requires_postgresql_for_overlap_protection(
    worker_session_factory,
):
    engine = worker_session_factory.kw["bind"]

    with pytest.raises(RuntimeError, match="requires PostgreSQL"):
        run_price_checks_with_advisory_lock(
            engine,
            worker_session_factory,
        )
