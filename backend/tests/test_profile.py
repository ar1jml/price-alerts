import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.auth import get_db, router
from app.core.security import create_access_token
from app.db.base import Base
from app.models.user import User


@pytest.fixture
def profile_client(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-for-jwt-signing")
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    with test_session() as db:
        user = User(email="shopper@example.com", hashed_password="not-used")
        db.add(user)
        db.commit()
        db.refresh(user)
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


def test_registration_saves_trimmed_first_name(profile_client):
    client, _ = profile_client

    response = client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "  Arafat ",
            "email": "new-shopper@example.com",
            "password": "a-local-test-password",
        },
    )

    assert response.status_code == 201
    assert response.json()["first_name"] == "Arafat"


def test_profile_update_saves_first_name(profile_client):
    client, token = profile_client

    response = client.patch(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"first_name": "Arafat"},
    )

    assert response.status_code == 200
    assert response.json()["first_name"] == "Arafat"

    current_user_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert current_user_response.json()["first_name"] == "Arafat"


@pytest.mark.parametrize("first_name", ["", "   "])
def test_registration_rejects_empty_first_name(profile_client, first_name):
    client, _ = profile_client

    response = client.post(
        "/api/v1/auth/register",
        json={
            "first_name": first_name,
            "email": "new-shopper@example.com",
            "password": "a-local-test-password",
        },
    )

    assert response.status_code == 422


def test_profile_update_requires_authentication(profile_client):
    client, _ = profile_client

    response = client.patch(
        "/api/v1/auth/me",
        json={"first_name": "Arafat"},
    )

    assert response.status_code == 401
