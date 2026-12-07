from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.admin_users import router as admin_users_router
from app.api.auth import get_db, router as auth_router
from app.core.security import create_access_token, verify_password
from app.db.base import Base
from app.models.user import User
from app.services.admin_user_service import bootstrap_admin


@pytest.fixture
def admin_client(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "admin-test-secret")
    monkeypatch.setenv("ADMIN_EMAIL", "root@example.com")
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    with test_session() as db:
        admin = User(
            email="root@example.com",
            hashed_password="not-used",
            role="admin",
        )
        regular_user = User(
            email="shopper@example.com",
            hashed_password="not-used",
        )
        db.add_all([admin, regular_user])
        db.commit()
        db.refresh(admin)
        db.refresh(regular_user)
        admin_token = create_access_token(str(admin.id))
        regular_token = create_access_token(str(regular_user.id))

    def override_get_db():
        with test_session() as db:
            yield db

    app = FastAPI()
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(admin_users_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client, admin_token, regular_token, test_session

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_admin_user_crud(admin_client):
    client, admin_token, _, test_session = admin_client
    headers = {"Authorization": f"Bearer {admin_token}"}

    listed = client.get("/api/v1/admin/users", headers=headers)
    assert listed.status_code == 200
    assert {user["email"] for user in listed.json()} == {
        "root@example.com",
        "shopper@example.com",
    }
    assert all("hashed_password" not in user for user in listed.json())

    created = client.post(
        "/api/v1/admin/users",
        headers=headers,
        json={
            "first_name": "New Shopper",
            "email": "new@example.com",
            "password": "secure-initial-password",
            "role": "user",
            "is_active": True,
        },
    )
    assert created.status_code == 201
    created_user = created.json()
    assert created_user["role"] == "user"
    assert created_user["is_active"] is True
    assert "hashed_password" not in created_user
    with test_session() as db:
        stored_user = db.scalar(
            select(User).where(User.email == "new@example.com")
        )
        assert stored_user is not None
        assert verify_password("secure-initial-password", stored_user.hashed_password)

    updated = client.patch(
        f"/api/v1/admin/users/{created_user['id']}",
        headers=headers,
        json={"first_name": "Updated Shopper", "is_active": False},
    )
    assert updated.status_code == 200
    assert updated.json()["first_name"] == "Updated Shopper"
    assert updated.json()["is_active"] is False

    inactive_token = create_access_token(str(created_user["id"]))
    assert client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {inactive_token}"},
    ).status_code == 401

    deleted = client.delete(
        f"/api/v1/admin/users/{created_user['id']}",
        headers=headers,
    )
    assert deleted.status_code == 204
    assert client.delete(
        f"/api/v1/admin/users/{created_user['id']}",
        headers=headers,
    ).status_code == 404


def test_admin_user_routes_require_admin(admin_client):
    client, _, regular_token, _ = admin_client
    headers = {"Authorization": f"Bearer {regular_token}"}

    assert client.get("/api/v1/admin/users", headers=headers).status_code == 403
    assert client.post(
        "/api/v1/admin/users",
        headers=headers,
        json={
            "first_name": "Attacker",
            "email": "attacker@example.com",
            "password": "secure-initial-password",
        },
    ).status_code == 403


def test_admin_user_routes_require_authentication(admin_client):
    client, _, _, _ = admin_client

    assert client.get("/api/v1/admin/users").status_code == 401


def test_admin_cannot_delete_or_demote_configured_admin(admin_client):
    client, admin_token, _, test_session = admin_client
    headers = {"Authorization": f"Bearer {admin_token}"}
    with test_session() as db:
        admin_id = db.scalar(
            select(User.id).where(User.email == "root@example.com")
        )

    demoted = client.patch(
        f"/api/v1/admin/users/{admin_id}",
        headers=headers,
        json={"role": "user"},
    )
    deleted = client.delete(
        f"/api/v1/admin/users/{admin_id}",
        headers=headers,
    )

    assert demoted.status_code == 409
    assert deleted.status_code == 409


def test_admin_cannot_demote_last_active_admin(admin_client, monkeypatch):
    client, admin_token, _, test_session = admin_client
    monkeypatch.delenv("ADMIN_EMAIL")
    headers = {"Authorization": f"Bearer {admin_token}"}
    with test_session() as db:
        admin = db.scalar(select(User).where(User.email == "root@example.com"))
        admin.email = "unconfigured-admin@example.com"
        db.commit()
        admin_id = admin.id

    response = client.patch(
        f"/api/v1/admin/users/{admin_id}",
        headers=headers,
        json={"is_active": False},
    )

    assert response.status_code == 409
    assert "At least one active administrator" in response.json()["detail"]


def test_admin_email_bootstrap_promotes_only_existing_account(
    admin_client,
    monkeypatch,
):
    _, _, _, test_session = admin_client
    monkeypatch.setenv("ADMIN_EMAIL", "bootstrap@example.com")
    with test_session() as db:
        account = User(
            email="bootstrap@example.com",
            hashed_password="not-used",
        )
        db.add(account)
        db.commit()
        db.refresh(account)

        promoted = bootstrap_admin(db)

        assert promoted.id == account.id
        assert promoted.role == "admin"
        assert promoted.is_active is True
