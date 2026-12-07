import logging
from dataclasses import dataclass
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import TypeAlias

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.db.session import SessionLocal
from app.repositories.product_watch_repository import list_active_product_watches
from app.services.ebay_price_provider import EbayPriceProviderError, UnsupportedStoreError
from app.services.price_check_service import (
    PriceCurrencyMismatchError,
    ProductWatchInactiveError,
    ProductWatchNotFoundError,
    check_product_price,
)

logger = logging.getLogger(__name__)
SessionFactory: TypeAlias = sessionmaker[Session]


@dataclass
class CheckRunSummary:
    checked: int = 0
    failed: int = 0
    skipped: int = 0


def run_price_checks_once(
    session_factory: SessionFactory = SessionLocal,
) -> CheckRunSummary:
    with session_factory() as db:
        active_watches = list_active_product_watches(db)

    summary = CheckRunSummary()
    for watch_id, user_id in active_watches:
        with session_factory() as db:
            try:
                observation = check_product_price(
                    db,
                    watch_id,
                    user_id,
                    require_active=True,
                )
            except (
                ProductWatchNotFoundError,
                ProductWatchInactiveError,
                UnsupportedStoreError,
            ):
                summary.skipped += 1
                logger.info(
                    "Skipping unavailable, paused, or unsupported product watch %s",
                    watch_id,
                )
            except (
                EbayPriceProviderError,
                PriceCurrencyMismatchError,
                ValueError,
            ) as error:
                summary.failed += 1
                logger.error("Price check failed for watch %s: %s", watch_id, error)
            except SQLAlchemyError:
                db.rollback()
                summary.failed += 1
                logger.exception("Database error while checking watch %s", watch_id)
            else:
                summary.checked += 1
                logger.info(
                    "Recorded price for watch %s: %s %s",
                    watch_id,
                    observation.currency,
                    observation.price,
                )

    logger.info(
        "Price check run complete: checked=%s failed=%s skipped=%s",
        summary.checked,
        summary.failed,
        summary.skipped,
    )
    return summary


def configure_logging() -> None:
    backend_directory = Path(__file__).resolve().parents[2]
    log_directory = backend_directory / "logs"
    log_directory.mkdir(exist_ok=True)
    log_file = RotatingFileHandler(
        log_directory / "price-checks.log",
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.StreamHandler(), log_file],
        force=True,
    )


def main() -> int:
    configure_logging()
    summary = run_price_checks_once()
    return int(summary.failed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
