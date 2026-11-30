from io import BytesIO

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi.staticfiles import StaticFiles
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.auth import get_db, router
from app.core.security import create_access_token
from app.db.base import Base
from app.models.user import User
from app.services import avatar_storage


def make_image(image_format: str = "PNG") -> bytes:
    image_data = BytesIO()
    Image.new("RGB", (4, 4), color="blue").save(image_data, format=image_format)
    return image_data.getvalue()


@pytest.fixture
def avatar_client(tmp_path, monkeypatch):
    monkeypatch.setattr(avatar_storage, "AVATAR_DIRECTORY", tmp_path)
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
    app.mount(
        avatar_storage.AVATAR_URL_PREFIX,
        StaticFiles(directory=tmp_path, check_dir=False),
        name="avatars",
    )
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client, token, tmp_path

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def upload(client, token, content: bytes, filename="avatar.png", media_type="image/png"):
    return client.put(
        "/api/v1/auth/me/avatar",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": (filename, content, media_type)},
    )


@pytest.mark.parametrize(
    ("image_format", "expected_extension"),
    [("JPEG", ".jpg"), ("PNG", ".png"), ("WEBP", ".webp")],
)
def test_upload_avatar_saves_valid_image_and_serves_it(
    avatar_client,
    image_format,
    expected_extension,
):
    client, token, avatar_directory = avatar_client

    response = upload(
        client,
        token,
        make_image(image_format),
        filename="../../untrusted-name.jpg",
        media_type="image/jpeg",
    )

    assert response.status_code == 200
    avatar_url = response.json()["avatar_url"]
    assert avatar_url.startswith("/uploads/avatars/")
    assert avatar_url.endswith(expected_extension)
    assert len(list(avatar_directory.iterdir())) == 1
    assert client.get(avatar_url).status_code == 200


def test_upload_avatar_rejects_non_image_content(avatar_client):
    client, token, avatar_directory = avatar_client

    response = upload(client, token, b"not an image")

    assert response.status_code == 400
    assert "valid supported image" in response.json()["detail"]
    assert list(avatar_directory.iterdir()) == []


def test_upload_avatar_rejects_files_over_5mb(avatar_client):
    client, token, avatar_directory = avatar_client

    response = upload(client, token, b"x" * (5 * 1024 * 1024 + 1))

    assert response.status_code == 413
    assert list(avatar_directory.iterdir()) == []


def test_upload_avatar_requires_authentication(avatar_client):
    client, _, avatar_directory = avatar_client

    response = client.put(
        "/api/v1/auth/me/avatar",
        files={"file": ("avatar.png", make_image(), "image/png")},
    )

    assert response.status_code == 401
    assert list(avatar_directory.iterdir()) == []


def test_replacing_avatar_removes_previous_file(avatar_client):
    client, token, avatar_directory = avatar_client

    first_response = upload(client, token, make_image("PNG"))
    first_url = first_response.json()["avatar_url"]
    first_path = avatar_directory / first_url.rsplit("/", 1)[1]

    second_response = upload(client, token, make_image("WEBP"), "new.webp", "image/webp")

    assert second_response.status_code == 200
    second_url = second_response.json()["avatar_url"]
    assert second_url != first_url
    assert not first_path.exists()
    assert (avatar_directory / second_url.rsplit("/", 1)[1]).exists()
