from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.auth import get_db
from app.api.product_watches import router
from app.core.security import create_access_token
from app.db.base import Base
from app.models.user import User


@pytest.fixture
def watch_client(monkeypatch):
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
    app.include_router(router, prefix="/api/v1")
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client, tokens[0], tokens[1]

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def create_watch(client, token, **overrides):
    watch = {
        "name": "Wireless Headphones",
        "product_url": "https://shop.example/products/headphones",
        "target_price": "79.99",
        "currency": "USD",
    }
    watch.update(overrides)
    return client.post(
        "/api/v1/watches",
        headers={"Authorization": f"Bearer {token}"},
        json=watch,
    )


def test_watch_crud_and_pause_resume(watch_client):
    client, token, _ = watch_client

    created = create_watch(client, token)

    assert created.status_code == 201
    watch = created.json()
    assert watch["name"] == "Wireless Headphones"
    assert Decimal(watch["target_price"]) == Decimal("79.99")
    assert watch["currency"] == "USD"
    assert watch["is_active"] is True
    assert watch["created_at"]
    assert watch["updated_at"]

    listed = client.get(
        "/api/v1/watches",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [watch["id"]]

    updated = client.patch(
        f"/api/v1/watches/{watch['id']}",
        headers={"Authorization": f"Bearer {token}"},
        json={"target_price": "69.50", "currency": "eur"},
    )
    assert updated.status_code == 200
    assert Decimal(updated.json()["target_price"]) == Decimal("69.50")
    assert updated.json()["currency"] == "EUR"

    paused = client.patch(
        f"/api/v1/watches/{watch['id']}/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": False},
    )
    assert paused.status_code == 200
    assert paused.json()["is_active"] is False

    resumed = client.patch(
        f"/api/v1/watches/{watch['id']}/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": True},
    )
    assert resumed.status_code == 200
    assert resumed.json()["is_active"] is True

    deleted = client.delete(
        f"/api/v1/watches/{watch['id']}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert deleted.status_code == 204
    assert client.get(
        "/api/v1/watches",
        headers={"Authorization": f"Bearer {token}"},
    ).json() == []


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("product_url", "javascript:alert(1)"),
        ("product_url", "https://user:password@shop.example/item"),
        ("target_price", "0"),
        ("target_price", "-1"),
        ("target_price", "1.999"),
        ("currency", "US"),
        ("currency", "U$D"),
    ],
)
def test_create_watch_rejects_invalid_fields(watch_client, field, value):
    client, token, _ = watch_client

    response = create_watch(client, token, **{field: value})

    assert response.status_code == 422


def test_watch_endpoints_require_authentication(watch_client):
    client, _, _ = watch_client

    response = client.get("/api/v1/watches")

    assert response.status_code == 401


def test_watch_endpoints_are_isolated_by_owner(watch_client):
    client, owner_token, other_token = watch_client
    created = create_watch(client, owner_token)
    watch_id = created.json()["id"]
    other_headers = {"Authorization": f"Bearer {other_token}"}

    assert client.get("/api/v1/watches", headers=other_headers).json() == []
    assert client.get(f"/api/v1/watches/{watch_id}", headers=other_headers).status_code == 404
    assert client.patch(
        f"/api/v1/watches/{watch_id}",
        headers=other_headers,
        json={"name": "Stolen"},
    ).status_code == 404
    assert client.patch(
        f"/api/v1/watches/{watch_id}/status",
        headers=other_headers,
        json={"is_active": False},
    ).status_code == 404
    assert client.delete(
        f"/api/v1/watches/{watch_id}",
        headers=other_headers,
    ).status_code == 404

    owner_watches = client.get(
        "/api/v1/watches",
        headers={"Authorization": f"Bearer {owner_token}"},
    ).json()
    assert len(owner_watches) == 1
    assert owner_watches[0]["id"] == watch_id


def test_update_watch_requires_at_least_one_field(watch_client):
    client, token, _ = watch_client
    watch_id = create_watch(client, token).json()["id"]

    response = client.patch(
        f"/api/v1/watches/{watch_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={},
    )

    assert response.status_code == 422
