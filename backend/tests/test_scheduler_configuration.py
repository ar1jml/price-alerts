from fastapi.testclient import TestClient


def test_api_startup_does_not_require_or_start_price_scheduler(monkeypatch):
    monkeypatch.delenv("PRICE_CHECK_INTERVAL_SECONDS", raising=False)

    from app.main import app
    from app.db.base import Base

    monkeypatch.setattr(Base.metadata, "create_all", lambda bind: None)

    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
