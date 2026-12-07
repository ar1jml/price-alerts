from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.auth import get_db
from app.api.dashboard import router
from app.core.security import create_access_token
from app.db.base import Base
from app.models.price_alert import PriceAlert
from app.models.price_observation import PriceObservation
from app.models.product_watch import ProductWatch
from app.models.user import User


@pytest.fixture
def dashboard_client(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "dashboard-test-secret")
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    with test_session() as db:
        user = User(email="dashboard@example.com", hashed_password="not-used")
        db.add(user)
        db.flush()
        watches = [
            ProductWatch(
                user_id=user.id,
                name="Wireless Headphones",
                product_url="https://www.ebay.com/itm/headphones/123456789012",
                target_price=Decimal("70.00"),
                currency="USD",
            ),
            ProductWatch(
                user_id=user.id,
                name="Desk Lamp",
                product_url="https://shop.example/products/lamp",
                target_price=Decimal("25.00"),
                currency="USD",
            ),
        ]
        db.add_all(watches)
        db.flush()
        now = datetime.now(timezone.utc)
        db.add_all(
            [
                PriceObservation(
                    watch_id=watches[0].id,
                    product_url=watches[0].product_url,
                    price=Decimal("80.00"),
                    currency="USD",
                    source="ebay_us",
                    observed_at=(
                        now.replace(hour=1, minute=0, second=0, microsecond=0)
                        if now.hour >= 3
                        else (now - timedelta(days=1)).replace(
                            hour=23,
                            minute=0,
                            second=0,
                            microsecond=0,
                        )
                    ),
                ),
                PriceObservation(
                    watch_id=watches[0].id,
                    product_url=watches[0].product_url,
                    price=Decimal("75.00"),
                    currency="USD",
                    source="ebay_us",
                    observed_at=(
                        now.replace(hour=1, minute=30, second=0, microsecond=0)
                        if now.hour >= 3
                        else (now - timedelta(days=1)).replace(
                            hour=23,
                            minute=30,
                            second=0,
                            microsecond=0,
                        )
                    ),
                ),
                PriceObservation(
                    watch_id=watches[0].id,
                    product_url=watches[0].product_url,
                    price=Decimal("65.00"),
                    currency="USD",
                    source="ebay_us",
                    observed_at=(
                        now.replace(hour=2, minute=0, second=0, microsecond=0)
                        if now.hour >= 3
                        else (now - timedelta(days=1)).replace(
                            hour=23,
                            minute=45,
                            second=0,
                            microsecond=0,
                        )
                    ),
                ),
            ]
        )
        db.add(
            PriceAlert(
                user_id=user.id,
                watch_id=watches[0].id,
                product_name=watches[0].name,
                product_url=watches[0].product_url,
                price=Decimal("65.00"),
                target_price=Decimal("70.00"),
                currency="USD",
            )
        )
        db.commit()
        token = create_access_token(str(user.id))

    def override_get_db():
        with test_session() as db:
            yield db

    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client, token

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_dashboard_summary_returns_real_user_data(dashboard_client):
    client, token = dashboard_client

    response = client.get(
        "/api/v1/dashboard/summary?period_days=7",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200, response.text
    summary = response.json()
    assert summary["total_products"] == 2
    assert summary["monitored_stores"] == 2
    assert summary["active_alerts"] == 1
    assert summary["price_changes_24h"] == 2
    assert len(summary["trend"]) == 1
    assert float(summary["trend"][0]["average_price"]) == pytest.approx(220 / 3)
    assert summary["popular_products"][0]["name"] == "Wireless Headphones"
    assert summary["popular_products"][0]["latest_price"] == "65.00"
    assert summary["recent_alerts"][0]["product_name"] == "Wireless Headphones"


def test_dashboard_summary_rejects_unsupported_period(dashboard_client):
    client, token = dashboard_client

    response = client.get(
        "/api/v1/dashboard/summary?period_days=14",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422


def test_store_summaries_are_derived_from_owned_watches(dashboard_client):
    client, token = dashboard_client

    response = client.get(
        "/api/v1/stores",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    stores = {store["domain"]: store for store in response.json()}
    assert stores["ebay.com"]["product_count"] == 1
    assert stores["ebay.com"]["automatic_checks_supported"] is True
    assert stores["shop.example"]["product_count"] == 1
    assert stores["shop.example"]["automatic_checks_supported"] is False


def test_dashboard_and_store_endpoints_require_authentication(dashboard_client):
    client, _ = dashboard_client

    assert client.get("/api/v1/dashboard/summary").status_code == 401
    assert client.get("/api/v1/stores").status_code == 401
