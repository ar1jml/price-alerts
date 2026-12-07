import base64
import json
from decimal import Decimal
from io import BytesIO

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.auth import get_db
from app.api.price_alerts import router as price_alerts_router
from app.api.price_checks import router as price_checks_router
from app.api.product_watches import router as product_watches_router
from app.core.security import create_access_token
from app.db.base import Base
from app.models.user import User
from app.services import ebay_price_provider
from app.services.ebay_price_provider import (
    EbayConfigurationError,
    EbayPrice,
    UnsupportedStoreError,
    fetch_ebay_price,
)


@pytest.fixture
def price_client(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-for-jwt-signing")
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    with test_session() as db:
        users = [
            User(email="first@example.com", hashed_password="not-used"),
            User(email="second@example.com", hashed_password="not-used"),
        ]
        db.add_all(users)
        db.commit()
        for user in users:
            db.refresh(user)
        tokens = [create_access_token(str(user.id)) for user in users]

    def override_get_db():
        with test_session() as db:
            yield db

    app = FastAPI()
    app.include_router(price_alerts_router, prefix="/api/v1")
    app.include_router(product_watches_router, prefix="/api/v1")
    app.include_router(price_checks_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client, tokens[0], tokens[1]

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def create_watch(client, token):
    return client.post(
        "/api/v1/watches",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Wireless Headphones",
            "product_url": "https://www.ebay.com/itm/headphones/123456789012",
            "target_price": "79.99",
            "currency": "USD",
        },
    )


def test_price_check_records_and_returns_history(price_client, monkeypatch):
    client, token, _ = price_client
    watch = create_watch(client, token).json()

    def fake_fetch_price(url):
        assert url == watch["product_url"]
        return EbayPrice(amount=Decimal("65.50"), currency="USD")

    monkeypatch.setattr(
        "app.services.price_check_service.fetch_ebay_price",
        fake_fetch_price,
    )
    headers = {"Authorization": f"Bearer {token}"}

    checked = client.post(
        f"/api/v1/watches/{watch['id']}/price-check",
        headers=headers,
    )

    assert checked.status_code == 201
    observation = checked.json()
    assert Decimal(observation["price"]) == Decimal("65.50")
    assert observation["currency"] == "USD"
    assert observation["product_url"] == watch["product_url"]
    assert observation["source"] == "ebay_us"
    assert observation["observed_at"]

    history = client.get(
        f"/api/v1/watches/{watch['id']}/price-history",
        headers=headers,
    )
    assert history.status_code == 200
    assert [entry["id"] for entry in history.json()] == [observation["id"]]


def test_target_reached_creates_one_alert_until_price_recovers(
    price_client,
    monkeypatch,
):
    client, token, _ = price_client
    watch = create_watch(client, token).json()
    prices = iter(["65.50", "70.00", "85.00", "70.00"])
    monkeypatch.setattr(
        "app.services.price_check_service.fetch_ebay_price",
        lambda _: EbayPrice(amount=Decimal(next(prices)), currency="USD"),
    )
    headers = {"Authorization": f"Bearer {token}"}

    for _ in range(4):
        response = client.post(
            f"/api/v1/watches/{watch['id']}/price-check",
            headers=headers,
        )
        assert response.status_code == 201

    alerts = client.get("/api/v1/alerts", headers=headers)
    assert alerts.status_code == 200
    assert len(alerts.json()) == 2
    assert [alert["price"] for alert in alerts.json()] == ["70.00", "65.50"]
    assert alerts.json()[0]["product_name"] == watch["name"]
    assert alerts.json()[0]["target_price"] == watch["target_price"]
    assert alerts.json()[0]["is_read"] is False


def test_price_alerts_are_private_and_can_be_read_or_dismissed(price_client, monkeypatch):
    client, owner_token, other_token = price_client
    watch = create_watch(client, owner_token).json()
    monkeypatch.setattr(
        "app.services.price_check_service.fetch_ebay_price",
        lambda _: EbayPrice(amount=Decimal("65.50"), currency="USD"),
    )
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    other_headers = {"Authorization": f"Bearer {other_token}"}

    assert client.post(
        f"/api/v1/watches/{watch['id']}/price-check",
        headers=owner_headers,
    ).status_code == 201
    alert = client.get("/api/v1/alerts", headers=owner_headers).json()[0]

    assert client.get("/api/v1/alerts", headers=other_headers).json() == []
    assert client.patch(
        f"/api/v1/alerts/{alert['id']}",
        headers=other_headers,
        json={"is_read": True},
    ).status_code == 404
    assert client.delete(
        f"/api/v1/alerts/{alert['id']}",
        headers=other_headers,
    ).status_code == 404

    marked_read = client.patch(
        f"/api/v1/alerts/{alert['id']}",
        headers=owner_headers,
        json={"is_read": True},
    )
    assert marked_read.status_code == 200
    assert marked_read.json()["is_read"] is True
    assert marked_read.json()["read_at"]

    marked_all = client.patch("/api/v1/alerts/read-all", headers=owner_headers)
    assert marked_all.status_code == 200
    assert marked_all.json()[0]["is_read"] is True

    assert client.delete(
        f"/api/v1/alerts/{alert['id']}",
        headers=owner_headers,
    ).status_code == 204
    assert client.get("/api/v1/alerts", headers=owner_headers).json() == []


def test_price_check_and_history_are_private_to_watch_owner(
    price_client,
    monkeypatch,
):
    client, owner_token, other_token = price_client
    watch = create_watch(client, owner_token).json()

    def unexpected_fetch(url):
        raise AssertionError(f"unexpected price fetch for {url}")

    monkeypatch.setattr(
        "app.services.price_check_service.fetch_ebay_price",
        unexpected_fetch,
    )
    headers = {"Authorization": f"Bearer {other_token}"}

    assert client.post(
        f"/api/v1/watches/{watch['id']}/price-check",
        headers=headers,
    ).status_code == 404
    assert client.get(
        f"/api/v1/watches/{watch['id']}/price-history",
        headers=headers,
    ).status_code == 404


def test_price_check_rejects_mismatched_currency_without_saving(
    price_client,
    monkeypatch,
):
    client, token, _ = price_client
    watch = create_watch(client, token).json()

    def fake_fetch_price(url):
        assert url == watch["product_url"]
        return EbayPrice(amount=Decimal("65.50"), currency="EUR")

    monkeypatch.setattr(
        "app.services.price_check_service.fetch_ebay_price",
        fake_fetch_price,
    )
    headers = {"Authorization": f"Bearer {token}"}

    checked = client.post(
        f"/api/v1/watches/{watch['id']}/price-check",
        headers=headers,
    )

    assert checked.status_code == 422
    assert "priced in EUR" in checked.json()["detail"]
    history = client.get(
        f"/api/v1/watches/{watch['id']}/price-history",
        headers=headers,
    )
    assert history.json() == []


def test_price_check_returns_clear_error_for_unsupported_store(price_client):
    client, token, _ = price_client
    watch = create_watch(client, token).json()
    headers = {"Authorization": f"Bearer {token}"}
    updated = client.patch(
        f"/api/v1/watches/{watch['id']}",
        headers=headers,
        json={"product_url": "https://shop.example/item/345678901234"},
    )
    assert updated.status_code == 200

    checked = client.post(
        f"/api/v1/watches/{watch['id']}/price-check",
        headers=headers,
    )

    assert checked.status_code == 422
    assert "currently supported only for eBay US" in checked.json()["detail"]


def test_history_only_returns_observations_for_current_product_url(
    price_client,
    monkeypatch,
):
    client, token, _ = price_client
    watch = create_watch(client, token).json()
    original_url = watch["product_url"]
    updated_url = "https://www.ebay.com/itm/Desk-Lamp/234567890123"

    def fake_fetch_price(url):
        if url == original_url:
            return EbayPrice(amount=Decimal("65.50"), currency="USD")
        assert url == updated_url
        return EbayPrice(amount=Decimal("25.00"), currency="USD")

    monkeypatch.setattr(
        "app.services.price_check_service.fetch_ebay_price",
        fake_fetch_price,
    )
    headers = {"Authorization": f"Bearer {token}"}

    assert client.post(
        f"/api/v1/watches/{watch['id']}/price-check",
        headers=headers,
    ).status_code == 201
    updated = client.patch(
        f"/api/v1/watches/{watch['id']}",
        headers=headers,
        json={"product_url": updated_url},
    )
    assert updated.status_code == 200
    assert client.post(
        f"/api/v1/watches/{watch['id']}/price-check",
        headers=headers,
    ).status_code == 201

    history = client.get(
        f"/api/v1/watches/{watch['id']}/price-history",
        headers=headers,
    )

    assert [entry["product_url"] for entry in history.json()] == [updated_url]
    assert Decimal(history.json()[0]["price"]) == Decimal("25.00")


def test_extract_legacy_item_id_requires_ebay_us_listing_url():
    assert ebay_price_provider.extract_legacy_item_id(
        "https://www.ebay.com/itm/Headphones/123456789012?hash=abc"
    ) == "123456789012"

    with pytest.raises(UnsupportedStoreError, match="currently supported only"):
        ebay_price_provider.extract_legacy_item_id(
            "https://shop.example/itm/123456789012"
        )

    with pytest.raises(ValueError, match="does not contain"):
        ebay_price_provider.extract_legacy_item_id(
            "https://www.ebay.com/itm/headphones"
        )


def test_fetch_ebay_price_uses_browse_api_and_parses_price(monkeypatch):
    requests = []
    monkeypatch.setattr(ebay_price_provider, "_get_access_token", lambda: "token")

    def fake_urlopen(request, timeout):
        requests.append((request, timeout))
        return BytesIO(
            json.dumps({"price": {"value": "65.50", "currency": "USD"}}).encode()
        )

    monkeypatch.setattr(ebay_price_provider, "urlopen", fake_urlopen)

    price = fetch_ebay_price(
        "https://www.ebay.com/itm/Headphones/123456789012"
    )

    assert price == EbayPrice(amount=Decimal("65.50"), currency="USD")
    request, timeout = requests[0]
    assert "legacy_item_id=123456789012" in request.full_url
    assert request.get_header("Authorization") == "Bearer token"
    assert request.get_header("X-ebay-c-marketplace-id") == "EBAY_US"
    assert timeout == ebay_price_provider.REQUEST_TIMEOUT_SECONDS


def test_fetch_ebay_price_authenticates_with_ebay_app_credentials(monkeypatch):
    monkeypatch.setenv("EBAY_CLIENT_ID", "test-client")
    monkeypatch.setenv("EBAY_CLIENT_SECRET", "test-secret")
    monkeypatch.setattr(ebay_price_provider, "_token", None)
    monkeypatch.setattr(ebay_price_provider, "_token_expires_at", 0.0)
    requests = []

    def fake_urlopen(request, timeout):
        requests.append((request, timeout))
        if request.full_url.endswith("/identity/v1/oauth2/token"):
            return BytesIO(
                json.dumps(
                    {"access_token": "test-token", "expires_in": 3600}
                ).encode()
            )
        return BytesIO(
            json.dumps({"price": {"value": "65.50", "currency": "USD"}}).encode()
        )

    monkeypatch.setattr(ebay_price_provider, "urlopen", fake_urlopen)

    fetch_ebay_price("https://www.ebay.com/itm/Headphones/123456789012")

    token_request, timeout = requests[0]
    expected_credentials = base64.b64encode(b"test-client:test-secret").decode()
    assert token_request.get_header("Authorization") == f"Basic {expected_credentials}"
    assert "grant_type=client_credentials" in token_request.data.decode()
    assert timeout == ebay_price_provider.REQUEST_TIMEOUT_SECONDS


def test_ebay_client_credentials_are_required(monkeypatch):
    monkeypatch.delenv("EBAY_CLIENT_ID", raising=False)
    monkeypatch.delenv("EBAY_CLIENT_SECRET", raising=False)
    monkeypatch.setattr(ebay_price_provider, "_token", None)
    monkeypatch.setattr(ebay_price_provider, "_token_expires_at", 0.0)

    with pytest.raises(EbayConfigurationError, match="EBAY_CLIENT_ID"):
        ebay_price_provider._get_access_token()
