import pytest

from app.tasks.seed_demo_data import require_local_database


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
